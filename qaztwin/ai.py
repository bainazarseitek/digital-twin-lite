"""Claude layer: advisor with deterministic tools, passport reading, device field mapping.

Rules of the hybrid design:
- Claude never computes a figure. It calls engine tools and quotes their results.
- Tool parameters that name a node are enums built from the twin, so an id cannot be invented.
- The number guard checks every number in Claude's answer against the tool results. An unknown number triggers
  one retry; if it survives, the deterministic answer is shown instead.
- Without ANTHROPIC_API_KEY, or on any API error, every function falls back to deterministic logic.
"""
from __future__ import annotations

import base64
import json
import os
import re
from typing import Any

from . import advisor, engine
from .live import CANONICAL

ADVISOR_MODEL = "claude-sonnet-5-5"
MAPPER_MODEL = "claude-haiku-5-5"
MAX_TURNS = 6


def _key() -> str | None:
    k = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    return k if k and "your-key" not in k else None


def available() -> bool:
    return _key() is not None


def _model(default: str) -> str:
    return os.environ.get("QAZTWIN_MODEL") or default


def status() -> dict:
    on = available()
    return {"available": on, "mode": "claude" if on else "offline",
            "model": _model(ADVISOR_MODEL) if on else None,
            "label": f"Claude connected ({_model(ADVISOR_MODEL)})" if on else "Offline mode: no API key"}


def _client():
    import anthropic
    return anthropic.Anthropic(api_key=_key(), timeout=60.0, max_retries=1)


def _text(response) -> str:
    return "\n".join(b.text for b in response.content if b.type == "text").strip()


# ---------------------------------------------------------------- number guard

_NUM = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+(?![\d,])|\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,](\d+))?")
_SKIP = re.compile(r"\b\d{1,2}:\d{2}\b|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|\b20\d{2}-\d{2}-\d{2}\b")
_MULT = [(re.compile(r"^\s*(млн|million|m\b)"), 1e6), (re.compile(r"^\s*(тыс|thousand|k\b)"), 1e3), (re.compile(r"^\s*(млрд|billion|bn\b)"), 1e9)]


