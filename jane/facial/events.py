from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Movement:
    label: str
    start_ms: int
    end_ms: int
    peak: float


class Events:
    def __init__(self,duration):
        self.duration = duration
        self.candidates = {}
        self.completed = deque(maxlen=128)
        self.last = None
        self.total = 0

    def update(self,t,channels):
        marked = False
        for label in tuple(self.candidates):
            if label not in channels:
                del self.candidates[label]
        for label,(value,entry) in channels.items():
            candidate = self.candidates.get(label)
            if candidate is not None:
                start, peak, confirmed = candidate
                if value <= .65*entry:
                    if confirmed and t-start >= self.duration:
                        self.last = Movement(label,start,t,peak)
                        self.total += 1
                        self.completed.append(self.last)
                        marked = True
                    del self.candidates[label]
                elif confirmed or value >= entry:
                    self.candidates[label] = (start,max(peak,value),confirmed or t-start >= self.duration)
                else:
                    del self.candidates[label]
            elif value >= entry:
                self.candidates[label] = (t,value,False)
        return marked
