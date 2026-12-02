# QazTwin Lite — Digital Twin Lite (Claude Code Build Day, deadline 19:00 2026-12-02)

Lite digital twin for SME plants in Kazakhstan. Case brief: `ТЗ_Digital_Twin_Lite_RU-KZ-EN.pdf`.
Data pack: `dataset/` (xlsx with 5 sheets, benchmarks_kz.json, 2 passport PDFs, iot_emulator.py).
Research/plan: `docs/brief.html`.

## Run
- `uv sync` then `uv run qaztwin` → http://localhost:8000
- Tests: `uv run pytest -q` (a PostToolUse hook runs them after every edit in qaztwin/ or tests/)
- IoT: `python3 dataset/iot_emulator.py --url http://localhost:8000/webhook --interval 2`

## Hard rules
1. **LLM never computes numbers.** All ₸, kWh, OEE, engine-hour figures come from `qaztwin/engine.py`
   (pure, deterministic). Claude only: extracts params from documents, maps columns, explains, ranks.
   The advisor's text passes a number guard: any number not present in tool outputs → reject + retry.
2. **Reference answer** (sheet 5, ±5%): defects 730 750 ₸, night tariff 203 465 ₸, idle preheat 79 576 ₸,
   total 1 013 791 ₸. `tests/test_reference.py` must stay green.
3. **Units:** defect rate in Excel is a fraction (0.07), in benchmarks/telemetry a percent (7.0).
   Internally always a fraction. Repair risk (1.2 M ₸) is NOT part of monthly losses.
4. Excess defects = Σ over shifts max(0, defect_m² − norm × fact_m²) × material cost (not sale price).
5. Thresholds for Pro mode come from the passport (80 °C, 4.5 mm/s) + node config (105 m²/h), never inline literals.
6. Every number shown in the UI carries a `source` (sheet!cell or formula) — "receipts".
7. Works without `ANTHROPIC_API_KEY`: AI features fall back to deterministic logic, with a visible badge.
8. UI language: Russian. Code/comments: English.

## Models
- `claude-sonnet-5-5` for advisor + passport extraction; `claude-haiku-5-5` for column mapping.
- Override with `QAZTWIN_MODEL`.

## Layout
- `qaztwin/importer.py` — xlsx/csv parsing, sheet classification, source refs
- `qaztwin/engine.py` — formulas (losses, OEE, unit economics, what-if, motohours)
- `qaztwin/live.py` — telemetry store + anomaly detection
- `qaztwin/passports.py` — PDF passports → limits and intervals, each with the quoted source line
- `qaztwin/advisor.py` — deterministic recommendations, KPI cards, morning message (no LLM)
- `qaztwin/ai.py` — Claude calls (extraction, mapping, advisor agent with tools, number guard)
- `qaztwin/app.py` — FastAPI routes + static UI in `qaztwin/static/` (index.html, app.js, style.css; no build step)
- `scripts/ui_smoke.cjs` — headless-browser walk through the jury scenario; `docs/build-plan.md` — the plan

## Log
Record notable Claude Code help/corrections in `docs/claude-code-log.md` (needed for README).
