"""
lif_culture.py — spiking-core's LIF layer as a Cortical Labs cl-sdk data source.

WHY THIS EXISTS
  cl-sdk's default simulator replays a recording or makes Poisson noise.
  Neither reacts to neurons.stim(), so a CL1 app's closed loop is really
  open when you test it locally. This file puts a small LIF population
  behind the CL API: stims go in through on_stims(), spikes come out of
  read(). Any CL app (their notebooks included) can then run against a
  model that responds.

  It is a simulation for developing CL1 apps. It says nothing about how
  real neurons behave.

CHECKED AGAINST: cl-sdk 1.0.1 source (cl/sim/_data_source.py,
  cl/_sim/_data_producer.py). Requires Python 3.12+.

HOW THE SDK DRIVES THIS CLASS (from the producer source)
  1. metadata is read once, in the parent AND in the subprocess.
  2. open() runs only in the subprocess. Allocate state here, not __init__.
  3. Loop: on_stims(stims up to t) is called, THEN read(t, n). So by the
     time read() covers a window, every stim in it has already arrived.
  4. Frames: int16 (n, 64). Returning frames=None gives zero frames, which
     is fine for step 1.
  5. Spikes: DataSourceSpike(timestamp, channel). Timestamp must lie in
     [from_timestamp, from_timestamp + frame_count). 25 frames = 1 ms.

STEP 1 (one afternoon): one LIF neuron per electrode, no connections.
  Background noise makes it fire slowly; a stim on channel c kicks
  neuron c. Done when probe_stim_response.py shows the stimulated channel
  firing far more in the 10 ms after a stim than in its baseline.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from cl.sim import (
    DataSourceBatch,
    DataSourceSpike,
    DataSourceStim,
    SimulatorDataSource,
    SimulatorDataSourceMetadata,
)

N_CHANNELS = 64
FPS        = 25_000                 # the SDK rejects any other rate
FRAMES_PER_STEP = 25                # 1 ms LIF step, same dt as your lif.c

GRID = 8   # electrodes sit on an 8x8 grid; channel = row * 8 + column (assumed layout)

# The CL API ignores stims on these, so keep them silent too.
DEAD_CHANNELS = (0, 4, 7, 56, 63)   # grounded 0,7,56,63; reference 4


# Settings that make the culture burst by itself (found by sweeping, see burst_sweep.py).
# Inhibition is left out on purpose: it is the knob you turn.
BURST_PRESET = dict(noise_std=1.8, coupling=1.0, depression=0.2, tau_rec_ms=1000.0)


class LIFCulture(SimulatorDataSource):

    def __init__(
        self,
        tau_ms: float     = 20.0,   # match lif.c
        v_thresh: float   = 1.0,
        refractory_ms: int = 5,
        noise_std: float  = 2.7,    # ~2 Hz spontaneous per live channel (measured)
        stim_gain: float  = 4.0,    # V kick per nC; 1 uA biphasic = 0.32 nC -> 1.28 > v_thresh
        seed: int         = 0,
        coupling: float   = 0.0,    # V kick a neuron gets per spiking neighbour (0 = milestone 1)
        depression: float = 0.2,    # each spike weakens that neuron's output by this fraction...
        tau_rec_ms: float = 1000.0, # ...and it recovers over about this long (what ends a burst)
        stim_brake: float = 0.0,    # ASSUMPTION: each nC of stim also adds this much inhibition...
        brake_tau_ms: float = 1000.0, # ...which fades over about this long. 0 = stim only excites
        inhibition: float = 0.0,    # global brake: V drop for everyone, per channel that fired last ms
    ):
        # Only store config here. __init__ also runs in the parent process.
        self.tau_ms        = tau_ms
        self.v_thresh      = v_thresh
        self.refractory_ms = refractory_ms
        self.noise_std     = noise_std
        self.stim_gain     = stim_gain
        self.seed          = seed
        self.coupling      = coupling
        self.inhibition    = inhibition
        self.depression    = depression
        self.stim_brake    = stim_brake
        self.brake_tau_ms  = brake_tau_ms
        self.tau_rec_ms    = tau_rec_ms

    @property
    def metadata(self) -> SimulatorDataSourceMetadata:
        # Stateful model, so we cannot jump to an arbitrary timestamp.
        # Pure numpy can run faster than real time, so accelerated is OK.
        return SimulatorDataSourceMetadata(
            channel_count        = N_CHANNELS,
            duration_frames      = None,
            seekable             = False,
            supports_accelerated = True,
        )

    def open(self) -> None:
        # Per-process state lives here, not in __init__ (which also runs in the parent).
        self.V          = np.zeros(N_CHANNELS)
        self.refrac     = np.zeros(N_CHANNELS, dtype=int)   # steps left in refractory
        self.rng        = np.random.default_rng(self.seed)
        self.pending: list[tuple[int, int, float]] = []     # (timestamp, channel, charge_nC)
        self.t_sim      = 0                                 # first frame NOT yet simulated
        self.spikes_out: list[DataSourceSpike] = []         # simulated, not yet returned
        self._dead      = np.zeros(N_CHANNELS, dtype=bool)
        self._dead[list(DEAD_CHANNELS)] = True
        self._n_live = int((~self._dead).sum())
        self._prev_spikes = np.zeros(N_CHANNELS)   # who fired in the previous step
        # Neighbour map: up/down/left/right on the grid, live channels only.
        A = np.zeros((N_CHANNELS, N_CHANNELS))
        for ch in range(N_CHANNELS):
            r, c = divmod(ch, GRID)
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < GRID and 0 <= cc < GRID:
                    A[ch, rr * GRID + cc] = 1.0
        A[self._dead, :] = 0.0
        A[:, self._dead] = 0.0
        self._adj = A
        self.brake = 0.0               # extra inhibition left over from recent stims
        self.R = np.ones(N_CHANNELS)   # how strong each neuron's output is (1 = fresh)

    def on_stims(self, stims: Sequence[DataSourceStim]) -> None:
        # The producer hands over every stim up to the current time at once.
        # V is not touched here: the kick is applied inside the step whose window
        # contains the stim timestamp, so the response lands at the right time.
        for stim in stims:
            if stim.channel in DEAD_CHANNELS:
                continue
            charge_nC = sum(
                abs(d * i) for d, i in zip(stim.phase_durations_us, stim.phase_currents_uA)
            ) / 1000.0
            self.pending.append((stim.timestamp, stim.channel, charge_nC))

    def _step(self, step_start_ts: int) -> list[int]:
        """Advance every neuron by one 1 ms step. Return channels that spiked."""
        # Background drive.
        I = self.rng.normal(size=N_CHANNELS) * self.noise_std

        # Stim kick. Design decision: with dt/tau = 1/20 a stim current fed through
        # the leak would add only ~5% of its size to V in one step, so a 1 ms step
        # could never cross threshold from the stim alone. A biphasic pulse is
        # over in 0.32 ms, far shorter than a step, so it is closer to an impulse
        # than to a current held for 1 ms. The kick therefore goes straight into V
        # (V += stim_gain * charge), after the leak update and before the spike
        # check, so one pulse can fire the neuron in the same step.
        kick = np.zeros(N_CHANNELS)
        step_end = step_start_ts + FRAMES_PER_STEP
        still_pending = []
        for ts, ch, charge in self.pending:
            if step_start_ts <= ts < step_end:
                kick[ch] += self.stim_gain * charge
                self.brake += self.stim_brake * charge
            elif ts >= step_end:
                still_pending.append((ts, ch, charge))
            # ts < step_start_ts: stale (arrived late); dropped
        self.pending = still_pending

        # Recurrent input from the PREVIOUS step (so a spike reaches its neighbours
        # 1 ms later). Neighbours excite; the global brake pulls everyone down in
        # proportion to how much of the grid just fired.
        self.brake *= np.exp(-1.0 / self.brake_tau_ms)
        if self.coupling or self.inhibition or self.brake:
            kick += self.coupling * (self._adj @ (self._prev_spikes * self.R))
            kick -= (self.inhibition + self.brake) * self._prev_spikes.sum()

        in_refrac = self.refrac > 0
        self.refrac[in_refrac] -= 1
        self.V[in_refrac] = 0.0                       # held at reset

        active = ~in_refrac
        self.V[active] += (-self.V[active] + I[active]) / self.tau_ms
        self.V[active] += kick[active]

        fired = active & (self.V >= self.v_thresh) & ~self._dead
        self.V[fired] = 0.0
        self.refrac[fired] = self.refractory_ms
        self.V[self._dead] = 0.0
        np.maximum(self.V, -1.0, out=self.V)          # keep the brake from going absurdly low
        self._prev_spikes = fired.astype(float)
        self.R[fired] *= (1.0 - self.depression)
        self.R += (1.0 - self.R) / self.tau_rec_ms
        return np.flatnonzero(fired).tolist()

    def read(self, from_timestamp: int, frame_count: int) -> DataSourceBatch:
        end_ts = from_timestamp + frame_count
        while self.t_sim + FRAMES_PER_STEP <= end_ts:
            # Stamp the spike at the LAST frame of its step, not the first. A step is
            # only simulated once its whole window is inside a read, so this stamp
            # is always >= the previous read's end and can never fall behind
            # from_timestamp (stamping at the step start loses spikes that way).
            for ch in self._step(self.t_sim):
                self.spikes_out.append(
                    DataSourceSpike(timestamp=self.t_sim + FRAMES_PER_STEP - 1, channel=ch)
                )
            self.t_sim += FRAMES_PER_STEP

        # Read windows are not aligned to 1 ms steps: return what falls inside
        # [from, end) and keep the rest for the next call.
        ready = [s for s in self.spikes_out if from_timestamp <= s.timestamp < end_ts]
        self.spikes_out = [s for s in self.spikes_out if s.timestamp >= end_ts]
        return DataSourceBatch(frames=None, spikes=ready)


def create_source(**config) -> SimulatorDataSource:
    """Factory the SDK imports by path: "lif_culture:create_source"."""
    return LIFCulture(**config)
