# Product ideas: agents, data control, suppliers and the "Higgsfield for plants" pattern

Brainstorm notes, 2 December 2026, 17:20. These are the team's ideas, written down as they were given, with
Claude's additions marked *(Claude)*. "Status" says what exists in the repository today; everything else is a
direction, not a promise.

This file lives in `docs/` on purpose: a root-level `AGENTS.md` is read by coding agents as instructions.

---

## 1. Who uses it, and when

The case brief describes one user (an owner looking at losses). Real plants have several, and each comes to the
product for a different reason.

| Who | When they open it | What they need from it | Status |
|---|---|---|---|
| **Owner / director** | Every morning; before signing a purchase; when the bank or a buyer asks | Losses in tenge, one action, "should I buy this machine?" | Losses, morning message, second-press check: built |
| **Chief engineer / technologist** | When defects rise; before a service; when a new machine arrives | Which stage, why, what the passport says, what changes if we adjust | Receipts, cross-check, What-if, passport rules: built |
| **Shift master** | End of every shift | Enter the shift in under a minute, without being blamed | Upload of the shift log: built; phone entry: roadmap |
| **Accountant** | Month end | Cost per unit that matches 1C, payroll and tariffs right | Unit cost and break-even: built; 1C export: roadmap |
| **Supplier** *(team idea)* | When delivering a batch; when prices change | Send certificates, prices and delivery dates once | Roadmap, see section 2 |
| **Buyer of the plant's products** *(Claude)* | Before a large order | Proof of capacity and on-time delivery | Capacity check exists in the engine; sharing view: roadmap |
| **Bank or leasing company** *(Claude)* | Loan or equipment leasing application | A credible picture of output, losses and payback | Second-press payback: built; lender report: roadmap |
| **State programme (QazIndustry, Damu)** *(Claude)* | Co-financing request for equipment or digitalisation | Before/after numbers in a standard form | Roadmap |
| **Equipment dealer or service company** *(Claude)* | Before the planned service; after an alarm | Engine hours, alarm history, the passport | Engine hours and live alarm: built; dealer access: roadmap |

### Twelve concrete situations

1. Defects rise for a week and nobody notices until month end. *The model flags the shift it started and the
   engine hours at that moment.*
2. The electricity bill jumps 30%. *Energy per unit by stage, day versus night tariff, chamber running empty.*
3. A big order arrives: can we make 1 900 m² a day by the 20th? *Capacity check and the plan search.*
4. Cement gets 12% more expensive. *What-if on material price: new unit cost and break-even.*
5. The owner wants a second press. *"No: the press runs at 83%; fix the losses first."*
6. The press passes its inspection hours and nobody notices. *The cross-check finds it in the log.*
7. A new technologist joins and does not know the machines. *Passports, rules and history in one place.*
8. The bank asks for a business plan for a new line. *Payback from the same model, with receipts.*
9. A supplier's batch of cement is weak and defects follow two days later. *Defects linked to deliveries.*
10. The press overheats during the night shift. *Live alarm in tenge per hour, with the passport's stop rule.*
11. The shift log says 560 kWh in every shift. *"This looks copied, not metered."*
12. The owner is away for a week. *The morning message keeps him informed in three lines.*

---

## 2. Suppliers *(team idea)*

A plant is a chain that starts outside the fence. Most defects and many cost overruns begin at a supplier:
weak cement, wet sand, a late pallet delivery, a price rise nobody passed on.

What the product should do:

- **Suppliers as stages of the chain.** The chain builder already starts with "Raw materials". Each supplier
  becomes a source on that stage, with price, lead time and quality norms.
- **Suppliers push their own data.** A supplier gets a link, not an account: they upload the batch certificate
  (PDF), the price list (Excel) or the delivery note (photo). Everything they push goes through the same checks
  as the plant's own files (section 3).
- **Delivery-to-defect link** *(Claude)*. When a batch of material arrives, the model remembers its date; if
  defects rise in the shifts that used it, the finding names the batch and the supplier.
- **Supplier scorecard** *(Claude)*. On-time share, price changes, quality incidents in tenge, per supplier.
- **What-if on suppliers** *(Claude)*. "If supplier B is 4% cheaper but its cement gives 1 point more defects,
  which is cheaper per good m²?" The engine already prices material and defects separately, so this is a new
  parameter, not a new model.

Status: material price and defect rate are What-if sliders today; suppliers as data sources are roadmap.

---

## 3. Garbage in, garbage out: control everything that is pushed to us *(team idea)*

Every entry point is a door for bad data: registration, file uploads, manual edits, sensor messages, supplier
submissions, and later the onboarding agent itself. The rule: **nothing enters the model silently.** Every value
is either confirmed by a check, flagged with a reason, or rejected with a message a person can act on.

### Seven layers of control

