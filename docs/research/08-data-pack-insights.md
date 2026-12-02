# Every insight computed from the data pack

- Round: 2
- Model: `claude-sonnet-5-5`
- Tool calls: Bash × 4
- Duration: 133 s
- Started: 2026-12-02T10:50:00.556Z

## Prompt given to the agent

```text
You are a plant controller / data analyst. In <repo>/dataset/ there is QazTwin_Lite_DataPack.xlsx (5 sheets; read with `uv run --with openpyxl python`, note formula cells like =E4/D4 have no cached values — recompute), benchmarks_kz.json, iot_emulator.py, and two passport PDFs (read with `pdftotext -layout`). The case brief is ../ТЗ_Digital_Twin_Lite_RU-KZ-EN.pdf.

Task: compute EVERY meaningful insight a digital twin should show, with exact numbers and formulas, so the team can use them as expected values / test fixtures:
A. AstanaBetonProm (sheets 1, 2, 5): the 3 reference losses (verify sheet 5: 730 750, 203 465, 79 576, total 1 013 791 ₸); monthly output, defects, defect rate overall and last week; revenue at 4 200 ₸/m²; material cost; payroll per m²; energy kWh by node and per m² vs benchmark 1.2 kWh/m²; electricity cost by tariff zone (shift 1 08–16 day, shift 2 16–24 with 23–24 night); OEE of the vibropress (availability, performance vs 120 m²/h, quality) for the month and for the bad week vs target 78%; utilization of each node (capacity vs actual, find the bottleneck — the brief mentions "node #2 loaded at 58%"); engine hours trend, hours/shifts left to 500 h and to 480 h diagnostic; unit cost and margin; break-even volume (state assumptions); what if 7% defects lasted the whole month (sheet 5 says 3 256 000 ₸).
B. Metal workshop (sheet 3): per area energy kWh, availability, scrap rate, kWh/t vs benchmark 420 kWh/t, OEE vs 75% target, downtime reasons Pareto.
C. Flour mill (sheet 4): yield (top + 1st grade) per day vs 75%, kWh/t vs 82, the anomalous day and its money impact if you need assumptions (state them).
D. IoT emulator: exact normal vs anomaly ranges, which thresholds trip, and suggested ₸/hour impact of the throughput drop.
E. Any traps, inconsistencies or ambiguities in the data.

Return results as compact tables (max 900 words). Do not modify files.
```

## Report handed back (verbatim)

All figures were recomputed from the data pack (formula cells included). Where a number needs an assumption, I mark it (A).

**A. AstanaBetonProm**

Sheet 5 reference losses (verified exactly):

| Loss | Formula | ₸ |
|---|---|---|
| Excess defects, 26–30.10 | 10×(55.3−0.02×790=15.8)=395 m² ×1850 | 730 750 |
| Idle preheat | 1.5×22×60×40.19 (1 980 kWh) | 79 576.2 |
| Move 1 cycle to night | 6×22×60=7 920 kWh ×(40.19−14.5=25.69) | 203 464.8 |
| **Total** | | **1 013 791.0** |

Other facts: the 40.19 vs 14.5 gap is 63.9% (passport says 60–64%). The one-off repair is 1 200 000 ₸ (separate). Sheet 5 counts only material for the defect loss. Lost revenue on the same 395 m² is 395×4200 = 1 659 000 ₸ (A: not resold).

Month totals (44 shifts: 34 normal, 10 bad):

| Metric | Value |
|---|---|
| Plan / actual output | 35 200 / 35 100 m² (34×800 + 10×790) |
| Defects | 34×16 + 10×55.3 = 1 097 m² |
| Good output | 34 003 m² |
| Defect rate, month | 1097/35100 = 3.125% |
| Defect rate, bad week | 55.3/790 = 7.0% (normal shifts 2.0%) |
| Revenue, gross / good | 147 420 000 / 142 812 600 ₸ |
| Material | 1850×35 100 = 64 935 000 ₸ (100% loss on defects) |
| Payroll | 8 000 000 ₸ = 227.9 ₸/m² gross, 235.3 ₸/m² good |

Energy (kWh):

| Item | kWh |
|---|---|
| BSU+press (560/shift) | 24 640 |
| Steam chamber (405/shift) | 17 820 |
| – of which cycles | 15 840 (2×360/day×22) |
| – of which idle | 1 980 |
| **Total metered** | **42 460** |

- Specific energy is 42 460/35 100 = **1.2097 kWh/m²** vs 1.2 benchmark (+0.8%).
- Per good m² it is 1.249. Excluding idle it is 1.153.
- Normal shift: 965/800 = 1.206.
- (A) Node split of 560/shift: BSU 360 (45 kW×8 h) and press 200 (0.25×800, per passport). Packaging (5 kW) is not metered; adding 40/shift gives 1.26 kWh/m².

