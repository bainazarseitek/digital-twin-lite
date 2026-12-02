"""Recover a shift log from a messy sheet: find the table, understand the columns, report what looks wrong.

Used when a sheet does not match the data pack's known layout. Works without keywords in fixed places: it finds
the first run of data rows, reads the header band above it (merged and two-row headers, RU/KZ/EN words, typos),
profiles the values (dates, percents vs fractions, counters), and maps columns one-to-one with a confidence.
Every row it doubts becomes a finding that names the row and says why, in one sentence. Pure and deterministic:
an LLM may only propose a mapping, which a person confirms.

Prototype written and measured by a research subagent (see docs/claude-code-log.md), adapted to the importer.
"""
from __future__ import annotations

import datetime as dt
import difflib
import re
import statistics

SYN = {  # canonical field -> RU / KZ / EN header words
    "date": ["дата", "date", "күні", "күн", "число", "day"],
    "shift": ["смена", "shift", "ауысым"],
    "plan": ["план", "plan", "жоспар", "задание", "target"],
    "fact": ["факт", "actual", "нақты", "выпуск", "output", "произведено", "produced", "өнім"],
    "defect": ["брак", "defect", "scrap", "ақау", "reject", "отбраковка"],
    "defect_rate": ["доля", "rate", "үлесі", "процент", "%"],
    "energy_main": ["бсу", "пресс", "press", "mixer", "смеситель"],
    "energy_steam": ["пропарка", "пропарочн", "steam", "камера", "curing"],
    "idle_h": ["холост", "idle", "прогрев", "preheat", "бос жүріс"],
    "motohours": ["моточас", "moto", "мотосағат", "наработка", "engine hours", "счётчик"],
    "note": ["примечание", "комментари", "замечани", "статус", "note", "comment", "remark", "ескерту"],
}
KWH = re.compile(r"квт|kwh|kw·h|ээ|энерг|electric")
TOTAL = re.compile(r"итог|всего|total|барлығы|жиыны|сумма", re.I)
CHILD_W, PARENT_W, FUZZY_MIN = 1.0, 0.6, 0.8  # weight of lower vs upper header row; min typo similarity
RATE_TOL, MOTO_STEP_SLACK = 0.005, 1.0          # 0.5 p.p.; hour-meter slack per shift, h
LABEL = {"fact": "output", "plan": "plan", "defect": "defects", "energy_main": "line kWh", "energy_steam": "chamber kWh",
         "idle_h": "idle heating", "motohours": "engine hours", "date": "date", "shift": "shift",
         "defect_rate": "defect rate", "note": "note"}

def cell_value(v):
    """-> ('empty'|'num'|'date'|'text', value, had_percent)"""
    if v is None or (isinstance(v, str) and not v.strip()):
        return "empty", None, False
    if isinstance(v, (dt.datetime, dt.date)):
        return "date", v.date() if isinstance(v, dt.datetime) else v, False
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return "num", float(v), False
    s = str(v).strip()
    if d := parse_date(s):
        return "date", d, False
    m = re.fullmatch(r"([-+]?\d[\d   ]*(?:[.,]\d+)?)\s*(%|[a-zа-яё0-9²³/·*.]{0,8})", s, re.I)
    if m:
        return "num", float(re.sub(r"[   ]", "", m.group(1)).replace(",", ".")), m.group(2) == "%"
    return "text", s, False

def parse_date(s, fmts=("%Y-%m-%d", "%d.%m.%Y", "%d.%m.%y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S")):
    for f in fmts:
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            continue

def is_data_row(row):
    kinds = [cell_value(v)[0] for v in row]
    filled = [k for k in kinds if k != "empty"]
    return len(filled) >= 3 and sum(k in ("num", "date") for k in filled) / len(filled) >= 0.5

def find_table(grid, scan=40):
    """Header band = text rows directly above the first run of 3 data rows; titles have one distinct value."""
    for d in range(min(scan, len(grid))):
        if all(is_data_row(grid[i]) for i in range(d, min(d + 3, len(grid)))) and d + 3 <= len(grid):
            band, i = [], d - 1
            while i >= 0 and len(band) < 3:
                vals = {str(v).strip() for v in grid[i] if v is not None and str(v).strip()}
                if len(vals) < 2:  # blank separator or a merged title line
                    break
                band.insert(0, i)
                i -= 1
            return band, d
    return None, None

