# cl_bridge — a pretend brain-cell culture for testing

This folder holds a small computer model of a dish of brain cells.
It plugs into Cortical Labs' `cl-sdk`, so a program written for the real
CL1 device can be tried out on the model first.

**It is only a simulation.** It does not tell us how real cells or real
seizures behave.

![Spikes of the simulated culture over 10 seconds](../results/m2_raster.png)

*Each dot is a spike. The orange bands are bursts: nearly all electrodes fire at once.*

## What it does

- The dish has 64 electrodes in an 8 by 8 grid. 5 of them are switched off
  (they are grounded or used as a reference), so 59 are "live".
- Each electrode has one simple model neuron next to it.
- When a program sends a small electric pulse (a "stim") to an electrode,
  that neuron fires. The ordinary simulator in `cl-sdk` ignores stims.
  This one reacts to them.
- Neighbouring electrodes can excite each other. With enough of this,
  one spike sets off a wave, and the whole grid fires together.
  We call that a **burst**. It is a rough stand-in for a seizure.
- One setting, **inhibition**, works like a brake. More brake means fewer bursts.

## One assumption you should know about

A pulse in this model only makes cells fire. To let stimulation calm the
culture down, there is an optional setting, `stim_brake`. When it is on, each
pulse also adds some inhibition that fades over about a second. It is off by
default. The number we use is a guess, not a measurement. See `../loop/README.md`.

## Files

| File | What it is for |
|---|---|
| `lif_culture.py` | The model itself |
| `bursts.py` | The rule that says "the culture is bursting right now" |
| `test_lif_culture.py` | Quick checks. Run with `python -m pytest -q` |
| `probe_stim_response.py` | Sends 20 pulses through the real CL API and counts the reaction |
| `burst_sweep.py` | Turns the brake up step by step and plots how bursts drop |

## What a burst means here

A burst is "on" when more than 30% of the live electrodes (more than 17 of 59)
have fired within the last 20 milliseconds. Each switch from off to on
counts as one burst.

## Results so far

**Step 1, reaction to a pulse** (`probe_stim_response.py`, seed 1):

- A 1 microamp pulse made a spike within 10 ms in 20 of 20 tries.
- The first spike came about 1.3 ms after the pulse.
- Spikes that were not caused by a pulse were rare: about 0.02 per 10 ms window.
- Other electrodes did not react to the pulse.

**Step 2, bursts and the brake** (`burst_sweep.py`, 5 runs of 60 s each):

| Brake (inhibition) | Bursts per second | Time spent in a burst |
|---|---|---|
| 0 (none) | 0.43 (one every 2 to 3 s) | 0.8% |
| 0.01 | 0.21 | 0.3% |
| 0.02 | 0.05 | 0.1% |
| 0.03 | 0.01 | 0.0% |

![Bursts per second as the brake gets stronger](../results/m2_burst_rate_vs_inhibition.png)

## How to run

```
python3.12 -m venv .venv && source .venv/bin/activate
pip install cl-sdk pytest matplotlib
python -m pytest -q
CL_SDK_ACCELERATED_TIME=1 CL_SDK_VISUALISATION=0 python probe_stim_response.py
python burst_sweep.py
```

Run these from inside this folder.

`cl-sdk` has a non-commercial licence (CC-BY-NC-4.0). We use it but do not copy its code.
