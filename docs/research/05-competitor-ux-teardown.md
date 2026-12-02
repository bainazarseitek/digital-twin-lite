# UX teardown of competitor products

- Round: 2
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 6, WebFetch × 6, ToolSearch × 1
- Duration: 61 s
- Started: 2026-12-02T10:50:00.527Z

## Prompt given to the agent

```text
Context: a hackathon team is building "QazTwin Lite", a web portal (FastAPI + simple HTML/JS) that gives small Kazakh factories a "lite digital twin" from their Excel shift logs and PDF equipment passports (no sensors), shows losses in tenge, has a What-If simulator and a Pro mode receiving IoT telemetry.

Task: do a UX/product TEARDOWN of how the leading factory-visibility products actually look and work, so we can copy proven patterns. Use web search and read product pages, docs, help centers, demo videos descriptions, screenshots descriptions, G2/Capterra reviews. Products: Guidewheel, Evocon, MachineMetrics, Amper, Tulip, Procense, Azumuta, MaintainX, Sight Machine, Seeq or any OEE dashboard you find documented in detail.

For each, describe concretely: onboarding flow step by step (first 15 minutes), the main dashboard layout (what is top-left, which KPIs, which charts), how a machine/line is represented (tiles? diagram? colors?), how downtime/loss reasons are entered and shown, how alerts look, what an "AI insight/copilot" message looks like (quote examples if possible), mobile vs desktop.

Then synthesize: (a) the 7 UI patterns we must copy for a credible factory product, (b) 3 anti-patterns reviewers complain about, (c) a proposed screen list for our 5-screen app (Company/onboarding, Twin chain diagram, Losses & receipts, What-If, Live/Pro) with what goes on each.

Return max 800 words + a Sources list of URLs. Do not write files.
```

## Report handed back (verbatim)

CAVEAT: Web access was thin. Most vendor pages are marketing copy with no UI detail, and the MachineMetrics help center returned 403. I could not find or quote real AI-insight message text, onboarding click-paths, or screenshots for Guidewheel, Evocon, Amper, Azumuta, MaintainX, Sight Machine or Seeq. Items marked [fetched] come from pages I read. Items marked [inferred] are my general product knowledge or synthesis, not verified.

## Per-product findings

**MachineMetrics [fetched]**
- Shop-floor tile: the whole top section is coloured by machine status, replacing the old small status dot. The rest of the tile is coloured by progress against shift goal. Fault messages and downtime reasons are printed on the tile.
- Operator View is a tablet mounted on the machine. Content: job and workcenter name, status plus time in status, utilization graph, parts-vs-goal graph, downtime-by-category summary, OEE %, cycle times, and good/rejected counts.
- It also has a "performance ring": a dark segment for parts made, a light segment for parts remaining, and a white dot marking where the goal should be by now.
- Buttons: Display (TV mode, suppresses prompts), Reject Part (predefined reasons), Stop Job, Start Production.
- Downtime: the tablet prompts the operator when the machine stops, and the chosen reason is applied retroactively to the whole stop. Uncategorized stops can be fixed later from a log. Setup shows a count-up timer against expected setup time, and the overrun becomes "unplanned setup" in the Pareto.
- Downtime categories can trigger maintenance notifications.
- Unscheduled machine: grey tile reading "No Job Running".

**Guidewheel [fetched]**
- Onboarding: a clip-on sensor goes on the power cable, with no PLC needed. Install takes "as little as a day", then the vendor helps validate the data.
- Uptime View: each machine is running, idle or down, with stop duration and the reason entered.
- Scoreboards show runtime and OEE at machine and plant level.
- Operator Dashboard: "tag downtime events and request maintenance support in a few taps".
- Alerts: sent to the responsible people on their phones, with escalation rules. Fibrix Filtration reports being notified "within an hour and a half" of a line going down.
- Anomaly detection "flags unusual patterns". Pareto ranks the biggest downtime drivers.
- No sample alert or AI text was published.

**Evocon [fetched]**
- Positioning: plug-and-play, "takes only a few days", 30-day free trial.
- Views: Shift View and Factory Overview. Downtime labels shown include "Slow speed", "Breakdown", "Changeover" and "Production resumed".
- Advice from its knowledge base: keep reason lists simple and start from the most frequent breakdowns.
- Reviews (G2 4.7 from 10 reviews, Capterra 82 reviews): reports cannot be customized, no ERP/MES integration, alert configuration is inflexible, first setup is hard, and it can be expensive. Operators like the simple UI.

