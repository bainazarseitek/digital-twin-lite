"""Pro mode: live telemetry store, device profiles, threshold alarms with a money impact.

A plant pushes JSON to POST /webhook (outbound-only from the plant; we never connect into its network and never
send commands). A device profile maps a vendor payload onto the canonical metrics below, so a new device is
connected by describing its message, not by writing code.
"""
from __future__ import annotations

import math
import re
import threading
import time
from collections import deque
from datetime import datetime, timezone

CANONICAL = {  # metric → (label, unit)
    "power_kw": ("Power", "kW"), "temperature_c": ("Temperature", "°C"),
    "vibration_mm_s": ("Vibration", "mm/s"), "throughput_per_hour": ("Output rate", "units/h"),
    "motohours_total": ("Engine hours", "h"), "defect_rate_pct": ("Defects", "%"),
}
MIN_THROUGHPUT_SHARE = 0.875  # alarm when pace falls below 87.5 % of the passport rate (105 of 120 m²/h in the brief)
ALARM_AFTER = 2               # consecutive breaching messages before an alarm (avoids flicker on one bad reading)

PROFILES = {
    "qaztwin": {
        "name": "QazTwin JSON (data pack emulator)", "protocol": "HTTP POST, JSON",
        "node_field": "node_id", "metrics_path": "metrics", "map": {k: k for k in CANONICAL}, "scale": {},
        "note": "The format of iot_emulator.py from the data pack",
    },
    "flat_mqtt": {
        "name": "Flat JSON (Modbus gateway)", "protocol": "HTTP POST or MQTT bridge",
        "node_field": "device", "metrics_path": "",
        "map": {"temperature_c": "temp", "vibration_mm_s": "vib", "throughput_per_hour": "rate",
                "power_kw": "p_kw", "motohours_total": "hours", "defect_rate_pct": "scrap_pct"},
        "scale": {}, "note": "Typical output of a Teltonika or USR IOT gateway reading PLC registers",
    },
    "power_meter": {
        "name": "Power meter or clamp-on CT", "protocol": "HTTP POST, JSON",
        "node_field": "meter_id", "metrics_path": "", "map": {"power_kw": "P_total_W"}, "scale": {"power_kw": 0.001},
        "note": "Power only: machine state is inferred from consumption",
    },
}


NODE_ID = re.compile(r"[\w.\-]{1,64}")
TS = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d{2}:?\d{2})?")
MAX_DEVICES = 50


class TelemetryError(ValueError):
    pass


def _dig(d: dict, path: str):
    for part in [p for p in path.split(".") if p]:
        d = d.get(part) if isinstance(d, dict) else None
    return d


def normalize(payload: dict, profiles: dict) -> tuple[str, dict, str, str]:
    """Return (node_id, canonical metrics, timestamp, profile key). Tries the canonical format first."""
    if not isinstance(payload, dict):
        raise TelemetryError("Expected a JSON object with node_id and metrics")
    for key, prof in profiles.items():
        node_id = payload.get(prof["node_field"])
        src = _dig(payload, prof["metrics_path"]) if prof["metrics_path"] else payload
        if not isinstance(node_id, str) or not isinstance(src, dict):
            continue
        metrics = {}
        for canon, field in prof["map"].items():
            v = src.get(field)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and abs(v) < 1e9:
                metrics[canon] = float(v) * prof.get("scale", {}).get(canon, 1)
        if metrics:
            if not NODE_ID.fullmatch(node_id):
                raise TelemetryError("node_id must be 1–64 letters, digits, dots, dashes or underscores")
            ts = payload.get("timestamp")
            if not (isinstance(ts, str) and TS.fullmatch(ts)):  # free text never reaches the page or the advisor
                ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            return node_id, metrics, ts, key
    raise TelemetryError("No numeric reading found. Expected for example: "
                         '{"node_id": "node_2_vibropress", "metrics": {"temperature_c": 61.2}} '
                         "or add a device profile")


def node_limits(node: dict) -> dict:
    """Alarm thresholds of a node: from its passport, plus a pace floor derived from the rated throughput."""
    lim = {k: dict(v) for k, v in (node.get("limits") or {}).items()}
    if "min_throughput" not in lim and node.get("throughput") and node.get("kind") in ("press", "packaging"):
        lim["min_throughput"] = {
            "value": round(node["throughput"] * MIN_THROUGHPUT_SHARE, 1),
            "source": f"{MIN_THROUGHPUT_SHARE:.1%} of the rated {node['throughput']:g} {node.get('unit', '')} "
                      "(threshold from the case brief)"}
    return lim


CHECKS = [("temperature_c", "max_temp_c", ">", "Temperature", "°C"),
          ("vibration_mm_s", "max_vib_mm_s", ">", "Vibration", "mm/s"),
          ("throughput_per_hour", "min_throughput", "<", "Output rate", "")]


