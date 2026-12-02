# Open-source building blocks

- Round: 3
- Model: `claude-sonnet-5-5`
- Tool calls: WebFetch × 23, WebSearch × 14, ToolSearch × 1
- Duration: 229 s
- Started: 2026-12-02T11:10:04.080Z

## Prompt given to the agent

```text
You are a pragmatic full-stack engineer advising a hackathon team with about two hours of build time. Product: a locally run web app (Python 3.11+, FastAPI, uv for dependencies, plain HTML/JS frontend with no build step, Anthropic Python SDK) that acts as a lite digital twin of a small factory: imports Excel/CSV shift logs and PDF equipment passports, draws an editable production chain, computes losses and OEE deterministically, offers a What-If simulator, receives IoT telemetry by HTTP webhook and raises alarms, and has an AI advisor. A jury will clone the repo and run it from the README with one command; internet access is likely but not guaranteed.

Find the open-source building blocks that give the most capability per minute of integration. Run at least 10 web searches, check current versions, licences and whether a single-file browser build exists on a CDN (cdnjs, jsDelivr, unpkg). Cover:
1. Discrete-event simulation and optimisation in Python: SimPy, salabim, Ciw, OR-Tools, PuLP, scipy.optimize — which is simplest for a 4-stage line with a batch curing chamber and a tariff-aware schedule; minimal code sketch (under 25 lines) for SimPy modelling press → batch chamber → packaging.
2. Process/flow diagrams in the browser with no build step: Cytoscape.js, Drawflow, LiteGraph, JointJS, Mermaid, D3 + d3-sankey, ELK, React Flow via ESM CDN, or hand-written SVG. Which supports drag-to-reorder and add/remove nodes fastest.
3. Charts with no build step: Apache ECharts, Chart.js, uPlot, Plotly — best for live-updating telemetry lines, a Pareto chart, a tornado/sensitivity chart and a break-even chart.
4. Live updates from FastAPI: Server-Sent Events vs WebSocket vs polling; the simplest robust pattern and a minimal code sketch.
5. PDF text extraction fallback when no API key is present: pypdf vs pdfplumber vs PyMuPDF (licence!), and OCR options (tesseract via pytesseract, RapidOCR) with install burden on macOS, Linux and Windows.
6. Excel/CSV robustness: openpyxl formula cells without cached values, pandas vs pure openpyxl, encoding detection, python-calamine.
7. Lightweight persistence for a "company account": JSON file vs SQLite; a pattern that needs zero setup.
8. Small things that make a jury's run smoother: a `uv run` entry point, auto-opening the browser, a health endpoint, port-in-use handling, a bundled demo dataset, vendoring JS libraries into the repo to work offline.
9. Anything open source that already implements a "lite digital twin" or OEE dashboard we could learn from (GitHub repos with stars and licence) — for ideas only, since all code must be written during the hackathon.

Output: a decision table (need → pick → why → integration minutes → CDN or pip line), the two code sketches, and a short list of traps (max 900 words) plus Sources. Do not write or modify any files.
```

## Report handed back (verbatim)

## Decision table (versions checked 2026-12-02 on PyPI JSON / jsDelivr API unless marked "unverified")

