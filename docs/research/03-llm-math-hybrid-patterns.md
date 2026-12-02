# Technical patterns: LLM + deterministic maths

- Round: 1
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 2, ToolSearch × 1
- Duration: 31 s
- Started: 2026-12-02T10:43:26.647Z

## Prompt given to the agent

```text
Research task for a hackathon team (Python FastAPI backend, Claude API) building a "lite digital twin" for factories. The brief requires HYBRID logic: deterministic code computes unit cost, kWh per unit, OEE, engine hours (no LLM hallucination), while the LLM extracts parameters from PDFs/Excel, detects anomalies, and writes management recommendations. Also a What-If simulator and a webhook that receives IoT telemetry JSON and detects threshold alarms.

Research best practices (use web search, prefer 2025–2026 sources, Anthropic docs where relevant) and give concrete, implementable recommendations on:
1. Grounding LLM recommendations in tool outputs: tool use / function calling agent loops, structured outputs, citing tool results, techniques to verify that every number in generated text came from a tool (number-guard / fact-check patterns).
2. Extracting structured data from equipment passports (PDF, possibly scanned) with an LLM: native PDF input, JSON schemas, confidence scores, verbatim source quotes.
3. Mapping arbitrary Excel/CSV column layouts to a canonical schema with an LLM, with human confirmation.
4. Correct OEE definition (availability × performance × quality) and how to compute it from shift logs without sensors; typical OEE benchmarks.
5. What-If / sensitivity simulation UX for unit economics (break-even, margin) and lightweight anomaly detection on streaming telemetry (thresholds + simple rate-of-change).

Return a concise report (max 700 words) with bullet recommendations and a Sources list of URLs. Do not write code files.
```

## Report handed back (verbatim)

Note: I ran only two web searches (Anthropic citations/PDF/structured outputs, and OEE benchmarks). Items 3 and 5, and the number-guard design, come from established practice and my own knowledge, not from searches. Treat those as engineering judgment, not cited findings.

**1. Grounding recommendations in tool outputs**
- Run an agent loop in which the LLM can only call read-only deterministic tools: get_unit_cost, get_kwh_per_unit, get_oee, get_engine_hours, run_whatif, list_alarms. Each tool returns JSON with a stable `fact_id` per number, for example `{"fact_id":"oee.line3.2026-11","value":0.62,"unit":"ratio"}`. Cap the loop at about 6 turns.
- Make the final answer a structured object, not prose. For example: `recommendations[{title, action, rationale, evidence:[fact_id], estimated_impact_fact_id}]`. Numbers in text are written as placeholders such as `{{oee.line3.2026-11}}`. Server code renders the placeholders from the tool results, so the LLM never types a digit.
- Add a number-guard as a fallback. Use a regex to extract every numeric token from the generated text, normalising commas, percent signs and units. Match each token to the set of tool-result values within rounding tolerance (relative 0.5% or the displayed precision). If any token is unmatched, retry once with the offending numbers listed. If it still fails, strip the sentence or flag it "unverified" in the UI. Allow-list harmless numbers such as years, list indices and the "3" in "top 3".
- Prefer forced `tool_choice` or schema-constrained output for the final step. Anthropic's Citations feature can attach source references. A third-party report says citation markup can appear inside tool-call arguments, so validate those arguments server-side rather than trusting them.
- Keep the decision logic deterministic. The LLM should rank and explain, and should not compute. Set temperature to 0 for extraction and low for prose. Log the tool-call trace so you can show it in the demo as an audit trail.

**2. Extracting equipment passports from PDFs**
- Send the PDF natively as a `document` content block. Claude reads text and page images, which covers scans without a separate OCR step. Fall back to rendering pages as images only if the file is too large.
- Use a JSON schema (Anthropic structured outputs, or a single forced tool whose `input_schema` is the schema). Per field, return `{value, unit, confidence 0-1, source_quote, page}`. Allow `null` plus `not_found` instead of guessing. Instruct the model to quote verbatim and to report units exactly as printed.
- Verify in code. Check that `source_quote` is a substring of the PDF text layer (use pypdf or pdfplumber, with fuzzy matching for scans). Check that the value is plausible, for example power in kW within a sane range. Convert units in code. Send anything below a confidence threshold, or with a failed quote check, to a review queue.
- Structured output tends to suppress citations unless you ask for them inside the format, so request the quote field explicitly in the schema.

