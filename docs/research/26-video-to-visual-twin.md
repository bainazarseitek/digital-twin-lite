# Phone video to a visual twin with a local VLM (tested on this Mac)

- Round: 5
- Model: `claude-opus-5-5`
- Tool calls: Bash × 15, Read × 4, WebSearch × 2, ToolSearch × 1, WebFetch × 1
- Duration: 185 s
- Started: 2026-12-02T12:12:12.492Z

## Prompt given to the agent

```text
You are a technical researcher for a hackathon team. Decide, with evidence, how a plant owner's phone video of the shop floor can become a better visual twin of the plant within today's build (about 75 minutes of coding left, deadline 19:30 local, now about 17:15). Do not write or modify any files in the repository. You may run read-only commands and small experiments in /private/tmp/claude-501/vlm/ (create it).

The product: QazTwin Lite, a FastAPI + plain-JS web app (repo at <repo>) that models a small plant's line from Excel and PDFs. Today the "twin" is a 2D canvas: stage boxes on a belt, moving blocks, a red stage on alarm. The team wants visuals that look like their real plant, not a generic diagram, and asked about running a local VLM such as Qwen on a video of the plant and then generating a design or video "like Higgsfield".

The machine: Apple M4 Pro, 24 GB RAM, macOS, ffmpeg installed, Ollama installed (server not running; start it with `ollama serve` in the background if you need it and stop it after) with the model `qwen3.5:9b` already downloaded (7.1 GB). No Anthropic API key is set in the app's environment.

Answer these, testing on the machine where you can:
1. Is `qwen3.5:9b` in Ollama vision-capable? Check `ollama show qwen3.5:9b` (capabilities) and, if it has vision, run it on a test image (make one with ffmpeg, e.g. a frame from a generated test video, or any image on disk that is not personal; do not open the user's photos or documents). Measure time per image. If it is not vision-capable, name the smallest vision models in the Ollama library (Qwen2.5-VL 3B/7B, Qwen3-VL, Gemma 3, Llama 3.2 Vision, Moondream, MiniCPM-V) with download size, and say whether downloading one is realistic in the time left (do not download anything larger than 6 GB; if you download, report the size and time).
2. Pipeline design: video → ffmpeg keyframes (1 per 2–3 s) → VLM per frame with a strict JSON prompt (which machines are visible, type from a fixed list, rough left-to-right order, counts, visible state: running, idle, smoke, operator present, safety issues) → merge across frames → a "scene JSON" (stages, order, positions) that a fixed renderer draws. Write the exact prompt and JSON schema you would use, and show one real output if you could run a model.
3. Visual options, ranked by wow-per-minute and honesty: (a) the real video frame as the background with live status overlays drawn on top of each detected machine (bounding boxes from the VLM, or the user clicks to place them); (b) isometric 2.5D SVG/canvas generated from the scene JSON; (c) Three.js boxes; (d) Gaussian splat or 3D reconstruction from the phone video (Polycam, Luma, World Labs Marble, nerfstudio or gsplat locally: what is realistic on this Mac); (e) generated video (Higgsfield, Kling, Veo, Runway) for the pitch video only. For each: time to build, local or cloud, cost, risk, and whether the result stays bound to real data.
4. Check whether Higgsfield has a public API today and what it costs; same for one alternative. Mark unverified claims.
5. Recommendation: the one option to build in 60 minutes that gives the most visible improvement, with a step list, plus how it degrades if no model is available on the jury's machine (the jury runs the app on their own computer, so any local model must be optional and the default must work without it).

Report under 900 words, with the commands you ran and their timings. Stop any server you started.
```

## Report handed back (verbatim)

## Summary
`qwen3.5:9b` can read images. On this Mac it finds a machine and draws a usable box around it in about 4 s per frame. Ollama's schema-enforced JSON is broken on this install, so the JSON has to be asked for in the prompt and checked in code. My pick for the 60 minutes is **option (a): a real photo of the plant as the background, with live status drawn on top of each machine.** The VLM only suggests where the boxes go; the user can drag them; nothing breaks if no model is present. I wrote nothing to the repo, and the server I started is stopped.

## 1. Can the model see? Yes, with one catch
- `ollama show qwen3.5:9b` lists completion, **vision**, tools and thinking. It is 9.7B, nvfp4, served by the MLX runner, Ollama 0.40.6.
- **The catch:** passing a schema in `format` (or `format:"json"`) fails with `{"error":"structured output is unavailable"}` (HTTP 501). The log says `xgrammar library not found at /opt/homebrew/Cellar/ollama/0.40.6/libexec/lib/ollama/mlx_metal_v3/libollama_xgrammar.dylib`. So: embed the JSON shape in the prompt, then cut from the first `{` to the last `}`, parse and validate in Python. All 5 of 5 replies parsed this way.
- **Test input:** two CC-BY factory photos from Wikimedia Commons (a gantry cutter and a hopper/feeder). I turned them into a 12 s panning video with ffmpeg (1.25 s), then pulled frames with `ffmpeg -vf "fps=1/2.5,scale=768:-2"` (0.05 s, 5 frames).

| Test | Time |
|---|---|
| One-sentence description of a frame, model warm | 2.4 s |
| Strict-JSON scan, model warm (795 prompt tokens in 2.6 s, about 67 tokens out in 1.2 s) | 3.8–4.4 s per frame |
| Strict-JSON scan, cold load | 6.5 s (2.8 s of that is loading) |

