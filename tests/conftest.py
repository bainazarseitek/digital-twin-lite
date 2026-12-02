"""The hackathon's case data pack (dataset/QazTwin_Lite_DataPack.xlsx, two PDF passports, benchmarks_kz.json,
iot_emulator.py) belongs to the organisers and is not in this public copy. The tests below check the engine against
the case's reference answer, so they need it; put the files into dataset/ to run the full suite (61 tests)."""
from pathlib import Path

import pytest

PACK = Path(__file__).resolve().parent.parent / "dataset" / "QazTwin_Lite_DataPack.xlsx"
NEEDS_PACK = {
    "test_advisor_calls_engine_tools_and_passes_the_guard",
    "test_invented_number_is_retried_then_blocked",
    "test_invented_number_corrected_on_retry",
    "test_whatif_tool_result_becomes_quotable",
    "test_api_failure_and_refusal_fall_back_to_the_engine",
    "test_guard_check_endpoint_marks_each_number",
    "test_demo_company_is_preloaded_and_matches_the_answer_key",
    "test_passports_set_the_alarm_thresholds",
    "test_import_via_upload_and_wrong_files",
    "test_chain_builder_add_reorder_remove",
    "test_params_are_editable_and_change_the_losses",
    "test_whatif_optimize_capex",
    "test_webhook_normal_then_alarm_with_money",
    "test_device_profile_mapping_without_ai",
    "test_advisor_works_offline_and_every_number_is_verified",
    "test_state_survives_restart",
    "test_files_cross_check_each_other",
    "test_plant_photo_scene_without_a_model",
    "test_local_model_boxes_are_matched_to_stages",
    "test_messy_log_is_recovered_with_findings",
    "test_known_sheets_keep_their_exact_parser",
    "test_plain_language_commands_become_proposals",
    "test_predictive_maintenance_is_trained_and_explained",
    "test_trends_compare_the_last_day_with_the_day_before",
    "test_line_runs_at_its_slowest_stage",
    "test_connector_pulls_a_google_sheet_through_the_importer",
    "test_trend_forecast_is_labelled_and_bounded",
}


def pytest_collection_modifyitems(config, items):
    if PACK.exists():
        return
    skip = pytest.mark.skip(reason="needs the hackathon case data pack in dataset/ (not redistributed)")
    for item in items:
        if item.name in NEEDS_PACK or item.module.__name__.endswith("test_reference"):
            item.add_marker(skip)
