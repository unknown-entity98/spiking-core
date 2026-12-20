# spiking-core

**A testbed for calming seizure-like bursts with spiking neural networks, and for
counting what the whole loop costs in energy.**

Implants for epilepsy run on a battery for years. Every bit of energy spent on
*detecting* a seizure and *stimulating* the brain shortens that. This project asks:

> When a spiking controller stops bursts, how much energy does the **whole loop**
> really use, and does making the controller fire less make a real difference?

![The testbed: culture, controller and energy meter in a loop](results/overview_loop.png)

Everything here is a **simulation**. It does not tell us how real neurons or real
seizures behave.

## What we found so far

### 1. A simulated culture that reacts to stimulation and can burst

Sixty-four electrodes in an 8 by 8 grid, each with a model neuron. Neighbours
excite each other, so one spike can set off a wave. Each orange band is a burst.

![Spikes over 10 seconds, with bursts shaded](results/m2_raster.png)

A "brake" setting (inhibition) controls how often it bursts. More brake, fewer bursts:

![Bursts per second against brake strength](results/m2_burst_rate_vs_inhibition.png)

### 2. A simple controller can calm it, but only if pulses calm cells

The baseline controller counts spikes and sends pulses when there are too many.

![Time in burst: loop off, loop on, and loop on without a calming effect](results/m3_baseline_bars.png)

We had to **assume** that a pulse calms the culture for a while, because in our
model a pulse otherwise only makes cells fire. Without that assumption the
controller makes things worse. So we tried 15 versions of the assumption:

![How well the controller works for each assumed calming effect](results/m3_assumption_heatmap.png)

More charge calms the culture more, as expected:

![Charge spent against time left in bursts](results/m3_tradeoff.png)

### 3. Counting memory changes the energy picture

Most papers count only *spikes × additions*. A real chip also reads and writes
every neuron's state at every step. For a small network that makes the estimate
about **900 times** bigger. Stimulation costs more than the controller only once
pulses are strong enough (about 1 mA for an implant).

![Energy per second: controller compared with stimulation](results/m4_break_even.png)

## Where things stand

| Step | What | Status |
|---|---|---|
| 1 | Culture reacts to a pulse (`cl_bridge/`) | Done |
| 2 | Culture bursts by itself, and a brake slows it (`cl_bridge/`) | Done. Bursts last only about 20 ms |
| 3 | Baseline spike-counter controller (`loop/`) | Done. Depends on an assumption we tested |
| 4 | Energy model (`energy/`) | Done. Real spiking controllers still to build |
| 4 | Spiking (LIF and ILIF) controllers, compared at equal burst time removed | Next |
| 5 | Predict bursts instead of reacting to them | Maybe later |

The full plan is in `plan.md`.

## Honest limits

- The "pulses calm cells" effect is **our assumption**, not a measurement.
- Bursts here are short waves of about 20 ms, not long seizures.
- The energy costs per operation are rough estimates and must be checked against the source paper.
- No network is trained yet. `lif.c` and `shd_reader.c` (an early C experiment with the
  [Spiking Heidelberg Dataset](https://zenkelab.org/resources/spiking-heidelberg-datasets-shd/))
  run one forward pass with random weights.

## Folders

| Folder | What is in it |
|---|---|
| `cl_bridge/` | The simulated culture, plugged into Cortical Labs' `cl-sdk` |
| `loop/` | Controllers that watch spikes and send pulses |
| `energy/` | The energy model and the break-even chart |
| `results/` | Every chart and table, plus `make_charts.py` to redraw them |

Each folder has its own README in plain language.

## Try it

```
python3.12 -m venv .venv && source .venv/bin/activate
pip install cl-sdk pytest matplotlib
cd cl_bridge && python -m pytest -q          # check the culture
cd ../loop   && python baseline_table.py     # loop off versus on (about 5 minutes)
cd ../energy && python break_even.py         # energy chart
```

`cl-sdk` has a non-commercial licence (CC-BY-NC-4.0). We use it but do not copy its code.
