"""Deterministic calculation engine. No LLM here: every tenge, kWh and % is computed by these formulas.

Conventions: rates are fractions (0.07 = 7 %), money is tenge, energy is kWh.
Every result that the UI shows carries a `formula` string and `inputs` with their `source`
(sheet!cell or log rows), so a user can click a number and see where it came from.
"""
from __future__ import annotations

import math
import re
from typing import Any

from .importer import ParsedParams

DEFAULTS = {  # used only when a value is missing in the uploaded data; each use is reported as an assumption
    "shifts_per_day": 2, "shift_hours": 8, "working_days": 22, "first_shift_start": 8,
    "tariff_day_hours": (7, 23), "tariff_night_hours": (23, 7), "defect_norm": 0.02,
}


def _v(p: ParsedParams, key: str, default: Any = None) -> Any:
    s = p.values.get(key)
    return s.value if s is not None else default


def _src(p: ParsedParams, key: str) -> str:
    s = p.values.get(key)
    return s.source if s is not None else "default value"


def _is_night(hour: int, night: tuple[int, int]) -> bool:
    a, b = night
    h = hour % 24
    return (h >= a or h < b) if a > b else (a <= h < b)


def night_fraction_by_shift(shifts: int, shift_hours: float, start: int, night: tuple[int, int]) -> list[float]:
    """Share of each shift's hours that falls into the night tariff zone."""
    out = []
    for i in range(int(shifts)):
        s = start + i * int(shift_hours)
        hours = [s + k for k in range(int(shift_hours))]
        out.append(sum(_is_night(h, night) for h in hours) / len(hours) if hours else 0.0)
    return out


def night_zone_hours(night: tuple[int, int]) -> int:
    a, b = night
    return (b - a) % 24


# ---------------------------------------------------------------- twin

def build_twin(params: ParsedParams, log: dict | None, benchmarks: dict | None = None,
               industry: str = "concrete_jbi") -> dict:
    """Assemble the plant model (the "twin") from imported parameters and the shift log."""
    assumptions: list[str] = []

    def val(key: str, cast=float):
        x = _v(params, key)
        if x is None and key in DEFAULTS:
            assumptions.append(f"{key}: default value {DEFAULTS[key]} was used")
            x = DEFAULTS[key]
        return cast(x) if x is not None else None

    bench = (benchmarks or {}).get("industries", {}).get(industry, {})
    night = tuple(_v(params, "tariff_night_hours", DEFAULTS["tariff_night_hours"]))
    twin = {
        "company": re.sub(r"^ЭТАЛОННЫЙ КЕЙС:\s*", "", params.title or "Plant").strip(),
        "industry": industry,
        "schedule": {
            "shifts_per_day": val("shifts_per_day", int), "shift_hours": val("shift_hours"),
            "working_days": val("working_days", int), "first_shift_start": DEFAULTS["first_shift_start"],
        },
        "tariff": {"day": val("tariff_day"), "night": val("tariff_night"), "night_hours": list(night)},
        "product": {"nominal_output_day": val("nominal_output_day"), "price": val("price"), "unit": "m²"},
        "costs": {"material": val("material_cost"), "payroll_month": val("payroll_month"),
                  "planned_unit_cost": val("planned_unit_cost"), "staff": val("staff"), "avg_salary": _v(params, "avg_salary"),
                  "repair_cost": val("repair_cost")},
        "quality": {"defect_norm": val("defect_norm"), "defect_actual": val("defect_actual")},
        "nodes": [dict(n, mode="manual") for n in params.nodes],
        "benchmark": bench,
        "sources": {k: s.source for k, s in params.values.items()},
        "assumptions": assumptions,
    }
    press = next((n for n in twin["nodes"] if n["kind"] == "press"), None)
    if press is not None:
        press.setdefault("maintenance_interval_h", bench.get("maintenance_interval_motohours"))
        press["motohours"] = _v(params, "press_motohours")
    # the product unit follows the main machine's rate (m²/h → m², pcs/h → pcs); the data pack is m²
    if press is not None and "/" in str(press.get("unit") or ""):
        twin["product"]["unit"] = press["unit"].split("/")[0]
    return twin


def _node(twin: dict, kind: str) -> dict | None:
    return next((n for n in twin["nodes"] if n["kind"] == kind), None)


# ---------------------------------------------------------------- month facts from the log

def log_totals(twin: dict, log: dict | None) -> dict:
    recs = (log or {}).get("records", [])
    sch = twin["schedule"]
    if not recs:  # no log uploaded: fall back to nominal values so the twin still works
        days = sch["working_days"] or 0
        out = (twin["product"]["nominal_output_day"] or 0) * days
        d = twin["quality"]["defect_actual"] or twin["quality"]["defect_norm"] or 0
        return {"shifts": 0, "days": days, "plan": out, "fact": out, "defect": out * d, "energy_main": None,
                "energy_steam": None, "idle_h": None, "motohours_last": None, "motohours_first": None,
                "from_log": False}
    s = lambda k: sum(r[k] or 0 for r in recs)
    mh = [r["motohours"] for r in recs if r["motohours"] is not None]
    return {
        "shifts": len(recs), "days": len({r["date"] for r in recs}),
        "plan": s("plan"), "fact": s("fact"), "defect": s("defect"),
        "energy_main": s("energy_main") if any(r["energy_main"] is not None for r in recs) else None,
        "energy_steam": s("energy_steam") if any(r["energy_steam"] is not None for r in recs) else None,
        "idle_h": s("idle_h") if any(r["idle_h"] is not None for r in recs) else None,
        "motohours_last": max(mh) if mh else None, "motohours_first": min(mh) if mh else None,
        "from_log": True,
    }


