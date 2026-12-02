# Global market: lite twins and startups

- Round: 1
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 10, ToolSearch × 1
- Duration: 50 s
- Started: 2026-12-02T10:43:26.645Z

## Prompt given to the agent

```text
Research task for a hackathon team building "Digital Twin Lite": a web portal where a small/medium factory (Kazakhstan; concrete products, metalworking, flour milling) digitizes production manually in 15 minutes from Excel shift logs, PDF equipment passports and power bills (no sensors), gets exact loss calculations in local currency, AI recommendations, a What-If simulator, and later upgrades to live IoT sensors (Pro tier).

Research the GLOBAL market of products/startups solving "factory visibility / digital twin / OEE / loss analysis for SMEs", especially low-cost, sensor-light or no-sensor approaches. Cover at least: Guidewheel, MachineMetrics, Tulip, MaintainX, Augury, Sight Machine, Amper, Oden Technologies, Siemens Industrial Copilot, plus any startups (2024–2026) doing LLM/agent copilots for factories or digitizing paper/Excel shift logs. Use web search.

For each: who the user is, what data they need (sensors? manual?), onboarding time, how they price, the core screens/metrics they show (OEE, downtime reasons, energy, cost), what AI does, and one idea we should copy.

Then answer: (1) Is anyone doing "twin from Excel/paper, no hardware"? (2) What are the 3 most-copied UX patterns? (3) What is the clear gap our product can own?

Return a concise report (max 700 words), a comparison table, and a Sources list of URLs. Mark vendor-reported numbers as such. Do not write any code or files.
```

## Report handed back (verbatim)

**Research report: global market for factory visibility, OEE and loss analysis for SMEs (as of Dec 2026)**

Caveat: I ran about 10 searches. Pricing figures come from third-party listings and are often conflicting or dated. I mark vendor-reported items "(V)". Sight Machine and Oden returned almost nothing specific, so those rows are from general knowledge and flagged "(unverified)". Please verify before using any of this in a pitch.

**Comparison table**

| Product | User | Data needed | Onboarding | Pricing | Core screens | AI | Idea to copy |
|---|---|---|---|---|---|---|---|
| Guidewheel | Mid-size and small plants | Clip-on current sensor on the power cable, no PLC integration (V) | "Instant", days (V). Reviewers say reason-code design and training still take effort. | Own page says from $25k/yr (V). Third-party sites cite $15k/yr for 10 machines (unconfirmed). | OEE, runtime/downtime, output, downtime reasons | Edge AI infers machine state (V) | Infer machine state from the power signal. Our power-bill and passport inputs echo this without hardware. |
| MachineMetrics | CNC and discrete shops | Machine data connection (edge device) | "Days not months" (V). G2 reviewers mention a learning curve. | Quote only. Base offer reportedly up to 13 machines. | OEE, downtime categories, job match | Max AI for shift handover and alarms, auto-categorised downtime (V) | AI shift-handover summary |
| Tulip | Frontline operations teams, no-code apps | Manual operator input plus device connectors | Weeks | About $100–250 per interface per month. Sources conflict, some data is from 2024. | Operator apps, dashboards | AI Composer turns PDFs into apps (launched Apr 2025). It costs 10 credits per PDF page. | PDF-to-structure ingestion. This matches our equipment passport use case. |
| MaintainX | Maintenance teams | Manual work orders from a mobile app | Fast | Per user: $20–65 per month. CoPilot is an Enterprise add-on. | Work orders, assets, checklists | Manual search, troubleshooting, summaries | Free tier for requesters, which drives bottom-up adoption |
| Augury | Large enterprises (PepsiCo, Colgate) | Vibration and ultrasonic sensors | Months | Quote only. Raised $75M at a $1B+ valuation in Feb 2025. | Machine health | Predictive AI | Pro-tier story: sensors add predictive value later |
| Sight Machine (unverified) | Large enterprises | OT/IT data lake | Months | Quote only | Production analytics | Factory AI copilot | Natural-language "why did yield drop?" questions |
| Amper | Precision shops with 10+ machines | Plug-in IoT devices, no PLC work | Days | G2: $30k/yr Basic, $50k/yr Essentials. Capterra: $75–100 per machine. These conflict. | OEE, scheduling, jobs | Insights | Tiered packaging by site size |
| Oden (unverified) | Process manufacturers (plastics, extrusion) | Process data and adapters. The 2018 TechCrunch piece describes a plug-in device. | Weeks | Quote only. Last raised $28.5M in 2024. | Live process analytics | Recommendations | Show the cost of each deviation |
| Siemens Industrial Copilot | Siemens-ecosystem enterprises | PLC and engineering data | Months | Enterprise licence | Operator and maintenance assistant | Explains error codes. AI agents announced May 2025. Pilot 25% less reactive maintenance time (V). | Translate machine messages into plain language |
| Evocon | Small and mid-size manufacturers | Sensors, with manual entry apparently possible (not confirmed) | Days | From about €159–209 per machine per month | OEE, downtime reasons | Light | Per-machine pricing that SMEs understand |

