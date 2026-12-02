# Lite versions of 14 enterprise capabilities

- Round: 3
- Model: `claude-opus-5-5`
- Tool calls: Bash × 3
- Duration: 99 s
- Started: 2026-12-02T11:10:04.067Z

## Prompt given to the agent

```text
You are a principal engineer who has built both enterprise manufacturing software and LLM agent systems. Work from your own knowledge and reasoning (web search is optional; use it only to check a specific fact).

Context. A team is building "QazTwin Lite" in a hackathon: an affordable digital twin for small and mid-size manufacturers that have only Excel/CSV shift logs, PDF equipment passports and electricity bills, with an upgrade path to live IoT telemetry. Stack: Python FastAPI, a deterministic calculation engine (pure functions), Claude API (Sonnet 5.5 and Haiku 5.5; native PDF and image input, tool use, structured output, 1M context), plain HTML/JS frontend. Hard rule from the brief: all numbers come from deterministic code; the LLM extracts, maps, explains and decides which tool to call. Reference plant: a paving-tile plant (concrete batching 45 kW 15 m³/h → vibropress 30 kW 120 m²/h, service every 500 engine hours → electric steam-curing chamber 60 kW, 2 cycles × 6 h, 360 kWh each → packaging), 2 shifts × 8 h, 22 days, day tariff 40.19 ₸/kWh and night 14.50, output 1 600 m²/day at 4 200 ₸/m², materials 1 850 ₸/m², payroll 8 M ₸/month, a 44-row shift log with output, defects, energy, idle preheat hours and press engine hours, and three known losses totalling 1 013 791 ₸/month. Remaining build time is about two hours for one developer working with Claude Code, and most of it is already committed to the mandatory features (import, chain, losses, What-If sliders, telemetry webhook with alarms).

Task. Enterprise digital twins that cost $100k+ sell these capabilities: (1) discrete-event simulation of the line with queues and buffers, (2) bottleneck and capacity analysis, (3) production scheduling/sequencing optimisation, (4) energy-cost optimisation against time-of-use tariffs, (5) predictive maintenance and remaining-useful-life, (6) root-cause analysis of quality problems, (7) scenario comparison and optimisation ("find the best plan", not just sliders), (8) natural-language Q&A over plant data, (9) automatic model building from documents, (10) 3D/visual twin, (11) alerting with prescriptive actions, (12) what-if on capital investment (buy a second press?) with payback, (13) benchmark comparison across plants, (14) digital work instructions / shift handover.

For each of the 14, design the cheapest credible "lite" version for this product and data: 
- the algorithm in 2–4 lines (name the exact method: e.g. brute-force search over a small discrete schedule space, linear trend on engine hours vs defect rate, SimPy with N entities, greedy tariff-window packing), 
- what the deterministic code computes and what Claude does, 
- what the user sees (one sentence, with an example in tenge for the reference plant where you can compute it — show the arithmetic), 
- build time in minutes for a competent developer with Claude Code, 
- risk of being wrong or looking fake.

Then:
A. Rank the 14 by (value to a plant owner × wow for a jury) ÷ build minutes, and pick the best 4 to add on top of the mandatory features. Explain the pick in three sentences.
B. Specify the best one in implementable detail: function signatures, inputs, the search or simulation loop in pseudocode, outputs, and two test cases with expected numbers for the reference plant.
C. Propose one "auto-optimiser" feature: the user presses one button and the system searches the scenario space (night cycles 0–2, idle preheat on/off, service now vs later, shifts 1–3, volume) for the plan with the highest monthly profit subject to the bottleneck, and reports the top 3 plans. Give the search space size, the objective, the constraints and the expected best plan for the reference plant with numbers.
D. List three things enterprise twins do that we should explicitly NOT attempt, and how to describe them as roadmap.

Output: at most 1 100 words. Do not write or modify any files.
```

## Report handed back (verbatim)

**QazTwin Lite: lite versions of the 14 enterprise capabilities**

Data checked: the loss split in CLAUDE.md (defects 730 750, night tariff 203 465, idle preheat 79 576, total 1 013 791 ₸). The night-tariff figure is exactly one cycle: 360 kWh × (40.19 − 14.50) × 22 = 203 465. The repo has no engine.py yet.

Four inputs are my assumptions and must come from the passport or user input:
- chamber batch of 800 m² (1 600 m²/day ÷ 2 cycles)
- tile thickness 0.06 m
- night window 23–07, which is 8 h, so only one 6 h cycle fits
- payroll of 4 M ₸ per shift

