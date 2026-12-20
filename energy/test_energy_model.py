import math

from energy_model import (E_ADD_FP, E_SRAM_32, counter_energy, snn_memory_aware_energy,
                          snn_sop_energy, stim_pulse_energy)


def test_pulse_energy_by_hand():
    # 1 uA through 100 kohm for 2 x 160 us:  1e-12 * 1e5 * 3.2e-4 = 3.2e-11 J
    e = stim_pulse_energy(1e-6, 100e3, (160e-6, 160e-6))
    assert math.isclose(e, 3.2e-11)


def test_energy_grows_with_current_squared():
    a = stim_pulse_energy(1e-3, 1e3, (200e-6, 200e-6))
    b = stim_pulse_energy(2e-3, 1e3, (200e-6, 200e-6))
    assert math.isclose(b / a, 4.0)


def test_sop_counts_only_additions():
    assert math.isclose(snn_sop_energy(100, 10), 100 * 10 * E_ADD_FP)


def test_memory_aware_is_never_below_sop_and_pays_even_with_no_spikes():
    assert snn_memory_aware_energy(0, 10, n_neurons=64, n_steps=100) > 0
    assert snn_memory_aware_energy(50, 10, 64, 100) > snn_sop_energy(50, 10)


def test_counter_is_cheap_per_step():
    one_second = counter_energy(n_spikes=100, n_steps=100)
    assert one_second < 1e-8          # well under 10 nJ per second
