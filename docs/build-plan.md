# QazTwin Lite: final build plan

Written at 16:30 on 2 December 2026, after re-reading all 22 research reports in [`docs/research/`](research/).
Deadline: final commit at **19:30**. This file is the single source for what gets built, in what order, and why.

## 1. Verdict: keep the idea, sharpen it, cut the rest

We do not start from scratch. The deterministic engine already reproduces the answer key to the tenge
(730 750 + 203 465 + 79 576 = 1 013 791 ₸) and nine tests guard it. Every research round points at the same
product, so the remaining three hours go into making it run end to end and making it provable.

**The product in one sentence:** a plant's own Excel log and equipment passports become a model of the line that
shows where money leaks, proves every figure, tells the owner what to change, and then watches the machine live.

**What we are selling is trust, not a dashboard.** The research says this from five directions:

| Finding | Reports | What it means for the build |
|---|---|---|
| The riskiest assumption is that owners trust numbers computed from their own Excel | 21, 16 | A receipt (formula + source cell) on every figure |
| LLM-built plant models fail *silently*; only an independent reference catches it | 15, 19 | A self-check panel against sheet 5, and the LLM never computes |
| Competitors start with sensors at $15–50k a year and stop at an OEE percentage | 01, 05, 13 | Start from files, show tenge, add sensors later |
| The six-figure value that runs without sensors is bottleneck, capex and plan search | 13, 18 | "Find my best plan" and "Should I buy a second press?" |
| Alerts are ignored unless each has a cost and an action | 19, 05 | One alarm, in ₸/hour, with the stop rule quoted from the passport |
| Owners read one message on a phone, not a dashboard | 16 | A three-line morning message in tenge |
| Vendors get blocked by plant IT, not by technology | 22, 12 | Outbound-only, read-only device profiles and a written security statement |

## 2. The product: four steps on one page

Each step is one mandatory item of the brief and one scene of the video.

| Step | Screen | Brief item | What the user sees |
|---|---|---|---|
| 1. **Собрать** (build) | Company + chain | Account, chain builder of 3–5 stages | Create or pick a company, drop the Excel and PDFs, get a chain: Сырьё → БСУ → Вибропресс → Камера → Упаковка → Склад. Stages can be added, removed, reordered and edited. The line is animated at the real pace. |
| 2. **Найти** (find) | Losses | Hybrid logic | Three leaks ranked in tenge, total 1 013 791 ₸/month. Click a figure for its receipt. Green self-check against sheet 5. KPI strip: OEE, kWh/m², unit cost, hours to service. |
| 3. **Решить** (decide) | What-If | Simulator with 3+ sliders and profit in ₸ | Six sliders, live profit, margin, unit cost and break-even. "Apply" on a loss card sets the sliders for that fix. "Find my best plan" tries every combination of the levers and shows how many it checked. "Second press?" gives a yes or no with payback. |
| 4. **Следить** (watch) | Pro / Live | Lite → Pro endpoint and button | `POST /webhook` takes the emulator stream. The press tile flips from Manual to Live, and after two bad readings an alarm shows the loss in ₸/hour and the passport's stop rule. A "Simulate Pro" button replays the stream so the jury needs no terminal. "Connect a device" shows three profiles and the security rules. |

Across all four: an advisor panel ("Что делать?") and the morning message.

## 3. Who does the arithmetic

| Job | Code (`engine.py`, `live.py`, `passports.py`) | Claude (`ai.py`), optional |
|---|---|---|
| Losses, OEE, energy, unit cost, break-even, What-If, plan search, capex | all of it | none |
| Passport values (80 °C, 4.5 mm/s, 500 h) | text layer + patterns | reads the PDF natively, including scans; every quote is checked against the PDF text in code |
| Alarms | thresholds from the passport, two consecutive breaches | phrases the message |
| Advice | ranked template from engine results | calls engine tools with enum-typed parameters; a number guard rejects any figure that no tool returned |
| Unknown device message | key-name heuristics | proposes the field mapping; the user confirms |

Without `ANTHROPIC_API_KEY` everything still works, and the header shows "детерминированный режим".
Extraction uses `output_config.format`, because Sonnet 5.5 rejects a forced tool call (report 07).

## 4. Scope

**Must ship (in this order):**
1. `qaztwin/app.py`: server, demo company preloaded, all endpoints below, port fallback 8000–8010.
2. UI steps 1–4 with receipts, self-check, sliders, alarm in ₸/hour and the Simulate button.
3. README with run steps, a requirement-to-file table, the security statement and three Claude Code examples.

**Should ship:** animated line, best-plan button, second-press card, apply-to-What-If, morning message,
advisor with number guard, device profiles screen, metal and mill cards (the engine already computes them).

**Cut, listed in the README as roadmap:** photo of a paper journal, 3D view, real Telegram bot, Kazakh UI,
stochastic simulation, MQTT, 1C sync, passwords, benchmarks against peers.

**Claims we do not make** (report 19): "real-time digital twin" for Lite, guaranteed savings, "AI never
hallucinates". The README says Lite is a digital model and Pro is a digital shadow.

## 5. Architecture