| Layer | Question it answers | Example | Status |
|---|---|---|---|
| 1. Shape | Is this the file or message we think it is? | Unknown sheet, wrong columns, not JSON | Built: importer, webhook validation |
| 2. Size and safety | Could this break or slow the system? | 6.5 M declared cells, `=9**9**9`, 1 MB of digits | Built after the security review |
| 3. Type and unit | Is 7 a percent or a fraction? kWh or MWh? | Defect rate as 7 vs 0.07 | Built for the data pack format; general detection in progress |
| 4. Range | Is the value physically possible? | Temperature 900 °C, output above press capacity | Built: capacity and threshold checks |
| 5. Physics and balance | Do the numbers add up across machines? | Line kWh = mixer + press; chamber kWh = cycles + idle | Built: `qaztwin/checks.py` |
| 6. Cross-document | Do two files say the same thing? | Spreadsheet power vs passport power | Built: `qaztwin/checks.py` |
| 7. History | Did this value change in a way that needs a reason? | Engine hours going backwards; identical readings for a month | Built for engine hours and copied energy |

How findings are handled:

- **Never accuse.** "Your file says X, the physics says Y" instead of "you entered a wrong number".
- **Quarantine, do not delete.** A suspicious row is kept and shown, but excluded from the money figures until a
  person confirms it. *(Claude; roadmap: the current checks report but do not yet quarantine.)*
- **A data-quality score per plant** *(Claude)*. Share of figures confirmed by two sources. It tells the owner how
  far to trust the result, and it rises as documents are fixed.
- **Every number keeps its source.** Already true: every figure in the UI has a formula and a cell.

---

## 4. The onboarding agent: an expert that builds the twin with the plant *(team idea)*

At registration the director does not know what to upload, and the information is spread across people: the
accountant has costs, the engineer has passports, the shift master has the log, the supplier has certificates.
Forms fail here. The idea is an agent that knows the platform and digital twins, and does the legwork.

### What it does

1. **Intake.** The director gives whatever they have: a few files, a photo of the shop, a voice note, a
   sentence ("we make paving tile, two shifts, one press").
2. **Draft.** The agent builds a first draft of the plant: the chain, the machines, the known parameters, each
   marked *confirmed*, *from a document* or *assumed*.
3. **Gap list.** It works out what is missing for each result: losses need the norm and material cost, the
   tariff saving needs the night rate, the alarm needs the passport limits.
4. **Ask the right person.** It writes the request to whoever holds the data: "Engineer: please send the press
   passport or a photo of its nameplate." It follows up when there is no answer.
5. **Ask to fix documents.** When the cross-check finds a conflict, it asks the owner of the document to correct
   it: "The spreadsheet says 37 kW, the passport says 30 kW. Which is right?"
6. **Talk to the engineers.** It asks technical questions in their language (cycle length, service interval,
   what "Холостой прогрев" means in this plant) and records the answers with who gave them.
7. **Back to the director.** "Here is your plant as I understand it. Am I going in the right direction?" The
   director confirms or corrects; the agent continues.
8. **Done when the checks pass.** The profile is ready when every result the director cares about has its
   inputs confirmed or explicitly assumed.

### Rules for the agent *(Claude)*

- It may **collect, ask, draft and explain**. It may **not** compute a figure (the engine does), invent a value
  (every value names a person or a document), or change the confirmed profile without the director.
- Every message it sends is shown in a log the director can read.
- It works in the channels people already use: the web page first, then Telegram or WhatsApp, then email.
- It speaks Russian, Kazakh and English, and keeps the documents in their own language.

### How it maps onto what is built

| Agent step | Existing piece |
|---|---|
| Draft from files | Importer, passport reader, chain builder |
| Gap list | `analysis.ready` and the missing-data messages; to be generalised |
| Ask to fix documents | `qaztwin/checks.py` findings, each with its sources |
| Explain without computing | Advisor with the number guard |
| Confirm with the director | Receipts and the editable chain and parameters |

Status: the pieces exist; the agent that drives them is the next build.

---

## 5. "Higgsfield for plants": prompts and documents in, your own twin out *(team idea)*

### What Higgsfield is and why it works
From the research agent's report ([28](research/28-higgsfield-pattern.md); VR = vendor-reported):

- **Company.** Founded by Alex Mashrabov (CEO, formerly head of generative AI at Snap) and Yerzat Dulat (CTO).
  Kazakh press calls it "Kazakhstan's AI unicorn". Series B of $400 M at $5.4 B (DST Global, August 2026);
  about $700 M annualised revenue in August 2026 (VR, run-rate), from about $20 M a year earlier.
- **What the user gets.** One place with 35+ third-party models (Kling, Veo, Seedance, Wan, MiniMax and others)
  plus its own tools (Soul, Cinema Studio, DoP camera presets). The user does not pick between models or write
  camera prompts.
