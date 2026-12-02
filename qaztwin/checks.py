"""The plant's files check each other: spreadsheet against passports, log against physics, totals against parts.

Small plants have no master data. The same machine appears in the parameters sheet, the shift log and the
equipment passport, and nobody has checked that they agree. Every check below is deterministic, names the
documents and cells it compares, and says in one sentence what it found. Status values:
  agree       two independent sources give the same figure (within a stated tolerance)
  conflict    they disagree; one of them is wrong
  suspicious  not impossible, but a pattern that real meters rarely produce
  info        a difference with a likely explanation the owner should confirm
"""
from __future__ import annotations

from statistics import mean, pstdev

TOL = 0.02  # 2 % counts as agreement between two documents


def _close(a: float, b: float, tol: float = TOL) -> bool:
    return abs(a - b) <= tol * max(abs(a), abs(b), 1e-9)


def _f(x: float, d: int = 0) -> str:
    return f"{x:,.{d}f}".replace(",", " ")


def _check(cid, kind, status, title, detail, sources, rows=None):
    return {"id": cid, "kind": kind, "status": status, "title": title, "detail": detail,
            "sources": sources, "rows": rows or []}


def cross_documents(c: dict) -> list[dict]:
    """Spreadsheet values against the equipment passports and the industry benchmark."""
    twin, out = c["twin"], []
    fields = {"power_kw": ("rated power", "kW"), "throughput": ("rated output", ""),
              "maintenance_interval_h": ("service interval", "engine h"),
              "cycle_hours": ("cycle length", "h"), "kwh_per_cycle": ("energy per cycle", "kWh")}
    for p in c.get("passports", []):
        node = next((n for n in twin["nodes"] if n["id"] == p.get("applied_to")), None)
        if node is None:
            continue
        for key, (label, unit) in fields.items():
            pf = (p.get("fields") or {}).get(key)
            sheet = (node.get("file_values") or {}).get(key, node.get(key) if key in ("power_kw", "throughput") else None)
            if pf is None or sheet is None:
                continue
            u = unit or (node.get("unit") or "")
            ok = _close(float(sheet), float(pf["value"]))
            out.append(_check(
                f"doc-{node['id']}-{key}", "documents", "agree" if ok else "conflict",
                f"{node['name']}: {label}",
                (f"The spreadsheet and the passport agree: {_f(sheet, 1 if sheet % 1 else 0)} {u}." if ok else
                 f"The spreadsheet says {_f(sheet, 1)} {u}, the passport says {_f(pf['value'], 1)} {u}. "
                 "The model uses the passport; check which one is right."),
                [{"label": "Spreadsheet", "value": sheet, "source": node.get("source", "")},
                 {"label": f"Passport {p.get('model') or p.get('file')}", "value": pf["value"], "source": f"«{pf['quote']}»"}]))
    bench = twin.get("benchmark") or {}
    norm, bnorm = twin["quality"].get("defect_norm"), bench.get("defect_rate_norm_pct")
    if norm is not None and bnorm is not None:
        ok = _close(norm * 100, bnorm)
        out.append(_check("doc-defect-norm", "documents", "agree" if ok else "info", "Defect norm",
                          f"Your norm is {norm * 100:g}%, the industry benchmark is {bnorm:g}%."
                          + ("" if ok else " Losses are counted against your own norm."),
                          [{"label": "Parameters sheet", "value": norm, "source": twin["sources"].get("defect_norm", "")},
                           {"label": "Benchmark", "value": bnorm / 100, "source": "benchmarks_kz.json"}]))
    staff, salary, payroll = (twin["costs"].get(k) for k in ("staff", "avg_salary", "payroll_month"))
    if staff and salary and payroll:
        calc = staff * salary
        ok = _close(calc, payroll)
        out.append(_check("doc-payroll", "documents", "agree" if ok else "info", "Payroll",
                          (f"{_f(staff)} people × {_f(salary)} ₸ = {_f(calc)} ₸, the sheet says {_f(payroll)} ₸"
                           + ("." if ok else f" ({(payroll / calc - 1) * 100:+.0f}%). Likely payroll taxes; "
                              "confirm so the unit cost is right.")),
                          [{"label": "Staff × average salary", "value": calc, "source": twin["sources"].get("avg_salary", "")},
                           {"label": "Payroll per month", "value": payroll, "source": twin["sources"].get("payroll_month", "")}]))
    return out


