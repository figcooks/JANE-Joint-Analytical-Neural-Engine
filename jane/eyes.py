"""Anatomical eyes in original image coordinates. Contours follow Tasks topology."""
from dataclasses import dataclass
from math import dist, isfinite

from .observation import FrameObservation

Point = tuple[float, float]


@dataclass(frozen=True)
class EyeIndices:
    contour: tuple[int, ...]
    six: tuple[int, ...]
    iris: tuple[int, ...]  # center followed by four rim points


LEFT = EyeIndices((362, 398, 384, 385, 386, 387, 388, 466, 263, 249, 390, 373, 374, 380, 381, 382),
                  (362, 385, 387, 263, 373, 380), (473, 474, 475, 476, 477))
RIGHT = EyeIndices((33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7),
                   (33, 160, 158, 133, 153, 144), (468, 469, 470, 471, 472))


@dataclass(frozen=True)
class EyeGeometry:
    contour: tuple[Point, ...]
    six: tuple[Point, ...]
    iris: tuple[Point, ...]
    ear: float


def pixels(obs, indices):
    points = []
    for index in indices:
        if not 0 <= index < obs.landmark_count:
            return ()
        p = obs.landmarks[index]
        if not (0 <= p.x <= 1 and 0 <= p.y <= 1 and isfinite(p.z)):
            return ()
        points.append((p.x * obs.frame_width, p.y * obs.frame_height))
    return tuple(points)


def extract(obs: FrameObservation, indices: EyeIndices):
    contour = pixels(obs, indices.contour)
    six = pixels(obs, indices.six)
    if not contour or len(six) != 6 or min(obs.frame_width, obs.frame_height) <= 0:
        return None
    a, b, c, d, e, f = six
    width = dist(a, d)
    if width < 4 or d[0] <= a[0]:
        return None
    ear = (dist(b, f) + dist(c, e)) / (2 * width)
    if ear > 1:
        return None
    return EyeGeometry(contour, six, pixels(obs, indices.iris), ear)
