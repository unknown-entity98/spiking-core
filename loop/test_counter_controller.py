from counter_controller import CounterController


def test_quiet_means_no_stim():
    c = CounterController(threshold=5)
    assert c.update(10, [1, 2, 3]) == ()


def test_busy_triggers_stim():
    c = CounterController(threshold=5, channels=(9, 10))
    assert c.update(10, [1, 2, 3, 4, 5]) == (9, 10)


def test_old_spikes_expire():
    c = CounterController(threshold=5, window_ms=20)
    c.update(10, [1, 2, 3, 4])
    assert c.update(100, [99]) == ()          # the four old spikes are out of the window


def test_holdoff_blocks_repeat_then_allows():
    c = CounterController(threshold=3, holdoff_ms=200, channels=(1,))
    assert c.update(10, [8, 9, 10]) == (1,)
    assert c.update(60, [58, 59, 60]) == ()    # too soon
    assert c.update(250, [248, 249, 250]) == (1,)
