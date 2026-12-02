# Skeptical judge: risks, scope, demo script

- Round: 1
- Model: `claude-sonnet-5-5`
- Tool calls: Bash × 4
- Duration: 44 s
- Started: 2026-12-02T10:43:26.648Z

## Prompt given to the agent

```text
You are a skeptical hackathon judge and product strategist. Read these files in the repo <repo> : the case brief PDF "ТЗ_Digital_Twin_Lite_RU-KZ-EN.pdf" (use `pdftotext -layout`), "docs/brief.html" (our current research + plan), and the data files in dataset/ (benchmarks_kz.json, iot_emulator.py; extract text from the two passport PDFs; the xlsx can be read with `uv run --with openpyxl python`).

Scoring: working solution 30, technical quality 20, use of Claude Code 20, value 15, 2-minute demo video clarity 15. The jury tests alone using the README, the organizers' data pack, and runs iot_emulator.py themselves. Time left to build: ~2.5 hours, team of 1–2 with Claude Code.

Deliver (max 700 words):
1. The 5 biggest risks to our score and how to mitigate each.
2. What to CUT vs what is must-have, given 2.5 hours, ranked.
3. Anything in the brief or data we may have missed (hidden test cases, traps, ambiguous requirements like "company account", "chain builder", "Lite→Pro switch per node", "OCR of scans").
4. A 2-minute demo video script (timestamps, what's on screen, voice-over lines) that makes track, problem and Claude's contribution obvious.
5. 3 concrete examples we could put in the README section "How we used Claude Code" that would impress judges.
Do not modify any files.
```

## Report handed back (verbatim)

**State check:** the repo has only `qaztwin/importer.py` (uncommitted edit), an empty `tests/` and an empty `static/`. There is no engine, app or UI yet. Everything below assumes about 2.5 h of work and a team of 1–2.

## 1. Top 5 risks and mitigations
1. **Nothing runs end to end (30 + 20 pts).** The entry checklist says one miss means no scoring. Build a vertical slice first: `engine.py` plus a sheet-5 test, then FastAPI with `/api/import`, `/api/twin` and `/webhook`, then one HTML page. Commit every 30 min and keep main runnable. Run the verify-twin skill at T+1:30 and T+2:15.
2. **Reference numbers off or unverifiable (±5%).** Targets: 730,750 / 203,465 / 79,576 / total 1,013,791. Traps:
   - Excess defects use actual output (790), not plan, and are priced at material cost (1,850), not sale price.
   - The 1.2 M repair risk is excluded from the total.
   - Defects are a fraction in Excel and a percent in the JSON and telemetry.
   - The xlsx defect column holds formulas (`=E4/D4`). Compute from the Брак and Выпуск columns, never from formula cells, since cached values may be missing in jury re-saves or CSV exports.
   - Show a "Reference check" panel in the UI with computed vs sheet 5.
3. **Jury can't run it cold (technical quality).** The jury runs `iot_emulator.py` themselves, probably with a guessed URL. README needs three things:
   - One command (`uv run qaztwin`) and the exact `--url http://localhost:8000/webhook`.
   - A pre-loaded demo company, so the page is not empty if they skip the import.
   - Works with no API key, with a visible "deterministic mode" badge. Gate LLM calls behind try/except with a timeout.
   The webhook must return 200 fast, accept the exact emulator payload, and survive malformed JSON with a 422 and no crash.
4. **Claude Code usage looks generic (20 pts).** Keep `docs/claude-code-log.md` live, with real corrections as they happen, and cite commits. CLAUDE.md, hooks, subagents and the verify skill already exist, so show them in the README and video. Check that the model IDs in CLAUDE.md (`claude-haiku-5-5`) are valid before relying on them.
5. **Video unclear (15 pts).** Script it now (section 4) and record at T+2:15 against a stable build. Do not leave it for the last 15 min.

## 2. Ranked scope
**Must-have, in order:**
1. `engine.py`: losses, unit cost, kWh/m², OEE, hours to service, what-if, plus the sheet-5 test.
2. Importer wired to the xlsx, to separate sheets and to CSV, with clear errors for wrong files.
3. Company, chain builder (4 nodes from the pack, with add/remove/reorder), diagram, dashboard and the 3 findings in ₸.
4. What-if: 4 sliders (raw material price, volume, shifts, downtime) with live profit, unit cost and break-even, and a chart.
5. `/webhook` and `live.py`, with thresholds from the passport/config. Show the alarm in the UI with a ₸/hour impact. A "Simulate Pro" button that replays the emulator payload server-side, so the jury doesn't need the CLI. A per-node Manual/Live toggle.
6. README mapped to brief items 1–4.

**Should-have:**
- Rule-based advisor text with benchmark comparison, and the "receipt" (formula and source cell) per number.
- Passport PDF extraction. `pdftotext`-style text extraction plus regex or Claude is enough.
- Metal and mill sheets import and show benchmark deltas.

**Cut:** Kazakh UI, director's PDF, camera/RTSP (show a stub card only), auth (a name field and a profile dropdown is enough), MQTT, 1C (a "coming soon" tile), the full LLM number-guard agent loop. Keep a simple version: the LLM gets only the tool outputs, and any number it prints that isn't in them triggers the fallback text.