- **How it is built** (from OpenAI's case study): a planning layer turns a rough intent or a product URL into a
  structured plan (story, pacing, camera logic), and that plan, not the raw prompt, goes to the video model.
  Simple, format-bound steps go to a small model; ambiguous ones to a large one.
- **Presets are data.** Models study viral videos and encode them as presets; about 10 are added a day and old
  ones retire as engagement fades (VR).
- **Identity.** "Soul ID" trains on 20+ photos of one person, so every later video keeps the same face.
- **Business.** Credits per generation; failed runs refunded; a separate API balance with Python and TypeScript
  SDKs, async jobs, signed webhooks, deletion and retention controls.
- **What users dislike.** Billing and "unlimited" claims, refunds, slowdowns, and promotional deepfakes. The
  complaints are about trust, not output.

### The same pattern for a plant twin

| Higgsfield | Plant twin | Status |
|---|---|---|
| Many models behind one screen | The right engine per job: rule engine for every number, Claude for documents and explanations, a local vision model for photos | Built; the footer and each panel say which one answered |
| Planning layer before generation | The planner turns "cut energy cost" into which sheets, checks and scenarios to run, then the engine runs them | Partly built: the advisor routes questions to engine calculations |
| Presets | Plant templates: "paving tile, 2 shifts, steam curing" pre-fills the chain, norms, checks and report | Next |
| Effects | One-click scenarios: night tariff, no idle heating, defects to norm | Built: "Try in What-if" and the plan search |
| Camera moves | Analysis lenses: by shift, by machine, in ₸ or kWh | Partly built |
| Soul ID | Plant identity: machines, photos, norms and tariffs confirmed once and reused in every scenario | Built as plain data per company, not tied to any model |
| Credits, refunded on failure | One analysis run: an extraction, a photo pass, an advisor answer; show the cost before the run | Roadmap |
| Async job with status | Photo and video reading as a job: queued, running, done | Roadmap (today it is one request of about 8 s) |
| Share link with retention and delete | Read-only twin for the bank, buyer or dealer, with every number's source, expiry and delete | Roadmap |
| MCP for Claude | The twin's engine exposed as MCP tools | Roadmap |

### The rule that does not carry over
Higgsfield is judged by how its output looks; a twin is judged by whether its numbers are right. Pictures may be
generated; every tenge still comes from the engine, with its source. Machine detections are shown as
"suggested" until a person confirms them, and plant photos stay on the plant's computer.

---

## 6. Live data without uploads, the floor as a game, an assistant to brainstorm with *(team ideas, 18:00)*

### Connectors instead of uploads
Uploading a file is the first step, not the product. The plant's data already lives somewhere:

| Source | How it connects | Status |
|---|---|---|
| Google Sheets / Excel Online | Read-only link or OAuth; re-read on a schedule; every pull goes through the importer and the checks | Roadmap |
| 1C (accounting) | HTTP service or a nightly export; costs, payroll, prices | Roadmap |
| A data warehouse (PostgreSQL, ClickHouse, BigQuery) | Read-only SQL view per table; production, defects, energy by shift | Roadmap |
| Meters and PLCs | Webhook today; MQTT, OPC UA, Modbus gateway next | Webhook built |

Rules *(Claude)*: read-only credentials; the connector never writes back; each pull keeps its source and time so
every figure still has a receipt; a pull that fails the checks is quarantined, not silently merged.

### Managers see the plant in real time, with history
- Every field on the floor opens its history: the trend cards already show output, defects and kWh per unit
  by day with the delta against yesterday and the month average, each point linked to its rows. *(Built)*
- Next: the same for every parameter (who changed the tariff, when, from what to what) and per-machine history
  charts from the live stream.

### A floor that looks and plays like a game
- Built: lit 3D hall, a machine model per stage type, workers, forklift, crane, belts at the live pace, defects
  falling off, alarms pulsing, click and walk.
- Next: Claude drafts the floor at registration from the plant's photos, documents and a sentence ("two lines,
  press and oven, warehouse on the left"). It proposes the layout as data, and the same engine prices it. Later,
  the plant's own photos as textures, and a generated walk-through video for the owner, the bank or a buyer.

### Change the plant by talking to it
Built: "add a cutter after the press", "replace the mixer with 20 m³/h", "work 3 shifts", "output +15%" become
proposals, are priced by the engine and applied only on confirm. Next: Claude parses free text into the same
proposal format when a key is set.

### Predictive maintenance
Built: a wear model trained on run-to-failure data, a service plan per machine (oil, filters, mould, bearings,
cleaning) and hours to the vibration limit. Next: train on the plant's own sensor history, and add oil analysis
and temperature as features.

### The assistant as a partner
Built: a conversation with starter questions (understand, decide, maintenance, brainstorm) and follow-ups.
Next: the same assistant runs onboarding (section 4), so a new company is guided from the first file to its first
finished floor.

## 7. Order of work

1. Show today: files cross-check each other; the plant's own photo as the twin; messy Excel recovered with
   findings.
2. Next: the onboarding agent on the web page, using the pieces in section 4.
3. Then: suppliers pushing their own documents through the same checks; quarantine and the data-quality score.
4. Later: messenger channels, plant templates, share links, lender and subsidy reports.
