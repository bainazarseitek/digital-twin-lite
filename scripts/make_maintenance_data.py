"""Generate training data for predictive maintenance: run-to-failure histories of fictional machines.

Real plants rarely have this history on day one, so the product ships with a synthetic fleet whose wear follows
the textbook pattern: vibration grows roughly exponentially with run hours since the last overhaul, faster when
the oil is old and the machine runs hot. Each history ends at the failure (vibration above the alarm limit).
The plant's own readings replace this data as they accumulate.

Run: `uv run python scripts/make_maintenance_data.py` → dataset/maintenance/run_to_failure.csv (seeded).
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "dataset" / "maintenance" / "run_to_failure.csv"

# kind: (base vibration mm/s, wear rate per 100 h, alarm limit mm/s, base temperature °C, machines)
FLEET = {
    "press": (2.2, 0.16, 4.5, 58, 10),
    "mixer": (1.8, 0.10, 4.5, 50, 6),
    "mill": (2.6, 0.14, 7.1, 62, 6),
    "extruder": (1.6, 0.09, 4.5, 70, 5),
    "filler": (1.2, 0.08, 2.8, 40, 5),
    "cutter": (1.4, 0.07, 2.8, 45, 5),
    "packaging": (1.0, 0.06, 2.8, 38, 5),
}


def main() -> None:
    rnd = random.Random(7)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for kind, (v0, rate, limit, t0, count) in FLEET.items():
        for m in range(count):
            mid = f"{kind}-{m + 1:02d}"
            k = rate / 100 * rnd.uniform(0.8, 1.25)  # this machine's own wear rate
            base = v0 * rnd.uniform(0.85, 1.15)
            h, oil = 0.0, 0.0
            while True:
                h += 8
                oil += 8
                if oil >= 500 and rnd.random() < 0.6:  # oil changed on time, most of the time
                    oil = 0.0
                oil_factor = 1 + max(0.0, oil - 500) / 2000
                vib = base * math.exp(k * h * oil_factor) * rnd.uniform(0.94, 1.06)
                temp = t0 + 4 * math.log1p(h / 100) + (vib - base) * 3 + rnd.uniform(-1.5, 1.5)
                failed = vib > limit
                rows.append({"machine": mid, "kind": kind, "hours_since_overhaul": round(h),
                             "hours_since_oil_change": round(oil), "vibration_mm_s": round(vib, 2),
                             "temperature_c": round(temp, 1), "limit_mm_s": limit, "failed": int(failed)})
                if failed or h > 6000:
                    break
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} readings of {sum(c[4] for c in FLEET.values())} machines to {OUT}")


if __name__ == "__main__":
    main()