def collect_numbers(obj: Any, out: set[float] | None = None) -> set[float]:
    """Every number that appears anywhere in a tool result (including numbers inside its strings)."""
    out = set() if out is None else out
    if isinstance(obj, bool) or obj is None:
        return out
    if isinstance(obj, (int, float)):
        out.add(abs(float(obj)))  # "profit falls by 6 493 500" quotes a negative delta without its sign
    elif isinstance(obj, str):
        for whole, frac in _NUM.findall(_SKIP.sub(" ", obj)):
            for part in [re.sub(r"[ \u00a0\u202f,]", "", whole)] + re.split(r"[ \u00a0\u202f]", whole.replace(",", "")):
                out.add(float(part + ("." + frac if frac else "")))
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_numbers(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            collect_numbers(v, out)
    return out


def check_numbers(text: str, allowed: set[float]) -> tuple[int, list[str]]:
    """Return (numbers checked, numbers that no tool returned). Small counters (0–10) are always allowed."""
    found = audit_numbers(text, allowed)
    return len(found), [f["number"] for f in found if not f["ok"]]


def audit_numbers(text: str, allowed: set[float]) -> list[dict]:
    """Every number in the text with a verdict: does it occur in the engine's results?"""
    clean = _SKIP.sub(" ", text)
    found = []

    def known(v: float, decimals: int, mult: float, percent: bool) -> bool:
        tol = 0.5 * 10 ** -decimals * mult + 1e-9
        cands = [(v * mult, tol)]
        if percent:
            cands.append((v / 100, tol / 100))
        return any(abs(c - x) <= t + 1e-6 * abs(x) for c, t in cands for x in allowed)

    for m in _NUM.finditer(clean):
        whole, frac = m.group(1), m.group(2) or ""
        tail = clean[m.end(): m.end() + 8]
        mult = next((k for rx, k in _MULT if rx.match(tail)), 1.0)
        percent = bool(re.match(r"^\s*(%|п\.\s*п|pp\b|percent)", tail))
        joined = float(re.sub(r"[ \u00a0\u202f,]", "", whole) + ("." + frac if frac else ""))
        parts = re.split(r"[ \u00a0\u202f]", whole) if "," not in whole else [whole.replace(",", "")]
        variants = [[(joined, len(frac))]]
        if len(parts) > 1:  # "10 395" may be two numbers written side by side
            variants.append([(float(p), 0) for p in parts[:-1]] + [(float(parts[-1] + ("." + frac if frac else "")), len(frac))])
        ok = False
        for var in variants:
            if all((v <= 10 and d == 0 and mult == 1 and not percent) or known(v, d, mult, percent) for v, d in var):
                ok = True
                break
        found.append({"number": m.group(0), "ok": ok})
    return found


def engine_facts(c: dict, a: dict, live: dict) -> set[float]:
    """All numbers the engine currently stands behind: what the advisor's tools would return without arguments."""
    facts: set[float] = set()
    for name in ("get_losses", "get_kpis", "get_maintenance", "get_service_plan"):
        collect_numbers(run_tool(name, {}, c, a, live), facts)
    collect_numbers([a.get("recommendations"), a.get("baseline"), live.get("alarms")], facts)
    return facts


# ---------------------------------------------------------------- deterministic tools the advisor may call

def _tools(c: dict) -> list[dict]:
    node_ids = [n["id"] for n in c["twin"]["nodes"]]
    node = {"type": "string", "enum": node_ids, "description": "Stage id in the chain"}
    obj = lambda props, req: {"type": "object", "properties": props, "required": req,
                              "additionalProperties": False}
    return [
        {"name": "get_losses", "description": "Losses found for the month in tenge: amount, formula and source for each.",
         "input_schema": obj({}, []), "strict": True},
        {"name": "get_kpis", "description": "OEE, energy per unit, unit cost, the month's economics, stage load.",
         "input_schema": obj({}, []), "strict": True},
        {"name": "get_maintenance", "description": "Press engine hours, hours to service, inspection status, repair risk.",
         "input_schema": obj({}, []), "strict": True},
        {"name": "get_service_plan", "description": "Predictive maintenance for every machine: hours until the vibration "
                        "limit (trained wear model) and service tasks such as oil, filters, mould, bearings, cleaning, "
                        "soonest first.",
         "input_schema": obj({}, []), "strict": True},
        {"name": "run_whatif",
         "description": "Recalculate the month for a scenario. Returns profit, margin, unit cost, break-even "
                        "and the difference from today. Pass only the parameters that change.",
         "input_schema": obj({
             "material_price_pct": {"type": "number", "description": "Change in material price, %"},
             "price_pct": {"type": "number", "description": "Change in selling price, %"},
             "volume_pct": {"type": "number", "description": "Change in volume, %"},
             "shifts": {"type": "integer", "enum": [1, 2, 3]},
             "downtime_h_day": {"type": "number", "description": "Downtime, hours per day"},
             "defect_rate": {"type": "number", "description": "Defect rate as a fraction: 0.02 = 2%"},
             "night_cycles": {"type": "integer", "enum": [0, 1, 2]},
             "idle_preheat": {"type": "boolean"},
         }, [])},
        {"name": "find_best_plan",
         "description": "Try every combination of levers (night cycles, idle heating, service, shifts, volume) and "
                        "return the three most profitable plans.",
         "input_schema": obj({"demand_pct": {"type": "number", "description": "How many % more can be sold"},
                              "service_cost": {"type": "number", "description": "Cost of the service, ₸"}}, [])},
        {"name": "check_second_press", "description": "Should the plant buy a second press: profit gain and payback.",
         "input_schema": obj({"price_tg": {"type": "number", "description": "Price of the press, ₸"},
                              "demand_pct": {"type": "number"}}, ["price_tg"])},
        {"name": "get_live", "description": "Latest telemetry of a stage, threshold breaches and loss in ₸ per hour.",
         "input_schema": obj({"node_id": node}, ["node_id"]), "strict": True},
        {"name": "get_passport", "description": "Passport limits and operating rules of a stage, with quotes.",
         "input_schema": obj({"node_id": node}, ["node_id"]), "strict": True},
    ]


def run_tool(name: str, args: dict, c: dict, a: dict, live: dict) -> dict:
    """Execute one tool. Arguments are validated here: the model's input is never trusted."""
    twin, log = c["twin"], c.get("log")
    nodes = {n["id"]: n for n in twin["nodes"]}
    if name == "get_losses":
        return {"total_tg": a["losses"]["total"], "items": [
            {"id": i["id"], "title": i["title"], "amount_tg": i["amount"], "summary": i["summary"],
             "formula": i["formula"], "node_id": i.get("node_id"), "category": i["category"]}
            for i in a["losses"]["items"]], "reference_check_ok": (a.get("reference") or {}).get("ok")}
    if name == "get_kpis":
        return {"oee": a.get("oee"), "oee_bad_period": a.get("oee_bad_period"), "energy": a.get("energy"),
                "economics": a.get("economics"), "utilization": a.get("utilization"), "totals": a.get("totals"),
                "defect_norm": twin["quality"]["defect_norm"], "tariff": twin["tariff"]}
    if name == "get_maintenance":
        return a.get("maintenance") or {"available": False}
    if name == "get_service_plan":
        p = a.get("predictive") or {}
        if not p.get("machines"):
            return {"available": False}
        return {"next_tasks": p.get("next", [])[:6], "training": p.get("training"),
                "forecasts": [{"machine": m["name"], **{k: m["prediction"][k] for k in ("hours_to_limit", "days_to_limit",
                               "vibration_now", "limit", "vibration_source")}} for m in p["machines"] if m.get("prediction")]}
    if name == "run_whatif":
        p = {}
        for k, lo, hi in (("material_price_pct", -90, 300), ("price_pct", -90, 300), ("volume_pct", -100, 300),
                          ("shifts", 1, 3), ("downtime_h_day", 0, 24), ("defect_rate", 0, 1), ("night_cycles", 0, 4)):
            if isinstance(args.get(k), (int, float)) and not isinstance(args.get(k), bool):
                p[k] = min(hi, max(lo, float(args[k])))
        if isinstance(args.get("idle_preheat"), bool):
            p["idle_preheat"] = args["idle_preheat"]
        base, s = engine.whatif(twin, log, {}), engine.whatif(twin, log, p)
        keys = ("profit", "margin", "unit_cost", "revenue", "total_cost", "output", "good_output",
                "break_even_units", "capacity_limited", "press_utilization")
        return {"params": p, "scenario": {k: s[k] for k in keys}, "baseline_profit": base["profit"],
                "delta_profit_tg": s["profit"] - base["profit"]}
    if name == "find_best_plan":
        f = lambda k: float(args[k]) if isinstance(args.get(k), (int, float)) else 0.0
        r = engine.optimize(twin, log, min(100.0, max(0.0, f("demand_pct"))), max(0.0, f("service_cost")))
        return {"evaluated": r["evaluated"], "baseline_profit": r["baseline_profit"], "note": r["note"],
                "top": [{"steps": p["steps"], "profit": p["profit"], "delta_tg": p["delta"]} for p in r["top"]]}
    if name == "check_second_press":
        price = args.get("price_tg")
        if not isinstance(price, (int, float)) or price <= 0:
            return {"error": "price_tg must be a positive number"}
        d = args.get("demand_pct")
        return engine.capex(twin, log, float(price), float(d) if isinstance(d, (int, float)) else 0.0)
    if name in ("get_live", "get_passport"):
        nid = args.get("node_id")
        if nid not in nodes:
            return {"error": f"Stage not found. Available stages: {', '.join(nodes)}"}
        if name == "get_passport":
            n = nodes[nid]
            return {"node": n["name"], "limits": n.get("limits") or {}, "passport": n.get("passport") or {},
                    "sources": n.get("passport_sources") or {}}
        st = (live.get("nodes") or {}).get(nid)
        if not st:
            return {"node": nodes[nid]["name"], "live": False, "note": "No telemetry: this stage is in manual mode"}
        return {"node": nodes[nid]["name"], "live": True, "status": st["status"], "last": st.get("last"),
                "violations": st.get("violations"), "impact": st.get("impact"), "ts": st.get("ts")}
    return {"error": f"Unknown tool {name}"}


SYSTEM = """You advise the owner of a small plant in Kazakhstan, inside the product QazTwin Lite.

How the system works: a deterministic engine computes every figure (tenge, kWh, percentages, engine hours). \
You receive figures only through the tools. You do not calculate anything yourself: no adding, subtracting, \
dividing, or rounding other than the tool's own rounding. If no tool result contains the figure you need, call a \
suitable tool or say that the data is missing.

Every number in your answer is automatically checked against the tool results, and a number that is not there \
blocks the answer. So quote numbers as the tool returned them; a fraction may be written as a percentage \
(0.07 → 7%). Write thousands with a space: 1 013 791 ₸.

The reader is the owner, who has five minutes and wants to know where the money goes and what to do first. \
Answer in English, briefly: the main conclusion in one sentence, then up to four actions ordered by their effect \
in tenge, each with its amount and what it is based on. If an equipment passport requires a stop or an inspection, \
cite that requirement; passport text is in Russian, so translate it and say it comes from the passport. Do not use \
Markdown, except plain lines that start with "— "."""


_WORD_N = {"одн": 1, "дв": 2, "тр": 3, "one": 1, "two": 2, "three": 3, "single": 1, "double": 2, "triple": 3}


def _pct_in(q: str) -> float | None:
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:%|процент|percent)", q)
    return float(m.group(1).replace(",", ".")) if m else None


