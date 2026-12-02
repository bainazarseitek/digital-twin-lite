# Enterprise twins: what $100k buys

- Round: 3
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 19, ToolSearch × 1
- Duration: 82 s
- Started: 2026-12-02T11:10:04.022Z

## Prompt given to the agent

```text
You are a senior industrial-software analyst. A two-person hackathon team is building "QazTwin Lite": a web app that gives small and mid-size manufacturers in Kazakhstan (10–200 employees; concrete products, metalworking, food, packaging; records in Excel and paper, no sensors) a digital twin they can afford. The founders believe everything valuable already exists in expensive enterprise products, and want to know exactly what those products do so they can rebuild the most valuable 20% cheaply with modern LLMs.

Your job: map what the ENTERPRISE digital-twin and factory-simulation products actually deliver. Cover at least: Siemens (Tecnomatix Plant Simulation, Insights Hub, Xcelerator, Industrial Copilot), Dassault DELMIA / 3DEXPERIENCE, AVEVA, PTC ThingWorx, Rockwell (Emulate3D, FactoryTalk, Plex), GE Vernova Proficy, NVIDIA Omniverse factory twins (BMW, Foxconn, Mercedes-Benz cases), AnyLogic, Simio, FlexSim, Visual Components, Ansys Twin Builder, Azure Digital Twins, AWS IoT TwinMaker, Cognite, Sight Machine.

Method: run at least 12 web searches and open the most informative pages (product pages, case studies, pricing pages, analyst write-ups, G2/Capterra/Reddit threads on cost). Report only what you read; mark anything you could not verify as "unverified".

For each product give, in one table row: what the buyer gets (the concrete capabilities, e.g. discrete-event simulation of throughput, bottleneck finder, scheduling optimisation, predictive maintenance, energy optimisation, 3D walkthrough, root-cause analysis, natural-language Q&A, scenario comparison, operator training), what data and hardware it needs, typical licence and implementation cost and time, and the published customer result (with numbers).

Then synthesise:
1. The 10 capabilities that buyers actually pay six figures for, ranked by the business value customers report.
2. For each of the 10: the published evidence of value (a number and its source).
3. Which capabilities depend on live sensor data and which could run on shift logs, equipment passports and bills alone.
4. What Mercedes-Benz and a large brewer (e.g. AB InBev, Heineken, Carlsberg, Anadolu Efes) publicly say they do with digital twins — the founder worked at Mercedes-Benz and Efes Kazakhstan and will reference this in the pitch.

Output: at most 900 words plus the table and a Sources list of URLs. Do not write or modify any files.
```

## Report handed back (verbatim)

**Method caveat:** I ran 19 web searches. I read the search-result summaries and did not open the full pages with WebFetch. Almost every number is vendor-published. Items marked "unverified" were not found, or were found only on one secondary source. The searches did not reach Reddit, G2 or Capterra cost threads, so there is no independent buyer-cost evidence here. I found no public list prices for most enterprise products.

## Table: what enterprise products deliver

