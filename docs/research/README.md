# How we researched the problem with Claude Code

Before writing product code we used Claude Code as a research team. The main session (the "lead") wrote a brief
for each question, started the agents in parallel, read their reports, cross-checked the numbers and turned the
findings into decisions. This folder is the full record: the exact prompt each agent got and the report it
handed back, unedited.

- **22 research agents** in 4 rounds (see [INDEX.md](INDEX.md) for models, tool calls and duration).
- **215 web searches and page fetches**, about 24 500 words of findings.
- Agents ran on `claude-sonnet-5-5` (search-heavy work), one on `claude-opus-5-5` (design reasoning), the lead on
  `claude-opus-5-5` and then `claude-fable-5-2`.
- The files are produced by [`scripts/export_research.py`](../../scripts/export_research.py), which reads the
  agents' transcripts and copies the prompt and the final report verbatim.

## The four rounds

| Round | Question we could not answer yet | Agents |
|---|---|---|
| 1 | Is the case worth choosing, and what would a judge punish? | [01](01-global-market.md) market · [02](02-kazakhstan-sme-context.md) Kazakhstan · [03](03-llm-math-hybrid-patterns.md) hybrid LLM+maths · [04](04-judge-critique.md) skeptical judge |
| 2 | What exactly should we build, and how does it look in good products? | [05](05-competitor-ux-teardown.md) UX teardown · [06](06-domain-concrete-metal-flour.md) domain · [07](07-claude-api-features.md) Claude API · [08](08-data-pack-insights.md) data analyst · [09](09-differentiation-ideas.md) differentiation · [10](10-digital-twin-concepts.md) twin theory · [11](11-winning-hackathons.md) hackathons · [12](12-iot-1c-business-model.md) IoT and business model |
| 3 | What do $100k twins and the newest startups do that we can rebuild cheaply? | [13](13-enterprise-twins-feature-map.md) enterprise · [14](14-ai-native-startups.md) startups · [15](15-research-papers.md) papers · [16](16-sme-user-research.md) users · [17](17-generative-visuals-motion.md) generative visuals · [18](18-lite-versions-of-enterprise-features.md) lite versions · [19](19-why-twins-fail.md) why twins fail · [20](20-open-source-building-blocks.md) open source |
| 4 | Who pays, how many of them are there, will they use it? | [21](21-market-size-willingness-to-pay.md) market size and willingness to pay · [22](22-plant-equipment-integration-security.md) equipment, integration and security |

## How the prompts were written

Every brief has the same five parts, because a subagent starts with no context:

1. **Role and stakes**: who the agent is and what decision its answer feeds.
2. **Product context** in three sentences, including the constraints (no sensors, jury runs locally, hours left).
3. **Method**: a minimum number of searches, "open the pages", and **"report only what you read; mark anything unverified"**.
4. **Deliverable**: numbered questions, a table shape and a word limit, so 8 reports can be compared.
5. **Boundary**: "do not write or modify any files"; research agents never touched the code.

Round 1 prompts were short and the agents answered from few searches. In rounds 2–3 we added the minimum search
count and the verification rule; the reports then came back with their own caveats ("vendor-reported",
"search summary only", "unverified"), which we kept.

## What the research changed in the product

| Finding | Source | Decision |
|---|---|---|
| Competitors start with sensors and $15–50k/year and stop at an OEE percentage | 01, 05, 13 | Start from files the plant already has; show losses in tenge |
| Nobody found builds a plant model from documents; papers report 86 % valid LLM-built models with *silent* failures | 14, 15 | Claude drafts the model, a person confirms it, and results are reconciled against the plant's own totals |
| Sonnet 5.5 rejects a forced tool call; citations cannot be combined with structured output | 07 | Extraction uses `output_config.format`; passport quotes are verified in code against the PDF text |
| Unconstrained tool parameters were hallucinated 43 % of the time in one study, 0 % when typed | 15 | Advisor tools take node ids as enums from the twin |
| Formula cells in the log have no cached values; the jury may upload sheets as CSV | 04, 08, 20 | Importer recomputes from raw columns; CSV test with `;` separators and comma decimals |
| The night-zone hour of shift 2 is ignored by the answer key | 04, 08 | Keep the reference formula as the headline; do not "improve" past the key |
| 480 h diagnostic already missed; 500 h reached on the next working day | 08 | Maintenance card shows "diagnostic overdue by 5 h, 1.9 shifts to service" |
| Six-figure value is mostly predictive maintenance, which needs sensors; simulation, bottleneck, capex and scheduling run on logs | 13, 18 | Add bottleneck + "should we buy a machine?" + a one-click plan optimiser |
| Owners live in messengers and have five minutes; dashboards go unopened | 16, 19 | One "morning message" in tenge with one action |
| Generated video cannot be bound to plant data | 17 | The twin is animated by our own renderer from a validated scene; Claude chooses the structure |
| Day/night tariffs are not offered to businesses in every city | 02 | Tariffs are editable; night shift is a scenario |
| "Twin" overclaims for manual data | 10, 19 | README says: Lite = digital model, Pro = digital shadow |
| About 23 000 manufacturers in Kazakhstan, 22 200 of them small; adoption follows tools tied to money; the riskiest assumption is that owners trust numbers from their own Excel and keep uploading | 21 | Receipts on every number; the metric to track is week-4 re-upload; price hypothesis 15–45 k ₸/month |

## How we checked the agents

- **Two independent derivations of every plant number.** The lead computed the three reference losses by hand
  from the data pack; a separate analyst agent ([08](08-data-pack-insights.md)) recomputed everything from raw
  cells. Both match sheet 5 exactly. The analyst's extra KPIs (OEE 80.5 % and 76.5 %, press utilisation 83.3 %,
  electricity 1 666 905 ₸) became assertions in [`tests/test_reference.py`](../../tests/test_reference.py).
- **Disagreements are recorded, not hidden.** Agent 18 assumes the curing chamber holds 800 m² per cycle and
  concludes the chamber is the bottleneck; the data pack does not state a batch size, so the engine treats the
  press as the bottleneck and offers the chamber limit as a user input.
- **Unverified claims stay labelled.** Domain ranges in 06 come from model knowledge with no sources, so they
  are used only as editable defaults. Prices in 12 are estimates. Vendor results in 13 are marketing-grade.
- **Things the agents got wrong or could not do**: round 1 agents ran too few searches; several could not open
  vendor help centres; the lead's own candidate list for the startup scan contained companies that could not be
  verified or were older than assumed, and the agent dropped them and said so.

The same record in one page for people: [`docs/track-explained.html`](../track-explained.html).
