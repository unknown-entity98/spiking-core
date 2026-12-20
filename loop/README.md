# loop — a controller that tries to calm the culture

This folder holds the controllers. A controller watches the spikes coming
from the culture (`cl_bridge/`) and decides when to send electric pulses.
It talks to the culture only through the normal CL API, so the same code
could later be tried on a real CL1.

## The baseline controller

It is deliberately simple:

1. Count the spikes seen in the last 20 ms.
2. If there are 6 or more, send one pulse on each of 4 electrodes spread across the grid.
3. Then wait 200 ms before it is allowed to do it again.

Any smarter controller (milestone 4) has to beat this one, or it is not worth building.

## Result (milestone 3)

5 runs of 60 seconds. Same random seed for "off" and "on".

| | Time spent in a burst | Pulses sent | Charge delivered |
|---|---|---|---|
| Controller off | 0.85% | 0 | 0 nC |
| Controller on | 0.07% | 175 | 56 nC |

The controller cut time in burst by about 12 times. Details per seed are in
`../results/m3_counter_baseline.csv`. The table of other settings is in
`../results/m3_counter_settings.csv`. In short:

- A lower threshold and more electrodes calm the culture more, but cost more charge.
- A single electrode with a long wait is cheap, but calms it less.

## Read this before trusting the result

The model has one assumption that decides the outcome:

> **When a pulse is sent, the culture also gets extra inhibition for about one second.**

We added it on purpose. Without it, a pulse can only make cells fire, so
stimulating can only cause more bursts. We checked this
(`control_no_inhibition.py`): with the assumption turned off, the same
controller made things **worse** (1.59% of time in burst instead of 0.85%).

So this result does **not** show that stimulation calms real seizures.
It shows how much charge the controller needs **if** a pulse has a calming effect of
this size. The size of that effect (`stim_brake`) is a number we picked, not one we measured.

Two more limits:

- A burst in this model is a short wave of about 20 ms. By the time the controller
  sees it, it is almost over. The controller helps by making the **next** bursts less likely,
  not by stopping the current one.
- The charge is counted per pulse (0.32 nC per electrode). It is not yet the full energy cost.
  That comes in milestone 4.

## Files

| File | What it is for |
|---|---|
| `counter_controller.py` | The decision rule. No CL API inside, so it is easy to test. |
| `test_counter_controller.py` | Quick checks. Run `python -m pytest -q` here. |
| `run_loop.py` | Runs the culture with or without a controller and measures the result |
| `baseline_table.py` | Makes the tables above |
| `control_no_inhibition.py` | The check with the assumption turned off |

Run everything from inside this folder. The table takes about 5 minutes.
