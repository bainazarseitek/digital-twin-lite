"""FastAPI server: company accounts, import, twin, analysis, What-If, Pro webhook and the static UI.

Local by default (binds 127.0.0.1). The plant pushes telemetry to POST /webhook; the server never connects to
plant equipment and has no endpoint that sends a command to a machine.
"""
from __future__ import annotations

import contextlib
import hmac
import json
import math
import os
import random
import re
import socket
import threading
import time
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import advisor, checks, command, connectors, engine, importer, passports, predict, scene
from .importer import ImportError_, ParsedParams
from .live import CANONICAL, PROFILES, Live, TelemetryError, node_limits

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "dataset"
STATIC = Path(__file__).parent / "static"
DEMO_ID = "astana-beton-prom"
MAX_UPLOAD = 20 * 1024 * 1024
MAX_MEDIA = 80 * 1024 * 1024  # a one-minute phone video
MAX_WEBHOOK = 64 * 1024
INDUSTRIES = {"concrete_jbi": "Precast concrete and paving tile", "metal_fabrication": "Metal fabrication",
              "flour_mill": "Flour mill", "bakery": "Bakery and confectionery", "dairy": "Dairy",
              "meat": "Meat processing", "beverages": "Drinks and water bottling", "plastics": "Plastic pipes and film",
              "brick": "Brick and ceramics", "furniture": "Furniture and woodwork", "textile": "Sewing and textiles",
              "printing": "Printing and cardboard packaging", "chemicals": "Paints and household chemicals",
              "oil_press": "Sunflower oil pressing", "feed_mill": "Animal feed", "pharma": "Pharmaceuticals and supplements",
              "glass": "Glass and windows"}
NODE_KINDS = {"storage": "Storage", "mixer": "Mixer", "press": "Press / moulding",
              "steam": "Chamber / oven (cycles)", "packaging": "Packaging", "tank": "Tank / vessel",
              "cutter": "Cutting / CNC", "welder": "Welding / assembly", "mill": "Mill / crusher",
              "extruder": "Extruder", "filler": "Filling / bottling", "sewing": "Sewing line", "generic": "Other"}
# Starting chain per industry: (name, kind, unit). The plant renames, adds or removes stages; nothing here is a figure.
CHAINS = {
    "concrete_jbi": [("Raw materials", "storage", ""), ("Concrete mixer", "mixer", "m³/h"), ("Vibropress", "press", "m²/h"),
                     ("Curing chamber", "steam", ""), ("Packaging line", "packaging", ""), ("Finished goods", "storage", "")],
    "metal_fabrication": [("Sheet metal store", "storage", ""), ("Plasma cutting", "cutter", "t/h"), ("Press brake", "press", "pcs/h"),
                          ("Welding", "welder", "pcs/h"), ("Paint booth", "steam", ""), ("Finished goods", "storage", "")],
    "flour_mill": [("Grain silos", "tank", ""), ("Cleaning", "generic", "t/h"), ("Roller mill", "mill", "t/h"),
                   ("Sifting", "generic", "t/h"), ("Bagging", "packaging", ""), ("Flour store", "storage", "")],
    "bakery": [("Flour store", "storage", ""), ("Dough mixer", "mixer", "kg/h"), ("Divider and moulder", "press", "pcs/h"),
               ("Proofing and oven", "steam", ""), ("Packaging", "packaging", ""), ("Dispatch", "storage", "")],
    "dairy": [("Milk reception", "tank", ""), ("Separator", "mixer", "l/h"), ("Pasteuriser", "steam", ""),
              ("Filling", "filler", "pcs/h"), ("Cold store", "storage", "")],
    "meat": [("Cold store", "storage", ""), ("Grinder", "mill", "kg/h"), ("Mixer", "mixer", "kg/h"),
             ("Filler", "filler", "kg/h"), ("Smoking chamber", "steam", ""), ("Packaging", "packaging", ""), ("Dispatch", "storage", "")],
    "beverages": [("Water tank", "tank", ""), ("Filtration", "generic", "l/h"), ("Blow moulder", "press", "pcs/h"),
                  ("Filling and capping", "filler", "pcs/h"), ("Shrink wrap", "packaging", ""), ("Warehouse", "storage", "")],
    "plastics": [("Resin silo", "tank", ""), ("Extruder", "extruder", "kg/h"), ("Cooling bath", "tank", ""),
                 ("Cutting", "cutter", "pcs/h"), ("Warehouse", "storage", "")],
    "brick": [("Clay yard", "storage", ""), ("Crusher", "mill", "t/h"), ("Mixer", "mixer", "t/h"),
              ("Extruder", "extruder", "pcs/h"), ("Drying and kiln", "steam", ""), ("Packaging", "packaging", ""), ("Yard", "storage", "")],
    "furniture": [("Timber store", "storage", ""), ("Panel saw", "cutter", "pcs/h"), ("CNC router", "cutter", "pcs/h"),
                  ("Assembly", "welder", "pcs/h"), ("Paint booth", "steam", ""), ("Warehouse", "storage", "")],
    "textile": [("Fabric store", "storage", ""), ("Cutting table", "cutter", "pcs/h"), ("Sewing line", "sewing", "pcs/h"),
                ("Ironing", "press", "pcs/h"), ("Packaging", "packaging", ""), ("Warehouse", "storage", "")],
    "printing": [("Paper store", "storage", ""), ("Printing press", "press", "sheets/h"), ("Die cutter", "cutter", "sheets/h"),
                 ("Folder-gluer", "welder", "pcs/h"), ("Packaging", "packaging", ""), ("Warehouse", "storage", "")],
    "oil_press": [("Seed silos", "tank", ""), ("Cleaning and hulling", "mill", "t/h"), ("Screw press", "press", "t/h"),
                  ("Filtration", "tank", ""), ("Bottling", "filler", "pcs/h"), ("Warehouse", "storage", "")],
    "feed_mill": [("Grain silos", "tank", ""), ("Hammer mill", "mill", "t/h"), ("Mixer", "mixer", "t/h"),
                  ("Pellet press", "press", "t/h"), ("Cooler and dryer", "steam", ""), ("Bagging", "packaging", ""), ("Warehouse", "storage", "")],
    "pharma": [("Raw materials", "storage", ""), ("Granulator mixer", "mixer", "kg/h"), ("Tablet press", "press", "pcs/h"),
               ("Coating drum", "steam", ""), ("Blister packing", "packaging", ""), ("Quarantine store", "storage", "")],
    "glass": [("Glass sheet store", "storage", ""), ("Cutting table", "cutter", "pcs/h"), ("Edge grinding", "mill", "pcs/h"),
              ("Tempering furnace", "steam", ""), ("Assembly", "welder", "pcs/h"), ("Warehouse", "storage", "")],
    "chemicals": [("Raw materials", "storage", ""), ("Dispersion tank", "tank", ""), ("Mixer", "mixer", "kg/h"),
                  ("Filling", "filler", "pcs/h"), ("Labelling and packing", "packaging", ""), ("Warehouse", "storage", "")],
}
MAX_FILES = 12
MAX_UNKNOWN_DEVICES = 50
NODE_FIELDS = {"name": str, "kind": str, "power_kw": float, "throughput": float, "unit": str, "mode": str,
               "cycles_per_day": float, "cycle_hours": float, "kwh_per_cycle": float,
               "idle_preheat_h_day": float, "maintenance_interval_h": float, "note": str}
