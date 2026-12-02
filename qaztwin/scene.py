"""The plant's own picture as the twin: a photo or a phone video becomes the background, machines become boxes.

The default path needs nothing: the user drags each stage onto the photo. If a local vision model is running
(Ollama with a vision model such as qwen3.5:9b), it suggests where the machines are; the user confirms. The model
only places boxes. It never produces a tenge, kWh or OEE figure, so the hybrid rule holds. No image leaves the
computer: the model runs locally and Claude is not used here.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

OLLAMA = os.environ.get("QAZTWIN_OLLAMA", "http://localhost:11434")
VLM = os.environ.get("QAZTWIN_VLM", "qwen3.5:9b")
KINDS = ["storage", "mixer", "press", "steam", "packaging", "conveyor", "generic"]
IMAGE_TYPES = {b"\xff\xd8\xff": ".jpg", b"\x89PNG": ".png", b"RIFF": ".webp"}
MAX_SIDE = 1600

PROMPT = f"""You are inspecting one photo of a small factory shop floor.
List only industrial machines or equipment that are clearly visible. Do not guess hidden equipment.
For each machine give:
- kind: one of {KINDS} (storage = silo, bin, hopper, pallet stack; mixer = concrete or mortar mixer; press = vibropress,
  moulding, cutting or forming machine; steam = curing or steam chamber, oven, kiln; packaging = wrapper, strapper,
  palletiser; conveyor = belt or roller line; generic = anything else)
- label: 2-5 words describing what you see
- bbox: [x1, y1, x2, y2] in 0-1000 coordinates relative to image width and height, top-left origin
- state: running only if you see motion blur, material flow, lights on or an operator at it; otherwise idle or unknown
- confidence: 0.0-1.0
Order machines left to right. Count people as operators_visible.
safety_issues: short phrases, only for things actually visible; empty list if none.
Return ONLY one JSON object (no markdown fences) with exactly these keys:
{{"machines":[{{"kind":"...","label":"...","bbox":[0,0,0,0],"state":"...","confidence":0.0}}],"operators_visible":0,"safety_issues":[]}}"""


class SceneError(ValueError):
    pass


def image_ext(data: bytes) -> str | None:
    for magic, ext in IMAGE_TYPES.items():
        if data.startswith(magic) and (ext != ".webp" or data[8:12] == b"WEBP"):
            return ext
    return None


def frame_from_video(data: bytes, at_s: float = 2.0) -> bytes:
    """One JPEG frame from a video, using ffmpeg if it is installed."""
    ff = shutil.which("ffmpeg")
    if not ff:
        raise SceneError("ffmpeg is not installed, so a video cannot be read here. Upload a photo instead, "
                         "or take a screenshot of the video.")
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "in.bin", Path(d) / "frame.jpg"
        src.write_bytes(data)
        for t in (at_s, 0):
            r = subprocess.run([ff, "-v", "error", "-y", "-ss", str(t), "-i", str(src), "-frames:v", "1",
                                "-vf", f"scale='min({MAX_SIDE},iw)':-2", "-q:v", "3", str(dst)],
                               capture_output=True, timeout=30)
            if r.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
                return dst.read_bytes()
    raise SceneError("Could not read a frame from this video. Try a photo, or an .mp4 or .mov file.")


def vlm_status() -> dict:
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1.5) as r:
            names = [m.get("name", "") for m in json.load(r).get("models", [])]
    except Exception:
        return {"available": False, "model": None,
                "label": "No local vision model: place the machines by hand"}
    model = VLM if VLM in names or f"{VLM}:latest" in names else None
    return {"available": model is not None, "model": model,
            "label": f"Local vision model: {model}" if model else
                     f"Ollama is running, but {VLM} is not installed: place the machines by hand"}


def suggest(image: bytes, nodes: list[dict], timeout: float = 90) -> dict:
    """Ask the local vision model where the machines are, then match its boxes to the chain's stages by kind."""
    st = vlm_status()
    if not st["available"]:
        raise SceneError(st["label"])
    body = {"model": st["model"], "stream": False, "think": False, "keep_alive": "10m",
            "options": {"temperature": 0, "num_ctx": 8192},
            "messages": [{"role": "user", "content": PROMPT, "images": [base64.b64encode(image).decode()]}]}
    req = urllib.request.Request(f"{OLLAMA}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            content = json.load(r)["message"]["content"]
    except Exception as e:
        raise SceneError(f"The local model did not answer: {type(e).__name__}") from e
    m = re.search(r"\{.*\}", content, re.S)  # structured output is unavailable on some Ollama builds: parse and check
    try:
        raw = json.loads(m.group(0)) if m else {}
    except ValueError:
        raw = {}
    found = []
    for x in (raw.get("machines") or [])[:12]:
        b = x.get("bbox") if isinstance(x, dict) else None
        if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)):
            continue
        x1, y1, x2, y2 = (max(0.0, min(1000.0, float(v))) for v in b)
        if x2 - x1 < 15 or y2 - y1 < 15:
            continue
        kind = x.get("kind") if x.get("kind") in KINDS else "generic"
        found.append({"kind": kind, "label": str(x.get("label") or kind)[:60],
                      "bbox": [x1 / 1000, y1 / 1000, x2 / 1000, y2 / 1000],
                      "state": x.get("state") if x.get("state") in ("running", "idle", "unknown") else "unknown",
                      "confidence": float(x["confidence"]) if isinstance(x.get("confidence"), (int, float)) else None})
    found.sort(key=lambda f: f["bbox"][0])
    placements, used = {}, set()
    for n in nodes:  # same kind first, then the next unused box from the left, in chain order
        if n["kind"] == "storage":
            continue
        pick = next((i for i, f in enumerate(found) if i not in used and f["kind"] == n["kind"]), None)
        if pick is not None:
            used.add(pick)
            placements[n["id"]] = {**found[pick], "source": "local model", "confirmed": False}
    safety = [str(s)[:120] for s in (raw.get("safety_issues") or [])[:5] if isinstance(s, str)]
    people = raw.get("operators_visible") if isinstance(raw.get("operators_visible"), int) else None
    return {"model": st["model"], "detected": found, "placements": placements,
            "unmatched": [f for i, f in enumerate(found) if i not in used],
            "operators_visible": people, "safety_issues": safety}


def clean_placements(raw: dict, node_ids: set[str]) -> dict:
    out = {}
    for nid, p in (raw or {}).items():
        if nid not in node_ids or not isinstance(p, dict):
            continue
        b = p.get("bbox")
        if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)):
            raise SceneError(f"Box for {nid} must be four numbers between 0 and 1")
        x1, y1, x2, y2 = (max(0.0, min(1.0, float(v))) for v in b)
        if x2 <= x1 or y2 <= y1:
            raise SceneError(f"Box for {nid} has no area")
        out[nid] = {"bbox": [x1, y1, x2, y2], "source": "manual" if p.get("source") != "local model" else "local model",
                    "confirmed": bool(p.get("confirmed", True)), "label": str(p.get("label") or "")[:60]}
    return out
