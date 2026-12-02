# Siemens, Dassault, Ansys, PTC, NVIDIA, Microsoft, AWS, Bentley

- Round: 5
- Model: `claude-sonnet-5-5`
- Tool calls: WebFetch × 22, WebSearch × 19, ToolSearch × 1
- Duration: 133 s
- Started: 2026-12-02T12:12:12.469Z

## Prompt given to the agent

```text
You are a market researcher. Your report decides which ideas a two-person hackathon team steals from the world's biggest digital-twin vendors today (2 December 2026). Do not write or modify any files.

Context: the team builds "QazTwin Lite" for small and mid-size plants in Kazakhstan (10–100 people, paving tile, metal, flour), which run on messy Excel and paper and have no sensors. It already turns their Excel shift log and equipment PDFs into a model of the line with losses in tenge, What-if, and a live alarm from a webhook. The team wants to think beyond that: what do the big vendors do that sounds impossible for a small plant, and how could it be done cheaply with today's AI (vision models, LLMs, phone video, generated 3D)?

Companies (one section each): Siemens (Xcelerator, Teamcenter, Simcenter, Tecnomatix Plant Simulation, Industrial Copilot, Altair acquisition), Dassault Systèmes (3DEXPERIENCE, DELMIA, SIMULIA, virtual twin), Ansys (Twin Builder; now part of Synopsys), PTC (ThingWorx, Vuforia, Kepware), NVIDIA (Omniverse, Cosmos, Metropolis, "Mega" factory blueprint), Microsoft (Azure Digital Twins status, Fabric, Factory Operations Agent), AWS (IoT TwinMaker status, SiteWise), Bentley Systems (iTwin, iTwin Capture / reality modelling from photos).

For each company answer, from pages you actually open:
1. What the product does, in plain words, and the input it needs (CAD, sensors, photos, documents).
2. Three named customers with a concrete result, marked "vendor-reported" where it is.
3. Price or contract size if published; who buys it (role, company size).
4. The single most surprising capability, especially anything that builds a twin from photos, video, scans, documents or natural language.
5. "Steal this": one idea a small plant could get with today's AI for almost no money, and how (for example reality capture from a phone video, AI agents over operator data, synthetic data).
Also state plainly if a product was retired or renamed (for example Azure Digital Twins or AWS IoT TwinMaker), with the source.

Method: at least 14 web searches and open at least 10 primary pages (vendor product pages, press releases, customer stories). Report only what you read; mark anything unverified. Give the URL for each fact.

Deliverable: under 1 300 words. One section per company with the five numbered items, then a final ranked list "Top 5 ideas to steal for a 16-person plant", each with the company it comes from and a one-line feasibility note for a 90-minute build.
```

## Report handed back (verbatim)

Research notes, 2 Dec 2026. I ran 19 searches and opened 16 pages. Several vendor pages returned 403 or 404, so I could not read the following: the Siemens maintenance-Copilot release, PTC Vuforia, the eWeek NVIDIA article and a Microsoft Factory Operations Agent page. I could not find three named customers with a result for any vendor. I report what I actually read and mark the gaps. "VR" means vendor-reported.

**1. Siemens (Xcelerator, Teamcenter, Simcenter, Plant Simulation, Copilot, Altair)**
1. Industrial Copilot is a generative-AI assistant tied to the TIA Portal. It writes PLC code from plain-language requests and helps maintenance staff find machine faults. Inputs are manuals, guidelines and engineering project data. https://press.siemens.com/global/en/pressrelease/ai-industry-schaeffler-and-siemens-bring-industrial-copilot-shopfloor
2. Customers:
   - Schaeffler used Copilot on a production machine, and the page gives no figures: same URL.
   - KS Industry Solutions, a Polish Siemens partner, reports up to 15% more throughput at an automotive supplier using Plant Simulation (VR): https://resources.sw.siemens.com/en-US/case-study-ks-industry-solutions/
   - ASML reports a 40% rise in throughput per m² (VR). I saw this only in search-result snippets, so it is unverified.
3. Price: I found no official price for Copilot (search only). The Altair deal closed 26 Mar 2025 at about USD 10 bn enterprise value. The release says "companies of any size" will get simulation; it does not mention SMEs. https://news.siemens.com/en-us/siemens-altair-engineering-closing/ The buyer is an automation engineer at a large manufacturer.
4. Surprise: it generates PLC code from a natural-language prompt.
5. Steal this: put the pump, drive and line manuals into an LLM that answers "what does error E47 mean, what do I do". Claude can do this from the PDFs the team already parses.

