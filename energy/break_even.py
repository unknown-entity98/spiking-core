"""
break_even.py — at what pulse strength does stimulation cost more than the controller?

We take one real 60 s run of the baseline controller (spike and pulse counts
from the culture simulation), then ask: if each pulse were sent at current X
into an electrode of impedance Z, how many joules per second go into
(a) the controller's computing and (b) the stimulation?

Run from this folder:   python break_even.py
Writes ../results/m4_break_even.png and .csv
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "loop"))
from counter_controller import CounterController
from run_loop import run, spread_channels

from energy_model import (counter_energy, snn_memory_aware_energy, snn_sop_energy,
                          stim_pulse_energy)

OUT = HERE.parent / "results"
SECONDS, TICKS = 60, 100
PHASES = (160e-6, 160e-6)                       # same pulse shape the loop uses

# ONE real run supplies the spike and pulse counts.
r = run(CounterController(6, 20, 200, spread_channels(4)), SECONDS, seed=1)
spikes_s = r["spikes"] / SECONDS
pulses_s = r["pulses"] / SECONDS                # pulses on single electrodes, per second
steps_s  = TICKS

controller = {
    "counter (this baseline)":          counter_energy(spikes_s, steps_s),
    # Illustrative only: a 64-neuron, all-to-all LIF layer fed by the same spikes.
    "small LIF net, spikes x adds only": snn_sop_energy(spikes_s, fan_out=64),
    "small LIF net, with memory":        snn_memory_aware_energy(spikes_s, 64, 64, 1000),
}

currents = np.logspace(-6, -2, 200)             # 1 uA ... 10 mA
impedances = {"100 kOhm (culture electrode, assumed)": 100e3, "1 kOhm (implant, assumed)": 1e3}


def stim_per_s(i, z):
    return pulses_s * stim_pulse_energy(i, z, PHASES)


def main():
    OUT.mkdir(exist_ok=True)
    print(f"from the loop run: {spikes_s:.1f} spikes/s seen, {pulses_s:.2f} pulses/s sent")
    for k, v in controller.items():
        print(f"controller energy, {k}: {v:.2e} J per second")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    for (name, z), color in zip(impedances.items(), ("#2b6cb0", "#dd6b20")):
        ax.loglog(currents * 1e6, [stim_per_s(i, z) for i in currents], color=color, lw=2,
                  label=f"stimulation, {name}")
    for (name, e), ls in zip(controller.items(), ("-", "--", ":")):
        ax.axhline(e, color="#4a5568", ls=ls, label=f"controller: {name}")
    ax.set_xlabel("pulse current (microamps)"); ax.set_ylabel("energy per second (joules)")
    ax.set_title("Which costs more, thinking or stimulating?")
    ax.legend(fontsize=7, loc="upper left"); ax.grid(alpha=0.3, which="both")
    fig.tight_layout(); fig.savefig(OUT / "m4_break_even.png", dpi=150)

    with open(OUT / "m4_break_even.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["controller", "controller_J_per_s", "impedance_ohm", "break_even_current_uA"])
        for cname, e in controller.items():
            for _, z in impedances.items():
                # energy per second = pulses_s * I^2 * Z * sum(t)  ->  solve for I
                i = (e / (pulses_s * z * sum(PHASES))) ** 0.5
                w.writerow([cname, e, z, i * 1e6])
                print(f"break-even  {cname:<36} Z={z:>8.0f} ohm: {i*1e6:10.1f} uA")


if __name__ == "__main__":
    main()
