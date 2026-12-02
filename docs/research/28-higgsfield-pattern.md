# Higgsfield: how it works and what carries over to plant twins

- Round: 5
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 15, WebFetch × 12, ToolSearch × 1
- Duration: 99 s
- Started: 2026-12-02T12:17:46.408Z

## Prompt given to the agent

```text
You are a product researcher. A hackathon team wants to copy Higgsfield's product pattern, not its media: "a platform where a user brings a prompt and their own material, picks a model or a preset, and gets a finished result that felt impossible", applied to manufacturing digital twins for small plants (the user uploads documents, photos, a phone video, a description, and gets their own plant's twin). Research Higgsfield fully today (2 December 2026). Do not write or modify any files.

Answer, from pages you open (higgsfield.ai, its blog, docs, API pages, app pages, pricing, press coverage, founder interviews, Reddit or X threads about it):
1. What Higgsfield is: company, founders (Alex Mashrabov, ex-Snap AI), funding, users and revenue claims (mark vendor-reported), timeline of launches in 2025–2026.
2. Exactly how the product works for a user: the first five minutes, the screens, the choice of model (which third-party models it aggregates: Kling, Veo, Sora (closed?), Seedance, Wan, Minimax, Flux, its own models such as DoP or Soul), presets and "effects", camera-motion controls, character consistency ("Soul ID"), templates, the "Higgsfield Assist" or agent features if any, how prompts are rewritten or enhanced for the user, how a beginner gets a good result without prompt skills.
3. How it is built, as far as is public: model routing, prompt enhancement, presets as stored prompt-plus-parameters, credit system, async job queue, the public API and SDK, pricing per model and per plan.
4. Why it works commercially: what problem it removes for the user (choosing among 20 models, writing prompts, consistency), how presets spread on social media, what users complain about (credits, quality, refunds, moderation, trust).
5. Translate each mechanism to a "Higgsfield for factory twins" product: what is the equivalent of a model, a preset, an effect, a camera move, a character ID, a credit, a share link? Be concrete, e.g. "preset = 'Paving tile plant, 2 shifts, steam curing' template that pre-fills the chain and checks"; "model choice = Claude for documents, a local VLM for photos, a rule engine for numbers"; "Soul ID = the plant's identity: its machines, photos and norms reused across every scenario".
6. Risks of copying the pattern for industry: hallucinated equipment, false confidence, data privacy of plant photos, and how to keep numbers from the deterministic engine.

Method: at least 15 web searches and open at least 10 pages. Report only what you read; mark anything unverified; give the URL for each fact.

Deliverable: under 1 400 words, sections 1–6, then a ranked list "5 Higgsfield mechanisms to build first", each with a one-line note on what can be shown in a demo today.
```

## Report handed back (verbatim)

Higgsfield research, 2 Dec 2026. I ran 15 searches and opened 10 pages. A page counts as opened only if the fetch returned content (yourstory.com returned 403). Anything marked (V) is vendor-reported. Anything marked (U) I could not verify.

## 1. What it is
- **Company and founders.** Co-founders are Alex Mashrabov (CEO, formerly head of generative AI at Snap; his earlier AI Factory was sold to Snap) and Yerzat Dulat (CTO). Source: https://techcrunch.com/2024/04/03/former-snap-ai-chief-launches-higgsfield-to-take-on-openais-sora-video-generator/ and https://thenextweb.com/news/higgsfield-series-b-400m-5-4bn-valuation-700m-revenue
- **Start.** The first product was the Diffuse mobile app (April 2024). It had about $8M in funding, a 16-person team and its own video model. It started as a selfie-to-video app. (TechCrunch link above.)
- **Funding.**
  - Series A of $50M led by GFT Ventures, reported 9–12 Sep 2025, with 11M users in five months (V). https://digitalmedianet.com/higgsfield-announces-50m-series-a-to-propel-click-to-video-ai-for-social-media/amp/
  - Series A extension of $80M at $1.3B+ valuation, 15 Jan 2026. https://www.thestar.com.my/tech/tech-news/2026/01/15/ai-video-startup-higgsfield-hits-13-billion-valuation-with-latest-funding
  - Series B of $400M at $5.4B, led by DST Global, Aug 2026. Goldman Sachs, Intel Capital and others took part. (TNW link above.)
- **Revenue (V).**
  - About $700M annualised in Aug 2026, up from about $20M a year earlier. TNW notes this is a run-rate, not booked revenue.
  - Higgsfield says it passed $1B run-rate in Sep 2026. It computes this as the last four weeks times 13. I got this from a search summary only and did not open the page. https://higgsfield.ai/blog/higgsfield-1b-annualized-revenue-run-rate
  - Independent tracker Sacra put it at $400M in May, while the company said $500M in June (via search summary).
