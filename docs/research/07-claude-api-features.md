# Claude API features for our agents

- Round: 2
- Model: `claude-haiku-5-5`
- Tool calls: WebFetch × 10, Bash × 5
- Duration: 63 s
- Started: 2026-12-02T10:50:01.112Z

## Prompt given to the agent

```text
We are building a Python (FastAPI) app on the Claude API (anthropic Python SDK) during a hackathon. Please research the CURRENT official Anthropic documentation and answer precisely, with code-level details and doc URLs:

1. Current model IDs and which to use: we plan claude-sonnet-5-5 for an advisor agent + PDF extraction and claude-haiku-5-5 for cheap column mapping. Confirm IDs, relative pricing, context windows.
2. Native PDF input (document content blocks, base64): limits (pages, size), does it handle scanned PDFs, best practice.
3. Structured outputs / strict tool schemas: how to force JSON matching a schema (tool_choice forced tool, or output format feature) in the current SDK.
4. Tool use agent loop: recommended pattern (the SDK Tool Runner `client.beta.messages.tool_runner` if it exists), max iterations, parallel tool calls.
5. Citations feature: can it be used to make the model cite tool results / documents? Compatibility with structured outputs.
6. The "Advisor tool" (beta) mentioned in the Claude Console: what it is, how to call it, whether it is useful for an "advisor agent" that consults a stronger model.
7. Prompt caching basics to keep costs low for repeated system prompts.
8. Anything new in 2026 that would impress judges looking for "uses what the current model does well" (e.g., extended thinking, memory, code execution tool, files API).

Return a concise, practical report (max 900 words) with minimal code snippets and doc URLs.
```

## Report handed back (verbatim)

Research report: Claude API for the FastAPI hackathon app (checked against platform.claude.com docs, 2026-12-02)

1. Model IDs and pricing
- Both IDs are valid: `claude-sonnet-5-5` and `claude-haiku-5-5`. Both are dateless aliases to pinned snapshots.
- Sonnet 5.5: $2 / $10 per MTok (input/output). Haiku 5.5: "from" $0.10 / $0.50 per MTok. Opus 5.5: $4 / $20. Fable 5.2: $8 / $40.
- All current models: 1M-token context window, 128K max output.
- Batch API is 50% off. Cache reads cost 0.05x base on Sonnet 5.5 and 0.1x on Haiku 5.5.
- Sources: https://platform.claude.com/docs/en/models/overview, https://platform.claude.com/docs/en/about-claude/pricing, https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions

2. Native PDF input
- Send a `document` block with `source: {type: "base64", media_type: "application/pdf", data: ...}`. URL and Files API (`file_id`) sources also exist.
- Limits: 128 MB request on the first-party API, including all other content in the request. Up to 600 pages on current models (the 100-page cap applies only to contexts under 1M).
- Scanned PDFs work. Each page is rendered as an image and its extracted text is sent alongside it, so there is no separate OCR step. Cost is about 1,500-3,000 text tokens per page plus at most 1,568 image tokens per page.
- Best practice: use the Files API for reused or large files, split very dense documents, and convert .xlsx/.docx to PDF or text first (they are not accepted as document blocks).
- Sources: https://platform.claude.com/docs/en/build-with-claude/pdf-support

3. Structured output
- Recommended: `client.messages.parse(model=..., max_tokens=..., messages=..., output_format=PydanticModel)`. The response is in `response.parsed_output`. On the wire this becomes `output_config={"format": {"type": "json_schema", "schema": ...}}`.
- Raw form: `client.messages.create(..., output_config={"format": {"type": "json_schema", "schema": {...}}})`, then parse the text block.
- Schema rules: `additionalProperties: false` is required on objects. No `minimum`/`maximum`/`minLength`/`maxLength`. No `oneOf`, no recursive schemas.
- Caveat for the plan: forced `tool_choice` of type `tool` or `any` is rejected on Sonnet 5.5 and Opus 5.5 (and Fable). Use `output_config.format` for extraction, not a forced tool.
- Sources: https://platform.claude.com/docs/en/build-with-claude/structured-outputs