Electricity cost, with the idle and cycle kWh shown at day tariff (A: steam is all in the day zone; this is implied by loss 3):

| Item | Cost, ₸ |
|---|---|
| BSU+press, day: 22×(560+490)=23 100 kWh ×40.19 | 928 389 |
| BSU+press, night: 22×70=1 540 kWh ×14.5 | 22 330 |
| Steam: 17 820 ×40.19 | 716 186 |
| **Total** | **1 666 905** |

That is 47.5 ₸/m², an average of 39.26 ₸/kWh.

OEE of the vibropress (A: availability 100%, because motohours rise 8 h per 8 h shift and no downtime is logged; performance = output / (run hours × 120)):

| Period | Availability | Performance | Quality | OEE | vs 78% target |
|---|---|---|---|---|---|
| Month | 100% | 35 100/(352×120)=83.1% | 96.875% | **80.5%** | above |
| Normal shifts | 100% | 83.33% (100 m²/h) | 98% | 81.67% | above |
| Bad week | 100% | 7 900/9 600=82.3% | 93.0% | **76.5%** | below (−1.5 pp) |

Node utilization (A: the case brief's "Node #2 loaded at 58%" is not derivable from the data; see candidates below):

| Node | Utilization | Basis |
|---|---|---|
| Press | 1600/(120×16)=83.3% on two shifts; 55.6% on 24 h | **Bottleneck** |
| Steam chamber | 2 of 4 possible 6 h cycles = 50%; 13.5 h of 24 = 56.3% | |
| BSU | ~40% | needs m³/m²; A 0.06 m³/m² → 6 m³/h of 15 |
| Packaging | unknown (threshold 110 m²/h implies ~83%) | |

Candidates for the 58%: 70 kW/120 = 58.3%; 13.5 h/24 h = 56%; the emulator anomaly energy per m² (0.395 vs 0.25) is +58%. I would use 58% as a displayed example, not a test value.

Motohours: +8 per shift, +16 per day, 80 h in the bad week. The press went 133 → 485 in the month (352 h).
- 400 h was crossed on 23.10, and defects stepped from 2% to 7% from 26.10, consistent with the passport's last-100-h wear warning.
- The **480 h diagnostic was already crossed** on 30.10 shift 2 (477 → 485), so it is −5 h.
- 500 h is 15 h away, which is 1.875 shifts. Next working day (Mon 2.11): 493 after shift 1, and 500 is reached about 7 h into shift 2 (~23:00).

Unit cost and margin (A: the 2450 ₸/m² plan cost is per gross m² at 35 200 m²; implied indirect = 2450×35 200 − 65 120 000 − 8 000 000 − 1 666 905 = 11 453 095 ₸/month):

| Item | Value |
|---|---|
| Actual total cost | 86 055 000 ₸ |
| Unit cost, gross / good | 2 451.7 / 2 530.8 ₸/m² |
| Actual margin | 142 812 600 − 86 055 000 = **56 757 600 ₸ (39.7%)** |
| Plan margin | 58 643 200 ₸ (40.5%) |
| Difference | −1 885 600 ₸ |
| Plan unit margin | 4200 − 2450 = 1 750 ₸/m² |

Break-even (A: fixed = payroll + indirect = 19 453 095 ₸; variable per gross m² = 1850 + 47.5 energy):

| Defect rate | Contribution per m² | Break-even |
|---|---|---|
| 2% | 4200×0.98 − 1897.5 = 2 218.5 ₸ | **8 768 m²/month** (25% of plan, ~399 m²/day) |
| 7% | 2 008.5 ₸ | 9 686 m² |
| Payroll only as fixed | 2 218.5 ₸ | 3 606 m² |

7% for the whole month:
- Sheet 5 gives 1 760 m² (35 200×5%) × 1850 = **3 256 000 ₸**.
- On actual volumes it is 44×39.5 = 1 738 m² = 3 215 300 ₸, which is 1.3% lower. Both are within the ±5% tolerance.

**B. Metal workshop** (2 days; A: energy = rated kW × run hours, no meters; 16 h scheduled per area per day)

| Area | kWh | Availability | Scrap kg (% of output) | kWh/t | A×Q (P=100%) |
|---|---|---|---|---|---|
| Cutting | 1 032.5 | 29.5/32 = 92.2% | 155 (1.78%) | 118.7 | 90.6% |
| Welding | 1 392 | 90.6% | 135 (1.75%) | 180.8 | 89.1% |
| Painting | 1 402.5 | 79.7% | 40 (0.51%) | 177.5 | 79.3% |
| **Total** | **3 827** (24.3 t) | **87.5%** | **330 (1.36%)** | **157.5** | **86.3%** |

- kWh/t is 157.5 vs 420 benchmark (37%). The data covers only 3 machines, so the benchmark probably covers the whole plant.
- Scrap: cutting and welding exceed the 1.5% norm; the total is below it.
- OEE needs a rated capacity that is not in the data. The A×Q figure is an upper bound. To reach the 75% target, performance must be at least 86.9% overall (painting at least 94.6%).
- Downtime is 12 h in total, and painting accounts for 54% of it.

| Reason (cumulative %) | h |
|---|---|
| Painting: incomplete chamber load (33.3%) | 4.0 |
| Painting: waiting for batch from welding (54.2%) | 2.5 |
| Welding: post 2 overheating (70.8%) | 2.0 |
| Cutting: waiting for crane / sheet loading (83.3%) | 1.5 |
| Welding: wire and gas change (91.7%) | 1.0 |
| Cutting: "Штатно" (normal) (100%) | 1.0 |

**C. Flour mill** (yield = top-grade + 1st-grade flour ÷ grain)

| Day | Yield | kWh/t grain | kWh/t flour | Mass balance |
|---|---|---|---|---|
| 01.10 | 75.0% | 82.0 | 109.3 | 117.6 of 120 t |
| 02.10 | 75.0% | 85.0 | 113.3 | 117.6 of 120 t |
| **03.10** | **74.0%** | **90.0** | 121.6 | 112.7 of 115 t |
| 04.10 | 75.0% | 80.0 | 106.7 | 119.5 of 122 t |
| Total | 74.8% | 84.2 | 112.6 | |

- The anomalous day is **03.10**: yield is 1 pp under the 75% norm and energy is 8 kWh/t over the 82 benchmark.
- Day 1 sits exactly at 82 kWh/t. Day 4 is exactly 75.0% yield.
- Money (A: no flour price in the data; I assumed 180 000 ₸/t and the 40.19 ₸/kWh tariff):
  - Yield loss is 1.15 t × 180 000 = ~207 000 ₸.
  - Excess energy is 8×115 = 920 kWh × 40.19 = ~36 975 ₸.
  - Total is about 244 000 ₸.

**D. IoT emulator, node_2_vibropress** (thresholds: temperature > 80, vibration > 4.5, throughput < 105)

| Metric | Normal | Anomaly | Trips |
|---|---|---|---|
| power_kw | 28.5–30.5 | 33.5–36.0 | above rated 30 (not in THRESHOLDS) |
| temperature_c | 58–66 | 84–91.5 | always (> 80) |
| vibration_mm_s | 2.4–3.4 | 5.8–7.4 | always (> 4.5) |
| throughput_per_hour | 116–122 | 82–94 | always (< 105) |
| defect_rate_pct | 1.8–2.2 | 6.5–7.8 | above the 2% norm |
| motohours_total | 485 | 486.5 | both are above the 480 diagnostic and below 500 |

Impact of the throughput drop (A: midpoints 119 → 88 m²/h; 31 m²/h drop):

| Basis | ₸/hour |
|---|---|
| Revenue, 31 × 4200 | **130 200** |
| Range of the drop (22–40 m²/h) | 92 400–168 000 |
| Good-output basis (116.6 → 81.7 m²/h, 34.9 m²/h drop) | ~146 600 |
| Contribution, good-output basis (× (4200 − 1850)) | ~82 000 |
| If the line is stopped per passport | ~499 800 revenue (119 × 4200) |
| Extra energy (+5.25 kW × 40.19) | ~211 |

Energy per m² in anomaly is 0.36–0.44 vs 0.25 normal.

**E. Traps and inconsistencies**
- Defect rates are fractions in Excel (0.07) but percents in the JSON and the emulator (6.6).
- The emulator's normal throughput (~119 m²/h) conflicts with the journal's 100 m²/h average. The journal shows 8 motohours per shift against only ~6.7 h of work at 120 m²/h.
- Emulator, non-press nodes: temperature is a fixed 82 (trips node_1's 75 and node_4's 50 even in normal state), and throughput is 120 (node_1 is in m³/h with a 13 floor). Only node_2 streams by default.
- Emulator timestamps are December 2026, while the journal is October. The emulator is also at 485 h in normal state, which is already past the 480 h diagnostic.
- The journal's 560 and 405 kWh per shift do not change in the bad week, so energy is not tied to output. The 405 includes 45 kWh of idle preheat.
- Payroll: 16×450 000 = 7.2 M ₸, but the sheet states 8 M ₸ with taxes.
- The steam chamber passport says no preheat is needed, while sheet 1 has 1.5 h/day of idle preheat. Loss 3 moves only 1 of 2 cycles.
- The 2450 ₸/m² plan cost does not say whether it is per gross or per good m².
- The 1 200 000 ₸ repair excludes 2 days of downtime. Under assumptions, 2 days is 3 200 m² and about 7.5 M ₸ of contribution.
- The journal says 22 working days, but 26.10 may be a holiday transfer (Republic Day, 25.10). I did not verify this.
- Sheets 3 and 4 are only 6 and 4 rows. The three companies differ, and I applied the Astana tariff to the metal workshop (A).
