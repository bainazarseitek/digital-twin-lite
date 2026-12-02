# Customers, market size and willingness to pay

- Round: 4
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 20, WebFetch × 16, ToolSearch × 1
- Duration: 144 s
- Started: 2026-12-02T11:13:54.576Z

## Prompt given to the agent

```text
You are a market analyst preparing the customer and willingness-to-pay section of a product case. Product: "QazTwin Lite", a web application that gives small and mid-size manufacturers in Kazakhstan a lite digital twin built from files they already have (Excel shift logs, PDF equipment passports, electricity bills): it shows losses in tenge, the bottleneck, a What-If simulator and, in a paid Pro tier, live alarms from low-cost sensors. Planned pricing hypothesis: Lite free, Pro about 39 000 ₸ per month per plant. The reference customer is a 16-person paving-tile plant with revenue of about 145 million ₸ per month that loses about 1 million ₸ per month to defects and energy waste.

Answer with evidence: WHO are the customers, HOW MANY are there, and WILL THEY PAY AND USE IT?

Research in Russian and English. Run at least 15 web searches and OPEN the pages (do not rely on search summaries); prefer primary sources: Bureau of National Statistics of Kazakhstan (stat.gov.kz) tables on the number of active enterprises in manufacturing ("обрабатывающая промышленность") by size (малые, средние, крупные) and by sub-industry (building materials / "прочая неметаллическая минеральная продукция", metal products, food, including flour milling), their output and employment; Atameken; Damu fund; QazIndustry; Ministry of Industry; EBRD, World Bank Enterprise Surveys (Kazakhstan 2019/2024), OECD SME Policy Index for Central Asia; Mastercard/KPMG Kazakhstan SME report 2026; Kaspi, Halyk and Forte business ecosystems; 1C Kazakhstan, Bitrix24, amoCRM, MoySklad, iiko, Kaspi Business price lists (what Kazakh SMEs already pay per month for software); local industrial software vendors and their prices.

Deliver:
1. Market size, bottom-up: number of manufacturing enterprises in Kazakhstan by size class and by the three target sub-industries; a defensible TAM / SAM / SOM in number of plants and in tenge per year at the hypothesised price; the same logic extended in one line to Uzbekistan, Kyrgyzstan and the wider CIS. Show the arithmetic and cite each input; where a number is missing, say so and give a clearly labelled estimate.
2. Customer segments (3–4), each with: who signs the cheque, typical revenue and headcount, software they already pay for and how much, digital maturity, and how reachable they are (associations, industrial zones, banks, equipment dealers, accountants/1C franchisees).
3. Willingness to pay: every piece of evidence you can find on what SMEs in Kazakhstan/CIS pay for B2B software and for energy audits, maintenance contracts or consultants (a consultant-led energy audit or lean project is the real competitor); survey data on barriers (cost, skills); price points of comparable tools in emerging markets (e.g. India's Leanworx per-machine pricing, Turkish and Russian OEE tools). Conclude with a price range that the evidence supports and what would make 39 000 ₸/month an easy yes or a no.
4. Willingness to use: adoption evidence for digital tools among Kazakh SMEs (share using cloud, CRM, e-invoicing, Kaspi), what drove adoption there, and the three biggest reasons a plant would churn after month one.
5. Go-to-market: the two cheapest channels to reach the first 20 plants, state support that could subsidise the customer (QazIndustry reimbursement of digitalisation costs, Damu, industrial development fund) with eligibility facts, and the single metric to track.
6. A verdict in five lines: is there a real market, how big, what is the riskiest assumption, and how to test it in one week with ten phone calls (write the three questions to ask).

Mark every figure as [primary], [secondary] or [estimate]. Output at most 1 000 words plus a Sources list of URLs. Do not write or modify any files.
```

## Report handed back (verbatim)

**QazTwin Lite: customers and willingness to pay (Kazakhstan)**

Tags: [primary] means the page itself, [secondary] means press or vendor material, [estimate] is mine. No stat.gov.kz table was published by manufacturing size and sub-industry, so the counts below come from press reports of Bureau of National Statistics (БНС) data. I ran about 22 searches and opened about 14 pages. The Mastercard/KPMG PDF, 1C prices, and G2 blocked the fetch (403/429). I did not retrieve World Bank Enterprise Survey, OECD, EBRD or Atameken figures.

**1. Market size (bottom-up)**
- Active manufacturers: small 22.2k, medium about 500, large about 255, so about 23.0k in total [secondary: InBusiness, citing БНС, 2025]. Small firms are over 95% of the count.
- Sub-industries (2025):
  - Food: 3.6k [secondary].
  - Building materials: more than 1.4k, 85% small, 40k jobs. This is from 2014 [secondary, outdated]. I estimate about 1.8k today, because the sector grew 6.4% in the latest year [estimate].
  - Metal products: count not found. I estimate about 2.5k [estimate].
  - Together the three are about 7.9k plants [estimate].
