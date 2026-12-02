"""Equipment passports (PDF) → structured parameters with a verbatim quote for every value.

Offline path: pypdf text layer + patterns (works without an API key).
AI path (qaztwin.ai.extract_passport): Claude reads the PDF natively, scans included; the quotes it returns are
checked here against the text layer, so a value the document does not contain is never accepted silently.
"""
from __future__ import annotations

import io
import logging
import re

from pypdf import PdfReader

logging.getLogger("pypdf").setLevel(logging.ERROR)

NUM = r"(\d{1,7}(?:[.,]\d{1,4})?)"
MAX_TEXT = 60_000  # a passport is a few pages; longer text is truncated before any pattern runs
FIELDS = [  # key, unit, label, pattern (group 1 = value)
    ("power_kw", "kW", "Rated power", rf"мощность[^\n]*?{NUM}\s*кВт"),
    ("throughput", "m²/h", "Rated output", rf"производительность\s+{NUM}\s*м[²2]/час"),
    ("max_temp_c", "°C", "Critical temperature", rf"(?:критический[^\n>]*|аварийный[^\n>]*)>\s*{NUM}\s*°C"),
    ("max_vib_mm_s", "mm/s", "Alarm vibration", rf">\s*{NUM}\s*мм/с"),
    ("maintenance_interval_h", "engine h", "Service interval", rf"интервал[^\n]*?Каждые\s+{NUM}\s+моточасов"),
    ("diagnostic_at_h", "engine h", "Mandatory inspection at", rf"достижении\s+{NUM}\s+моточасов"),
    ("kwh_per_unit", "kWh/m²", "Energy per m²", rf"{NUM}\s*кВт·ч/м[²2]"),
    ("cycle_hours", "h", "Cycle length", rf"цикла[^\n]*?{NUM}\s*час"),
    ("kwh_per_cycle", "kWh", "Energy per cycle", rf"цикл\s+{NUM}\s*кВт·ч"),
]


class PassportError(ValueError):
    pass


def pdf_text(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception as e:
        raise PassportError(f"Could not read the PDF: {e}") from e


def _line_with(text: str, start: int, end: int) -> str:
    a = text.rfind("\n", 0, start) + 1
    b = text.find("\n", end)
    return text[a: b if b != -1 else len(text)].strip()


def parse_passport(text: str, filename: str = "") -> dict:
    """Pattern-based extraction. Every field keeps the line it was read from."""
    text = "\n".join(ln[:500] for ln in text[:MAX_TEXT].splitlines())
    if len(text.strip()) < 40:
        raise PassportError("This PDF has no text layer (it is a scan). Add a Claude API key to read scans, "
                            "or enter the machine's limits by hand.")
    fields = {}
    for key, unit, label, pat in FIELDS:
        m = re.search(pat, text, re.I)
        if m:
            fields[key] = {"value": float(m.group(1).replace(",", ".")), "unit": unit, "label": label,
                           "quote": _line_with(text, m.start(), m.end()), "confidence": "high", "verified": True}
    model = re.search(r"Модель:\s*([\w\-]+)", text)
    node = re.search(r"(node_\d+_\w+)", text)
    night = re.search(r"Ночная тарифная зона\s*\((\d{1,2}):\d{2}\s*[–-]\s*(\d{1,2}):\d{2}\)", text)
    title = next((ln.strip() for ln in text.splitlines()[1:3] if ln.strip()), filename)
    rules = [ln.strip("• ").strip() for ln in text.splitlines() if ln.strip().startswith("•")]
    return {"file": filename, "model": model.group(1) if model else None, "title": title,
            "node_id": node.group(1) if node else None, "fields": fields, "rules": rules,
            "recommended_night_zone": [int(night.group(1)), int(night.group(2))] if night else None,
            "method": "PDF text layer and patterns (no AI)"}


def verify_quotes(passport: dict, text: str) -> dict:
    """Mark each AI-extracted field as verified only if its quote and its number occur in the PDF text."""
    flat = re.sub(r"\s+", " ", text).lower()
    for f in passport.get("fields", {}).values():
        quote = re.sub(r"\s+", " ", str(f.get("quote") or "")).lower()
        num = f"{f['value']:g}" if isinstance(f.get("value"), (int, float)) else ""
        in_text = bool(quote) and quote[:60] in flat
        f["verified"] = in_text and (num in quote or num.replace(".", ",") in quote) if flat.strip() else None
    return passport


def apply_passport(twin: dict, passport: dict) -> str | None:
    """Write passport values into the matching node of the twin. Returns the node id, or None if no node fits."""
    nodes = twin.get("nodes", [])
    node = next((n for n in nodes if n["id"] == passport.get("node_id")), None)
    if node is None:
        low = (passport.get("title") or "").lower()
        kind = "press" if "пресс" in low else "steam" if ("пропар" in low or "камера" in low) else None
        node = next((n for n in nodes if n["kind"] == kind), None) if kind else None
    if node is None:
        return None
    f = passport["fields"]
    src = f"passport {passport.get('model') or passport.get('file')}"
    node["passport"] = {"model": passport.get("model"), "file": passport.get("file"), "method": passport.get("method"),
                        "rules": passport.get("rules", [])}
    limits = dict(node.get("limits") or {})
    for key in ("max_temp_c", "max_vib_mm_s"):
        if key in f and f[key].get("verified") is True:
            limits[key] = {"value": f[key]["value"], "source": f"{src}: «{f[key]['quote']}»"}
    if limits:
        node["limits"] = limits
    for key in ("maintenance_interval_h", "diagnostic_at_h", "kwh_per_cycle", "cycle_hours", "kwh_per_unit"):
        if key in f and f[key].get("verified") is True:
            if node.get(key) is not None and key not in node.get("passport_sources", {}):
                node.setdefault("file_values", {})[key] = node[key]  # what the spreadsheet said, kept for the cross-check
            node[key] = f[key]["value"]
            node.setdefault("passport_sources", {})[key] = f"{src}: «{f[key]['quote']}»"
    return node["id"]
