"""API tests: the jury's scenario end to end, through HTTP, without an API key."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

DATA = Path(__file__).resolve().parent.parent / "dataset"
XLSX = DATA / "QazTwin_Lite_DataPack.xlsx"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("QAZTWIN_DATA", str(tmp_path))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    from qaztwin.app import create_app
    return TestClient(create_app())


def anomaly(node="node_2_vibropress"):
    return {"timestamp": "2026-12-02T10:00:00Z", "enterprise_id": "astana-beton-prom", "node_id": node,
            "metrics": {"power_kw": 35.2, "temperature_c": 89.7, "vibration_mm_s": 7.35,
                        "throughput_per_hour": 89.0, "motohours_total": 486.5, "defect_rate_pct": 6.6}}


def normal():
    p = anomaly()
    p["metrics"] = {"power_kw": 29.5, "temperature_c": 61.0, "vibration_mm_s": 2.9, "throughput_per_hour": 119.0,
                    "motohours_total": 485.0, "defect_rate_pct": 2.0}
    return p


def test_demo_company_is_preloaded_and_matches_the_answer_key(client):
    assert client.get("/api/health").json()["ok"] is True
    a = client.get("/api/analysis").json()
    assert a["ready"] is True
    amounts = {i["id"]: i["amount"] for i in a["losses"]["items"]}
    assert amounts["excess_defects"] == pytest.approx(730_750)
    assert amounts["day_tariff"] == pytest.approx(203_465, abs=1)
    assert amounts["idle_preheat"] == pytest.approx(79_576, abs=1)
    assert a["losses"]["total"] == pytest.approx(1_013_791, abs=1)
    assert a["reference"]["ok"] is True
    for item in a["losses"]["items"]:  # receipts: every loss explains itself
        assert item["formula"] and all(i["source"] for i in item["inputs"])
    assert all(k["formula"] and k["source"] for k in a["kpis"])


def test_passports_set_the_alarm_thresholds(client):
    twin = client.get("/api/twin").json()
    press = next(n for n in twin["nodes"] if n["kind"] == "press")
    assert press["limits"]["max_temp_c"]["value"] == 80
    assert press["limits"]["max_vib_mm_s"]["value"] == 4.5
    assert "passport" in press["limits"]["max_temp_c"]["source"]


def test_import_via_upload_and_wrong_files(client):
    client.post("/api/company", json={"name": "Тестовый завод", "industry": "concrete_jbi"})
    assert client.get("/api/analysis").json()["losses"]["total"] == 0  # an empty company is not an error
    r = client.post("/api/import", files=[("files", (XLSX.name, XLSX.read_bytes()))])
    assert r.status_code == 200 and r.json()["warnings"] == []
    assert client.get("/api/analysis").json()["losses"]["total"] == pytest.approx(1_013_791, abs=1)
    bad = client.post("/api/import", files=[("files", ("README.md", b"# hello"))])
    assert bad.status_code == 400 and "format" in bad.json()["detail"].lower()
    broken = client.post("/api/import", files=[("files", ("data.xlsx", b"not an excel file"))])
    assert broken.status_code == 400 and "Excel" in broken.json()["detail"]
    empty = client.post("/api/import", files=[("files", ("x.csv", b"a;b\n1;2\n"))])
    assert empty.status_code == 400


def test_company_validation(client):
    assert client.post("/api/company", json={"name": ""}).status_code == 400
    assert client.post("/api/company", json={"name": "Завод", "industry": "nope"}).status_code == 400
    assert client.post("/api/company/select", json={"id": "missing"}).status_code == 404


def test_chain_builder_add_reorder_remove(client):
    nodes = client.get("/api/twin").json()["nodes"]
    extra = {"name": "Склад готовой продукции", "kind": "storage"}
    r = client.put("/api/twin/nodes", json={"nodes": nodes + [extra]})
    assert r.status_code == 200 and len(r.json()["nodes"]) == 7  # raw + 4 machines + warehouse + the new one
    assert client.get("/api/analysis").json()["losses"]["total"] == pytest.approx(1_013_791, abs=1)
    assert client.put("/api/twin/nodes", json={"nodes": nodes[:1]}).status_code == 400
    assert client.put("/api/twin/nodes", json={"nodes": nodes[:3] + [{"name": "", "kind": "generic"}]}).status_code == 400
    assert client.put("/api/twin/nodes", json={"nodes": nodes[:3] + [{"name": "X", "kind": "generic", "power_kw": "abc"}]}).status_code == 400


def test_params_are_editable_and_change_the_losses(client):
    r = client.put("/api/twin/params", json={"tariff_night": 20})
    assert r.status_code == 200
    a = client.get("/api/analysis").json()
    night = next(i for i in a["losses"]["items"] if i["id"] == "day_tariff")
    assert night["amount"] == pytest.approx(360 * 22 * (40.19 - 20))
    assert client.put("/api/twin/params", json={"tariff_day": "много"}).status_code == 400
    assert client.put("/api/twin/params", json={"hack": 1}).status_code == 400


def test_whatif_optimize_capex(client):
    w = client.post("/api/whatif", json={"night_cycles": 1, "idle_preheat": False}).json()
    assert w["delta_profit"] == pytest.approx(203_464.8 + 79_576.2, abs=1)
    up = client.post("/api/whatif", json={"material_price_pct": 10}).json()
    assert up["delta_profit"] < 0 and up["scenario"]["break_even_units"] > up["baseline"]["break_even_units"]
    assert client.post("/api/whatif", json={"volume_pct": "abc"}).status_code == 422
    o = client.post("/api/optimize", json={}).json()
    assert o["considered"] == 24 and o["evaluated"] == 16 and o["top"][0]["delta"] > 0  # 1-shift plans cannot meet demand
    c = client.post("/api/capex", json={"price_tg": 25_000_000}).json()
    assert c["payback_months"] is None and "83" in c["verdict"]


def test_webhook_normal_then_alarm_with_money(client):
    assert client.post("/webhook", json=normal()).json()["status"] == "ok"
    assert client.post("/webhook", json=anomaly()).json()["status"] == "warning"  # one bad reading is not an alarm yet
    r = client.post("/api/webhook", json=anomaly()).json()
    assert r["status"] == "alarm" and {v["metric"] for v in r["violations"]} == {
        "temperature_c", "vibration_mm_s", "throughput_per_hour"}
    live = client.get("/api/live").json()
    st = live["nodes"]["node_2_vibropress"]
    assert st["status"] == "alarm" and st["impact"]["per_hour"] > 50_000
    assert len(live["alarms"]) == 1 and "stop the line" in live["alarms"][0]["action"].lower()
    assert "остановк" in live["alarms"][0]["rule"]  # the passport rule is quoted as written
    assert live["modes"]["node_2_vibropress"] == "live"
    assert live["maintenance"]["motohours"] == 486.5 and live["maintenance"]["hours_left"] == 13.5
    assert client.get("/api/morning").json()["lines"][-1].startswith("Right now")
    client.post("/api/live/reset")
    assert client.get("/api/live").json()["nodes"] == {}


def test_webhook_rejects_bad_payloads(client):
    assert client.post("/webhook", content=b"not json", headers={"content-type": "application/json"}).status_code == 422
    assert client.post("/webhook", json=[1, 2]).status_code == 422
    assert client.post("/webhook", json={"node_id": "node_2_vibropress", "metrics": {"temperature_c": "hot"}}).status_code == 422
    assert client.post("/webhook", content=b"x" * 70_000).status_code == 413
    unknown = client.post("/webhook", json=anomaly("node_9_unknown")).json()
    assert unknown["known_node"] is False and unknown["status"] == "ok"  # stored, never crashes


def test_webhook_token_when_configured(client, monkeypatch):
    monkeypatch.setenv("QAZTWIN_WEBHOOK_TOKEN", "s3cret")
    assert client.post("/webhook", json=normal()).status_code == 401
    assert client.post("/webhook", json=normal(), headers={"X-QazTwin-Token": "s3cret"}).status_code == 200


def test_device_profile_mapping_without_ai(client):
    sample = {"device": "node_2_vibropress", "ts": 1, "oil_temp": 88.0, "vib_rms": 6.1, "rate_m2h": 90, "P_total_W": 34000}
    m = client.post("/api/profiles/map", json={"sample": sample}).json()
    assert m["mode"] == "offline" and m["node_field"] == "device"
    assert m["map"]["temperature_c"] == "oil_temp" and m["map"]["vibration_mm_s"] == "vib_rms"
    assert m["preview"]["power_kw"] == pytest.approx(34.0)
    saved = client.post("/api/profiles", json={"name": "Шлюз цеха", **{k: m[k] for k in ("node_field", "metrics_path", "map", "scale")}})
    assert saved.status_code == 200
    client.post("/webhook", json=sample)
    r = client.post("/webhook", json=sample).json()
    assert r["status"] == "alarm"
    assert client.post("/api/profiles/map", json={"sample": "{bad"}).status_code == 422


def test_advisor_works_offline_and_every_number_is_verified(client):
    r = client.post("/api/advice", json={"question": "What should we do?"}).json()
    assert r["mode"] == "offline" and "1 013 791" in r["text"].replace("\xa0", " ")
    assert r["guard"]["blocked"] == [] and r["guard"]["checked"] >= 4
    m = client.get("/api/morning").json()
    assert "1 013 791" in m["lines"][0].replace("\xa0", " ") and len(m["lines"]) == 3


def test_number_guard():
    from qaztwin.ai import check_numbers, collect_numbers
    allowed = collect_numbers({"total": 1013791.0, "rate": 0.07, "temp": 89.7, "items": [730750.0, 203464.8], "s": "10 смен 395 м²"})
    ok_text = "Потери 1 013 791 ₸ (≈1,01 млн), из них брак 730 750 ₸; брак 7 %, температура 89,7 °C, 10 смен, 395 м²."
    assert check_numbers(ok_text, allowed) == (7, [])
    _, bad = check_numbers("Экономия составит 2 500 000 ₸, это 37 % выручки.", allowed)
    assert bad == ["2 500 000", "37"]
    assert check_numbers("Запускать цикл в 23:00, узел node_2_vibropress, шаг 3.", allowed)[1] == []


def test_state_survives_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("QAZTWIN_DATA", str(tmp_path))
    from qaztwin.app import create_app
    c1 = TestClient(create_app())
    c1.post("/api/company", json={"name": "Мельница Юг", "industry": "flour_mill"})
    c1.put("/api/twin/params", json={"tariff_day": 33})
    c2 = TestClient(create_app())
    ids = {c["id"] for c in c2.get("/api/company").json()["companies"]}
    assert "astana-beton-prom" in ids and len(ids) == 2 + len(DEMO_PLANTS)
    (tmp_path / "broken.json").write_text("{oops")
    assert TestClient(create_app()).get("/api/health").status_code == 200


def test_index_page_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "QazTwin" in r.text
    assert json.loads(client.get("/api/profiles").text)["profiles"]["qaztwin"]


def test_simulated_stream_alarms_and_stops_on_reset(client):
    import time
    assert client.post("/api/live/simulate", json={"ticks": 30, "interval": 0.2}).json()["running"] is True
    for _ in range(40):
        time.sleep(0.1)
        if client.get("/api/live").json()["alarms"]:
            break
    live = client.get("/api/live").json()
    assert live["alarms"] and live["simulating"] is True
    client.post("/api/live/reset")
    time.sleep(0.5)
    after = client.get("/api/live").json()
    assert after["nodes"] == {} and after["simulating"] is False  # the replay must not keep posting after a reset


def test_hostile_inputs_from_the_security_review(client):
    """Cases a reviewer agent found by reading the code; each used to freeze or crash the app."""
    import io
    import openpyxl
    from qaztwin.importer import _arith
    assert _arith("10*(55.3-0.02*790)*1850") == pytest.approx(730_750)
    assert _arith("9**9**9") is None and _arith("__import__('os')") is None and _arith("1/0") is None
    # a tiny xlsx that declares a huge sheet must be read by its real cells
    wb = openpyxl.Workbook()
    ws = wb.active
    ws["A1"], ws["B1"] = "Параметр", "Значение"
    ws["XFD400"] = 1
    buf = io.BytesIO()
    wb.save(buf)
    r = client.post("/api/import", files=[("files", ("big.xlsx", buf.getvalue()))])
    assert r.status_code in (200, 400)
    # NaN in telemetry is ignored, never stored
    nan = client.post("/webhook", content=b'{"node_id": "node_2_vibropress", "metrics": {"temperature_c": NaN}}',
                      headers={"content-type": "application/json"})
    assert nan.status_code == 422 and client.get("/api/live").status_code == 200
    # free-text timestamps are replaced; ids are bounded
    p = anomaly()
    p["timestamp"] = "9 999 999 ₸ saved"
    client.post("/webhook", json=p)
    assert "₸" not in client.get("/api/live").json()["nodes"]["node_2_vibropress"]["ts"]
    p["node_id"] = "x" * 100
    assert client.post("/webhook", json=p).status_code == 422
    # another web page in the same browser cannot change the data, a device without Origin can
    evil = {"origin": "https://evil.example"}
    assert client.post("/api/demo", headers=evil).status_code == 403
    assert client.post("/webhook", json=normal(), headers=evil).status_code == 403
    assert client.post("/webhook", json=normal(), headers={"host": "attacker.example"}).status_code == 400
    assert client.post("/webhook", json=normal()).status_code == 200
    # a profile cannot replace a built-in one
    saved = client.post("/api/profiles", json={"name": "qaztwin", "node_field": "node_id", "map": {"temperature_c": "t"},
                                               "scale": {"temperature_c": 0.001}}).json()
    assert saved["key"] != "qaztwin"
    assert client.post("/api/profiles", json={"name": "x", "node_field": "id", "map": {"temperature_c": "t"},
                                              "scale": {"temperature_c": 1e-12}}).status_code == 400


@pytest.mark.parametrize("question, tool", [
    ("Should we buy a second press?", "check_second_press"),
    ("What if material gets 10% more expensive?", "run_whatif"),
    ("Should we run three shifts?", "run_whatif"),
    ("What should we do with the press right now?", "get_maintenance"),
    ("Move curing to the night tariff?", "run_whatif"),
    ("What is the best plan?", "find_best_plan"),
    ("Что будет, если сырьё подорожает на 10 %?", "run_whatif"),
    ("Where are we losing money?", None),
])
def test_offline_advisor_routes_questions_and_passes_its_own_guard(client, question, tool):
    r = client.post("/api/advice", json={"question": question}).json()
    assert [t["tool"] for t in r["trace"]] == ([tool] if tool else [])
    assert r["guard"]["blocked"] == [] and r["guard"]["checked"] >= 2


def test_files_cross_check_each_other(client):
    ch = client.get("/api/analysis").json()["checks"]
    by = {i["id"]: i for i in ch["items"]}
    assert by["log-inspection"]["status"] == "conflict"           # 480 h inspection passed without a note
    assert by["log-energy-copied"]["status"] == "suspicious"      # 560 kWh in every shift
    assert by["log-energy-balance"]["status"] == "agree"          # 45 kW × 8 h + 0.25 kWh/m² × output ≈ 560
    assert by["log-steam-balance"]["status"] == "agree"           # 2 × 360 + 1.5 h × 60 = 810 kWh a day
    assert by["doc-node_2_vibropress-power_kw"]["status"] == "agree"
    assert by["doc-payroll"]["status"] == "info"                  # 16 × 450 000 ≠ 8 000 000
    assert ch["items"][0]["status"] == "conflict" and all(i["sources"] for i in ch["items"])
    # a contradiction between the spreadsheet and the passport is reported, and the passport wins
    nodes = client.get("/api/twin").json()["nodes"]
    for n in nodes:
        if n["kind"] == "press":
            n["power_kw"] = 37
    client.put("/api/twin/nodes", json={"nodes": nodes})
    by = {i["id"]: i for i in client.get("/api/analysis").json()["checks"]["items"]}
    assert by["doc-node_2_vibropress-power_kw"]["status"] == "conflict"


def test_plant_photo_scene_without_a_model(client, monkeypatch):
    from qaztwin import scene
    monkeypatch.setattr(scene, "vlm_status", lambda: {"available": False, "model": None, "label": "none"})
    assert client.get("/api/scene").json()["image"] is None
    assert client.put("/api/scene/placements", json={"placements": {}}).status_code == 400
    png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
           b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")
    r = client.post("/api/scene/photo", files={"file": ("plant.png", png)}).json()
    assert r["image"].startswith("/api/scene/image") and r["placements"] == {}
    assert client.get("/api/scene/image").content == png
    ok = client.put("/api/scene/placements", json={"placements": {
        "node_2_vibropress": {"bbox": [0.1, 0.2, 0.4, 0.6]}, "not_a_node": {"bbox": [0, 0, 1, 1]}}}).json()
    assert list(ok["placements"]) == ["node_2_vibropress"]
    assert client.put("/api/scene/placements", json={"placements": {
        "node_2_vibropress": {"bbox": [0.5, 0.5, 0.2, 0.2]}}}).status_code == 400
    assert client.post("/api/scene/photo", files={"file": ("x.txt", b"not a picture")}).status_code == 400


def test_local_model_boxes_are_matched_to_stages(client, monkeypatch):
    from qaztwin import scene
    reply = {"message": {"content": 'Sure: {"machines": [{"kind": "press", "label": "block press", "bbox": [300, 100, 600, 700],'
                                    ' "state": "running", "confidence": 0.9}, {"kind": "mixer", "label": "mixer", "bbox": [20, 50, 250, 600],'
                                    ' "state": "idle", "confidence": 0.8}, {"kind": "steam", "bbox": [1, 2]}],'
                                    ' "operators_visible": 2, "safety_issues": ["person without helmet"]}'}}

    class R:
        def __init__(self, data): self.data = data
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, *a): return json.dumps(self.data).encode()
    monkeypatch.setattr(scene, "vlm_status", lambda: {"available": True, "model": "qwen3.5:9b", "label": "ok"})
    monkeypatch.setattr(scene.urllib.request, "urlopen", lambda *a, **k: R(reply))
    s = scene.suggest(b"img", client.get("/api/twin").json()["nodes"])
    assert set(s["placements"]) == {"node_1_bsu", "node_2_vibropress"}
    assert s["placements"]["node_2_vibropress"]["bbox"] == [0.3, 0.1, 0.6, 0.7]
    assert s["safety_issues"] == ["person without helmet"] and s["operators_visible"] == 2
    assert all(p["confirmed"] is False for p in s["placements"].values())  # a person confirms the model's guess


MESSY = DATA / "messy_examples"


def test_messy_log_is_recovered_with_findings(client):
    """Title rows, a two-row merged header, typos, EN/KZ words, shuffled columns, mixed % and fractions,
    a subtotal mid-table, a duplicated shift, defects > output in one row and an engine-hour reset."""
    client.post("/api/company", json={"name": "Messy plant", "industry": "concrete_jbi"})
    r = client.post("/api/import", files=[("files", (XLSX.name, XLSX.read_bytes()))])  # parameters from the pack
    r = client.post("/api/import", files=[("files", ("messy_log.xlsx", (MESSY / "messy_log.xlsx").read_bytes()))])
    assert r.status_code == 200
    sheet = next(s for s in r.json()["sheets"] if s["file"] == "messy_log.xlsx")
    assert sheet["kind"] == "concrete_log" and sheet["recovered"] is True
    log = client.app.state.store.company()["log"]
    assert len(log["records"]) == 43 and len(log["quarantined"]) == 1          # 44 shifts, one kept aside
    assert sum(x["fact"] for x in log["records"]) == pytest.approx(35_100 - 800)
    checks = {f["check"] for f in log["findings"]}
    assert {"defect_le_output", "motohours_monotonic", "totals", "duplicate", "units"} <= checks
    impossible = next(f for f in log["findings"] if f["check"] == "defect_le_output")
    assert impossible["row"] == 14 and impossible["expected"] == 16
    low = [m for m in log["mapping"] if m["status"] == "check"]
    assert [m["field"] for m in low] == ["defect"]                               # the one column a person should confirm
    assert client.get("/api/analysis").json()["ready"] is True


def test_kazakh_headers_are_understood():
    from qaztwin import importer
    imp = importer.import_files([("kz_log.xlsx", (MESSY / "kz_log.xlsx").read_bytes())])
    log = imp["concrete_log"]
    assert len(log["records"]) == 44 and log["findings"] == []
    assert sum(r["defect"] for r in log["records"]) == pytest.approx(1_097)
    assert {m["field"] for m in log["mapping"]} >= {"date", "shift", "fact", "defect", "motohours", "energy_main"}


def test_known_sheets_keep_their_exact_parser():
    from qaztwin import importer
    imp = importer.import_files([(XLSX.name, XLSX.read_bytes())])
    assert not imp["concrete_log"].get("recovered") and imp["metal_log"] is not None


@pytest.mark.parametrize("delim", [";", ",", "\t"])
def test_csv_delimiter_is_detected(delim):
    from qaztwin.importer import _delimiter
    rows = [["Категория", "Параметр", "Значение"], ["Энергия", "Дневной тариф", "40,19"], ["Энергия", "Ночной тариф", "14,5"]]
    text = "Заголовок" + delim * 2 + "\n" + "\n".join(delim.join(r) for r in rows)
    assert _delimiter(text) == delim


DEMO_PLANTS = sorted((__import__("pathlib").Path(__file__).parent.parent / "dataset" / "demo_plants").glob("*.xlsx"))


def test_every_demo_plant_imports_and_finds_its_problem(tmp_path, monkeypatch):
    """The fictional plants in other industries go through the same importer and engine as an upload."""
    monkeypatch.setenv("QAZTWIN_DATA", str(tmp_path))
    from qaztwin.app import create_app
    c = TestClient(create_app())
    found = {}
    for co in c.get("/api/company").json()["companies"]:
        if not co["id"].startswith("demo-"):
            continue
        c.post("/api/company/select", json={"id": co["id"]})
        a = c.get("/api/state").json()["analysis"]
        assert a["ready"], co["id"]
        assert any(u.get("bottleneck") for u in a["utilization"]), co["id"]
        found[co["id"]] = {item["id"] for item in a["losses"]["items"]}
    assert len(found) == len(DEMO_PLANTS) >= 5
    assert "excess_defects" in found["demo-almaty-nan-bakery"] and "idle_preheat" in found["demo-aktobe-kirpich-brick"]


def test_plain_language_commands_become_proposals(client):
    say = lambda t: client.post("/api/twin/command", json={"text": t}).json()
    assert say("work 3 shifts")["whatif"] == {"shifts": 3} and say("добавь третью смену")["whatif"] == {"shifts": 3}
    r = say("add a cutter after the press")
    names = [n["name"] for n in r["nodes"]]
    assert r["action"] == "chain" and names.index("Cutting machine") == names.index("Vibropress") + 1
    assert "Packaging line" not in [n["name"] for n in say("remove the packaging line")["nodes"]]
    mixer = next(n for n in say("replace the mixer with a 20 m³/h one")["nodes"] if n["kind"] == "mixer")
    assert mixer["throughput"] == 20
    assert say("output +15%")["result"]["delta_profit"] > 0
    assert say("make coffee")["action"] == "unknown"
    # nothing was applied: the chain is unchanged until the person confirms
    assert len(client.get("/api/twin").json()["nodes"]) == 6


def test_predictive_maintenance_is_trained_and_explained(client):
    m = client.get("/api/maintenance").json()
    assert m["trained"] and m["training"]["machines"] >= 40
    press = next(x for x in m["machines"] if x["kind"] == "press")
    assert press["prediction"]["hours_to_limit"] > 0 and "R²" in press["prediction"]["model"]
    mould = next(t for t in press["tasks"] if t["task"] == "Inspect mould and punch")
    assert mould["status"] == "overdue" and mould["due_in_h"] == -5  # 485 h against the passport's 480 h


def test_trends_compare_the_last_day_with_the_day_before(client):
    t = client.get("/api/trends").json()
    assert t["days"] == 22
    d = next(s for s in t["series"] if s["id"] == "defect_rate")
    assert d["better"] == "down" and d["last"] == pytest.approx(0.07, abs=0.002)  # the defect spike of 26-30.10
    assert d["delta_previous"] == pytest.approx(d["last"] - d["previous"]) and d["points"][-1]["source"].startswith("2_")


def test_line_runs_at_its_slowest_stage(client):
    base = client.post("/api/line", json={}).json()
    assert base["limiting_id"] == "node_2_vibropress" and base["line_rate"] == 120
    assert next(s for s in base["stages"] if s["node_id"] == "node_2_vibropress")["seconds_per_unit"] == 30
    faster = client.post("/api/line", json={"speeds": {"node_2_vibropress": 130, "node_1_bsu": "x"}}).json()
    assert faster["line_rate"] == pytest.approx(156) and faster["capacity_day"] > base["capacity_day"]
    slow_mixer = client.post("/api/line", json={"speeds": {"node_1_bsu": 30}}).json()
    assert slow_mixer["limiting_id"] == "node_1_bsu"  # 15 m³/h × 30 % ÷ 0.06 = 75 m²/h, below the press


def test_connector_pulls_a_google_sheet_through_the_importer(client, monkeypatch):
    from qaztwin import connectors
    pack = (DATA / "QazTwin_Lite_DataPack.xlsx").read_bytes()
    seen = []
    monkeypatch.setattr(connectors, "fetch", lambda url: seen.append(url) or pack)
    client.post("/api/company", json={"name": "Sheets plant", "industry": "concrete_jbi"})
    r = client.post("/api/connectors", json={"url": "https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz012345/edit#gid=0",
                                            "every": "hourly"}).json()
    assert r["connector"]["status"] == "ok" and seen[0].endswith("/export?format=xlsx")
    assert client.get("/api/analysis").json()["losses"]["total"] == pytest.approx(1_013_791, abs=1)
    cid = r["connector"]["id"]
    assert client.post(f"/api/connectors/{cid}/sync").json()["connector"]["history"][1]["status"] == "ok"
    for bad in ("http://example.com/a.xlsx", "https://example.com/page.html", "file:///etc/passwd"):
        assert client.post("/api/connectors", json={"url": bad}).status_code == 400
    with pytest.raises(connectors.ConnectorError):
        connectors._public("localhost")


def test_trend_forecast_is_labelled_and_bounded(client):
    d = next(s for s in client.get("/api/trends").json()["series"] if s["id"] == "defect_rate")
    f = d["forecast"]
    assert f["days_ahead"] == 5 and len(f["values"]) == 5 and all(0 <= v <= 1 for v in f["values"])
    # the jump to 7 % happened five days ago and has stayed there: a short window forecasts the plateau, not the jump
    assert "straight line" in f["method"] and f["values"][-1] == pytest.approx(0.07, abs=0.003)


def test_every_industry_template_builds_a_working_plant(client):
    from qaztwin.app import CHAINS, INDUSTRIES
    assert set(INDUSTRIES) == set(CHAINS) and len(INDUSTRIES) >= 17
    for k in INDUSTRIES:
        assert client.post("/api/company", json={"name": "Plant " + k, "industry": k}).status_code == 200
        nodes = client.get("/api/twin").json()["nodes"]
        assert len(nodes) >= 5 and nodes[0]["source"] == "industry template"
        assert client.get("/api/maintenance").status_code == 200 and client.post("/api/line", json={}).status_code == 200


def test_switching_company_resets_the_live_stream(client):
    client.post("/webhook", json=anomaly())
    assert client.get("/api/live").json()["nodes"]
    client.post("/api/company", json={"name": "Other plant", "industry": "bakery"})
    assert client.get("/api/live").json()["nodes"] == {}