# ---------------------------------------------------------------- losses

def _fmt(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def loss_excess_defects(twin: dict, log: dict | None) -> dict | None:
    """Defects above the norm, valued at material cost (materials are 100 % lost on scrap)."""
    norm, mat = twin["quality"]["defect_norm"], twin["costs"]["material"]
    u = twin["product"].get("unit") or "m²"
    recs = (log or {}).get("records", [])
    if norm is None or mat is None or not recs:
        return None
    bad = [(r, r["defect"] - norm * r["fact"]) for r in recs if r["defect"] - norm * r["fact"] > 1e-9]
    if not bad:
        return None
    excess = sum(e for _, e in bad)
    amount = excess * mat
    rows = [r["row"] for r, _ in bad]
    rate = sum(r["defect"] for r, _ in bad) / sum(r["fact"] for r, _ in bad)
    notes = sorted({r["note"] for r, _ in bad if r["note"]})
    return {
        "id": "excess_defects", "title": "Defects above the norm", "node_kind": "press", "category": "Quality",
        "amount": amount, "priority": "Critical", "severity": "critical",
        "summary": f"{len(bad)} shifts at {rate:.1%} defects against a {norm:.0%} norm: {excess:.0f} {u} above the norm",
        "formula": f"Σ over shifts (defects − {norm:.0%} × actual output) × {_fmt(mat)} ₸/{u} = {excess:.1f} {u} × {_fmt(mat)} ₸",
        "inputs": [
            {"name": "Shifts above the norm", "value": len(bad), "source": f"{log['sheet']}!rows {rows[0]}–{rows[-1]}"},
            {"name": f"Defects above the norm, {u}", "value": round(excess, 2), "source": "computed from the shift log"},
            {"name": "Defect norm", "value": norm, "source": twin["sources"].get("defect_norm", "benchmark")},
            {"name": f"Material, ₸/{u}", "value": mat, "source": twin["sources"].get("material_cost", "")},
        ],
        "evidence": notes, "dates": [bad[0][0]["date"], bad[-1][0]["date"]],
    }


def loss_idle_preheat(twin: dict, totals: dict) -> dict | None:
    """Steam chamber heated with no load: idle hours × heater power × day tariff."""
    steam, t_day = _node(twin, "steam"), twin["tariff"]["day"]
    if steam is None or t_day is None:
        return None
    if totals.get("idle_h"):
        hours, src = totals["idle_h"], "shift log, column «Холостой прогрев (ч)»"
    elif steam.get("idle_preheat_h_day"):
        hours, src = steam["idle_preheat_h_day"] * twin["schedule"]["working_days"], steam["source"]
    else:
        return None
    kwh = hours * steam["power_kw"]
    amount = kwh * t_day
    return {
        "id": "idle_preheat", "title": f"{steam['name']} heated while empty", "node_kind": "steam",
        "category": "Energy", "amount": amount, "priority": "High", "severity": "high",
        "summary": f"The chamber heats with no load for {hours:g} h a month: {_fmt(kwh)} kWh",
        "formula": f"{hours:g} h × {steam['power_kw']:g} kW × {t_day:g} ₸/kWh",
        "inputs": [
            {"name": "Idle heating, h/month", "value": hours, "source": src},
            {"name": "Heater power, kW", "value": steam["power_kw"], "source": steam["source"]},
            {"name": "Day tariff, ₸/kWh", "value": t_day, "source": twin["sources"].get("tariff_day", "")},
        ],
        "evidence": [],
    }


def movable_cycles(twin: dict) -> int:
    """How many steam cycles per day fit entirely into the night tariff zone."""
    steam = _node(twin, "steam")
    if not steam or not steam.get("cycle_hours"):
        return 0
    fit = int(night_zone_hours(tuple(twin["tariff"]["night_hours"])) // steam["cycle_hours"])
    return max(0, min(fit, int(steam.get("cycles_per_day") or 0)))


def loss_day_tariff(twin: dict) -> dict | None:
    """Steam cycles that run in the day zone although they fit into the night zone."""
    steam, t = _node(twin, "steam"), twin["tariff"]
    n = movable_cycles(twin)
    if steam is None or not n or t["day"] is None or t["night"] is None or t["day"] <= t["night"]:
        return None
    days = twin["schedule"]["working_days"]
    kwh_cycle = steam.get("kwh_per_cycle") or steam["cycle_hours"] * steam["power_kw"]
    kwh = n * kwh_cycle * days
    amount = kwh * (t["day"] - t["night"])
    return {
        "id": "day_tariff", "title": "Curing on the day tariff" if steam["name"] == "Curing chamber" else f"{steam['name']} on the day tariff", "node_kind": "steam",
        "category": "Energy", "amount": amount, "priority": "High", "severity": "high",
        "summary": f"{n} of {steam.get('cycles_per_day')} curing cycles fits into the night tariff zone "
                   f"({t['night']:g} instead of {t['day']:g} ₸/kWh)",
        "formula": f"{n} × {kwh_cycle:g} kWh × {days} days × ({t['day']:g} − {t['night']:g}) ₸/kWh",
        "inputs": [
            {"name": "Cycles that fit into the night zone", "value": n,
             "source": f"night zone {night_zone_hours(tuple(t['night_hours']))} h ÷ cycle {steam['cycle_hours']:g} h"},
            {"name": "kWh per cycle", "value": kwh_cycle, "source": steam["source"]},
            {"name": "Working days", "value": days, "source": twin["sources"].get("working_days", "")},
            {"name": "Day tariff", "value": t["day"], "source": twin["sources"].get("tariff_day", "")},
            {"name": "Night tariff", "value": t["night"], "source": twin["sources"].get("tariff_night", "")},
        ],
        "evidence": [],
    }


def compute_losses(twin: dict, log: dict | None) -> dict:
    totals = log_totals(twin, log)
    items = [x for x in (loss_excess_defects(twin, log), loss_day_tariff(twin), loss_idle_preheat(twin, totals)) if x]
    items.sort(key=lambda x: -x["amount"])
    for it in items:
        node = _node(twin, it["node_kind"])
        it["node_id"] = node["id"] if node else None
    return {"items": items, "total": sum(x["amount"] for x in items)}


# ---------------------------------------------------------------- KPIs

def energy(twin: dict, totals: dict) -> dict:
    t, sch = twin["tariff"], twin["schedule"]
    main, steam = totals.get("energy_main"), totals.get("energy_steam")
    if main is None and steam is None:
        return {"available": False}
    nf = night_fraction_by_shift(sch["shifts_per_day"], sch["shift_hours"], sch["first_shift_start"],
                                 tuple(t["night_hours"]))
    night_share = sum(nf) / len(nf) if nf else 0.0
    main = main or 0.0
    steam = steam or 0.0
    main_night = main * night_share
    cost = (main - main_night) * t["day"] + main_night * t["night"] + steam * t["day"]
    total = main + steam
    fact = totals["fact"] or 0
    return {
        "available": True, "kwh_main": main, "kwh_steam": steam, "kwh_total": total,
        "kwh_per_unit": total / fact if fact else None, "cost": cost,
        "cost_per_unit": cost / fact if fact else None, "avg_tariff": cost / total if total else None,
        "night_share_main": night_share,
        "benchmark_kwh_per_unit": twin["benchmark"].get("specific_energy_kwh_per_m2"),
        "note": "Curing is priced at the day tariff (both cycles run in the daytime in the data pack)",
    }


def oee(twin: dict, log: dict | None, records: list[dict] | None = None) -> dict | None:
    """OEE of the press = availability × performance × quality, computed from the shift log."""
    press = _node(twin, "press")
    recs = records if records is not None else (log or {}).get("records", [])
    if press is None or not press.get("throughput") or not recs:
        return None
    sh = twin["schedule"]["shift_hours"]
    planned_h = len(recs) * sh
    mh = [r["motohours"] for r in recs if r["motohours"] is not None]
    run_h = min(planned_h, (max(mh) - min(mh)) + sh) if len(mh) == len(recs) and len(mh) > 1 else planned_h
    fact, defect = sum(r["fact"] for r in recs), sum(r["defect"] for r in recs)
    a = run_h / planned_h if planned_h else 0
    p = min(1.0, fact / (run_h * press["throughput"])) if run_h else 0
    q = (fact - defect) / fact if fact else 0
    factors = {"Availability": a, "Performance": p, "Quality": q}
    return {"availability": a, "performance": p, "quality": q, "oee": a * p * q,
            "weakest": min(factors, key=factors.get),
            "target": (twin["benchmark"].get("target_oee_pct") or 0) / 100 or None,
            "formula": f"{a:.1%} × {p:.1%} × {q:.1%}", "run_hours": run_h, "planned_hours": planned_h,
            "note": "Availability from the engine-hour counter; performance against the passport rate of "
                    f"{press['throughput']:g} {press.get('unit', '')}"}


def utilization(twin: dict, totals: dict) -> list[dict]:
    """Load of each node vs its capacity; the most loaded node is the bottleneck."""
    sch = twin["schedule"]
    days = totals["days"] or sch["working_days"]
    hours_day = sch["shifts_per_day"] * sch["shift_hours"]
    out_day = (totals["fact"] / days) if days else 0
    pu = twin["product"].get("unit") or "m²"
    res = []
    for n in twin["nodes"]:
        u, basis = None, ""
        if n.get("unit") in (f"{pu}/h", "м²/ч" if pu == "m²" else "") and n.get("throughput") and n["kind"] != "steam":
            u = out_day / (n["throughput"] * hours_day)
            basis = f"{out_day:.0f} {pu}/day ÷ ({n['throughput']:g} {pu}/h × {hours_day:g} h)"
        elif n["kind"] == "steam" and n.get("cycle_hours"):
            idle = (totals.get("idle_h") or 0) / days if days else (n.get("idle_preheat_h_day") or 0)
            busy = (n.get("cycles_per_day") or 0) * n["cycle_hours"] + idle
            u, basis = busy / 24, f"{busy:g} h busy out of 24 h"
        elif n["kind"] == "mixer" and n.get("throughput") and n.get("unit") == "m³/h" and pu == "m²":
            m3 = out_day * 0.06  # 60 mm paving tile → 0.06 m³ of concrete per m² (assumption, shown in UI)
            u = m3 / (n["throughput"] * hours_day)
            basis = f"{m3:.0f} m³/day (60 mm tile) ÷ ({n['throughput']:g} m³/h × {hours_day:g} h), an estimate"
        res.append({"node_id": n["id"], "name": n["name"], "utilization": u, "basis": basis})
    flow = [r for r in res if r["utilization"] is not None and
            next(n for n in twin["nodes"] if n["id"] == r["node_id"])["kind"] != "steam"]
    if flow:
        top = max(flow, key=lambda r: r["utilization"])
        for r in res:
            r["bottleneck"] = r["node_id"] == top["node_id"]
    return res


def maintenance(twin: dict, log: dict | None, live_motohours: float | None = None) -> dict | None:
    press = _node(twin, "press")
    if press is None:
        return None
    interval = press.get("maintenance_interval_h")
    recs = (log or {}).get("records", [])
    current = live_motohours or press.get("motohours") or max(
        (r["motohours"] for r in recs if r["motohours"] is not None), default=None)
    if not interval or current is None:
        return None
    diag = press.get("diagnostic_at_h") or interval - 20
    sh = twin["schedule"]["shift_hours"]
    per_shift = sh
    mh = [r["motohours"] for r in recs if r["motohours"] is not None]
    if len(mh) > 1:
        per_shift = (mh[-1] - mh[0]) / (len(mh) - 1)
    left = interval - current
    status = "ok" if current < diag else ("diagnostic_overdue" if left > 0 else "service_overdue")
    return {"node_id": press["id"], "motohours": current, "interval": interval, "diagnostic_at": diag,
            "hours_left": left, "shifts_left": left / per_shift if per_shift else None,
            "days_left": left / (per_shift * twin["schedule"]["shifts_per_day"]) if per_shift else None,
            "diagnostic_overdue_by": max(0.0, current - diag), "status": status,
            "repair_cost": twin["costs"].get("repair_cost"),
            "note": "The one-off risk of an unplanned repair is not part of the monthly losses"}


# ---------------------------------------------------------------- unit economics and what-if

def fixed_costs(twin: dict, totals: dict, en: dict) -> dict:
    """Split the planned unit cost into materials, payroll, energy and the rest (indirect, treated as fixed)."""
    c, plan = twin["costs"], totals["plan"] or totals["fact"]
    payroll = c["payroll_month"] or 0
    indirect = 0.0
    if c.get("planned_unit_cost") and plan:
        e_cost = en["cost"] if en.get("available") else 0.0
        indirect = max(0.0, c["planned_unit_cost"] * plan - (c["material"] or 0) * plan - payroll - e_cost)
    return {"payroll": payroll, "indirect": indirect, "total": payroll + indirect,
            "note": "Indirect = planned unit cost × planned output − material − payroll − energy"}


def economics(twin: dict, totals: dict, en: dict) -> dict:
    price, mat = twin["product"]["price"] or 0, twin["costs"]["material"] or 0
    fact, good = totals["fact"], totals["fact"] - totals["defect"]
    fx = fixed_costs(twin, totals, en)
    e_cost = en["cost"] if en.get("available") else 0.0
    revenue, materials = good * price, fact * mat
    cost = materials + e_cost + fx["total"]
    return {"revenue": revenue, "materials": materials, "energy": e_cost, "payroll": fx["payroll"],
            "indirect": fx["indirect"], "total_cost": cost, "profit": revenue - cost,
            "margin": (revenue - cost) / revenue if revenue else None,
            "unit_cost_good": cost / good if good else None, "good_output": good, "output": fact,
            "defect_rate": totals["defect"] / fact if fact else None}


WHATIF_DEFAULTS = {"material_price_pct": 0.0, "price_pct": 0.0, "volume_pct": 0.0, "shifts": None,
                   "downtime_h_day": 0.0, "defect_rate": None, "night_cycles": 0, "idle_preheat": True,
                   "tariff_day": None, "tariff_night": None, "press_count": 1}


def whatif(twin: dict, log: dict | None, params: dict | None = None) -> dict:
    """Recalculate the month for a scenario. With default params it reproduces the current state."""
    p = {**WHATIF_DEFAULTS, **{k: v for k, v in (params or {}).items() if v is not None}}
    totals = log_totals(twin, log)
    en0 = energy(twin, totals)
    sch, t = twin["schedule"], twin["tariff"]
    t_day = float(p["tariff_day"] or t["day"] or 0)
    t_night = float(p["tariff_night"] or t["night"] or 0)
    base_shifts = sch["shifts_per_day"]
    shifts = int(p["shifts"] or base_shifts)
    days = sch["working_days"]
    press, steam = _node(twin, "press"), _node(twin, "steam")
    base_out_day = totals["fact"] / (totals["days"] or days) if totals["fact"] else (twin["product"]["nominal_output_day"] or 0)
    defect0 = totals["defect"] / totals["fact"] if totals["fact"] else (twin["quality"]["defect_norm"] or 0)
    defect = defect0 if p["defect_rate"] is None else float(p["defect_rate"])

    hours = max(0.0, shifts * sch["shift_hours"] - float(p["downtime_h_day"]))
    demand = base_out_day * (1 + float(p["volume_pct"]) / 100)
    capacity = hours * press["throughput"] * max(1, int(p["press_count"])) if press and press.get("throughput") else math.inf
    out_day = min(demand, capacity)
    output = out_day * days
    good = output * (1 - defect)

    price = (twin["product"]["price"] or 0) * (1 + float(p["price_pct"]) / 100)
    mat = (twin["costs"]["material"] or 0) * (1 + float(p["material_price_pct"]) / 100)

    # energy: line energy scales with output; steam cycles are fixed per day
    kwh_main_unit = (en0["kwh_main"] / totals["fact"]) if en0.get("available") and totals["fact"] else 0.0
    nf = night_fraction_by_shift(shifts, sch["shift_hours"], sch["first_shift_start"], tuple(t["night_hours"]))
    night_share = sum(nf) / len(nf) if nf else 0.0
    kwh_main = kwh_main_unit * output
    e_main = kwh_main * ((1 - night_share) * t_day + night_share * t_night)
    e_steam = kwh_idle = 0.0
    cycles = 0
    if steam:
        cycles = int(steam.get("cycles_per_day") or 0)
        kwh_cycle = steam.get("kwh_per_cycle") or (steam.get("cycle_hours") or 0) * steam["power_kw"]
        n_night = max(0, min(int(p["night_cycles"]), movable_cycles(twin)))
        e_steam = days * kwh_cycle * ((cycles - n_night) * t_day + n_night * t_night)
        if p["idle_preheat"]:
            idle_day = ((totals.get("idle_h") or 0) / (totals["days"] or days)) if totals.get("idle_h") else (steam.get("idle_preheat_h_day") or 0)
            kwh_idle = idle_day * days * steam["power_kw"]
            e_steam += kwh_idle * t_day
    e_cost = e_main + e_steam

    fx = fixed_costs(twin, totals, en0)
    payroll = fx["payroll"] * shifts / base_shifts
    fixed = payroll + fx["indirect"]
    materials = output * mat
    revenue = good * price
    cost = materials + e_cost + fixed
    var_unit = mat + (e_cost / output if output else 0)
    contrib = price * (1 - defect) - var_unit
    return {
        "params": p, "output": output, "good_output": good, "defect_rate": defect,
        "revenue": revenue, "materials": materials, "energy": e_cost, "payroll": payroll,
        "indirect": fx["indirect"], "total_cost": cost, "profit": revenue - cost,
        "margin": (revenue - cost) / revenue if revenue else None,
        "unit_cost": cost / good if good else None,
        "break_even_units": fixed / contrib if contrib > 0 else None,
        "break_even_share": (fixed / contrib) / output if contrib > 0 and output else None,
        "capacity_day": None if capacity is math.inf else capacity, "demand_day": demand,
        "capacity_limited": demand > capacity + 1e-9,
        "press_utilization": out_day / (press["throughput"] * shifts * sch["shift_hours"]) if press and press.get("throughput") else None,
        "kwh_per_unit": ((kwh_main + days * cycles * (steam.get("kwh_per_cycle") or 0) + kwh_idle) / output) if steam and output else None,
    }


def recent_defect_rate(twin: dict, log: dict | None, last: int = 10) -> float:
    """Defect rate of the latest shifts: what the plant gets next month if nothing changes."""
    recs = (log or {}).get("records", [])[-last:]
    fact = sum(r["fact"] for r in recs)
    return sum(r["defect"] for r in recs) / fact if fact else (twin["quality"]["defect_norm"] or 0)


def optimize(twin: dict, log: dict | None, demand_pct: float = 0.0, service_cost: float = 0.0) -> dict:
    """Search every combination of the levers the plant controls and rank the plans by monthly profit.

    Levers: steam cycles moved to the night zone, idle preheat on/off, service the press now or later,
    number of shifts, and volume up to the demand the user allows. Each plan is one what-if run.
    """
    norm = twin["quality"]["defect_norm"] or 0
    drift = recent_defect_rate(twin, log)
    base = whatif(twin, log, {"defect_rate": drift})
    volumes = sorted({0.0, float(demand_pct)} | ({demand_pct / 2} if demand_pct else set()))
    plans, considered = [], 0
    for nc in range(movable_cycles(twin) + 1):
        for idle in (True, False):
            for service in (False, True):
                for shifts in (1, 2, 3):
                    for vol in volumes:
                        params = {"night_cycles": nc, "idle_preheat": idle, "shifts": shifts, "volume_pct": vol,
                                  "defect_rate": norm if service else drift}
                        r = whatif(twin, log, params)
                        considered += 1
                        if r["capacity_limited"]:
                            continue  # the press cannot make this volume in these shifts
                        profit = r["profit"] - (service_cost if service else 0)
                        steps = []
                        if service:
                            steps.append(f"Service the press now (defects {drift:.1%} → {norm:.0%})")
                        if nc:
                            steps.append(f"Move {nc} curing cycle to the night tariff")
                        if not idle:
                            steps.append("Stop heating the chamber while it is empty")
                        if shifts != twin["schedule"]["shifts_per_day"]:
                            steps.append(f"Run {shifts} shift{'s' if shifts != 1 else ''} a day")
                        if vol:
                            steps.append(f"Raise output by {vol:g}%")
                        plans.append({"params": params, "profit": profit, "delta": profit - base["profit"],
                                      "steps": steps or ["Change nothing"], "service": service,
                                      "unit_cost": r["unit_cost"], "output": r["output"]})
    plans.sort(key=lambda x: -x["profit"])
    return {"considered": considered, "evaluated": len(plans), "baseline_profit": base["profit"], "drift_defect_rate": drift,
            "top": plans[:3], "service_cost": service_cost, "demand_pct": demand_pct,
            "note": "This is a forecast for next month, not the loss already incurred. The baseline is \"change nothing\": "
                    f"defects stay at the level of the latest shifts ({drift:.1%}) all month. Defects here reduce the output "
                    "that can be sold (lost revenue), while reference sheet 5 counts material only, so the effect is larger "
                    "than the losses found. The cost of the service is included when you enter it."}


def capex(twin: dict, log: dict | None, price_tg: float, demand_pct: float = 0.0) -> dict:
    """Should the plant buy a second press? Compare profit with 1 and 2 presses at the same demand."""
    one = whatif(twin, log, {"volume_pct": demand_pct})
    two = whatif(twin, log, {"volume_pct": demand_pct, "press_count": 2})
    gain = two["profit"] - one["profit"]
    press = _node(twin, "press")
    return {"gain_month": gain, "payback_months": (price_tg / gain) if gain > 1 else None,
            "press_utilization": one["press_utilization"], "capacity_day": one["capacity_day"],
            "demand_day": one["demand_day"], "limited_now": one["capacity_limited"],
            "worth_it": gain > 1,
            "verdict": (f"A second press pays back in {price_tg / gain:.1f} months." if gain > 1 else
                        f"A second press adds no profit: the current one runs at {one['press_utilization']:.0%}, "
                        f"and its capacity of {one['capacity_day']:.0f} {twin['product']['unit']}/day covers the demand of "
                        f"{one['demand_day']:.0f}. Fix the losses first."),
            "node": press["name"] if press else None}


# ---------------------------------------------------------------- other industries (no reference answer)

def analyze_metal(log: dict, bench: dict, tariff: float | None = None) -> dict:
    recs = log["records"]
    areas: dict[str, dict] = {}
    for r in recs:
        a = areas.setdefault(r["area"], {"area": r["area"], "equipment": r["equipment"], "run_h": 0, "idle_h": 0,
                                         "output_t": 0, "scrap_kg": 0, "kwh": 0, "reasons": []})
        a["run_h"] += r["run_h"] or 0
        a["idle_h"] += r["idle_h"] or 0
        a["output_t"] += r["output_t"] or 0
        a["scrap_kg"] += r["scrap_kg"] or 0
        a["kwh"] += (r["power_kw"] or 0) * (r["run_h"] or 0)
        if (r["idle_h"] or 0) > 0 and r["reason"]:
            a["reasons"].append({"reason": r["reason"], "hours": r["idle_h"], "date": r["date"]})
    norm = (bench.get("defect_rate_norm_pct") or 0) / 100
    for a in areas.values():
        tot = a["run_h"] + a["idle_h"]
        a["availability"] = a["run_h"] / tot if tot else None
        a["scrap_rate"] = a["scrap_kg"] / (a["output_t"] * 1000) if a["output_t"] else None
        a["kwh_per_t"] = a["kwh"] / a["output_t"] if a["output_t"] else None
        a["scrap_above_norm"] = a["scrap_rate"] is not None and a["scrap_rate"] > norm
        a["idle_cost"] = a["idle_h"] * (recs[0]["power_kw"] or 0) * tariff if tariff else None
    reasons = sorted((x | {"area": a["area"]} for a in areas.values() for x in a["reasons"]), key=lambda x: -x["hours"])
    idle_total = sum(a["idle_h"] for a in areas.values())
    cum = 0.0
    for x in reasons:
        cum += x["hours"]
        x["cum_share"] = cum / idle_total if idle_total else None
    worst = max(areas.values(), key=lambda a: a["idle_h"])
    return {"areas": list(areas.values()), "reasons": reasons, "idle_total_h": idle_total,
            "worst_area": worst["area"], "worst_share": worst["idle_h"] / idle_total if idle_total else None,
            "benchmark": bench, "days": len({r["date"] for r in recs}),
            "note": "Energy = rated power × running hours (there are no meters). Prices, tariff and payroll are entered by hand."}


def analyze_mill(log: dict, bench: dict, tariff: float | None = None, flour_price: float | None = None) -> dict:
    y_norm = (bench.get("flour_yield_norm_pct") or 0) / 100
    e_norm = bench.get("specific_energy_kwh_per_ton")
    days = []
    for r in log["records"]:
        g = r["grain_t"] or 0
        flour = (r["flour_top_t"] or 0) + (r["flour_first_t"] or 0)
        y = flour / g if g else None
        e = (r["energy_kwh"] or 0) / g if g else None
        d = {"date": r["date"], "line": r["line"], "grain_t": g, "flour_t": flour, "yield": y, "kwh_per_t": e,
             "yield_gap_t": max(0.0, (y_norm - y) * g) if y is not None and y_norm else 0.0,
             "excess_kwh": max(0.0, (e - e_norm) * g) if e is not None and e_norm else 0.0}
        d["anomaly"] = d["yield_gap_t"] > 1e-6 and d["excess_kwh"] > 1e-6
        d["loss"] = ((d["yield_gap_t"] * flour_price) if flour_price else 0) + ((d["excess_kwh"] * tariff) if tariff else 0)
        days.append(d)
    g = sum(d["grain_t"] for d in days)
    return {"days": days, "yield": sum(d["flour_t"] for d in days) / g if g else None,
            "kwh_per_t": sum((r["energy_kwh"] or 0) for r in log["records"]) / g if g else None,
            "yield_norm": y_norm, "kwh_norm": e_norm, "excess_kwh": sum(d["excess_kwh"] for d in days),
            "yield_gap_t": sum(d["yield_gap_t"] for d in days), "priced": bool(flour_price or tariff),
            "loss": sum(d["loss"] for d in days), "benchmark": bench,
            "note": "Yield = (top-grade + first-grade flour) ÷ grain. Enter the flour price and the tariff to see tenge."}


# ---------------------------------------------------------------- full analysis

def reference_check(losses: dict, reference: list[dict] | None, tol: float = 0.05) -> dict | None:
    """Compare our losses with the reference sheet (sheet 5) when it was uploaded."""
    if not reference:
        return None
    key = {"excess_defects": "брак", "idle_preheat": "холост", "day_tariff": "ночн"}
    rows = []
    for it in losses["items"]:
        ref = next((r for r in reference if key[it["id"]] in r["label"].lower()
                    and "итого" not in r["label"].lower() and "справочно" not in r["label"].lower()), None)
        if ref:
            d = (it["amount"] - ref["value"]) / ref["value"]
            rows.append({"id": it["id"], "title": it["title"], "ours": it["amount"], "reference": ref["value"],
                         "delta": d, "ok": abs(d) <= tol, "source": ref["source"]})
    tot = next((r for r in reference if "итого" in r["label"].lower()), None)
    ref_total = tot["value"] if tot else sum(r["reference"] for r in rows)
    d = (losses["total"] - ref_total) / ref_total if ref_total else 0
    rows.append({"id": "total", "title": "Total", "ours": losses["total"], "reference": ref_total, "delta": d,
                 "ok": abs(d) <= tol, "source": tot["source"] if tot else ""})
    return {"rows": rows, "ok": all(r["ok"] for r in rows), "tolerance": tol}


def analyze(twin: dict, log: dict | None, reference: list[dict] | None = None) -> dict:
    totals = log_totals(twin, log)
    en = energy(twin, totals)
    losses = compute_losses(twin, log)
    recs = (log or {}).get("records", [])
    bad_rows = set()
    d = next((x for x in losses["items"] if x["id"] == "excess_defects"), None)
    if d:
        norm = twin["quality"]["defect_norm"]
        bad_rows = {r["row"] for r in recs if r["defect"] - norm * r["fact"] > 1e-9}
    return {
        "totals": totals, "energy": en, "losses": losses,
        "oee": oee(twin, log),
        "oee_bad_period": oee(twin, log, [r for r in recs if r["row"] in bad_rows]) if bad_rows else None,
        "utilization": utilization(twin, totals),
        "maintenance": maintenance(twin, log),
        "economics": economics(twin, totals, en),
        "baseline": whatif(twin, log, {}),
        "reference": reference_check(losses, reference),
    }


# ---------------------------------------------------------------- day-by-day history

def _forecast(vals: list[float], share: bool, window: int = 5, ahead: int = 5) -> dict:
    """Straight-line trend over the last `window` days, carried `ahead` working days. Deliberately simple:
    the method, the window and the fit error are returned with the numbers so nobody mistakes it for a promise."""
    ys = vals[-window:]
    n = len(ys)
    xs = list(range(n))
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs) or 1.0
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    a = my - b * mx
    rmse = (sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys)) / n) ** 0.5
    lo = 0.0
    hi = 1.0 if share else float("inf")
    pts = [min(hi, max(lo, a + b * (n - 1 + k))) for k in range(1, ahead + 1)]
    return {"values": pts, "per_day": b, "error": rmse, "days_ahead": ahead,
            "method": f"straight line through the last {n} days, ±{rmse:.3g} typical error"}


