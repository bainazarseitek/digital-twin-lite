# Differentiation ideas, scored

- Round: 2
- Model: `claude-sonnet-5-5`
- Tool calls: Bash × 1
- Duration: 21 s
- Started: 2026-12-02T10:50:00.563Z

## Prompt given to the agent

```text
You are a product strategist helping a hackathon team win. Their case: "Digital Twin Lite" for SME plants in Kazakhstan (brief: <repo>/ТЗ_Digital_Twin_Lite_RU-KZ-EN.pdf, read with `pdftotext -layout`; their current plan: docs/research-summary.md and docs/brief.html in the same repo). Many teams will solve the same case with Claude or other LLMs; most will build "a dashboard + chatbot on Excel". Scoring: working solution 30, technical quality 20, use of Claude Code 20, value 15, demo video 15. ~2.5 hours of build time remain, 1–2 people with Claude Code.

Brainstorm 20 differentiating feature ideas, then score each on: impact on score (1–5), wow in a 2-min video (1–5), build cost in hours, risk. Consider ideas like: receipts/audit trail for every number; number-guard on AI text; "photo of a paper shift journal → digitized" via Claude vision; Telegram-style shift-master message; voice; onboarding timer proving "15 minutes"; ROI/payback card for the owner; one-page director plan; Kazakh/Russian toggle; benchmark percentile vs industry; "apply recommendation → What-If"; per-node Manual→Live switch with animation; predicted maintenance date from engine hours; anomaly explanation in plain language with ₸/hour; alarm sound/notification; scenario comparison; sensitivity tornado chart; export to Excel; grant/co-financing readiness report; multi-industry templates; self-check page that runs the reference test inside the UI for the jury. Add your own ideas too, especially ones that show off what modern Claude models do well (long documents, vision, agents with tools, reasoning).

Output: ranked top 10 with one-line rationale, the recommended "hero feature" for the video, and what to explicitly NOT do. Max 800 words. Do not modify files.
```

## Report handed back (verbatim)

**Context used:** docs/research-summary.md. The plan already has deterministic tools, a number guard, PDF citations, column-mapping confirmation, a 3-reference-loss check and a ₸ What-If. I did not re-read the PDF brief. So the differentiator should be "provable and zero-hardware", not "more features".

**20 ideas, scored (Impact / Wow / hours / risk)**
1. Receipts on every number (click ₸ figure -> formula, source rows, tariff): 5/4/3/low
2. Number-guard badge on AI text ("12/12 figures verified"; show a blocked hallucination): 4/4/1.5/low
3. Self-check page (reference test in-UI, green ticks vs sheet 5, ±5%): 5/3/1.5/low
4. Onboarding timer ("Excel -> live twin in 0:07", honest "15 min" claim): 4/5/1.5/low
5. Photo of paper shift journal -> digitized via Claude vision, with a confirm step: 4/5/3/med (use a pre-baked sample photo plus a fallback)
6. Apply recommendation -> What-If -> ₸/month and payback: 5/4/2.5/low
7. Owner ROI/payback card (hardware-free cost vs ₸ saved): 4/3/1/low
8. One-page director plan (PDF/print, RU): 4/3/2/low
9. RU/KZ toggle: 3/3/2/med (KZ quality; limit to UI labels and the AI summary)
10. Per-node Manual->Live switch animation (one node flips as emulator data arrives): 4/5/2/low
11. Anomaly in plain language with ₸/hour ("Press 3 is drawing 18% over baseline: ~4,200 ₸/h"): 5/5/1.5/low
12. Predicted maintenance date from engine hours: 3/3/1.5/low
13. Sensitivity tornado: 3/3/2/low
14. Scenario comparison (A vs B side by side): 3/3/2/low
15. Benchmark percentile: 2/2/2/high (the data is invented, which a jury will notice)
16. Excel export: 3/1/1/low
17. Grant/co-financing readiness report: 3/3/2.5/med
18. Voice input: 2/3/2/med
19. Telegram-style shift-master message: 3/4/2/low
20. Multi-industry templates: 2/2/3/med
Own ideas (not in your list):
21. "Ask the twin" agent that shows its tool calls live (a visible trace of deterministic tool calls -> structured answer): 4/4/2/low. This shows agents with tools.
22. Messy-data stress test: drop a dirty Excel with renamed columns and a unit mix-up, and Claude proposes the mapping and flags suspicious rows with reasoning: 4/5/2.5/med
23. Passport PDF -> thresholds with page and quote citations, and a highlight on the source: 4/4/3/med
24. Disagree-with-me mode: Claude challenges the user's own What-If assumption, e.g. "your tariff is stale": 2/3/1.5/med

**Ranked top 10**
1. **Anomaly -> plain-language ₸/hour alert (11).** It turns data into money in one sentence, so it sells value and the demo in one shot.
2. **Receipts on every number (1).** It answers the question every LLM-dashboard jury asks: "can I trust this?" Few teams will build it.
3. **Apply recommendation -> What-If -> payback (6).** It closes the loop from insight to action with ₸ attached.
4. **Number-guard badge (2).** It is cheap and visible, and it scores on technical quality. Show one intentionally caught hallucination.
5. **Self-check page (3).** The jury can verify correctness themselves, which supports "working solution" and technical quality.
6. **Onboarding timer + Manual->Live node switch (4+10).** Together they prove the "no hardware, 15 minutes" promise visually.
7. **Messy-data stress test / column mapping (22).** It shows off Claude's reasoning where other teams only do a clean-file demo.
8. **Photo of paper journal via vision (5).** It's a strong wow, and it fits Kazakhstan SMEs still on paper. Build only if the top 7 are done.
9. **Director one-pager + ROI card (7+8).** This is an artifact the owner can actually use, and it feeds the value score.
10. **Passport PDF with citations (23).** It shows long-document use and is already planned. Keep it minimal.

**Hero feature for the 2-min video:** an alarm story with receipts.
- 0:00–0:20: Upload the Excel and passport PDF. The timer runs and the twin appears.
- 0:20–0:50: Start the IoT emulator. One node flips Manual->Live and an alarm fires: "Compressor 2 is over threshold, losing ~X ₸/h".
- 0:50–1:20: Click the ₸ figure to open its receipt (formula, rows, tariff). The guard badge shows 100% verified. The 3 reference losses match sheet 5.
- 1:20–1:45: Click "apply recommendation", then the What-If shows the ₸/month saved and payback.
- 1:45–2:00: Show the director one-pager and the Claude Code log, with real corrections.

**Do NOT do**
- Generic chatbot over Excel, free-text LLM math, or any number the code did not compute.
- Benchmark percentiles on invented data.
- Multi-industry templates, voice, a real Telegram bot, or 3D/fancy visuals.
- Full KZ translation. Do UI labels plus the summary, and flag it as machine-translated.
- Auth, databases, or deployment beyond one command and a preloaded demo company.
- A new feature after the 1h45 mark. Spend the last 45 minutes on the reference check, the README, the video and the Claude Code log.
- Anything that needs an API key to run. Cache or pre-bake the AI outputs (vision, summary) so the jury's run works offline.

**Suggested build order (about 2.5h):** vertical slice and reference test (self-check) -> anomaly alert with ₸/h -> receipts + guard badge -> What-If apply + payback -> timer and Manual->Live -> one-pager -> vision journal only if time remains.
