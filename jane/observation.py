from dataclasses import dataclass


@dataclass(frozen=True)
class Landmark:
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class FrameObservation:
    frame_id: int
    timestamp_ms: int
    frame_width: int
    frame_height: int
    landmarks: tuple[Landmark, ...]
    inference_ms: float
    blendshapes: tuple[tuple[str,float], ...] = ()

    @property
    def face_present(self):
        return bool(self.landmarks)

    @property
    def landmark_count(self):
        return len(self.landmarks)