def header_texts(grid, band, ncol):
    grid = [list(r) + [None] * (ncol - len(r)) for r in grid]
    for r in band[:-1]:  # a merged parent header covers the columns to its right that have a child header
        last = None
        for c in range(ncol):
            if grid[r][c] is not None and str(grid[r][c]).strip():
                last = grid[r][c]
            elif last is not None and grid[band[-1]][c] is not None:
                grid[r][c] = last
    out = []
    for c in range(ncol):
        parts = [str(grid[r][c]).strip().lower() for r in band if c < len(grid[r]) and grid[r][c] is not None]
        parts = [p for k, p in enumerate(parts) if p not in parts[:k]]  # vertical merge repeats the parent
        out.append((" ".join(parts[:-1]), parts[-1] if parts else ""))
    return out

def word_score(text, word):
    if not text:
        return 0.0
    if word in text:
        return 1.0
    toks = re.findall(r"[\wё²%]+", text)
    best = max((difflib.SequenceMatcher(None, t, word).ratio() for t in toks), default=0.0)
    return best if best >= FUZZY_MIN else 0.0

def profile(values):
    cells = [cell_value(v) for v in values]
    filled = [c for c in cells if c[0] != "empty"] or [("empty", None, False)]
    nums = [c[1] for c in filled if c[0] == "num"]
    p = {"date": sum(c[0] == "date" for c in filled) / len(filled), "num": len(nums) / len(filled),
         "pct": sum(c[2] for c in filled) / len(filled), "text": sum(c[0] == "text" for c in filled) / len(filled)}
    p["frac"] = sum(0 <= x <= 1 for x in nums) / len(filled)
    p["mono"] = sum(b > a for a, b in zip(nums, nums[1:])) / max(1, len(nums) - 1) if len(nums) > 5 else 0
    p["long_text"] = sum(c[0] == "text" and len(str(c[1])) > 12 for c in filled) / len(filled)
    p["distinct"] = len({str(c[1]) for c in filled})
    return p

def score_column(parent, child, prof):
    full = f"{parent} {child}"
    scores = {}
    for key, words in SYN.items():
        s = max(max(word_score(child, w) * CHILD_W, word_score(parent, w) * PARENT_W) for w in words)
        if key.startswith("energy") and not KWH.search(full):
            s *= 0.5                                   # an energy column must say kWh somewhere
        if key == "date":
            s = max(s * (prof["date"] >= 0.6), 0.7 * (prof["date"] >= 0.9))
        if key == "defect_rate" or (key in ("defect", "fact", "plan") and prof["frac"] >= 0.8):
            s *= 1.0 if (key == "defect_rate") == (prof["pct"] + prof["frac"] >= 0.8) else 0.2
        if key == "motohours" and prof["mono"] >= 0.8:
            s = max(s, 0.6) + 0.1
        if key == "note":
            s = max(s, 0.6 * (prof["long_text"] >= 0.5))
        if key not in ("note", "shift", "date") and prof["num"] < 0.6:
            s *= 0.3
        scores[key] = min(1.0, s)
    return scores

def propose_mapping(grid, band, start):
    ncol = max(len(r) for r in grid)
    heads = header_texts(grid, band, ncol)
    sample = [r + [None] * (ncol - len(r)) for r in grid[start:start + 60] if is_data_row(r)]
    cand = []
    for c, (parent, child) in enumerate(heads):
        for key, s in score_column(parent, child, profile([r[c] for r in sample])).items():
            if s > 0.3:
                cand.append((s, c, key))
    mapping, used = {}, set()
    for s, c, key in sorted(cand, reverse=True):  # greedy one-to-one assignment
        if key not in mapping and c not in used:
            mapping[key] = {"col": c, "header": " / ".join(x for x in heads[c] if x), "confidence": round(s, 2),
                            "status": "auto" if s >= 0.8 else "check"}
            used.add(c)
    return mapping