4. Tool use loop
- Tool Runner exists, but it is beta: `client.beta.messages.tool_runner(model=..., max_tokens=..., tools=[...], messages=[...], max_iterations=10)`. Decorate functions with `@beta_tool` (type hints plus docstring generate the schema). `stream=True` is supported.
- The docs say to use the manual loop for human-in-the-loop approval, custom logging, or conditional execution. The runner does allow state changes inside the loop body.
- Set `max_iterations` explicitly. I did not confirm a default value.
- Parallel tool use is on by default. Run the calls concurrently (`asyncio.gather`) if you like. Return every `tool_result` in one user message, with the result blocks before any text. Errors use `is_error: true`. Disable with `tool_choice={"type": "auto", "disable_parallel_tool_use": True}`.
- Strict tool use: set `"strict": true` on a tool to guarantee its `input` matches the schema. Same schema limits as structured output.
- Sources: https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner, https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use, https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use

5. Citations
- Set `"citations": {"enabled": true}` on a `document` block (plain text, PDF, or custom content). Results come back as citation objects: PDF citations give 1-indexed page ranges, text gives 0-indexed character ranges.
- Citations are incompatible with structured outputs. Enabling citations on a document and also sending `output_config.format` returns a 400. Workaround: ask for one `field: value (source)` line per field and parse the lines in code.
- Works with prompt caching.
- Source: https://platform.claude.com/docs/en/build-with-claude/citations

6. Advisor tool (beta)
- It pairs a cheaper executor model with a stronger advisor. The executor calls an `advisor` tool mid-generation; the advisor runs server-side on the full transcript and returns advice. Most tokens are billed at the executor's rate.
- Header: `anthropic-beta: advisor-tool-2026-03-01` (Python: `betas=[...]` on `client.beta.messages.create`).
- Tool definition: `{"type": "advisor_20260301", "name": "advisor", "model": "claude-opus-5-5"}`. Optional `max_uses`, `max_tokens` (min 1024), and `caching`.
- The advisor must be at least as capable as the executor. Sonnet 5 or Haiku 5.5 executors can use Opus 5.5 as advisor.
- Not suited to single-turn extraction. Useful for long agentic runs. For a hackathon, calling Opus 5.5 directly is simpler unless you need the cost split.
- Sources: https://platform.claude.com/docs/en/agents-and-tools/tool-use/advisor-tool

7. Prompt caching
- Add `"cache_control": {"type": "ephemeral"}` to a static system block, and optionally `"ttl": "1h"`. Use automatic caching by placing it at the top level of the request.
- Minimum cacheable length: 512 tokens on Sonnet 5.5 and Haiku 5.5. Shorter prompts are silently uncached.
- Write cost: 1.25x base for 5-minute TTL, 2x for 1-hour. Read cost: 0.1x (0.05x on Sonnet 5.5).
- Up to 4 explicit breakpoints per request.
- Verify with `usage.cache_creation_input_tokens` and `usage.cache_read_input_tokens`.
- Source: https://platform.claude.com/docs/en/build-with-claude/prompt-caching

8. Features that show off the current models
- Adaptive thinking with the `effort` parameter. Manual `budget_tokens` thinking is not accepted on the newer models. Default effort is `high` on Sonnet 5.5 and `medium` on Haiku 5.5. Docs: https://platform.claude.com/docs/en/build-with-claude/thinking and https://platform.claude.com/docs/en/build-with-claude/effort
- Files API for uploading PDFs once and reusing them: https://platform.claude.com/docs/en/build-with-claude/files
- Citations with source highlighting in the UI: see item 5.
- Advisor tool (item 6) makes a good demo of routing between models.
- Code execution tool and memory tool are listed in the docs index but I did not read their pages in detail: https://platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool and https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool

Caveats: some pages were truncated during fetch, so the default `max_iterations` and the full advisor compatibility matrix are unconfirmed. Re-check https://platform.claude.com/docs/en/about-claude/models/overview before the demo, since the model lineup changes quickly. Use /feedback in Claude Code if a doc is wrong.