**2024–2026 startups (all vendor-reported, not verified for SME fit)**
- **Procense** (US, $1.5M seed, Sep 2025): LLM tools that digitize paper processes "in minutes" (V). This is the closest to our idea.
- **Azumuta** (Belgium, €8M, Nov 2025): AI work instructions for plants still on paper and spreadsheets.
- **Squint** ($40M Series B, Aug 2025): captures operator knowledge and helps with troubleshooting.
- **Quindi** (Italy, €525K seed, Dec 2024): a production copilot.
- **Bolo AI** ($8.1M, Jun 2025): aimed at heavy industry.

**Answers**

1. **Is anyone doing a twin from Excel or paper with no hardware?** I found no one doing it as a full product. Procense and Azumuta digitize paper processes, but they focus on work instructions and process capture. They don't produce loss calculations in local currency or a What-If simulator. Evocon may allow manual entry, but I couldn't confirm it. Guidewheel, Amper and MachineMetrics all start with hardware, at roughly $15–50k a year. I only checked a limited set of vendors, so treat "no one" as "none found".

2. **Three most-copied UX patterns.**
   - An OEE dashboard with Availability, Performance and Quality.
   - A downtime Pareto by reason code, with operators or supervisors tagging the reason.
   - A shift or handover view, with an AI-written summary and alerts that push to a phone.

3. **The gap we can own.** Today, getting visibility means buying hardware and an annual contract, and most tools stop at OEE percentages. Our opening:
   - **Start from files they already have.** Excel shift logs, PDF passports and power bills, with no sensors and a 15-minute setup.
   - **Show losses as money.** Output is the exact cost in tenge (KZT), not an OEE percentage.
   - **Add a What-If simulator.** None of the vendors I found offers one for SMEs.
   - **Cover the local market.** Support Russian and Kazakh, KZT tariffs, and concrete, metalworking and milling.
   - **Offer a sensor upgrade path.** Pro-tier IoT is the same path Guidewheel and Amper sell as their entry point. We would offer it as the later step.
   - **Price low.** Competitors start at roughly $15–50k a year. Our Lite tier could be far below that.

**Sources**
- https://www.guidewheel.com/lp/oee
- https://www.rfp.wiki/vendors/guidewheel
- https://aws.amazon.com/marketplace/pp/prodview-ulq6ggds456oe
- https://www.capterra.com/p/159410/MachineMetrics/
- https://www.g2.com/products/machinemetrics
- https://tulip.co/press/ai-composer-announcement/
- https://support.tulip.co/docs/tulip-ai-usage-and-pricing.md
- https://www.g2.com/products/tulip-interfaces-tulip/pricing
- https://getmaintainx.com/pricing
- https://facilio.com/blog/maintainx-pricing/
- https://techcrunch.com/2025/02/19/augury-raises-73m-on-a-1b-valuation-for-ai-to-detect-malfunctions-in-factory-machines
- https://www.businesswire.com/news/home/20250311039063/en
- https://www.g2.com/products/amper/pricing
- https://www.capterra.com.au/software/1013113/amper
- https://www.getapp.com/all-software/a/amper/
- https://techcrunch.com/2018/07/02/oden-technologies/
- https://www.cbinsights.com/company/oden-technologies/alternatives-competitors
- https://press.siemens.com/global/en/pressrelease/siemens-introduces-ai-agents-industrial-automation
- https://www.arcweb.com/node/159891
- https://www.capterra.com/p/187341/Evocon
- https://iconnect007.com/article/146886/procense-raises-15m-in-seed-funding-to-accelerate-aipowered-manufacturing/146883/ein
- https://roboticsandautomationnews.com/2025/11/14/azumuta-raises-e8-million-to-accelerate-digitalization-and-ai-supported-work-instructions-in-manufacturing/96602
- https://builtin.com/articles/squint-raises-40m-series-b-20250818
- https://tech.eu/2024/12/05/quindi-raises-525-000-seed-for-smart-manufacturing-production-co-pilot/
- https://siliconangle.com/2025/06/11/bolo-ai-raises-8-1m-build-ai-driven-operating-system-heavy-industries