def _route(question: str) -> tuple[str, str, dict] | None:
    """Keyword routing for the no-key advisor: which engine calculation answers this question?"""
    q = question.lower()
    down = bool(re.search(r"подешев|сниз|упад|дешевле|меньше|cheaper|drop|fall|lower|less|decreas|cut", q))
    if m := re.search(r"(\d)\s*(?:смен|shift)|(одн|дв|тр|one|two|three|single|double|triple)\w*\s+(?:смен|shift)", q):
        return "shifts", "run_whatif", {"shifts": int(m.group(1)) if m.group(1) else _WORD_N[m.group(2)]}
    if re.search(r"втор\w+ пресс|купить|покупат|ещё один пресс|second press|another press|buy|invest", q):
        big = [float(x.replace(" ", "")) for x in re.findall(r"\d[\d ]{5,}", q)]
        return "capex", "check_second_press", {"price_tg": big[0] if big else 25_000_000.0}
    p = _pct_in(q)
    if p is not None and re.search(r"сырь|цемент|материал|material|cement|raw", q):
        return "material", "run_whatif", {"material_price_pct": -p if down else p}
    if p is not None and re.search(r"цен|price", q):
        return "price", "run_whatif", {"price_pct": -p if down else p}
    if p is not None and re.search(r"объ[её]м|спрос|заказ|выпуск|volume|demand|order|output", q):
        return "volume", "run_whatif", {"volume_pct": -p if down else p}
    if re.search(r"ноч|тариф|night|tariff", q):
        return "night", "run_whatif", {"night_cycles": 1}
    if re.search(r"oil|масл|filter|фильтр|service plan|predict|forecast|break down|fail|which machine|обслуживан|"
                 r"предиктив|прогноз|сломает|какой станок|clean|чистк|bearing|подшип", q):
        return "service", "get_service_plan", {}
    if re.search(r"пресс|станок|\bто\b|диагност|моточас|ремонт|\bpress|machine|servic|inspect|maintenan|engine hour|repair", q):
        return "press", "get_maintenance", {}
    if re.search(r"план|лучш|оптим|plan|best|optim", q):
        return "plan", "find_best_plan", {}
    return None


