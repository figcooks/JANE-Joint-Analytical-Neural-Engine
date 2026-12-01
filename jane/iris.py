from math import dist


def relative(eye, open_threshold):
    if eye is None or eye.ear <= open_threshold or len(eye.iris) != 5:
        return None
    a, b, c, d, e, f = eye.six
    width = dist(a, d)
    if width < 4:
        return None
    ux, uy = (d[0]-a[0])/width, (d[1]-a[1])/width

    def height(p):
        return -(p[0]-a[0])*uy + (p[1]-a[1])*ux

    top, bottom = (height(b)+height(c))/2, (height(e)+height(f))/2
    center, *rim = eye.iris
    if bottom-top < 2 or min(dist(center,p) for p in rim) < .5:
        return None
    x = ((center[0]-a[0])*ux + (center[1]-a[1])*uy)/width
    y = (height(center)-top)/(bottom-top)
    if 0 <= x <= 1 and 0 <= y <= 1:
        return x-.5, y-.5


def direction(position, mirror=False):
    if position is None:
        return "UNAVAILABLE"
    x, y = position
    if max(abs(x), abs(y)) < .12:
        return "CENTER"
    if abs(x) > abs(y):
        return "IMAGE RIGHT" if (x > 0) != mirror else "IMAGE LEFT"
    return "DOWN" if y > 0 else "UP"
