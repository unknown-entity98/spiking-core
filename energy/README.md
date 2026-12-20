# energy — what does the whole loop cost?

Most papers on spiking networks count energy like this: *number of spikes ×
cost of one addition*. That leaves out two things a real chip pays for:

1. **Memory.** Every neuron's state has to be read and written back at every
   time step, even when nothing spikes. Every weight has to be fetched too.
2. **The stimulation itself.** The pulses sent into the tissue use electricity.

`energy_model.py` counts all three separately, so they can be compared.

## First result: thinking versus stimulating

We took a real 60-second run of the baseline controller (about 18 spikes seen
and 3 pulses sent per second) and asked how many joules per second go into
the controller and into the stimulation.

![Energy per second: controller compared with stimulation](../results/m4_break_even.png)

*Lines that rise are the stimulation (it grows with the square of the current).
Flat lines are the controller. Where they cross, stimulation starts to cost more than thinking.
The "spikes × adds only" line sits right on top of the counter line.*

| Controller | Energy per second | Stimulation costs more once the pulse is above (1 kΩ electrode) | (100 kΩ electrode) |
|---|---|---|---|
| Counter (baseline) | 1 nJ | 33 µA | 3 µA |
| Small spiking network, counted the common way | 1 nJ | 33 µA | 3 µA |
| Same network, counting memory too | 940 nJ | about 1 mA | 100 µA |

What this says, in plain words:

- **The common way of counting is far too low.** For this small network,
  adding the memory traffic makes the estimate about **900 times** larger.
  Reading and writing 64 neuron states 1000 times a second costs far more
  than the additions.
- **Our plan's hypothesis is true only at implant-sized currents.** A pulse in
  the culture experiment (1 µA) costs almost nothing, so the controller's own
  computing is the bigger cost. A pulse in a real implant (around 1 mA) costs
  about 1000 times more than the counter's computing, so there, stimulation
  dominates and making the controller fire less barely changes the battery.
- **A big spiking network at implant current sits right at the crossing point.**
  So the question "does a more efficient controller matter?" has no single answer.
  It depends on how strong the pulses are. That is what this study will map out.

## Be careful with these numbers

- The cost of one operation or memory access comes from rough 45 nm figures
  in the style of Horowitz (2014). I wrote them from memory of that paper. They
  must be checked against the paper before anything is published.
- The electrode impedances (1 kΩ and 100 kΩ) are assumptions, not measurements.
- The "small spiking network" here is a stand-in (64 neurons, all connected). It
  will be replaced by the real controllers in the next step.
- The stimulation energy treats the electrode as a plain resistor (current squared
  times resistance times time). Real stimulators waste more than that, so the
  true cost is higher.

## Files

| File | What it is for |
|---|---|
| `energy_model.py` | The three energy formulas and the per-operation costs |
| `test_energy_model.py` | Checks, including one worked by hand. Run `python -m pytest -q` |
| `break_even.py` | Makes the chart and `../results/m4_break_even.csv` |
