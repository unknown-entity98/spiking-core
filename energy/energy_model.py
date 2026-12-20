"""
energy_model.py — estimate the energy of a closed loop in joules.

Three parts, kept separate on purpose:
  1. controller compute, the way most spiking-network papers count it
     ("SOP": spikes x fan-out x cost of one addition)
  2. controller compute plus memory traffic (reading and writing neuron state
     every step, and fetching weights)
  3. stimulation: the electric energy of the pulses sent into the tissue

The per-operation costs below are rough 45 nm numbers in the style of
Horowitz (ISSCC 2014). They are ESTIMATES. Before anything is published, check
each one against the paper and state the chip technology you assume.
"""

# --- cost of one operation or access, in joules (45 nm, 32-bit, approximate) ---
E_ADD_INT   = 0.1e-12    # integer add
E_ADD_FP    = 0.9e-12    # floating point add
E_MULT_FP   = 3.7e-12    # floating point multiply
E_SRAM_32   = 5e-12      # read OR write of 32 bits in a small (8 KB) on-chip memory
E_DRAM_32   = 640e-12    # read OR write of 32 bits in off-chip memory


def stim_pulse_energy(current_A, impedance_ohm, phase_durations_s):
    """Energy of one pulse on one electrode, treating the electrode as a resistor: sum(I^2 * R * t)."""
    return sum(current_A**2 * impedance_ohm * t for t in phase_durations_s)


# --- spiking controller ---------------------------------------------------------

def snn_sop_energy(n_spikes, fan_out, e_op=E_ADD_FP):
    """The common way: every spike causes `fan_out` additions. Nothing else is counted."""
    return n_spikes * fan_out * e_op


def snn_memory_aware_energy(n_spikes, fan_out, n_neurons, n_steps,
                            e_op=E_ADD_FP, e_mem=E_SRAM_32):
    """
    Adds what the common way leaves out:
      - every neuron's state is read and written back every step, spike or not
      - every synaptic addition first fetches its weight from memory
    """
    compute = snn_sop_energy(n_spikes, fan_out, e_op)
    weights = n_spikes * fan_out * e_mem
    state   = n_neurons * n_steps * 2 * e_mem          # one read + one write per neuron per step
    leak    = n_neurons * n_steps * (E_MULT_FP + E_ADD_FP)   # the leak update itself
    return compute + weights + state + leak


# --- the baseline counter controller -------------------------------------------

def counter_energy(n_spikes, n_steps, e_mem=E_SRAM_32):
    """
    The spike counter: per spike, one integer add; per step, read and write the
    one counter, and one add and one compare to expire old spikes and test the threshold.
    """
    per_spike = n_spikes * E_ADD_INT
    per_step  = n_steps * (2 * e_mem + 2 * E_ADD_INT)
    return per_spike + per_step