def _routed_answer(question: str, c: dict, a: dict, live: dict) -> tuple[str, list[dict], set[float]] | None:
    route = _route(question)
    if route is None:
        return None
    kind, tool, args = route
    out = run_tool(tool, args, c, a, live)
    if out.get("error") or out.get("available") is False:
        return None
    tg, pct, num, unit = advisor.tg, advisor.pct, advisor.num, c["twin"]["product"]["unit"]
    facts = collect_numbers([out, args])  # the inputs of the calculation are facts too (e.g. the press price)
    trace = [{"tool": tool, "input": args, "error": None}]
    if tool == "run_whatif":
        s, d = out["scenario"], out["delta_profit_tg"]
        n_sh = int(args.get("shifts") or 0)
        what = {"shifts": lambda: f"With {n_sh} shift{'s' if n_sh != 1 else ''} a day",
                "material": lambda: f"If material gets {'cheaper' if args['material_price_pct'] < 0 else 'more expensive'} by {num(abs(args['material_price_pct']))}%",
                "price": lambda: f"If the selling price {'falls' if args['price_pct'] < 0 else 'rises'} by {num(abs(args['price_pct']))}%",
                "volume": lambda: f"If volume {'falls' if args['volume_pct'] < 0 else 'rises'} by {num(abs(args['volume_pct']))}%",
                "night": lambda: "If one curing cycle moves to the night tariff"}[kind]()
        lines = [f"{what}, profit is {tg(s['profit'])} a month: {'+' if d > 0 else '−'}{tg(abs(d))} against today's {tg(out['baseline_profit'])}.",
                 f"— Margin {pct(s['margin'])}, cost per good {unit} {tg(s['unit_cost'])}."]
        if s.get("break_even_units"):
            lines.append(f"— Break-even: {num(s['break_even_units'])} {unit} a month.")
        if s["capacity_limited"]:
            lines.append(f"— The press cannot keep up with demand: output is capped at {num(s['output'])} {unit} a month.")
        elif kind == "shifts" and d < 0:
            lines.append("— Demand stays the same, so the extra shift only adds payroll.")
        return "\n".join(lines), trace, facts
    if tool == "check_second_press":
        return (f"{out['verdict']}\n— Profit gain with a second press: {tg(out['gain_month'])} a month at a price of "
                f"{tg(args['price_tg'])}."), trace, facts
    if tool == "find_best_plan":
        best = out["top"][0]
        return (f"The best of {out['evaluated']} feasible plans adds {tg(best['delta_tg'])} a month against changing nothing:\n"
                + "\n".join(f"— {s}" for s in best["steps"]) + f"\n{out['note']}"), trace, facts
    if tool == "get_service_plan":
        lines = ["Service plan, soonest first:"]
        for t in out["next_tasks"][:5]:
            when = f"overdue by {num(-t['due_in_h'])} h" if t["due_in_h"] <= 0 else f"in {num(t['due_in_h'])} h"
            lines.append(f"— {t['name']}: {t['task'].lower()}, {when} (prevents {t['prevents']}).")
        fc = sorted(out["forecasts"], key=lambda f: f["hours_to_limit"])
        if fc:
            f0 = fc[0]
            lines.append(f"Closest to failure: {f0['machine']}, vibration {num(f0['vibration_now'], 2)} mm/s against a "
                         f"{num(f0['limit'], 1)} mm/s limit, about {num(f0['hours_to_limit'])} h left ({f0['vibration_source']}).")
        tr = out.get("training") or {}
        lines.append(f"The forecast comes from a wear model trained on {num(tr.get('readings', 0))} readings of "
                     f"{num(tr.get('machines', 0))} machines; connect vibration sensors to replace estimates with readings.")
        return "\n".join(lines), trace, facts
    m = out  # maintenance
    node = next((n for n in c["twin"]["nodes"] if n["id"] == m["node_id"]), {})
    st = (live.get("nodes") or {}).get(m["node_id"])
    lines = []
    if st and st.get("status") == "alarm":
        al = next((x for x in live.get("alarms") or [] if x["node_id"] == m["node_id"]), None)
        if al:
            lines.append(f"Alarm now. {al['message']} {al['action']}")
            collect_numbers(al, facts)
    lines.append(f"The press has {num(m['motohours'], 1)} engine hours against a {num(m['interval'])} h service interval: "
                 f"{num(m['hours_left'], 1)} h, or {num(m['shifts_left'], 1)} shifts, to service.")
    if m["diagnostic_overdue_by"] > 0:
        lines.append(f"— The inspection at {num(m['diagnostic_at'])} h was missed: {num(m['diagnostic_overdue_by'], 1)} h overdue.")
    lines += [f"— Passport (original): «{r}»" for r in (node.get("passport") or {}).get("rules", [])[:2]]
    collect_numbers((node.get("passport") or {}).get("rules", []), facts)
    if m.get("repair_cost"):
        lines.append(f"— Risk of an unplanned repair: {tg(m['repair_cost'])}, one-off.")
    return "\n".join(lines), trace, facts


