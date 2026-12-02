from collections import deque
from dataclasses import dataclass
from math import hypot
from statistics import pstdev

from .blink import BlinkDetector
from .calibration import Calibration
from .eyes import LEFT, RIGHT, EyeGeometry, extract
from .iris import relative
from .signals import RollingSignalBuffer


@dataclass(frozen=True)
class EyeMeasurement:
    geometry: EyeGeometry | None
    ear: float | None
    smooth: float | None
    openness: float | None
    iris: tuple[float, float] | None
    magnitude: float | None
    velocity: float | None
    stability: float | None


@dataclass(frozen=True)
class OcularObservation:
    eyes: tuple[EyeMeasurement, EyeMeasurement]
    quality: str
    combined_ear: float | None


class OcularEngine:
    def __init__(self, settings):
        self.s = settings
        self.cal = Calibration(settings)
        self.blinks = BlinkDetector(settings)
        self.history = deque(maxlen=4096)
        self.ears = [RollingSignalBuffer(1000, settings.ear_alpha) for _ in range(2)]
        self.axes = [[RollingSignalBuffer(350, 1) for _ in range(2)] for _ in range(2)]
        self.previous_widths = [None, None]
        self.last = None

    def interrupt(self):
        self.blinks.interrupt()
        for signal in [*self.ears, *self.axes[0], *self.axes[1]]:
            signal.clear()
        self.previous_widths = [None, None]
        if self.last is not None:
            self.history.append((self.last, (None,None), False))

    def update(self, obs, dim=False, iris_limited=False):
        t = obs.timestamp_ms
        invalid_time = not isinstance(t, int) or t < 0 or (self.last is not None and t <= self.last)
        gap = self.last is not None and not invalid_time and t-self.last > self.s.max_gap_ms
        if gap or invalid_time:
            self.interrupt()
        if invalid_time:
            empty = EyeMeasurement(None,None,None,None,None,None,None,None)
            return OcularObservation((empty,empty), "INVALID TIME", None)
        self.last = t
        eyes = [extract(obs, idx) for idx in (LEFT, RIGHT)]
        quality = "VALID"
        if dim or not obs.face_present:
            quality = "LOW LIGHT" if dim else "NO FACE"
            eyes = [None, None]
        for i, eye in enumerate(eyes):
            width = eye.six[3][0]-eye.six[0][0] if eye else None
            prior = self.previous_widths[i]
            if width and prior and abs(width/prior-1) > .35:
                eyes[i] = None
                quality = "WIDTH JUMP"
            self.previous_widths[i] = width
        ears = tuple(eye.ear if eye else None for eye in eyes)
        if None in ears and quality == "VALID":
            quality = "INVALID EYE"
        calibrating = self.cal.start_ms is not None
        self.cal.update(t, ears)
        thresholds = self.cal.thresholds()
        event = self.blinks.update(t, (None,None) if calibrating else ears, thresholds)
        measurements = []
        for i, eye in enumerate(eyes):
            signal = self.ears[i]
            signal.add(t, ears[i])
            pos = None if iris_limited else relative(eye, thresholds[i]+self.s.hysteresis)
            axes = self.axes[i]
            for j, axis in enumerate(axes):
                if pos is None:
                    axis.clear()
                else:
                    axis.add(t, pos[j])
            velocity = stability = None
            if pos and axes[0].velocity is not None:
                velocity = hypot(*(axis.velocity for axis in axes))
                stability = hypot(*(pstdev(v for _,v in axis.samples) for axis in axes))
            openness = None
            if eye and self.cal.reference:
                openness = eye.ear/self.cal.reference[i]
            measurements.append(EyeMeasurement(eye, ears[i], signal.ema, openness, pos,
                                                hypot(*pos) if pos else None, velocity, stability))
        self.history.append((t, tuple(m.smooth for m in measurements), bool(event and event.kind=="BLINK")))
        while self.history and t-self.history[0][0] > self.s.graph_seconds*1000:
            self.history.popleft()
        if iris_limited and quality == "VALID":
            quality = "IRIS LIMITED BY POSE"
        return OcularObservation(tuple(measurements), quality, sum(ears)/2 if None not in ears else None)