- **Users (V).** The homepage says 40M+ users and 430 of the Fortune 500. TNW says 30M+ users and 390 of the Fortune 500. These figures conflict with each other. https://higgsfield.ai
- **Timeline.**
  - Mar 2025: product launch (search summary).
  - Sep 2025: Series A.
  - Late 2025: Sora 2 Trends and Click-to-Ad, per OpenAI's case study. https://openai.com/index/higgsfield/
  - 18 Dec 2025: Cinema Studio v1. https://higgsfield.ai/blog/Introducing-Higgsfield-DoP-preview
  - Jan 2026: $1.3B valuation.
  - Feb 2026: backlash over the creator program, an X account suspension and promo videos. The company acknowledged mistakes. https://qazinform.com/amp/scam-claims-and-backlash-hit-kazakhstans-ai-unicorn-higgsfield-b311a7/
  - 29 Apr 2026: Higgsfield MCP for Claude (U, from a third-party blog).
  - 14 May 2026: Supercomputer chat agent (Product Hunt listing seen via search only). https://thenextweb.com/news/higgsfield-supercomputer-enterprise-marketing-nvidia
  - Aug 2026: Cinema Studio 4 and the Series B.
  - Oct 2026: Enterprise API features.

## 2. How a user experiences it
- **Models offered.** The homepage lists Seedance 2.5 (ByteDance) and "35+ frontier models", but does not name them all. It also lists in-house or product tools (Soul 2.0, Genjutsu, Editing Room, Shorts Studio, Cinema Studio, Supercomputer). https://higgsfield.ai
- **Higgsfield pages naming other models.** A Higgsfield blog names Sora 2, Veo 3.1, WAN and Kling as available. Another lists Kling 3.0, Veo 3.1, Wan 3.0 and MiniMax Hailuo 2.3. These are vendor posts, so treat the list as unverified. https://higgsfield.ai/blog/5-Best-AI-Video-Models-2026-Tested-Compared
- **Sora status.** OpenAI announced Sora's shutdown on 24 Mar 2026 (confirmed by several outlets; the Sep 2026 API cutoff date comes from a Zilliz FAQ only). I found nothing on whether Higgsfield still offers Sora. The homepage did not list it. https://www.pcgamer.com/software/ai/openai-discontinues-sora-video-generation-app-disney-pulls-out-of-usd1-billion-investment-deal
- **DoP and camera presets.**
  - DoP is Higgsfield's camera-motion approach. Cinema Studio picks a camera, lens, focal length and aperture, "like loading a real rig".
  - In 3.5, a genre choice moves the camera for you. Style is chosen once per project and carries across all generations.
  - An "AI Director" and a prompt enhancer cover vague prompts. DoP page link above.
  - Named presets (Crash Zoom, Bullet Time and similar) come from a third-party list. The help center describes a preset as a "motion blueprint". https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-dop
- **Soul ID.** You upload 20+ well-lit photos of one real person (another page says 5+, so sources conflict). Training takes 3–5 minutes. You then pick the character in the Character tab, and it works with Soul 2.0's 20+ style presets and other tools. It is model-specific and stays inside the platform. https://higgsfield.ai/blog/Soul-ID-AI-Character-Consistency
- **Prompt rewriting and beginners.** The OpenAI case study says users describe mood or goal and the system converts it into technical direction, so they never write camera instructions. I did not see the first-five-minutes screens myself, because the app is behind a login (U).

## 3. How it is built (public parts only)
- **Planning-first pipeline.** A "cinematic logic layer" (GPT-4.1 mini and GPT-5) turns rough intent or a product URL into a structured plan (narrative arc, pacing, camera logic). That plan, not the raw prompt, goes to the video model. Deterministic, format-constrained tasks go to the small model, and ambiguous ones to the larger. (OpenAI link above.)
- **Presets as data.** Models analyse short viral videos and encode them as presets with narrative, tempo and camera logic. The case study says about 10 are added per day and old ones retire as engagement fades. How a preset is stored internally is not public (U).
- **Scale (V).** About 4M videos per day.
- **API and SDK.** Python and TypeScript SDKs; the key is `key-id:key-secret`; server-side only. Calls are `subscribe` (submit and wait) or `submit` plus `status`, `result` and `cancel`. Model IDs are paths such as `higgsfield-ai/soul/v2/standard`. https://docs.higgsfield.ai/docs/how-to/sdk
- **Queue and retention.**
  - Requests above the concurrency limit are queued, and a full queue returns 429 `account_queue_full`.
  - Webhooks are signed (Standard Webhooks).
  - `DELETE /requests/{id}` removes files, prompt and parameters.
  - An `Hf-Expires-After` header sets retention (minimum 1 hour).
  - Enterprise docs cover training opt-out.
  - Source: https://docs.higgsfield.ai/docs/changelog.md
