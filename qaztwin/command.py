"""Plain-language changes to the plant: "add a second press", "remove packaging", "mixer 20 m³/h", "3 shifts".

The parser turns a sentence (English or Russian) into a proposal: a new chain of stages and/or What-if
parameters. It never applies anything itself and never computes money: the app shows the proposal, the engine
prices it, and the person confirms. Deterministic, so it works without an API key.
"""
from __future__ import annotations

import copy
import re

# words that name a machine type, English and Russian stems
KIND_WORDS = [
    ("press", ("press", "пресс")), ("mixer", ("mixer", "смесител", "тестомес", "бсу")),
    ("steam", ("oven", "kiln", "chamber", "печь", "печи", "камер", "сушил")),
    ("packaging", ("packag", "wrap", "упаков")), ("cutter", ("cutter", "cnc", "saw", "резк", "чпу", "пил")),
    ("welder", ("weld", "assembl", "свар", "сборк")), ("mill", ("mill", "crusher", "grinder", "мельниц", "дробил")),
    ("extruder", ("extrud", "экструд")), ("filler", ("filler", "filling", "bottl", "розлив", "налив")),
    ("tank", ("tank", "silo", "ёмкост", "емкост", "силос", "резервуар")), ("sewing", ("sewing", "швейн")),
    ("storage", ("warehouse", "store", "склад")),
]
NAMES = {"press": "Press", "mixer": "Mixer", "steam": "Oven / chamber", "packaging": "Packaging line",
         "cutter": "Cutting machine", "welder": "Welding station", "mill": "Mill", "extruder": "Extruder",
         "filler": "Filling line", "tank": "Tank", "sewing": "Sewing line", "storage": "Warehouse", "generic": "Stage"}
NUM_WORDS = {"one": 1, "two": 2, "three": 3, "second": 2, "third": 3, "один": 1, "два": 2, "три": 3,
             "втор": 2, "трет": 3, "одн": 1}
MAX_STAGES = 8


def _kind(text: str) -> str | None:
    for kind, words in KIND_WORDS:
        if any(w in text for w in words):
            return kind
    return None


def _number(text: str) -> float | None:
    if m := re.search(r"(\d{1,6}(?:[.,]\d{1,3})?)", text):
        return float(m.group(1).replace(",", "."))
    for w, v in NUM_WORDS.items():
        if re.search(rf"\b{w}", text):
            return float(v)
    return None


def _find(nodes: list[dict], text: str, kind: str | None) -> dict | None:
    for n in nodes:  # a stage named in the sentence wins over its type
        if len(n["name"]) > 3 and n["name"].lower() in text:
            return n
    return next((n for n in nodes if n["kind"] == kind), None) if kind else None


def parse(text: str, nodes: list[dict]) -> dict:
    """Return {"action", "summary", "nodes"?, "whatif"?} or {"action": "unknown", "summary": hint}."""
    t = " " + re.sub(r"\s+", " ", str(text or "").lower())[:300] + " "
    nodes = copy.deepcopy(nodes)
    kind = _kind(re.split(r" after | после ", t)[0])  # "add a cutter after the press" adds a cutter

    if re.search(r"shift|смен", t):
        n = _number(t)
        if n and 1 <= n <= 3:
            return {"action": "whatif", "whatif": {"shifts": int(n)},
                    "summary": f"Scenario: work {int(n)} shift{'s' if n > 1 else ''} a day. The engine prices it below."}
    m = re.search(r"([+-]?\d{1,3})\s*%", t)
    if m and re.search(r"output|volume|expand|выпуск|объ[её]м|расшир|продаж", t):
        return {"action": "whatif", "whatif": {"volume_pct": float(m.group(1))},
                "summary": f"Scenario: output {float(m.group(1)):+g}%. The engine checks capacity and profit."}
    if re.search(r"\b(remove|delete|drop|убер|удал)", t):
        target = _find(nodes, t, kind)
        if target is None:
            return {"action": "unknown", "summary": "Which stage should go? Name it, for example \"remove the packaging line\"."}
        if len(nodes) <= 2:
            return {"action": "unknown", "summary": "The chain needs at least 2 stages."}
        nodes = [n for n in nodes if n["id"] != target["id"]]
        return {"action": "chain", "nodes": nodes, "summary": f"Remove “{target['name']}” from the line."}
    if re.search(r"\b(replace|swap|upgrade|faster|замен|быстр|поменя|обнов)", t) or re.search(r"\d\s*(m³|m3|м³|м3|m²|м²|pcs|шт|kg|кг|t|т)\s*/\s*(h|ч)", t):
        target = _find(nodes, t, kind)
        rate = re.search(r"(\d{1,6}(?:[.,]\d{1,3})?)\s*(m³|m3|м³|м3|m²|м²|pcs|шт|kg|кг|t|т)?\s*/\s*(h|ч)", t)
        if target is None:
            return {"action": "unknown", "summary": "Which machine should be replaced? For example \"replace the mixer with a 20 m³/h one\"."}
        if rate:
            old = target.get("throughput")
            target["throughput"] = float(rate.group(1).replace(",", "."))
            target["note"] = (f"Changed by command: was {old:g} {target.get('unit', '')}" if old else "Changed by command")
            target.setdefault("unit", (nodes[0].get("unit") or "m²/h"))
            return {"action": "chain", "nodes": nodes,
                    "summary": f"Replace “{target['name']}” with a {target['throughput']:g} {target.get('unit', '')} machine."}
        return {"action": "unknown", "summary": f"What should “{target['name']}” be replaced with? Give its rate, for example 20 m³/h."}
    if re.search(r"\b(add|another|second|new|install|добав|ещ[её]|втор|постав|купи)", t):
        if kind is None:
            return {"action": "unknown", "summary": "Which machine should be added? For example \"add a second press\" or \"add a packaging line\"."}
        same = [n for n in nodes if n["kind"] == kind]
        if kind == "press" and same:  # a second press in parallel is a capacity scenario, not a new stage
            return {"action": "whatif", "whatif": {"press_count": 2},
                    "summary": "Scenario: a second press in parallel. The engine shows whether it pays back."}
        if len(nodes) >= MAX_STAGES:
            return {"action": "unknown", "summary": f"The line already has {MAX_STAGES} stages, the most this version models."}
        new = {"id": None, "name": NAMES.get(kind, "Stage") + (f" {len(same) + 1}" if same else ""), "kind": kind,
               "power_kw": 0.0, "mode": "manual", "note": "Added by command: enter its power and rate on the Plant screen"}
        tail = t.split(" after ", 1)[1] if " after " in t else t.split(" после ", 1)[1] if " после " in t else ""
        after = _find(nodes, tail, _kind(tail)) if tail else None
        pos = (nodes.index(after) + 1) if after else (nodes.index(same[-1]) + 1) if same else max(1, len(nodes) - 1)
        nodes.insert(pos, new)
        return {"action": "chain", "nodes": nodes,
                "summary": f"Add “{new['name']}” after “{nodes[pos - 1]['name']}”."}
    return {"action": "unknown",
            "summary": "Try: \"add a packaging line\", \"remove the mixer\", \"replace the mixer with 20 m³/h\", "
                       "\"work 3 shifts\", \"output +15%\" or \"add a second press\"."}