```
dataset/*.xlsx, *.pdf ──► importer.py ──► engine.build_twin ──► twin (nodes, tariffs, costs, sources)
                                               │
passports.py (PDF → limits with quotes) ───────┤
                                               ▼
emulator ──► POST /webhook ──► live.py ──► alarms in ₸/h      engine.analyze / whatif / optimize / capex
                                               │                         │
                                               └────────► app.py (FastAPI, JSON) ◄── ai.py (optional Claude)
                                                                │
                                                     static/index.html + app.js + style.css
```

- No build step, no CDN, no database server. State is one JSON file per company in `data/` (gitignored).
- The page polls `/api/live` every second while the Live step is open.
- Blocking work (pypdf, openpyxl, Claude calls) runs in plain `def` handlers, which FastAPI puts on a thread pool.

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | status, AI mode |
| `GET/POST /api/company` | list, create, select a company |
| `POST /api/import` | multipart `files`: xlsx, csv, pdf; returns warnings; HTTP 400 with a Russian message on a wrong file |
| `POST /api/demo` | load the data pack from `dataset/` |
| `GET /api/twin`, `PUT /api/twin/nodes` | read the chain; add, remove, reorder, edit stages |
| `GET /api/analysis` | losses with receipts, KPIs, self-check, metal and mill cards |
| `POST /api/whatif`, `POST /api/optimize`, `POST /api/capex` | simulator, plan search, second press |
| `POST /webhook` | telemetry in any known profile; HTTP 422 on a bad payload |
| `GET /api/live`, `POST /api/live/simulate`, `POST /api/live/reset` | live state, replay, reset |
| `GET /api/profiles`, `POST /api/profiles/map` | device profiles; map an unknown message |
| `POST /api/advice`, `GET /api/morning` | advisor, morning message |

## 6. Timeline

| Time | Step | Done when |
|---|---|---|
| 16:35–17:05 | `app.py` + API tests | `uv run qaztwin` serves the demo plant; `/api/analysis` returns 1 013 791; the emulator raises an alarm. **Commit.** |
| 17:05–17:50 | UI steps 1–4 | All four steps usable in the browser. **Commit at 17:30 and 17:50.** |
| 17:50–18:10 | Animated line, best plan, second press, morning message, device screen | Visible in the UI. **Commit.** |
| 18:10–18:30 | `ai.py`: advisor with tools and number guard, passport reading, offline fallback | Works with and without a key. **Commit.** |
| 18:30–18:45 | `/verify-twin`, `reference-auditor`, `ui-tester` in a headless browser; fix what breaks | PASS table. **Commit.** |
| 18:45–19:00 | README, Claude Code log, screenshots | Jury can run it cold. **Commit.** |
| 18:50–19:15 | Video (recorded by the team while the README is finished) | Under 2 minutes, uploaded |
| 19:15 | Final push | 15 minutes of buffer |

Rule: nothing new after 18:30. If a step slips, the "should ship" list is cut from the bottom up.

## 7. Video script (2:00)

| Time | Screen | Line |
|---|---|---|
| 0:00–0:15 | Excel log next to the app | "A 16-person tile plant in Astana runs on Excel. A real digital twin costs millions. This one is built from the files they already have." |
| 0:15–0:40 | Drop the xlsx and a passport; the line starts moving; three leaks appear | "It finds three leaks: 1 013 791 tenge a month. Python computes every figure; Claude only reads documents and explains." |
| 0:40–0:55 | Click a figure → receipt; self-check turns green | "Every number shows its formula and the cell it came from, and matches the reference to the tenge." |
| 0:55–1:20 | Sliders, "Find my best plan", "Second press?" | "What-If shows profit in tenge. One button tries every combination of the levers. Second press? No: it runs at 83%. Fix the leaks first." |
| 1:20–1:45 | Run the emulator; the press flips to Live; alarm | "Pro: one machine goes live. 89 degrees, pace down. The twin says what it costs per hour and quotes the passport: stop the press." |
| 1:45–2:00 | CLAUDE.md, a hook failing then passing, `docs/research/` | "Built with Claude Code: 22 research agents, a test hook that caught two bugs, an auditor that re-derived every number." |

## 8. Risks

| Risk | Guard |
|---|---|
| Nothing runs end to end | Server and API first, committed at 17:05 before any UI polish |
| Numbers drift from the key | `tests/test_reference.py` runs after every edit through a hook |
| Jury has no API key | Deterministic fallback for every AI feature, tested with the key unset |
| Jury uploads sheets as CSV, or a wrong file | Importer handles `;`, comma decimals, cp1251; wrong files return a clear Russian message |
| Port 8000 busy | Fallback to 8001–8010, printed at start |
| Emulator run with a guessed URL | `/webhook` and `/api/webhook` both accept it |
| Video left to the last minute | Recording starts at 18:50 against the 18:45 commit |

## 9. Models

- **Coding:** Claude Fable 5.2 in the main session. The remaining work is one large interface wired to an
  existing engine, with about two hours to do it; the cost of a wrong first pass is time we do not have.
  Checks run as subagents (`reference-auditor`, `ui-tester`).
- **Inside the product:** `claude-sonnet-5-5` for the advisor and passport reading, `claude-haiku-5-5` for
  field mapping. Both can be overridden with `QAZTWIN_MODEL`.
