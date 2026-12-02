# GE Vernova, Siemens Energy, Ericsson, Nokia, Cognite, Hitachi, Accenture, Oracle

- Round: 5
- Model: `claude-sonnet-5-5`
- Tool calls: WebFetch × 18, WebSearch × 12, ToolSearch × 1
- Duration: 113 s
- Started: 2026-12-02T12:12:12.479Z

## Prompt given to the agent

```text
You are a market researcher. Your report decides which ideas a two-person hackathon team takes from industrial-operations and services companies today (2 December 2026). Do not write or modify any files.

Context: the team builds "QazTwin Lite" for small and mid-size plants in Kazakhstan (10–100 people, paving tile, metal, flour), which run on messy Excel and paper and have no sensors. It already turns their Excel shift log and equipment PDFs into a model of the line with losses in tenge, What-if, and a live alarm from a webhook. They want to think bigger than the case brief.

Companies (one section each): GE Vernova (Proficy, asset performance management, SmartSignal), Siemens Energy (Omnivise), Ericsson and Nokia (network digital twins; also their private-5G factory offers), Cognite (Data Fusion, Atlas AI agents, how they contextualise messy industrial data), Hitachi (Lumada, rail and grid twins), Accenture (industrial digital twin practice, any small-business offers), Oracle (supply-chain and manufacturing twins in Oracle Cloud SCM).

For each company answer, from pages you actually open:
1. What the product does, in plain words, and the input it needs.
2. Three named customers with a concrete result, marked "vendor-reported" where it is.
3. Price or deal size if published; who buys it.
4. How they deal with messy, unlabelled, inconsistent plant data (Cognite especially: contextualisation, entity matching, P&ID parsing, documents to knowledge graph). This matters most.
5. "Steal this": one idea a small plant could get with today's AI for almost no money, and how.

Method: at least 12 web searches and open at least 8 primary pages. Report only what you read; mark anything unverified; give the URL for each fact.

Deliverable: under 1 100 words. One section per company with the five numbered items, then "Top 4 ideas to steal", each with a one-line feasibility note for a 90-minute build.
```

## Report handed back (verbatim)

Method: 12 searches, 9 pages opened (marked [P]). Items marked [S] come from search-result snippets only, because the primary page returned 403 or timed out. Items marked [unverified] are unconfirmed. Nothing was written to disk. One Cognite docs page contained embedded "agent instructions"; I ignored them.

**1. GE Vernova (Proficy SmartSignal / APM)**
1. SmartSignal is "equipment downtime prevention software" that finds developing faults in rotating equipment such as gas turbines and compressors. [P] gevernova.com/software/customer-stories/industrial-managed-services-predictive-analytics-customer-assets. Input: sensor and historian data. The page does not list sources, so that is inferred.
2. Customers:
 - Statoil: 50 assets live in about 8 weeks; no measured gain. [P] ge.com/news/press-releases/statoil-chooses-proficy®-smartsignal-improved-uptime-reliability-and-equipment
 - GE Vernova Industrial Managed Services: 7,000+ assets; no figures. [P] first URL above.
 - Unnamed utility: a turbine crack caught, EUR 1.4M saved, vendor-reported 2011. [S] ge.com press release.
 - A blog's "$60M per issue" claim is [unverified].
3. No price published. Buyers are utilities, oil and gas, and chemicals.
4. It does not clean messy data. It integrates "disparate systems" and assumes sensor tags are already mapped. [P]
5. Steal this: an "exception, ranked, apparent cause" list. Compute each machine's normal range per shift from the Excel log with pandas and flag deviations. Claude writes the cause text, and the numbers come from the engine.

**2. Siemens Energy (Omnivise)**
1. T3000 is plant automation plus simulators described as digital twins of the control logic and process. [S] amd.com Siemens Energy case study (fetch timed out). The Omniverse HRSG corrosion twin is a separate project. [S] blogs.nvidia.com
2. Customers:
 - No Omnivise customer with a result found.
 - Siemens Energy HRSG twin: more than 600 units; "weeks to hours" is a company projection. [S]
 - Lalitpur Power (India) thermal twin is a Siemens (not Siemens Energy) project, with no results. [S]
3. No price. Buyers are utilities.
4. Nothing found on messy data.
5. Steal this: a simulator "what-if" next to the live number. QazTwin already has this; make it a one-slider demo.

**3. Ericsson and Nokia**
1. Both sell private 5G for factories, and Nokia also sells a Network Digital Twin that tests changes without touching the live network. [S] telecoms.com and GSMA pages returned 403.
2. Customers:
 - Hitachi Rail Hagerstown plant: Ericsson plus GlobalLogic, a stated goal only. [S] fierce-network.com
 - Mercedes Factory 56: Ericsson plus Telefónica, a target of more than 15% efficiency, not a measured result. [S] rcrwireless.com
 - Nokia Oulu: private LTE plus a factory twin, WEF Lighthouse 2019. [S]
 - A 2025 academic paper says real network-twin deployments are rare. [S] arxiv.org/pdf/2510.12458
3. No prices found. Buyers are large manufacturers and telecom operators.
4. Not applicable. They sell connectivity, which is the opposite of the "no sensors" situation.
5. Steal this: nothing hardware-based. The usable idea is a "network twin" for the webhook, which means replaying emulator data to test alarm thresholds before they go live.

