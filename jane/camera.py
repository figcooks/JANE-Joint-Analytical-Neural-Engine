from contextlib import contextmanager

import cv2
import numpy as np


@contextmanager
def camera(settings):
    cap = cv2.VideoCapture(settings.camera)
    try:
        if not cap.isOpened():
            raise RuntimeError("Camera unavailable. Check camera index, Windows privacy settings and other camera apps.")
        for prop, value in ((cv2.CAP_PROP_FRAME_WIDTH, settings.width),
                            (cv2.CAP_PROP_FRAME_HEIGHT, settings.height),
                            (cv2.CAP_PROP_FPS, settings.fps)):
            cap.set(prop, value)
        yield cap
    finally:
        cap.release()


def valid_frame(ok, frame):
    return (ok and isinstance(frame, np.ndarray) and frame.dtype == np.uint8
            and frame.ndim == 3 and frame.shape[2] == 3 and frame.size > 0)