def log_against_physics(c: dict) -> list[dict]:
    """The shift log against itself and against what the machines can physically do."""
    twin, log, out = c["twin"], c.get("log") or {}, []
    recs = log.get("records") or []
    if not recs:
        return out
    sh = twin["schedule"]["shift_hours"] or 8
    press = next((n for n in twin["nodes"] if n["kind"] == "press"), None)
    mixer = next((n for n in twin["nodes"] if n["kind"] == "mixer"), None)
    steam = next((n for n in twin["nodes"] if n["kind"] == "steam"), None)

    bad = [r for r in recs if r["defect"] is not None and r["fact"] is not None and r["defect"] > r["fact"]]
    out.append(_check("log-defects-le-output", "physics", "conflict" if bad else "agree", "Defects never exceed output",
                      f"{len(bad)} shift(s) report more defects than output." if bad else
                      f"In all {len(recs)} shifts defects are below output.",
                      [{"label": "Shift log", "value": len(recs), "source": log.get("sheet", "")}],
                      [r["source"] for r in bad]))
    if press and press.get("throughput"):
        cap = press["throughput"] * sh
        over = [r for r in recs if (r["fact"] or 0) > cap * 1.0001]
        out.append(_check("log-output-le-capacity", "physics", "conflict" if over else "agree",
                          "Output fits the press capacity",
                          (f"{len(over)} shift(s) report more than the press can make in a shift "
                           f"({_f(press['throughput'])} × {sh:g} h = {_f(cap)})." if over else
                           f"Every shift is within {_f(press['throughput'])} × {sh:g} h = {_f(cap)} per shift; "
                           f"the busiest made {_f(max(r['fact'] or 0 for r in recs))}."),
                          [{"label": "Press rated output", "value": press["throughput"], "source": press.get("source", "")}],
                          [r["source"] for r in over]))
    mh = [(r, r["motohours"]) for r in recs if r["motohours"] is not None]
    if len(mh) > 1:
        back = [b for a, b in zip(mh, mh[1:]) if b[1] < a[1]]
        steps = [b[1] - a[1] for a, b in zip(mh, mh[1:])]
        odd = [b for (a, b), st in zip(zip(mh, mh[1:]), steps) if st > sh * 1.5]
        status = "conflict" if back else ("suspicious" if odd else "agree")
        out.append(_check("log-motohours", "physics", status, "Engine hours only go up",
                          (f"The counter goes backwards in {len(back)} shift(s): a reset or a typo." if back else
                           f"{len(odd)} shift(s) add more hours than a shift lasts." if odd else
                           f"The counter rises by {_f(mean(steps), 1)} h per shift, from {_f(mh[0][1])} to {_f(mh[-1][1])} h."),
                          [{"label": "Shift log, engine hours", "value": mh[-1][1], "source": log.get("sheet", "")}],
                          [r[0]["source"] for r in back or odd]))
        last_param = press.get("motohours") if press else None
        if last_param is not None:
            ok = _close(last_param, mh[-1][1], 0.005)
            out.append(_check("doc-motohours", "documents", "agree" if ok else "conflict", "Press engine hours",
                              f"The parameters sheet says {_f(last_param)} h, the last log row says {_f(mh[-1][1])} h.",
                              [{"label": "Parameters sheet", "value": last_param, "source": twin["sources"].get("press_motohours", "")},
                               {"label": "Shift log, last row", "value": mh[-1][1], "source": mh[-1][0]["source"]}]))
        diag = press.get("diagnostic_at_h") if press else None
        if diag:
            crossed = next((r for r, v in mh if v >= diag), None)
            inspected = any("диагност" in (r.get("note") or "").lower() or "ремонт" in (r.get("note") or "").lower()
                            or (r.get("note") or "").lower().strip() == "то" for r, _ in mh)
            if crossed and not inspected:
                out.append(_check("log-inspection", "documents", "conflict", "Passport inspection at "
                                  f"{_f(diag)} engine hours",
                                  f"The passport requires an inspection at {_f(diag)} h. The log passed it on "
                                  f"{crossed['date']} ({crossed['shift']}) and no shift note mentions an inspection.",
                                  [{"label": "Passport", "value": diag, "source": (press.get("passport_sources") or {}).get("diagnostic_at_h", "passport")},
                                   {"label": "Shift log", "value": crossed["motohours"], "source": crossed["source"]}],
                                  [crossed["source"]]))
    em = [r for r in recs if r["energy_main"] is not None and r["fact"]]
    if len(em) > 3:
        facts = [r["fact"] for r in em]
        if pstdev([r["energy_main"] for r in em]) == 0 and pstdev(facts) > 0:
            out.append(_check("log-energy-copied", "data entry", "suspicious", "Same electricity in every shift",
                              f"Every shift shows exactly {_f(em[0]['energy_main'])} kWh while output varies from "
                              f"{_f(min(facts))} to {_f(max(facts))}. Real meters do not repeat; the figure is probably "
                              "copied from the norm rather than read from the meter.",
                              [{"label": "Shift log, line energy", "value": em[0]["energy_main"], "source": log.get("sheet", "")}]))
        if mixer and press and press.get("kwh_per_unit") and mixer.get("power_kw"):
            avg_e, avg_f = mean(r["energy_main"] for r in em), mean(facts)
            model = mixer["power_kw"] * sh + press["kwh_per_unit"] * avg_f
            ok = _close(avg_e, model, 0.05)
            out.append(_check("log-energy-balance", "physics", "agree" if ok else "conflict",
                              "Line electricity matches the machines",
                              (f"Mixer {_f(mixer['power_kw'])} kW × {sh:g} h + press {press['kwh_per_unit']:g} kWh/m² × "
                               f"{_f(avg_f)} m² = {_f(model)} kWh per shift; the log says {_f(avg_e)} kWh"
                               + (". The meter reading is explained by the two machines." if ok else
                                  f" ({(avg_e / model - 1) * 100:+.0f}%). Something else draws power, or a figure is wrong.")),
                              [{"label": "Mixer power", "value": mixer["power_kw"], "source": mixer.get("source", "")},
                               {"label": "Press passport, kWh/m²", "value": press["kwh_per_unit"],
                                "source": (press.get("passport_sources") or {}).get("kwh_per_unit", "passport")},
                               {"label": "Shift log, average", "value": round(avg_e, 1), "source": log.get("sheet", "")}]))
    es = [r for r in recs if r["energy_steam"] is not None]
    if steam and es and steam.get("kwh_per_cycle") and steam.get("cycles_per_day"):
        days = len({r["date"] for r in es}) or 1
        per_day = sum(r["energy_steam"] for r in es) / days
        idle = sum(r["idle_h"] or 0 for r in es) / days
        model = steam["cycles_per_day"] * steam["kwh_per_cycle"] + idle * steam["power_kw"]
        ok = _close(per_day, model, 0.03)
        out.append(_check("log-steam-balance", "physics", "agree" if ok else "conflict",
                          "Chamber electricity matches its cycles",
                          f"{steam['cycles_per_day']} cycles × {_f(steam['kwh_per_cycle'])} kWh + {idle:g} h idle × "
                          f"{_f(steam['power_kw'])} kW = {_f(model)} kWh a day; the log says {_f(per_day)} kWh"
                          + (". Consistent." if ok else f" ({(per_day / model - 1) * 100:+.0f}%)."),
                          [{"label": "Chamber passport, kWh/cycle", "value": steam["kwh_per_cycle"],
                            "source": (steam.get("passport_sources") or {}).get("kwh_per_cycle", steam.get("source", ""))},
                           {"label": "Shift log, per day", "value": round(per_day, 1), "source": log.get("sheet", "")}]))
    norm = twin["quality"].get("defect_norm")
    if norm is not None and mh:
        high = [r for r in recs if r["fact"] and r["defect"] / r["fact"] > norm * 1.5]
        if high:
            first = high[0]
            out.append(_check("log-defects-wear", "physics", "info", "Defects rose as the press aged",
                              f"Defects went above {norm * 1.5:.0%} from {first['date']}, at {_f(first['motohours'] or 0)} "
                              "engine hours, close to the service interval. The pattern fits mould and punch wear, "
                              "which the passport warns about.",
                              [{"label": "First shift above", "value": round(first["defect"] / first["fact"], 4), "source": first["source"]}],
                              [r["source"] for r in high]))
    return out


def run(c: dict, analysis: dict | None = None) -> dict:
    items = cross_documents(c) + log_against_physics(c)
    ref = (analysis or {}).get("reference")
    if ref:
        total = next((r for r in ref["rows"] if r["id"] == "total"), None)
        if total:
            items.append(_check("ref-sheet5", "documents", "agree" if ref["ok"] else "conflict",
                                "Our losses against reference sheet 5",
                                f"The engine computes {_f(total['ours'])} ₸, the reference sheet says "
                                f"{_f(total['reference'])} ₸ ({total['delta'] * 100:+.2f}%).",
                                [{"label": "Reference sheet", "value": total["reference"], "source": total["source"]}]))
    order = {"conflict": 0, "suspicious": 1, "info": 2, "agree": 3}
    items.sort(key=lambda x: order[x["status"]])
    counts = {k: sum(1 for i in items if i["status"] == k) for k in order}
    return {"items": items, "counts": counts, "total": len(items)}
