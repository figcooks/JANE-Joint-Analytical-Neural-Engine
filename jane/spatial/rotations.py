import cv2
import numpy as np


def log_vector(rotation):
    return cv2.Rodrigues(rotation)[0].ravel()


def interpolate(previous, current, weight):
    delta = log_vector(current @ previous.T)
    return cv2.Rodrigues(weight * delta)[0] @ previous


def angles(r):
    """Degrees for Rz(roll) Ry(yaw) Rx(pitch); fix roll to zero at lock."""
    horizontal = np.hypot(r[0,0], r[1,0])
    yaw = np.arctan2(-r[2,0], horizontal)
    if horizontal < 1e-7:
        pitch, roll = np.arctan2(-r[1,2], r[1,1]), 0.
    else:
        pitch, roll = np.arctan2(r[2,1],r[2,2]), np.arctan2(r[1,0],r[0,0])
    return np.degrees([yaw,pitch,roll])


def mean_rotation(rotations):
    u, _, vt = np.linalg.svd(np.sum(rotations,axis=0))
    return u @ np.diag([1.,1.,np.linalg.det(u @ vt)]) @ vt
