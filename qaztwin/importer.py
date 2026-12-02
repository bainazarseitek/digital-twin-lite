"""Import plant data from the data pack (xlsx) or separate sheets (.xlsx / .csv).

Every value we take from a file keeps a `source` string ("sheet!cell") so the UI can
show where a number came from. Formula cells are ignored and recomputed by the engine.
"""
from __future__ import annotations

import ast
import csv
import io
import math
import operator
import re
from itertools import islice
from dataclasses import dataclass, field
from typing import Any

import openpyxl

from .messy import recover_log


MAX_SHEETS, MAX_ROWS, MAX_COLS = 20, 5000, 60  # a year of three-shift logs fits easily


class ImportError_(ValueError):
    """User-facing import error (bad file, missing columns...)."""


# ---------------------------------------------------------------- low-level readers

Row = list[Any]


@dataclass
class Sheet:
    name: str
    rows: list[Row]  # raw cell values, row-major, 0-based

    def cell_ref(self, r: int, c: int) -> str:
        col = ""
        n = c + 1
        while n:
            n, rem = divmod(n - 1, 26)
            col = chr(65 + rem) + col
        return f"{self.name}!{col}{r + 1}"


def _num(v: Any) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    s = re.sub(r"[ \u00a0\u202f]", "", str(v).strip())
    if not s or s.startswith("=") or len(s) > 40:
        return None
    s = s.replace(",", ".").rstrip("%")
    try:
        x = float(s)
    except ValueError:
        return None
    return x if math.isfinite(x) else None  # "nan" and "inf" are text, not numbers


def _delimiter(text: str) -> str:
    """Pick the CSV delimiter that splits the most lines into the same number of fields.

    csv.Sniffer is not used: on Python 3.14 it gives up on typical Excel exports with ';' and decimal commas and
    falls back to ',', which turns every row into a single column.
    """
    lines = [ln for ln in text.splitlines()[:50] if ln.strip()]
    best, score = ",", -1.0
    for d in (";", "\t", ",", "|"):
        counts = [len(next(csv.reader([ln], delimiter=d))) for ln in lines]
        wide = [c for c in counts if c > 1]
        if not wide:
            continue
        common = max(set(wide), key=wide.count)
        sc = wide.count(common) * common  # many lines that agree on a wide row
        if sc > score:
            best, score = d, sc
    return best


