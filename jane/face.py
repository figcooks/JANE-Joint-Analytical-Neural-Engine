from time import perf_counter

import cv2
from .profile import timed
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from .facial.blendshapes import coefficients
from .observation import FrameObservation, Landmark


def landmarker(settings):
    try:
        options = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=settings.model.read_bytes(),
                                     delegate=BaseOptions.Delegate.CPU),
            running_mode=vision.RunningMode.VIDEO, num_faces=1,
            min_face_detection_confidence=settings.detection,
            min_face_presence_confidence=settings.presence,
            min_tracking_confidence=settings.tracking,
            output_face_blendshapes=settings.facial and settings.blendshapes, output_facial_transformation_matrixes=False)
        return vision.FaceLandmarker.create_from_options(options)
    except Exception as exc:
        raise RuntimeError(f"Cannot load {settings.model}. Run: python scripts/download_model.py ({exc})") from exc


def make_image(frame):
    rgb = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    return image


def observe(engine, frame, frame_id, timestamp, image=None):
    if image is None:
        image = make_image(frame)
    start = perf_counter()
    result = timed('face_inference',engine.detect_for_video,image,timestamp)
    latency = (perf_counter() - start) * 1000
    points = result.face_landmarks[0] if result.face_landmarks else ()
    return FrameObservation(frame_id, timestamp, frame.shape[1], frame.shape[0],
                            tuple(Landmark(p.x, p.y, p.z) for p in points), latency, coefficients(result) if points else ())


def topology():
    return tuple((edge.start, edge.end) for edge in
                 vision.FaceLandmarksConnections.FACE_LANDMARKS_TESSELATION)
