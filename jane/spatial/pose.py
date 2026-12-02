from dataclasses import dataclass
from functools import lru_cache
from math import radians, tan

import cv2
import numpy as np

from .landmarks import INDICES, MODEL


@lru_cache(maxsize=8)
def camera(width, height, fov, intrinsics=None):
    if min(width, height) <= 0 or not 1 < fov < 179:
        raise ValueError("Invalid frame size or horizontal field of view")
    focal = width / (2 * tan(radians(fov / 2)))
    fx, fy, cx, cy = intrinsics or (focal, focal, (width-1)/2, (height-1)/2)
    if min(fx, fy) <= 0 or not np.isfinite([fx, fy, cx, cy]).all():
        raise ValueError("Invalid camera intrinsics")
    return np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=float)


@dataclass
class Pose:
    rotation: np.ndarray
    vector: np.ndarray
    translation: np.ndarray
    rmse: float
    count: int
    inliers: int
    quality: str
    axes: np.ndarray
    indices: tuple
    pixels: np.ndarray
    mask: np.ndarray
    calibration_issue: str | None


def calibration_issue(model, pixels, available, rmse, max_error):
    if len(model) < max(8, .8*available):
        return "insufficient inliers"
    spread = np.linalg.svd(pixels-pixels.mean(axis=0), compute_uv=False)
    if (model[:,0].min() >= -1 or model[:,0].max() <= 1
            or spread[0] <= 0 or spread[-1] < .12*spread[0]):
        return "poor landmark spread"
    if rmse > min(max_error/2, .02*np.ptp(pixels[:,0])):
        return "excessive reprojection error"
    return None


def estimate(obs, s, diagnostic=None):
    def reject(reason):
        if diagnostic is not None:
            diagnostic["reason"] = reason
        return None

    indices = []
    model, pixels = [], []
    for row, index in enumerate(INDICES):
        if index < len(obs.landmarks):
            p = obs.landmarks[index]
            if 0 <= p.x <= 1 and 0 <= p.y <= 1:
                indices.append(index)
                model.append(MODEL[row])
                pixels.append((p.x*obs.frame_width, p.y*obs.frame_height))
    if len(model) < s.min_points:
        return reject("insufficient correspondences")
    obj, img = np.array(model), np.array(pixels)
    if np.linalg.svd(img-img.mean(axis=0), compute_uv=False)[-1] < 2:
        return reject("degenerate image geometry")
    k = camera(obs.frame_width, obs.frame_height, s.fov, s.intrinsics)
    distortion = np.asarray(s.distortion, dtype=float)
    try:
        ids = np.arange(len(obj))
        if s.pose_method == "ransac":
            ok, r, t, inliers = cv2.solvePnPRansac(obj, img, k, distortion,
                iterationsCount=80, reprojectionError=s.max_reprojection, flags=cv2.SOLVEPNP_EPNP)
            if not ok or inliers is None or len(inliers) < max(s.min_points, .65*len(obj)):
                return reject("insufficient RANSAC inliers")
            ids = inliers.ravel()
        else:
            ok, r, t = cv2.solvePnP(obj, img, k, distortion, flags=cv2.SOLVEPNP_ITERATIVE)
            if not ok:
                return reject("pose solver failed")
        r, t = cv2.solvePnPRefineLM(obj[ids], img[ids], k, distortion, r, t)
        if not np.isfinite(r).all() or not np.isfinite(t).all():
            return reject("nonfinite pose")
        rotation = cv2.Rodrigues(r)[0]
        if (MODEL @ rotation.T + t.ravel())[:, 2].min() <= 0:
            return reject("invalid depth")
        proj = cv2.projectPoints(obj[ids], r, t, k, distortion)[0].reshape(-1,2)
        rmse = float(np.sqrt(np.mean(np.sum((proj-img[ids])**2,axis=1))))
        if not np.isfinite(rmse) or rmse > s.max_reprojection:
            return reject("excessive reprojection error")
        quality = "DEGRADED" if rmse > s.max_reprojection/2 or len(ids)<len(obj) else "VALID"
        axes = cv2.projectPoints(np.vstack((np.zeros(3), np.eye(3)*3, [0,0,-4])), r,t,k,distortion)[0].reshape(-1,2)
        if not np.isfinite(axes).all() or np.abs(axes).max()>1e6:
            return reject("invalid projected axes")
        mask = np.zeros(len(obj), dtype=bool)
        mask[ids] = True
        issue = calibration_issue(obj[ids],img[ids],len(obj),rmse,s.max_reprojection)
        return Pose(rotation,r.ravel(),t.ravel(),rmse,len(obj),len(ids),quality,axes,
                    tuple(indices),img,mask,issue)
    except cv2.error:
        return reject("pose solver failed")