def trends(twin: dict, log: dict | None) -> dict:
    """Per day from the shift log: output, defect rate, energy per unit; the last day against the day before
    and against the month average. Which direction is "better" is stated per series, not guessed in the UI."""
    recs = (log or {}).get("records", [])
    days: dict[str, dict] = {}
    for r in recs:
        d = days.setdefault(r["date"], {"date": r["date"], "fact": 0.0, "defect": 0.0, "kwh": 0.0, "rows": []})
        d["fact"] += r["fact"]
        d["defect"] += r["defect"]
        d["kwh"] += (r.get("energy_main") or 0) + (r.get("energy_steam") or 0)
        d["rows"].append(r["row"])
    series = sorted(days.values(), key=lambda d: d["date"])
    unit = twin["product"].get("unit") or "m²"
    defs = [("output", f"Output, {unit}/day", "up", lambda d: d["fact"]),
            ("defect_rate", "Defect rate", "down", lambda d: d["defect"] / d["fact"] if d["fact"] else None),
            ("kwh_per_unit", f"Electricity, kWh/{unit}", "down", lambda d: d["kwh"] / d["fact"] if d["fact"] and d["kwh"] else None)]
    out = []
    for key, label, better, f in defs:
        pts = [{"date": d["date"], "value": f(d), "source": f"{log['sheet']}!rows {d['rows'][0]}–{d['rows'][-1]}"}
               for d in series if f(d) is not None]
        if len(pts) < 2:
            continue
        vals = [p["value"] for p in pts]
        last, prev, avg = vals[-1], vals[-2], sum(vals) / len(vals)
        out.append({"id": key, "label": label, "better": better, "points": pts, "last": last, "previous": prev,
                    "average": avg, "delta_previous": last - prev, "delta_average": last - avg,
                    "improved": (last > prev) if better == "up" else (last < prev),
                    "forecast": _forecast(vals, key == "defect_rate")})
    return {"series": out, "days": len(series), "first": series[0]["date"] if series else None,
            "last": series[-1]["date"] if series else None}


