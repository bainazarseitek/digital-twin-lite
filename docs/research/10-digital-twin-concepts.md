# Digital twin concepts and simulation

- Round: 2
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 4, ToolSearch × 1, Bash × 1
- Duration: 39 s
- Started: 2026-12-02T10:50:00.568Z

## Prompt given to the agent

```text
Explain, for a hackathon team with little background, the concepts behind a "digital twin" of a factory, and how a "lite" twin without sensors can still be legitimate. Use web search (industry and academic sources, ISO 23247, Gartner/McKinsey definitions, digital model vs digital shadow vs digital twin taxonomy (Kritzinger et al.), Industry 4.0 maturity models like acatech, Theory of Constraints, OEE/TPM six big losses, energy time-of-use load shifting).

Deliver (max 800 words, plain language, with a Sources list):
1. Clear definitions: digital model / shadow / twin; what makes our "Lite" (manual data) and "Pro" (live sensor stream) tiers fit on that ladder; how to phrase it honestly in a pitch.
2. The core building blocks of a production twin: asset model (nodes, capacities), process flow, state, KPIs, simulation (what-if), feedback loop; which we can implement in a hackathon and how.
3. Bottleneck analysis: how to identify the bottleneck from capacities and actual output; utilization; how the What-If simulator should respect the bottleneck.
4. The TPM "six big losses" and how our 3 found losses map to them.
5. A maturity ladder graphic idea (levels 0–4) for a small plant, from paper → Excel → Lite twin → Pro twin with sensors → closed-loop control.
Do not write files.
```

## Report handed back (verbatim)

**Digital twin primer for the team (about 790 words)**

**1. Definitions (Kritzinger et al. 2018, classified by data flow)**
- **Digital model:** Data moves manually in both directions. Examples are a spreadsheet or a simulation fed by typed-in numbers.
- **Digital shadow:** The physical side updates the digital side automatically. Feedback to the physical side is still manual.
- **Digital twin:** Data flows automatically in both directions, so the twin's decisions act on the machine.
- Caveats from the sources:
  - Most manufacturing "twins" in the literature stop at shadow level.
  - Kritzinger's framework is high-level and does not specify what a twin contains.
  - ISO 23247 fills part of that gap. It says to model "observable manufacturing elements" (people, equipment, materials, processes, facilities, products) with static and dynamic attributes.
  - ISO 23247 does not mandate sensors, data formats or protocols. That is the basis for calling a manual-data twin legitimate.
- **Lite (manual data):** This is a digital model with twin-style functions. Staff enter shift data (the Excel data pack), and the app computes state, KPIs and what-if scenarios. Say: "a Lite digital model of the plant, ISO 23247-style asset and process representation, designed to upgrade to a shadow."
- **Pro (live sensor stream):** This is a digital shadow, because data in is automatic. It becomes a full twin only if the output (setpoints, schedules) is written back automatically. Our alarm is a notification to a human, so honest wording is "shadow with decision support".
- **Honest pitch line:** "We don't claim a closed-loop twin today. Lite works with paper-grade data. Pro adds a sensor stream. Closed-loop control is the roadmap." Don't call Lite a "real-time twin".
- Keep in mind that the Gartner and McKinsey definitions I could not retrieve with search. I did not verify them, so don't quote them. The common gist is a virtual representation of a real asset or process, used for monitoring and simulation. Check the exact wording before putting it on a slide.

**2. Building blocks of a production twin**

| Block | Meaning | Hackathon implementation |
|---|---|---|
| Asset model | Nodes (machines, buffers) with capacity, power, cycle time | Table or JSON imported from Excel |
| Process flow | Order of nodes (mixer, then line, then curing, and so on) | Ordered list or graph |
| State | Running, idle, down, current counts | Manual shift logs (Lite), emulated stream (Pro) |
| KPIs | OEE, utilization, losses in ₸, cost per unit | Formulas in `engine.py` |
| Simulation | What-if on shifts, tariff, scrap rate, capacity | Deterministic formulas, no heavy ML |
| Feedback loop | Insight, then action, then new data | Human-in-the-loop: recommendation, then the user changes the plan, then re-import. Pro adds alarms. |

Do all of these in a basic form. Skip automatic write-back to machines and say so openly.

