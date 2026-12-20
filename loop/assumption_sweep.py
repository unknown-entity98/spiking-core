"""
assumption_sweep.py — how much does the result depend on the assumed calming effect of a pulse?

For each (strength, duration) of the assumed effect we run the culture with the
controller off and on, 3 seeds each, and report time in burst and charge.
A controller only "helps" where on < off. Where it does not, the culture
assumption is too weak for stimulation to be useful.

Run from this folder:   python assumption_sweep.py     (about 4 minutes)
Writes ../results/m3_assumption_sweep.csv
"""

import csv

import numpy as np

from baseline_table import MAIN, OUT, make
from run_loop import CULTURE, run

SECONDS = 60
SEEDS = (1, 2, 3)
STRENGTHS = (0.0, 0.01, 0.02, 0.05, 0.1)     # stim_brake: inhibition added per nC
DURATIONS = (250.0, 1000.0, 4000.0)          # brake_tau_ms: how long it lasts (ms)


def mean(rs, k):
    return float(np.mean([r[k] for r in rs]))


def main():
    rows = []
    print(f"{'strength':>8} {'lasts ms':>8} | {'off %':>6} {'on %':>6} | {'removed':>8} {'charge nC':>9}")
    for tau in DURATIONS:
        for strength in STRENGTHS:
            culture = dict(CULTURE, stim_brake=strength, brake_tau_ms=tau)
            off = [run(None, SECONDS, s, culture=culture) for s in SEEDS]
            on  = [run(make(**MAIN), SECONDS, s, culture=culture) for s in SEEDS]
            o, n = mean(off, "pct_in_burst"), mean(on, "pct_in_burst")
            removed = 100 * (o - n) / o
            rows.append((strength, tau, o, n, removed, mean(on, "charge_nC")))
            print(f"{strength:>8} {tau:>8.0f} | {o:>6.2f} {n:>6.2f} | {removed:>7.0f}% {mean(on,'charge_nC'):>9.1f}")
    with open(OUT / "m3_assumption_sweep.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stim_brake", "brake_tau_ms", "burst_pct_off", "burst_pct_on", "percent_removed", "charge_nC"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