- TAM is all 23.0k manufacturers × 39 000 ₸ × 12 (468 000 ₸ per plant per year) = **10.8 bn ₸/yr** (about $21M) [estimate].
- SAM is the three sub-industries, restricted to plants with 10 or more staff that keep Excel logs. I assume 35% of 7.9k, so about **2 800 plants and 1.3 bn ₸/yr** [estimate: the 35% is an assumption].
- SOM is 3% of SAM paying Pro within 3 years: **about 85 plants and 40M ₸/yr** (about $80k). The first target is 20 plants, which is 9.4M ₸/yr [estimate].
- Neighbours, same logic:
  - Uzbekistan has 63.9k industrial enterprises, including food 12.8k, non-metallic minerals 9k and fabricated metals 5.2k [secondary, stat.uz]. Applying 35% to those three sectors (27k) gives about 9.5k plants.
  - Kyrgyzstan has 2 129 manufacturers, 118 of them medium [secondary].
  - Central Asia as a whole is therefore about 4× the Kazakh SAM by plant count, before Russia and before price adjustment [estimate].

**2. Segments**

| Segment | Who signs | Size | Software already paid for | Maturity | Reach |
|---|---|---|---|---|---|
| A. Construction-materials micro-plants (tile, blocks, concrete), the reference customer | Owner-director | 10-30 staff, 50-300M ₸/month | Accountant on 1C or an outsourced accountant, Kaspi Pay (1 950 ₸/month [primary]) | Low, Excel and paper | Equipment dealers, industrial zones, Atameken chambers |
| B. Food and flour milling | Owner, or technologist | 20-100 staff | 1C or MoySklad, an accounting system | Low to medium | Sector associations, QazIndustry |
| C. Metal fabrication | Director, chief engineer | 15-80 staff | 1C, drawing software | Medium | Dealers, bank managers |
| D. Medium plants (about 500 firms) | CEO or CFO | 100-250 staff | ERP or 1C Management | Medium | Direct sales only |

Revenue, headcount and software spend are my estimates. The reachability channels are also estimates, and I did not find primary data on 1C franchisee reach.

**3. Willingness to pay**
- Local software prices:
  - Kaspi Pay is 1 950 ₸/month [primary guide.kaspi.kz].
  - MoySklad runs 1 400–9 800 ₽/month, roughly 8–54k ₸ at about 5.5 ₸/₽ [primary vendor page, my conversion]. Its "Проф" tier is 4 100 ₽, about 23k ₸.
  - Bitrix24 is 2 490–13 990 ₽/month [secondary].
  - A 1C Бухгалтерия 8 five-user pack is 181 500 ₸ as a one-off [secondary].
- OEE comparables:
  - Leanworx quotes about ₹99 or $3 per machine per day, conflicting listings [secondary]. For 10 machines that is about $350–900/month.
  - Fabrico's 2026 guide lists GlobalReader at €125 per machine per month, Factbird at $399 per line per month, and Symestic at about $190 per machine per month [secondary].
  - QazTwin Pro at about $78 per plant is 5-20× cheaper than hardware-based OEE.
- Energy audits: they cost 10–30% of annual energy spend [secondary, weak]. Only 535 large registry entities have done the mandatory audit [secondary]. The EBRD grant covers up to €10k [secondary, old]. Consultants therefore cost hundreds of thousands of tenge per engagement.
- Barriers: 94% of SMEs cite implementation cost and 83% cite a shortage of IT specialists [secondary, KPMG/Mastercard 2026]. Only 1 in 5 SME needs is met by existing offers [secondary].
- Supported price range: **15 000–45 000 ₸/month**. 39 000 ₸ is 3.9% of the reference plant's 1M ₸ monthly loss.
  - It is an easy yes if the first upload shows a loss in tenge of at least 10× the price. Payment should be by Kaspi or invoice, with no hardware, and the owner should see the saving, not the accountant.
  - It is a no if the numbers are not trusted, if sensors must be bought, or if Lite already satisfies the owner.

**4. Willingness to use**
- Large and medium manufacturers' digitalisation rate was 21.2% in 2025, up from 4.8% in 2019. Cloud use fell from 11.7% to 6.4%, IoT is 4.5%, and big data is 2.8% [secondary, БНС].
- About 75% of SMEs use e-signature and online banking, over half use online accounting, and about 50% sell on marketplaces [secondary, KPMG].
- Adoption was driven by state mandates (e-invoicing, e-signature) and by tools tied to payments or sales (Kaspi, marketplaces). Tools without that tie, such as cloud and analytics, stay low.
- Three churn reasons after month one [estimate]:
  1. Shift logs stop being re-uploaded, so the numbers go stale.
  2. Estimated losses are not trusted, or no action follows from them.
  3. The Pro alarms need sensors and hardware that the plant did not budget for, and the foreman resists.