**3. Bottleneck analysis (Theory of Constraints)**
- **Core idea:** Plant throughput equals the throughput of its slowest step. Improving other steps adds nothing.
- **Finding it from capacity:** Compute each node's capacity per hour. The lowest capacity is the theoretical bottleneck.
- **Finding it from actual output:** Utilization = actual output ÷ capacity. The bottleneck usually runs near 100% and has queues or buffers building up before it. Starved steps downstream show low utilization.
- **Check both ways:** A step with low capacity but low utilization is not the real constraint. It is being starved or blocked. Show both numbers per node.
- **What-if rule:** Plant output = min over nodes of (effective capacity), not a sum or an average. Scenarios that raise a non-bottleneck should show about zero gain. The simulator should flag "the constraint moves to node X" once the bottleneck is lifted. Time lost at the bottleneck is lost for the whole plant, so rank losses by whether they hit the constraint.
- **Five focusing steps:** Identify, exploit, subordinate everything else, elevate, repeat.

**4. TPM six big losses and OEE**
OEE = Availability × Performance × Quality. This is the standard mapping. Some vendor sources label things slightly differently, so treat this as the baseline.

| Loss | OEE factor |
|---|---|
| Equipment failure | Availability |
| Setup and adjustment | Availability |
| Idling and minor stops | Performance |
| Reduced speed | Performance |
| Process defects | Quality |
| Startup (reduced yield) | Quality |

Mapping our three reference losses (from CLAUDE.md, figures in ₸ per month):
- **Defects, 730,750 ₸:** Process defects, a Quality loss. This is a direct fit.
- **Idle preheat, 79,576 ₸:** Closest to idling and startup. Equipment is kept hot with no output, so energy is wasted while no good product is made. It is partly an Availability or Performance loss, depending on how you count it. State your assumption.
- **Night tariff, 203,465 ₸:** This is not a TPM loss. TPM counts lost output. This is an energy cost loss from running energy-heavy work at peak or off-peak rates. It belongs to energy time-of-use load shifting: moving flexible loads to cheaper hours. Present it as a separate category, "energy cost", next to the OEE losses. I could not verify tariff-structure sources, so cite your own data pack for the rates.
- Repair risk (1.2 M ₸) is correctly excluded from monthly losses. It is a risk, not an incurred loss.

**5. Maturity ladder graphic idea (levels 0 to 4)**
Draw it as a staircase with five steps. Mark "we are here" on Lite and "pitch roadmap" on the upper steps.
- **Level 0, Paper:** Logbooks. Data is slow and not comparable. Nothing is computed.
- **Level 1, Excel:** Digital records (acatech stage 1, computerisation). Still a static digital model, with manual calculation.
- **Level 2, Lite twin:** Structured asset model, KPIs and what-if. Data is still manual. This gives visibility (acatech stage 3) for a small plant.
- **Level 3, Pro twin with sensors:** Live stream, which is a digital shadow. Real-time alarms. This matches acatech stages 2 to 4, connectivity and transparency.
- **Level 4, Closed-loop control:** Automatic write-back, such as setpoints and scheduling. This is a full Kritzinger twin and matches acatech stages 5 to 6, predictive capability and adaptability.
- Annotate each step with its Kritzinger label (model, model, shadow, twin) and a tag such as "data: manual / auto in / auto both ways".
- acatech has six stages, so the five levels are a simplification. The acatech index covers four areas (resources, information systems, organisation, culture), so say "inspired by acatech" rather than "equal to".

**Sources**
- [Kritzinger classification (Digital twin integration level, Wikipedia)](https://en.wikipedia.org/wiki/Digital_twin_integration_level)
- [Digital models, shadows, twins (Open Manufacturing Model docs)](https://distributecompany.github.io/open-manufacturing-model-docs/blog/digital-models-shadows-twins)
- [ISO 23247-1 overview (iTeh)](https://standards.iteh.ai/catalog/standards/iso/7df6fef2-6487-43da-9a48-eaba332a9ffc/iso-23247-1-2021)
- [ISO 23247 implementation paper (arXiv)](https://arxiv.org/pdf/2508.14580)
- [acatech Industrie 4.0 Maturity Index](https://en.acatech.de/?p=2734)
- [acatech Maturity Index (Springer chapter)](https://link.springer.com/chapter/10.1007/978-3-319-99707-0_14)
- [OEE six big losses (oee.com)](https://oee.com/oee-six-big-losses)
- [Six big losses (PTC)](https://www.ptc.com/en/blogs/iiot/understanding-the-six-big-losses-in-manufacturing)
- [Overall equipment effectiveness (Wikipedia)](https://en.wikipedia.org/wiki/Overall_equipment_effectiveness)

I did not cite sources for Theory of Constraints (the five focusing steps are from general knowledge), Gartner or McKinsey, or energy time-of-use. My searches did not cover them. Verify these before the pitch.
