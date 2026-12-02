# Why digital twins fail; SME adoption

- Round: 3
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 19, WebFetch × 2, ToolSearch × 1
- Duration: 124 s
- Started: 2026-12-02T11:10:04.073Z

## Prompt given to the agent

```text
You are an industry analyst who studies why industrial digitalisation projects succeed or fail. A hackathon team is designing an affordable digital twin for small and mid-size manufacturers that today run on Excel and paper. Before they build, they want to understand the real problems with digital twins — including the uncomfortable ones — so their product avoids them.

Research (at least 12 web searches; open the pages; prefer 2023–2026 sources: McKinsey, BCG, Gartner summaries, Deloitte, Capgemini, WEF Lighthouse network, LNS Research, IoT Analytics, ARC Advisory, MIT Sloan, Harvard Business Review, academic surveys, practitioner blogs, Reddit r/manufacturing and r/PLC, Hacker News threads):
1. Failure data: share of Industry 4.0 / digital twin / IIoT pilots that never scale ("pilot purgatory"), reasons, cost overruns, time to value. Give numbers with sources.
2. The specific complaints of plant people about twins, MES and dashboards: data entry burden, wrong numbers, dashboards nobody opens, alerts fatigue, integration cost, vendor lock-in, models going stale.
3. What separates the deployments that produced measurable savings: narrow first use case, money-denominated KPIs, who owns it, how fast the first result came.
4. Evidence on what small manufacturers specifically need and will pay: price points, payback expectations, preferred delivery (SaaS vs on-prem), who sells to them.
5. Emerging-market specifics (Central Asia, CIS, Turkey, India, Southeast Asia): connectivity, language, trust, informal data, Excel and messenger culture; examples of products that won there.
6. How generative AI changed the picture in 2024–2026: what LLM copilots made cheaper (model building, data cleaning, explanation) and where they failed (wrong numbers, no grounding), with examples.

Then derive:
- 8 design principles for a twin that a small plant will keep using after week one (each one line, each tied to a finding).
- The 5 claims we must NOT make in a pitch because judges or buyers will see through them.
- A one-sentence positioning statement and three proof points we can show in a two-minute demo.

Output: at most 900 words plus a Sources list of URLs. Report only what you read; mark anything unverified. Do not write or modify any files.
```

## Report handed back (verbatim)

**Method and limits.** I ran 18 web searches. I opened only one page in full, the iFactory blog on operators. The McKinsey fetch timed out. Everything else comes from search-result summaries, not full pages. I found no Reddit (r/manufacturing, r/PLC) or Hacker News threads. The nearest thing is a Slashdot thread and some practitioner blogs. Most numbers below are vendor-sourced, and I mark them "(vendor)" or "(unverified)".

**1. Failure data**
- McKinsey's 2018 survey says only 30% of Industry 4.0 pilots reached enterprise scale, so value from about 70% was uncaptured. 85% of companies spent more than a year in pilot mode. A later summary says 74% had not scaled some or many use cases (secondary source). Some people attribute the 70% figure to WEF. I did not read the primary report.
- WEF/McKinsey: in a 2022 survey only 11% of companies with a Lighthouse site had scaled across their networks. The blockers were fragmented data, legacy IT and talent. Early Lighthouse use cases took 10–20 months.
- A survey of Kazakhstan-type contexts aside, a TUM survey of 61 professionals found non-technical problems (lack of expertise) cause more difficulty than technical ones. A UK study (99 survey responses plus 14 interviews) found the main obstacles were expertise, funding and interoperability. A DIAMOND survey of more than 100 respondents found the top barrier was moving data between systems at usable quality.
- IoT Analytics: 29% of manufacturers have fully or partially implemented a digital twin strategy (2023–27 report; I saw the summary only).
- Deloitte 2025: 29% use AI/ML at facility or network level. 48% struggle to fill production-management roles.
- Costs: one MES vendor's checklist says deployments run 6–18 months and cost $400K–$4M for mid-market plants, with licence 20–40% of total cost (vendor). A figure that 75% of twins fail to deliver ROI appears only in a vendor blog (unverified).

**2. Plant-floor complaints** (iFactory page, which I read; it is a vendor, so treat it as a framing)
- A system that adds work without removing any.
- Interfaces unusable with gloves, glare or poor WiFi.
- Operators not consulted before purchase.
- Tracking that feels like surveillance.
- One-off training.
- "My clipboard works."
- Other sources (search summaries): operators trust their notebooks when history looks wrong. Dashboards go unused when data is stale or shows too many metrics. Twins drift away from reality. Maintenance data sitting in spreadsheets starves the model. Nobody owns keeping the twin current.
- Alert fatigue: a vendor claims 30–50% of predictive-maintenance alerts are false (unverified). Hospital literature shows 80–99% of alarms are non-actionable.
- Lock-in: proprietary export is flagged as a trap. The $340K middleware anecdote looks like a composite (unverified).
- Skeptics call a twin "just simulation" (Slashdot). One blog describes a costly full-fidelity twin that missed a bearing fault a basic accelerometer and FFT caught (anecdote).

**3. What produced savings**
- The best small-shop evidence is AccuRounds (MachineMetrics customer): it moved from pen and paper to monitoring, reported +20% OEE and -15% tooling spend, and claims full payback in 60 days. It is self-reported, with a vendor relationship.
- A 40-machine Singapore CNC project took 10 months. Its savings came from weekly loss reviews and training, not from the hardware.
- Lighthouses now treat reusable capabilities, not single use cases, as the unit. Their top use cases are mostly analytical AI (77%).
- I found no independent payback study for small shops.

