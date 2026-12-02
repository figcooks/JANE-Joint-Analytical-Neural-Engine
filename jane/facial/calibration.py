from collections import Counter, deque
from dataclasses import dataclass
import sys

import numpy as np

from .geometry import REGIONS


@dataclass(frozen=True)
class Profile:
    points: np.ndarray
    features: dict
    noise: dict


class Calibration:
    def __init__(self, settings):
        self.settings = settings
        self.profiles = {}
        self.start_ms = None
        self.elapsed = 0
        self.samples = {name: deque(maxlen=4096) for name in REGIONS}
        self.rejected = {name: Counter() for name in REGIONS}
        self.status = {name: "UNCALIBRATED" for name in REGIONS}

    def start(self,t):
        self.start_ms, self.elapsed = t, 0
        for name in REGIONS:
            self.samples[name].clear()
            self.rejected[name].clear()
            self.status[name] = "COLLECTING"

    def interrupt(self):
        if self.start_ms is not None:
            for name in REGIONS:
                samples = self.samples[name]
                self.rejected[name]["tracking interrupted"] += len(samples)
                samples.clear()

    def update(self,t,measurements,reasons):
        if self.start_ms is None:
            return False
        self.elapsed = t-self.start_ms
        for name in REGIONS:
            if name in measurements and name not in reasons:
                self.samples[name].append((t,*measurements[name]))
            else:
                self.rejected[name][reasons.get(name,"region unavailable")] += 1
        if self.elapsed < self.settings.facial_seconds*1000:
            return False
        self.start_ms = None
        changed = False
        for name,samples in self.samples.items():
            if len(samples) < self.settings.facial_samples:
                common = self.rejected[name].most_common(1)
                reason = common[0][0] if common else "insufficient samples"
            elif samples[-1][0]-samples[0][0] < self.settings.facial_seconds*600:
                reason = "insufficient stable time"
            else:
                stamps, points, readings = zip(*samples)
                q = np.asarray(points)
                center = np.median(q,axis=0)
                drift = np.sqrt(np.mean(np.sum((q-center)**2,axis=2),axis=1))
                keep = np.flatnonzero(drift <= .035)
                if (len(keep) >= max(self.settings.facial_samples,.8*len(samples))
                        and stamps[keep[-1]]-stamps[keep[0]] >= self.settings.facial_seconds*600):
                    keys = [key for key in readings[keep[0]]
                            if all(key in readings[i] for i in keep)]
                    values = np.array([[readings[i][key] for key in keys] for i in keep])
                    median = np.median(values,axis=0)
                    mad = np.median(abs(values-median),axis=0)
                    self.profiles[name] = Profile(np.median(q[keep],axis=0),dict(zip(keys,median)),
                                                  dict(zip(keys,1.4826*mad)))
                    self.status[name] = "CALIBRATED"
                    changed = True
                    continue
                reason = "unstable geometry"
            self.status[name] = f"{reason} (kept reference)" if name in self.profiles else reason
        if self.settings.facial_diagnostics:
            for name,samples in self.samples.items():
                print(f"Facial {name}: {self.status[name]} | accepted={len(samples)} "
                      f"rejected={dict(self.rejected[name])}",file=sys.stderr)
        for samples in self.samples.values():
            samples.clear()
        return changed