Format below: algorithm / what code computes vs what Claude does / what the user sees / build minutes / risk.

1. **Discrete-event simulation.** Time-step loop at 1-min resolution over 24 h with 4 stations and one press→chamber buffer. No SimPy, no randomness. Code: queue lengths and a Gantt chart. Claude: narrates. User sees "buffer peaks at 800 m² before cycle 2". 60 min. Risk: looks like a toy and adds little over #2.
2. **Bottleneck.** cap_i = rate_i × hours; throughput = min over stations; utilisation = demand ÷ cap_i. Code: all of it. Claude: explains. User sees "Chamber 1 600 m²/day (100%), press 120 × 16 = 1 920 (83%), batching 15 × 16 ÷ 0.06 = 4 000 (40%)". 15 min. Risk: low, but the chamber batch must be shown as an input.
3. **Scheduling.** Brute force over chamber start hours (24² pairs) with the constraint that tiles are pressed before curing starts. Code: the search. Claude: explains. User sees a Gantt chart. 40 min. Risk: mostly duplicates #4.
4. **Time-of-use energy.** Greedy packing of 6 h cycles into the cheapest window. User sees "Move cycle 2 to 23:00: 360 × 25.69 = 9 248 ₸/day, 203 465 ₸/month". 25 min. Risk: low, but it overlaps a mandatory loss.
5. **Predictive maintenance / RUL.** OLS of daily defect rate on engine hours since service (44 rows); RUL = (500 − h) ÷ hours per day. User sees "500 h ÷ 13.3 h/day = 37.5 working days per interval". 35 min. Risk: with n = 44 the slope may be noise, so show R².
6. **Quality root cause.** Pearson r of defect rate against engine hours, shift and preheat hours, ranked. Code: r, p and n. Claude: names the top driver and caveats. 30 min. Risk: spurious correlation.
7. **Scenario optimiser.** See C. 40 min. Risk: medium, because the result depends on the demand cap.
8. **Natural-language Q&A.** Claude tool use over engine functions (get_losses, run_whatif, bottleneck, query_log); numbers are rendered from the tool JSON only. User sees "Why is March expensive?" answered with 1 013 791 ₸ split 731k / 203k / 80k. 30 min. Risk: hallucinated numbers, mitigated by refusing any number not present in tool output.
9. **Auto model building.** Claude reads the PDF passport as native input and returns structured JSON (kW, rate, service interval) with a source page per field; code validates units and ranges. 40 min, partly mandatory already. Risk: misread units.
10. **Visual twin.** Animated SVG of the line, stations coloured by telemetry and alarms. 30 min. Risk: real 3D looks fake; 2D is honest.
11. **Prescriptive alerts.** A rule table maps alarm → action template, with the ₸ impact computed by code; Claude phrases it. User sees "Chamber started 14:00 on day tariff: −9 248 ₸; start at 23:00". 20 min. Risk: low.
12. **Capital what-if.** Rerun #2 with an added asset; Δprofit = Δsellable m² × 2 350 − Δenergy − Δpayroll; payback = capex ÷ Δprofit. User sees "A second press adds 0 m² while the chamber caps you at 1 600; a 3rd chamber cycle lifts the cap to 1 920". 15 min on top of #2. Risk: low, and a strong insight.
13. **Benchmark.** Compare only against passport and sheet norms (defect norm vs actual). 20 min. Risk: high, because there is no peer data.
14. **Shift handover.** Claude drafts a handover from the last log row, alarms and service due; code supplies the facts. 15 min. Risk: low, but low wow.

**A. Ranking: (value × wow, 1–5 each) ÷ minutes**

| Rank | Capability | Score |
|---|---|---|
| 1 | #12 Capex (built on #2) | 4×5 ÷ 15 = 1.33 |
| 2 | #2 Bottleneck | 5×4 ÷ 15 = 1.33 |
| 3 | #8 Q&A | 0.83 |
| 4 | #7 Optimiser | 0.63 |
| 5 | #12 Capex standalone | 0.64 |
| 6 | #11 Alerts | 0.60 |
| 7 | #14 Handover | 0.60 |
| 8 | #6 Root cause | 0.53 |
| 9 | #9 Auto model | 0.50 |
| 10 | #4 Energy | 0.48 |
| 11 | #5 RUL | 0.46 |
| 12 | #10 Visual | 0.27 |
| 13 | #1 DES / #13 Benchmark | 0.20 |
| 14 | #3 Scheduling | 0.15 |

