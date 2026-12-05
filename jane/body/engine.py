"""Only unique, timely detector results enter this state machine."""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from math import exp, isfinite
from statistics import median

from ..profile import timed,record
from time import perf_counter_ns
from .geometry import measure, wrap


@dataclass(frozen=True)
class Sample:
    frame: int
    capture: float
    completed: float
    points: tuple
    quality: tuple
    status: str


def delta(key, a, b):
    return wrap(a-b) if key.endswith("_deg") else a-b


def scale(key):
    return 20 if key.endswith("_deg") else .2


class Body:
    def __init__(self, limit=.25, degrees=20, distance=.2, duration=.15):
        self.degrees, self.distance, self.duration = degrees, distance, duration
        self.noise, self.pending = {}, {}
        self.completed = deque(maxlen=100)
        self.limit = limit
        self.last = None
        self.refs = {}
        self.rejections = {}
        self.start = None
        self.samples = defaultdict(list)
        self.message = "6 calibrates neutral"
        self.events = Counter()
        self.history = deque(maxlen=360)
        self.clear()

    def close_event(self, k, t, reason):
        start, peak = self.pending.pop(k)
        if k in self.active:
            self.completed.append((k,start,t,peak,reason))

    def clear(self, reset=True):
        if reset:
            for k in list(self.pending):
                self.close_event(k,self.last.capture,"interrupted")
        self.raw, self.smooth, self.velocity, self.relative = {}, {}, {}, {}
        self.active, self.armed, self.motion = set(), set(), {}

    def calibrate(self, now):
        self.start = now
        self.samples.clear()
        self.rejections.clear()
        self.message = "Sit still with shoulders, elbows, wrists and hips visible"

    def interrupt(self):
        self.clear()
        self.history.clear()
        if self.last:
            old = self.last
            self.last = Sample(old.frame,old.capture,old.completed,(),(),"capture gap")

    def finish(self, now):
        if self.start is None or now-self.start < 5:
            return
        accepted = {}
        unstable = 0
        for k, rows in self.samples.items():
            if len(rows) < 15 or rows[-1][0]-rows[0][0] < 3.5:
                self.rejections[k] = "need longer visibility"
                continue
            base = rows[0][1]
            values = [delta(k, x, base) for _, x in rows]
            center = median(values)
            tolerance = 15 if k.endswith("_px") else scale(k)*.35
            noise = median(abs(x-center) for x in values)
            if noise > tolerance:
                self.rejections[k] = "hold steadier"
                unstable += 1
                continue
            accepted[k] = base+center
            self.noise[k] = noise
        self.refs.update(accepted)
        self.message = (f"{len(accepted)} refs updated, {unstable} unstable. "
                        "Hold still and expose missing joints. Other refs retained.")
        self.start = None
        self.clear()
        self.history.clear()

    def state(self, now, frame):
        timed('body_calibration_finish',self.finish,now)
        if not self.last or self.last.status != "ok":
            return "unavailable"
        if now-self.last.capture > self.limit:
            self.clear()
            self.history.clear()
            return "stale"
        return "fresh" if frame == self.last.frame else "cached"

    def accept(self, sample):
        t, end = sample.capture, sample.completed
        old = self.last
        if not isfinite(t) or not isfinite(end) or end < t or (old and (
                sample.frame <= old.frame or t <= old.capture or end < old.completed)):
            return False
        self.last = sample
        dt = t-old.capture if old else 0
        if dt > self.limit:
            self.clear()
        if self.state(end, sample.frame) != "fresh":
            self.clear()
            self.history.clear()
            return False
        previous = self.smooth
        armed, active = self.armed, self.active
        raw = timed('body_geometry',measure,dict(sample.points))
        for k in list(self.pending):
            if k not in raw:
                self.close_event(k,t,"missing reference joint")
        self.clear(reset=False)
        self.raw = raw
        signal_start = perf_counter_ns()
        for k, x in self.raw.items():
            if self.start is not None and t >= self.start:
                self.samples[k].append((t, x))
            y = x
            if k in previous:
                change = delta(k, x, previous[k])*(1-exp(-dt/.12))
                y = previous[k]+change
                self.velocity[k] = change/dt
            self.smooth[k] = y
            if k not in self.refs:
                continue
            d = self.relative[k] = delta(k, y, self.refs[k])
            if k.endswith("_px") or k.startswith(("difference.", "hip.")):
                continue
            region = k.split(".")[0]
            threshold = self.degrees if k.endswith("_deg") else self.distance
            size = abs(d)/max(threshold,4*self.noise.get(k,0))
            self.motion[region] = max(self.motion.get(region, 0), size)
            if size <= .55 or k in armed:
                self.armed.add(k)
            if k in self.armed and self.start is None and (size >= 1 or (k in active and size > .55)):
                start, peak = self.pending.get(k,(t,0))
                self.pending[k] = start,max(peak,abs(d))
                if t-start >= self.duration:
                    self.active.add(k)
                    if k not in active:
                        self.events[k] += 1
            elif k in self.pending:
                start, peak = self.pending.pop(k)
                if k in active:
                    self.completed.append((k,start,t,peak,"neutral" if self.start is None else "calibration"))
        record('body_signals_and_events',signal_start)
        self.history.append((t, self.motion.copy()))
        return True