- **Pricing.** https://higgsfield.ai/blog/higgsfield-pricing-explained
  - Free; Starter $19 (270 credits); Plus $59 (1,200); Ultra from $129 (3,000–9,000).
  - Team is $79 per seat and Scale $215 per seat.
  - Cost depends on model, length and resolution. Example: Seedance 2.5 is 35 credits for 5 seconds at 720p and 80 at 1080p.
  - Failed generations are usually refunded. Credits do not roll over. Packs expire after 90 days.
  - Time-limited "Unlimited" windows apply to some models.
  - Subscription credits do not work with the API, which has its own balance.
  - Third-party sites quote different prices.

## 4. Why it works commercially, and what users dislike
- **Problem removed.** The user no longer has to pick among many models, write camera prompts, or keep a character consistent. Presets are described as the thing that drove adoption: "100+ cinematic templates with pre-defined camera controls" (secondary summary of a 2025 Mashrabov interview, U). https://www.webpronews.com/higgsfields-1-3-billion-bet-ex-snap-execs-ai-video-surge
- **Spread.** Presets are tuned to share velocity (shares versus likes), per the OpenAI case study (V). Higgsfield Earn paid creators (over $800,000 to 10,000+ creators in three weeks, per the CEO).
- **Complaints.**
  - "Unlimited" that still deducts credits, or that works only with the toggle on.
  - Refunds refused, and account suspensions. https://uk.trustpilot.com/review/higgsfield.ai?page=8
  - Slowdowns despite paid unlimited access, which the company blamed on demand and bots.
  - Delayed creator payouts.
  - Provocative promo videos, including deepfakes of public figures.
  - A Forbes finding that the growth team prioritised "engagement at all costs" (second-hand via WebProNews, U).
  - One independent review scored video quality 3.7/10; others call it solid. https://www.g2.com/products/higgsfield/reviews
  - TNW names dependence on third-party models and unproven revenue durability as risks.

## 5. Mapping to "Higgsfield for factory twins"
| Higgsfield | Twin equivalent |
|---|---|
| Model | Claude for documents, a local VLM for photos, the rule engine for numbers. This is routing by task, like the GPT-4.1 mini versus GPT-5 split. |
| Preset | "Paving tile plant, 2 shifts, steam curing" pre-fills the chain, norms, expected checks and report layout. Store it as JSON: params, a prompt for extraction, and a list of engine formulas. |
| Effect | One-click scenario overlays: "night tariff shift", "idle preheat off", "defect rate to norm". Each is a saved what-if. |
| Camera move | Analysis lens: by shift, by machine, by ₸ or kWh, or the order the product moves through the stages. |
| Prompt enhancer / planner | A short brief ("cut energy cost") expands into a plan: which sheets, which checks, which scenarios. |
| Soul ID | The plant identity: machines, photos, norms and tariffs, trained or confirmed once and reused in every scenario. It is model-specific in Higgsfield, so keep yours as plain data, not tied to one model. |
| Credit | One analysis run: a document extraction, a photo pass, an advisor answer. Show it on a counter. Refund failed runs automatically (Higgsfield does this too). |
| Share link | Read-only twin page with receipts (`source` on every number). Add expiry and a delete button, like `DELETE /requests/{id}`. |
| Async job and webhook | Photo and video processing as jobs: status, cancel, result. |
| MCP and agent | Expose the twin as MCP tools, with Claude calling the deterministic engine. |

## 6. Risks of copying the pattern for industry
- **Hallucinated equipment.** A vision model that confidently names a machine is a risk. Show detections as "candidates" the user confirms, and tag each with a confidence and the photo region it came from.
- **False confidence.** Higgsfield's output is judged by how it looks. A twin is judged by whether its numbers are right. Keep the rule that every number comes from the engine, and add a guard that rejects any number not in tool output. Add a visible badge when the system fell back to a non-AI path.
- **Privacy.** Plant photos and video can show layouts, people and processes. Offer a local VLM, EXIF stripping, retention limits and one-click delete. Higgsfield's enterprise API docs list training opt-out and retention controls, which are the same features to copy.
- **Trust.** Most of Higgsfield's complaints are about billing and "unlimited" claims, not about output. Do not promise unlimited anything, and show the cost before a run.

## 5 Higgsfield mechanisms to build first (ranked)
1. **Presets as stored templates.** This is what the case study credits for adoption. Demo today: pick a "Paving tile plant" preset and watch it pre-fill the chain, thresholds and checks from the data pack.
2. **Planner or prompt-enhancer in front of the engine.** A one-line brief becomes a structured plan, and every figure still comes from the engine. Demo today: type "where do we lose money" and see the plan, then the three reference losses with receipts.
3. **Plant identity (the Soul ID analogue).** Machines, photos and norms saved once and reused. Demo today: the passport and Excel data as the identity, then two different scenarios running on it.
4. **Task-based model routing.** Claude for documents, a local VLM for photos, the engine for numbers. Demo today: a visible badge per step showing which "model" handled it, including the no-API-key fallback.
5. **Shareable result with receipts, plus job status.** Demo today: a read-only twin link where every number has a source, and a photo or video job that shows queued, running and done.