def run_checks(records, totals, limits, F, log):
    for rec in records:
        n, fact, defect = rec["row"], rec["fact"], rec["defect"]
        fr = rec.get("defect_rate_file")
        if defect > fact:
            hint = f" The same row gives a {fr:.0%} defect rate, which is {fr * fact:g} m²." if fr is not None else ""
            F("error", n, "defect_le_output", f"Row {n}: defects {defect:g} m² are more than output {fact:g} m², which is impossible.{hint}",
              file_value=defect, expected=round(fr * fact, 2) if fr is not None else None, quarantine=True)
            rec["quarantine"] = True
        elif fr is not None and fact and abs(defect / fact - fr) > RATE_TOL:
            F("warning", n, "rate_matches", f"Row {n}: the file's defect rate is {fr:.1%}, but defects ÷ output is {defect / fact:.1%}.")
        cap, hours = limits.get("capacity_per_h"), limits.get("shift_hours")
        if cap and hours and fact > cap * hours:
            F("error", n, "capacity", f"Row {n}: output {fact:g} m² is more than the line can make in a shift ({cap:g} m²/h × {hours:g} h).")
    mh = [(r["row"], r["motohours"]) for r in records if r["motohours"] is not None]
    steps = [b - a for (_, a), (_, b) in zip(mh, mh[1:]) if b >= a]
    step = statistics.median(steps) if steps else 0
    for (_, a), (n, b) in zip(mh, mh[1:]):
        if b < a:
            F("warning", n, "motohours_monotonic", f"Row {n}: engine hours drop from {a:g} to {b:g}, then rise again. This looks "
              f"like a counter reset or replacement. If so, the true value is {a + step:g} h (offset +{a + step - b:g}).",
              file_value=b, expected=a + step, offset=a + step - b)
        elif limits.get("shift_hours") and b - a > limits["shift_hours"] + MOTO_STEP_SLACK:
            F("warning", n, "motohours_step", f"Row {n}: +{b - a:g} engine hours in one shift of {limits['shift_hours']:g} h.")
    per = [(r["row"], r["energy_main"] / r["fact"]) for r in records if r["energy_main"] and r["fact"]]
    med = statistics.median(x for _, x in per) if len(per) >= 5 else None
    mad = med and (statistics.median(abs(x - med) for _, x in per) or med * 0.05)
    for n, x in per if med else []:
        if abs(x - med) > 3 * mad and abs(x - med) > 0.25 * med:
            F("warning", n, "energy_band", f"Row {n}: {x:.2f} kWh/m² against the usual {med:.2f}. Check the meter or the output.")
    explained = {f["row"]: f["file_value"] - f["expected"] for f in log if f.get("expected") is not None}
    prev = 0
    for n, vals, upto in totals:
        sums = {k: (sum(r[k] or 0 for r in records[prev:upto]), sum(r[k] or 0 for r in records[:upto])) for k in vals}
        base = 1 if any(abs(vals[k] - w) <= 0.5 for k, (_, w) in sums.items()) else 0  # running vs section total
        for k, v in vals.items():
            got = sums[k][base]
            if abs(v - got) > 0.5:
                why = [str(r) for r, d in explained.items() if abs(abs(got - v) - abs(d)) <= 0.5]
                F("warning", n, "totals", f"Row {n} (total): the file says {LABEL[k]} = {v:g}, the rows add up to {got:g}"
                  + (f"; row {', '.join(why)} explains the difference of {got - v:g}." if why else "."), file_value=v, expected=got)
        prev = upto


REQUIRED = ("date", "fact", "defect")


