# Kazakhstan SME manufacturing context

- Round: 1
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 8, ToolSearch × 1
- Duration: 47 s
- Started: 2026-12-02T10:43:26.647Z

## Prompt given to the agent

```text
Research task (search in Russian and English) for a hackathon team building a "lite digital twin" web portal for small/medium manufacturers in Kazakhstan (precast concrete/paving tiles, metal fabrication, flour mills), who keep records in Excel and paper and have no sensors/SCADA/MES.

Find and summarize:
1. Kazakhstan manufacturing SME landscape: number of SMEs in manufacturing, share digitized/automated, productivity gap, state programs (QazIndustry, model digital factories, Industrial AI roadmap, Damu, co-financing of digitalization) and whether SMEs actually get them.
2. Electricity: industrial tariffs in Kazakhstan 2025–2026, differentiated day/night (zone) tariffs for legal entities (e.g., Astana-ERC, Alatau Zharyk), how SMEs get them, recent tariff increases. Also ASKUE metering.
3. Typical pain points of such plants: defects, downtime, energy share in cost, maintenance by engine hours, 1C:Enterprise usage for accounting; any local vendors of MES/digital twins (e.g., Zyfra, 1C:MES, local integrators) and their price levels.
4. Who the realistic buyer is (owner/director, chief engineer) and what would convince them (payback, losses in tenge).

Return a concise report (max 700 words) with concrete numbers and a Sources list of URLs. Flag anything uncertain. Do not write any code or files.
```

## Report handed back (verbatim)

RESEARCH REPORT (quick pass: 8 web searches, snippets only, no page fetches; many gaps flagged)

1. SME LANDSCAPE
- Active SMEs: 2,071.7k (1 Jan 2025), 2,176.4k (1 Oct 2025), up 6.4% year on year. Employed in SMEs: 4.52M. Structure: sole proprietors 69.7%, small legal entities 17.5%, farms 12.6%, medium legal entities only 0.2% (BNS). SME output Jan-Sep 2025: 73.2 trn KZT.
- NOT FOUND: number of SMEs in manufacturing, the manufacturing share, and the SME productivity gap. Get these from the BNS tables "Валовая добавленная стоимость МСП" at stat.gov.kz. I would not quote a number I haven't seen.
- Digitization (BNS 2025): 21.2% of manufacturing firms use digital solutions. Cloud use is 6.4% (down from 11.7% in 2024). Big-data analytics is 2.8%. BNS counted IoT for the first time in 2025. This is a good "only 1 in 5" pitch stat, but it covers all firm sizes.
- Manufacturing output was above 24 trn KZT in 10 months of 2025 (about +6%). Reported state financing: 116 projects, 700 bn KZT over 3 years.
- State programs: QazIndustry runs "model digital factories" (MCF), webinars, pilots and recommendations (23 digitalization recommendations and 14 webinars last year). It reimbursed more than 1.4 bn KZT of enterprise costs last year, mostly technological equipment including digital solutions. One release says 148.6 mn KZT of applications were approved year to date. The Industrial AI roadmap 2025-26 and the ERG MES case target large enterprises.
- Flag: I found NO co-financing terms (compensation share, limits, SME eligibility). Damu was not covered. The totals are tiny against about 2M SMEs, so SMEs probably get little. That is my inference and is unverified.

2. ELECTRICITY
- Astana (Astana-RЭК): the cap price for business was 31.18 KZT/kWh excl. VAT (set May 2025). A proposal of 35.07 KZT/kWh from 5 June 2026 (+12.5%) was reported. I could not confirm it was approved. Older figures (24.67 and 27.67 KZT) conflict with each other and come from other periods.
- Almaty / Alatau Zharyk: cap price from 1 Sep 2025 was 34.31 KZT excl. VAT (38.43 incl. VAT). Non-household commercial tariff from 1 Oct 2025 was 36.70 KZT/kWh. I found no confirmed 2026 figure.
- Rough business tariff range: about 31-38 KZT/kWh, rising 10-30% a year in some cities (one headline mentions +30% in Astana in 2025, unverified).
- Zone (day/night) tariffs: the rules on differentiation by time zone exist for both individuals and legal entities. They were introduced in 2011. A 2009-14 analysis showed night consumption rose only 0.5%. Almaty equalized day and night rates for legal entities from 1 March 2018. I found NO current night rate and no procedure for SMEs to get zone tariffs. ASKUE metering requirements were not found. Check the current "Правила дифференциации" and ask the local supplier. Zone tariffs are probably unavailable or unattractive in many regions, so build the twin's load shifting as a "what-if" scenario with an editable tariff rather than a promised saving.

