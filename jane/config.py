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
    display_width: int = 0
    display_height: int = 0
    fullscreen: bool = False
    reduced_rendering: bool = False
    body_window: bool = True
    mirror: bool = True
    body: bool = False
    body_model: Path = MODEL.with_name("pose_landmarker_lite.task")
    body_hz: float = 12
    body_visibility_threshold: float = .5
    body_presence_threshold: float = .5
    body_diagnostics: bool = False
    body_stale_ms: float = 250
    body_event_degrees: float = 20
    body_event_distance: float = .2
    body_event_seconds: float = .15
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
    spatial: bool = True
    axes: bool = True
    widget: bool = True
    pose_method: str = "ransac"
    fov: float = 60
    intrinsics: tuple | None = None
    distortion: tuple = (0.,0.,0.,0.,0.)
    rotation_alpha: float = .6
    spatial_diagnostics: bool = False
    neutral_seconds: float = 5
    max_reprojection: float = 5
    min_points: int = 8
    move_entry: float = 15
    move_exit: float = 10
    move_ms: int = 150
    rapid_speed: float = 90
    pose_gap_ms: int = 180
    pose_graph_seconds: float = 12
    facial: bool = True
    blendshapes: bool = False
    facial_overlay: bool = False
    facial_expanded: bool = False
    facial_diagnostics: bool = False
    facial_seconds: float = 5
    facial_samples: int = 15
    facial_smoothing_ms: float = 70
    facial_gap_ms: int = 180
    facial_neutral_angle: float = 15
    facial_brow_threshold: float = .025
    facial_mouth_threshold: float = .025
    facial_jaw_threshold: float = .035
    facial_event_ms: int = 150
    facial_graph_seconds: float = 12


def parse(argv=None):
    p = argparse.ArgumentParser(description="JANE v0.5.0 body kinematics",
        epilog="M mesh, L points, B box, H system HUD, F mirror, O ocular HUD, E eye contours, "
               "I irises, G graph, C calibrate, R reset counts. S spatial HUD, A axes, P PnP points, D forward arrow, W cube, T pose graph, N neutral, X reset motion, U raw/smooth. "
               "K facial HUD, J jaw, V brows, Y lips, Z facial neutral, 1 facial graph, 2 blendshapes, 3 reset facial events. Q/Esc quit.")
    for key in ("ocular", "eye_overlay", "spatial", "axes", "widget"):
        p.add_argument("--"+key.replace("_","-"), action=argparse.BooleanOptionalAction, default=True)
    for key in ("facial","blendshapes","facial_overlay","facial_expanded"):
        p.add_argument("--"+key.replace("_","-"),action=argparse.BooleanOptionalAction,
                       default=getattr(Settings,key))
    p.add_argument("--facial-diagnostics",action="store_true")
    facial_numbers = ("facial_seconds","facial_samples","facial_smoothing_ms","facial_gap_ms",
                      "facial_neutral_angle","facial_brow_threshold","facial_mouth_threshold",
                      "facial_jaw_threshold","facial_event_ms","facial_graph_seconds")
    for key in facial_numbers:
        default = getattr(Settings,key)
        p.add_argument("--"+key.replace("_","-"),type=int if isinstance(default,int)
                       and key in ("facial_samples","facial_gap_ms","facial_event_ms") else float,default=default)
    p.add_argument("--pose-method",choices=("ransac","iterative"),default="ransac")
    p.add_argument("--intrinsics",type=float,nargs=4,metavar=("FX","FY","CX","CY"))
    p.add_argument("--distortion",type=float,nargs="+",default=Settings.distortion)
    p.add_argument("--spatial-diagnostics", action="store_true", help="Print local calibration counts and rejected vertex IDs")
    spatial_numbers = ("fov","rotation_alpha","neutral_seconds","max_reprojection","min_points",
                       "move_entry","move_exit","move_ms","rapid_speed","pose_gap_ms","pose_graph_seconds")
    for key in spatial_numbers:
        default = getattr(Settings,key)
        p.add_argument("--"+key.replace("_","-"),type=int if key in ("min_points","move_ms","pose_gap_ms") else float,default=default)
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
    p.add_argument("--body", action=argparse.BooleanOptionalAction, default=False,
                   help="Space toggles clean preview. Tab cycles graphs. 4 panel, 5 skeleton, 6 calibrate, 7 history, 8 quality, 9 reset events, 0 expand")
    p.add_argument("--body-model", type=Path, default=Settings.body_model)
    p.add_argument("--body-diagnostics", action="store_true")
    for name in ("body_hz", "body_visibility_threshold", "body_presence_threshold", "body_stale_ms",
                 "body_event_degrees", "body_event_distance", "body_event_seconds"):
        p.add_argument("--"+name.replace("_","-"), type=float, default=getattr(Settings,name))
    for axis,default in (("width",1920),("height",1080)):
        p.add_argument("--display-"+axis,type=int,default=default)
        p.add_argument("--capture-"+axis,dest=axis,type=int,default=argparse.SUPPRESS)
    p.add_argument("--fullscreen",action="store_true")
    p.add_argument("--reduced-rendering",action="store_true")
    p.add_argument("--body-window",action=argparse.BooleanOptionalAction,default=True)
    args = p.parse_args(argv)
    if not (640<=args.display_width<=3840 and 360<=args.display_height<=2160):
        p.error("Display dimensions must be within 640x360 to 3840x2160")
    if not all(isfinite(x) and x > 0 for x in (args.body_event_degrees,args.body_event_distance,args.body_event_seconds)):
        p.error("Body event thresholds must be finite and positive")
    if not (5 <= args.body_hz <= 30 and 0 <= args.body_visibility_threshold <= 1
            and 0 <= args.body_presence_threshold <= 1 and 0 < args.body_stale_ms < 10000):
        p.error("Body rate must be 5–30 Hz, thresholds 0–1 and freshness limit between 0 and 10000 ms")
    if args.intrinsics is not None:
        args.intrinsics = tuple(args.intrinsics)
        if min(args.intrinsics[:2])<=0 or not all(map(isfinite,args.intrinsics)):
            p.error("intrinsics require finite values and positive focal lengths")
    args.distortion = tuple(args.distortion)
    if len(args.distortion) not in (4,5,8,12,14) or not all(map(isfinite,args.distortion)):
        p.error("invalid OpenCV distortion coefficients")
    s = Settings(**vars(args))
    if (any(not isfinite(getattr(s,k)) or getattr(s,k)<=0 for k in spatial_numbers)
            or not 1<s.fov<179 or s.rotation_alpha>1 or not 6<=s.min_points<=13
            or not s.move_exit<s.move_entry<180):
        p.error("invalid spatial geometry, timing, smoothing or event thresholds")
    if (any(not isfinite(getattr(s,k)) or getattr(s,k)<=0 for k in facial_numbers)
            or not 3<=s.facial_samples<=4096 or s.facial_neutral_angle>20):
        p.error("invalid facial timing, thresholds or calibration sample count")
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