| Need | Pick | Why | Integration min | Pip / CDN line |
|---|---|---|---|---|
| DES | **SimPy 4.1.2** (MIT, uploaded May 2026) | Generator style fits press -> batch chamber -> packaging. Store and Resource cover queues and blocking. Salabim 26.0.9 (MIT) adds animation you don't need. Ciw 3.2.7 is queueing-network only, has no batching, and its licence field is empty. | 20 | `uv add simpy` |
| Tariff-aware schedule / optimisation | **Plain Python enumeration over chamber start times** (24-96 candidates, each scored with the SimPy run or a closed-form cost). If you need a real solver, **scipy.optimize.milp** (HiGHS, scipy is already pulled in by other deps). | A 4-stage line with one batch step has a tiny search space. OR-Tools 9.15.6755 (Apache-2.0, large wheel) is overkill. PuLP is MIT, but PyPI metadata for 4.3.1 says `requires_python >=3.12`, which would break 3.11. | 15 | `uv add scipy` |
| Flow diagram | **Drawflow 0.0.60** (MIT, 6.2k stars) if you want free-form nodes. **HTML cards plus SortableJS** (unverified version) if the chain is linear. | Drawflow gives drag nodes, add/remove, connect ports and `export()` JSON out of the box, with a plain script tag. It has had no push since Oct 2024. For a strictly linear chain, a flex row of cards with SortableJS drag-to-reorder is the fastest to build and the least fragile. Cytoscape 3.35.0 (MIT) is good for rendering but editing needs plugins such as edgehandles 4.0.1. JointJS is heavier, and its commercial tier is JointJS+. | Drawflow 30, cards 20 | `<script src="https://cdn.jsdelivr.net/npm/drawflow@0.0.60/dist/drawflow.min.js">` plus the matching `.css`. Vendor both. |
| Charts | **Apache ECharts 6.1.0** (Apache-2.0) | One library covers all four charts. Live line: `setOption` or `appendData`. Pareto: bar plus cumulative-% line on a second axis. Tornado: horizontal stacked bars around a centre axis. Break-even: two lines plus `markPoint`/`markLine`. Dark mode and tooltips are built in. Chart.js 4.6.2 (MIT) is lighter, but Pareto and tornado need more manual work. uPlot 1.6.32 (MIT) is fastest for telemetry but has no bar charts. Plotly (`plotly.js-dist-min` 4.3.1, MIT) is very large. | 30 | `https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js`. cdnjs also has 6.1.0. Vendor it. |
| Live updates | **SSE** | One-way server-to-browser push is all telemetry and alarms need. `EventSource` reconnects automatically and needs no client library. WebSocket gains nothing here. Polling is the fallback. | 10 | FastAPI 0.165.0 (MIT, Python >=3.11). Native `fastapi.sse.EventSourceResponse` exists since 0.135. |
| PDF text | **pypdf 7.2.0** (BSD-3). Add **pdfplumber 0.11.11** (MIT) only if you need tables. | **Avoid PyMuPDF** (AGPL-3.0 or commercial Artifex licence), because the repo would have to be AGPL. pypdf is pure Python with no native install. | 10 | `uv add pypdf` |
| OCR | **Skip by default.** With an API key, send scanned pages to Claude as PDF or images. Optional extra: **rapidocr 3.10.0** (Apache-2.0). | RapidOCR installs with pip only (onnxruntime, models bundled), on all three OSes. pytesseract needs a separate binary: `brew install tesseract` on macOS, `apt install tesseract-ocr` on Linux, and the UB Mannheim installer plus PATH or `tesseract_cmd` on Windows. | 0 by default, 25 for RapidOCR | `uv add --optional ocr rapidocr onnxruntime` |
| Excel / CSV | **openpyxl 3.1.5** (MIT) with pandas for tabular reads. Skip calamine unless you meet .xls or .xlsb. | python-calamine 0.10.0 (MIT) is fast, but it also reads cached values only. Test the pack's .xlsx with `data_only=True` and again with `False`. If a formula cell has no cached value, show a clear warning. Try CSV encodings `utf-8-sig`, then `cp1251`, then `cp1252`. Use `sep=None, engine="python"` or `csv.Sniffer` for delimiters. | 25 | `uv add openpyxl pandas` |
| Persistence | **SQLite (stdlib)**: one `kv(account, key, json)` table, plus a `telemetry` table. | It needs zero setup, writes are atomic, and it survives concurrent webhook and UI writes. A JSON file is acceptable only if you write it atomically with a lock. | 15 | stdlib |
| Jury run | `[project.scripts] twin = "app.main:run"`, so the README command is `uv run twin`. | See traps and the checklist below. | 20 | n/a |

Smoother-run checklist:
- Add a `/health` endpoint.
- Loop over ports 8000-8010 with `socket.bind` and take the first free one.
- Call `threading.Timer(1, webbrowser.open, [url]).start()` to open the browser.
- Auto-load the demo dataset on first start, behind a "Load demo" button.
- Vendor all JS and CSS into `static/vendor/`, with no runtime CDN references.
- Commit `uv.lock`.
- If `ANTHROPIC_API_KEY` is missing, fall back to a deterministic template advisor.