PARAM_FIELDS = {  # editable plant parameters → (section, key, source key)
    "tariff_day": ("tariff", "day", "tariff_day"), "tariff_night": ("tariff", "night", "tariff_night"),
    "price": ("product", "price", "price"), "material": ("costs", "material", "material_cost"),
    "payroll_month": ("costs", "payroll_month", "payroll_month"),
    "defect_norm": ("quality", "defect_norm", "defect_norm"),
    "working_days": ("schedule", "working_days", "working_days"),
    "shifts_per_day": ("schedule", "shifts_per_day", "shifts_per_day"),
    "nominal_output_day": ("product", "nominal_output_day", "nominal_output_day"),
}


def _benchmarks() -> dict:
    try:
        return json.loads((DATASET / "benchmarks_kz.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"industries": {}}


def _slug(name: str) -> str:
    table = str.maketrans("абвгдежзийклмнопрстуфхцчшщыэюя", "abvgdezziiklmnoprstufhccss_eua")
    s = re.sub(r"[^a-z0-9]+", "-", name.lower().translate(table)).strip("-")
    return s or f"company-{int(time.time())}"


class Store:
    """All companies of this installation. One JSON file per company in the runtime folder."""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.dir = Path(os.environ.get("QAZTWIN_DATA") or ROOT / "data" / "runtime")
        self.bench = _benchmarks()
        self.companies: dict[str, dict] = {}
        self.active: str | None = None
        self.live = Live()
        self.sim: threading.Thread | None = None
        self.sim_run = 0  # bumped by a reset so that a running replay stops
        self._load()
        if DEMO_ID not in self.companies and (DATASET / "QazTwin_Lite_DataPack.xlsx").exists():
            self.load_demo()  # the hackathon's case data pack is not redistributed; see README
        self.load_demo_plants()
        self.active = self.active or (DEMO_ID if DEMO_ID in self.companies else next(iter(self.companies), None))

    # ---- persistence
    def _load(self) -> None:
        if not self.dir.is_dir():
            return
        for f in sorted(self.dir.glob("*.json")):
            try:
                c = json.loads(f.read_text(encoding="utf-8"))
                if isinstance(c, dict) and c.get("id") and isinstance(c.get("twin"), dict):
                    for n in c["twin"].get("nodes", []):  # telemetry does not survive a restart
                        n["mode"] = "manual"
                        n.pop("motohours_live", None)
                    self.companies[c["id"]] = c
            except (OSError, ValueError):
                continue  # a damaged file must not stop the app

    def save(self, c: dict) -> None:
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            tmp = self.dir / f"{c['id']}.json.tmp"
            tmp.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.dir / f"{c['id']}.json")
        except OSError:
            pass  # read-only folder: keep working in memory

    # ---- companies
    def new_company(self, name: str, industry: str, cid: str | None = None) -> dict:
        cid = cid or _slug(name)
        base, i = cid, 2
        while cid in self.companies:
            cid, i = f"{base}-{i}", i + 1
        twin = engine.build_twin(ParsedParams(title=name, values={}, nodes=[]), None, self.bench, industry)
        twin["nodes"] = [
            {"id": f"node_{i}_{_slug(nm).replace('-', '_')[:40]}", "order": i, "name": nm, "kind": kind, "power_kw": 0.0,
             "source": "industry template", "note": "", "mode": "manual", **({"unit": unit} if unit else {})}
            for i, (nm, kind, unit) in enumerate(CHAINS.get(industry, CHAINS["concrete_jbi"]), 1)]
        c = {"id": cid, "name": name, "industry": industry, "created": datetime.now().isoformat(timespec="seconds"),
             "twin": twin, "log": None, "metal_log": None, "mill_log": None, "reference": None,
             "passports": [], "warnings": [], "sheets": [], "has_data": False}
        self.companies[cid] = c
        return c

    def company(self) -> dict:
        c = self.companies.get(self.active or "")
        if c is None:
            raise HTTPException(404, "No company selected")
        return c

    def load_demo(self) -> dict:
        files = [(p.name, p.read_bytes()) for p in sorted(DATASET.glob("*")) if p.suffix.lower() in (".xlsx", ".pdf")]
        if not files:
            raise HTTPException(500, "The dataset/ folder with the demo data was not found")
        self.companies.pop(DEMO_ID, None)
        c = self.new_company("AstanaBetonProm", "concrete_jbi", DEMO_ID)
        self.import_files(c, files)
        return c

    def switch_to(self, cid: str) -> None:
        """Make a company active. Live readings belong to one plant, so the stream is reset and a running
        simulation stops; otherwise one plant's sensors would show (and block the simulator) in another."""
        if cid != self.active:
            self.sim_run += 1
            self.live.reset()
        self.active = cid

    def load_demo_plants(self) -> None:
        """Fictional plants in other industries (scripts/make_demo_plants.py), each imported like an upload."""
        for path in sorted((DATASET / "demo_plants").glob("*.xlsx")):
            cid = "demo-" + path.stem.replace("_", "-")
            if cid in self.companies:
                continue
            title = importer.import_files([(path.name, path.read_bytes())])["params"].title or path.stem
            name = re.sub(r"^ТОО\s*", "", title).split("(")[0].strip(" «»") or path.stem
            industry = next((k for k in INDUSTRIES if k in path.stem), "concrete_jbi")
            for word, ind in (("bakery", "bakery"), ("metal", "metal_fabrication"), ("beverages", "beverages"),
                              ("brick", "brick"), ("concrete", "concrete_jbi")):
                if word in path.stem:
                    industry = ind
            c = self.new_company(name, industry, cid)
            try:
                self.import_files(c, [(path.name, path.read_bytes())])
            except Exception:  # a broken demo file must never stop the server
                self.companies.pop(cid, None)

    # ---- import
    def import_files(self, c: dict, files: list[tuple[str, bytes]]) -> dict:
        tables = [(n, d) for n, d in files if not n.lower().endswith(".pdf")]
        pdfs = [(n, d) for n, d in files if n.lower().endswith(".pdf")]
        report: dict[str, Any] = {"sheets": [], "warnings": [], "passports": []}
        if tables:
            imp = importer.import_files(tables)  # raises ImportError_ on an unreadable or unsupported file
            known = [s for s in imp["sheets"] if s["kind"] != "unknown"]
            if not known and not pdfs:
                raise ImportError_("No known sheet in this file. Expected plant parameters (columns «Параметр» and "
                                   "«Значение») or a shift log (date, shift, output, defects).")
            report["sheets"], report["warnings"] = imp["sheets"], list(imp["warnings"])
            if imp["params"] is not None:
                log = imp["concrete_log"] or c.get("log")
                c["twin"] = engine.build_twin(imp["params"], log, self.bench, c["industry"])
                self._add_end_caps(c["twin"])
                c["has_data"] = True
                c["name"] = c["name"] or c["twin"]["company"]
                for p in c["passports"]:
                    passports.apply_passport(c["twin"], p)
            elif imp["concrete_log"] is not None and not c.get("has_data"):
                report["warnings"].append("The shift log was loaded, but there is no parameters sheet: enter tariffs "
                                          "and prices by hand or upload the parameters sheet.")
            for key, name in (("concrete_log", "log"), ("metal_log", "metal_log"), ("mill_log", "mill_log"),
                              ("reference", "reference")):
                if imp[key] is not None:
                    c[name] = imp[key]
            c["sheets"] = [s for s in c["sheets"] if s["file"] not in {n for n, _ in tables}] + imp["sheets"]
        for name, data in pdfs:
            p = self._read_passport(name, data)
            node_id = passports.apply_passport(c["twin"], p)
            p["applied_to"] = node_id
            if node_id is None:
                report["warnings"].append(f"Passport \"{name}\" was read, but no matching stage was found in the chain")
            c["passports"] = [x for x in c["passports"] if x.get("file") != name] + [p]
            report["passports"].append(p)
        c["warnings"] = report["warnings"]
        self.save(c)
        return report

    @staticmethod
    def _add_end_caps(twin: dict) -> None:
        """A chain runs from raw materials to the warehouse; the data pack lists only the machines in between."""
        nodes = twin["nodes"]
        if not nodes or any(n["kind"] == "storage" for n in nodes):
            return
        cap = lambda nid, name: {"id": nid, "name": name, "kind": "storage", "power_kw": 0.0, "mode": "manual",
                                 "source": "added automatically: start and end of the chain", "note": ""}
        twin["nodes"] = [cap("node_0_raw", "Raw materials")] + nodes + [cap("node_9_warehouse", "Finished goods")]
        for i, n in enumerate(twin["nodes"], 1):
            n["order"] = i

    @staticmethod
    def _read_passport(name: str, data: bytes) -> dict:
        text = passports.pdf_text(data)
        try:
            return passports.parse_passport(text, name)
        except passports.PassportError:
            from . import ai  # scans have no text layer: only Claude can read them
            if not ai.available():
                raise
            return passports.verify_quotes(ai.extract_passport(data, name), text)

    # ---- results
    def analysis(self, c: dict) -> dict:
        twin = c["twin"]
        try:
            a = engine.analyze(twin, c.get("log"), c.get("reference"))
            press = next((n for n in twin["nodes"] if n["kind"] == "press"), None)
            if press and press.get("motohours_live"):
                a["maintenance"] = engine.maintenance(twin, c.get("log"), press["motohours_live"])
            a["ready"] = True
        except Exception as e:  # an unfinished twin (no tariffs, no nodes yet) is a normal state, not a crash
            return {"ready": False, "message": "Not enough data to calculate. Upload the plant parameters and the "
                                               "shift log, or fill them in by hand.", "detail": str(e),
                    "losses": {"items": [], "total": 0}}
        a["kpis"] = advisor.kpi_cards(twin, a)
        a["recommendations"] = advisor.recommendations(twin, a)
        try:
            a["checks"] = checks.run(c, a)
        except Exception as e:  # a check must never take the analysis down
            a["checks"] = {"items": [], "counts": {}, "total": 0, "error": str(e)}
        try:
            a["predictive"] = predict.plan(twin, self.live.snapshot()["nodes"], (a.get("totals") or {}).get("motohours_last"))
        except Exception as e:  # neither must the maintenance forecast
            a["predictive"] = {"machines": [], "next": [], "trained": False, "error": str(e)}
        a["other"] = self.other_industries(c)
        return a

    def other_industries(self, c: dict) -> dict:
        ind, out = self.bench.get("industries", {}), {}
        tariff = c["twin"]["tariff"].get("day")
        try:
            if c.get("metal_log"):
                out["metal"] = engine.analyze_metal(c["metal_log"], ind.get("metal_fabrication", {}), tariff)
            if c.get("mill_log"):
                out["mill"] = engine.analyze_mill(c["mill_log"], ind.get("flour_mill", {}), tariff)
        except Exception as e:
            out["error"] = str(e)
        return out

    def twin_for_node(self, node_id: Any) -> dict | None:
        order = [self.companies.get(self.active or "")] + list(self.companies.values())
        for c in order:
            if c and any(n["id"] == node_id for n in c["twin"]["nodes"]):
                return c["twin"]
        c = self.companies.get(self.active or "")
        return c["twin"] if c else None


def public_company(c: dict) -> dict:
    return {"id": c["id"], "name": c["name"], "industry": c["industry"],
            "industry_name": INDUSTRIES.get(c["industry"], c["industry"]), "created": c.get("created"),
            "has_data": bool(c.get("has_data")), "sheets": c.get("sheets", []), "warnings": c.get("warnings", []),
            "passports": [{"file": p.get("file"), "model": p.get("model"), "title": p.get("title"),
                           "method": p.get("method"), "applied_to": p.get("applied_to"), "fields": p.get("fields"),
                           "rules": p.get("rules")} for p in c.get("passports", [])],
            "log_rows": len((c.get("log") or {}).get("records", [])), "stages": len(c["twin"]["nodes"]),
            "recovery": ({k: c["log"].get(k) for k in ("sheet", "header_rows", "mapping", "findings")}
                         | {"quarantined": len(c["log"].get("quarantined") or [])})
                        if (c.get("log") or {}).get("recovered") else None}


def create_app() -> FastAPI:
    app = FastAPI(title="QazTwin Lite", docs_url="/api/docs", redoc_url=None)
    store = Store()
    app.state.store = store

    def ai_status() -> dict:
        from . import ai
        return ai.status()

    allowed = {h.strip().lower() for h in os.environ.get("QAZTWIN_ALLOWED_HOSTS", "").split(",") if h.strip()}
    allowed |= {"localhost", "127.0.0.1", "::1", "testserver"}
    bind = os.environ.get("QAZTWIN_HOST", "127.0.0.1")
    if bind not in ("0.0.0.0", "::"):
        allowed.add(bind.lower())

    def _host_of(value: str) -> str:
        v = value.split("://", 1)[-1].split("/", 1)[0]
        return v.rsplit(":", 1)[0].strip("[]").lower() if v.count(":") <= 1 or v.startswith("[") else v.lower()

    @app.middleware("http")
    async def _security_headers(request: Request, call_next):
        open_bind = bind in ("0.0.0.0", "::") and not os.environ.get("QAZTWIN_ALLOWED_HOSTS")
        if not open_bind and _host_of(request.headers.get("host", "")) not in allowed:
            return JSONResponse({"detail": "Host not allowed"}, status_code=400)  # blocks DNS rebinding
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD", "OPTIONS") and origin and origin != "null" and \
                _host_of(origin) != _host_of(request.headers.get("host", "")):
            return JSONResponse({"detail": "Cross-site request refused"}, status_code=403)  # another page in the browser
        if request.method not in ("GET", "HEAD", "OPTIONS") and origin == "null":
            return JSONResponse({"detail": "Cross-site request refused"}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if not request.url.path.startswith("/api/docs"):  # the API explorer loads its own assets
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                "object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        return response

    @app.exception_handler(ImportError_)
    async def _import_error(_: Request, e: ImportError_):
        return JSONResponse({"detail": str(e)}, status_code=400)

    @app.exception_handler(passports.PassportError)
    async def _passport_error(_: Request, e: passports.PassportError):
        return JSONResponse({"detail": str(e)}, status_code=400)

    # ------------------------------------------------------------ service
    @app.get("/api/health")
    def health():
        return {"ok": True, "app": "QazTwin Lite", "company": store.active, "ai": ai_status()}

    # ------------------------------------------------------------ companies ("account")
    @app.get("/api/company")
    def companies():
        return {"active": store.active, "companies": [public_company(c) for c in store.companies.values()],
                "industries": INDUSTRIES}

    @app.post("/api/company")
    def create_company(body: dict = Body(...)):
        name = str(body.get("name") or "").strip()
        industry = body.get("industry") or "concrete_jbi"
        if not 2 <= len(name) <= 80:
            raise HTTPException(400, "Enter a company name (2 to 80 characters)")
        if industry not in INDUSTRIES:
            raise HTTPException(400, "Unknown industry")
        with store.lock:
            c = store.new_company(name, industry)
            store.switch_to(c["id"])
            store.save(c)
        return public_company(c)

    @app.post("/api/company/select")
    def select_company(body: dict = Body(...)):
        if body.get("id") not in store.companies:
            raise HTTPException(404, "Company not found")
        store.switch_to(body["id"])
        return public_company(store.company())

    @app.post("/api/demo")
    def demo():
        with store.lock:
            c = store.load_demo()
            store.switch_to(c["id"])
            store.live.reset()
        return public_company(c)

    # ------------------------------------------------------------ import
    @app.post("/api/import")
    def import_(files: list[UploadFile] = File(...)):
        if len(files) > MAX_FILES:
            raise HTTPException(400, f"Upload at most {MAX_FILES} files at a time")
        blobs = []
        for f in files:
            data = f.file.read(MAX_UPLOAD + 1)
            if len(data) > MAX_UPLOAD:
                raise HTTPException(413, f"File \"{f.filename}\" is larger than 20 MB")
            name = Path(f.filename or "file").name
            if not name.lower().endswith((".xlsx", ".xlsm", ".csv", ".txt", ".pdf")):
                raise HTTPException(400, f"Unsupported format: \"{name}\". Upload Excel (.xlsx), CSV, or an "
                                         "equipment passport as PDF.")
            blobs.append((name, data))
        with store.lock:
            c = store.company()
            report = store.import_files(c, blobs)
        return {"ok": True, "company": public_company(c), **report}

    # ------------------------------------------------------------ connectors: pull files from where they live
    def _sync(c: dict, conn: dict) -> dict:
        """Download and import one source. The download happens outside the lock; the import inside it."""
        try:
            data = connectors.fetch(conn["download"])
            with store.lock:
                report = store.import_files(c, [(conn["file"], data)])
            conn.update(status="ok", message=f"{len(report.get('sheets', []))} sheets imported, "
                                             f"{len(report.get('warnings', []))} warnings", bytes=len(data))
        except (connectors.ConnectorError, importer.ImportError_, HTTPException) as e:
            conn.update(status="error", message=str(getattr(e, "detail", e))[:300])
        conn["last_sync"] = datetime.now().isoformat(timespec="seconds")
        conn.setdefault("history", []).insert(0, {"at": conn["last_sync"], "status": conn["status"], "message": conn["message"]})
        conn["history"] = conn["history"][:10]
        with store.lock:
            store.save(c)
        return conn

    @app.get("/api/connectors")
    def list_connectors():
        return {"connectors": store.company().get("connectors", []), "every": list(connectors.EVERY)}

    @app.post("/api/connectors")
    def add_connector(body: dict = Body(...)):
        c = store.company()
        try:
            download, kind, fname = connectors.normalise(str(body.get("url") or ""))
        except connectors.ConnectorError as e:
            raise HTTPException(400, str(e)) from None
        every = body.get("every") if body.get("every") in connectors.EVERY else "manual"
        conns = c.setdefault("connectors", [])
        if len(conns) >= 10:
            raise HTTPException(400, "At most 10 sources per company")
        conn = {"id": f"src_{int(time.time() * 1000) % 10**8}", "url": str(body["url"])[:2000], "download": download,
                "kind": kind, "file": fname, "every": every, "status": "new", "message": "", "last_sync": None}
        conns.append(conn)
        return {"connector": _sync(c, conn), "company": public_company(c)}

    @app.post("/api/connectors/{cid}/sync")
    def sync_connector(cid: str):
        c = store.company()
        conn = next((x for x in c.get("connectors", []) if x["id"] == cid), None)
        if conn is None:
            raise HTTPException(404, "Source not found")
        return {"connector": _sync(c, conn), "company": public_company(c)}

    @app.delete("/api/connectors/{cid}")
    def delete_connector(cid: str):
        with store.lock:
            c = store.company()
            c["connectors"] = [x for x in c.get("connectors", []) if x["id"] != cid]
            store.save(c)
        return {"ok": True}

    def _scheduler() -> None:  # pulls scheduled sources for every company, once a minute
        while True:
            time.sleep(60)
            now = datetime.now()
            for c in list(store.companies.values()):
                for conn in list(c.get("connectors", [])):
                    if connectors.due(conn, now):
                        with contextlib.suppress(Exception):  # one broken source must not stop the others
                            _sync(c, conn)

    threading.Thread(target=_scheduler, daemon=True).start()

    # ------------------------------------------------------------ twin and chain builder
    @app.get("/api/twin")
    def twin():
        return store.company()["twin"]

    @app.put("/api/twin/nodes")
    def put_nodes(body: dict = Body(...)):
        nodes = body.get("nodes")
        if not isinstance(nodes, list) or not 2 <= len(nodes) <= 8:
            raise HTTPException(400, "The chain needs 2 to 8 stages")
        with store.lock:
            c = store.company()
            if body.get("company") not in (None, c["id"]):  # another tab switched the plant meanwhile
                raise HTTPException(409, "Another window switched to a different company. Reload the page and try again.")
            old = {n["id"]: n for n in c["twin"]["nodes"]}
            result, seen = [], set()
            for i, raw in enumerate(nodes, 1):
                if not isinstance(raw, dict):
                    raise HTTPException(400, "Each stage must be an object")
                node = dict(old.get(raw.get("id"), {"source": "entered by hand", "note": "", "mode": "manual"}))
                for key, cast in NODE_FIELDS.items():
                    if key not in raw:
                        continue
                    v = raw[key]
                    try:
                        node[key] = None if v in (None, "") else cast(v)
                    except (TypeError, ValueError):
                        raise HTTPException(400, f"Stage {i}: {key} must be a number") from None
                    if cast is float and node[key] is not None and not 0 <= node[key] < 1e7:
                        raise HTTPException(400, f"Stage {i}: {key} is out of range")
                if not (node.get("name") or "").strip():
                    raise HTTPException(400, f"Stage {i}: enter a name")
                if node.get("kind") not in NODE_KINDS:
                    raise HTTPException(400, f"Stage {i}: unknown stage type")
                if node.get("mode") not in ("manual", "live"):
                    node["mode"] = "manual"
                node["power_kw"] = node.get("power_kw") or 0.0
                nid = raw.get("id") if raw.get("id") in old and raw.get("id") not in seen else None
                node["id"] = nid or f"node_{int(time.time() * 1000) % 100000}_{i}"
                node["order"] = i
                seen.add(node["id"])
                result.append(node)
            c["twin"]["nodes"] = result
            store.save(c)
        return c["twin"]

    @app.put("/api/twin/params")
    def put_params(body: dict = Body(...)):
        with store.lock:
            c = store.company()
            for key, v in body.items():
                if key not in PARAM_FIELDS:
                    raise HTTPException(400, f"Unknown parameter: {key}")
                try:
                    x = float(v)
                except (TypeError, ValueError):
                    raise HTTPException(400, f"{key} must be a number") from None
                if not 0 <= x < 1e12:
                    raise HTTPException(400, f"{key} is out of range")
                sec, k, src = PARAM_FIELDS[key]
                c["twin"][sec][k] = int(x) if key in ("working_days", "shifts_per_day") else x
                c["twin"]["sources"][src] = "entered by hand"
            store.save(c)
        return c["twin"]

    # ------------------------------------------------------------ analysis
    @app.get("/api/state")
    def state():
        c = store.company()
        return {"company": public_company(c), "twin": c["twin"], "analysis": store.analysis(c),
                "node_kinds": NODE_KINDS, "ai": ai_status(), "scene": _scene(c)}

    @app.get("/api/analysis")
    def analysis():
        return store.analysis(store.company())

    @app.post("/api/line")
    def line(body: dict = Body(default={})):
        c = store.company()
        raw = body.get("speeds") if isinstance(body.get("speeds"), dict) else {}
        speeds = {str(k)[:64]: float(v) for k, v in list(raw.items())[:20]
                  if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)}
        return engine.line_balance(c["twin"], c.get("log"), speeds)

    @app.get("/api/trends")
    def trends():
        c = store.company()
        return engine.trends(c["twin"], c.get("log"))

    @app.get("/api/maintenance")
    def maintenance_plan():
        """Predictive maintenance with the latest live readings; cheap, so the 3D floor can poll it."""
        c = store.company()
        recs = (c.get("log") or {}).get("records", [])
        hours = max((r["motohours"] for r in recs if r.get("motohours") is not None), default=None)
        return predict.plan(c["twin"], store.live.snapshot()["nodes"], hours)

    def _numbers(body: dict, allowed: set[str]) -> dict:
        out = {}
        for k, v in (body or {}).items():
            if k not in allowed or v is None:
                continue
            if isinstance(v, bool):
                out[k] = v
                continue
            try:
                out[k] = float(v)
            except (TypeError, ValueError):
                raise HTTPException(422, f"{k} must be a number") from None
        return out

    @app.post("/api/twin/command")
    def twin_command(body: dict = Body(...)):
        """A sentence becomes a proposal; chain changes are applied only when the person confirms (PUT nodes)."""
        c = store.company()
        text = str(body.get("text") or "")[:300]
        out = command.parse(text, c["twin"]["nodes"])
        if out["action"] == "whatif":
            try:
                base = engine.whatif(c["twin"], c.get("log"), {})
                scen = engine.whatif(c["twin"], c.get("log"), out["whatif"])
                out["result"] = {"baseline": base, "scenario": scen, "delta_profit": scen["profit"] - base["profit"]}
            except Exception:
                out["result"] = None
        return out

    @app.post("/api/whatif")
    def whatif(body: dict = Body(default={})):
        c = store.company()
        p = _numbers(body, set(engine.WHATIF_DEFAULTS))
        for k, lo, hi in (("material_price_pct", -90, 300), ("price_pct", -90, 300), ("volume_pct", -100, 300),
                          ("shifts", 1, 3), ("downtime_h_day", 0, 24), ("defect_rate", 0, 1), ("night_cycles", 0, 4),
                          ("press_count", 1, 5), ("tariff_day", 0, 1000), ("tariff_night", 0, 1000)):
            if k in p and not isinstance(p[k], bool):
                p[k] = min(hi, max(lo, p[k]))
        try:
            base = engine.whatif(c["twin"], c.get("log"), {})
            scen = engine.whatif(c["twin"], c.get("log"), p)
        except Exception:
            raise HTTPException(400, "Not enough data for a scenario: the plant parameters are needed") from None
        return {"baseline": base, "scenario": scen, "delta_profit": scen["profit"] - base["profit"]}

    @app.post("/api/optimize")
    def optimize(body: dict = Body(default={})):
        c = store.company()
        p = _numbers(body, {"demand_pct", "service_cost"})
        try:
            return engine.optimize(c["twin"], c.get("log"), min(100.0, max(0.0, p.get("demand_pct", 0.0))),
                                   max(0.0, p.get("service_cost", 0.0)))
        except Exception:
            raise HTTPException(400, "Not enough data to search for a plan") from None

    @app.post("/api/capex")
    def capex(body: dict = Body(default={})):
        c = store.company()
        p = _numbers(body, {"price_tg", "demand_pct"})
        try:
            return engine.capex(c["twin"], c.get("log"), max(1.0, p.get("price_tg", 25_000_000.0)),
                                min(200.0, max(0.0, p.get("demand_pct", 0.0))))
        except Exception:
            raise HTTPException(400, "Not enough data: the chain needs a press with a rated output") from None

    @app.get("/api/morning")
    def morning():
        c = store.company()
        a = store.analysis(c)
        if not a.get("ready"):
            raise HTTPException(400, a["message"])
        return advisor.morning(c["twin"], a, store.live.snapshot())

    @app.post("/api/advice")
    def advice(body: dict = Body(default={})):
        from . import ai
        c = store.company()
        a = store.analysis(c)
        if not a.get("ready"):
            raise HTTPException(400, a["message"])
        question = str(body.get("question") or "").strip()[:500]
        return ai.advise(question, c, a, store.live.snapshot())

    @app.post("/api/guard/check")
    def guard_check(body: dict = Body(...)):
        """Run the number guard on any text: which of its numbers does the engine stand behind?"""
        from . import ai
        c = store.company()
        a = store.analysis(c)
        if not a.get("ready"):
            raise HTTPException(400, a["message"])
        text = str(body.get("text") or "")[:2000]
        found = ai.audit_numbers(text, ai.engine_facts(c, a, store.live.snapshot()))
        return {"numbers": found, "checked": len(found), "blocked": [f["number"] for f in found if not f["ok"]]}

    # ------------------------------------------------------------ Pro: telemetry
    async def _webhook(request: Request):
        token = os.environ.get("QAZTWIN_WEBHOOK_TOKEN")
        if token and not hmac.compare_digest(request.headers.get("x-qaztwin-token", "").encode(), token.encode()):
            raise HTTPException(401, "Wrong device token")
        if int(request.headers.get("content-length") or 0) > MAX_WEBHOOK:
            raise HTTPException(413, "Message too large")
        raw = b""
        async for chunk in request.stream():  # stop reading as soon as the limit is passed
            raw += chunk
            if len(raw) > MAX_WEBHOOK:
                raise HTTPException(413, "Message too large")
        try:
            payload = json.loads(raw)
        except ValueError:
            raise HTTPException(422, "Expected JSON, for example: "
                                     '{"node_id": "node_2_vibropress", "metrics": {"temperature_c": 61.2}}') from None
        node_id = payload.get("node_id") if isinstance(payload, dict) else None
        try:
            return store.live.ingest(payload, store.twin_for_node(node_id))
        except TelemetryError as e:
            raise HTTPException(422, str(e)) from None

    app.post("/webhook")(_webhook)
    app.post("/api/webhook")(_webhook)

    @app.get("/api/live")
    def live():
        c = store.company()
        snap = store.live.snapshot()
        snap["limits"] = {n["id"]: node_limits(n) for n in c["twin"]["nodes"]}
        snap["modes"] = {n["id"]: n.get("mode", "manual") for n in c["twin"]["nodes"]}
        snap["simulating"] = bool(store.sim and store.sim.is_alive() and store.sim_run == getattr(store.sim, "run_id", None))
        press = next((n for n in c["twin"]["nodes"] if n["kind"] == "press"), None)
        try:
            snap["maintenance"] = engine.maintenance(c["twin"], c.get("log"), (press or {}).get("motohours_live"))
        except Exception:
            snap["maintenance"] = None
        return snap

    @app.post("/api/live/reset")
    def live_reset():
        store.sim_run += 1
        store.live.reset()
        for c in store.companies.values():
            for n in c["twin"]["nodes"]:
                n["mode"] = "manual"
                n.pop("motohours_live", None)
        return {"ok": True}

    @app.post("/api/live/simulate")
    def simulate(body: dict = Body(default={})):
        """Replay the data pack's emulator scenario server-side: 2 normal readings, then the anomaly."""
        if store.sim and store.sim.is_alive() and store.sim_run == getattr(store.sim, "run_id", None):
            return {"ok": True, "running": True}
        c = store.company()
        press = next((n for n in c["twin"]["nodes"] if n["kind"] == "press"), None)
        node_id = str(body.get("node_id") or (press["id"] if press else "node_2_vibropress"))
        ticks = int(min(40, max(3, _numbers(body, {"ticks"}).get("ticks", 10))))
        interval = min(5.0, max(0.2, _numbers(body, {"interval"}).get("interval", 1.0)))
        twin = c["twin"]
        store.sim_run += 1
        my_run = store.sim_run

        def run() -> None:
            rnd = random.Random()
            for i in range(ticks):
                if store.sim_run != my_run:
                    return  # the stream was reset while the replay was running
                bad = i >= 2
                u = rnd.uniform
                rated = float(press.get("throughput") or 120) if press else 120.0
                m = ({"power_kw": round(u(33.5, 36.0), 1), "temperature_c": round(u(84.0, 91.5), 1),
                      "vibration_mm_s": round(u(5.8, 7.4), 2), "throughput_per_hour": round(rated * u(0.68, 0.78), 1),
                      "motohours_total": 486.5, "defect_rate_pct": round(u(6.5, 7.8), 1)} if bad else
                     {"power_kw": round(u(28.5, 30.5), 1), "temperature_c": round(u(58.0, 66.0), 1),
                      "vibration_mm_s": round(u(2.4, 3.4), 2), "throughput_per_hour": round(rated * u(0.97, 1.02), 1),
                      "motohours_total": 485.0, "defect_rate_pct": round(u(1.8, 2.2), 1)})
                if press is not None and press.get("id") != "node_2_vibropress":
                    m.pop("motohours_total")  # the 485 h counter belongs to the data pack's press only
                # every other machine streams normal readings, so the whole floor is live (Pro mode)
                others = [n for n in twin["nodes"] if n["kind"] != "storage" and n["id"] != node_id]
                try:
                    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    for n in others:
                        om = {"power_kw": round(float(n.get("power_kw") or 10) * u(0.6, 0.8), 1),
                              "temperature_c": round(u(38, 55), 1), "vibration_mm_s": round(u(1.0, 2.2), 2)}
                        if n.get("throughput"):
                            om["throughput_per_hour"] = round(float(n["throughput"]) * u(0.9, 1.0), 1)
                        store.live.ingest({"timestamp": stamp, "enterprise_id": c["id"], "node_id": n["id"],
                                           "source_type": "simulator", "metrics": om}, twin)
                except TelemetryError:
                    pass
                try:
                    store.live.ingest({"timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                       "enterprise_id": c["id"], "node_id": node_id, "source_type": "simulator",
                                       "metrics": m}, twin)
                except TelemetryError:
                    return
                time.sleep(interval)

        store.sim = threading.Thread(target=run, daemon=True)
        store.sim.run_id = my_run
        store.sim.start()
        return {"ok": True, "running": True, "node_id": node_id, "ticks": ticks}

    # ------------------------------------------------------------ plant photo as the twin
    def _scene_dir() -> Path:
        d = store.dir / "media"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _scene(c: dict) -> dict:
        s = c.get("scene") or {}
        return {"image": f"/api/scene/image?v={s.get('version', 0)}" if s.get("file") else None,
                "placements": s.get("placements", {}), "detected": s.get("detected", []),
                "safety_issues": s.get("safety_issues", []), "operators_visible": s.get("operators_visible"),
                "model": s.get("model"), "vlm": scene.vlm_status()}

    @app.get("/api/scene")
    def get_scene():
        return _scene(store.company())

    @app.post("/api/scene/photo")
    def scene_photo(file: UploadFile = File(...), detect: bool = True):
        data = file.file.read(MAX_MEDIA + 1)
        if len(data) > MAX_MEDIA:
            raise HTTPException(413, "The file is larger than 80 MB. Trim the video or upload a photo.")
        ext = scene.image_ext(data)
        try:
            if ext is None:
                data, ext = scene.frame_from_video(data), ".jpg"
        except scene.SceneError as e:
            raise HTTPException(400, str(e)) from None
        with store.lock:
            c = store.company()
            for old in _scene_dir().glob(f"{c['id']}.*"):
                old.unlink(missing_ok=True)
            (_scene_dir() / f"{c['id']}{ext}").write_bytes(data)
            prev = c.get("scene") or {}
            c["scene"] = {"file": f"{c['id']}{ext}", "version": int(prev.get("version", 0)) + 1,
                          "placements": prev.get("placements", {})}
            store.save(c)
        note = None
        if detect and scene.vlm_status()["available"]:
            try:
                s = scene.suggest(data, c["twin"]["nodes"])
                with store.lock:
                    c["scene"].update(detected=s["detected"], safety_issues=s["safety_issues"],
                                      operators_visible=s["operators_visible"], model=s["model"])
                    for nid, p in s["placements"].items():
                        c["scene"]["placements"].setdefault(nid, p)
                    store.save(c)
            except scene.SceneError as e:
                note = str(e)
        return {**_scene(c), "note": note}

    @app.get("/api/scene/image")
    def scene_image():
        c = store.company()
        f = (c.get("scene") or {}).get("file")
        path = _scene_dir() / f if f else None
        if not path or not path.is_file():
            raise HTTPException(404, "No plant photo yet")
        return FileResponse(path, headers={"Cache-Control": "no-store"})

    @app.put("/api/scene/placements")
    def put_placements(body: dict = Body(...)):
        with store.lock:
            c = store.company()
            if not (c.get("scene") or {}).get("file"):
                raise HTTPException(400, "Upload a plant photo first")
            try:
                c["scene"]["placements"] = scene.clean_placements(body.get("placements") or {},
                                                                  {n["id"] for n in c["twin"]["nodes"]})
            except scene.SceneError as e:
                raise HTTPException(400, str(e)) from None
            store.save(c)
        return _scene(c)

    @app.delete("/api/scene")
    def delete_scene():
        with store.lock:
            c = store.company()
            for old in _scene_dir().glob(f"{c['id']}.*"):
                old.unlink(missing_ok=True)
            c["scene"] = {}
            store.save(c)
        return _scene(c)

    # ------------------------------------------------------------ device profiles
    @app.get("/api/profiles")
    def profiles():
        return {"profiles": store.live.profiles,
                "canonical": {k: {"label": a, "unit": b} for k, (a, b) in CANONICAL.items()}}

    @app.post("/api/profiles/map")
    def map_profile(body: dict = Body(...)):
        from . import ai
        sample = body.get("sample")
        if isinstance(sample, str):
            try:
                sample = json.loads(sample)
            except ValueError:
                raise HTTPException(422, "Paste one device message as JSON") from None
        if not isinstance(sample, dict) or not sample:
            raise HTTPException(422, "Paste one device message as a JSON object")
        if len(json.dumps(sample)) > 8000:
            raise HTTPException(413, "Message too large")
        return ai.map_device(sample)

    @app.post("/api/profiles")
    def save_profile(body: dict = Body(...)):
        name = str(body.get("name") or "").strip()[:60]
        mapping = body.get("map")
        if not name or not isinstance(mapping, dict) or not isinstance(body.get("node_field"), str):
            raise HTTPException(400, "A name, the node id field and a field mapping are required")
        clean = {k: str(v) for k, v in mapping.items() if k in CANONICAL and isinstance(v, str) and v}
        if not clean:
            raise HTTPException(400, "No metric selected")
        scale = {}
        for k, v in (body.get("scale") or {}).items():
            try:
                x = float(v)
            except (TypeError, ValueError):
                raise HTTPException(400, f"The scale for {k} must be a number") from None
            if not math.isfinite(x) or not 1e-6 <= abs(x) <= 1e6:
                raise HTTPException(400, f"The scale for {k} is out of range")
            if k in clean and x != 1:
                scale[k] = x
        key = _slug(name)
        if key in PROFILES:  # built-in profiles cannot be replaced
            key = f"{key}-custom"
        store.live.profiles[key] = {"name": name, "protocol": "HTTP POST, JSON", "node_field": body["node_field"],
                                    "metrics_path": str(body.get("metrics_path") or ""), "map": clean,
                                    "scale": scale, "note": "Created on this page"}
        return {"ok": True, "key": key, "profile": store.live.profiles[key]}

    # ------------------------------------------------------------ static UI
    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def _free_port(host: str, first: int) -> int:
    for port in range(first, first + 11):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    raise SystemExit(f"Ports {first}–{first + 10} are busy. Choose a free one: PORT=9000 uv run qaztwin")


def main() -> None:
    import uvicorn
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    host = os.environ.get("QAZTWIN_HOST", "127.0.0.1")
    port = _free_port(host, int(os.environ.get("PORT", "8000")))
    url = f"http://localhost:{port}"
    print(f"\n  QazTwin Lite: {url}\n  Sensor webhook: {url}/webhook\n"
          f"  Emulator: python3 dataset/iot_emulator.py --url {url}/webhook --interval 2\n")
    if not os.environ.get("QAZTWIN_NO_BROWSER"):
        threading.Timer(1.2, webbrowser.open, [url]).start()
    uvicorn.run(create_app(), host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
