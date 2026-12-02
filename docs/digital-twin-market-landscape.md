# Digital twin market landscape

**Compiled 2 December 2026.** The first version of this page listed the companies supplied to the project. This
version adds a section per company from three research agents that opened vendor pages, press releases and
docs ([23](research/23-enterprise-vendors-in-detail.md), [24](research/24-industrial-operations-vendors.md),
[25](research/25-twin-startups-in-detail.md); prompts and full reports with every URL are in those files).

How to read it:
- **VR** means vendor-reported: a figure the company publishes about itself.
- **Unverified** means the agent saw it only in a search summary or on a third-party site.
- Almost no vendor publishes a price. Where a price is given, it is quoted from the page named in the report.

---

## The pattern in one paragraph

Large vendors build twins from CAD, sensors and historians, sell them to engineers at large companies, and
publish results as projections or vendor case studies. In 2025–2026 two shifts stand out: vendors are
**dropping the sensor-plumbing layer** (PTC sold Kepware and ThingWorx) and **adding AI agents** that answer
questions over a twin's data (Siemens Industrial Copilot, Dassault's "virtual companions", Microsoft Fabric's
data agent, Cognite Atlas). The two capabilities closest to a small plant are **reality capture from ordinary
photos or video** (Bentley) and **video AI that reads a shop floor** (NVIDIA Metropolis). No vendor reviewed
offers a twin built from a small plant's spreadsheets, and none checks that plant's own files against physics.

---

## Industrial engineering and simulation

### Siemens: Xcelerator, Teamcenter, Simcenter, Tecnomatix Plant Simulation, Industrial Copilot
- **What it does.** A suite from product design to factory simulation. Plant Simulation models material flow
  and finds bottlenecks. Industrial Copilot is a generative-AI assistant in the TIA Portal: it writes PLC code
  from a plain-language request and helps maintenance staff find faults, using manuals and project data.
- **Input.** Engineering projects, CAD, process times; manuals for the Copilot.
- **Customers.** Schaeffler runs the Copilot on a production machine (no figures). KS Industry Solutions reports
  up to 15% more throughput at an automotive supplier with Plant Simulation (VR). ASML's 40% more throughput per
  m² is unverified.
- **Price and buyer.** No published price. Altair was acquired for about USD 10 bn (closed 26 March 2025).
  The buyer is an automation engineer at a large manufacturer.
- **Most surprising.** PLC code generated from a sentence.
- **What we take.** Questions over the plant's own manuals: "what does error E47 mean, what do I do?" We already
  read the passports; the advisor can answer from them, with the quote.

### Dassault Systèmes: 3DEXPERIENCE, DELMIA, SIMULIA
- **What it does.** One platform from design to operations. On 23 July 2026 Dassault released "Virtual
  Companions" (AURA, LEO, MARIE) with 19 skills, and announced "Virtual Twin Factories". It runs on Dassault's own
  sovereign cloud.
- **Customers.** None named in the release; the Xos story gives no numbers. Others were seen only in search results.
- **Price.** Not published. Large engineering and manufacturing firms.
- **Most surprising.** The CEO describes the companions as workers "on par" with people.
- **What we take.** An AI "programme manager" that reads the shift log every morning and names three actions.
  The morning message does this today, from engine figures.

### Ansys Twin Builder (part of Synopsys since 17 July 2025)
- **What it does.** Simulation twins that mix physics and machine learning, calibrated on sensor data, deployed
  to the cloud, the edge or offline. Not retired: a 2026 R1 release is listed.
- **Customers.** Wärtsilä cut a CFD simulation "from one day to 10 minutes" with a reduced-order model (VR).
  Honeywell, ZF, KTM and HSD Mechatronics are named without figures.
- **Price.** Not published; 30-day free trial. Simulation engineers at product makers.
- **Most surprising.** A slow simulation compressed into a fast surrogate that runs live.
- **What we take.** Fit a quick surrogate to the plant's own history (defects against engine hours), labelled as
  an estimate. The money figures still come from the engine.

