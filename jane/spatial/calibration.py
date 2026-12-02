import sys
from collections import Counter, deque

import numpy as np

from .rotations import log_vector, mean_rotation


class NeutralCalibration:
    def __init__(self, seconds, diagnostics=False):
        self.duration = seconds * 1000
        self.diagnostics = diagnostics
        self.samples = deque(maxlen=4096)
        self.rotation = self.translation = self.start_ms = None
        self.status = "UNCALIBRATED"
        self.detail = ""
        self.elapsed = self.accepted = 0
        self.rejections = Counter()
        self.outliers = Counter()
        self.rotation_delta = None

    def start(self, t):
        self.start_ms = t
        self.rotation = self.translation = self.rotation_delta = None
        self.samples.clear()
        self.rejections.clear()
        self.outliers.clear()
        self.elapsed = self.accepted = 0
        self.detail = ""
        self.status = "CALIBRATING: face camera naturally"

    def interrupt(self):
        if self.samples:
            self.rejections["tracking interrupted"] += len(self.samples)
            self.accepted -= len(self.samples)
            self.samples.clear()
        self.rotation_delta = None

    @property
    def common_reason(self):
        return self.rejections.most_common(1)[0][0] if self.rejections else "--"

    def update(self, t, pose, missing_reason="tracking interrupted"):
        if self.start_ms is None:
            return
        self.elapsed = max(0, t-self.start_ms)
        issue = pose.calibration_issue if pose else missing_reason
        if pose:
            self.outliers.update(i for i,k in zip(pose.indices,pose.mask) if not k)
        if issue:
            self.rejections[issue] += 1
        else:
            if self.samples:
                previous = self.samples[-1][1]
                self.rotation_delta = np.degrees(np.linalg.norm(log_vector(pose.rotation @ previous.T)))
            self.samples.append((t, pose.rotation, pose.translation))
            self.accepted += 1
        if self.elapsed < self.duration:
            return
        self.start_ms = None
        self.status = "CALIBRATION FAILED"
        self.detail = self.common_reason if self.rejections else "insufficient pose samples"
        if len(self.samples) >= 8:
            center = mean_rotation([r for _,r,_ in self.samples])
            median_t = np.median([p for _,_,p in self.samples],axis=0)
            keep = []
            for stamp,r,p in self.samples:
                if np.linalg.norm(log_vector(r @ center.T)) >= np.radians(4):
                    self.rejections["unstable rotation"] += 1
                elif np.linalg.norm(p-median_t) > .03*median_t[2]:
                    self.rejections["unstable translation"] += 1
                else:
                    keep.append((stamp,r,p))
            self.accepted -= len(self.samples)-len(keep)
            if len(keep) < max(8,.8*len(self.samples)):
                self.detail = self.common_reason
            elif keep[-1][0]-keep[0][0] < .7*self.duration:
                self.detail = "insufficient stable time"
            else:
                self.rotation = mean_rotation([r for _,r,_ in keep])
                self.translation = np.median([p for _,_,p in keep],axis=0)
                self.status = "CALIBRATED"
                self.detail = ""
        if self.diagnostics:
            print(f"Spatial {self.status}: {self.detail} | accepted={self.accepted} "
                  f"rejections={dict(self.rejections)} outlier_vertex_counts={dict(self.outliers)}",
                  file=sys.stderr)
        self.samples.clear()
