from math import isfinite

CATEGORIES = (
    "browDownLeft","browDownRight","browInnerUp","browOuterUpLeft","browOuterUpRight",
    "jawOpen","jawLeft","jawRight","jawForward","mouthClose","mouthFunnel","mouthPucker",
    "mouthStretchLeft","mouthStretchRight","mouthPressLeft","mouthPressRight",
    "mouthUpperUpLeft","mouthUpperUpRight","mouthLowerDownLeft","mouthLowerDownRight",
)


def coefficients(result):
    faces = getattr(result,"face_blendshapes",None)
    if not isinstance(faces,(tuple,list)) or not faces:
        return ()
    return tuple((category.category_name,float(category.score))
                 for category in faces[0]
                 if category.category_name in CATEGORIES
                 and isinstance(category.score,(int,float))
                 and isfinite(category.score) and 0 <= category.score <= 1)
