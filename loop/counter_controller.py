"""
counter_controller.py — the simplest possible controller (the baseline).

Idea: count spikes. If too many show up in a short time, send a few pulses,
then wait before doing it again. No learning, no neurons, no memory except
"when did I last stimulate".

This file holds only the decision logic. It does not touch the CL API, so it
can be tested by itself.
"""

from collections import deque


class CounterController:
    def __init__(self, threshold=6, window_ms=20, holdoff_ms=200, channels=(0,)):
        self.threshold  = threshold     # spikes inside the window that trigger stimulation
        self.window_ms  = window_ms     # how far back to count
        self.holdoff_ms = holdoff_ms    # quiet time after stimulating
        self.channels   = tuple(channels)
        self._recent    = deque()       # spike times (ms) still inside the window
        self._last_stim = None          # ms of the last stimulation

    def update(self, now_ms, spike_times_ms):
        """Give it the spikes seen since the last call. Returns channels to stimulate (maybe none)."""
        self._recent.extend(spike_times_ms)
        while self._recent and self._recent[0] < now_ms - self.window_ms:
            self._recent.popleft()

        if len(self._recent) < self.threshold:
            return ()
        if self._last_stim is not None and now_ms - self._last_stim < self.holdoff_ms:
            return ()
        self._last_stim = now_ms
        return self.channels
