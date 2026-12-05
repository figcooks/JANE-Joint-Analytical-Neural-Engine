from contextlib import contextmanager
import logging
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision


@contextmanager
def detector(settings):
    model = None
    if settings.body:
        try:
            options = vision.PoseLandmarkerOptions(
                base_options=BaseOptions(model_asset_buffer=settings.body_model.read_bytes(),
                                         delegate=BaseOptions.Delegate.CPU),
                running_mode=vision.RunningMode.VIDEO, num_poses=1)
            model = vision.PoseLandmarker.create_from_options(options)
        except Exception as exc:
            logging.warning("Body unavailable (%s). Try python scripts/download_pose.py", exc)
    try:
        yield model
    finally:
        if model is not None:
            model.close()


def detect(model, frame, timestamp, image=None):
    if image is None:
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                     data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    from ..profile import timed
    poses = timed('pose_inference',model.detect_for_video,image,timestamp).pose_landmarks
    return poses[0] if poses else ()
