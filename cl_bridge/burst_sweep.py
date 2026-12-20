"""
burst_sweep.py — milestone 2 check: how does the global inhibition setting
change how often the culture bursts?

Runs the culture directly (no simulator process), so it is fast and exact.
Run from this folder:   python burst_sweep.py
Writes ../results/m2_burst_rate_vs_inhibition.{png,csv}
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bursts import burst_state, count_bursts
from lif_culture import BURST_PRESET, FPS, LIFCulture

SECONDS     = 60
SEEDS       = (1, 2, 3, 4, 5)
INHIBITIONS = (0.0, 0.002, 0.005, 0.01, 0.015, 0.02, 0.03)
OUT         = Path(__file__).resolve().parent.parent / "results"


def burst_rate(inhibition, seed):
    src = LIFCulture(**BURST_PRESET, inhibition=inhibition, seed=seed)
    src.open()
    spikes = src.read(0, FPS * SECONDS).spikes
    ms = [s.timestamp // 25 for s in spikes]
    ch = [s.channel for s in spikes]
    state = burst_state(ms, ch, SECONDS * 1000)
    return count_bursts(state) / SECONDS, state.mean() * 100   # bursts/s, % time in burst


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    for inh in INHIBITIONS:
        runs = [burst_rate(inh, s) for s in SEEDS]
        rates = np.array([r[0] for r in runs])
        pct   = np.array([r[1] for r in runs])
        rows.append((inh, rates.mean(), rates.std(), pct.mean()))
        print(f"inhibition {inh:<6} bursts/s {rates.mean():.3f} +/- {rates.std():.3f}"
              f"   time in burst {pct.mean():.1f}%")

    with open(OUT / "m2_burst_rate_vs_inhibition.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["inhibition", "bursts_per_s_mean", "bursts_per_s_std", "percent_time_in_burst"])
        w.writerows(rows)

    inh = [r[0] for r in rows]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.errorbar(inh, [r[1] for r in rows], yerr=[r[2] for r in rows], marker="o", capsize=3)
    ax.set_xlabel("global inhibition (brake strength)")
    ax.set_ylabel("bursts per second")
    ax.set_title(f"More brake, fewer bursts ({len(SEEDS)} runs of {SECONDS} s each)")
    ax.set_ylim(bottom=0)
    fig.tight_layout()
    fig.savefig(OUT / "m2_burst_rate_vs_inhibition.png", dpi=150)


if __name__ == "__main__":
    main()
