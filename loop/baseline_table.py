"""
baseline_table.py — milestone 3: loop off versus loop on, same seeds.

Writes ../results/m3_counter_baseline.csv and a second csv that shows what
happens to the result when the controller's settings change.
Run from this folder:   python baseline_table.py
"""

import csv
from pathlib import Path

import numpy as np

from counter_controller import CounterController
from run_loop import run, spread_channels

OUT     = Path(__file__).resolve().parent.parent / "results"
SECONDS = 60
SEEDS   = (1, 2, 3, 4, 5)
MAIN    = dict(threshold=6, window_ms=20, holdoff_ms=200, n_channels=4)


def make(threshold, window_ms, holdoff_ms, n_channels):
    return CounterController(threshold, window_ms, holdoff_ms, spread_channels(n_channels))


def average(cfg):
    runs = [run(make(**cfg) if cfg else None, SECONDS, seed) for seed in SEEDS]
    return {k: float(np.mean([r[k] for r in runs])) for k in runs[0]}, runs


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    off, off_runs = average(None)
    on,  on_runs  = average(MAIN)
    print(f"{'seed':>4} | {'burst time OFF %':>16} {'ON %':>6} | {'pulses':>6} {'charge nC':>9}")
    for seed, a, b in zip(SEEDS, off_runs, on_runs):
        print(f"{seed:>4} | {a['pct_in_burst']:>16.2f} {b['pct_in_burst']:>6.2f} | "
              f"{b['pulses']:>6} {b['charge_nC']:>9.1f}")
    print(f"mean | {off['pct_in_burst']:>16.2f} {on['pct_in_burst']:>6.2f} | "
          f"{on['pulses']:>6.0f} {on['charge_nC']:>9.1f}")

    with open(OUT / "m3_counter_baseline.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["loop", "bursts_per_min", "percent_time_in_burst", "pulses", "charge_nC"])
        w.writerow(["off", off["bursts_per_min"], off["pct_in_burst"], 0, 0])
        w.writerow(["on", on["bursts_per_min"], on["pct_in_burst"], on["pulses"], on["charge_nC"]])

    print("\nWhat if the controller's settings change? (mean of 5 seeds)")
    with open(OUT / "m3_counter_settings.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["threshold_spikes", "holdoff_ms", "channels", "percent_time_in_burst", "pulses", "charge_nC"])
        for threshold in (4, 6, 10):
            for n_ch in (1, 4):
                for hold in (200, 1000):
                    cfg = dict(threshold=threshold, window_ms=20, holdoff_ms=hold, n_channels=n_ch)
                    m, _ = average(cfg)
                    w.writerow([threshold, hold, n_ch, m["pct_in_burst"], m["pulses"], m["charge_nC"]])
                    print(f"threshold {threshold:>2} hold {hold:>4} ms channels {n_ch}: "
                          f"burst time {m['pct_in_burst']:.2f}%  charge {m['charge_nC']:.0f} nC")


if __name__ == "__main__":
    main()
