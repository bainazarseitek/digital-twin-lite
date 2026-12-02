"""Deterministic advisor: recommendations, KPI cards and the owner's morning message.

Everything here is a template filled with figures that engine.py computed. It is the fallback when no Claude
API key is configured, and the fact base that qaztwin.ai is allowed to quote from.
"""
from __future__ import annotations

ACTIONS = {
    "excess_defects": ("Bring press defects back to the norm",
                       "Inspect and replace the mould and punch of the vibropress."),
    "day_tariff": ("Move one curing cycle to the night tariff",
                   "Start one chamber cycle after the night tariff begins."),
    "idle_preheat": ("Stop heating the empty chamber",
                     "Switch the heaters on only when the chamber is loaded."),
}


RULE_WORD = {"excess_defects": "диагностик", "day_tariff": "ночн", "idle_preheat": "холост"}


def tg(x: float | None) -> str:
    return "—" if x is None else f"{x:,.0f}".replace(",", "\u00a0") + "\u00a0₸"


def pct(x: float | None, digits: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{digits}f}%"


def num(x: float | None, digits: int = 0) -> str:
    return "—" if x is None else f"{x:,.{digits}f}".replace(",", "\u00a0")


def _whatif_for(loss_id: str, twin: dict, item: dict) -> dict:
    if loss_id == "excess_defects":
        return {"defect_rate": twin["quality"]["defect_norm"]}
    if loss_id == "day_tariff":
        return {"night_cycles": int(item["inputs"][0]["value"])}
    return {"idle_preheat": False}


def recommendations(twin: dict, analysis: dict) -> list[dict]:
    """One recommendation per loss, ranked by tenge, plus the maintenance warning."""
    out = []
    for it in analysis["losses"]["items"]:
        title, action = ACTIONS.get(it["id"], (it["title"], ""))
        node = next((n for n in twin["nodes"] if n["id"] == it.get("node_id")), None)
        word = RULE_WORD.get(it["id"])  # quote the passport rule that supports this action, if the passport has one
        rule = next((r for r in ((node or {}).get("passport") or {}).get("rules", []) if word and word in r.lower()), None)
        out.append({"id": it["id"], "title": title, "action": action, "saving_month": it["amount"],
                    "priority": it["priority"], "node_id": it.get("node_id"), "node": node["name"] if node else None,
                    "basis": it["formula"], "summary": it["summary"], "whatif": _whatif_for(it["id"], twin, it),
                    "passport_rule": rule,
                    "note": ("In What-if, defects also reduce the output that can be sold, so the profit effect is "
                             "larger than the material loss counted here.") if it["id"] == "excess_defects" else None})
    m = analysis.get("maintenance")
    if m and m["status"] != "ok":
        late = m["status"] == "service_overdue"
        out.append({
            "id": "maintenance", "priority": "Critical" if late else "High", "severity": "critical" if late else "high",
            "node_id": m["node_id"],
            "title": "Press service is overdue" if late else "Press inspection is overdue",
            "action": (f"{num(m['motohours'], 1)} engine hours against a {num(m['interval'])} h interval: "
                       f"the inspection was due at {num(m['diagnostic_at'])} h. "
                       f"{num(m['hours_left'], 1)} h ({num(m['shifts_left'], 1)} shifts) left to the planned service."),
            "saving_month": None, "risk_once": m.get("repair_cost"), "whatif": None,
            "basis": f"{num(m['interval'])} − {num(m['motohours'], 1)} = {num(m['hours_left'], 1)} engine hours to service",
            "summary": m["note"], "passport_rule": None, "note": None, "node": None})
    return out