## Sketch 1: SimPy press -> batch chamber -> packaging

```python
import simpy, random
def press(env, q, n):
    for i in range(n):
        yield env.timeout(random.expovariate(1/2))      # press cycle ~2 min
        yield q.put(i)
def chamber(env, q, out, batch=6, cure=30):
    while True:
        items = []
        for _ in range(batch):                          # wait for a full batch
            items.append((yield q.get()))
        yield env.timeout(cure)                         # curing time
        for x in items:
            yield out.put(x)
def pack(env, out, done):
    while True:
        yield out.get()
        yield env.timeout(1)                            # 1 min per unit
        done.append(env.now)
env = simpy.Environment(); done = []
q, out = simpy.Store(env, capacity=20), simpy.Store(env)
for p in (press(env, q, 400), chamber(env, q, out), pack(env, out, done)):
    env.process(p)
env.run(until=480); print(len(done), "units in 8 h")
```

The bounded `q` blocks the press when the chamber is full, so blocking losses appear. To make it tariff-aware, make `chamber` wait until `env.now % 1440` falls in a cheap-tariff window, and enumerate the start offsets. Use `random.seed()` for a reproducible demo.

## Sketch 2: SSE broadcast (portable, plain `StreamingResponse`)

```python
import asyncio, json
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
app, subs = FastAPI(), set()
@app.post("/api/telemetry")                              # IoT webhook
async def ingest(p: dict):
    # ...evaluate alarm rules, persist...
    for q in list(subs): q.put_nowait({"type": "telemetry", **p})
    return {"ok": True}
@app.get("/api/stream")
async def stream(req: Request):
    q = asyncio.Queue(maxsize=100); subs.add(q)
    async def gen():
        try:
            while not await req.is_disconnected():
                try: m = await asyncio.wait_for(q.get(), 15)
                except asyncio.TimeoutError: yield ": keepalive\n\n"; continue
                yield f"data: {json.dumps(m)}\n\n"
        finally: subs.discard(q)
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
```

Client: `new EventSource('/api/stream').onmessage = e => handle(JSON.parse(e.data))`.

## Traps

1. **First run needs the internet for `uv sync`.** Offline, the install fails no matter how well you vendor JS. Commit `uv.lock`, keep deps few, and say in the README that the first run needs a network.
2. **Never point at a CDN at runtime.** Vendor ECharts, Drawflow and any others, and pin the versions.
3. **Dependency licence and size.** Avoid PyMuPDF (AGPL). OR-Tools is large for little gain. PuLP 4.3.1 declares Python >=3.12, which would break the Python 3.11+ target. rapidocr and onnxruntime wheels lag new Python releases. I could not confirm this from the PyPI metadata.
4. **openpyxl returns `None` for formula cells with no cached value.** This happens when files were written by a script and never opened in Excel. Detect it and warn, or recompute the few formulas you depend on in your own deterministic engine. Do not trust cached values for the reference losses.
5. **Do not use `async def` with blocking work** (pypdf, pandas, an Anthropic sync call, SimPy runs) in handlers. Use plain `def` handlers, which run in a threadpool, or `asyncio.to_thread`.
6. **SSE:** browsers allow about 6 connections per host over HTTP/1.1. Open one shared `EventSource` per page, not one per widget. Send a keepalive comment. Do not run `--reload` in the jury entry point.
7. **Drawflow is stale** (last push Oct 2024, version 0.0.60). Wrap it behind your own JSON chain model, so the engine reads your model and not Drawflow's internal state. Then you can swap to cards if it misbehaves.
8. **CSV from Kazakhstan or Russia** is often `cp1251` with `;` delimiters and comma decimals. Test those.
9. **Port in use:** `uvicorn.run` raises on bind, so pre-check the port. Open the browser only after `/health` answers.
10. **The SDK needs a key.** Wrap Anthropic calls in try/except with a timeout, and fall back to a template advisor. A jury without a key must still see a working advisor panel.
11. **Keep the SimPy run bounded.** The simulation horizon times the event count can freeze the UI. Cap What-If runs at about 1-2 s and seed them.

