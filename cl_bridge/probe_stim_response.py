"""
probe_stim_response.py — the end-to-end check, and the number for the README.

WHY: this is the same thing a CL1 user does on day one (stimulate a channel,
look for evoked spikes), run through the real CL API. If it works here, the
same script runs against a CL1 or a recording without changes.

Run from this folder (so the subprocess can import lif_culture):
    CL_SDK_ACCELERATED_TIME=1 CL_SDK_VISUALISATION=0 python probe_stim_response.py
"""

import numpy as np

import cl
from cl import StimDesign

STIM_CHANNEL = 27
N_PULSES     = 20
PULSE_EVERY_S = 1.0
WINDOW_MS    = 10          # count spikes this long after each stim
TICKS_PER_S  = 100         # 10 ms ticks
FPS          = 25_000
FRAMES_PER_MS = 25


def main():
    cl.sim.set_simulator_data_source(
        "lif_culture:create_source",
        config={"noise_std": 2.7, "stim_gain": 4.0, "seed": 1},
    )

    stim_ts = []     # timestamps you stimulated at
    spikes  = []     # (timestamp, channel) of every detected spike

    with cl.open() as neurons:
        for tick in neurons.loop(TICKS_PER_S, stop_after_seconds=N_PULSES * PULSE_EVERY_S):
            spikes += [(s.timestamp, s.channel) for s in tick.analysis.spikes]
            if tick.iteration % int(TICKS_PER_S * PULSE_EVERY_S) == 0:
                neurons.stim(STIM_CHANNEL, StimDesign(160, -1.0, 160, 1.0))
                stim_ts.append(tick.iteration_timestamp)

    win = WINDOW_MS * FRAMES_PER_MS
    ch27 = sorted(t for t, c in spikes if c == STIM_CHANNEL)
    others = [(t, c) for t, c in spikes if c != STIM_CHANNEL]
    evoked, latencies = [], []
    for ts in stim_ts:
        hits = [t - ts for t in ch27 if 0 <= t - ts < win]
        evoked.append(len(hits))
        if hits:
            latencies.append(hits[0] / FRAMES_PER_MS)
    in_win = sum(evoked)
    total_win_frames = len(stim_ts) * win
    span = (stim_ts[-1] + win - stim_ts[0]) if stim_ts else 1
    outside = len(ch27) - in_win
    base_per_window = outside / max(span - total_win_frames, 1) * win

    responded = sum(1 for e in evoked if e)
    print(f"stims delivered           : {len(stim_ts)}")
    print(f"trials with evoked spike  : {responded} of {len(stim_ts)}")
    print(f"evoked spikes per stim    : {in_win / max(len(stim_ts), 1):.2f}")
    print(f"baseline per {WINDOW_MS} ms window : {base_per_window:.3f}")
    print(f"mean first-spike latency  : {np.mean(latencies):.2f} ms" if latencies else "latency: n/a")
    live_other = 64 - 5 - 1
    o_in = sum(1 for t, c in others if any(0 <= t - ts < win for ts in stim_ts))
    o_win_rate = o_in / max(len(stim_ts), 1) / live_other
    o_base = (len(others) - o_in) / max(span - total_win_frames, 1) * win / live_other
    print(f"other channels, per {WINDOW_MS} ms window per channel: "
          f"after stim {o_win_rate:.3f} vs baseline {o_base:.3f}")


if __name__ == "__main__":
    main()