def kpi_cards(twin: dict, a: dict) -> list[dict]:
    """KPI strip: each card has the value, how it was computed and what it is compared with."""
    cards = []
    unit = twin["product"]["unit"]
    cards.append({"id": "losses", "label": "Losses per month", "value": a["losses"]["total"], "fmt": "tg",
                  "status": "bad" if a["losses"]["total"] > 0 else "ok",
                  "formula": " + ".join(tg(i["amount"]) for i in a["losses"]["items"]),
                  "source": "Sum of the losses found. The one-off repair risk is not included."})
    o = a.get("oee")
    if o:
        cards.append({"id": "oee", "label": "Press OEE", "value": o["oee"], "fmt": "pct",
                      "status": "ok" if o["oee"] >= (o.get("target") or 0) else "warn",
                      "compare": f"target {pct(o.get('target'), 0)}",
                      "formula": f"Availability × Performance × Quality = {o['formula']}",
                      "source": o["note"], "extra": (f"{pct(a['oee_bad_period']['oee'])} in the problem shifts"
                                                    if a.get("oee_bad_period") else None)})
    e = a.get("energy") or {}
    if e.get("available"):
        b = e.get("benchmark_kwh_per_unit")
        cards.append({"id": "energy", "label": f"Energy, kWh/{unit}", "value": e["kwh_per_unit"], "fmt": "num2",
                      "status": "ok" if not b or e["kwh_per_unit"] <= b * 1.05 else "warn",
                      "compare": f"benchmark {num(b, 1)}" if b else None,
                      "formula": f"{num(e['kwh_total'])} kWh ÷ {num(a['totals']['fact'])} {unit}",
                      "source": f"Shift log: line {num(e['kwh_main'])} + chamber {num(e['kwh_steam'])} kWh; "
                                f"cost {tg(e['cost'])}"})
    ec = a.get("economics") or {}
    if ec.get("unit_cost_good"):
        plan = twin["costs"].get("planned_unit_cost")
        cards.append({"id": "unit_cost", "label": f"Cost per good {unit}", "value": ec["unit_cost_good"],
                      "fmt": "tg", "status": "warn" if plan and ec["unit_cost_good"] > plan else "ok",
                      "compare": f"plan {tg(plan)}" if plan else None,
                      "formula": f"{tg(ec['total_cost'])} ÷ {num(ec['good_output'])} good {unit}",
                      "source": "Material + electricity + payroll + indirect costs (derived from the planned unit cost)"})
    m = a.get("maintenance")
    if m:
        cards.append({"id": "maintenance", "label": "Press hours to service", "value": m["hours_left"], "fmt": "num1",
                      "status": "ok" if m["status"] == "ok" else "bad",
                      "compare": f"≈ {num(m['shifts_left'], 1)} shifts" if m.get("shifts_left") is not None else None,
                      "formula": f"{num(m['interval'])} − {num(m['motohours'], 1)}",
                      "source": "Interval from the press passport; engine hours from the parameters sheet, the log or the sensor",
                      "extra": (f"inspection overdue by {num(m['diagnostic_overdue_by'], 1)} h"
                                if m["diagnostic_overdue_by"] > 0 else None)})
    return cards


def morning(twin: dict, a: dict, live: dict | None = None) -> dict:
    """Three lines an owner can read in ten seconds: what was lost, what it costs, what to do today."""
    items = a["losses"]["items"]
    parts = ", ".join(f"{i['title'].lower()} {tg(i['amount'])}" for i in items)
    lines = [f"Last month the plant lost {tg(a['losses']['total'])}: {parts}." if items
             else "No losses above the norm last month."]
    e, o = a.get("energy") or {}, a.get("oee")
    second = []
    if e.get("available"):
        second.append(f"Electricity: {tg(e['cost'])}, {num(e['kwh_per_unit'], 2)} kWh/{twin['product']['unit']}"
                      + (f" against a benchmark of {num(e['benchmark_kwh_per_unit'], 1)}" if e.get("benchmark_kwh_per_unit") else ""))
    if o:
        second.append(f"OEE {pct(o['oee'])}" + (f", {pct(a['oee_bad_period']['oee'])} in the problem shifts "
                                               f"against a {pct(o.get('target'), 0)} target" if a.get("oee_bad_period") else ""))
    if second:
        lines.append(". ".join(second) + ".")
    alarm = next(iter((live or {}).get("alarms") or []), None)
    m = a.get("maintenance")
    if alarm:
        lines.append(f"Right now: {alarm['message']} {alarm['action']}")
    elif m and m["status"] != "ok":
        lines.append(f"Today: the press inspection is {num(m['diagnostic_overdue_by'], 1)} engine hours overdue and "
                     f"service is due in {num(m['hours_left'], 1)} h. Skipping it risks a {tg(m.get('repair_cost'))} repair.")
    elif items:
        lines.append(f"Today: {ACTIONS.get(items[0]['id'], (items[0]['title'],))[0].lower()}, "
                     f"worth {tg(items[0]['amount'])} a month.")
    return {"to": "Owner", "company": twin["company"], "lines": lines, "buttons": ["Got it", "Show me"],
            "note": "Built from the engine's figures, as the owner would get it in a messenger."}