**5. Go-to-market and subsidy**
- Two cheapest channels:
  1. QazIndustry and Atameken webinars and industrial-zone management companies. QazIndustry already runs digital webinars and pilots [secondary].
  2. Paving-tile and block equipment dealers plus outsourced accountants and 1C partners, who each hold a list of plants. Both are free to start [estimate].
- Subsidy:
  - QazIndustry reimburses 40–50% of costs for labour productivity and domestic promotion. It paid 1.4 bn ₸ to 60 enterprises in 2025, about 23M ₸ each, but only 75.6M ₸ by May 2026 [secondary, gov.kz and digitalbusiness.kz].
  - Equipment is reimbursed up to 40%, capped at 60M ₸, over 24 months of costs. I saw this only in a search snippet [secondary].
  - Payouts so far went to manufacturing firms. Software is covered only for footwear marking, so SaaS eligibility is unconfirmed. Sensors might qualify as equipment [estimate].
  - Damu supports credit and guarantees, not software. The 8–10% subsidised rate is the older programme, and the newer loans run up to 12.6% [secondary]. I did not verify 2026 rules.
- Single metric: **the share of paying plants that re-upload fresh data in week 4**.

**6. Verdict**
1. The market is real but small in Kazakhstan: about 2 800 plants in SAM, 1.3 bn ₸/yr and a realistic SOM of about 40M ₸/yr. It only becomes attractive with Central Asia or an upsell.
2. Value is clearly there: 39k ₸ against about 1M ₸/month of loss is roughly 25× ROI.
3. The riskiest assumption is that owners trust and act on losses computed from their own sloppy Excel files, and keep feeding the data.
4. A second risk is that the 3.9% price is beaten by free Excel and the accountant, so the product must earn the habit.
5. One-week test: ten calls to tile and block plant owners. Ask:
   - "What did you lose last month to defects and electricity, and how do you know?"
   - "Who keeps the shift log, and would they upload it weekly?"
   - "If I showed your loss in tenge from your own file, would you pay 39 000 ₸/month, and what would you need to see first?"

**Sources**
- https://stat.gov.kz/ru/industries/business-statistics/stat-org/publications/348800/
- https://inbusiness.kz/ru/last/malyj-biznes-tyanet-otrasl-obrabatyvayushaya-promyshlennost-kazahstana-rastet-bez-ryvkov
- https://www.inbusiness.kz/ru/last/bolee-21-promyshlennyh-predpriyatij-kazahstana-pereshli-na-cifrovye-tehnologii
- https://kapital.kz/experts/30816/eksport-kazakhstanskikh-stroitel-nykh-materialov-sostavlyayet-okolo-120-mln.html
- https://kpmg.com/kz/en/media/press-releases/2026/04/mastercard-and-kpmg-study.html
- https://www.mastercard.com/content/dam/mccom/eeu/kazakhstan/documents/reports/Mastercard_KPMG_SME_Report_Kazakhstan_ENG.pdf (not opened, 403)
- https://digitalbusiness.kz/2026-05-29/vlasti-rk-vozvrashchayut-biznesu-dengi-kto-mozhet-poluchit-do-50-zatrat-i-kak-podat-zayavku/
- https://digitalbusiness.kz/2026-03-05/kazahstanskie-zavodi-poluchayut-keshbeki-posle-vnedrenii-ii-resheniy/
- https://kapital.kz/info/vozmeshcheniye-zatrat
- https://www.gov.kz/memleket/entities/mps/press/news/details/992862?lang=ru
- https://bes.media/amp/energoaudit-v-kazahstane-kak-krupnye-predpriyatiya-ekonomyat-milliardy-tenge/
- https://lsm.kz/svyshe-70-kazahstanskih-kompanij-teryayut-dengi-na-elektroenergii
- https://www.fabrico.io/blog/oee-software-pricing-guide-2026/
- https://slashdot.org/software/p/Leanworx/
- https://www.g2.com/products/leanworx-iot-software/pricing
- https://www.moysklad.ru/subscription/
- https://crmindex.ru/products/bitrix242
- https://www.1cbit.kz/company/news/482223/
- https://guide.kaspi.kz/partner/ru/kaspi_pay/conditions/q1445
- https://stat.uz/en/press-center/news-of-committee/70215-zbekistonda-sanoat-korkhonalari-ajsi-j-nalishlarda-faoliyat-yuritmo-da-6
- https://www.akchabar.kg/en/news/chislo-malikh-predpriyatij-v-obrabativayushchej-promishlennosti-viroslo-na-157-za-god-gfiwhramqgniiouq
- https://kapital.kz/finance/122868/fond-damu-nachinayet-priyem-zayavok-na-gospodderzhku-msb.html
- https://bes.media/news/fond-damu-zapustit-obnovlennuyu-programmu-podderzhki-msb-s-5-fevralya-769946/