## 3. Missed items and ambiguities
- **"Company account"** is undefined. Do a lightweight profile (name, industry, saved in SQLite or JSON) with no passwords.
- **"Chain builder"** needs 3–5 stages, Raw → Workshop → Warehouse. Ours has 4 machines. Add Raw and Shipping end-caps and make the chain editable, not hard-coded.
- **Lite→Pro per node:** a toggle per node. Live mode shows the latest telemetry and ignores the manual numbers for that node.
- **Throughput < 105** is not in the passport. The passport has only 80 °C, 4.5 mm/s and 480 h. The 105 comes from the brief and the emulator, so label its source honestly.
- **Emulator:**
  - It sends only `node_2_vibropress`, but THRESHOLDS covers 4 nodes. The non-press branch sends 98.5 °C for any other node, so use the per-node thresholds for those.
  - Node IDs are `node_1_bsu`, `node_2_vibropress`, `node_3_steam_chamber`, `node_4_packaging`. Your diff already aligns them.
  - Normal ticks 1–2 must not alarm.
  - Hysteresis is not needed. Dedupe alarms per tick.
  - `motohours_total` 486.5 should show "13.5 h to service".
- **Tolerance:** ±5% is on the total and likely on each line. The brief says the data pack wins over the brief text.
- **Tariff nuance:** the 2nd shift includes 1 night hour (23:00–24:00), but the reference ignores it. Don't "improve" the maths and drift off the answer key. Keep the reference number as the headline and mention the nuance in a footnote.
- **Shift-log totals:** 44 shifts, 405 kWh per shift of steam = 2×360 kWh/day plus 90 kWh idle. Derive the 1.5 h/day idle from the "Холостой прогрев" column (0.75 × 2), not from a constant.
- **OCR:** the passports are text PDFs, so the text layer is enough. The jury may upload scans, so add a fallback (tesseract if installed, or Claude vision when a key exists). If neither is available, show a clear message with manual fields.
- **Sheets 3 and 4:** there is no reference answer. They need a different column mapper, and the user enters price, tariff and payroll manually. Flour mill: the 3 Oct row has 74% yield and 90 kWh/t against norms of 75% and 82.
- The brief's example "Node #2 loaded at 58%" implies a utilisation/bottleneck metric. Compute utilisation per node from the log, or by node capacity vs output.

## 4. Demo script (2:00)
- **0:00–0:15, hook.** Screen: title card, then the plant Excel next to the electricity bill. VO: "A 16-person plant in Astana runs on Excel. A real digital twin costs tens of millions of tenge. QazTwin Lite builds one in 15 minutes, with no hardware."
- **0:15–0:45, Lite import.** Screen: drag in the xlsx and a passport PDF. The chain diagram appears, then 3 red leaks and the total of 1,013,791 ₸/month. VO: "Upload the shift log and a passport. The twin finds three bottlenecks itself: the vibropress defects, daytime steam curing, and idle preheating. Every figure is computed by Python formulas."
- **0:45–1:00, receipts.** Screen: click a number to see the formula and source cell, plus the sheet-5 match panel. VO: "Click any number to see its formula and source cell. It matches the reference to the tenge."
- **1:00–1:20, What-if.** Screen: move the night-shift, raw-material and volume sliders. Profit and break-even update. VO: "The What-If simulator shows the profit in tenge for each change."
- **1:20–1:45, Pro.** Screen: terminal runs `iot_emulator.py`, and the vibropress node flips from Manual to Live. An alarm shows 89 °C, 7.3 mm/s, 89 m²/h with a ₸/hour figure. VO: "Pro mode switches one node to live. The emulator streams data and the twin raises the alarm using the passport limits."
- **1:45–2:00, Claude's role.** Screen: a split of the CLAUDE.md rules, a failing then passing test, and the repo commit log. VO: "Claude Code built this, and the maths is tested against the reference. When it mixed up percent and fraction, the test caught it. Free Lite, paid Pro. Built for Kazakhstan's small plants."

## 5. README "How we used Claude Code" examples
1. **Reference-driven development.** The sheet-5 values went in as a failing test first. Claude wrote the engine to pass it, and the test caught a real error (for example, defect loss priced at sale price, or the percent/fraction mix-up). Link the commit, the failing output and the fix.
2. **Guardrails as code.** CLAUDE.md hard rules (the LLM never computes numbers, the 1.2 M repair risk is excluded, units are handled consistently), a PostToolUse hook that runs pytest after every edit, and the verify-twin skill that replays the emulator and confirms an alarm. Show a hook run that blocked a regression.
3. **Parallel subagents with independent review.** One subagent reviewed the skeptic's view of the brief (this report). A second wrote the importer tests for CSV, separate sheets and wrong files. A third attacked the webhook with bad payloads. Record what each found and what you corrected, for instance Claude's first guess at a threshold source (hard-coded vs from the passport).

Optional extra: Playwright MCP, driving the UI to record the demo and check the sliders update.