def _offline_answer(question: str, c: dict, a: dict, live: dict, why: str | None = None) -> dict:
    recs = a.get("recommendations") or advisor.recommendations(c["twin"], a)
    routed = None
    try:
        routed = _routed_answer(question, c, a, live) if question else None
    except Exception:
        routed = None  # fall through to the general answer
    if routed:
        text, trace, facts = routed
    else:
        lines, trace = [], []
        alarm = next(iter(live.get("alarms") or []), None)
        if alarm:
            lines.append(f"Right now: {alarm['message']} {alarm['action']}")
        if a["losses"]["items"]:
            lines.append(f"Losses found for the month: {advisor.tg(a['losses']['total'])}. What to do, largest effect first:")
        for r in recs:
            money = (f"{advisor.tg(r['saving_month'])} a month" if r.get("saving_month")
                     else f"one-off risk {advisor.tg(r.get('risk_once'))}" if r.get("risk_once") else "")
            lines.append(f"— {r['title']}: {money}. {r['action']}".replace(": .", "."))
        if not lines:
            lines.append("No losses above the norm.")
        text = "\n".join(lines)
        facts = collect_numbers([a["losses"], a.get("maintenance"), recs, live.get("alarms")])
    collect_numbers(question, facts)
    checked, bad = check_numbers(text, facts)
    return {"mode": "offline", "model": None, "text": text, "trace": trace, "recommendations": recs,
            "guard": {"checked": checked, "verified": checked - len(bad), "blocked": bad, "retried": False},
            "note": why or "Answered by the engine without AI: no Claude API key is set. The question was matched "
                           "by keywords; with a key, Claude answers it."}