# ---------------------------------------------------------------- line balance

def line_balance(twin: dict, log: dict | None, speeds: dict | None = None) -> dict:
    """Rate and time per unit of each stage at the chosen speed (% of rated); the line runs at its slowest stage.

    Only stages whose rate is in product units per hour take part; a concrete mixer in m³/h is converted with the
    60 mm tile assumption already used for its load. Speeds outside 30–130 % of rated are clamped."""
    speeds = speeds or {}
    pu = twin["product"].get("unit") or "m²"
    sch = twin["schedule"]
    hours_day = (sch.get("shifts_per_day") or 2) * (sch.get("shift_hours") or 8)
    totals = log_totals(twin, log) if (log or {}).get("records") else {}
    days = totals.get("days") or sch.get("working_days") or 22
    demand_day = (totals.get("fact") or 0) / days if totals.get("fact") else twin["product"].get("nominal_output_day")
    stages = []
    for n in twin["nodes"]:
        rated, basis = None, ""
        if n.get("throughput") and n.get("unit") == f"{pu}/h":
            rated, basis = float(n["throughput"]), f"rated {n['throughput']:g} {pu}/h"
        elif n.get("throughput") and n["kind"] == "mixer" and n.get("unit") == "m³/h" and pu == "m²":
            rated, basis = n["throughput"] / 0.06, f"{n['throughput']:g} m³/h ÷ 0.06 m³ per m² (60 mm tile, assumed)"
        if rated is None:
            continue
        pct = min(130.0, max(30.0, float(speeds.get(n["id"], 100.0))))
        rate = rated * pct / 100
        stages.append({"node_id": n["id"], "name": n["name"], "rated": rated, "speed_pct": pct, "rate": rate,
                       "seconds_per_unit": 3600 / rate, "basis": basis})
    if not stages:
        return {"available": False, "stages": [], "unit": pu}
    limit = min(stages, key=lambda s: s["rate"])
    for s in stages:
        s["limiting"] = s is limit
        s["load"] = demand_day / (s["rate"] * hours_day) if demand_day else None
    others = [s for s in stages if s is not limit]
    nxt = min(others, key=lambda s: s["rate"]) if others else None
    cap_day = limit["rate"] * hours_day
    return {"available": True, "unit": pu, "stages": stages, "hours_day": hours_day,
            "line_rate": limit["rate"], "limiting": limit["name"], "limiting_id": limit["node_id"],
            "capacity_day": cap_day, "demand_day": demand_day,
            "headroom_pct": (cap_day / demand_day - 1) if demand_day else None,
            "next_limit": nxt["name"] if nxt else None, "next_limit_rate": nxt["rate"] if nxt else None,
            "formula": f"line rate = slowest stage = {limit['name']} {limit['rate']:.0f} {pu}/h; "
                       f"{limit['rate']:.0f} × {hours_day:g} h = {cap_day:.0f} {pu}/day against "
                       f"{demand_day or 0:.0f} {pu}/day made"}
