from collections import deque
from math import isfinite
from statistics import mean, median


class RollingSignalBuffer:
    def __init__(self, window_ms, alpha, maxlen=4096):
        self.samples = deque(maxlen=maxlen)
        self.window_ms = window_ms
        self.alpha = alpha
        self.ema = self.velocity = None

    def clear(self):
        self.samples.clear()
        self.ema = self.velocity = None

    def add(self, t, value):
        if self.samples and t <= self.samples[-1][0]:
            self.clear()
            return
        previous = self.samples[-1] if self.samples else None
        while self.samples and t - self.samples[0][0] > self.window_ms:
            self.samples.popleft()
        self.velocity = None
        if value is None or not isfinite(value):
            self.ema = None
            value = None
        else:
            if previous and previous[1] is not None:
                self.velocity = (value - previous[1]) * 1000 / (t - previous[0])
            self.ema = value if self.ema is None else self.alpha * value + (1-self.alpha) * self.ema
        self.samples.append((t, value))

    def summary(self):
        values = [v for _, v in self.samples if v is not None]
        return (mean(values), median(values)) if values else (None, None)
