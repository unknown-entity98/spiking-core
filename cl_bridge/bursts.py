"""
bursts.py — decide when the culture is "in a burst".

Burst definition (the one the plan asks us to state):
  A burst is ON while MORE THAN 30% of the live channels (more than 17 of 59)
  have fired at least once inside the last 20 ms. Each time it switches from
  OFF to ON, that counts as one burst.
"""

import numpy as np

N_CHANNELS = 64
N_LIVE     = 59      # 64 minus the 5 dead channels
BURST_FRAC = 0.30    # share of live channels that must fire...
BURST_WIN_MS = 20    # ...within this many milliseconds


def burst_state(spike_ms, spike_ch, duration_ms):
    """Return a bool array, one entry per millisecond: True while in a burst."""
    spike_ms = np.asarray(spike_ms, dtype=int)
    spike_ch = np.asarray(spike_ch, dtype=int)
    fired = np.zeros((duration_ms + BURST_WIN_MS, N_CHANNELS), dtype=np.int32)
    if len(spike_ms):
        fired[spike_ms, spike_ch] = 1
    running = np.cumsum(fired, axis=0)
    in_window = running[BURST_WIN_MS:] - running[:-BURST_WIN_MS]   # fired in last 20 ms
    n_active = (in_window > 0).sum(axis=1)
    return n_active[:duration_ms] > BURST_FRAC * N_LIVE


def count_bursts(state):
    """Number of OFF -> ON switches."""
    return int((state[1:] & ~state[:-1]).sum()) + int(state[0])
