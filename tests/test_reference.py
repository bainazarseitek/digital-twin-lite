"""Acceptance test: the engine must reproduce the reference losses of sheet 5 (jury tolerance ±5 %)."""
import csv
import io
import json
from pathlib import Path

import openpyxl
import pytest

from qaztwin import engine
from qaztwin.importer import import_files

DATA = Path(__file__).parent.parent / "dataset"
PACK = DATA / "QazTwin_Lite_DataPack.xlsx"


@pytest.fixture(scope="module")
def imported():
    return import_files([(PACK.name, PACK.read_bytes())])


@pytest.fixture(scope="module")
def analysis(imported):
    bench = json.loads((DATA / "benchmarks_kz.json").read_text(encoding="utf-8"))
    twin = engine.build_twin(imported["params"], imported["concrete_log"], bench)
    return twin, engine.analyze(twin, imported["concrete_log"], imported["reference"])


def test_all_sheets_recognised(imported):
    kinds = {s["kind"] for s in imported["sheets"]}
    assert kinds == {"params", "concrete_log", "metal_log", "mill_log", "reference"}
    assert len(imported["concrete_log"]["records"]) == 44
    assert len(imported["params"].nodes) == 4


def test_reference_losses(analysis):
    _, a = analysis
    got = {x["id"]: x["amount"] for x in a["losses"]["items"]}
    assert got["excess_defects"] == pytest.approx(730_750, rel=1e-6)
    assert got["day_tariff"] == pytest.approx(203_464.8, rel=1e-6)
    assert got["idle_preheat"] == pytest.approx(79_576.2, rel=1e-6)
    assert a["losses"]["total"] == pytest.approx(1_013_791, rel=1e-6)


def test_matches_sheet5_within_tolerance(analysis):
    _, a = analysis
    ref = a["reference"]
    assert ref["ok"] and len(ref["rows"]) == 4
    assert all(abs(r["delta"]) <= 0.05 for r in ref["rows"])


def test_repair_risk_not_in_monthly_losses(analysis):
    twin, a = analysis
    assert twin["costs"]["repair_cost"] == 1_200_000
    assert a["losses"]["total"] < 1_100_000
    assert a["maintenance"]["repair_cost"] == 1_200_000


def test_units_are_fractions(analysis):
    twin, a = analysis
    assert twin["quality"]["defect_norm"] == pytest.approx(0.02)
    assert a["economics"]["defect_rate"] == pytest.approx(1097 / 35100)


def test_kpis(analysis):
    _, a = analysis
    assert a["totals"]["fact"] == 35_100 and a["totals"]["defect"] == pytest.approx(1097)
    assert a["energy"]["kwh_per_unit"] == pytest.approx(42_460 / 35_100)
    assert a["energy"]["cost"] == pytest.approx(1_666_905, rel=1e-3)
    assert a["oee"]["oee"] == pytest.approx(0.805, abs=0.002)
    assert a["oee_bad_period"]["oee"] == pytest.approx(0.765, abs=0.002)
    m = a["maintenance"]
    assert m["motohours"] == 485 and m["hours_left"] == 15 and m["status"] == "diagnostic_overdue"
    press = next(u for u in a["utilization"] if "vibropress" in u["node_id"])
    assert press["bottleneck"] and press["utilization"] == pytest.approx(0.831, abs=0.002)


def test_whatif_baseline_and_scenarios(analysis):
    twin, a = analysis
    log = None
    base = a["baseline"]
    assert base["profit"] == pytest.approx(a["economics"]["profit"], rel=0.005)
    imp = import_files([(PACK.name, PACK.read_bytes())])
    log = imp["concrete_log"]
    night = engine.whatif(twin, log, {"night_cycles": 1})
    assert night["profit"] - base["profit"] == pytest.approx(203_464.8, rel=1e-6)
    no_idle = engine.whatif(twin, log, {"idle_preheat": False})
    assert no_idle["profit"] - base["profit"] == pytest.approx(79_576.2, rel=1e-6)
    dear = engine.whatif(twin, log, {"material_price_pct": 10})
    assert dear["profit"] < base["profit"] and dear["break_even_units"] > base["break_even_units"]
    more = engine.whatif(twin, log, {"volume_pct": 50})
    assert more["capacity_limited"] and more["output"] == pytest.approx(120 * 16 * 22)


def test_separate_csv_sheets_give_same_losses(tmp_path):
    """The jury may upload sheets as separate .csv files (formula cells have no values)."""
    wb = openpyxl.load_workbook(PACK)
    files = []
    for ws in wb.worksheets[:2]:
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        for row in ws.iter_rows(values_only=True):
            w.writerow(["" if c is None else str(c).replace(".", ",") if isinstance(c, float) else c for c in row])
        # Excel's "CSV UTF-8" export; cp1251 cannot hold the ₸ sign, so it is replaced there
        enc = "utf-8-sig" if ws.title.startswith("1") else "cp1251"
        files.append((f"{ws.title}.csv", buf.getvalue().encode(enc, errors="replace")))
    imp = import_files(files)
    twin = engine.build_twin(imp["params"], imp["concrete_log"])
    assert engine.compute_losses(twin, imp["concrete_log"])["total"] == pytest.approx(1_013_791, rel=1e-6)


def test_bad_files_do_not_crash():
    from qaztwin.importer import ImportError_
    with pytest.raises(ImportError_):
        import_files([("notes.docx", b"hello")])
    with pytest.raises(ImportError_):
        import_files([("broken.xlsx", b"not a zip")])
    res = import_files([("empty.csv", b"a;b\n1;2\n")])
    assert res["params"] is None and res["warnings"]
