import argparse
from math import isfinite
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
    ocular: bool = True
    eye_overlay: bool = True
    ear_alpha: float = .55
    calibration_seconds: float = 5
    left_threshold: float = .17
    right_threshold: float = .17
    hysteresis: float = .035
    min_blink_ms: int = 60
    prolonged_ms: int = 500
    blink_window_seconds: float = 60
    max_gap_ms: int = 180
    graph_seconds: float = 12


def parse(argv=None):
    p = argparse.ArgumentParser(description="JANE v0.2 ocular intelligence",
        epilog="M mesh, L points, B box, H system HUD, F mirror, O ocular HUD, E eye contours, "
               "I irises, G graph, C calibrate, R reset counts, Q/Esc quit.")
    for key in ("ocular", "eye_overlay"):
        p.add_argument("--"+key.replace("_","-"), action=argparse.BooleanOptionalAction, default=True)
    ocular_numbers = ("ear_alpha", "calibration_seconds", "left_threshold", "right_threshold",
                      "hysteresis", "min_blink_ms", "prolonged_ms", "blink_window_seconds",
                      "max_gap_ms", "graph_seconds")
    for key in ocular_numbers:
        p.add_argument("--"+key.replace("_","-"), type=int if key.endswith("_ms") else float,
                       default=getattr(Settings,key))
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
    if any(not isfinite(getattr(s,k)) or getattr(s,k)<=0 for k in ocular_numbers):
        p.error("ocular parameters must be positive and finite")
    if (s.ear_alpha > 1 or max(s.left_threshold,s.right_threshold)+s.hysteresis >= 1
            or s.prolonged_ms <= s.min_blink_ms):
        p.error("check smoothing, threshold hysteresis and blink duration ranges")
    return s