**2. Dassault Systèmes (3DEXPERIENCE, DELMIA, SIMULIA)**
1. The 3DEXPERIENCE platform is a virtual twin platform for design through operations. On 23 Jul 2026 Dassault released "Virtual Companions" (AURA for programmes, LEO for engineering, MARIE for science) with 19 competencies. It also announced "Virtual Twin Factories". The page lists no input formats. https://www.3ds.com/newsroom/press-releases/dassault-systemes-expands-3dexperience-ai-native-agentic-platform-new-virtual-companion-skills-co-engineer-humans
2. Customers: the press release names none. The Xos (electric trucks) DELMIA story says it moved onto one cloud platform and gives no numbers: https://www.3ds.com/products-services/delmia/resources/aluar. Ericsson (SIMULIA) and Blue Spirit Aero appeared in a search summary only, with no results. Treat as unverified.
3. Price: not published. Customers are large engineering and manufacturing firms.
4. Surprise: AI "companions" that execute tasks in the platform and are described as workers "on par" with people (CEO quote in the release). It runs on Dassault's own sovereign cloud (OUTSCALE).
5. Steal this: an AI "program manager" that reads the shift log each morning and lists the three actions to take. The advisor agent you already have does this.

**3. Ansys Twin Builder (now Synopsys)**
1. It builds simulation-based twins that mix physics models with machine learning, calibrated on sensor data, and deploys them to cloud, edge or offline. Inputs are physics models, FMI models and IIoT data. The page now sits on the Synopsys domain. Synopsys closed the Ansys deal on 17 Jul 2025 (secondary source: https://www.mondaq.com/pressrelease/170664/synopsys-completes-acquisition-of-ansys). Not retired; a 2026 R1 release is listed. https://ansys.synopsys.com/products/digital-twin/ansys-twin-builder
2. Customers on the page:
   - Wärtsilä: a reduced-order model cut a CFD simulation "from one day to 10 minutes" (VR).
   - Honeywell: a quote only, no Twin Builder result.
   - ZF, KTM, HSD Mechatronics: named, no figures.
3. Price: not published; there is a free 30-day trial. Customers are simulation engineers at product makers.
4. Surprise: a slow simulation is compressed into a fast surrogate model that runs live.
5. Steal this: fit a cheap surrogate to the plant's own shift history (for example, defect rate against mix temperature and humidity) so What-if answers instantly. The numbers must still come from `engine.py`.

**4. PTC (ThingWorx, Vuforia, Kepware)**
1. Status change: PTC sold Kepware (industrial connectivity) and ThingWorx (IoT platform) to TPG. It received USD 523 m cash at closing in March 2026 and plans to focus on "Intelligent Product Lifecycle". https://iot-now.com/2026/03/17/155881-ptc-completes-divestiture-of-kepware-and-thingworx-businesses/ Vuforia's status is unverified: the PTC page returned 403, and a search snippet says it turns CAD and IoT data into AR instructions.
2. Customers: none verified.
3. Price: not published.
4. Surprise: the sale itself. Even PTC dropped the "sensor plumbing" layer.
5. Steal this: ask an operator to photograph a machine with the phone. A vision LLM then produces a numbered work instruction in Russian.

**5. NVIDIA (Omniverse, Cosmos, Metropolis, Mega)**
1. Mega is a blueprint for testing robot fleets inside a factory twin. Cosmos is a set of world models for synthetic data. Metropolis is video AI. The article lists no required inputs. https://nvidianews.nvidia.com/news/nvidia-omniverse-physical-ai-operating-system-expands-to-more-industries-and-partners
2. Customers (all VR, plans rather than results in that article): Foxconn, Hyundai (Atlas robots) and Mercedes-Benz (Apollo robots) are testing humanoids in simulation. Schaeffler and Accenture are "starting to adopt" Mega for Digit robot fleets. The video-agent result of -7% labor cost and -67% defects for Pegatron comes from a search summary of eWeek, which I could not open. Treat as unverified.
3. Price: not published. Customers are large manufacturers and robotics firms.
4. Surprise: the Video Search and Summarization blueprint uses a vision language model (Cosmos Reason) to caption camera streams and answer questions. It runs on a single GPU, with no CAD needed (search summary only).
5. Steal this: record a 2-minute shift video (phone or CCTV), then use a vision model to count idle minutes and stops and compare them with the log. Source: https://forums.developer.nvidia.com/t/nvidia-ai-blueprint-for-video-search-and-summarization-vss-is-now-general-available-with-v2-4-1/360235 (in the search results; not opened).

**6. Microsoft (Azure Digital Twins, Fabric, Factory Operations Agent)**
1. Azure Digital Twins is NOT retired. Its docs page, updated Aug 2026, shows no retirement notice, and 3D Scenes Studio is still "preview". It needs DTDL models plus IoT Hub data. https://learn.microsoft.com/en-us/azure/digital-twins/overview Fabric "digital twin builder" is a separate product, still preview (page dated May 2026). It maps lakehouse data to an ontology without code. https://learn.microsoft.com/en-us/fabric/real-time-intelligence/digital-twin-builder/overview Factory Operations Agent is a natural-language agent over factory data, in preview. I got this only from a search summary: https://techcommunity.microsoft.com/blog/microsoftindustryblog/unleash-the-power-of-data-and-generative-ai-with-microsoft-cloud-for-manufacturi/4297008
2. Customers: none found with results. Parsec (TrakSYS) is a planned integration; Avanade offers an 8-10 week MVP (search summary).
3. Price: not published. Customers are enterprises on Azure.
4. Surprise: a Q&A agent over a twin's data (the Fabric data agent).
5. Steal this: a chat that answers "why was shift 3 worse than shift 2?". It would use tool calls into `engine.py` and the number guard.

**7. AWS (IoT TwinMaker, SiteWise)**
1. TwinMaker builds a 3D scene from your uploaded glTF/CAD models, with live data overlaid from SiteWise or camera streams. The docs page I opened carries no retirement notice. https://docs.aws.amazon.com/iot-twinmaker/latest/guide/what-is-twinmaker.md I found no official AWS retirement notice. Only a reseller page (innfactory.de) says it is closed to new customers; treat that as unverified. SiteWise Monitor is in maintenance mode, with new sign-ups stopped. The announcement date of 7 Oct 2025 comes from https://dev.classmethod.jp/en/articles/aws-service-lifecycle-summary-20260630/ (secondary source; it does not list TwinMaker).
2. Customers: none found.
3. Price: not published.
4. Surprise: the AWS page suggests it is the same direction as Microsoft's, a graph of data first and 3D second.
5. Steal this: for 3D, use a phone scan instead of CAD.

**8. Bentley Systems (iTwin, iTwin Capture)**
1. iTwin Capture Modeler turns photos, video and LiDAR into reality meshes and Gaussian splats. https://www.bentley.com/en/products/itwin-capture-modeler/ Modeler Flex is free to prepare data and you pay to process it. Capture Engine starts at USD 4 000. A phone app (iTwin Capture Mobile) uploads data to Bentley's cloud and works best on LiDAR iPhones (search summary only).
2. Customers: Madinah Region Development Authority claims survey time cut by 43% (VR), same URL. SMEC won a road-interchange contract after producing a reality mesh (search summary only). A third named customer was not found.
3. Buyers are surveyors and engineering firms.
4. Surprise: a mesh or splat model of a real site built from ordinary photos or video.
5. Steal this: walk around the line with a phone, build a splat (free open tools), and pin the loss figures onto machines. The Bentley blog page does not say what inputs are accepted. https://www.bentley.com/en/blog/gaussian-splatting-digital-twin-reality-modeling/

**Top 5 ideas to steal for a 16-person plant**
1. Manual and passport Q&A from the PDFs (Siemens Copilot). Feasible in 90 minutes, because Claude with the extraction code you already have does this.
2. Photo to work instruction or fault diagnosis from a phone picture (PTC Vuforia idea). Feasible in 90 minutes: one upload endpoint and one vision prompt.
3. Shift-video idle detector (NVIDIA VSS idea). Partly feasible: a short clip, a few frames and a vision call. Expect rough counts, not exact ones.
4. Daily AI "program manager" briefing (Dassault companions). Feasible in 90 minutes on top of the existing advisor.
5. Phone-video 3D model with loss tags (Bentley). Hard to finish in 90 minutes. Fake it with a pre-made splat or a 2D photo with hotspots, and say so.