def read_workbook(data: bytes, filename: str) -> list[Sheet]:
    name = filename.lower()
    if name.endswith((".xlsx", ".xlsm")):
        try:
            wb = openpyxl.load_workbook(io.BytesIO(data), data_only=False, read_only=True)
        except Exception as e:  # corrupted / not really xlsx
            raise ImportError_(f"Could not open the Excel file \"{filename}\": {e}") from e
        sheets = []
        for ws in wb.worksheets[:MAX_SHEETS]:
            ws.reset_dimensions()  # never trust the size a file declares: read only cells that exist
            rows = [list(r[:MAX_COLS]) for r in islice(ws.iter_rows(values_only=True), MAX_ROWS)]
            sheets.append(Sheet(ws.title, rows))
        return sheets
    if name.endswith((".csv", ".txt")):
        text = None
        for enc in ("utf-8-sig", "cp1251"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise ImportError_(f"Could not read the encoding of \"{filename}\" (expected UTF-8 or CP1251)")
        rows = [list(r[:MAX_COLS]) for r in islice(csv.reader(io.StringIO(text), delimiter=_delimiter(text)), MAX_ROWS)]
        rows = [[(c if c != "" else None) for c in r] for r in rows]
        return [Sheet(filename.rsplit(".", 1)[0], rows)]
    raise ImportError_(f"Unsupported format: \"{filename}\". Upload .xlsx or .csv")


# ---------------------------------------------------------------- sheet classification

def _header_row(sheet: Sheet, must: list[str], scan: int = 10) -> int | None:
    for i, row in enumerate(sheet.rows[:scan]):
        text = " | ".join(str(c).lower() for c in row if c is not None)
        if all(m in text for m in must):
            return i
    return None


UNIT_EN = {"шт": "pcs", "кг": "kg", "л": "l", "т": "t", "листов": "sheets"}


def classify(sheet: Sheet) -> str:
    if _header_row(sheet, ["параметр", "значение"]) is not None:
        return "params"
    if _header_row(sheet, ["дата", "смена", "факт"]) is not None:
        return "concrete_log"
    if _header_row(sheet, ["дата", "участок", "оборудование"]) is not None:
        return "metal_log"
    if _header_row(sheet, ["дата", "зерно"]) is not None:
        return "mill_log"
    if _header_row(sheet, ["статья потерь"]) is not None:
        return "reference"
    return "unknown"


# ---------------------------------------------------------------- params (sheet 1)

@dataclass
class Sourced:
    value: Any
    source: str
    note: str = ""


@dataclass
class ParsedParams:
    title: str = ""
    values: dict[str, Sourced] = field(default_factory=dict)
    nodes: list[dict] = field(default_factory=list)


_PARAM_KEYS = [
    ("количество смен", "shifts_per_day"),
    ("продолжительность смены", "shift_hours"),
    ("рабочих дней", "working_days"),
    ("дневной тариф", "tariff_day"),
    ("ночной тариф", "tariff_night"),
    ("номинальный выпуск", "nominal_output_day"),
    ("отпускная цена", "price"),
    ("сырье", "material_cost"),
    ("цеховой персонал", "staff"),
    ("средний оклад", "avg_salary"),
    ("фот", "payroll_month"),
    ("плановая цеховая себестоимость", "planned_unit_cost"),
    ("нормативный брак", "defect_norm"),
    ("фактический брак", "defect_actual"),
    ("накопленные моточасы", "press_motohours"),
    ("стоимость внепланового ремонта", "repair_cost"),
]

_RATE_KEYS = {"defect_norm", "defect_actual"}


def _zone_hours(label: str) -> tuple[int, int] | None:
    m = re.search(r"(\d{1,2}):\d{2}\s*-\s*(\d{1,2}):\d{2}", label)
    return (int(m.group(1)), int(m.group(2))) if m else None


def _parse_node(idx: int, label: str, kw: float, note: str, src: str) -> dict:
    label, note = str(label)[:200], str(note or "")[:400]  # bounded input keeps the patterns below fast
    name = label.split(":", 1)[1].strip() if ":" in label else label
    low = (name + " " + (note or "")).lower()
    node: dict[str, Any] = {
        "id": f"node_{idx}",
        "order": idx,
        "name": name,
        "power_kw": kw,
        "source": src,
        "note": note or "",
        "kind": "generic",
    }
    if m := re.search(r"(\d{1,7}(?:[.,]\d{1,4})?)\s*м³/ч", note or ""):
        node["throughput"], node["unit"] = _num(m.group(1)), "m³/h"
    if m := re.search(r"(\d{1,7}(?:[.,]\d{1,4})?)\s*м²/ч", note or ""):
        node["throughput"], node["unit"] = _num(m.group(1)), "m²/h"
    if m := re.search(r"ТО каждые\s*(\d{1,7}(?:[.,]\d{1,4})?)", note or "", re.I):
        node["maintenance_interval_h"] = _num(m.group(1))
    if m := re.search(r"(\d{1,7}(?:[.,]\d{1,4})?)\s*(шт|кг|л|т|листов)/ч", note or ""):
        node["throughput"], node["unit"] = _num(m.group(1)), UNIT_EN[m.group(2)] + "/h"
    if any(w in low for w in ("бетоносмес", "бсу", "смесител", "тестомес", "сепаратор")):
        node["kind"] = "mixer"
    elif "пресс" in low:
        node["kind"] = "press"
    elif any(w in low for w in ("пропар", "камера", "печь", "пастериз", "сушил", "покрас")):
        node["kind"] = "steam"
        if m := re.search(r"(\d{1,3})\s*цикла?\s*по\s*(\d{1,4}(?:[.,]\d{1,4})?)\s*ч", note or ""):
            node["cycles_per_day"], node["cycle_hours"] = int(m.group(1)), _num(m.group(2))
        if m := re.search(r"(\d{1,7}(?:[.,]\d{1,4})?)\s*кВт·?ч/цикл", note or ""):
            node["kwh_per_cycle"] = _num(m.group(1))
        if m := re.search(r"(\d{1,4}(?:[.,]\d{1,4})?)\s*ч\s*холост", note or ""):
            node["idle_preheat_h_day"] = _num(m.group(1))
    elif "упаков" in low or "термоусад" in low:
        node["kind"] = "packaging"
    elif any(w in low for w in ("резк", "плазм", "чпу", "раскро")):
        node["kind"] = "cutter"
    elif any(w in low for w in ("свар", "сборк")):
        node["kind"] = "welder"
    elif any(w in low for w in ("мельниц", "дробил", "мясоруб", "волчок")):
        node["kind"] = "mill"
    elif "экструд" in low:
        node["kind"] = "extruder"
    elif any(w in low for w in ("розлив", "налив", "фасов", "дозир")):
        node["kind"] = "filler"
    elif "швейн" in low:
        node["kind"] = "sewing"
    elif any(w in low for w in ("ёмкост", "емкост", "танк", "силос", "резервуар")):
        node["kind"] = "tank"
    concrete = any(w in low for w in ("бетоносмес", "бсу", "вибропресс", "пропар", "линия упаковки"))
    english = {"mixer": "Concrete mixer", "press": "Vibropress", "steam": "Curing chamber", "packaging": "Packaging line"}
    if concrete and node["kind"] in english:  # show English in the UI, keep the plant's own wording next to it
        node["name_original"], node["name"] = node["name"], english[node["kind"]]
    # ids match the IoT emulator's node ids so live telemetry lands on the right node
    suffix = {"mixer": "bsu", "press": "vibropress", "steam": "steam_chamber", "packaging": "packaging"}
    node["id"] = f"node_{idx}_{suffix.get(node['kind'], node['kind'] if node['kind'] != 'generic' else 'unit')}"
    return node


def parse_params(sheet: Sheet) -> ParsedParams:
    hdr = _header_row(sheet, ["параметр", "значение"])
    if hdr is None:
        raise ImportError_(f"Sheet \"{sheet.name}\": no header row with «Параметр» and «Значение»")
    header = [str(c).strip().lower() if c else "" for c in sheet.rows[hdr]]
    try:
        ci_p = header.index("параметр")
        ci_v = header.index("значение")
    except ValueError as e:
        raise ImportError_(f"Sheet \"{sheet.name}\": columns «Параметр» and «Значение» are missing") from e
    ci_n = header.index("примечание") if "примечание" in header else None
    out = ParsedParams(title=str(sheet.rows[0][0] or "") if hdr > 0 else "")
    node_idx = 0
    for r in range(hdr + 1, len(sheet.rows)):
        row = sheet.rows[r]
        if len(row) <= max(ci_p, ci_v):
            continue
        label = str(row[ci_p] or "").strip()
        val = _num(row[ci_v])
        note = str(row[ci_n] or "") if ci_n is not None and ci_n < len(row) else ""
        if not label or val is None:
            continue
        src = sheet.cell_ref(r, ci_v)
        low = label.lower()
        if low.startswith("узел"):
            node_idx += 1
            out.nodes.append(_parse_node(node_idx, label, val, note, src))
            continue
        for key_sub, key in _PARAM_KEYS:
            if key_sub in low and key not in out.values:
                if key in _RATE_KEYS and val > 1:
                    val = val / 100.0  # tolerate "2" meaning 2 %
                out.values[key] = Sourced(val, src, note)
                if key in ("tariff_day", "tariff_night") and (z := _zone_hours(label)):
                    out.values[key + "_hours"] = Sourced(z, sheet.cell_ref(r, ci_p))
                break
    return out


# ---------------------------------------------------------------- concrete shift log (sheet 2)

_LOG_COLS = [
    ("дата", "date"),
    ("смена", "shift"),
    ("план", "plan"),
    ("факт", "fact"),
    ("брак (", "defect"),
    ("бсу", "energy_main"),
    ("основное оборуд", "energy_main"),
    ("пропарк", "energy_steam"),
    ("печь", "energy_steam"),
    ("холост", "idle_h"),
    ("моточас", "motohours"),
    ("статус", "note"),
]


def parse_concrete_log(sheet: Sheet) -> dict:
    hdr = _header_row(sheet, ["дата", "смена", "факт"])
    if hdr is None:
        raise ImportError_(f"Sheet \"{sheet.name}\": columns «Дата», «Смена» and «Выпуск факт» not found")
    header = [str(c).strip().lower() if c else "" for c in sheet.rows[hdr]]
    cols: dict[str, int] = {}
    for i, h in enumerate(header):
        for sub, key in _LOG_COLS:
            if sub in h and key not in cols:
                if key == "defect" and "доля" in h:
                    continue
                cols[key] = i
                break
    missing = [k for k in ("date", "fact", "defect") if k not in cols]
    if missing:
        raise ImportError_(f"Sheet \"{sheet.name}\": required columns are missing: {', '.join(missing)}")
    records, skipped = [], []
    for r in range(hdr + 1, len(sheet.rows)):
        row = sheet.rows[r] + [None] * (len(header) - len(sheet.rows[r]))
        date = row[cols["date"]]
        if date is None or "итог" in str(date).lower():
            continue
        fact = _num(row[cols["fact"]])
        defect = _num(row[cols["defect"]])
        if fact is None or defect is None or fact < 0 or defect < 0:
            skipped.append(f"row {r + 1}: no output or defect figure")
            continue
        rec = {
            "row": r + 1,
            "date": str(date)[:10],
            "shift": str(row[cols["shift"]]) if "shift" in cols else "",
            "plan": _num(row[cols["plan"]]) if "plan" in cols else None,
            "fact": fact,
            "defect": defect,
            "energy_main": _num(row[cols["energy_main"]]) if "energy_main" in cols else None,
            "energy_steam": _num(row[cols["energy_steam"]]) if "energy_steam" in cols else None,
            "idle_h": _num(row[cols["idle_h"]]) if "idle_h" in cols else None,
            "motohours": _num(row[cols["motohours"]]) if "motohours" in cols else None,
            "note": str(row[cols["note"]] or "") if "note" in cols else "",
            "source": f"{sheet.name}!row {r + 1}",
        }
        records.append(rec)
    if not records:
        raise ImportError_(f"Sheet \"{sheet.name}\": no data rows")
    return {"sheet": sheet.name, "records": records, "skipped": skipped, "columns": cols}


# ---------------------------------------------------------------- other industries (sheets 3-4)

def _generic_table(sheet: Sheet, must: list[str]) -> tuple[list[str], list[dict]]:
    hdr = _header_row(sheet, must)
    if hdr is None:
        raise ImportError_(f"Sheet \"{sheet.name}\": header row not found")
    header = [str(c).strip() if c else f"col{i}" for i, c in enumerate(sheet.rows[hdr])]
    rows = []
    for r in range(hdr + 1, len(sheet.rows)):
        row = sheet.rows[r]
        if not row or row[0] is None or "итог" in str(row[0]).lower():
            continue
        rec = {header[i]: row[i] for i in range(min(len(header), len(row)))}
        rec["_row"] = r + 1
        rows.append(rec)
    return header, rows


def parse_metal_log(sheet: Sheet) -> dict:
    header, rows = _generic_table(sheet, ["дата", "участок"])
    def col(sub):
        return next((h for h in header if sub in h.lower()), None)
    c = {k: col(s) for k, s in [("date", "дата"), ("area", "участок"), ("equip", "оборудование"),
                                 ("kw", "мощность"), ("run", "работы"), ("idle", "простой (ч"),
                                 ("out", "выпуск"), ("scrap", "брак"), ("reason", "причина")]}
    recs = []
    for r in rows:
        recs.append({
            "date": str(r.get(c["date"]))[:10], "area": r.get(c["area"]), "equipment": r.get(c["equip"]),
            "power_kw": _num(r.get(c["kw"])), "run_h": _num(r.get(c["run"])), "idle_h": _num(r.get(c["idle"])),
            "output_t": _num(r.get(c["out"])), "scrap_kg": _num(r.get(c["scrap"])),
            "reason": r.get(c["reason"]) or "", "source": f"{sheet.name}!row {r['_row']}",
        })
    return {"sheet": sheet.name, "records": recs}


def parse_mill_log(sheet: Sheet) -> dict:
    header, rows = _generic_table(sheet, ["дата", "зерно"])
    def col(sub):
        return next((h for h in header if sub in h.lower()), None)
    c = {k: col(s) for k, s in [("date", "дата"), ("line", "линия"), ("grain", "зерно"), ("f1", "в/с"),
                                 ("f2", "1/с"), ("bran", "отруб"), ("kwh", "расход ээ")]}
    recs = []
    for r in rows:
        recs.append({
            "date": str(r.get(c["date"]))[:10], "line": r.get(c["line"]), "grain_t": _num(r.get(c["grain"])),
            "flour_top_t": _num(r.get(c["f1"])), "flour_first_t": _num(r.get(c["f2"])),
            "bran_t": _num(r.get(c["bran"])), "energy_kwh": _num(r.get(c["kwh"])),
            "source": f"{sheet.name}!row {r['_row']}",
        })
    return {"sheet": sheet.name, "records": recs}


def _arith(expr: str) -> float | None:
    """Evaluate a cell formula made only of numbers, + − × ÷ and brackets. Anything else returns None."""
    if len(expr) > 200 or not re.fullmatch(r"[\d.+\-*/() ]+", expr) or "**" in expr:
        return None
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        raise ValueError("not arithmetic")
    try:
        v = ev(ast.parse(expr, mode="eval"))
    except (ValueError, SyntaxError, ArithmeticError, RecursionError):
        return None
    return v if math.isfinite(v) else None


def parse_reference(sheet: Sheet) -> list[dict]:
    """Sheet 5: reference losses. Values are formulas like '=10*(55.3-0.02*790)*1850'."""
    out = []
    for r, row in enumerate(sheet.rows):
        if len(row) < 3 or not row[0]:
            continue
        label, raw = str(row[0]), row[2]
        val = _num(raw)
        if val is None and isinstance(raw, str) and raw.startswith("="):
            val = _arith(raw[1:])
        if val is not None:
            out.append({"label": label, "value": val, "source": sheet.cell_ref(r, 2)})
    return out


# ---------------------------------------------------------------- entry point

def import_files(files: list[tuple[str, bytes]]) -> dict:
    """Parse any mix of uploaded files. Returns a dict of recognised parts + warnings."""
    result: dict[str, Any] = {"params": None, "concrete_log": None, "metal_log": None,
                              "mill_log": None, "reference": None, "warnings": [], "sheets": []}
    for fname, data in files:
        if not data:
            result["warnings"].append(f"File \"{fname}\" is empty")
            continue
        for sh in read_workbook(data, fname):
            kind = classify(sh)
            result["sheets"].append({"file": fname, "sheet": sh.name, "kind": kind})
            try:
                if kind == "params":
                    result["params"] = parse_params(sh)
                elif kind == "concrete_log":
                    result["concrete_log"] = parse_concrete_log(sh)
                elif kind == "metal_log":
                    result["metal_log"] = parse_metal_log(sh)
                elif kind == "mill_log":
                    result["mill_log"] = parse_mill_log(sh)
                elif kind == "reference":
                    result["reference"] = parse_reference(sh)
                elif result["concrete_log"] is None and (rec := recover_log(sh.name, sh.rows)) is not None:
                    # the layout is unknown, but a shift log was found and its columns understood
                    result["concrete_log"] = rec
                    result["sheets"][-1]["kind"] = "concrete_log"
                    result["sheets"][-1]["recovered"] = True
                else:
                    result["warnings"].append(f"Sheet \"{sh.name}\" ({fname}): not recognised, skipped")
            except ImportError_ as e:
                result["warnings"].append(str(e))
    return result
