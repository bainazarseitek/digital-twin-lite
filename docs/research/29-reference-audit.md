# Independent audit of every figure against the data pack

- Round: 6
- Model: `claude-sonnet-5-5`
- Tool calls: Bash × 8
- Duration: 77 s
- Started: 2026-12-02T11:50:25.214Z

## Prompt given to the agent

```text
Audit the running QazTwin Lite app against the data pack. The server is already running at http://localhost:8000 with the demo company (AstanaBetonProm) loaded; do not start or stop it, and do not edit any files.

Goal: an independent check that every figure the app shows is right. Do not read qaztwin/engine.py before you have your own numbers: derive them yourself from dataset/QazTwin_Lite_DataPack.xlsx (use `uv run python` with openpyxl; note the defect-rate column in the shift log holds formulas, so compute from the raw Брак and Выпуск columns) and from the two passport PDFs in dataset/ (pypdf is installed).

Then compare with the app:
1. `curl -s http://localhost:8000/api/analysis` — losses (items[].amount, total), reference check, kpis, oee, energy, economics, maintenance, utilization.
2. `curl -s -X POST http://localhost:8000/api/whatif -H 'Content-Type: application/json' -d '{"night_cycles":1}'` and `{"idle_preheat":false}` and `{"material_price_pct":10}` — check delta_profit and break-even direction by your own arithmetic.
3. `curl -s -X POST http://localhost:8000/api/optimize -H 'Content-Type: application/json' -d '{}'` — is the top plan's delta plausible given the baseline it states (defect rate stays at the level of the last 10 shifts)? Recompute it.
4. `curl -s -X POST http://localhost:8000/api/capex -H 'Content-Type: application/json' -d '{"price_tg":25000000}'` — is the verdict consistent with press capacity 120 m²/h × 16 h vs actual daily output?
5. `curl -s http://localhost:8000/api/twin` — press limits must be 80 °C and 4.5 mm/s with a quote from the passport PDF; maintenance interval 500 h, diagnostic at 480 h. Check the quotes really occur in the PDF text.
6. Live: `curl -s -X POST http://localhost:8000/api/live/reset`, then POST this twice to http://localhost:8000/webhook: {"timestamp":"2026-12-02T10:00:00Z","node_id":"node_2_vibropress","metrics":{"power_kw":35.2,"temperature_c":89.7,"vibration_mm_s":7.35,"throughput_per_hour":89.0,"motohours_total":486.5,"defect_rate_pct":6.6}} then `curl -s http://localhost:8000/api/live`. Recompute impact.per_hour yourself: (120 − 89) × (4200 − 1850) + 89 × (0.066 − 0.02) × 1850. Check the alarm fired on the second message, not the first. Finish with another `curl -s -X POST http://localhost:8000/api/live/reset`.
7. `curl -s http://localhost:8000/api/morning` and `curl -s -X POST http://localhost:8000/api/advice -H 'Content-Type: application/json' -d '{}'` — every number in the text must match the analysis.

Reference answer (sheet 5, ±5%): defects 730 750 ₸, night tariff 203 465 ₸, idle preheat 79 576 ₸, total 1 013 791 ₸. The 1.2 M ₸ repair risk must NOT be in the monthly total.

