"""Face-local geometry using MediaPipe Tasks contour and eye corner indices."""
from dataclasses import dataclass
from math import isfinite

import numpy as np

ANCHORS = (33, 263)
LEFT_BROW = (300, 293, 334, 296, 336)
RIGHT_BROW = (70, 63, 105, 66, 107)
OUTER_LIP = (61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146,61)
INNER_LIP = (78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95,78)
JAW = (149,176,148,152,377,400,378)
LIP_PAIRS = ((82,87),(13,14),(312,317))
REGIONS = {
    "left_brow": LEFT_BROW, "right_brow": RIGHT_BROW,
    "mouth": (61,291,0,17,82,87,13,14,312,317), "jaw": JAW,
}


def pixel(obs, index):
    if index >= len(obs.landmarks):
        return None
    p = obs.landmarks[index]
    if 0 <= p.x <= 1 and 0 <= p.y <= 1 and isfinite(p.z):
        return p.x * obs.frame_width, p.y * obs.frame_height
    return None


@dataclass(frozen=True)
class FacialReferenceFrame:
    origin: np.ndarray
    axes: np.ndarray
    scale: float

    def normalize(self, points):
        return ((points-self.origin) @ self.axes.T) / self.scale


def reference(obs):
    anchors = [pixel(obs, index) for index in ANCHORS]
    if min(obs.frame_width,obs.frame_height) <= 0 or None in anchors:
        return None
    first, last = np.asarray(anchors)
    delta = last-first
    scale = float(np.hypot(*delta))
    if scale < 12 or delta[0] <= 0:
        return None
    x, y = delta/scale
    return FacialReferenceFrame((first+last)/2, np.array([[x,y],[-y,x]]), scale)


def features(region, q):
    if region.endswith("brow"):
        return {"height": -q[:,1].mean(), "inner": -q[-2:,1].mean(),
                "outer": -q[:2,1].mean(), "x": q[:,0].mean()}
    corners = corner_features(q[:2])
    if corners is None:
        return None
    central = lip_features(q[2:])
    if central is None:
        return corners
    return central | corners | {"mar":central["opening"]/corners["width"]}


def corner_features(q):
    width = q[1,0]-q[0,0]
    if not .08 <= width <= 1.2:
        return None
    return {"width":width, "left_x":q[1,0], "left_y":q[1,1],
            "right_x":q[0,0], "right_y":q[0,1]}


def lip_features(q):
    gaps = q[3::2,1]-q[2::2,1]
    upper = q[4,1]-q[0,1]
    lower = q[1,1]-q[5,1]
    if min(gaps) < -.015:
        return None
    opening = np.maximum(gaps,0).mean()
    result = {"opening":opening, "upper":q[0,1], "lower":q[1,1],
              "lip_contact_gap":opening}
    if min(upper,lower) >= -.015:
        result["lip_thickness"] = (max(0,upper)+max(0,lower))/2
    return result


def measure(obs, frame, region):
    points = [pixel(obs,index) for index in REGIONS[region]]
    if region == "jaw":
        if points[3] is None:
            return None
        right = [p for p in points[:3] if p is not None]
        left = [p for p in points[4:] if p is not None]
        if not right or not left:
            return None
        chin = frame.normalize([points[3]])
        span = frame.normalize(left)[:,0].max()-frame.normalize(right)[:,0].min()
        if not .2 <= chin[0,1] <= 2.5 or abs(chin[0,0]) > 2.5 or span < .10:
            return None
        return chin,{"chin_x":chin[0,0],"chin_y":chin[0,1]}
    if region == "mouth" and None not in points[2:] and None in points[:2]:
        q = frame.normalize(points[2:])
        if np.abs(q).max() > 2.5:
            return None
        # The central lip gap is measurable without a corner. Width and MAR are unavailable.
        values = lip_features(q)
        return (q,values) if values is not None else None
    if region == "mouth" and None not in points[:2] and None in points[2:]:
        q = frame.normalize(points[:2])
        values = corner_features(q) if np.abs(q).max() <= 2.5 else None
        return (q,values) if values is not None else None
    if None in points:
        return None
    q = frame.normalize(points)
    if np.abs(q).max() > 2.5:
        return None
    if region.endswith("brow"):
        span = q[0,0]-q[-1,0]
        if (span if region=="left_brow" else -span) < .035:
            return None
    values = features(region,q)
    return (q,values) if values is not None else None
