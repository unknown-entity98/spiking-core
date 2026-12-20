"""
run_loop.py — run the culture with or without a controller, through the real CL API.

Same seed + same culture settings every time, so "off" and "on" differ only
by the controller. Numbers it reports:
  - bursts per minute and % of time in a burst
  - how many pulses were sent, and the total electric charge (nC)

Run from this folder:   python run_loop.py
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRIDGE = HERE.parent / "cl_bridge"
sys.path.insert(0, str(BRIDGE))
# The simulator runs in a separate process that has to import lif_culture too.
os.environ["PYTHONPATH"] = str(BRIDGE) + os.pathsep + os.environ.get("PYTHONPATH", "")
os.environ.setdefault("CL_SDK_ACCELERATED_TIME", "1")
os.environ.setdefault("CL_SDK_VISUALISATION", "0")

import numpy as np

import cl
from cl import ChannelSet, StimDesign

from bursts import burst_state, count_bursts
from counter_controller import CounterController
from lif_culture import BURST_PRESET, DEAD_CHANNELS

TICKS_PER_S = 100                       # 10 ms per loop step
PULSE       = StimDesign(160, -1.0, 160, 1.0)
PULSE_nC    = (160 * 1.0 + 160 * 1.0) / 1000     # charge of one pulse on one channel

# ASSUMPTION (see cl_bridge/README.md): a pulse also recruits inhibition for a while.
CULTURE = dict(BURST_PRESET, stim_brake=0.05, stim_gain=4.0)

LIVE = [c for c in range(64) if c not in DEAD_CHANNELS]


def spread_channels(n):
    """n live channels spread evenly over the grid."""
    return tuple(int(LIVE[i]) for i in np.linspace(0, len(LIVE) - 1, n).astype(int))


def run(controller, seconds=60, seed=1, culture=CULTURE):
    cl.sim.set_simulator_data_source("lif_culture:create_source", config=dict(culture, seed=seed))
    spike_ms, spike_ch, pulses = [], [], 0
    with cl.open() as neurons:
        for tick in neurons.loop(TICKS_PER_S, stop_after_seconds=seconds):
            this = [(s.timestamp / 25.0, s.channel) for s in tick.analysis.spikes]
            spike_ms += [int(t) for t, _ in this]
            spike_ch += [c for _, c in this]
            if controller is not None:
                now_ms = tick.iteration_timestamp / 25.0
                chans = controller.update(now_ms, [t for t, _ in this])
                if chans:
                    neurons.stim(ChannelSet(*chans), PULSE)
                    pulses += len(chans)
    # Count the same number of full milliseconds every run.
    n_ms = seconds * 1000
    keep = [i for i, t in enumerate(spike_ms) if 0 <= t < n_ms]
    state = burst_state([spike_ms[i] for i in keep], [spike_ch[i] for i in keep], n_ms)
    return dict(
        bursts_per_min = count_bursts(state) * 60.0 / seconds,
        pct_in_burst   = float(state.mean() * 100),
        pulses         = pulses,
        charge_nC      = pulses * PULSE_nC,
        spikes         = len(keep),
    )


if __name__ == "__main__":
    off = run(None, seed=1)
    on  = run(CounterController(6, 20, 200, spread_channels(4)), seed=1)
    print("off", off)
    print("on ", on)