Report back: a table with columns check | your value | app value | match (yes/no), then a short list of real discrepancies with the endpoint and field, and a separate list of anything that is right but could mislead a reader (labels, units, rounding). Say plainly which checks you could not perform. Keep it under 500 words.
```

## Report handed back (verbatim)

Audit result: no real discrepancies found. Every figure I could recompute matches the app. I did not read engine.py or edit any file.

| check | my value | app value | match |
|---|---|---|---|
| Excess defects: 10 shifts x (55.3 - 0.02x790) = 395 m2 x 1850 | 730 750 | 730 750 | yes |
| Night tariff: 6x22x60x(40.19-14.5) | 203 464.8 | 203 464.8 | yes |
| Idle preheat: 33 h (44x0.75) x 60 kW x 40.19 | 79 576.2 | 79 576.2 | yes |
| Total, excluding 1.2M repair risk | 1 013 791 | 1 013 791 | yes |
| Sheet 5 reference check | within 5% | delta 0%, ok true | yes |
| Raw totals: fact, defect m2, kWh | 35 100 / 1 097 / 24 640 + 17 820 | same | yes |
| OEE: 1.0 x 35100/(352x120) x (1-1097/35100) | 80.5% | 80.5% | yes |
| OEE in problem shifts: 7900/(80x120) x 0.93 | 76.5% | 76.5% | yes |
| Press utilization: 1595/(120x16) | 83.1% | 83.1% | yes |
| Economics: revenue 34 003x4200, materials on all 35 100 m2, profit | 142 812 600 / 64 935 000 / 56 757 600 | same | yes |
| Unit cost: 86 055 000 / 34 003 | 2 530.8 | 2 530.8 | yes |
| Break-even per m2: 4200x0.96875 - 1850 - 47.5 | 2 171 per m2 | 8 959 m2 (25.5% of output) | yes |
| What-if night_cycles 1 | +203 465 | +203 464.8 | yes |
| What-if idle_preheat false | +79 576 | +79 576.2 | yes |
| What-if material_price_pct 10: 35 100 x 185 | -6 493 500 | -6 493 500; break-even rises 25.5% to 27.9% | yes |
| Optimize baseline: 35 100x0.93x4200 - 86 055 000 | 51 045 600 | 51 045 600 | yes |
| Optimize top plan: all three steps at 2% defects | profit 58 699 641, delta 7 654 041 | same | yes |
| Capex at 25M: capacity 1 920 vs demand 1 595 m2/day, so no gain | no gain | gain 0, payback null, "second press won't pay" | yes |
| Twin limits 80 C, 4.5 mm/s, 500 h interval, 480 h diagnostic | as in the passport PDF | same | yes |
| Passport quotes against PDF text | all occur in PDF text | same | yes |
| Live impact per hour: (120-89)x2350 + 89x0.046x1850 | 80 423.9 | 80 423.9 | yes |
| Alarm only on the 2nd message | 1st warning, 2nd alarm | 1st: alarm null; 2nd: alarm | yes |
| /api/morning and /api/advice numbers | 1 013 791 / 730 750 / 203 465 / 79 576, electricity 1 666 905, 1.21 kWh/m2, OEE 80.5%, 15 h to maintenance | same | yes |

The optimize baseline is the "last 10 shifts" level of 7% defects held for the whole month. The live check ended with a reset, which I ran.

Real discrepancies: none.

Right but could mislead a reader:
- Optimize delta (/api/optimize top delta, 7.65 M tenge) is about 7.5x the 1.01 M reference loss, and the two are not comparable.
  - It assumes 7% defects all month. The actual month averaged 3.1%.
  - It values each lost m2 at the 2 350 sale margin, not the 1 850 material cost.
  - service_cost is 0, so maintenance cost and the 2 downtime days are ignored.
  - The response note mentions the margin valuation but not the 7%-all-month assumption.
- economics.indirect (11 453 095) is not in the data pack. It is a plug: (2450-1850) x 35 200 planned m2 - payroll - energy. It uses planned output, so profit and break-even depend on that assumption.
- A What-If at 2% defects shows a larger profit effect than the material-only 730 750 reference. The recommendation carries a note about this.
- "Availability 100%" is derived from the moto-hour increase (8 h per shift), not independently measured.
- All steam energy is priced at the day tariff, per the app's own note. The main line gets a 6.25% night share.
- The reference total equals the sum of the rounded parts, so the separators are consistent.
- Passport 2 idle-preheat line comes out of the PDF text broken, with "не требуется при непрерывном графике" detached. The app's "passport doesn't require preheat" wording is an inference from that fragment.

Could not check:
- Claude-mode advice. The server is offline with no API key, so I saw only the deterministic text. The guard reported 10/10 verified. The number guard on LLM text is untested.
- The UI. I did not render it or check that a source appears next to every number. The API-level sources looked complete.
- OCR of the PDFs. The pypdf text layer was enough.
- Whether the shift-log defect formulas have cached values. I used the raw Брак and Выпуск columns.
