"""Schedule synchronous pose inference using monotonic capture seconds."""

import math


class BodyScheduler:
    def __init__(self, hz: float = 12.0):
        if not 5 <= hz <= 30:
            raise ValueError("Body rate must be between 5 and 30 Hz")
        self.period = 1 / hz
        self.deadline = None
        self.last_capture = -math.inf
        self.skipped = 0

    def due(self, capture: float) -> bool:
        if not math.isfinite(capture) or capture <= self.last_capture:
            return False
        self.last_capture = capture
        if self.deadline is None:
            self.deadline = capture + self.period
            return True
        late = capture - self.deadline
        if late < -1e-9:
            self.skipped += 1
            return False
        # Preserve fractional cadence but discard backlog after a stall.
        if late >= self.period:
            self.deadline = capture + self.period
        else:
            self.deadline += self.period
        return True
