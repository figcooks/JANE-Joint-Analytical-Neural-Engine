from collections import deque
from dataclasses import dataclass

import numpy as np

from .calibration import NeutralCalibration
from .events import Events
from .pose import Pose, estimate
from .rotations import angles, interpolate, log_vector


@dataclass
class SpatialObservation:
    timestamp: int
    pose: Pose
    rotation: np.ndarray
    absolute: np.ndarray
    relative: np.ndarray | None
    displacement: np.ndarray | None
    velocity: np.ndarray | None
    acceleration: np.ndarray | None
    peak_speed: float | None
    movement_degrees: float | None

    @property
    def speed(self):
        return None if self.velocity is None else float(np.linalg.norm(self.velocity))

    @property
    def iris_limited(self):
        yaw,pitch,_ = angles(self.pose.rotation)
        return abs(yaw)>35 or abs(pitch)>30


class SpatialEngine:
    def __init__(self,settings):
        self.s = settings
        self.cal = NeutralCalibration(settings.neutral_seconds, settings.spatial_diagnostics)
        self.events = Events(settings)
        self.history = deque(maxlen=4096)
        self.trajectory = deque(maxlen=4096)
        self.last_time = self.previous = self.velocity_time = None

    def interrupt(self,t):
        self.previous = self.velocity_time = None
        self.trajectory.clear()
        marked = self.events.tracking(t,False)
        self.history.append((t,None,marked))
        self.cal.interrupt()

    def reset(self):
        self.events = Events(self.s)
        self.previous = self.velocity_time = None
        self.history.clear()
        self.trajectory.clear()

    def calibrate(self,t):
        self.reset()
        self.cal.start(t)

    def update(self,obs):
        t = obs.timestamp_ms
        if not isinstance(t,int) or t<0 or (self.last_time is not None and t<=self.last_time):
            self.interrupt(self.last_time or 0)
            return None
        if self.last_time is not None and t-self.last_time > self.s.pose_gap_ms:
            self.interrupt(t)
        self.last_time = t
        diagnostic = {}
        pose = estimate(obs,self.s,diagnostic)
        previous = self.previous
        if pose and previous:
            jump = np.linalg.norm(log_vector(pose.rotation @ previous.pose.rotation.T))
            if jump > np.radians(60):
                pose = None
                diagnostic['reason'] = 'rotation discontinuity'
        if pose is None:
            self.interrupt(t)
            self.cal.update(t,None,diagnostic.get('reason','tracking interrupted'))
            return None
        marked = self.events.tracking(t,True)
        calibrating = self.cal.start_ms is not None
        self.cal.update(t,pose)
        if calibrating and self.cal.rotation is not None:
            self.history.clear()
        rotation = pose.rotation
        velocity = acceleration = step = None
        if previous:
            dt = (t-previous.timestamp)/1000
            rotation = interpolate(previous.rotation,rotation,self.s.rotation_alpha)
            delta = np.degrees(log_vector(rotation @ previous.rotation.T))
            step = np.linalg.norm(delta)
            velocity = delta/dt
            midpoint = (t+previous.timestamp)/2
            if previous.velocity is not None:
                acceleration = (velocity-previous.velocity)*1000/(midpoint-self.velocity_time)
            self.velocity_time = midpoint
        relative = displacement = None
        if self.cal.rotation is not None:
            relative = angles(rotation @ self.cal.rotation.T)
            displacement = pose.translation-self.cal.translation
        speed = None if velocity is None else np.linalg.norm(velocity)
        self.trajectory.append((t,displacement,speed,step))
        while t-self.trajectory[0][0] > 1000:
            self.trajectory.popleft()
        speeds = [row[2] for row in self.trajectory if row[2] is not None]
        motion = sum(row[3] for row in self.trajectory if row[3] is not None) if speeds else None
        result = SpatialObservation(t,pose,rotation,angles(rotation),relative,displacement,
                                    velocity,acceleration,max(speeds,default=None),motion)
        marked |= self.events.update(t,relative,speed)
        self.history.append((t,result.absolute if relative is None else relative,marked))
        while self.history and t-self.history[0][0] > self.s.pose_graph_seconds*1000:
            self.history.popleft()
        self.previous = result
        return result