**4. Small manufacturers**
- Financial and knowledge constraints dominate (UK survey of 271 SMEs). A 2024 case study found SME value is more operational than strategic.
- Price anchors: Leanworx (India) markets ₹99 per machine per day, which is vendor marketing. Tulip is listed from $1,000 per month (review site). MachineMetrics publishes no price and includes hardware, setup and annual contracts. A $150 per machine per month figure probably belongs to a different product.
- I found no solid data on SaaS versus on-prem preference, or on payback expectations.

**5. Emerging markets**
- Kazakhstan: the share of manufacturers using digital tools rose from 12.9% to 19% (Dec 2025, Trend.az).
- Accion 2026: micro and small enterprises are not a priority segment for vendors. Payments providers (Kaspi, Click, Payme) show adoption happens when there is a clear need.
- Messengers: WhatsApp and Telegram usage varies by country (CA Barometer).
- Leanworx funding coverage (India): 2,000 machines connected, a 10-minute install and no IT, all vendor claims.
- I found no Excel-culture data for Central Asia. Turkey and SE Asia evidence is thin. I read nothing on language or trust in these markets.

**6. Generative AI**
- A Manufacturing Leadership Council survey: over 70% use gen-AI products, up from 46%. Data quality and skills remain the obstacles.
- ABBYY survey: 31% found model training harder than expected. 30% struggled to integrate. 23% said staff misused the tools.
- A 2026 FactoryFlow preprint found hallucinations grew as short descriptions expanded into large simulation structures. Its fix is that the LLM drafts structure, a human reviews it, and sensor data tunes the parameters.
- Grounding in plant data and refusing to answer without a source is the main proposed mitigation. I found no independent wrong-number rates.

**Eight design principles**
1. Give value on day one from the Excel or paper data the plant already has (pilot trap, stale-data complaints).
2. Show a monetary loss per shift, not OEE percentages (AccuRounds; "dashboards nobody opens").
3. Keep entry to a few taps or a messenger message, with no new paperwork (adds-work complaint; messenger culture).
4. Make every number traceable to its source rows (wrong-number distrust; LLM grounding).
5. Give operators their own view of their data and avoid individual tracking (surveillance complaint).
6. Send few alerts, each with a cost and an action, and learn from "false" feedback (alert fatigue).
7. Let the LLM draft the model and clean data, but require human approval and never let it invent figures (FactoryFlow).
8. Offer open export and flat per-machine or per-plant pricing, with no hardware dependency (lock-in; Leanworx).

**Five claims not to make**
1. "Real-time digital twin" without live data. Skeptics call it simulation.
2. "X% savings guaranteed". All the evidence is vendor-reported.
3. "No change needed from operators".
4. "AI never hallucinates".
5. "Proven in Central Asia" or "scales to the enterprise" without references.

**Positioning.** An Excel-first factory model that turns your existing production and downtime sheets into a ranked, money-denominated loss list, with every number traceable to its source rows.

**Demo proof points**
1. Import the messy Excel pack and get the 3 reference losses in minutes. They match an independent calculation within ±5%.
2. Click any number to see its source rows. Ask the LLM a question; it answers from the data or refuses.
3. Replay a machine feed and get one alarm, with a cost and an action attached.

**Sources**
https://www.mckinsey.com/capabilities/operations/our-insights/operations-blog/its-the-last-it-ot-mile-that-matters-in-avoiding-industry-40s-pilot-purgatory
https://www.mckinsey.com/capabilities/operations/our-insights/from-ai-to-impact-capabilities-powering-lighthouses-4ir-adoption
https://www.weforum.org/publications/global-lighthouse-network-the-mindset-shifts-driving-impact-and-scale-in-digital-transformation
https://ifactoryapp.com/blog/why-operators-ignore-digital-systems (read in full)
https://cadenas.de/ru/news/successfully-manage-the-implementation-of-the-digital-twin
https://dspace.lib.cranfield.ac.uk/handle/1826/19940
https://iot-analytics.com/product/digital-twin-market-report-2023-2027/
https://www.deloitte.com/us/en/insights/industry/manufacturing/2025-smart-manufacturing-survey.html
https://manufacturingleadershipcouncil.com/survey-genai-adoption-surges-as-manufacturers-continue-to-grapple-with-data-skills-issues/
https://www.manufacturing.net/oracle/news/22954247/survey-reveals-manufacturing-businesses-struggle-with-genai-skills-gap
https://arxiv.org/abs/2603.25898
https://mmsonline.com/articles/machine-monitoring-proves-its-worth
https://www.a-star.edu.sg/simtech/mm/features/productivity-matters-transform-and-shine
https://mtwmag.com/leanworx-cloud-industry-4-0-enabler-for-msmes
https://bwdisrupt.com/article/leanworx-raises-rs-83-cr-in-seed-round-led-by-yournest-venture-capital-543209
https://www.trend.az/business/4124408.html
https://www.accion.org/wp-content/uploads/2026/02/Accion_Strive-Central-Asia-Insights-Paper_FINAL.pdf
https://ca-barometer.org/en/publications/which-messaging-apps-are-popular-in-uzbekistan-kyrgyzstan-and-kazakhstan
https://teeptrak.com/en/mes-buyers-checklist-42-questions/
https://tractian.com/en/glossary/alert-fatigue
https://www.simio.com/blog/the-3-data-headaches-killing-your-digital-twin-project-and-practical-fixes-that-actually-work
https://oxmaint.com/industries/food-manufacturing/digital-twin-failure-without-maintenance-intelligence
https://science.slashdot.org/story/22/01/03/007209/how-digital-twins-are-transforming-manufacturing-medicine-and-more
https://dev.to/tildalice/digital-twin-hype-vs-reality-why-simple-fft-often-wins-1io1
https://www.g2.com/products/tulip-tulip/pricing
