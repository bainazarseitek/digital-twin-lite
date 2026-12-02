# User research: SME manufacturers

- Round: 3
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 14, WebFetch × 2, ToolSearch × 1
- Duration: 112 s
- Started: 2026-12-02T11:10:04.050Z

## Prompt given to the agent

```text
You are a user researcher who has spent years on factory floors. A hackathon team is building a digital twin for small and mid-size manufacturers (10–200 employees) in Kazakhstan and the wider CIS: concrete products and paving tiles, metal fabrication, flour mills, food, packaging. These plants keep records in Excel, paper shift journals and 1C accounting, and have no sensors. The team wants to design the product so these people actually want to use it every day, not just admire a dashboard once.

Research (search in Russian and English; at least 12 searches; open the pages): surveys and reports on SME manufacturing digitalisation (OECD, World Bank, EBRD, UNIDO, McKinsey, BCG, Deloitte, national statistics), Russian-language trade forums and communities of plant owners, chief engineers and technologists (e.g. forums on concrete production, metalworking, milling; vc.ru, Habr, YouTube channels of small plant owners, Telegram-channel digests), reviews of MES/1C implementations, and articles on why digital projects fail in small plants.

Deliver:
1. Three personas with a day in the life: the owner/director, the chief engineer or technologist, the shift master. For each: what they decide, what numbers they look at today and where those numbers come from, what they fear, what device they use (phone, WhatsApp/Telegram, desktop Excel), how much time they have.
2. The 10 most common concrete problem scenarios in such plants (e.g. "defects jumped and nobody noticed for a week", "electricity bill grew 30% and we do not know which machine", "the press broke during the biggest order", "the owner learns monthly cost three weeks after month end"), each with what it costs and how they handle it today. Cite sources where you have them; label the rest as practitioner knowledge.
3. Why such plants reject software: the top objections, with evidence (price, trust in numbers, data entry burden, fear of transparency, IT skills, connectivity).
4. What makes them adopt: features and delivery channels that worked in comparable markets (messenger bots, photo of a paper journal, one number per day, money not percentages, payback under a year, local language).
5. Ten product requirements that follow, ranked, each one sentence, written as "The product must …".
6. The single daily habit our product should create, and the message it should send each morning (write an example in Russian, 3 lines, with tenge figures).

Output: at most 900 words plus a Sources list of URLs. Do not write or modify any files.
```

## Report handed back (verbatim)