**Tulip [fetched]**
- Frontline Copilot offers document Q&A over PDFs: the answer is summarized with a reference page.
- It also offers "Chat with Tables" (ask about downtime or work-order patterns, then drill down) and manual troubleshooting in 20+ languages with links to manual pages.

**Amper [fetched]**
- Only 3 Capterra reviews. A reviewer liked the real-time view of running, setup and unexpectedly down, but said the interface and reporting need work.

**Not researched in depth:** MaintainX, Sight Machine, Seeq, Azumuta, Procense.

**Industry convention [inferred]:** green = running, yellow = idle or setup, red = down, grey = off.

## (a) 7 patterns to copy
1. **Status-coloured tiles.** The whole header of each machine or stage tile carries the status colour, with the status duration in text. Grey means no data. Colour is never the only cue, so add an icon or label.
2. **A fixed KPI strip at the top** with OEE, Availability, Performance, Quality and loss in KZT today. Each number shows a delta against the previous shift.
3. **Pareto of loss reasons**, ranked, with tenge on the axis instead of minutes.
4. **Goal-vs-actual ring or bar with a "should be here by now" marker**, as in MachineMetrics.
5. **Retroactive reason tagging.** The stop is detected first and the person picks a reason from 6–8 big buttons. A "needs reason" badge is shown for untagged stops.
6. **Short onboarding with a validation step** (Guidewheel's "validate the data"). Show a confidence or data-quality label on every import.
7. **A plain-sentence insight card with an evidence link.** Tulip's model is an answer plus a source page. Ours would pair a tenge figure with its source row, passport page or log line, for example "Press 2 changeover cost 412,000 KZT this week; see shift log rows 14–31".

## (b) 3 anti-patterns
1. Rigid reports that cannot be filtered, customized or shared (Evocon, Amper reviews).
2. Long or deep reason trees. Evocon's own guidance is to keep the list short.
3. Inflexible alert configuration, and decorative "AI" with no cited source [inferred]. Alerts need a threshold, a recipient and a snooze.

## (c) Proposed screens

**1. Company / onboarding (three steps, under 5 minutes)**
- Upload the Excel shift log and the PDF passports.
- Map columns, with a preview of the first 10 rows.
- Enter the tariff and price per tonne (KZT).
- Finish with a data-quality card and a "Build twin" button.
- A sample-data button loads AstanaBetonProm.

**2. Twin chain diagram**
- Left-to-right stage tiles, with arrows showing flow and the bottleneck stage highlighted.
- Each tile has a coloured header, OEE, throughput vs passport capacity, and tenge lost per day.
- Clicking a tile opens a drawer with its passport specs and its losses.

**3. Losses & receipts**
- A KPI strip with total KZT lost.
- A tenge Pareto by reason.
- A "receipt" table with one row per loss: formula, input rows and passport reference.
- A "needs reason" queue.
- An insight card.

**4. What-If**
- Sliders or inputs for changeover time, speed and downtime.
- A before/after bar for KZT per month.
- A delta badge.
- A "Save scenario" button.
- Assumptions are shown beside the result.

**5. Live / Pro**
- Status tiles fed by IoT telemetry, with a sparkline per machine and a "last seen" timestamp.
- An alarm banner with threshold, recipient and acknowledge actions.
- A Display/TV mode toggle.
- The layout is responsive, with tiles that stack on mobile.

## Sources
- https://www.machinemetrics.com/blog/new-shop-floor-dashboard-look
- https://machinemetrics.com/blog/adding-human-context-to-data-the-machinemetrics-operator-view
- https://machinemetrics.com/blog/how-to-respond-to-downtimes-faster-with-machinemetrics
- https://www.guidewheel.com/lp/downtime-tracking-software
- https://www.guidewheel.com/lp/alerts
- https://evocon.com
- https://evocon.com/kb/machine-breakdown-causes
- https://www.g2.com/products/Evocon/reviews
- https://www.capterra.com/p/187341/Evocon/reviews/
- https://www.capterra.ca/reviews/1013113/amper
- https://tulip.co/blog/frontline-copilot-update-spring-2024/
- https://tulip.co/press/tulip-showcases-new-ai-copilot-for-frontline-operations-with-microsoft-and-dmg-mori-at-emo-hannover-2023/
- https://library.tulip.co/apps/ai-unit-test---document-q-a