**3. Mapping Excel/CSV columns to a canonical schema** *(my judgment, no search)*
- Send the LLM only the sheet name, headers and about 5 sample rows. Do not send the full file. Ask for `{source_col -> canonical_field, confidence, reason, unit_guess}`, and for a transform where needed (date format, decimal comma, kWh versus MWh). Use a forced-tool schema with an enum of canonical fields plus `ignore`.
- Show a mapping table in the UI with a dropdown per column, the sample values and a confidence badge. Require the user to confirm before import. Cache the confirmed mapping per file signature (the hash of the header row).
- Apply the mapping with pandas in code. Validate dtypes, ranges and nulls, and report row-level errors. Never let the LLM rewrite the data itself.

**4. OEE**
- OEE = Availability × Performance × Quality.
  - Availability = run time / planned production time. Run time = planned time minus downtime stops.
  - Performance = (ideal cycle time × total count) / run time.
  - Quality = good count / total count.
- From shift logs without sensors, use these inputs: shift length, planned breaks, downtime minutes (logged by reason), total units produced, rejects, and the passport's rated or ideal rate. Then:
  - Planned time = shift length − planned breaks.
  - Run time = planned time − downtime.
  - Performance = total count / (run time × ideal rate). Cap it at 1.0 and flag any value above 1 as bad master data.
  - Quality = (total − rejects) / total.
- Guard against divide-by-zero. Keep the three factors and the combined OEE, and show the factor with the biggest loss. Sources vary on the ideal rate: nameplate rate versus best demonstrated rate. State which one you use.
- Benchmarks: world-class is about 85%, built from roughly A≥90%, P≥95% and Q≥99.9% (some sources use Q≈99%). The typical plant average is around 60%. The 85% figure is a heuristic for discrete manufacturing, and continuous-process plants often run lower. Three factors at 90% each give 72.9%.

**5. What-If and anomaly detection** *(my judgment, no search)*
- What-If UX:
  - Sliders for price, volume, energy tariff, scrap rate, OEE and labour, with a live recalculation through a deterministic `/simulate` endpoint (stateless, pure function).
  - Show a baseline versus scenario delta on unit cost, margin per unit and break-even volume. Break-even = fixed cost / (price − variable cost per unit).
  - Add a tornado chart of sensitivity (±10% on each driver, ranked by effect on margin) and a break-even chart.
  - Label scenarios clearly. Let the LLM narrate the results only through the grounding pipeline from section 1.
- Telemetry webhook:
  - Validate the payload with pydantic (device_id, ts, metrics) and make ingestion idempotent on (device_id, ts).
  - Use static min/max thresholds per metric from the passport.
  - Add rate-of-change: |Δvalue/Δt| over a threshold across a rolling window.
  - Add hysteresis, or require N consecutive breaches, to avoid flapping.
  - Add a rolling z-score or EWMA as an optional third check.
  - Deduplicate alarms with a cooldown. Keep the rolling window in memory (a deque per device). Return the alarm list in the webhook response and store it.
  - Handle late and out-of-order timestamps and missing data explicitly.

**Sources**
- https://platform.claude.com/docs/en/build-with-claude/citations.md
- https://docs.anthropic.com/en/docs/build-with-claude/citations
- https://pydantic.dev/docs/ai/core-concepts/citations/
- https://www.promptlayer.com/glossary/anthropic-pdf-support
- https://tractian.com/en/blog/world-class-oee
- https://resources.rework.com/libraries/process-management/overall-equipment-effectiveness
- https://www.haskell.com/wp-content/uploads/2020/10/Bela-Jacobsen-Are-You-Calculating-OEE-Accurately.pdf

Caveat: the search did not surface Anthropic's own structured-outputs or PDF-support pages. Check those pages and the current models page before relying on the specifics above.