3. PAIN POINTS AND VENDORS
- Energy share of cost: NOT FOUND for precast concrete, metal or flour mills. A cement analysis cited electricity cost +27% (2020-21). A frozen-sand note on precast winter production came from a Ukrainian source, so ignore it as Kazakh evidence.
- Defects, downtime, engine-hour maintenance and 1C usage: no Kazakh SME sources found. Treat these as team assumptions to validate in interviews. From general knowledge (unverified), 1C is the de facto accounting standard in KZ SMEs.
- Vendors and case numbers (all large-enterprise, press-release claims, not independently verified):
  - ERG MES (Aktobe and Aksu ferroalloy plants, Kazakhstan Electrolysis Plant, Donskoy GOK): overheating downtime cut 75%, effect about 1.5 bn KZT in a year.
  - The Aktobe ferroalloy plant digital twin cost over 5 bn KZT in digital transformation over 5 years.
  - Zyfra and 1C:MES: NO Kazakhstan-specific information or prices found. Do not invent price levels. Large MES projects clearly run to billions of KZT, so a lite twin priced in the hundreds of thousands to low millions of KZT per year would sit in an empty niche (positioning inference).

4. BUYER AND PROOF
- No Kazakh primary source on buyer personas. Inference: the owner/director decides (most SMEs are owner-run), the chief engineer or chief technologist is the user and influencer, and the accountant holds the data in Excel and 1C. State support can ease the budget: QazIndustry reimbursement could cover part of the cost, so check the eligibility rules and whether software qualifies.
- What convinces them: tenge losses on the first screen (kWh x tariff, scrap x unit cost, downtime hours x margin per hour), a payback period under 12 months, and a no-sensor start from their own Excel files. Use editable tariff and cost inputs because tariffs differ by city and are rising.

KEY GAPS TO CLOSE BEFORE PITCH
(1) Manufacturing SME count and productivity from BNS. (2) The actual tariff for your demo city, and whether zone tariffs exist. (3) QazIndustry compensation rules. (4) Two or three interviews with plant owners for cost shares and defect rates.

SOURCES
- https://stat.gov.kz/ru/industries/business-statistics/stat-org/publications/306674/
- https://www.24.kz/ru/news/social/729930-kolichestvo-subektov-msp-v-kazakhstane-uvelichilos-na-6-4
- https://www.inbusiness.kz/ru/last/bolee-21-promyshlennyh-predpriyatij-kazahstana-pereshli-na-cifrovye-tehnologii
- https://24.kz/ru/news/economyc/743012-obem-proizvodstva-v-obrabatyvayushchej-promyshlennosti-prevysil-kzt24-trln
- https://24.kz/ru/news/economyc/744664-industrialnoe-razvitie-kazakhstana-tsifrovizatsiya-ii-i-novye-proizvodstva
- https://kapital.kz/tehnology/118299/qazindustry-rasshirit-spisok-model-nykh-tsifrovykh-fabrik.html
- https://kazpravda.kz/n/industriya-na-ii-volne/
- https://www.gov.kz/memleket/entities/mps/press/news/details/992862?lang=ru
- https://digitalbusiness.kz/2026-03-05/kazahstanskie-zavodi-poluchayut-keshbeki-posle-vnedrenii-ii-resheniy/
- https://www.gov.kz/memleket/entities/mps/press/news/details/1154511?lang=ru
- https://inbusiness.kz/index.php/ru/last/ii-prines-milliardy-cifrovizaciya-zavodov-rk
- https://www.kazpravda.kz/n/ii-i-cifrovye-dvoyniki-kak-moderniziruyut-proizvodstvo-na-aktyubinskom-zavode-ferrosplavov
- https://finratings.kz/news/3410-v-astane-izmenilis-tarify-na-elektroenergiiu/
- https://bes.media/amp/elektroenergiya-v-astane-mozhet-podorozhat-na-125-e260f5/
- https://digitalbusiness.kz/2025-04-17/na-30-podorozhaet-svet-v-astane-kogda-budut-novie-kvitantsii/amp/
- https://digitalbusiness.kz/2025-10-01/chto-podorozhaet-v-kazahstane-s-1-oktyabrya-2025-goda/
- https://en.tengrinews.kz/laws_initiatives/electricity-tariffs-to-rise-in-kazakhstan-starting-august-1-268865
- https://inbusiness.kz/ru/last/v-almaty-uravnyali-dnevnye-i-nochnye-tarify-na-elektroenerg
- https://www.gov.kz/memleket/entities/krem/press/news/details/901422?lang=ru
- https://parlam.kz/en/mazhilis/News/GetFile/f03167b476d84a2d87f002f24a3a9a3d?ext=.pdf
