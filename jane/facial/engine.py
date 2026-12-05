from collections import deque
from dataclasses import dataclass
from math import expm1

import numpy as np

from ..spatial.rotations import angles
from .calibration import Calibration
from .events import Events
from .geometry import REGIONS, measure, reference

# Yaw and pitch limits for usable image geometry by region.
LIMITS = {"left_brow": (32,24), "right_brow": (32,24), "mouth": (38,28), "jaw": (25,18)}
CHANNELS = {"left_brow": (("height","LEFT BROW RAISE",1),("height","LEFT BROW LOWER",-1)),
            "right_brow": (("height","RIGHT BROW RAISE",1),("height","RIGHT BROW LOWER",-1)),
            "mouth": (("opening","MOUTH OPENING",1),("width","MOUTH STRETCH",1)),
            "jaw": (("chin_y","JAW OPENING",1),("chin_x","CHIN SHIFT LEFT",1),
                    ("chin_x","CHIN SHIFT RIGHT",-1))}


@dataclass(frozen=True)
class RegionReading:
    quality: str
    reason: str
    raw: dict | None = None
    smooth: dict | None = None
    delta: dict | None = None
    velocity: dict | None = None
    magnitude: float | None = None


@dataclass(frozen=True)
class FacialObservation:
    timestamp_ms: int
    regions: dict
    brow_asymmetry: float | None
    corner_asymmetry: float | None
    blendshapes: dict
    pose_status: str


class FacialEngine:
    def __init__(self,settings):
        self.settings = settings
        self.cal = Calibration(settings)
        self.events = Events(settings.facial_event_ms)
        self.history = deque(maxlen=4096)
        self.previous = {}
        self.last_time = None

    def interrupt(self):
        self.previous.clear()
        self.events.candidates.clear()
        self.cal.interrupt()
        if self.history and self.history[-1][1] is not None:
            self.history.append((self.last_time,None,False))

    def reset_events(self):
        self.events = Events(self.settings.facial_event_ms)
        self.history.clear()

    def update(self,obs,spatial=None):
        t = obs.timestamp_ms
        valid_time = isinstance(t,int) and t >= 0 and (self.last_time is None or t > self.last_time)
        if not valid_time or (self.last_time is not None and t-self.last_time > self.settings.facial_gap_ms):
            self.interrupt()
        dt = t-self.last_time if valid_time and self.last_time is not None else 0
        if valid_time:
            self.last_time = t
        frame = reference(obs) if valid_time else None
        if frame is None:
            self.interrupt()
        pose = spatial.pose if spatial is not None else None
        supported = pose is not None and pose.calibration_issue is None
        yaw,pitch = abs(angles(pose.rotation)[:2]) if pose is not None else (0,0)
        evaluable = supported or not self.settings.spatial
        frontal = yaw <= self.settings.facial_neutral_angle and pitch <= self.settings.facial_neutral_angle
        pose_status = ("POSE SUPPORTED" if supported else
                       "2D ONLY" if not self.settings.spatial else "POSE LIMITED")
        measured, rejected, unavailable = {}, {}, {}
        for name,(max_yaw,max_pitch) in LIMITS.items():
            geometry = measure(obs,frame,name) if frame is not None else None
            if geometry is None:
                if not valid_time:
                    unavailable[name] = "invalid timestamp"
                elif not obs.face_present:
                    unavailable[name] = "face unavailable"
                elif frame is None:
                    unavailable[name] = "invalid reference anchors"
                else:
                    unavailable[name] = "invalid region geometry"
            elif yaw > max_yaw or pitch > max_pitch:
                unavailable[name] = "excessive head rotation"
            else:
                points,vals = geometry
                # Central lip opening survives turns that make lateral corner motion unreliable.
                if name=="mouth" and (yaw>20 or pitch>20):
                    vals = {k:v for k,v in vals.items() if k not in ("left_x","right_x","left_y","right_y","width")}
                measured[name] = points,vals
                if not evaluable:
                    rejected[name] = "pose unsupported"
                elif not frontal:
                    rejected[name] = "face camera for neutral"
                elif name == "mouth" and "width" not in vals:
                    rejected[name] = "mouth corner unavailable"
                elif name == "mouth" and "opening" not in vals:
                    rejected[name] = "inner lip geometry unavailable"
        calibrating = self.cal.start_ms is not None
        from ..profile import timed
        if valid_time and timed('facial_calibration',self.cal.update,t,measured,unavailable | rejected):
            self.reset_events()
            self.previous.clear()
        rows,channels = {},{}
        for name in REGIONS:
            if name in unavailable:
                rows[name] = RegionReading("UNAVAILABLE",unavailable[name])
                self.previous.pop(name,None)
                continue
            points,raw = measured[name]
            prior = self.previous.get(name)
            usable_motion = evaluable and yaw <= 20 and pitch <= 20
            alpha = -expm1(-dt/self.settings.facial_smoothing_ms)
            smooth = {k: (prior[k]+alpha*(v-prior[k]) if prior and k in prior else v)
                      for k,v in raw.items()}
            velocity = ({k:(v-prior[k])*1000/dt for k,v in smooth.items() if k in prior}
                        if prior and dt>0 else None)
            if usable_motion:
                self.previous[name] = smooth
            else:
                self.previous.pop(name,None)
                velocity = None
            profile = self.cal.profiles.get(name)
            delta = {k:v-profile.features[k] for k,v in smooth.items()
                     if k in profile.features} if profile else None
            magnitude = None
            if profile and usable_motion and (name != "mouth" or {"width","opening"} <= delta.keys()):
                magnitude = float(np.sqrt(np.mean(np.sum((points-profile.points)**2,axis=1))))
            partial = name == "mouth" and not {"width","opening","lip_thickness"} <= raw.keys()
            quality = "VALID" if supported and usable_motion and not partial else "DEGRADED"
            reason = ("mouth corner unavailable" if "width" not in raw else
                      "inner lip geometry unavailable" if "opening" not in raw else
                      "lip thickness unavailable") if partial else "" if quality=="VALID" else "2D or limited pose"
            rows[name] = RegionReading(quality,reason,
                                       raw,smooth,delta,velocity,magnitude)
            if profile and usable_motion and not calibrating:
                for key,label,sign in CHANNELS[name]:
                    floor = getattr(self.settings,"facial_"+("brow" if name.endswith("brow") else name)+"_threshold")
                    if key in delta:
                        channels[label] = sign*delta[key],max(floor,4*profile.noise[key])
        brow = corner = None
        left, right, mouth = (rows[name].delta for name in ("left_brow","right_brow","mouth"))
        if supported and yaw <= 15 and pitch <= 15:
            if left is not None and right is not None:
                brow = left["height"]-right["height"]
            if mouth is not None and "left_y" in mouth:
                corner = mouth["right_y"]-mouth["left_y"]  # positive means greater upward left movement
        if valid_time:
            marked = timed('facial_events',self.events.update,t,channels)
            graph_brows = [row.get("height") if row else None for row in (left,right)]
            mar = rows["mouth"].smooth
            trace = (*graph_brows, mar.get("mar") if mar else None,
                     rows["jaw"].delta.get("chin_y") if rows["jaw"].delta else None,brow)
            self.history.append((t,trace,marked))
            while t-self.history[0][0] > 1000*self.settings.facial_graph_seconds:
                self.history.popleft()
        return FacialObservation(t,rows,brow,corner,dict(obs.blendshapes) if valid_time and obs.face_present else {},pose_status)
