from collections import deque
from dataclasses import dataclass


@dataclass
class Event:
    name: str
    start: int
    end: int | None
    peak: float


class Events:
    def __init__(self, settings):
        self.s = settings
        self.completed = deque(maxlen=256)
        self.active = {}
        self.pending = {}
        self.away = False
        self.last = self.tracked = None

    def tracking(self,t,valid):
        changed = self.tracked is not None and self.tracked != valid
        if changed:
            self.last = Event("TRACKING RECOVERED" if valid else "TRACKING LOST",t,t,0)
        self.tracked = valid
        if not valid:
            self.away = False
            self.active.clear()
            self.pending.clear()
        return changed

    def update(self,t,orientation,speed):
        marked = False
        values = {}
        if orientation is not None:
            yaw,pitch,roll = orientation
            values.update({"RIGHT TURN":yaw,"LEFT TURN":-yaw,"DOWNWARD ROTATION":pitch,
                           "UPWARD ROTATION":-pitch,"LEFT TILT":roll,"RIGHT TILT":-roll})
        if speed is not None:
            values["RAPID ROTATION"] = speed
        for name,value in values.items():
            rapid = name == "RAPID ROTATION"
            entry = self.s.rapid_speed if rapid else self.s.move_entry
            exit_level = .7*entry if rapid else self.s.move_exit
            if name in self.active:
                event = self.active[name]
                event.peak = max(event.peak,value)
                if value <= exit_level:
                    event.end = t
                    self.completed.append(event)
                    self.last = self.active.pop(name)
                    marked = True
            elif value >= entry:
                event = self.pending.setdefault(name,Event(name,t,None,value))
                event.peak = max(event.peak,value)
                if t-event.start >= self.s.move_ms:
                    if not rapid:
                        self.away = True
                    self.active[name] = self.last = self.pending.pop(name)
                    marked = True
            else:
                self.pending.pop(name,None)
        if self.away and orientation is not None and max(abs(orientation)) <= self.s.move_exit:
            self.away = False
            self.last = Event("RETURN TO NEUTRAL",t,t,0)
            marked = True
        return marked