## Prior art (ideas only; do not copy code)

- RFTwin by WayneChou-bot: 16 stars, MIT, browser digital twin with a Python simulation engine and What-If scenarios. Closest to our product.
- Makeph/line-twin: 2 stars, MIT, bottleneck analysis for serial lines with constraint-fix ROI.
- KeremAKDOGAN81/TMMT-Assembly-Monitor: 0 stars, MIT, live OEE/SPC dashboard with Andon alerts.
- point85/OEE-Operations: 15 stars, MIT, active Nov 2026, OEE data entry and web UI.
- Spruik/Libre (Grafana, Influx, Postgres OEE and MES): GitHub API returned 404 for that path. Its stars and licence are unverified, and the Libre fork link was found only via search.
- All of these are small. Treat them as UX references only, not as proven designs.

Gaps: I did not verify the minified file sizes, SortableJS and Mermaid/LiteGraph/ELK versions, or the JointJS licence terms.

## Sources
- [SimPy on PyPI](https://pypi.org/pypi/simpy/json)
- [FastAPI on PyPI](https://pypi.org/pypi/fastapi/json)
- [FastAPI SSE reference](https://fastapi.tiangolo.com/reference/sse/)
- [FastAPI SSE tutorial](https://fastapi.tiangolo.com/tutorial/server-sent-events/)
- [PyMuPDF on PyPI](https://pypi.org/pypi/pymupdf/json)
- [pypdf on PyPI](https://pypi.org/pypi/pypdf/json)
- [pdfplumber on PyPI](https://pypi.org/pypi/pdfplumber/json)
- [Python PDF library comparison (2026)](https://www.nutrient.io/blog/best-python-pdf-libraries/)
- [rapidocr on PyPI](https://pypi.org/pypi/rapidocr/json)
- [How to install Tesseract OCR on Windows, macOS and Linux](https://hashnode.com/posts/how-to-install-tesseract-ocr-on-windows-macos-and-linux/6821b3026ec0ab55ad3403b6)
- [python-calamine on PyPI](https://pypi.org/pypi/python-calamine/json)
- [openpyxl on PyPI](https://pypi.org/pypi/openpyxl/json)
- [OR-Tools on PyPI](https://pypi.org/pypi/ortools/json)
- [PuLP on PyPI](https://pypi.org/pypi/pulp/json)
- [salabim on PyPI](https://pypi.org/pypi/salabim/json)
- [Ciw on PyPI](https://pypi.org/pypi/ciw/json)
- [jsDelivr: cytoscape](https://data.jsdelivr.com/v1/packages/npm/cytoscape)
- [jsDelivr: echarts](https://data.jsdelivr.com/v1/packages/npm/echarts)
- [jsDelivr: chart.js](https://data.jsdelivr.com/v1/packages/npm/chart.js)
- [jsDelivr: uplot](https://data.jsdelivr.com/v1/packages/npm/uplot)
- [jsDelivr: drawflow](https://data.jsdelivr.com/v1/packages/npm/drawflow)
- [jsDelivr: plotly.js-dist-min](https://data.jsdelivr.com/v1/packages/npm/plotly.js-dist-min)
- [cdnjs: echarts](https://cdnjs.com/libraries/echarts)
- [cytoscape-edgehandles on jsDelivr](https://www.jsdelivr.com/package/npm/cytoscape-edgehandles)
- [Drawflow on GitHub](https://github.com/jerosoler/Drawflow)
- [OEE-Operations on GitHub](https://github.com/point85/OEE-Operations)
- [GitHub search: digital-twin + oee](https://api.github.com/search/repositories?q=topic:digital-twin+topic:oee&sort=stars)
- [GitHub search: factory digital twin simulation python fastapi](https://api.github.com/search/repositories?q=factory+digital+twin+simulation+python+fastapi&sort=stars)
- [Libre on GitHub](https://github.com/dennis018/Libre)
- [uvicorn port-in-use guide](https://www.technetexperts.com/uvicorn-address-already-in-use-port-8000/)
