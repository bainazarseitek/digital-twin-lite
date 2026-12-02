"""The Claude path, exercised with a scripted fake client: tool loop, number guard, retries and fallbacks.

No network and no API key are needed. The fake returns the same block shapes as the Anthropic SDK
(`type`, `text`, `id`, `name`, `input`, `stop_reason`), so these tests pin the loop's logic, not the API contract.
"""
import json
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient


class FakeMessages:
    def __init__(self, script):
        self.script, self.calls = list(script), []

    def create(self, **kw):
        self.calls.append(kw)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def text(t):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=t)])


def tool(name, args, uid="tu_1"):
    return NS(stop_reason="tool_use", content=[NS(type="thinking", thinking=""),
                                               NS(type="tool_use", id=uid, name=name, input=args)])


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("QAZTWIN_DATA", str(tmp_path))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-a-real-key")
    monkeypatch.delenv("QAZTWIN_MODEL", raising=False)
    from qaztwin import ai
    from qaztwin.app import create_app
    client = TestClient(create_app())

    def script(*items):
        fake = FakeMessages(items)
        monkeypatch.setattr(ai, "_client", lambda: NS(messages=fake))
        return fake
    return client, script


def test_advisor_calls_engine_tools_and_passes_the_guard(env):
    client, script = env
    fake = script(tool("get_losses", {}),
                  text("Главное: завод теряет 1 013 791 ₸ в месяц.\n— Брак на прессе: 730 750 ₸.\n— Ночной тариф: 203 465 ₸."))
    r = client.post("/api/advice", json={"question": "Где теряем деньги?"}).json()
    assert r["mode"] == "claude" and r["model"] == "claude-sonnet-5-5"
    assert r["guard"] == {"checked": 3, "verified": 3, "blocked": [], "retried": False}
    assert [t["tool"] for t in r["trace"]] == ["get_losses"]
    first = fake.calls[0]
    assert "temperature" not in first and "tool_choice" not in first  # both are rejected by Sonnet 5.5
    node_enum = next(t for t in first["tools"] if t["name"] == "get_live")["input_schema"]["properties"]["node_id"]["enum"]
    assert "node_2_vibropress" in node_enum  # ids are enums from the twin, so they cannot be invented
    result = fake.calls[1]["messages"][-1]["content"][0]
    assert result["type"] == "tool_result" and json.loads(result["content"])["total_tg"] == pytest.approx(1_013_791)


def test_invented_number_is_retried_then_blocked(env):
    client, script = env
    bad = "Перенос цикла в ночь сэкономит 350 000 ₸ в месяц, а всего потери 1 013 791 ₸."
    fake = script(tool("get_losses", {}), text(bad), text(bad))
    r = client.post("/api/advice", json={"question": "Сколько сэкономим?"}).json()
    assert r["mode"] == "blocked" and r["rejected"]["numbers"] == ["350 000"]
    assert "350 000" not in r["text"].replace("\xa0", " ") and "1 013 791" in r["text"].replace("\xa0", " ")  # engine answer instead
    assert "350 000" in fake.calls[2]["messages"][-1]["content"]  # the retry names the offending number


def test_invented_number_corrected_on_retry(env):
    client, script = env
    script(tool("get_losses", {}), text("Экономия 999 999 ₸."), text("Потери 203 465 ₸ на ночном тарифе."))
    r = client.post("/api/advice", json={}).json()
    assert r["mode"] == "claude" and r["guard"]["retried"] is True and r["guard"]["blocked"] == []


def test_whatif_tool_result_becomes_quotable(env):
    client, script = env
    # unknown and mistyped arguments are dropped; the delta is negative but may be quoted without its sign
    script(tool("run_whatif", {"material_price_pct": 10, "shifts": "many", "evil": "x"}),
           text("При сырье +10 % прибыль упадёт на 6 493 500 ₸."))
    r = client.post("/api/advice", json={"question": "Сырьё +10 %?"}).json()
    assert r["mode"] == "claude" and r["guard"]["blocked"] == []
    assert r["trace"][0]["input"]["evil"] == "x"  # the trace shows what the model asked for, verbatim


def test_unknown_node_and_tool_errors_do_not_crash(env):
    client, script = env
    fake = script(tool("get_live", {"node_id": "node_77_fake"}), tool("launch_rockets", {}, "tu_2"),
                  text("Данных с датчиков нет."))
    r = client.post("/api/advice", json={}).json()
    assert r["mode"] == "claude" and [t["error"] is not None for t in r["trace"]] == [True, True]
    assert fake.calls[1]["messages"][-1]["content"][0]["is_error"] is True


def test_api_failure_and_refusal_fall_back_to_the_engine(env):
    client, script = env
    script(RuntimeError("network down"))
    r = client.post("/api/advice", json={}).json()
    assert r["mode"] == "offline" and "RuntimeError" in r["note"] and "1 013 791" in r["text"].replace("\xa0", " ")
    script(NS(stop_reason="refusal", content=[]))
    assert client.post("/api/advice", json={}).json()["mode"] == "offline"


def test_device_mapping_keeps_only_fields_that_exist(env):
    client, script = env
    sample = {"sn": "node_2_vibropress", "data": {"T1": 88.0, "V": 6.1, "note": "ok"}}
    script(text(json.dumps({"node_field": "sn", "metrics_path": "data", "mappings": [
        {"canonical": "temperature_c", "field": "T1", "scale": 1, "reason": "T — температура"},
        {"canonical": "vibration_mm_s", "field": "V", "scale": 1, "reason": "V — вибрация"},
        {"canonical": "power_kw", "field": "ghost", "scale": 0.001, "reason": "выдумано"},
        {"canonical": "motohours_total", "field": "note", "scale": 1, "reason": "не число"}]})))
    m = client.post("/api/profiles/map", json={"sample": sample}).json()
    assert m["mode"] == "claude" and m["map"] == {"temperature_c": "T1", "vibration_mm_s": "V"}
    script(text("not json at all"))
    assert client.post("/api/profiles/map", json={"sample": sample}).json()["mode"] == "offline"


def test_guard_check_endpoint_marks_each_number(env):
    client, _ = env
    r = client.post("/api/guard/check", json={
        "text": "Потери 1 013 791 ₸, из них брак 730 750 ₸. Перенос цикла в ночь даст 350 000 ₸, OEE 80,5 %."}).json()
    assert [(n["number"], n["ok"]) for n in r["numbers"]] == [
        ("1 013 791", True), ("730 750", True), ("350 000", False), ("80,5", True)]


def test_security_headers(env):
    client, _ = env
    h = client.get("/").headers
    assert h["x-content-type-options"] == "nosniff" and "default-src 'self'" in h["content-security-policy"]