**Evidence caveat.** I ran 14 searches (RU and EN) and opened 2 pages. I found no real plant-owner forum threads, and no EBRD, World Bank, BCG or UNIDO data specific to Kazakhstan SME manufacturing. Items marked [PK] are practitioner knowledge, not sourced. Items marked [S#] cite the list at the end.

**1. Personas**

*Owner/director (45–60, 10–50 staff)*
- **Decides:** which orders to accept and at what price, purchases, payroll, loans, who to chase for payment.
- **Numbers today:** the bank balance, a cash-in/cash-out Excel sheet kept by the accountant, 1C sales, and a verbal "how much did we ship" from the foreman. Monthly cost arrives 2–3 weeks after month end. [PK]
- **Fears:** a cash gap, a lost key client, being cheated (theft, inflated write-offs), and paying for a system that goes unused.
- **Device and time:** phone, WhatsApp/Telegram voice notes, and calls. He has about 5 minutes in the morning and does not open a desktop dashboard.

*Chief engineer/technologist*
- **Decides:** mix design or recipe, equipment repair versus run, batch release, material substitutions.
- **Numbers today:** lab journals, strength tests, a paper downtime log, and consumption-versus-norm figures from Excel. These come from the shift master and the storekeeper, and he rechecks them by eye. [PK]
- **Fears:** being blamed for defects and breakdowns, and "numbers from above" that contradict reality.
- **Device and time:** desktop Excel plus a phone with messenger. Time is fragmented, about 15 minutes in the morning and 15 in the evening.

*Shift master*
- **Decides:** who works which line, what to run first, when to stop, and what counts as defect versus acceptable.
- **Numbers today:** a paper shift journal, counts of output and rejects, and a WhatsApp group where everyone reports.
- **Fears:** extra paperwork, being tracked, and being punished through the data. Studies note that workers read monitoring as "a big stick" from management [S5].
- **Device and time:** a personal Android phone, often with gloves on and noise around. He has 1–2 minutes per entry, and entering data while running the line is hard. [PK]

**2. Ten problem scenarios**

Cost figures here are illustrative [PK] unless cited.

| # | Problem | How it's handled today |
|---|---|---|
| 1 | Defect rate jumps and nobody notices for a week (a wrong cement dose, a worn mould). Cost: a week of output. | The journal is read at month end. |
| 2 | Electricity bill up 30% with no idea which machine. Tariffs also rose about 14% in Russia in 2025 [S6], which can mask real waste. | Argue with the supplier, no sub-metering. |
| 3 | The press breaks during the biggest order. | Phone calls to find a part. No maintenance history. |
| 4 | The owner learns monthly cost three weeks after month end. | The accountant compiles it from Excel and 1C. |
| 5 | Raw material consumption exceeds the norm (cement, flour, steel scrap) and nobody can prove theft versus waste. | Occasional stock counts. |
| 6 | Hidden downtime (waiting for material, a forklift, a power cut). | Not recorded, or "about an hour" in the journal. |
| 7 | An order is promised for a date and the plant misses it. | The foreman says "will do". |
| 8 | A customer pays late, creating a cash gap. | The owner calls the customer. |
| 9 | An experienced operator quits and the know-how goes with him. | Nothing is written down. |
| 10 | The number in 1C differs from the number in the shop's Excel. | The accountant reconciles by hand. [S4] |

Excel gives no single database and weak timeliness [S3]. 1C ERP is aimed at mid-size and large firms, and its planning ignores cash gaps [S2, S4].

**3. Why they reject software**

- **Price and fear of hidden costs.** In the Mastercard/KPMG 2026 Kazakhstan study, 94% name high cost, 83% name a shortage of IT staff, and 83% fear extra costs [S1]. I did not verify these figures on the page itself, because the full PDF was not accessible.
- **Data entry burden and sabotage.** MES projects are often "sabotaged or used formally" on the shop floor [S2]. They fail where processes are not defined [S2]. Formal installation only adds IT complexity [S2].
- **Trust in numbers.** Management accounting works only when data comes from the primary sources, not from automation [S7].
- **Fear of transparency and surveillance** [S5, plus PK].
- **Low digital skills.** Skills and funds are the main barriers in the OECD SME survey, and food and beverage is only 15% digitalised [S8]. 57% of UK manufacturing leaders lack confidence with technology [S8]. This is not a CIS figure.
- **Pilot purgatory.** About 30% of manufacturers scaled digital programmes beyond a pilot [S9]. This is 2018 data on large firms.
- **Connectivity.** Poor internet in workshops. [PK]

**4. What makes them adopt**

- A **Telegram bot** with a short-form report. A 4-week Odoo/Telegram pilot in packaging logged 1,066 entries, with 98.7% completeness and latency under 2 minutes [S10]. It is a single-site pilot.
- Vendor claim: a 65% cut in reporting time [S10]. This is marketing, so treat it as unverified.
- **Photo of the paper journal.** This is my own hypothesis and I found no case. It keeps the paper habit and moves the typing to the machine.
- **Automatic capture** where possible. Examples are camera reading of gauges, scales with sensors, and clip-on electricity meters [S11].
- **One number a day, in money, not percentages** [PK].
- **Payback under a year**, with a fast first visible win. Energy monitoring typically finds more than 20% savings in SMEs [S6, a study of Irish SMEs, not CIS].
- **Local language** (Russian and Kazakh).

**5. Ten product requirements, ranked**

1. The product must work through Telegram or WhatsApp on a basic Android phone, with no app install and no training.
2. The product must express every loss and gain in tenge, not percentages.
3. The product must let the shift master report in under 60 seconds, by tapping buttons, sending a voice note or photographing the paper journal.
4. The product must send the owner one daily message, readable in 10 seconds.
5. The product must flag anomalies (defects, consumption, downtime) the same day, not at month end.
6. The product must work with Excel and 1C exports and not replace them on day one.
7. The product must keep working offline and sync when the connection returns.
8. The product must frame data as help for the shift master (fewer arguments, proof of delays outside his control), not as surveillance.
9. The product must show a payback estimate in months and a first saving found within 2–4 weeks.
10. The product must work in Russian and Kazakh with plant vocabulary, and let the owner correct any number.

**6. The daily habit and the morning message**

**Habit:** the owner opens one Telegram message at 8:00 and answers with a single tap, "Принял" or "Разобраться". The shift master sends the closing report before leaving.

**Example (Russian), to the owner:**
> Вчера цех потерял 184 000 ₸: брак 112 000 ₸ (пресс №2, 3 смены подряд), простой 46 000 ₸, перерасход цемента 26 000 ₸.
> Электричество за сутки: 312 000 ₸, +18% к среднему, ночью работал компрессор.
> Сегодня главное: проверить форму пресса №2 — иначе до конца недели потеряем ещё около 300 000 ₸. [Принял] [Разобраться]

**Sources**
- [S1] https://www.mastercard.com/kz/ru/news-and-trends/insights-report/reports/sme-report-2026.html and https://kpmg.com/kz/ru/insights/2026/04/kazakhstan-sme-sector.html
- [S2] https://habr.com/ru/post/977392, https://habr.com/ru/articles/868904, https://infostart.ru/1c/articles/1649233/
- [S3] https://yuzhno-sakh.ru/files/effect/ddhib_zsm_fedotova__optimizatsiya_protsessa_ycheta_proizvodstvennih_rabot.pdf
- [S4] https://www.klerk.ru/user/2119529/550144/
- [S5] https://habr.com/en/articles/596283
- [S6] https://www.comnews.ru/content/243159/2025-12-25/2025-w52/1010/bilayn-biznes-pomog-predpriyatiyu-sokratit-raskhody-elektroenergiyu-20, https://pure.cardiffmet.ac.uk/en/publications/a-methodology-for-electricity-monitoring-and-targeting-mampt-in-a/
- [S7] https://www.klerk.ru/user/2555986/658895
- [S8] https://www.oecd.org/en/publications/sme-digitalisation-to-manage-shocks-and-transitions_eb4ec9ac-en.html, https://www.iom3.org/resource/manufacturing-smes-lack-digital-knowledge-and-skills-study-says.html
- [S9] https://www.mckinsey.com/business-functions/operations/our-insights/how-digital-manufacturing-can-escape-pilot-purgatory
- [S10] https://jutif.if.unsoed.ac.id/index.php/jurnal/article/view/5515, https://agency-web.nuxt.dev/projects/manufacturing-tracker
- [S11] https://secrets.tbank.ru/blogi-kompanij/cifrovizaciya-zavodov/
