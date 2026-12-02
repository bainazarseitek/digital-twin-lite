# Security review of routes and parsers

- Round: 6
- Model: `claude-fable-5-2`
- Tool calls: Bash × 11, Read × 8
- Duration: 393 s
- Started: 2026-12-02T11:54:43.144Z

## Prompt given to the agent

```text
Do a focused security review of a small local web app and report findings. Do not edit any files and do not start or stop servers.

Repo: <repo>
What it is: "QazTwin Lite", a FastAPI app (Python 3.11+) that a factory owner or a hackathon jury runs locally with `uv run qaztwin`. It imports Excel/CSV/PDF files, computes plant losses, and accepts IoT telemetry on POST /webhook. It binds to 127.0.0.1 by default (QAZTWIN_HOST can expose it). There is no login by design (single-user local tool); do not report "no authentication" as a finding by itself, but do report what an attacker could do if the host is exposed, in one line.

Files to read fully:
- qaztwin/app.py (routes, upload handling, persistence to data/runtime/<id>.json, webhook, device profiles)
- qaztwin/ai.py (Claude calls, tool loop, number guard; API key from env)
- qaztwin/live.py, qaztwin/passports.py, qaztwin/importer.py (parsers for untrusted input)
- qaztwin/static/app.js and index.html (UI built with innerHTML; all file-derived text is supposed to pass through esc())
- .gitignore, .env.example is off limits (do not read .env or .env.*), .claude/settings.json

Look specifically for:
1. XSS: any place in app.js where server/file/telemetry-derived strings reach innerHTML, an attribute, or a `style`/`data-*` attribute without esc(); note that node ids, company ids, profile keys, sheet names, passport quotes, telemetry timestamps and device field names are attacker-controlled. Check option/select values and the `data-tip` tooltips too.
2. Path traversal or file overwrite through company ids, uploaded file names, or the persistence code.
3. Denial of service from untrusted input: huge uploads, zip bombs in xlsx, pathological PDFs, catastrophic regex backtracking in passports.py / ai.py / importer.py, unbounded growth of in-memory state (profiles, nodes, alarms, companies), unbounded threads.
4. The webhook: can a web page open in the same browser send forged telemetry to localhost (CSRF-style), and what is the impact? Is the optional token compared safely?
5. Prompt injection: text from uploaded files or telemetry that reaches a Claude prompt in ai.py; can it cause anything beyond a wrong sentence, given that tools are read-only and numbers are checked?
6. Secrets: is the API key ever logged, returned by an endpoint, or written to disk?
7. Anything in the formula evaluation in importer.py (parse_reference evaluates arithmetic-only formulas) that could execute code.

Report format, under 450 words: a table of findings sorted by severity (high/medium/low) with file:line, what an attacker does, the impact, and a concrete minimal fix. Only report issues you confirmed by reading the code path end to end; put anything you only suspect in a separate short "unconfirmed" list. If a category is clean, say so in one line.
```

## Report handed back (verbatim)

Line numbers are for the current tree (it changed twice during the review). Each row was confirmed by reading the path and by an in-process run against a temp data dir; no server was started and no repo file was touched.

| Sev | Where | Attack | Impact | Fix |
|---|---|---|---|---|
| High | app.py:255, 325, 496 | Any web page in the same browser POSTs multipart to `/api/import` or text/plain to `/webhook` (both 200 with a foreign Origin). Host is unchecked, so DNS rebinding reaches the whole API | Plant data replaced; alarms forged or suppressed; `motohours_total: 1` made maintenance read "ok, 499 h left"; all DoS rows reachable remotely | `TrustedHostMiddleware` (localhost, 127.0.0.1); reject non-GET with foreign `Origin` |
| High | importer.py:358 | Cell `=9**9**9` passes the regex | `=9**9**7` took 1.5 s, each level far longer; holds GIL and `store.lock`, app freezes. No code execution: charset blocks names | Reject `**`; catch `ArithmeticError`/`SyntaxError` |
| High | importer.py:168-184; passports.py:19, 26 | Long digit run in a node note or passport line | Quadratic regex: 16 000 digits took 1.9 s and 6.9 s; 1 MB runs for hours | Cap note and passport text length; bound quantifiers |
| High | importer.py:66 | 1.4 KB xlsx declaring `A1:XFD400` | 6.5 M cells, 52 MB; `XFD1048576` scales to ~137 GB | `ws.reset_dimensions()`; cap rows and columns |
| High | importer.py:52; live.py:65 | CSV cell `nan`, or webhook `NaN` | `/api/state` or `/api/live` return 500; the CSV case persists, UI stays dead after restart | `math.isfinite` in `_num`, `normalize`, profile scale (app.py:614) |
| Medium | app.py:500, 328; live.py:124 | Huge body; many files; unique `node_id`s | Body read before the 64 KB check; 20 MB cap applies after spooling; 300 posts made `/api/live` 54 MB, polled every second | Check `Content-Length`; limit files; cap id length and unknown nodes |
| Medium | app.py:618 | Profile named `qaztwin`, scale 0.001 | Replaces the built-in profile: 95 °C reported "ok" | Refuse built-in keys; clamp scale |
| Medium | live.py:68 → ai.py:221, 296 | Free-text webhook `timestamp` | Reaches `get_live` output and its numbers pass the guard (9 999 999 accepted). Text only: tools read-only, output escaped | Validate timestamp; whitelist numeric fields only |
| Low | app.py:474 | Bodyless cross-site POST `/api/advice` | Up to 8 paid Claude turns per call | Origin check; rate limit |
| Low | passports.py:78, 98; ai.py:372 | Scan without text layer | Unverified values become alarm thresholds, labelled "цитаты сверены кодом" | Apply only `verified is True` |
| Low | app.py:498 | `!=` token compare | Timing leak; token off by default | `hmac.compare_digest` |
| Low | .claude/settings.json | `uv run *`, `curl -s http://localhost*` (matches `localhost.evil.com`) | Unprompted code execution, `.env` exfiltration despite deny rules | Narrow patterns |

**Clean**
- **XSS:** every file or telemetry string passes `esc()`, `nb()` or `textContent`; unescaped interpolations are server-typed numbers or constants. Node ids and profile keys are server-generated, and the CSP now blocks inline script.
- **Path traversal:** ids come from `_slug` (`[a-z0-9-]`); uploads are never written to disk.
- **Secrets:** the key is read from env only, never returned, logged or saved; nothing in git history.

**Exposed host:** anyone on the network can read all plant figures, overwrite data, forge telemetry, spend the Anthropic key and freeze the process.

**Unconfirmed**
- pypdf 7.2 on hostile PDFs (decompression bombs, deep page trees).
- Chrome's local-network prompt may block the cross-site calls; other browsers likely do not.
- Races: `profiles` and twin nodes are mutated outside `store.lock`.
- A hand-edited `data/runtime/*.json` `id` is not validated on load.