| Product | Buyer gets | Data/hardware | Licence/implementation | Published result |
|---|---|---|---|---|
| Siemens Tecnomatix Plant Simulation | Discrete-event throughput simulation, bottleneck and sequence optimisation, layout testing | Process times, routings, shifts; the model is the work. Live IoT is optional (Siemens blog on IoT-as-a-service) | Price unverified | ASML +40% throughput per m2. Schwäbische Werkzeugmaschinen +10% productivity. One MF-K example +21% output. All vendor case studies |
| Siemens Insights Hub (MindSphere), Xcelerator | OEE, MTTR and MTBF KPIs, condition monitoring | Machine connectivity | Price unverified | Docs only; no customer numbers found |
| Siemens Industrial Copilot | LLM assistant for engineering: PLC code, panel visualisations | Engineering data | Price unverified | Over 100 firms use it, including Schaeffler and thyssenkrupp. Only generic claims: panels in 30 s, generated code needs 20% rework. No customer percentages |
| Dassault DELMIA / 3DEXPERIENCE | Production planning, MES (Apriso) | Not verified | Price unverified | None found. Only a partner OEE page |
| AVEVA Predictive Analytics | Predictive maintenance on sensor history | Historian/sensor data | Price unverified | Votorantim: about $88M total savings, unplanned maintenance 52% to 42%. PETRONAS: $17.4M saved in one AVEVA document, $33M in a German AVEVA page (the figures conflict) |
| PTC ThingWorx | IoT platform, dashboards, OEE | Sensors, connectivity | Quote-based. Gartner reviewers call it costly to implement and run | Nucleus Research of customers: +35% OEE on certain machines, $200K per machine per year savings |
| Rockwell Emulate3D, FactoryTalk, Plex | Virtual commissioning (testing control logic before building), line twins | Controller code, CAD | Price unverified | Falcare (Brazil): project time down about 60%, from trade-press write-ups. Plex and FactoryTalk results: none found |
| GE Vernova Proficy | MES, historian | Plant data collection | Price unverified | Church & Dwight +6% OEE (headline only). Paper manufacturer "millions annually" (no breakdown) |
| NVIDIA Omniverse (BMW, Foxconn, Mercedes) | 3D factory twin for layout and robot training, collaborative planning | CAD/USD models, GPUs; sensors optional | Price unverified; very high | BMW: projected 30% planning saving (projection). Foxconn Mexico: over 30% lower kWh per year expected (expectation, not measured) |
| AnyLogic | Multi-method simulation | Process data | Professional about $18,990 per seat (third-party, unverified). Free edition is non-commercial | None found |
| Simio | Simulation and scheduling | Process data | Quote-based | Dijitalis case: AGV fleet of 95 instead of 132, over $1.5M capex avoided |
| FlexSim | 3D discrete-event simulation | Process data | Quote-based | Timken +27% labour productivity. Skarnes +43% picks (model projection). Easley & Rivers: +185% throughput, $4M savings (both predicted) |
| Visual Components | Robot/cell simulation | n/a | n/a | Not found, unverified |
| Ansys Twin Builder | Physics-based twin for predictive maintenance | Sensor data plus physics model | Price unverified | Vendor claims only; no customer numbers |
| Azure Digital Twins | Cloud twin graph, no factory logic included | Live IoT | Pay-per-use. A third-party site lists $2.50 per million operations (unverified; Microsoft's page showed placeholders) | None |
| AWS IoT TwinMaker | Twin graph and 3D scenes | Live IoT | Pay-per-use | None |
| Cognite Data Fusion | Industrial data layer, maintenance planning | Many source systems | Price unverified | Aker BP: about $6.5M estimated opex savings, integration cut from 1,500 h to 200 h. Pump maintenance: -30% maintenance, +40% availability |
| Sight Machine | Analytics on streamed machine data: downtime, scrap, yield | Machine data streams | Setup $50K–$100K (2016 article, one site) | Anonymous customers: -91% downtime, -30% scrap, +7% throughput, +5% yield |

## Synthesis

**1. Ranked capabilities and evidence.** The ranking is mine, based on the size of the reported figures. All figures are vendor-reported.
1. **Predictive maintenance and condition monitoring.** AVEVA/Votorantim about $88M; Aker BP $6.5M; Sight Machine -91% downtime.
2. **Pre-build layout and throughput simulation.** ASML +40% throughput/m2; Foxconn and BMW 3D planning.
3. **Capex right-sizing by simulation.** Simio: $1.5M avoided.
4. **Throughput and bottleneck finder (discrete-event).** FlexSim: Timken +27% labour productivity; SW +10%; Skarnes +43% (projected).
5. **Virtual commissioning.** Falcare -60% project time.
6. **Energy optimisation.** Heineken: 15–20% projected site savings. Foxconn: 30% kWh expected.
7. **OEE and downtime tracking, and root cause.** ThingWorx +35% OEE, Church & Dwight +6%.
8. **Scrap and quality analytics.** Sight Machine -30% scrap.
9. **Scheduling optimisation.** EFESO (unnamed client): +16.3% efficiency, -2 h/day planning time. This is a consultancy result, not a named product's.
10. **Natural-language and copilot Q&A.** Siemens Industrial Copilot: no hard numbers (see table). Mercedes MO360: -30% daily meeting time.

**2.** Evidence for each capability is in the ranking above. Treat all of it as marketing-grade.

**3. Sensor dependence.**
- **Needs live sensors:** predictive maintenance (1), condition monitoring (1), energy optimisation (6), and real-time scrap and quality analytics (8).
- **Can run on shift logs, equipment passports and bills:** discrete-event throughput and bottleneck simulation (2, 4), capex right-sizing (3), scheduling (9), manual OEE and downtime reason codes (7), copilot-style Q&A over documents (10), and energy planning from utility bills. Simulation only needs process times, routings and shifts. Virtual commissioning (5) needs controller code, which small plants lack.
- This split is my inference from the materials above.
- Less data-dependent capabilities are the best fit for Excel-and-paper plants.

**4. Mercedes-Benz and brewers.**
- **Mercedes-Benz** (group.mercedes-benz.com and press releases) describes the MO360 Data Platform as a virtual replica of production. It combines assembly, planning, logistics, supply chain and quality data, and is used to simulate and optimise processes before they run on the shop floor.
  - A joint release with Microsoft gave a target of +20% production efficiency by 2025 (a forecast).
  - Mercedes says Factory 56 is 25% more efficient than the previous S-Class assembly. That is a plant-design claim, not an MO360 result.
  - A Microsoft Spanish-language release (translated) says daily shop-floor meetings fell 30%.
  - NVIDIA reports Mercedes says Omniverse halves conversion time and cuts supplier coordination by 50%. This is press-reported.
  - Siemens and Mercedes built a Digital Energy Twin at Factory 56 (Sindelfingen) for early-phase energy planning.
- **Heineken** (via Siemens): an energy twin of a typical brewery found about 70% of energy use was in heating and cooling. The projection is 15–20% energy savings and about 50% lower CO2 per site, across more than 15 sites. These are projections.
- **Carlsberg** (Siemens case study, Nanjangud, India): digitised brewing and filtration data gave higher batch output and 200 kW per month in power savings. This is digitisation, not a full twin.
- **AB InBev:** only an academic paper mentioning twins, with no numbers. This is unverified.
- **Anadolu Efes:** nothing public found. This is unverified, so avoid putting claims in its name in the pitch.

**Takeaway for the pitch:** most "six-figure" value claimed is predictive maintenance, which needs sensors that the target plants lack. The cheaply rebuildable part is simulation, bottleneck, capex and scheduling work on logs and passports. Mercedes and Heineken both frame their twins around process simulation before running, and Heineken around energy.

## Sources
- https://resources.sw.siemens.com/en-US/case-study-zahoransky
- https://resources.sw.siemens.com/en-US/case-study-schwabische-werkzeugmaschinen
- https://blogs.sw.siemens.com/tecnomatix/introduction-to-plant-simulation-how-to-increase-productivity-up-to-40-percent/
- https://blogs.sw.siemens.com/tecnomatix/new-efficiencies-in-manufacturing-with-iot-as-a-service-and-production-simulation/
- https://documentation-insightshub.sws.siemens.com/MindSphere/apps/insights-hub-oee/introduction.html
- https://news.microsoft.com/2024/10/24/siemens-and-microsoft-scale-industrial-ai/
- https://group.mercedes-benz.com/company/production/production-network/mo360-data-platform.html
- https://group.mercedes-benz.com/company/production/procuction-network/opening-factory-56.html
- https://www.nasdaq.com/press-release/mercedes-benz-and-microsoft-collaborate-to-boost-efficiency-resilience-and
- https://news.microsoft.com/es-xl/mercedes-benz-y-microsoft-colaboran-para-impulsar-la-eficiencia-la-resiliencia-y-la-sustentabilidad-en-la-produccion-de-automoviles/
- https://blogs.nvidia.com/blog/mercedes-benz-ev-nvidia-omniverse-generative-ai/
- https://news.siemens.com/de-de/siemens-x-mercedes-benz-digital-energy-twin/
- https://consumergoods.com/heineken-marrying-digital-twins-operational-data-reduce-energy
- https://www.rcrwireless.com/?p=398166
- https://www.siemens.com/global/en/markets/food-beverage/breweries.html
- https://arxiv.org/pdf/2508.18452
- https://www.nvidia.com/en-us/customer-stories/bmw-group-develop/
- https://blogs.nvidia.com/blog/foxconn-digital-twin-ai
- https://blogs.nvidia.com/blog/foxconn-blackwell-omniverse/
- https://www.aveva.com/en/perspectives/success-stories/votorantim
- https://www.aveva.com/content/dam/aveva/documents/perspectives/success-stories/SuccessStory_AVEVA_PETRONAS_21-10-v1.pdf.coredownload.inline.pdf
- https://nucleusresearch.com/?p=37578
- https://www.capterra.co.uk/software/212395/thingworx
- https://gevernova.com/software/customer-stories/global-paper-manufacturer-saves-millions-with-proficy-mes
- https://www.ge.com/digital/lp/driving-enterprise-performance-manufacturing-data-webinar
- https://www.plantautomation.com/doc/rockwell-automation-digital-twin-technology-accelerates-project-delivery-cuts-costs-brazil-based-falcare-industrial-equipment-0001
- https://www.packworld.com/trends/digital-transformation/article/22955338/how-cpgs-are-boosting-oee-and-speed-with-digital-twins
- https://simio.com/resources/white-papers/Identifying-Cost-Reduction-and-Performance-Improvments/simio-deloitte-consulting
- https://www.autodesk.com/customer-stories/timken-flexsim-story
- https://www.autodesk.com/customer-stories/easley-rivers-industrialized-construction-flexsim-story
- https://www.casestudies.com/company/flexsim-software/case-study/how-skarnes-inc-validated-an-impactful-system-change-using-simulation
- https://www.informs.org/ORMS-Today/OR-MS-Today-Software-Surveys/Simulation-Software-Survey/Page-8
- https://checkthat.ai/brands/anylogic/pricing
- https://www.capterra.com/p/114609/SIMUL8-Professional/pricing/
- https://www.casestudies.com/company/sight-machine
- https://www.entrepreneur.com:443/science-technology/how-this-manufacturer-used-data-to-increase-efficiency-and/271925
- https://www.cognite.com/en/customer-stories/dataops-oil-gas-siemens-condition-monitoring
- https://www.casestudies.com/company/cognite/case-study/how-data-helped-aker-bp-and-framo-revamp-maintenance-routines-and-reduce-emissions
- https://www.ansys.com/news-center/press-releases/02-12-19-ansys-twin-builder-empowers-organizations-optimize-product-operations
- https://azure.microsoft.com/pricing/details/digital-twins/
- https://www.trustradius.com/compare-products/azure-digital-twins
- https://aws.amazon.com/iot-twinmaker/pricing
- https://www.efeso.com/client-results/digital-twin-production-capacity-optimization/
- https://www.zoro.com/resourcehub/digital-twins-for-manufacturers-a-guide-for-mid-size-teams/
- https://www.automationworld.com/analytics/article/22249762/digital-twin-application-considerations
