# QazTwin Lite

> **About this copy.** Developed in one day for **Claude Code Build Day by Anthropic** (2 December 2026, Digital Twin Lite track);
> this is a public copy of the submission. The hackathon's case data pack (the AstanaBetonProm Excel, two
> machine passports, `benchmarks_kz.json` and `iot_emulator.py`) belongs to the organisers and is **not included**.
> The app starts on five generated example plants instead. Figures quoted below for AstanaBetonProm come from that
> data pack. 36 tests that check the engine against the case's reference answer are skipped until the pack is
> placed in `dataset/`; the other 25 run as they are.

**A digital model of a small plant, built from what it already has: messy Excel, PDF passports and a phone
photo of the shop.** The plant opens as a 3D shop floor you can walk around: every machine shows how busy it is,
what it loses in tenge a month, when it needs oil, filters or an inspection, and whether today is better than
yesterday. The bottleneck pulses red. Type "add a packaging line" or "work 3 shifts" and the plant changes and is
re-priced. Behind every figure are the formula and the source cell, and the plant learns where its own files
contradict each other. When a machine goes live through the webhook, its alarm shows on the floor with what the
fault costs per hour.

Case: **Digital Twin Lite** (Claude Code Build Day, 2 December 2026).

**Demo video (2 min):** [Google Drive folder](https://drive.google.com/drive/folders/1s6LphFjeXQ4FHpkJDcyySGp2hGjUBWgg?usp=sharing)
(shared with anyone who has the link); a copy is in the repository: [`docs/QazTwin_Lite_demo.mp4`](docs/QazTwin_Lite_demo.mp4). The screen is recorded from the running app by
[`scripts/demo_video.cjs`](scripts/demo_video.cjs) (Playwright and ffmpeg); the voice is ElevenLabs, cut at its pauses to match each scene.

The interface is in English. The plant's own files stay in their language (the data pack is Russian), and
quotes from them are shown as written.

![The 3D shop floor](docs/screens/floor-3d.png)

## 1. Who it is for, and the problem

**User:** the owner, the chief engineer and the shift managers of a plant with 10–100 people: paving tile and
concrete, metal fabrication, flour milling, bakeries, dairies, bottling, brick, plastics, furniture, sewing,
printing and chemicals (17 industry templates). Kazakhstan has about 23 000 manufacturers and 22 200 of them are small
([market research](docs/research/21-market-size-willingness-to-pay.md)).

**Problem:** such a plant runs on Excel and paper. Monthly cost arrives weeks late, a defect spike goes
unnoticed for a week, and nobody knows which machine burns the electricity. Monitoring products start with
sensors at $15–50k a year and stop at an OEE percentage; a classic digital twin costs far more.

**Why they would pay:** the plan is a free Lite tier and Pro at about 39 000 ₸ a month. For the reference
plant that is 3.9 % of the monthly loss found on the first upload; local tools such as MoySklad cost 8–54 000 ₸,
sensor-based OEE systems are listed from about €125 per machine a month. The price is a hypothesis, not a tested fact.

**What changes:** for the reference plant in the data pack (AstanaBetonProm, 16 people) the model finds
**1 013 791 ₸ of losses a month** from the files alone, matches the answer key to the tenge, and shows which
three actions recover the money.

## Why this team: built by someone who has worked on the plant floor

The builder worked as a **plant engineer at Mercedes-Benz in the US** and integrated **AI solutions for automation
at Efes Kazakhstan**. Large plants and Kazakh plants fail in the same places, and those places shaped the
product more than the case brief did:

| What goes wrong on a real plant floor | What QazTwin Lite does about it |
|---|---|
| The data exists but nobody trusts it: shift logs typed at the end of the shift, figures copied from the norm, documents that disagree | Files are checked against each other and against machine physics before any figure is shown: the missed 480 h inspection and the electricity copied from shift to shift in the data pack ([`checks.py`](qaztwin/checks.py)) |
| Every plant's Excel looks different; integration projects die on data cleaning | Messy files are read rather than rejected: merged headers, Kazakh and Russian headers, typos, mixed units ([`messy.py`](qaztwin/messy.py)) |
| Plant IT, not the algorithm, decides whether a pilot starts | Runs on one computer, nothing leaves it, no API key required; sensors join through a single webhook, or by pasting one device message ([section 7](#7-integration-and-security)) |
| Managers do not act on "OEE 80 %"; they act on money and a named machine | Losses in tenge per month and per hour, tied to a machine, with one action each |
| An AI that invents a number once loses the shop for good | The LLM never computes money: every figure comes from the engine with its formula and source cell, and a number check blocks any figure the engine did not produce |
| Maintenance is planned by the calendar or done after a failure | Service tasks and hours to the vibration limit per machine, from engine hours and live readings ([`predict.py`](qaztwin/predict.py)) |

## The research behind it

Before and during the build, **31 research and review agents** made **594 tool calls**, **432 of them web
requests**, and wrote **37,862 words** of reports, kept word for word in [`docs/research/`](docs/research/INDEX.md). They covered:

- **The market:** Kazakhstan's 23 000 manufacturers and willingness to pay
  ([21](docs/research/21-market-size-willingness-to-pay.md)), the Kazakhstan SME context
  ([02](docs/research/02-kazakhstan-sme-context.md)), and a per-company landscape of Siemens, Dassault, PTC, NVIDIA,
  Cognite, GE Vernova and 17 digital-twin startups ([landscape](docs/digital-twin-market-landscape.md)).
- **Why twins fail:** why digital twins fail and why small plants do not adopt them
  ([19](docs/research/19-why-twins-fail.md)), user research with SME manufacturers ([16](docs/research/16-sme-user-research.md)),
  and what $100k enterprise twins buy and which parts can be made "lite" ([13](docs/research/13-enterprise-twins-feature-map.md),
  [18](docs/research/18-lite-versions-of-enterprise-features.md)).
- **Plant equipment:** PLCs, gateways, meters, OPC UA, MQTT and OT security
  ([22](docs/research/22-plant-equipment-integration-security.md)), plus domain notes on precast concrete, metal and
  flour ([06](docs/research/06-domain-concrete-metal-flour.md)).
- **Methods:** papers on LLMs with digital twins ([15](docs/research/15-research-papers.md)), the LLM-plus-deterministic
  maths pattern ([03](docs/research/03-llm-math-hybrid-patterns.md)), and two prototypes measured on this machine:
  phone video to a visual twin with a local VLM ([26](docs/research/26-video-to-visual-twin.md)) and messy-Excel ingestion
  ([27](docs/research/27-messy-excel-ingestion.md)).
- **Independent checks:** an auditor re-derived every figure from the raw cells ([29](docs/research/29-reference-audit.md)), and
  a security reviewer attacked the routes and parsers ([30](docs/research/30-security-review.md)).

## 2. What is implemented

| Requirement in the brief | Where | How to check |
|---|---|---|
| Web portal with a company account | [`qaztwin/app.py`](qaztwin/app.py) `/api/company`, header of the page | "New company" creates one; the list survives a restart |
| Chain builder, 3–5 stages | **Setup & data** screen, `PUT /api/twin/nodes` | Add, remove, reorder, retype a stage; the animated line redraws |
| Import of Excel/CSV and PDF passports | [`importer.py`](qaztwin/importer.py), [`passports.py`](qaztwin/passports.py), `POST /api/import` | Drop `dataset/*.xlsx` and `*.pdf`; each passport value shows the line it was read from |
| Hybrid logic: maths in code, LLM for documents, anomalies, advice | [`engine.py`](qaztwin/engine.py) computes; [`ai.py`](qaztwin/ai.py) reads, maps, explains | Section 5 below; number guard test in [`tests/test_app.py`](tests/test_app.py) |
| Losses in ₸ within ±5 % of sheet 5 | **Money lost** screen, `GET /api/analysis` | "Check against the reference sheet": 0.00 % deviation on all three losses and the total |
| What-If with 3+ sliders and profit in ₸ | **Scenarios** screen, `POST /api/whatif` | 7 sliders and 2 switches; profit, margin, unit cost and break-even update live |
| Lite → Pro: endpoint for the IoT stream | **Sensors** screen, `POST /webhook`, [`live.py`](qaztwin/live.py) | Run the emulator or press "Simulate stream" |
| Detect overheating or a pace drop | `live.py`, thresholds from the passport PDF | Alarm after two readings past the limit, with ₸/hour and the passport's stop rule |

Beyond the brief, from the second research round ([landscape](docs/digital-twin-market-landscape.md),
[ideas](docs/agents.md)):

- **The 3D shop floor** ([`floor3d.js`](qaztwin/static/floor3d.js), three.js served locally). A machine model per
  stage type (13 machine types: press, mixer, oven, cutter, welder, mill, extruder, filler and others) in a factory hall with
  workers, a forklift and a crane. Product moves on the belts at the live pace and defects drop off the line. The
  bottleneck and any alarm pulse red. Click a machine for its figures, live readings, losses and maintenance; drag,
  scroll or use W A S D to walk; "Go to the problem" flies to it. All figures come from the engine.
- **Predictive maintenance** ([`predict.py`](qaztwin/predict.py)). A wear model, ln(vibration) against engine
  hours, fitted per machine type on 4 768 readings of 42 machines run to failure
  ([`run_to_failure.csv`](dataset/maintenance/run_to_failure.csv), generated by
  [`scripts/make_maintenance_data.py`](scripts/make_maintenance_data.py)). R² is 0.79–0.91 and the failure-hour
  error is shown with every forecast. It gives hours to the vibration limit (live readings when there are any) and
  a service plan: oil, filters, mould, bearings, cleaning, soonest first. For the reference press it reports the
  480 h inspection 5 h overdue and the limit about 15 h away.
- **Change the plant in words** ([`command.py`](qaztwin/command.py)). "Add a cutter after the press", "replace the
  mixer with 20 m³/h", "remove the packaging line", "work 3 shifts", "output +15%", in English or Russian. Each
  becomes a proposal the engine prices; nothing changes until "Apply".
- **Machine speed and line balance**: a speed slider per machine shows its rate, seconds per unit and load. The
  line runs at its slowest stage; the panel names what limits it, what limits next, and the capacity against
  demand. The belts on the floor follow the sliders.
- **Connect a source instead of uploading** ([`connectors.py`](qaztwin/connectors.py)): a Google Sheets link or
  an https link to an .xlsx or .csv file, synced by hand, every 15 minutes, hourly or daily. Every pull goes
  through the same importer and checks, with a sync history. Read-only; only public https addresses, with
  redirects checked, so a link cannot reach the plant's own network. 1C, SQL warehouses and OPC UA/MQTT are
  shown as next.
- **Trends and forecasts**: output, defect rate and kWh per unit by day, the last day against the day before and
  the month average, each point linked to its rows in the log, plus a dashed 5-day forecast (a straight line through
  the last 5 days, with its typical error shown).
- **A plant assistant, not a search box**: the Advisor is a conversation with starter questions for
  understanding, deciding, maintenance and brainstorming, follow-ups after every answer, and the number check on
  every reply.
- **Five more plants to explore** ([`scripts/make_demo_plants.py`](scripts/make_demo_plants.py)): a bakery, a metal
  works, a water bottler, a brickworks and a second precast plant, all fictional. Each is imported at start-up
  through the same importer as an upload and hides its own problem: a defect spike, copied meter readings, a kiln
  heated while empty, wear-driven defects, a weak second shift. Pick one from the company list. "Simulate stream"
  makes every machine of the selected plant live (Pro).

- **Messy Excel is understood, not rejected** ([`messy.py`](qaztwin/messy.py)). Title rows, merged two-row
  headers, typos, Russian, Kazakh or English headers, shuffled columns, dates in four formats, "7%" next to 0.07,
  subtotals mid-table. The table is found, each column is matched with a confidence, the uncertain ones are marked
  for a person, and impossible rows are kept aside. Try `dataset/messy_examples/messy_log.xlsx`: 44 shifts
  recovered, a row with more defects than output set aside, an engine-hour counter reset found.
- **Your files, checked against each other** ([`checks.py`](qaztwin/checks.py)). Spreadsheet against passports,
  shift log against machine physics, totals against rows: 18 checks on the data pack. They find the inspection
  that the passport requires at 480 engine hours and the log passed without a note, and electricity written as
  exactly 560 kWh in every shift, probably copied rather than metered; they confirm that line and chamber
  electricity match the machines' ratings.
- **The plant's own photo is the twin** ([`scene.py`](qaztwin/scene.py)). Upload a photo or a phone video; a local
  vision model (Qwen via Ollama, optional) suggests where each machine is, the user confirms or draws the boxes, and
  each box shows its stage's live state and losses. The picture never leaves the computer.
- **A calculation behind every number.** Click a figure or open "How this was calculated": formula, inputs, source cell.
- **Find my best plan.** Tries every combination of the levers the plant controls and shows the top three.
- **Should I buy a second press?** A yes or no with payback. For the reference plant: no, the press runs at 83 %.
- **Connect a device without a programmer.** Paste one message from a gateway or meter; fields are mapped
  onto the model's metrics and you confirm.
- **Morning message.** Three lines in tenge and one action, the way an owner would read it in a messenger.
- **Number check you can try.** Paste any sentence about the plant on the **Assistant** screen: numbers the engine
  did not compute are marked. It is the same check every Claude answer passes through.
- **Director's report.** One button prints the losses, receipts and actions, or saves them as a PDF.
- **Metal workshop and flour mill sheets** are analysed too (availability, scrap, kWh/t, the anomalous day).

## 3. Run it locally

Needs Python 3.11+ and [uv](https://docs.astral.sh/uv/). The first run needs the internet to install packages.
No API key is required.

```bash
git clone https://github.com/bainazarseitek/digital-twin-lite.git
cd digital-twin-lite
uv sync                # installs dependencies, about 20 seconds
uv run qaztwin         # starts the server and opens http://localhost:8000
```

The terminal prints the address. If port 8000 is busy the server takes the next free one up to 8010.
The demo plant from `dataset/` is already loaded, so the page is never empty.

Without uv: `python -m venv .venv && source .venv/bin/activate && pip install -e . && python -m qaztwin.app`.

**Tests** (59, about six seconds): `uv sync --group dev && uv run pytest -q` → `59 passed`. As a user, end to end
(register, upload Excel, PDFs, a photo and a video, change the plant, live alarm, every demo plant):
`node scripts/e2e_user.cjs` with the server running (needs Playwright; see the file header). Everything at once
(lint, tests and, if Playwright is installed, the browser walk-through): `./scripts/verify.sh`. GitHub Actions runs
lint and tests on every push.

**Optional: local vision model** for the plant photo: install [Ollama](https://ollama.com), then
`ollama pull qwen3.5:9b` and `ollama serve`. Without it, machines are placed on the photo by hand.

**IoT emulator** from the data pack, in a second terminal:

```bash
python3 dataset/iot_emulator.py --url http://localhost:8000/webhook --interval 2
```

**Optional: Claude.** Copy `.env.example` to `.env` and put your key in `ANTHROPIC_API_KEY`. The footer changes
from "Offline mode: no API key" to "Claude connected". Without a key every screen still works; the advisor answers
from engine calculations and says so.

## 4. Jury walkthrough (5 minutes)

0. A first visit opens the **landing page**: what the product does, four steps, and the six example plants as cards.
   Open one, or "Create your company". The 3D floor opens next. The press is the red bottleneck. Press "Go to the problem", then
   "Maintenance plan", then a trend card. Type "add a packaging line" into the box at the bottom and apply it.
   Switch the company list to "Шымкент Су" or "Караганда Металл Конструкция" to see another industry.
1. **Money lost**: **1 013 791 ₸** a month. Click any figure for its calculation.
2. Three losses, 730 750 + 203 465 + 79 576 ₸. Open "How this was calculated" on one. "Check against the
   reference sheet" compares each with sheet 5 of the data pack.
3. "Your files, checked against each other": the missed 480 h inspection and the copied electricity figure.
   Open "Sources" on a finding to see the two documents it compares.
4. Press "Try in Scenarios" on the night-tariff loss: profit rises by **+203 465 ₸** and the leak disappears from
   the line. Move "Material price" to +10 %: profit falls and break-even rises. Press "Find best plan" and
   check the second-press question.
5. **Sensors**: upload any photo or short video of a production line (see section 10), place the press on it, then
   press "Simulate stream" (or run the emulator). After the second abnormal reading the press box turns red:
   temperature above 80 °C, vibration above 4.5 mm/s, rate below 105 m²/h, about 80 000 ₸ lost per hour, and the
   stop rule quoted from the passport.
6. **Setup & data**: "New company", then upload `dataset/messy_examples/messy_log.xlsx`. The shift log is recovered from
   an unfamiliar layout; the report shows how each column was matched and which rows are impossible. A file that
   is not a spreadsheet returns a clear message instead of a crash.
7. **Assistant**: click "Which machine needs service first?" or "Should we move to three shifts?", then a follow-up.
   Every reply shows how many of its numbers were checked against the engine.

## 5. How the hybrid works

| Job | Code | Claude (optional) |
|---|---|---|
| Losses, OEE, energy, unit cost, break-even, What-If, plan search, capex | all of it, in `engine.py` | none |
| Passport values (80 °C, 4.5 mm/s, 500 h) | PDF text layer and patterns | reads the PDF natively, scans included; each quote is then checked against the PDF text in code |
| Alarms | thresholds from the passport, two consecutive breaches | none |
| Advice | ranked templates from engine results | calls engine tools; node ids are enums taken from the model |
| Unknown device message | field-name heuristics | proposes the mapping; the user confirms |

**The number guard.** Claude never computes. It calls tools such as `get_losses` or `run_whatif`, and every
number in its answer is compared with the numbers those tools returned. An unknown number triggers one retry;
if it survives, the answer is rejected and the engine's own text is shown, with the rejected numbers listed.
The guard is plain code. [`tests/test_ai.py`](tests/test_ai.py) drives the whole loop with a scripted fake
client: a made-up figure is retried, then blocked; a bad node id or an unknown tool returns an error to the
model instead of crashing; an API failure or a refusal falls back to the engine's answer.

```
xlsx, csv ─► importer.py ─► engine.build_twin ─► model (stages, tariffs, costs, a source for every value)
pdf ───────► passports.py (limits with quotes) ──┘        │
emulator ──► POST /webhook ─► live.py ─► alarm in ₸/h     ├─► engine.analyze / whatif / optimize / capex
                                                          └─► app.py (FastAPI) ◄─ ai.py (optional)
                                                                   │
                                                          static/ (one page, no build step, no CDN)
```

**Wording.** Lite is a *digital model*: data is entered by people. Pro is a *digital shadow*: data arrives by
itself, decisions stay with people. Nothing is written back to a machine, so we do not call it a closed-loop twin.

## 6. Wrong input

| Input | What the user sees | Test |
|---|---|---|
| A file that is not Excel, CSV or PDF | HTTP 400, "Unsupported format…" | `test_import_via_upload_and_wrong_files` |
| A broken `.xlsx` | HTTP 400, "Could not open the Excel file…" | same |
| A sheet in an unfamiliar layout | recovered if a shift log is found: columns matched with a confidence, impossible rows kept aside | `test_messy_log_is_recovered_with_findings` |
| A table with nothing recognisable | HTTP 400 naming the sheets that are needed | `test_import_via_upload_and_wrong_files` |
| Sheets exported one by one as CSV (`;`, decimal commas, cp1251) | imported; same 1 013 791 ₸ | `test_reference.py` |
| A scanned PDF with no text layer and no API key | message asking for a key or manual entry | `passports.py` |
| Telemetry that is not JSON, has no numbers, or is over 64 KB | HTTP 422 or 413, nothing crashes | `test_webhook_rejects_bad_payloads` |
| A reading from a node that is not in the chain | stored and shown as unknown, no alarm | same |
| A slider or parameter that is not a number | HTTP 422 or 400 | `test_whatif_optimize_capex`, `test_params_are_editable…` |

## 7. Integration and security

Plants reject software at the integration step more often than at the demo, so the Pro path is built to be
approved by plant IT:

- **Outbound only.** The plant sends readings to `/webhook`. The service never connects into the plant network.
- **Read only.** There is no endpoint that sends a command to a machine.
- **Only metrics leave the site:** temperature, vibration, pace, power. No video, no personal data.
- **Every message is validated:** JSON shape, 64 KB limit, optional device token (`QAZTWIN_WEBHOOK_TOKEN`,
  sent as the `X-QazTwin-Token` header).
- **Local by default.** The server binds to 127.0.0.1 and answers only to `localhost` host names, which blocks
  DNS rebinding. Requests that change data are refused when they come from another web page in the same browser
  (checked by the `Origin` header); devices send no `Origin` and are accepted. To serve a network, set
  `QAZTWIN_HOST=0.0.0.0` and list the allowed names in `QAZTWIN_ALLOWED_HOSTS`. The API key lives in `.env`,
  which is ignored by git, and is never returned or logged.
- **Hostile files are bounded.** At most 12 files, 20 MB each, 20 sheets of 5 000 rows by 60 columns; sheet
  formulas are evaluated by a small arithmetic parser, never by `eval`; `NaN` and infinite values are rejected.
  Telemetry: 64 KB per message, 50 devices, ids and timestamps validated.
- **Device profiles** describe a vendor's message instead of code. Three ship with the product (the
  emulator's format, a flat JSON from a Modbus gateway, a power meter); new ones are created on the page.

The gateway and meter profiles go through the same webhook and are covered by tests, but they have not been
tried on real hardware. Details: [equipment and integration research](docs/research/22-plant-equipment-integration-security.md).

## 8. How Claude Code was used, and what was corrected

The whole project was built in Claude Code today. The record is in the repository:
[`CLAUDE.md`](CLAUDE.md) (hard rules), [`.claude/`](.claude) (test hook, two subagents, a verify skill),
[`docs/research/`](docs/research/INDEX.md) (31 agent prompts and reports, exported verbatim), [`docs/build-plan.md`](docs/build-plan.md)
and the running [log](docs/claude-code-log.md).

**1. The answer key came first, and a hook enforced it.** Sheet 5 went in as a failing test before the engine
existed, and a PostToolUse hook runs the suite after every edit. It caught three mistakes by Claude:
the package was not importable by pytest; Claude's own CSV test used cp1251, which cannot hold the ₸ sign;
and the interface and the plan claimed the optimiser "checks 180 plans", a figure copied from a research
agent's sketch. The test showed 24 combinations, 16 of them feasible, so the page now prints the real counts.

**2. Research as a team of agents, with the lead checking them.** 22 subagents in 4 rounds (310 tool calls,
276 web requests) covered the market, competitors, papers, users, the Claude API and plant equipment. The
lead session cross-checked them and several findings changed the design: Sonnet 5.5 rejects a forced tool
call, so extraction uses `output_config.format`; citations cannot be combined with structured output, so
quotes are verified in code; one agent assumed a chamber batch size that the data pack does not state, so its
"the chamber is the bottleneck" conclusion was not adopted. Unverified claims stay labelled in the reports.
A fifth round, asked for by the team to think beyond the brief, sent six more agents to the big vendors,
the startups, Higgsfield, phone video and messy Excel. Two of them tested on this machine rather than only
reading: one found that the downloaded `qwen3.5:9b` reads images in about 4 s per frame but that Ollama's
structured output is broken on this install (so the app asks for JSON in the prompt and validates it in code);
the other built and measured the messy-Excel prototype that became `qaztwin/messy.py`.

**3. Independent verification: an auditor, a security reviewer and a browser.** A `reference-auditor` subagent re-derived the
plant's numbers from the raw cells without reading the engine and compared them with the running app: 24
checks, no discrepancy. It also listed what was right but could mislead. Two of those were fixed: the plan
search now says that its baseline is a forecast with defects staying at 7 %, not last month's loss; and an
advice line that paraphrased the chamber passport now quotes the passport's own rule instead.
A security-review subagent read every route and parser and confirmed eleven issues by running them: among
them, a 1.4 KB spreadsheet that declared 6.5 million cells, a cell formula `=9**9**9` that froze the server,
`NaN` in telemetry that broke the live page, and any other web page being able to post forged sensor data to
localhost. All were fixed and are pinned by `test_hostile_inputs_from_the_security_review`.
A scripted headless-browser run ([`scripts/ui_smoke.cjs`](scripts/ui_smoke.cjs)) walks the jury scenario in
18 steps, including no horizontal overflow at 1024 and 390 px; its screenshots exposed a table that overflowed
its card, two loss labels drawn on top of each other and photo labels cut off at the top edge, all fixed.
The English redesign was done by a separate agent in its own git worktree while the lead translated the
backend, so the two never edited the same files; the merge was clean and the walk-through passed first time.

**4. Screenshots caught what tests did not.** On the 3D floor every machine first read "vibration limit in 0 h":
the forecast compared a plant's 4 985 engine hours with a wear curve trained on about 540 h of life, without
scaling. The bakery's line once turned into the water bottler's, because the active company is one setting on the
server and another window had switched it; chain edits now carry the company id and are refused with 409 if it
changed. And the engine had assumed m² of paving tile everywhere, which the five new plants in pieces exposed; the
product unit now follows the main machine.

**Where people corrected Claude.** Claude's first timeline assumed the wrong time of day and was rebuilt.
The integration ladder, the device profiles and the security statement exist because the team has deployed
a computer-vision product at a brewery (Efes Kazakhstan) and has worked as a plant engineer at Mercedes-Benz, and knew that plant IT, not the algorithm, decides whether a pilot
starts. The market sizing round was asked for by the team after Claude had moved on to building. The team
also asked for an English, plainer interface, for suppliers and data control to be considered, and for the
"Higgsfield for plants" and onboarding-agent ideas ([agents.md](docs/agents.md)).

## 9. Limits and next steps

- The data pack covers one month of one plant; the 22-day month and the 60 mm tile thickness are assumptions
  shown in the interface.
- What-If treats defects as lost sales as well as lost material, so its effect for the defect fix is larger
  than the sheet 5 figure, which counts material only. The page says so next to the button.
- The curing chamber's batch size is not in the data, so the press is treated as the bottleneck.
- Indirect costs are not in the data pack. They are derived from the planned unit cost (2 450 ₸/m²) minus
  material, payroll and energy, so profit and break-even rest on that plan figure.
- Press availability is taken from the engine-hour counter in the log (8 h per 8 h shift), not measured.
- The maintenance model is trained on generated run-to-failure data, not a real fleet; it is meant to be
  replaced by the plant's own history. Engine hours for machines without their own counter are taken from the
  plant's log and labelled as such.
- The plain-language command box matches keywords (English and Russian); with an API key the next step is to
  let Claude draft the change, still through the same proposal and confirm step.
- The 3D machines are generated from the stage type, not from the plant's CAD or photos.
- The onboarding agent, supplier submissions, 1C and data-warehouse connectors, share links and
  multi-user roles are designed in [agents.md](docs/agents.md), not built.
- Recovered rows that look impossible are kept aside but cannot yet be accepted or corrected from the page.
- Next: a photo of a paper journal turned into a table, a real messenger bot for the morning message,
  MQTT and OPC UA inputs, 1C export, a Kazakh interface, and benchmarks across plants once there are ten.

## 10. Troubleshooting

| Symptom | Fix |
|---|---|
| `uv: command not found` | Install uv (`curl -LsSf https://astral.sh/uv/install.sh \| sh`) or use the pip commands above |
| The browser did not open | Open the address printed in the terminal |
| The emulator prints a connection error | Use the port printed at start: `--url http://localhost:<port>/webhook` |
| The page shows old data | **Setup & data** → "Load demo data", or delete `data/runtime/` |
| No boxes suggested on the photo | Ollama is not running or the model is not installed: place the machines by hand, or run `ollama serve` |
| The badge says no API key | Create `.env` from `.env.example`; restart the server |

## 11. A photo for the Live demo

The repository ships no plant photo, because the data pack has none and we do not publish pictures of real plants
we do not own. For the demo, use a phone photo or a 10–20 s video of any production line. Without Ollama, drag a box
around each machine; with Ollama and `qwen3.5:9b`, the boxes are suggested in about 8 s on an Apple M4 Pro.