def advise(question: str, c: dict, a: dict, live: dict) -> dict:
    if not available():
        return _offline_answer(question, c, a, live)
    try:
        return _advise_claude(question, c, a, live)
    except Exception as e:  # network, quota, model error: the advisor panel must still answer
        detail = re.sub(r"sk-ant-[\w-]+", "sk-ant-…", str(e))[:240]  # never echo a key back to the page
        return _offline_answer(question, c, a, live, f"Claude is unavailable ({type(e).__name__}: {detail}). Showing the engine's answer.")


def _advise_claude(question: str, c: dict, a: dict, live: dict) -> dict:
    client, model = _client(), _model(ADVISOR_MODEL)
    tools = _tools(c)
    ask = question or "Where is the plant losing money, and what should we do first?"
    messages: list[dict] = [{"role": "user", "content": f"Company: {c['twin']['company']}.\nQuestion: {ask}"}]
    allowed, trace = collect_numbers(ask), []
    retried = False
    for _ in range(MAX_TURNS + 2):
        resp = client.messages.create(model=model, max_tokens=8000, system=SYSTEM, tools=tools,
                                      output_config={"effort": "low"}, messages=messages)
        if resp.stop_reason == "refusal":
            return _offline_answer(question, c, a, live, "Claude declined the request. Showing the engine's answer.")
        if resp.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": resp.content})
            results = []
            for block in resp.content:
                if block.type != "tool_use":
                    continue
                args = block.input if isinstance(block.input, dict) else {}
                try:
                    out = run_tool(block.name, args, c, a, live)
                except Exception as e:
                    out = {"error": f"The tool failed: {e}"}
                collect_numbers(out, allowed)
                trace.append({"tool": block.name, "input": args, "error": out.get("error")})
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": json.dumps(out, ensure_ascii=False, default=str),
                                **({"is_error": True} if out.get("error") else {})})
            messages.append({"role": "user", "content": results})
            continue
        text = _text(resp)
        checked, bad = check_numbers(text, allowed)
        if bad and not retried:
            retried = True
            messages.append({"role": "assistant", "content": resp.content})
            messages.append({"role": "user", "content": (
                "The number check failed. These numbers are not in any tool result: " + ", ".join(bad[:12]) +
                ". Rewrite the answer using only numbers the tools returned, in the same form. "
                "If you need another number, call a tool.")})
            continue
        guard = {"checked": checked, "verified": checked - len(bad), "blocked": bad, "retried": retried}
        if bad:
            res = _offline_answer(question, c, a, live,
                                  "Claude's answer contained numbers the engine did not compute, so it was rejected. "
                                  "Showing the engine's answer.")
            res.update(mode="blocked", trace=trace, rejected={"text": text, "numbers": bad})
            return res
        return {"mode": "claude", "model": model, "text": text, "trace": trace, "guard": guard,
                "recommendations": a.get("recommendations"), "note": None}
    return _offline_answer(question, c, a, live, "Claude did not finish within the step limit.")


