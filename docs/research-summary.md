# Research summary (4 parallel Claude Code subagents, 2026-12-02)

## Problem
- Kazakhstan: only **21.2%** of manufacturing firms use any digital solution; IoT barely measured (BNS 2025).
  State programs (QazIndustry model digital factories, Industrial AI roadmap: 41 projects at 11 *large* enterprises)
  target big plants; reimbursements (~1.4 bn ₸/yr) are tiny against ~2 M SMEs.
- Large-plant twins cost billions of ₸ (Aktobe ferroalloy plant: >5 bn ₸ digital transformation over 5 years).
- Electricity for business: ~31–38 ₸/kWh and rising 10–30%/yr in some cities. Zone (day/night) tariffs exist in
  the rules but availability varies by region (Almaty equalised day/night for legal entities in 2018) →
  tariffs must be editable inputs, load-shifting is a scenario.

## Market (global)
| Product | Needs | Entry price | Gives |
|---|---|---|---|
| Guidewheel | clip-on current sensors | from ~$25k/yr (vendor) | OEE, downtime reasons |
| MachineMetrics | machine connectivity | quote | OEE, AI shift handover |
| Amper | plug-in IoT | ~$30–50k/yr (G2) | OEE, scheduling |
| Evocon | sensors | ~€159–209/machine/month | OEE |
| Tulip | platform rollout | ~$100–250/interface/month | no-code apps, PDF→app AI |
| Augury | vibration sensors | quote ($1B+ valuation) | machine health |
| Siemens Industrial Copilot | Siemens stack | enterprise | plain-language machine messages |
| Procense, Azumuta (2025) | none — paper processes | seed-stage | digitise work instructions |

**Gap:** nobody found that builds a twin from Excel/PDF/power bill with no hardware AND outputs losses in local
currency with a What-If simulator. Everyone else starts at hardware + $15–50k/yr and stops at OEE %.

## Copied UX patterns
1. OEE = Availability × Performance × Quality with the weakest factor highlighted.
2. Loss Pareto by reason.
3. Shift summary / alert written in plain language.

## Technical decisions
- LLM calls only deterministic tools; final answer is structured; numbers rendered from tool results;
  regex number guard as fallback (retry once, then mark "unverified").
- Passport PDF → Claude native document input → JSON {value, unit, confidence, source_quote, page};
  code checks the quote exists in the PDF text layer.
- Column mapping: LLM sees headers + 5 rows only → proposes mapping → user confirms → code applies it.
- Telemetry: validate payload, per-node thresholds from passport/config, N-consecutive breaches, alarm dedupe.

## Judge-view risks → mitigations
1. Not end-to-end → vertical slice first, commit every 30 min, keep main runnable.
2. Reference off → sheet-5 test first; compute from raw columns, not formula cells; keep reference tariff logic.
3. Jury can't run it → one command, demo company preloaded, works without API key, exact emulator URL in README.
4. Generic Claude story → live `docs/claude-code-log.md` with real corrections.
5. Video → scripted now, recorded on a stable build.

Sources: see `docs/brief.html` and the subagent reports (Guidewheel, G2, Capterra, Tulip, TechCrunch, BNS/stat.gov.kz,
inbusiness.kz, kapital.kz, kazpravda.kz, gov.kz, digitalbusiness.kz, Anthropic docs on citations/PDF support).