class Live:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.profiles = {k: dict(v) for k, v in PROFILES.items()}
        self.reset()

    def reset(self) -> None:
        with self.lock:
            self.nodes: dict[str, dict] = {}
            self.alarms: list[dict] = []
            self.received = 0
            self.rejected = 0

    def ingest(self, payload: dict, twin: dict | None) -> dict:
        try:
            node_id, metrics, ts, profile = normalize(payload, self.profiles)
        except TelemetryError:
            with self.lock:
                self.rejected += 1
            raise
        node = next((n for n in (twin or {}).get("nodes", []) if n["id"] == node_id), None)
        limits = node_limits(node) if node else {}
        violations = []
        for metric, lim_key, op, label, unit in CHECKS:
            if metric in metrics and lim_key in limits:
                v, lim = metrics[metric], limits[lim_key]["value"]
                if (v > lim) if op == ">" else (v < lim):
                    violations.append({"metric": metric, "label": label, "value": v, "limit": lim, "op": op,
                                       "unit": unit or (node.get("unit", "") if node else ""),
                                       "source": limits[lim_key]["source"]})
        impact = self._impact(node, twin, metrics) if (node and violations) else None
        with self.lock:
            if node_id not in self.nodes and len(self.nodes) >= MAX_DEVICES:
                self.rejected += 1
                raise TelemetryError(f"Too many devices: at most {MAX_DEVICES} are tracked")
            self.received += 1
            st = self.nodes.setdefault(node_id, {"node_id": node_id, "history": deque(maxlen=90), "streak": 0,
                                                 "status": "ok", "count": 0, "known": node is not None})
            st["count"] += 1
            st["streak"] = st["streak"] + 1 if violations else 0
            prev = st["status"]
            st["status"] = "ok" if not violations else ("alarm" if st["streak"] >= ALARM_AFTER else "warning")
            st.update(last=metrics, ts=ts, violations=violations, impact=impact, profile=profile,
                      name=node["name"] if node else node_id, received_at=time.time())
            st["history"].append({"ts": ts, **metrics})
            new_alarm = None
            if st["status"] == "alarm" and prev != "alarm":
                new_alarm = self._alarm(st, node, twin)
                self.alarms.insert(0, new_alarm)
                del self.alarms[20:]
            if node is not None:
                node["mode"] = "live"
                if "motohours_total" in metrics:
                    node["motohours_live"] = metrics["motohours_total"]
        return {"ok": True, "node_id": node_id, "status": st["status"], "known_node": node is not None,
                "violations": violations, "alarm": new_alarm}

    @staticmethod
    def _impact(node: dict, twin: dict, m: dict) -> dict | None:
        """Money lost per hour while the node runs below its rated pace and above the defect norm."""
        price, mat = (twin["product"].get("price") or 0), (twin["costs"].get("material") or 0)
        rated, tp = node.get("throughput"), m.get("throughput_per_hour")
        if not rated or tp is None or not price:
            return None
        lost_units = max(0.0, rated - tp)
        pace = lost_units * (price - mat)
        norm = twin["quality"].get("defect_norm") or 0
        d = (m.get("defect_rate_pct") or 0) / 100  # telemetry sends percent, the twin stores fractions
        scrap = tp * max(0.0, d - norm) * mat
        return {"per_hour": pace + scrap, "pace": pace, "scrap": scrap,
                "formula": (f"({rated:g} − {tp:g}) {node.get('unit') or 'units/h'} × ({price:g} − {mat:g}) ₸ margin"
                            + (f" + {tp:g} × ({d:.1%} − {norm:.0%}) × {mat:g} ₸ material" if scrap else "")),
                "sales_at_risk": lost_units * price}

    @staticmethod
    def _alarm(st: dict, node: dict | None, twin: dict | None) -> dict:
        n = lambda x: f"{x:g}"
        parts = [f"{v['label'].lower()} {n(v['value'])} {v['unit']} ({'limit' if v['op'] == '>' else 'minimum'} {n(v['limit'])})"
                 for v in st["violations"]]
        rules = ((node or {}).get("passport") or {}).get("rules", [])
        rule = next((r for r in rules if "остановк" in r.lower()), None)
        action = "Stop the line: the machine passport requires it." if rule else "Check the machine and reduce the load."
        imp = st.get("impact")
        money = f" Losing about {imp['per_hour']:,.0f} ₸ per hour.".replace(",", "\u00a0") if imp else ""
        return {"id": f"{st['node_id']}-{int(time.time() * 1000)}", "ts": st["ts"], "node_id": st["node_id"],
                "node_name": st["name"], "violations": st["violations"], "impact": imp, "action": action, "rule": rule,
                "message": f"{st['name']}: " + ", ".join(parts) + "." + money}

    def snapshot(self) -> dict:
        with self.lock:
            nodes = {k: {**{kk: vv for kk, vv in v.items() if kk != "history"}, "history": list(v["history"])}
                     for k, v in self.nodes.items()}
            return {"nodes": nodes, "alarms": list(self.alarms), "received": self.received, "rejected": self.rejected,
                    "profiles": self.profiles, "canonical": {k: {"label": a, "unit": b} for k, (a, b) in CANONICAL.items()}}
