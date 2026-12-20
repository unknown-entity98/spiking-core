# spiking-core: plan

## Goal

Build an open, reproducible testbed for **closed-loop seizure control with spiking networks**,
and use it to answer one question honestly:

> When a spiking controller stops seizure-like bursts, how much energy does the whole loop
> actually cost, and does making the controller fire less make any real difference?

"Whole loop" means the controller's compute **and** memory traffic **and** the stimulation it
delivers, not spike counts alone.

## Why

- **The application.** Responsive neurostimulation implants for drug-resistant epilepsy run for
  years on a battery. Every joule spent on detection and stimulation is battery life.
- **The gap.** Closed-loop control of bursting has already been shown on real tissue (Wagenaar
  et al., J Neurosci 2005; Sadeghi et al., arXiv 2505.02003, 2025). What's missing is a testbed
  anyone can run, and energy accounting that covers the full loop. Most SNN papers estimate energy
  as spikes x fan-out x a 45 nm per-operation cost. That leaves out reading and writing neuron
  state every timestep, and it leaves out stimulation entirely.
- **The hypothesis (to test, not assume).** Stimulation energy may be much larger than the
  controller's. If it is, cutting spikes out of the controller (for example with low-firing
  neurons like ILIF, Sun, Duan & Kuhlmann, IJCAI 2025) barely changes battery life, and the
  design effort belongs in *when* and *how much* to stimulate.

## Approach

The simulated culture sits behind Cortical Labs' CL API (`cl-sdk`) as a custom data source.
Stimulation goes in through `neurons.stim()` and spikes come out of the normal read path. Any
controller written against the CL API can therefore run unchanged against a real CL1 later.

```
 LIF culture (cl_bridge/)  --spikes-->  controller (loop/)  --stim-->  LIF culture
         |                                    |                            |
         +------------- logged activity + stim charge --> energy/ ---------+
```

## Current status (honest)

- `lif.c`, `shd_reader.c`: C LIF neurons and SHD loading. One forward pass with random weights.
  **Nothing is trained yet.**
- `cl_bridge/`: milestones 1 and 2 are done (stim response, and bursts that the inhibition setting can turn down). Numbers are in `cl_bridge/README.md`. Milestone 3 is done too (`loop/`): a simple spike counter cuts time in burst from 0.85% to 0.07% for 56 nC of charge, but only because the model assumes pulses add inhibition (see `loop/README.md`). We also tested how much this depends on the assumption (`loop/assumption_sweep.py`): it helps once a pulse calms the culture strongly or long enough, and hurts if it does not. 
- `energy/`: the energy model is written and tested (compute the common way, compute plus memory, and stimulation). First finding: counting memory makes a small spiking controller about 900 times more expensive than the usual spike-count estimate, and stimulation only costs more than the controller once pulses are above roughly 3 to 1000 microamps, depending on electrode and network size (`energy/README.md`).
- Still to do in milestone 4: the real spiking (LIF) and ILIF controllers, and the final table that compares all controllers at equal burst time removed.

## Milestones

Each step has a check that must pass before the next step starts.

### 1. Stimulation response — `cl_bridge/`  *(done)*
One LIF neuron per electrode (64, with the CL1's dead channels kept silent), no connections.
- **Done when:** a 1 µA biphasic stim on one channel evokes a spike within 10 ms in most trials,
  baseline firing stays low, and other channels stay quiet.

### 2. Seizure-like bursting — `cl_bridge/`  *(done, but bursts last only about 20 ms)*
Add excitatory coupling between neighbouring electrodes on the 8x8 grid, plus one global
inhibition parameter.
- **Done when:** there is a plot of burst rate against inhibition, and a low-inhibition setting
  produces spontaneous bursts every few seconds. Burst definition: more than X% of live channels
  spiking within a short window (X and the window are stated in the code).

### 3. Baseline controller — `loop/`  *(done, depends on an assumption we tested)*
A spike counter with a threshold: when activity crosses it, stimulate.
- **Done when:** a table compares % time in burst and total stimulation charge with the loop
  off and on (same seed).
- This is the baseline. A spiking controller has to beat it to justify itself.

### 4. Spiking controllers — `loop/`, `energy/`  *(in progress: energy model done, controllers not yet)*
Replace the counter with a small LIF network, then with ILIF neurons.
- Energy is estimated three ways:
  1. SOP model (as in most SNN papers)
  2. memory-aware model (adds the per-timestep state read/write and the weight fetches)
  3. stimulation energy (from delivered charge and electrode impedance)
- **Done when:** one table compares counter / LIF / ILIF on % burst time removed, controller
  energy (two ways), stimulation energy and total. Controllers are compared at equal burst time
  removed.

### 5. Forecast vs detect (stretch)
Stimulate on early warning signs (rising synchrony) instead of at burst onset, and compare in the
same table.

## Planned layout

```
cl_bridge/   LIF culture as a cl-sdk data source + tests + stim probe
loop/        controllers (counter, LIF, ILIF) run through the CL API
energy/      energy model (SOP, memory-aware, stimulation) + tests
results/     tables and plots, one per milestone
```

## Ground rules

- **Simulation only.** Nothing here claims to show how real neurons or real seizures behave.
- **Energy figures are estimates**, from a stated per-operation and per-access table (Horowitz,
  ISSCC 2014), until they are measured on hardware.
- **Fair comparisons:** controllers are compared at matched outcome, and every result comes from
  a fixed seed and a script that reproduces it.
- `cl-sdk` is CC-BY-NC-4.0. This repo depends on it and copies none of its code.

## References

- Wagenaar, Madhavan, Pine & Potter (2005). Controlling bursting in cortical cultures with
  closed-loop multi-electrode stimulation. J Neurosci.
- Sadeghi et al. (2025). Closed-loop control of seizure activity via real-time seizure
  forecasting by reservoir neuromorphic computing. arXiv:2505.02003.
- Sun, Duan & Kuhlmann (2025). ILIF: Temporal inhibitory leaky integrate-and-fire neuron for
  overactivation in spiking neural networks. IJCAI. arXiv:2505.10371.
- Horowitz (2014). Computing's energy problem (and what we can do about it). ISSCC.
- Cortical Labs `cl-sdk`: https://pypi.org/project/cl-sdk/
