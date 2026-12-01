from collections import deque
from math import isfinite
from statistics import median


class Calibration:
    def __init__(self, settings):
        self.s = settings
        self.start_ms = self.reference = None
        self.samples = deque(maxlen=4096)
        self.status = "UNCALIBRATED"

    def start(self, t):
        self.start_ms = t
        self.reference = None
        self.samples.clear()
        self.status = "Look naturally at camera: 0%"

    def thresholds(self):
        if self.reference:
            return tuple(.65 * r for r in self.reference)
        return self.s.left_threshold, self.s.right_threshold

    def update(self, t, ears):
        if self.start_ms is None:
            return
        duration = self.s.calibration_seconds * 1000
        elapsed = t - self.start_ms
        if all(v is not None and isfinite(v) and floor < v <= 1
               for v, floor in zip(ears, self.thresholds())):
            self.samples.append((t, *ears))
        if elapsed < duration:
            self.status = f"Look naturally at camera: {max(0, int(100 * elapsed / duration))}%"
            return
        self.start_ms = None
        self.status = "FAILED - C to retry"
        if len(self.samples) >= 8 and self.samples[-1][0] - self.samples[0][0] >= duration * .6:
            refs = []
            for values in list(zip(*self.samples))[1:]:
                mid = median(values)
                mad = median(abs(v-mid) for v in values)
                kept = [v for v in values if abs(v-mid) <= max(.01, 3*mad)]
                refs.append(median(kept))
            self.reference = tuple(refs)
            self.status = "CALIBRATED"
        self.samples.clear()
