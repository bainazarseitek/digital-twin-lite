# English UI redesign in a separate git worktree

- Round: 6
- Model: `claude-fable-5-2`
- Tool calls: Read × 30, Bash × 23, Write × 5, Edit × 1
- Duration: 908 s
- Started: 2026-12-02T12:03:15.047Z

## Prompt given to the agent

```text
You are redesigning the front end of QazTwin Lite, a hackathon product that a jury will open in a browser today. You work in your own git worktree of the repo; I (the lead session) am editing the Python backend in the main checkout at the same time, so stay inside the files listed below.

## The product, in three sentences
A small plant (16 people, paving tile) uploads its Excel shift log and equipment passports. The app builds a model of the production line, shows where money leaks in tenge (₸) with the formula and source cell behind every number, lets the owner try what-if scenarios, and watches one machine live through a webhook, raising an alarm that says what the fault costs per hour. Users: the plant owner (five minutes, wants money and one action) and the chief engineer.

## What the user said about the current UI
"It should be in English, we need simple UI-UX, use best practices, not like AI generated." Take that literally. My own diagnosis of what makes the current page look generated and busy:
- Too much at once: a five-tile KPI strip, an animated line, a tab bar with numbered circles and subtitles, then two-column grids of cards, all on one screen.
- A grey explanatory sentence under almost every heading; chips and pill badges everywhere; cards nested in cards; drop shadows; a pulsing alarm; Unicode glyphs used as icons (✦ ⚠ ▶ ✓ ✗ →).
- Headings that name features ("Самопроверка по эталону") instead of answering the owner's question.
- Everything is in Russian.

## What I want instead
A calm, plain product UI that looks like a person designed it for a plant owner: think of the restraint of Linear, Stripe's dashboard or GOV.UK, not a landing page.
- All interface text in English, short and concrete: label, number, unit. Delete any sentence that explains the software rather than the plant. Sentence case.
- One job per screen. Five destinations: Plant (setup: company, files, chain, parameters), Losses (default screen: the answer), What-if, Live, Advisor. Plain text navigation, no numbered circles or subtitles.
- Typography: system font stack, two or three sizes, tabular numerals for all figures. Colour: near-black on white or a very light grey, one accent for interactive elements, and red/amber/green only for machine or check state, always next to a word. No gradients, no shadows beyond a hairline border, no emoji or decorative glyphs, no pill badges unless they carry a state. Tables for tabular data; a card only where there is a real object (a loss, an alarm).
- Numbers: thousands separated by a non-breaking space, decimal point: `1 013 791 ₸`, `80.5%`, `1.21 kWh/m²`.
- The animated line is the "twin" and must stay, but calmer and where it earns its space (for example the top of Losses and Live, or a compact strip). It must keep: blocks moving at the scenario's pace, a ₸ label and drip on each stage that loses money, a stage turning red when it alarms, manual vs live state.
- "How this was calculated" (formula, inputs, source cell) stays one click from every figure. This is the product's main trust feature; make it feel solid, not hidden.
- Sensible empty, loading and error states. Visible focus, labelled controls, text contrast at least 4.5:1, keyboard operable, `prefers-reduced-motion` respected. Works at 1360 and 1024 px wide and is not broken at 390 px.
You have room to make design decisions; the list above is direction, not a wireframe.

## Files you own
- `qaztwin/static/index.html`, `qaztwin/static/style.css`, `qaztwin/static/app.js` (no build step, no frameworks, no CDN, no external fonts, no inline `<script>`: the server sends `Content-Security-Policy: default-src 'self'; style-src 'self' 'unsafe-inline'`).
- `scripts/ui_smoke.cjs` (update its selectors and assertions to your new UI) and `docs/screens/*.png` (it regenerates them).
Do not edit Python files, tests, README, CLAUDE.md or docs other than screenshots.

## The functional spec is the current app.js
Read `qaztwin/static/app.js` fully before designing: it is the complete list of capabilities and of the API calls (`/api/state`, `/api/company`, `/api/import`, `/api/demo`, `/api/twin/nodes`, `/api/twin/params`, `/api/whatif`, `/api/optimize`, `/api/capex`, `/api/live`, `/api/live/simulate`, `/api/live/reset`, `/webhook`, `/api/profiles`, `/api/profiles/map`, `/api/morning`, `/api/advice`, `/api/guard/check`). The API shapes will not change. Nothing may disappear; you may merge, reorder and demote. Checklist:
- Company switcher and "new company" dialog. Upload by drag-and-drop and by click, with the import result and warnings. "Load demo data". List of recognised sheets. Passports with each value, its quoted source line and the verified mark.
- Chain builder: add, remove, reorder, rename, type, kW, rate, unit, manual/live toggle, save. Editable plant parameters.
- KPI figures, each opening its calculation. Ranked losses with amount, one-line summary, action, passport rule, calculation (formula, inputs, source), and "try in What-if". Check against the reference sheet (ours vs sheet 5, deviation). Maintenance hours. Stage load with the bottleneck. Other industries from the file (metal shop, flour mill). Print report.
- What-if: seven sliders, two switches, reset; profit with delta, margin, unit cost, break-even, good output, capacity warning; now-vs-scenario comparison. Best plan (two inputs, top three, apply). Second press question.
- Live: simulate, reset, webhook address and emulator command; alarm with ₸ per hour, its formula, the action, threshold sources; per-metric value with threshold state and sparkline; maintenance from the sensor; message counters. Connect a device: paste one JSON message, proposed mapping, edit, save profile, send sample. Profiles list. Security statements. Integration ladder.
- Advisor: morning message; ask box with example questions; answer with the "numbers verified n of n" result, the engine calls used, and the rejected text when a check fails; the "check numbers" box.

## Text that comes from the server
In your worktree the server still returns Russian strings (loss titles, summaries, alarm messages, error messages, KPI labels). I am translating all of them to English in the main checkout right now; you only render them. Text that comes from the plant's own files stays in its original language and is data: company name, journal notes, passport quotes. Present quotes as quotes. Stages will carry an English `name` and, when translated, the file's wording in `name_original`: show `name_original` as a tooltip if present. Keep passing every dynamic string through `esc()`.

## How to verify
```
uv sync
PORT=8030 QAZTWIN_NO_BROWSER=1 QAZTWIN_DATA=$(mktemp -d) uv run qaztwin &
```
Headless Chromium and Playwright are already installed:
`EXE=~/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell PW=~/.npm/_npx/d6c95a2c1e52845a BASE=http://localhost:8030 node scripts/ui_smoke.cjs`
The script must be launched with `chromium.launch({executablePath: process.env.EXE})` as it is now. Look at the screenshots yourself with the Read tool at 1360 and at 1024 px wide, and fix what you see: overflow, wrapped numbers, misaligned columns, crowded areas. In the smoke test assert on numbers and DOM state, not on server wording, because that wording is changing under you. Run `node --check qaztwin/static/app.js`. Stop your server when done.

## Time box and hand-back
Run `date +%H:%M` now. You must hand back by 17:50 local time; check the clock as you go, and at 17:40 stop adding and make what exists coherent. Order of work: (1) structure, navigation and English copy on every screen with all features working; (2) visual polish; (3) the line animation restyle; (4) smoke test and screenshots. Commit your work on your worktree's branch (`git add -A && git commit`); do not push and do not touch the main checkout. Final report, under 300 words: the design decisions you made and why, files changed, smoke test result, the screenshot files, and anything unfinished or that I should check after merging with the translated backend.
```

## Report handed back (verbatim)

Redesign is done and committed on `worktree-agent-a8377073f6f932122` (3 commits, head `4eafc8d`), not pushed. Smoke test passes 18 of 18 with no page errors, `node --check` is clean, pytest is 34 passed, and the server on 8030 is stopped. Handed back at 17:18.

**Design decisions**
- **Navigation:** five plain text links (Plant, Losses, What-if, Live, Advisor) with hash routes; Losses is the default.
- **Losses:** the headline `1 013 791 ₸` comes first, then the line, then four figures, then ranked loss cards beside the reference check, maintenance and stage load tables.
- **The line:** a compact strip on Losses, What-if and Live only. Blocks ride a belt under the stages so the scenario pace is visible; each losing stage has a ₸ label and drip; an alarmed stage gets a red border and the word "Alarm", with no shake or pulse.
- **Calculation:** one "How this was calculated" block (formula, inputs, source) is used for KPI dialogs, loss cards, the What-if result and the alarm, where it is open by default.
- **Visual language:** white background, hairlines, one blue accent, state colour always beside a word, no glyph icons. Cards only for losses, plans and the alarm.
- **Plant:** the chain builder is full width so every control fits at 1024 px.
- **Empty state:** a new company is `ready: true` with zero losses, so Losses shows a "No files yet" note with upload and demo buttons.

**Files changed**
- `qaztwin/static/index.html`, `style.css`, `app.js`
- `scripts/ui_smoke.cjs` (asserts numbers and DOM state; checks no horizontal overflow at 1024 and 390 px; optional `EXTRA=<dir>` saves those screenshots)
- `docs/screens/`: `losses.png`, `receipt.png`, `whatif.png`, `alarm.png`, `advisor.png`, `chain.png`

**Check after merging**
- The three example questions and the default number-check text are now English; the offline advisor must match English wording.
- Rate-unit options switch to `m²/h` etc. only if `twin.product.unit` has no Cyrillic.
- `name_original` tooltips are wired but untested, since the field does not exist yet.
- KPI `compare`/`extra` strings still use Russian number format (`76,5 %`) until the backend changes.
- The new-stage default name is now "New stage" and the default profile name "Shop gateway".
- `docs/claude-code-log.md` was not updated, as it is outside my files.