**Pick: #2, #12, #7, #8, about 100 min total.** If time runs short, drop #8 first. Bottleneck plus capex reuse one min() function, and they produce the line the jury remembers: "don't buy the press, add a night cycle." The optimiser turns the sliders into an answer, and Q&A shows Claude orchestrating deterministic tools without ever computing a number.

**B. Spec for the best one: bottleneck analysis plus capex**

```python
@dataclass
class Station:
    name: str
    rate_m2_h: float | None
    batch_m2: float | None
    cycle_h: float | None
    max_cycles: int | None
    kw: float

def station_capacity(s: Station, shift_h: float) -> float:
    # m²/day
    ...

def bottleneck(stations, shifts: int, shift_h=8, demand_m2_day=1600, thickness_m=0.06) -> dict
# -> {"caps": {...}, "util": {...}, "bottleneck": name, "throughput": min(cap, demand), "spare": cap - demand}

def capex_payback(base, change: dict, capex_tg, price=4200, mat=1850, sellable_m2_day=None, days=22) -> dict
```

Loop:
```
for s in stations:
    cap = (s.rate_m2_h or s.rate_m3_h / thickness_m) * shifts * shift_h
    if s.batch_m2:
        cap = s.batch_m2 * min(s.max_cycles, floor(24 / s.cycle_h))
    util[s] = demand / cap
bn = argmin(cap)
throughput = min(min(cap), demand)
```
For capex: apply `change`, rerun, then
- Δm² = (new_throughput − old) × 22
- Δprofit = Δm² × (price − mat) − Δenergy − Δpayroll
- payback = capex ÷ Δprofit, or "never" if Δprofit ≤ 0.

Tests:
1. Reference plant (2 shifts, chamber max_cycles = 2): caps are batching 4 000, press 1 920, chamber 1 600. Bottleneck = chamber, throughput 1 600, press utilisation 0.833.
2. Same with chamber max_cycles = 3: chamber cap 2 400, bottleneck = press, throughput 1 920 (demand uncapped).
   - Δm² = 320 × 22 = 7 040; × 2 350 = 16 544 000 ₸
   - Δenergy: extra cycle 360 × 14.50 × 22 = 114 840, plus press and batching 7 040 × 0.43 kWh × 40.19 = 121 664
   - Δprofit = 16 307 496 ₸/month
   - Adding a second press with max_cycles = 2 gives Δprofit = 0 and payback "never".

**C. Auto-optimiser**

- **Search space:**
  - night cycles {0, 1, 2}
  - idle preheat {on, off}
  - service {now, later}
  - shifts {1, 2, 3}
  - volume {80, 90, 100, 110, 120}% of 1 600
  - Size: 3 × 2 × 2 × 3 × 5 = 180 plans. Brute force runs in under 10 ms.
- **Objective:** monthly profit = good m² × 4 200 − m² × 1 850 − payroll (4 M × shifts) − energy (day/night split) − idle preheat − defect loss (730 750 if service is later) − service cost (from the passport, otherwise a user input).
- **Constraints:**
  - volume ≤ demand cap (default 1 600)
  - volume ≤ press 960 × shifts
  - ceil(volume ÷ 800) ≤ chamber cycles that fit in 24 h
  - night cycles ≤ floor(8 h ÷ 6 h) = 1, so n = 2 is shown as "infeasible"
  - a night cycle must have its tiles pressed before 23:00
- **Expected top 3 at the 1 600 demand cap (vs today):**
  1. 2 shifts, 1 night cycle, preheat off, service now: +1 013 791 ₸ − service cost.
  2. The same with service later: +203 465 + 79 576 = +283 041 ₸.
  3. Service now, night cycle 0, preheat off: +810 326 ₸ − service cost.
- **Sensitivity banner:** if the user lifts the demand cap to 120%, plan 1 at 1 920 m² with 3 chamber cycles wins by about +16.3 M ₸. That is honest only if the extra tiles can be sold, so say so explicitly.

**D. Do not attempt (present as roadmap)**

1. **Stochastic DES with failure distributions.** Roadmap line: "Phase 2: once IoT gives ≥3 months of cycle times, we fit distributions and run Monte Carlo SimPy."
2. **ML-based remaining useful life (vibration or current spectra).** Roadmap line: "Phase 3: vibration sensors on the press feed an RUL model; today we use the passport's 500 h interval plus trend."
3. **Photoreal 3D, CAD/BIM import, and cross-plant benchmarking.** Roadmap line: "With 10+ customer plants we publish anonymised kWh/m² and defect benchmarks; 3D comes with a CAD import partner."
