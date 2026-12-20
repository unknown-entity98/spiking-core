"""
test_lif_culture.py — check LIFCulture WITHOUT starting the simulator.

WHY: when the SDK subprocess fails, the error is far from your code. Call
the class directly first, the same way the producer does (open, on_stims,
read), and only move to probe_stim_response.py once these pass.

Run:  pytest -q test_lif_culture.py
"""

import itertools

import numpy as np
from cl.sim import DataSourceStim

from lif_culture import DEAD_CHANNELS, FPS, FRAMES_PER_STEP, LIFCulture


def make_source(**kw):
    src = LIFCulture(**kw)
    src.open()
    return src


def test_shapes_and_window():
    src = make_source(noise_std=3.0)
    batch = src.read(0, 250)
    assert batch.frames is None or (
        batch.frames.shape == (250, 64) and batch.frames.dtype == np.int16
    )
    assert all(0 <= s.timestamp < 250 for s in batch.spikes)


def _all_spikes(src, sizes):
    out, t = [], 0
    for n in sizes:
        out += [(s.timestamp, s.channel) for s in src.read(t, n).spikes]
        t += n
    return out, t


def test_unaligned_reads_lose_nothing():
    kw = dict(noise_std=3.0, seed=5)
    one, _ = _all_spikes(make_source(**kw), [FPS])
    assert one, "noise too low for this test to mean anything"
    sizes, total = [], 0
    for n in itertools.cycle([7, 13, 250, 1, 24, 26, 999]):
        n = min(n, FPS - total)
        sizes.append(n)
        total += n
        if total == FPS:
            break
    many, _ = _all_spikes(make_source(**kw), sizes)
    # The many-read run has simulated only whole steps; compare spikes it has released.
    assert many == one   # FPS is a whole number of steps, so nothing is withheld


def test_dead_channels_silent():
    src = make_source(noise_std=50.0)
    spikes, _ = _all_spikes(src, [FPS])
    assert spikes
    assert not {ch for _, ch in spikes} & set(DEAD_CHANNELS)
    # stims on dead channels are ignored too
    src.on_stims([DataSourceStim(timestamp=FPS + 10, channel=0,
                  phase_durations_us=(160, 160), phase_currents_uA=(-1.0, 1.0))])
    assert src.pending == []


def test_stim_evokes_spike():
    src = make_source(noise_std=0.0, stim_gain=4.0)
    stim = DataSourceStim(
        timestamp=1000, channel=27,
        phase_durations_us=(160, 160), phase_currents_uA=(-1.0, 1.0),
    )
    src.on_stims([stim])
    spikes = src.read(0, 1000 + 250).spikes
    assert [(s.channel) for s in spikes] == [27]
    assert 1000 <= spikes[0].timestamp < 1250


def _stim27():
    return DataSourceStim(timestamp=1000, channel=27,
                          phase_durations_us=(160, 160), phase_currents_uA=(-1.0, 1.0))


def test_no_coupling_means_no_spread():
    src = make_source(noise_std=0.0, stim_gain=4.0, coupling=0.0)
    src.on_stims([_stim27()])
    assert {s.channel for s in src.read(0, 2500).spikes} == {27}


def test_coupling_spreads_to_neighbours():
    src = make_source(noise_std=0.0, stim_gain=4.0, coupling=1.5, depression=0.0)
    src.on_stims([_stim27()])
    channels = {s.channel for s in src.read(0, 2500).spikes}
    assert {19, 35, 26, 28} <= channels          # up, down, left, right of 27
    assert not channels & set(DEAD_CHANNELS)


def test_inhibition_reduces_bursting():
    from bursts import burst_state, count_bursts
    from lif_culture import BURST_PRESET

    def n_bursts(inh):
        src = make_source(**BURST_PRESET, inhibition=inh, seed=3)
        sp = src.read(0, FPS * 30).spikes
        st = burst_state([s.timestamp // 25 for s in sp], [s.channel for s in sp], 30_000)
        return count_bursts(st)

    assert n_bursts(0.0) >= 5
    assert n_bursts(0.03) < n_bursts(0.0) / 3


def test_stim_brake_off_by_default_and_works_when_on():
    from bursts import burst_state, count_bursts
    from lif_culture import BURST_PRESET

    def bursts_with_stims(stim_brake):
        src = make_source(**BURST_PRESET, stim_brake=stim_brake, stim_gain=4.0, seed=3)
        src.on_stims([DataSourceStim(timestamp=t, channel=27,
                      phase_durations_us=(160, 160), phase_currents_uA=(-1.0, 1.0))
                      for t in range(0, FPS * 20, 5000)])   # a pulse every 200 ms
        sp = src.read(0, FPS * 20).spikes
        return count_bursts(burst_state([s.timestamp // 25 for s in sp],
                                        [s.channel for s in sp], 20_000))

    assert bursts_with_stims(0.0) > 2 * bursts_with_stims(0.2)