### PTC: ThingWorx, Kepware, Vuforia
- **Status change.** PTC sold ThingWorx (IoT platform) and Kepware (connectivity) to TPG for USD 523 m in cash at
  closing in March 2026, to focus on product lifecycle software. Vuforia's status is unverified.
- **Most surprising.** That the sale happened at all: even PTC stepped away from sensor plumbing.
- **What we take.** A phone photo of a machine becomes a numbered work instruction or a fault diagnosis.

---

## Cloud, AI and infrastructure platforms

### NVIDIA: Omniverse, Cosmos, Metropolis, Mega
- **What it does.** Mega is a blueprint for testing robot fleets inside a factory twin; Cosmos is a family of world
  models for synthetic data; Metropolis is video AI. The Video Search and Summarization blueprint uses a vision
  language model (Cosmos Reason) to describe camera streams and answer questions, on one GPU, with no CAD
  (search summary).
- **Customers.** Foxconn, Hyundai and Mercedes-Benz test humanoid robots in simulation; Schaeffler and Accenture
  are "starting to adopt" Mega (all VR, plans rather than results). A Pegatron result is unverified.
- **Price.** Not published. Large manufacturers and robotics firms.
- **What we take.** A short shift video read by a vision model and compared with the log. **Built in part:** the
  plant photo or video becomes the twin, with a local Qwen model suggesting where each machine is.

### Microsoft: Azure Digital Twins, Fabric digital twin builder, Factory Operations Agent
- **Status.** Azure Digital Twins is **not retired**: its docs page, updated August 2026, has no retirement
  notice, and 3D Scenes Studio is still in preview. Fabric's digital twin builder (preview, May 2026) maps lakehouse
  data to an ontology without code. Factory Operations Agent is a natural-language agent over factory data
  (preview; search summary).
- **Customers.** None with results found. Avanade offers an 8–10 week MVP (search summary).
- **What we take.** "Why was shift 3 worse than shift 2?" answered by an agent that calls engine tools. The
  advisor does this, and every number in its answer is checked.

### AWS: IoT TwinMaker, IoT SiteWise
- **Status.** The TwinMaker docs carry no retirement notice; one reseller says it is closed to new customers
  (unverified). SiteWise Monitor is in maintenance mode with new sign-ups stopped (secondary source).
- **What it does.** A 3D scene from uploaded glTF or CAD models, with live data from SiteWise or cameras.
- **What we take.** For 3D, a phone scan instead of CAD.

### Bentley Systems: iTwin, iTwin Capture
- **What it does.** iTwin Capture Modeler turns photos, video and LiDAR into reality meshes and Gaussian splats.
  Preparing data is free; processing is paid; Capture Engine starts at USD 4 000. A phone app uploads to
  Bentley's cloud and works best on LiDAR iPhones (search summary).
- **Customers.** Madinah Region Development Authority reports survey time cut by 43% (VR). SMEC won a road
  contract with a reality mesh (search summary).
- **Most surprising.** A model of a real site from ordinary photos or video.
- **What we take.** The plant's own picture as the twin. A full 3D splat was tested and judged not realistic on
  this Mac today; a photo with live boxes was built instead.

---

## Energy, telecom and industrial operations

### GE Vernova: Proficy SmartSignal, asset performance management
- **What it does.** Finds developing faults in rotating equipment (turbines, compressors) from sensor history.
- **Customers.** Statoil put 50 assets live in about 8 weeks (no measured gain). GE Vernova's own managed
  service covers 7 000+ assets. A turbine crack caught at an unnamed utility saved EUR 1.4 M (VR, 2011).
- **Messy data.** It assumes sensor tags are already mapped; it does not clean data.
- **What we take.** A ranked list of exceptions with an apparent cause: each machine's normal range per shift
  from the log, deviations flagged, the cause explained in words.

