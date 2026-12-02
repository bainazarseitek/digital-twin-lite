# How we used Claude Code (running log)

- **Research + case breakdown:** Claude read all 3 case PDFs and the whole data pack, re-derived the sheet 5 reference
  losses by hand (730 750 / 203 465 / 79 576 ₸) and found that the vibropress (485 h) is already past the
  passport's 480 h diagnostic point. Output: `docs/brief.html`.
- **Environment:** project `CLAUDE.md` with hard rules (LLM never computes numbers, units, reference values),
  a PostToolUse hook that runs pytest after every edit, two subagents (`reference-auditor`, `ui-tester`),
  a `/verify-twin` skill and Playwright MCP for browser testing.
- **Reference-driven engine:** the sheet 5 answer key went in as `tests/test_reference.py` before the engine existed.
  Claude wrote `qaztwin/engine.py` to pass it (losses, OEE, bottleneck, engine hours, what-if). The hook caught two
  mistakes on the first run: the package was not importable by pytest (fixed with `pythonpath`), and Claude's own
  CSV test encoded the sheet as cp1251, which cannot hold the ₸ sign (fixed: UTF-8 with BOM, as Excel exports).
- **Independent audit:** a separate analyst subagent recomputed every KPI from raw cells; its numbers (OEE 80.5 % / 76.5 %,
  press utilisation 83.3 %, electricity 1 666 905 ₸) became assertions in the test.
- **Research as a team of agents:** 22 subagents in 4 rounds (310 tool calls, 276 web requests). Prompts and verbatim reports are in
  `docs/research/`, exported by `scripts/export_research.py`. What the findings changed is in `docs/research/README.md`.
- **Re-read and plan (16:30):** before building the interface the lead session re-read all 22 reports in full and
  wrote `docs/build-plan.md`: what the research changes, the four-step product, scope, timeline, risks.
  Verdict: keep the idea, sell trust (receipts, self-check, number guard) instead of more charts.
- **Server and API tests (16:40):** `qaztwin/app.py` and `tests/test_app.py` were written together. The hook
  failed on the first run: the test expected the optimiser to evaluate at least 20 plans, the engine returned 16.
  The "180 plans" figure in the plan and in the UI copy came from a research agent's sketch and was wrong for the
  real search space (24 combinations, 16 feasible). Fixed: the engine now reports `considered` and `evaluated`,
  the page prints both, the plan no longer says 180.
- **Claude layer (16:45):** before writing `qaztwin/ai.py` Claude Code loaded its `claude-api` skill and checked the
  current API rules: no forced `tool_choice` and no `temperature` on Sonnet 5.5, structured output through
  `output_config.format`, handle the `refusal` stop reason. The advisor is a manual tool loop over engine functions
  with a number guard; everything falls back to deterministic text without a key.
- **Browser run (16:50):** a headless Chromium script (`scripts/ui_smoke.cjs`) walks the jury scenario in 13 steps
  and saves screenshots. Reading the screenshots exposed three defects that tests could not: the chain table
  overflowed its card, two loss labels were drawn on top of each other, and the alarm text used decimal points
  instead of commas. All fixed; 13 of 13 steps pass.
- **Independent audit (16:55):** the `reference-auditor` subagent re-derived 24 figures from raw cells and the
  passport PDFs without reading the engine, then compared them with the running app over HTTP: no discrepancy.
  It also listed wording that was right but could mislead. Fixed two: the optimiser note now says its baseline is
  a forecast with defects staying at 7 %, and an advice line that paraphrased the chamber passport now quotes the
  passport rule. Two more went into the README limits (indirect costs are derived from the plan; availability comes
  from the engine-hour counter).
- **What was not verified:** the Claude path of the advisor, passport reading and field mapping needs an API key,
  which was not present on the build machine at the time of these entries; the deterministic path is tested.
- **Security review (17:00):** a general-purpose subagent reviewed every route and parser for XSS, path traversal,
  denial of service, cross-site requests, prompt injection and secrets, and confirmed each finding by running it.
  It found no XSS, traversal or secret leak, and eleven real issues, five of them high: cross-site and
  DNS-rebinding access to the local API, a formula `=9**9**9` evaluated by `eval`, quadratic regexes on long digit
  runs, a 1.4 KB xlsx declaring 6.5 M cells, and `NaN` values that broke `/api/live`. Fixed: Host and Origin
  checks, an AST-based arithmetic parser instead of `eval`, bounded patterns and text, `reset_dimensions` plus row
  and column caps, finite-number checks, body streaming with a size cap, device and id limits, timestamp
  validation, `hmac.compare_digest` for the token, built-in profiles protected, and only verified passport values
  allowed to set alarm limits. One finding was not acted on by Claude: it flagged broad `uv run *` and
  `curl localhost*` allow rules in `.claude/settings.json`; changing permissions is left to the team.