def recover_log(name: str, rows: list[list], limits: dict | None = None) -> dict | None:
    """Return a shift log in the importer's record format plus mapping and findings, or None if no log is found."""
    limits = limits or {}
    grid = [list(r) for r in rows]
    if not grid:
        return None
    band, start = find_table(grid)
    if band is None:
        return None
    mapping = propose_mapping(grid, band, start)
    if not all(k in mapping for k in REQUIRED):
        return None
    col = {k: v["col"] for k, v in mapping.items()}
    findings, records, totals, seen, mixed = [], [], [], {}, set()
    F = lambda lvl, row, check, msg, **kw: findings.append({"level": lvl, "row": row, "check": check, "message": msg, **kw})
    width = max(len(r) for r in grid)
    for r in range(start, len(grid)):
        row, n = grid[r] + [None] * (width + 1 - len(grid[r])), r + 1
        def get(k, row=row):
            return cell_value(row[col[k]]) if k in col else ("empty", None, False)
        texts = [str(v) for v in row if isinstance(v, str)]
        if get("date")[0] != "date" and any(TOTAL.search(t) for t in texts):
            totals.append((n, {k: get(k)[1] for k in ("fact", "defect", "plan") if get(k)[0] == "num"}, len(records)))
            continue
        kind, date, _ = get("date")
        if kind != "date":
            if any(v is not None for v in grid[r]):
                F("info", n, "skipped", f"Row {n} has no date, so it is not counted as a shift ({(texts or ['numbers'])[0][:40]}).")
            continue
        rec = {"row": n, "source": f"{name}!row {n}", "date": date.isoformat()}
        for k in ("plan", "fact", "defect", "energy_main", "energy_steam", "idle_h", "motohours"):
            rec[k] = get(k)[1] if get(k)[0] == "num" else None
        sh = str(row[col["shift"]] or "").strip() if "shift" in col else ""
        num = re.search(r"\d+", sh)
        roman = {"I": "1", "II": "2", "III": "3"}.get(sh.upper())
        rec["shift"] = f"Shift {num.group(0) if num else roman}" if (num or roman) else sh
        k, rate, pct = get("defect_rate")
        if k == "num":
            mixed.add("pct" if pct or rate > 1 else "frac")
            rec["defect_rate_file"] = rate / 100 if pct or rate > 1 else rate
        rec["note"] = str(row[col["note"]] or "") if "note" in col else ""
        if rec["fact"] is None or rec["defect"] is None:
            F("warning", n, "missing", f"Row {n} has no output or defect figure, so the shift is not counted.")
            continue
        miss = [k for k in ("energy_main", "energy_steam", "idle_h", "motohours") if k in col and rec[k] is None]
        if miss:
            F("info", n, "missing", f"Row {n}: {', '.join(LABEL[k] for k in miss)} is empty. Treated as missing, not zero.")
        key = (rec["date"], rec["shift"])
        payload = {k: v for k, v in rec.items() if k not in ("row", "source")}
        if key in seen:
            first = seen[key]
            if {k: v for k, v in first.items() if k not in ("row", "source")} == payload:
                F("info", n, "duplicate", f"Row {n} repeats row {first['row']} (same date, shift and figures); counted once.")
                continue
            F("warning", n, "duplicate", f"Row {n} is a second entry for {rec['date']}, {rec['shift']}, with different figures. Which is right?")
        seen[key] = rec
        records.append(rec)
    if mixed == {"pct", "frac"}:
        F("info", None, "units", "The defect rate is written sometimes as a percent (7%) and sometimes as a fraction (0.07); all were converted to fractions.")
    run_checks(records, totals, limits, F, findings)
    clean = [r for r in records if not r.get("quarantine")]
    for r in records:
        r.pop("defect_rate_file", None)
    q = len(records) - len(clean)
    if q:
        F("info", None, "quarantine", f"{q} row(s) with impossible figures are kept aside and left out of the money figures until confirmed.")
    for m in mapping.values():
        m["field"] = None
    for k, m in mapping.items():
        m["field"], m["label"] = k, LABEL.get(k, k)
    order = {"error": 0, "warning": 1, "info": 2}
    findings.sort(key=lambda f: (order[f["level"]], f["row"] or 0))
    return {"sheet": name, "records": clean, "quarantined": [r for r in records if r.get("quarantine")],
            "skipped": [], "columns": {k: v["col"] for k, v in mapping.items()},
            "recovered": True, "header_rows": [b + 1 for b in band], "mapping": list(mapping.values()),
            "findings": findings}
