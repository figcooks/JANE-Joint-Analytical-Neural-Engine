import logging
from ..profile import timed
from collections import deque
from time import perf_counter

from .detector import detect
from .engine import Body, Sample
from .geometry import points
from .scheduler import BodyScheduler


class Runtime:
    def __init__(self, settings, model):
        self.settings, self.model = settings, model
        self.scheduler = BodyScheduler(settings.body_hz)
        self.body = Body(settings.body_stale_ms/1000, settings.body_event_degrees,
                         settings.body_event_distance, settings.body_event_seconds)
        self.recovering = {}
        self.associated = False
        self.times = deque(maxlen=100000)
        self.ages = deque(maxlen=100000)
        self.calls = deque(maxlen=61)
        self.panel = self.skeleton = self.graph = True
        self.details = self.quality = settings.body_diagnostics

    def filter_hips(self,p,q,capture):
        # Reject immediately. After loss require two consecutive eligible samples.
        for i in (23,24):
            if i not in p:
                self.recovering[i] = None
            elif i in self.recovering:
                previous = self.recovering[i]
                if previous is None or not 0 < capture-previous <= self.body.limit:
                    self.recovering[i] = capture
                    del p[i]
                    q[i] += " recovering 1/2"
                else:
                    del self.recovering[i]

    @property
    def hz(self):
        return ((len(self.calls)-1)/(self.calls[-1]-self.calls[0])
                if len(self.calls)>1 and self.model is not None else 0)

    def update(self, frame, number, capture, timestamp, face=(), image=None):
        if self.model is not None and self.scheduler.due(capture):
            self.calls.append(capture)
            begin = perf_counter()
            try:
                raw = detect(self.model, frame, timestamp, image)
                end = perf_counter()
                p, q = points(raw, frame.shape[1], frame.shape[0], self.settings)
                self.filter_hips(p,q,capture)
                status = "ok" if p else "no usable joints"
                self.associated = False
                if face and 0 in p:
                    x,y = p[0]
                    xs = [v.x*(frame.shape[1]-1) for v in face]
                    ys = [v.y*(frame.shape[0]-1) for v in face]
                    self.associated = min(xs)<=x<=max(xs) and min(ys)<=y<=max(ys)
            except Exception as exc:
                logging.warning("Disabling pose for this session: %s", exc)
                self.model = None
                end, p, q, status = perf_counter(), {}, {}, "model error"
            self.times.append(1000*(end-begin))
            timed('body_update',self.body.accept,Sample(number, capture, end, tuple(p.items()), tuple(q.items()), status))
        now = perf_counter()
        state = self.body.state(now, number)
        if self.body.last:
            self.ages.append(1000*(now-self.body.last.capture))
        return state

    def key(self, key, now):
        field = dict(zip("45780", ("panel","skeleton","graph","quality","details"))).get(key)
        if field:
            setattr(self, field, not getattr(self, field))
        if key == "6":
            self.panel = True
            self.body.calibrate(now)
        if key == "9":
            self.body.events.clear()
            self.body.completed.clear()
