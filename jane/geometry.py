from math import isfinite


def project(point, width, height):
    if not all(isfinite(val) for val in (point.x, point.y, point.z)):
        return None
    return (round(min(1, max(0, point.x)) * (width - 1)),
            round(min(1, max(0, point.y)) * (height - 1)))


def bounds(points):
    valid = [p for p in points if p is not None]
    if valid:
        xs, ys = zip(*valid)
        return (min(xs), min(ys)), (max(xs), max(ys))