# ---------------------------------------------------------------- passport reading (scans included)

PASSPORT_KEYS = {
    "power_kw": ("kW", "Rated power"), "throughput": ("m²/h", "Rated output"),
    "max_temp_c": ("°C", "Critical temperature"), "max_vib_mm_s": ("mm/s", "Alarm vibration"),
    "maintenance_interval_h": ("engine h", "Service interval"),
    "diagnostic_at_h": ("engine h", "Mandatory inspection at"), "kwh_per_unit": ("kWh/m²", "Energy per m²"),
    "cycle_hours": ("h", "Cycle length"), "kwh_per_cycle": ("kWh", "Energy per cycle"),
}
PASSPORT_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["model", "title", "fields", "rules"],
    "properties": {
        "model": {"type": "string"}, "title": {"type": "string"},
        "fields": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["key", "value", "quote"],
            "properties": {"key": {"type": "string", "enum": list(PASSPORT_KEYS)}, "value": {"type": "number"},
                           "quote": {"type": "string"}}}},
        "rules": {"type": "array", "items": {"type": "string"}},
    },
}


def extract_passport(data: bytes, filename: str) -> dict:
    """Read an equipment passport with Claude. Each value comes with a verbatim quote that code verifies later."""
    resp = _client().messages.create(
        model=_model(ADVISOR_MODEL), max_tokens=8000,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": PASSPORT_SCHEMA}},
        messages=[{"role": "user", "content": [
            {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                            "data": base64.standard_b64encode(data).decode("ascii")}},
            {"type": "text", "text": (
                "This is an equipment passport. Extract the parameters it actually states. For each, give the "
                "value as a number in the document's units and a verbatim quote of the line it comes from, in the "
                "document's language. Skip any parameter the document does not state; never fill in typical "
                "values. In rules, list the operating rules verbatim: when to stop the line, when to inspect "
                "and service the machine.")}]}])
    if resp.stop_reason == "refusal":
        raise RuntimeError("Claude declined the document")
    parsed = json.loads(_text(resp))
    fields = {}
    for f in parsed.get("fields", []):
        if f.get("key") in PASSPORT_KEYS and isinstance(f.get("value"), (int, float)):
            unit, label = PASSPORT_KEYS[f["key"]]
            fields[f["key"]] = {"value": float(f["value"]), "unit": unit, "label": label,
                                "quote": str(f.get("quote") or "")[:300], "confidence": "ai", "verified": None}
    return {"file": filename, "model": parsed.get("model") or None, "title": parsed.get("title") or filename,
            "node_id": None, "fields": fields, "rules": [str(r)[:300] for r in parsed.get("rules", [])][:12],
            "recommended_night_zone": None, "method": f"Read by Claude ({_model(ADVISOR_MODEL)}); quotes checked against the PDF text in code"}


# ---------------------------------------------------------------- device field mapping

_HINTS = [("temperature_c", r"temp|темп|t_oil|°c|degc"), ("vibration_mm_s", r"vib|вибр"),
          ("power_kw", r"power|мощн|p_kw|kw|p_total|watt|_w$|^p$"),
          ("throughput_per_hour", r"rate|throughput|speed|произв|темп_|pcs|output|per_hour|m2"),
          ("motohours_total", r"moto|hours|нараб|моточ|runtime|run_h"),
          ("defect_rate_pct", r"defect|scrap|брак|reject")]
_NODE_KEYS = ("node_id", "device", "device_id", "meter_id", "machine", "asset", "id", "name", "sn")


def _flat(sample: dict) -> tuple[str, dict]:
    """Find the dict that holds the numeric readings: the top level or one nested object."""
    best_path, best = "", sample
    count = lambda d: sum(isinstance(v, (int, float)) and not isinstance(v, bool) for v in d.values())
    for k, v in sample.items():
        if isinstance(v, dict) and count(v) > count(best):
            best_path, best = k, v
    return best_path, best