### Siemens Energy: Omnivise
- **What it does.** Plant automation with simulators described as twins of control logic. A separate
  Omniverse project models corrosion in heat-recovery steam generators (600+ units; "weeks to hours" is a
  projection).
- **What we take.** A what-if next to the live number. QazTwin has this.

### Ericsson and Nokia
- **What they do.** Private 5G for factories; Nokia also sells a network digital twin that tests changes without
  touching the live network. Hitachi Rail Hagerstown and Mercedes Factory 56 are stated goals, not measured
  results; a 2025 paper says real network-twin deployments are rare.
- **What we take.** Nothing hardware-based. The useful idea is a replay twin: test alarm thresholds on recorded
  data before they go live. The "Simulate stream" button does this.

### Cognite: Data Fusion, Atlas AI (the most relevant to messy data)
- **What it does.** Links time series, documents, diagrams and maintenance records into one knowledge graph, with
  AI agents on top.
- **Customers.** At Aker BP, Siemens inverter monitoring covers 150 000 time series and 400 000+ documents;
  integration took 200 hours instead of 1 500, with USD 6.5 M savings estimated by Cognite (VR). Saudi Aramco owns
  7.4%.
- **How it handles messy data** (from its docs): exact joins and mapping tables first, then rule-based or ML
  fuzzy matching, scoped by site; a person confirms. The docs warn of **"silent misses, not visible errors"**, so
  they provide coverage, orphan and confidence checks. P&ID parsing links tags to assets that already exist.
- **What we take.** Exactly this order. **Built:** messy sheets are read by synonyms and value profiles, each
  column gets a confidence, low-confidence ones are marked for a person, and impossible rows are listed.

### Hitachi: Lumada, HMAX
- **What it does.** A rail-system twin with condition-based maintenance and automatic work orders, fitted to
  2 000+ trains (VR). Copenhagen Metro M3/M4 is a multi-year contract with no results yet.
- **What we take.** An alarm that becomes a maintenance task with the cost of the avoided downtime.

### Accenture and Oracle
- **Accenture.** The Physical AI Orchestrator (October 2025) builds factory twins with NVIDIA Omniverse. Mars
  rolled out twins across plants after a pilot that cut overfilled packages (no numbers published). No
  small-business twin offer was confirmed.
- **Oracle.** No Oracle page found that mentions a digital twin; Fusion Cloud SCM is planning and execution with
  AI agents.
- **What we take.** From Mars: detect "giveaway", material lost to overfilling, from the log, priced by the
  engine.

---

## Specialists and startups

| Company | What it does, plainly | Funding (source in report 25) | Relevant to a small plant? |
|---|---|---|---|
| **Verno** (YC F26) | An engineer describes a change; Verno edits the P&ID and carries it into line lists, datasheets, Excel and Word; flags conflicts such as one tank with three design pressures in three documents | YC, amount not found | **Yes, the idea.** Built: the plant's files are checked against each other |
| **Dualizer** (YC F26) | Physics-based process twins from a P&ID, plant data or a goal: equipment sizing, bottlenecks, layout, techno-economics, calibrated to plant data | $125k on Dealroom (unverified) | **The idea**: "describe the goal, get a calibrated model". It needs a process engineer we do not assume |
| **Cosmo Tech** | Cloud simulation twin for business scenarios in asset-heavy firms | Series C from Accenture Ventures, 2023 | Partly; our What-if covers the small-plant case |
| **Newtwen** | Real-time twins of electric motors that estimate temperature without sensors | €7 M Series A, 2023 | **The idea**: estimate a hidden value from load, labelled as an estimate |
| **51World** | 3D city and plant visualisation, synthetic data for driving AI | About $28 M pre-IPO | Weakly; mostly visualisation |
| **VEERUM** | Photo-real twins of oil, gas and mining sites from LiDAR and panoramas | C$12 M Series B, 2025 | No; the 360° walk-through idea only |
| **Akselos** | Structural twins of offshore platforms and wind assets | $16.5 M, 2022 | No; remaining-life idea only |
| **ThinkLabs AI** | AI trained on grid-simulator outputs (GE Vernova spin-out) | $28 M Series A, 2026 | No; power grids |
| **Skyral** | Whole-system simulation for defence and policy | $20 M Series A, 2025 | No |
| **Viven, Twin1** | AI twins of office workers | $35 M and $20 M seeds | No |
| **Mantis Biotech** | Synthetic human-body twins for drug research | $7.4 M seed | No |
| **Waabi** | Self-driving trucks trained in simulation | About $1 B in 2026 | No |
| **Frenos** | OT-security network twin with an attack-path agent | $3.88 M seed | No, not without a network |
| **OpenSpace** | 360° capture for construction sites; from £10 000 | $102 M Series D, 2022 | No; photo-to-floor-plan idea only |
| **CounterCurrent** | The only match found makes ocean forecasts for ships | $1.2 M seed | Probably not the intended company |
| **Beyond Food Science** | Not found | — | — |
| **Twin Fabrica** | Not found; not matched to Newtwen | — | — |

