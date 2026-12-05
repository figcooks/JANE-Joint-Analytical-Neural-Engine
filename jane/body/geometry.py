"""Projected pixel geometry. Anatomical left is MediaPipe's odd index."""
from math import atan2, degrees, hypot, isfinite


def points(raw, width, height, settings):
    valid, quality = {}, {}
    for i in (0, 11, 12, 13, 14, 15, 16, 23, 24):
        if i >= len(raw):
            quality[i] = "missing"
            continue
        p = raw[i]
        v, c = p.visibility, p.presence
        if any(x is None or not isfinite(x) for x in (p.x, p.y, v, c)):
            quality[i] = "invalid"
            continue
        quality[i] = f"{v:.2f}/{c:.2f}"
        if not (0 <= p.x <= 1 and 0 <= p.y <= 1):
            quality[i] += " outside frame"
        elif v < settings.body_visibility_threshold:
            quality[i] += " low visibility"
        elif c < settings.body_presence_threshold:
            quality[i] += " low presence"
        if (0 <= p.x <= 1 and 0 <= p.y <= 1 and
                settings.body_visibility_threshold <= v <= 1 and
                settings.body_presence_threshold <= c <= 1):
            valid[i] = (p.x*(width-1), p.y*(height-1))
    return valid, quality


def sub(a, b):
    return a[0]-b[0], a[1]-b[1]


def angle(x, y):
    return degrees(atan2(y, x))


def wrap(x):
    return (x+180) % 360-180


def mid(a, b):
    return ((a[0]+b[0])/2, (a[1]+b[1])/2)


def measure(p):
    m = {}
    width = None
    for i, group in ((11, "shoulder"), (23, "hip")):
        if i in p and i+1 in p:
            x, y = mid(p[i], p[i+1])
            m[group+".x_px"], m[group+".y_px"] = x, y
            d = sub(p[i], p[i+1])
            if hypot(*d) >= 2:
                m[group+".tilt_deg"] = angle(*d)
                if i == 11:
                    width = m["shoulder.width_px"] = hypot(*d)
    if width and "hip.tilt_deg" in m:
        dx, dy = sub(mid(p[11], p[12]), mid(p[23], p[24]))
        if hypot(dx, dy) >= 2:
            m["torso.lean_deg"] = angle(-dy, dx)
            m["torso.alignment_deg"] = wrap(m["shoulder.tilt_deg"]-m["hip.tilt_deg"])
            m["torso.x"], m["torso.y"] = dx/width, -dy/width
    for i, side in ((11, "left."), (12, "right.")):
        if width and i+12 in p:
            m[side+"lift"] = (p[i+12][1]-p[i][1])/width
        if width and i+4 in p:
            x, y = sub(p[i+4], p[i])
            m[side+"wrist_x"], m[side+"wrist_y"] = x/width, -y/width
        if i+2 not in p:
            continue
        upper = sub(p[i+2], p[i]) if i in p else (0, 0)
        fore = sub(p[i+4], p[i+2]) if i+4 in p else (0, 0)
        if hypot(*upper) >= 2:
            m[side+"raise_deg"] = abs(angle(upper[1], upper[0]))
        if hypot(*fore) >= 2:
            m[side+"fore_deg"] = angle(fore[0], -fore[1])
            if hypot(*upper) >= 2:
                m[side+"elbow_deg"] = abs(wrap(angle(*fore)-angle(*upper)-180))
    for key in ("lift", "raise_deg", "elbow_deg"):
        if "left."+key in m and "right."+key in m:
            m["difference."+key] = m["left."+key]-m["right."+key]
    return m