def _heuristic_map(sample: dict) -> dict:
    path, src = _flat(sample)
    mapping, scale, used = {}, {}, set()
    for canon, pattern in _HINTS:
        for field, v in src.items():
            if field in used or isinstance(v, bool) or not isinstance(v, (int, float)):
                continue
            if re.search(pattern, field.lower()):
                mapping[canon] = field
                used.add(field)
                if canon == "power_kw" and re.search(r"(_w|watt)$", field.lower()) and "kw" not in field.lower():
                    scale[canon] = 0.001
                break
    node_field = next((k for k in _NODE_KEYS if isinstance(sample.get(k), str)), None) or \
        next((k for k, v in sample.items() if isinstance(v, str)), "")
    return {"node_field": node_field, "metrics_path": path, "map": mapping, "scale": scale}


MAP_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["node_field", "metrics_path", "mappings"],
    "properties": {
        "node_field": {"type": "string"}, "metrics_path": {"type": "string"},
        "mappings": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["canonical", "field", "scale", "reason"],
            "properties": {"canonical": {"type": "string", "enum": list(CANONICAL)}, "field": {"type": "string"},
                           "scale": {"type": "number"}, "reason": {"type": "string"}}}},
    },
}


def map_device(sample: dict) -> dict:
    """Propose how one device message maps onto the canonical metrics. The user confirms before it is saved."""
    proposal, mode, reasons = _heuristic_map(sample), "offline", {}
    if available():
        try:
            resp = _client().messages.create(
                model=_model(MAPPER_MODEL), max_tokens=4000,
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": MAP_SCHEMA}},
                messages=[{"role": "user", "content": (
                    "One telemetry message from an industrial device (JSON):\n"
                    + json.dumps(sample, ensure_ascii=False) + "\n\n"
                    "Map its fields onto these canonical metrics: "
                    + "; ".join(f"{k} — {lab}, {unit}" for k, (lab, unit) in CANONICAL.items()) + ".\n"
                    "node_field is the top-level field holding the machine or meter id. metrics_path is the name of "
                    "the nested object holding the readings, or an empty string if they are at the top level. "
                    "scale converts to the canonical unit (watts to kilowatts: 0.001; otherwise 1). Map only fields "
                    "that exist in the message and skip unclear ones. reason is one short English sentence on why "
                    "the field fits.")}])
            ai = json.loads(_text(resp))
            path = ai.get("metrics_path") or ""
            src = sample.get(path) if path else sample
            if isinstance(src, dict) and isinstance(sample.get(ai.get("node_field")), str):
                m, s = {}, {}
                for item in ai.get("mappings", []):  # keep only fields that really exist and hold a number
                    v = src.get(item.get("field"))
                    if item.get("canonical") in CANONICAL and isinstance(v, (int, float)) and not isinstance(v, bool):
                        m[item["canonical"]] = item["field"]
                        reasons[item["canonical"]] = str(item.get("reason") or "")[:160]
                        if isinstance(item.get("scale"), (int, float)) and item["scale"] not in (0, 1):
                            s[item["canonical"]] = float(item["scale"])
                if m:
                    proposal, mode = {"node_field": ai["node_field"], "metrics_path": path, "map": m, "scale": s}, "claude"
        except Exception:
            pass  # keep the heuristic proposal
    path = proposal["metrics_path"]
    src = sample.get(path) if path else sample
    preview = {k: float(src[f]) * proposal["scale"].get(k, 1) for k, f in proposal["map"].items()}
    unmapped = [k for k, v in src.items() if isinstance(v, (int, float)) and not isinstance(v, bool)
                and k not in proposal["map"].values()]
    return {**proposal, "mode": mode, "reasons": reasons, "preview": preview, "unmapped": unmapped,
            "fields": [k for k, v in src.items() if isinstance(v, (int, float)) and not isinstance(v, bool)],
            "node_value": sample.get(proposal["node_field"]),
            "canonical": {k: {"label": a, "unit": b} for k, (a, b) in CANONICAL.items()}}
