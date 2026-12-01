from collections import deque
from time import monotonic_ns

import numpy as np


class Timestamp:
    def __init__(self):
        self.last = -1

    def next(self):
        self.last = max(self.last + 1, monotonic_ns() // 1_000_000)
        return self.last


class LoopRate:
    def __init__(self):
        self.times = deque(maxlen=61)

    def complete(self, now):
        self.times.append(now)

    @property
    def fps(self):
        if len(self.times) > 1 and self.times[-1] > self.times[0]:
            return (len(self.times) - 1) / (self.times[-1] - self.times[0])


def stats(values):
    if not values:
        return {"samples": 0}
    return dict(samples=len(values), mean=float(np.mean(values)),
                median=float(np.median(values)), p95=float(np.percentile(values, 95)))
