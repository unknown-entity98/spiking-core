"""
control_no_inhibition.py — the honesty check for milestone 3.

Same controller, same seeds, but the culture does NOT assume that a pulse
recruits inhibition. If the controller still helped here, the benefit would
come from the controller. It does not help (see results), so the benefit seen
in baseline_table.py comes from the assumption built into the culture.
"""

import csv

import numpy as np

from baseline_table import MAIN, OUT, SECONDS, SEEDS, make
from run_loop import CULTURE, run

def main():
    culture = dict(CULTURE, stim_brake=0.0)
    off = [run(None, SECONDS, s, culture=culture) for s in SEEDS]
    on  = [run(make(**MAIN), SECONDS, s, culture=culture) for s in SEEDS]
    row = lambda rs, k: float(np.mean([r[k] for r in rs]))
    print(f"loop off: {row(off,'pct_in_burst'):.2f}% of time in burst")
    print(f"loop on : {row(on,'pct_in_burst'):.2f}% of time in burst, charge {row(on,'charge_nC'):.1f} nC")
    with open(OUT / "m3_control_no_stim_inhibition.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["loop", "percent_time_in_burst", "charge_nC"])
        w.writerow(["off", row(off, "pct_in_burst"), 0])
        w.writerow(["on", row(on, "pct_in_burst"), row(on, "charge_nC")])

if __name__ == "__main__":
    main()
