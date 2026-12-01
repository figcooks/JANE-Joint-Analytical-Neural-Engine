import argparse
from dataclasses import dataclass
from pathlib import Path

MODEL = Path(__file__).resolve().parents[1] / "models" / "face_landmarker.task"


@dataclass(frozen=True)
class Settings:
    camera: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 30
    model: Path = MODEL
    mirror: bool = True
    benchmark_seconds: int | None = None
    detection: float = 0.5
    presence: float = 0.5
    tracking: float = 0.5


def parse(argv=None):
    p = argparse.ArgumentParser(description="JANE v0.1 local facial geometry preview")
    for key in ("camera", "width", "height", "fps", "benchmark_seconds"):
        p.add_argument("--" + key.replace("_", "-"), type=int, default=getattr(Settings, key))
    p.add_argument("--model", type=Path, default=MODEL)
    p.add_argument("--no-mirror", dest="mirror", action="store_false")
    for key in ("detection", "presence", "tracking"):
        p.add_argument("--" + key, type=float, default=0.5, help="Model threshold (0 to 1)")
    s = Settings(**vars(p.parse_args(argv)))
    if s.camera < 0 or min(s.width, s.height, s.fps) < 1:
        p.error("camera must be nonnegative and dimensions and FPS must be positive")
    if s.benchmark_seconds is not None and s.benchmark_seconds < 1:
        p.error("benchmark duration must be positive")
    if not all(0 <= value <= 1 for value in (s.detection, s.presence, s.tracking)):
        p.error("thresholds must lie between 0 and 1")
    return s