A 60 s video at one frame per 2.5 s is about 24 frames, roughly 1.5 minutes.

- **Box quality:** I drew the boxes onto the frames and checked them. On the cutter frame the box is tight and correct. On the hopper frame it is loose (it includes empty space) and the conveyor was missed. So boxes are fine as a first guess, not as ground truth; the user needs to be able to drag them.
- **Labels:** it called the cutter `generic`, although my prompt maps cutting machines to `press`. The type labels need confirming in the UI.
- No download was needed.

## 2. Pipeline, prompt and real output
Steps: ffmpeg keyframes → `scripts/scan.py` → merge across frames → scene JSON.
- The kinds match `NODE_KINDS` in `qaztwin/app.py` plus `conveyor`: storage, mixer, press, steam, packaging, conveyor, generic.
- The prompt asks for, per machine: `kind`, a 2–5 word `label`, `bbox` [x1,y1,x2,y2] on a 0–1000 scale, `state` (running only if there is visible evidence) and `confidence`. Per frame it asks for `operators_visible`, `smoke_or_steam`, `safety_issues` (only things actually visible), and `camera_direction`. Machines are ordered left to right. It ends with "Return ONLY one JSON object" and a template of the shape.
- The full prompt and schema are in `/private/tmp/claude-501/vlm/scripts/scan.py`.

Real output for frame 1:
```
{"machines":[{"kind":"generic","label":"cutting machine head","bbox":[253,76,691,718],"state":"idle","confidence":0.99}],"operators_visible":0,"smoke_or_steam":false,"safety_issues":[],"camera_direction":"static"}
```
On frame 2 the same machine's box sits at x1=120, which follows the camera pan.

**Merge across frames:** group detections by kind and label, keep the frame with the highest confidence for each machine, and order machines by frame index, then by x1. That gives `{stages:[{kind,label,order,frame,bbox}]}`. Then map each detected stage to an existing twin node by kind. The VLM never produces a ₸, kWh or OEE figure, so rule 1 holds.

## 3. Visual options, ranked by wow per minute and honesty
1. **(a) Real frame with live overlays.** About 45–60 min, local, free, low risk. It stays bound to real data: each box is tied to a node id and coloured from live status and losses. This is what makes it look like their own plant.
2. **(b) Isometric 2.5D drawing from the scene JSON.** About 60–90 min, local, free, medium risk. Looks tidy, but generic again.
3. **(c) Three.js boxes.** About 60+ min, needs a CDN or a vendored library, medium risk. Little extra realism.
4. **(d) Gaussian splat or 3D reconstruction.** No COLMAP, brush, OpenSplat or nerfstudio is installed. Local capture, pose solving and training would take well over 30 min even when it works. Polycam and Luma are cloud apps (unverified today). Data binding would be manual. Not realistic for today.
5. **(e) Generated video.** Cloud and paid. Use it for the pitch video only and label it as an illustration, since it is not bound to real data.

## 4. Generated-video APIs
- **Higgsfield:** a self-serve public API. Prepaid US-dollar balance, no subscription, failed requests not charged, Python/TypeScript SDK, REST, asynchronous jobs. Starting rates on its own post (higgsfield.ai/blog/higgsfield-api, dated 2026-09-16): Kling 2.5 $0.042/s, Kling 2.6 $0.07/s, Kling 3.0 $0.112/s, Seedance 2.5 $0.0738/s, DoP $0.125 per generation. A third-party guide says there are list prices and lower launch prices (unverified); the pricing page itself was not opened.
- **Kling directly:** only third-party figures, about $0.07–0.14/s, e.g. 3.0 at 720p $0.075/s (unverified). A 5 s clip costs about $0.25–0.70 either way.

## 5. What to build in 60 minutes: option (a)
1. Add an upload that takes a photo or video. The server pulls one frame with ffmpeg, or the browser grabs a frame from a `<video>` element if ffmpeg is missing.
2. Store `scene.json` per company: `{image, stages:[{node_id, bbox, source:"vlm"|"manual"}]}`.
3. **Default path:** the user clicks each node chip, then clicks or drags on the photo to place it. This works without any model.
4. **Optional path:** if `localhost:11434` responds and a vision model is installed, call `scan.py`. Its boxes come back with a «предложено ИИ (локально)» badge and must be confirmed.
5. In the canvas, draw the photo first, then for each placed node a status-coloured rounded box: green for normal, amber for deviation, pulsing red on alarm. Add a name tag, the live value, and a loss pill carrying its `source`. Draw flow arrows between boxes in node order.
6. Keep the current belt diagram as a toggle («Схема» / «Фото цеха»).
7. Ship a sample photo and scene with the data pack so the jury sees it working immediately.

**On the jury's machine:** no Ollama means manual placement only. No ffmpeg means the browser grabs the frame. No photo means the existing belt diagram. Nothing is required to run.

## Commands run
`ollama serve` (background, stopped at the end); `ollama show` and `ollama list`; two Wikimedia downloads; ffmpeg to build the video (1.25 s) and extract frames (0.05 s); curl tests that found the 501; `python3 -I scan.py` on 5 frames (about 4 s each); a cold-load run (6.5 s); ffmpeg drawbox to check boxes; two web searches and one page fetch.

Files are in `/private/tmp/claude-501/vlm/`:
- `scripts/scan.py`
- `frames/`
- `overlay_001.jpg`
- `overlay_005.jpg`
- `ollama.log`