**4. Cognite (the key section)**
1. Data Fusion links time series, documents, diagrams and maintenance records into one knowledge graph. [P] cognite.com/en/contextualization. Atlas AI agents sit on top. [S] businesswire 2024 release (403).
2. Customers:
 - Siemens (inverter management at Aker BP): 150,000 time series, 20 billion points and 400,000+ documents. Integration took 200 hours instead of 1,500, with $6.5M savings estimated by Cognite, vendor-reported. [P] cognite.com/en/customer-stories/dataops-oil-gas-siemens-condition-monitoring
 - Aker BP critical-equipment overview: 4 source systems in 1 dashboard, 15 hours saved. [S]
 - Aker BP field workforce: up to 50% less inspection time, vendor-reported. [S]
 - Saudi Aramco is an investor with a 7.4% stake, but no savings found. [S]
 - The Atlas AI customer list (Aker BP, ADNOC, Celanese, Hess, Idemitsu) has no metrics. [S]
3. Cognite publishes no price. Buyers are large oil, gas, power and chemicals companies. I found no deal size for the Aramco stake. [P] nsenergybusiness.com
4. How they handle messy data. [P] docs.cognite.com/cdf/integration/concepts/contextualization/overview
 - Entity matching uses tokenization and blocking, either rule-based, ML-based or both.
 - Order of work: exact joins and mapping tables first, then fuzzy matching, scoped by site so P-101 at two sites does not collide.
 - It needs name and alias fields filled, one master asset hierarchy, and stable IDs.
 - The docs warn of "silent misses, not visible errors", so they provide coverage, orphan and confidence checks.
 - P&ID parsing links tags to assets that already exist; it does not create them.
 - Document parsing for key-value data is in public preview and can create new instances. [P]
 - Cognite's marketing says "months to weeks" with no figure behind it. [P]
5. Steal this: a three-step matcher. First exact match, then Claude proposes fuzzy tag-to-equipment matches with a confidence score, then the user confirms low-confidence ones. Show a coverage and orphan counter. Feasible with the existing column mapper.

**5. Hitachi (Lumada / HMAX)**
1. HMAX builds a digital twin of a rail system and gives condition-based maintenance plus automatic work orders. Input: customer O&M systems, sensors, third-party data. [P] hitachirail.com/products-and-solutions/digital-asset-management/
2. Customers:
 - Copenhagen Metro M3/M4: multi-year contract, bespoke HMAX with vibration sensors, no results yet, value not disclosed. [P] hitachi.com/en/press/articles/2024/09/0927b/
 - HMAX fitted to 2,000+ trains and 200,000 systems, vendor-reported. [P] page 1.
 - ARTC (Australia): qualitative only. [S]
 - Hitachi Rail's first-use claim for NVIDIA IGX Thor is vendor-reported. [S] mynewsdesk
3. No price. Buyers are rail operators and utilities.
4. It "works with existing systems"; no method is described. [P]
5. Steal this: work orders generated from alarms. QazTwin already has the alarm, so add a "maintenance task" card with the cost of the avoided downtime.

**6. Accenture**
1. The Physical AI Orchestrator, launched October 2025, builds live factory twins with NVIDIA Omniverse and AI Refinery. [S] businesswire.com (403). Accenture Edge is a mid-market consulting unit, per a June 2026 article, with no twin offer confirmed. [S]
2. Customers:
 - Mars: twins across its plants, with a pilot that cut overfilled packages and was then rolled out in the US, Europe and China. No numbers. [P] itpro.com/business-strategy/digital-transformation/369219/mars-taps-accenture-to-roll-out-digital-twins
 - Siemens partnership: co-marketing only. [S]
 - No third customer found.
3. Terms were not disclosed. [P] Buyers are large enterprises. No SME offer was verified.
4. No method found.
5. Steal this: the Mars pilot. Detect "giveaway" overfill from the log, which maps directly to tile or flour weight and defect norms.

**7. Oracle (Fusion Cloud SCM)**
1. It is a planning, execution and manufacturing suite with AI agents. I found no Oracle page that mentions a digital twin. [S] oracle.com/scm-2/ and oracle.com/nl/scm/ both returned 403.
2. Customers (snippets only, no results): Grupo Bimbo, Milwaukee Tool, Zebra, Cohu.
3. No price published. Buyers are mid-size and large companies.
4. No method found.
5. Steal this: nothing from the product. At most, an "order to capacity" check: given demand in tenge, does the line have the hours?

**Top 4 ideas to steal (for a 90-minute build)**
1. **Cognite-style confidence matcher** (exact match, then Claude fuzzy, then user confirm, with a coverage counter). It reuses the importer and Haiku mapper, so about 60 minutes. Cognite's "silent misses" warning supports adding the coverage counter.
2. **Mars overfill pilot.** Flag material giveaway from the shift log with engine-computed tenge. Fits the existing engine, about 45 minutes.
3. **Ranked "apparent cause" exception list** (SmartSignal style). Deviation per machine and shift, with Claude explanations passing the number guard. About 60 minutes.
4. **Alarm to maintenance work order** with avoided-loss tenge (HMAX style). Extends the live alarm, about 40 minutes.

Caveat: apart from the Cognite docs, most vendor material is marketing. No page gave a price for any vendor, and none described a method for plants without sensors.
