from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class BlinkEvent:
    kind: str
    start: int
    end: int

    @property
    def duration(self):
        return self.end - self.start


class BlinkDetector:
    def __init__(self, settings):
        self.s = settings
        self.reset()

    def interrupt(self):
        self.states = ["UNKNOWN", "UNKNOWN"]
        self.start = self.overlap = self.overlap_end = None
        self.involved = set()

    def reset(self):
        self.interrupt()
        self.previous = None
        self.total = self.prolonged = 0
        self.unilateral = [0, 0]
        self.last_blink = None
        self.ends = deque(maxlen=100_000)

    def update(self, t, ears, thresholds):
        while self.ends and t-self.ends[0] >= self.s.blink_window_seconds*1000:
            self.ends.popleft()
        gap = self.previous is not None and not 0 < t-self.previous <= self.s.max_gap_ms
        self.previous = t
        if gap or None in ears:
            self.interrupt()
            return
        old = self.states.copy()
        for i, (ear, threshold) in enumerate(zip(ears, thresholds)):
            if ear >= threshold + self.s.hysteresis:
                self.states[i] = "OPEN"
            elif ear <= threshold and old[i] != "UNKNOWN":
                self.states[i] = "CLOSED"
        if "UNKNOWN" in old:
            # Require simultaneously observed open eyes before arming.
            if self.states != ["OPEN", "OPEN"]:
                self.interrupt()
            return
        closed = {i for i, state in enumerate(self.states) if state == "CLOSED"}
        if closed:
            if self.start is None:
                self.start = t
            self.involved.update(closed)
        if old == ["CLOSED", "CLOSED"] and len(closed) < 2:
            self.overlap_end = t
        if len(closed) == 2 and old != self.states:
            self.overlap = t
            self.overlap_end = None
        if closed or self.start is None:
            return
        event = None
        duration = t-self.start
        if len(self.involved) == 1 and duration >= self.s.min_blink_ms:
            side = next(iter(self.involved))
            self.unilateral[side] += 1
            event = BlinkEvent(("LEFT","RIGHT")[side], self.start, t)
        elif self.overlap is not None and self.overlap_end-self.overlap >= self.s.min_blink_ms:
            if duration >= self.s.prolonged_ms:
                self.prolonged += 1
                event = BlinkEvent("PROLONGED", self.start, t)
            else:
                self.total += 1
                self.ends.append(t)
                event = self.last_blink = BlinkEvent("BLINK", self.start, t)
        self.start = self.overlap = self.overlap_end = None
        self.involved.clear()
        return event

    @property
    def bpm(self):
        return len(self.ends)*60/self.s.blink_window_seconds