---

## What this means for QazTwin

1. **The gap is still open.** No vendor or startup reviewed builds a twin from a small plant's own messy
   spreadsheets, passports and phone photos, and none checks those files against each other and against physics.
   Verno does cross-document checks for engineering contractors; Cognite does data matching for oil majors.
   Neither targets a 16-person plant.
2. **What we took, and built today.** Cognite's matching order (exact, fuzzy, person confirms, report the misses)
   became messy-sheet recovery. Verno's cross-document checks became "your files, checked against each other".
   NVIDIA's and Bentley's "the twin from a camera" became the plant photo with a local vision model suggesting
   where each machine is.
3. **What we took as direction.** Siemens' and Microsoft's agents over plant data (the advisor, with every number
   checked), Hitachi's alarm-to-work-order, Mars' giveaway detection, and Higgsfield's presets and planning (see
   [agents.md](agents.md)).
4. **What we did not take.** Sensor-first onboarding, 3D-first visuals, and any claim of guaranteed savings. The
   vendors' own published results are mostly projections.

## Source links

Every fact above has its URL in reports [23](research/23-enterprise-vendors-in-detail.md),
[24](research/24-industrial-operations-vendors.md) and [25](research/25-twin-startups-in-detail.md). The
aggregator articles supplied with the first version of this page:

- [CAE Assistant: digital twin software](https://caeassistant.com/blog/digital-twin-software/)
- [Manufacturing Today: manufacturing digital twin companies](https://manufacturing-today.com/tech-brief/manufacturing-digital-twin-companies/)
- [Market.us: top digital twin companies](https://market.us/press-release/top-digital-twin-companies/)
- [T&T Magazine: digital twin vendors](https://telcomagazine.com/top10/top-10-digital-twin-vendors)
- [Reliamag: digital twin platforms](https://reliamag.com/topics/guides/best-digital-twin-platforms)
- [Energy Digital: digital twin platforms for energy](https://energydigital.com/top10/top-10-digital-twin-platforms-for-energy-companies)
- [Gartner Peer Insights: digital twin of an organization platforms](https://www.gartner.com/reviews/market/digital-twin-of-an-organization-platforms)
- [VentureRadar: digital twin startups](https://www.ventureradar.com/startups/digital%20twins)
- [Tracxn: digital twin companies](https://tracxn.com/d/sectors/digital-twin/__LfrrzVHsd7RYrMJLFx5AHVH1dYt37CTZiyFfn7yYs8U/companies)
- [Y Combinator: Dualizer](https://www.ycombinator.com/companies/dualizer)
- [Y Combinator: Verno](https://www.ycombinator.com/companies/verno)