- **English interface (17:05):** the team asked for an English, simpler, less "generated-looking" UI. The lead
  translated every server-side string (losses, formulas, alarms, errors, advisor text, Claude prompts, offline
  question routing now understands English) while a separate UI agent redesigned the page in its own git worktree,
  so the two did not edit the same files.
- **Beyond the brief (17:10–17:30):** the team asked to think outside the case: research every company in the
  landscape, a local VLM on plant video, messy Excel, Higgsfield, suppliers and an onboarding agent. Six agents ran
  in parallel ([23–28](research/INDEX.md)). Two of them experimented on this Mac instead of only reading: one ran
  the already-downloaded `qwen3.5:9b` on frames from a test video (vision works, about 4 s per frame; Ollama's
  structured output returns HTTP 501 on this install, so JSON is requested in the prompt and validated in code);
  the other built a messy-Excel prototype and measured it (44 of 44 shifts recovered, 8 findings, no false alarms on
  the clean sheet). The lead turned three findings into features in about 20 minutes each: `checks.py` (Verno's
  cross-document checks and Cognite's "silent misses" warning), `messy.py` (the prototype, translated and wired in
  only as a fallback so the known sheets keep their exact parsers) and `scene.py` (the plant photo as the twin,
  model optional, a person confirms). The team's ideas are written down in [agents.md](agents.md); the per-company
  detail is in [the landscape](digital-twin-market-landscape.md).
- **A correction from the merged result:** the new cross-check found a real data issue in the official data pack:
  electricity is exactly 560 kWh in all 44 shifts while output varies, which real meters do not produce.
- **Code quality (17:22):** ruff added with a written rationale for each ignored rule (FastAPI's `Body()` defaults
  are its idiom), one genuine bug class fixed (a closure over a loop variable in the recovery code), GitHub Actions
  for lint and tests, and `scripts/verify.sh` for lint, tests and the browser walk in one command.
- **Budget:** with about $40 of API credit left, the team asked for Opus for any further agents; the last research
  agent, already running on Sonnet, was left to finish rather than restarted.
- **CI caught what the Mac could not (17:31):** the first GitHub Actions runs failed on Python 3.14 while all tests
  passed locally on 3.13. `csv.Sniffer` on 3.14 gives up on an Excel-style export with `;` and decimal commas and
  falls back to `,`, so the parameters sheet became one column. Real plants export exactly such files. Fixed with a
  deterministic delimiter detector, a test for `;`, `,` and tab, and a CI matrix over Python 3.11, 3.13 and 3.14.


## Round 6 (17:35–18:10): "this is just a report website"

The team pushed back: the jury should see the plant, not tables. In 35 minutes Claude added:

- the 3D floor (three.js copied into the repo so the security policy stays at "self only");
- 13 industries with starting chains and machine models;
- five generated demo plants;
- predictive maintenance trained on generated run-to-failure data;
- the plain-language command box;
- daily trends with deltas;
- the Advisor as a conversation.

What went wrong and was caught:

- **Forecast of 0 h on every machine.** Wear was not scaled to each machine's own service cycle. Found in a
  screenshot, not by a test.
- **An edit applied to the wrong company.** The active company is one setting on the server, shared by every
  window. Chain edits now carry the company id and are refused with 409 if it changed.
- **The engine assumed m² everywhere.** The plants that count pieces broke utilisation. The unit now follows
  the main machine.
- **The Advisor re-rendered on every live alarm.** That wiped what the user was typing. The browser walk-through
  timed out on it. Only the greeting updates now.
- **Two older tests went stale.** One counted companies, one expected Losses to be the first screen. Both were
  updated to the new behaviour, not deleted.

## Round 7 (18:15–18:30): an end-to-end test as a new user

[`scripts/e2e_user.cjs`](../scripts/e2e_user.cjs) does what a new user would. It registers a plant and uploads the
Excel and both PDFs. It uploads a photo and then a video of the shop, and changes the plant by typing. It runs the
live stream, uploads a messy file and a wrong file, tries a bad connector link, talks to the Advisor, and opens
every demo plant. Its first runs found three bugs that the unit tests and the older walk-through had missed:

- **Stale floor after an upload.** The trends and maintenance forecast on the floor stayed from before the upload.
  The floor now refetches when the plant's data changes.
- **Live data shared across companies.** Sensor readings, and a running simulation, carried over from one company
  to the next, so the new plant's stream never started. Switching or creating a company now resets the stream.
  Pinned by a test.
- **Phone layout overflow.** The redesigned Losses screen overflowed on a 390 px phone.

The trend forecast's first version drew a straight line through the last 7 days. It turned a one-off jump in
defects (2 % → 7 %) into "12.7 % in five days". The line now uses the last 5 days, the plateau, and states its
method and error.
