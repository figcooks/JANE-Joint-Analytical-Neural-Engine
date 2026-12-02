import json
import platform
import sys
from time import perf_counter_ns
from .spatial.engine import SpatialEngine
from .spatial.overlay import draw as spatial_panel
from .facial.engine import FacialEngine
from .facial.overlay import draw as facial_panel
from .ocular import OcularEngine
from .ocular_overlay import panel
from collections import deque
from dataclasses import asdict
from importlib.metadata import version
from time import perf_counter, sleep

import cv2

from .camera import camera, valid_frame
from .config import parse
from .face import landmarker, observe, topology
from .overlay import Display, TITLE, render
from .telemetry import LoopRate, Timestamp, stats


def preview(cap, engine, settings):
    edges = topology()
    display = Display(mirror=settings.mirror)
    ocular = OcularEngine(settings) if settings.ocular else None
    display.contour = display.iris = settings.eye_overlay
    spatial = SpatialEngine(settings) if settings.spatial else None
    display.axes,display.widget = settings.axes,settings.widget
    spatial_times, errors = deque(maxlen=100_000), deque(maxlen=100_000)
    accepted = 0
    facial = FacialEngine(settings) if settings.facial else None
    display.brows = display.lips = display.jaw = settings.facial_overlay
    display.facial_expanded = settings.facial_expanded
    display.facial_hud = settings.facial_expanded
    facial_times = deque(maxlen=100_000)
    facial_valid = dict.fromkeys(facial.cal.status,0) if facial else {}
    ocular_times = deque(maxlen=100_000)
    processing_times = deque(maxlen=100_000)
    valid = 0
    session_start = perf_counter_ns()
    rate, clock = LoopRate(), Timestamp()
    durations, speeds = deque(maxlen=100_000), deque(maxlen=100_000)
    start = perf_counter()
    frame_id = failures = 0
    actual = None
    first_completion = None
    while True:
        if settings.benchmark_seconds and perf_counter() - start >= settings.benchmark_seconds:
            break
        ok, frame = cap.read()
        if not valid_frame(ok, frame):
            if ocular:
                ocular.interrupt()
            if spatial and spatial.last_time is not None:
                spatial.interrupt(spatial.last_time)
            if facial:
                facial.interrupt()
            failures += 1
            if failures >= 10:
                raise RuntimeError("Camera returned ten invalid frames. Reconnect it or try a different camera index.")
            sleep(0.03)
            continue
        failures = 0
        processing_start = perf_counter_ns()
        obs = observe(engine, frame, frame_id, clock.next())
        actual = (obs.frame_width, obs.frame_height)
        pose = None
        if spatial:
            spatial_start = perf_counter_ns()
            pose = spatial.update(obs)
            if settings.benchmark_seconds:
                spatial_times.append((perf_counter_ns()-spatial_start)/1e6)
                if pose:
                    accepted += 1
                    errors.append(pose.pose.rmse)
        reading = None
        if ocular:
            ocular_start = perf_counter_ns()
            dim = frame[::32, ::32].mean() < 18
            reading = ocular.update(obs, dim, bool(pose and pose.iris_limited))
            if settings.benchmark_seconds:
                ocular_times.append((perf_counter_ns()-ocular_start)/1e6)
                valid += reading.combined_ear is not None
        face = None
        if facial:
            facial_start = perf_counter_ns()
            face = facial.update(obs,pose)
            if settings.benchmark_seconds:
                facial_times.append((perf_counter_ns()-facial_start)/1e6)
                for name,region in face.regions.items():
                    facial_valid[name] += region.raw is not None
        image = render(frame, obs, edges, display, rate.fps, reading, pose, facial is not None)
        if ocular:
            panel(image, ocular, reading, display, (perf_counter_ns()-session_start)/1e9)
        if spatial:
            spatial_panel(image,spatial,pose,display)
        if facial:
            image = facial_panel(image,facial,face,display)
        cv2.imshow(TITLE, image)
        key = cv2.waitKey(1)
        quit_requested = display.key(key)
        if ocular and chr(key & 255).lower() == "c":
            ocular.interrupt()
            ocular.cal.start(obs.timestamp_ms)
        if ocular and chr(key & 255).lower() == "r":
            ocular.blinks.reset()
            ocular.history.clear()
        if spatial and chr(key & 255).lower() == 'n':
            spatial.calibrate(obs.timestamp_ms)
        if spatial and chr(key & 255).lower() == 'x':
            spatial.reset()
        if facial and chr(key & 255).lower() == "z":
            facial.cal.start(obs.timestamp_ms)
            display.facial_hud = True
        if facial and (key & 255) == ord("3"):
            facial.reset_events()
        now = perf_counter()
        if settings.benchmark_seconds:
            processing_times.append((perf_counter_ns()-processing_start)/1e6)
            durations.append(obs.inference_ms)
            if rate.times and now > rate.times[-1]:
                speeds.append(1 / (now - rate.times[-1]))
        if first_completion is None:
            first_completion = now
        rate.complete(now)
        frame_id += 1
        if quit_requested or cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) == 0:
            break
    if settings.benchmark_seconds:
        mean_loop_fps = None
        if frame_id > 1 and now > first_completion:
            mean_loop_fps = (frame_id-1)/(now-first_completion)
        print(json.dumps(dict(frames=frame_id, mean_loop_fps=mean_loop_fps, elapsed_seconds=perf_counter() - start,
                              sample_limit=durations.maxlen, resolution=actual,
                              ocular_ms=stats(ocular_times), processing_ms=stats(processing_times),
                              spatial_ms=stats(spatial_times), reprojection_px=stats(errors),
                              valid_pose=accepted if spatial else None,
                              invalid_pose_rate=1-accepted/frame_id if spatial and frame_id else None,
                              facial_ms=stats(facial_times), facial_region_counts=facial_valid,
                              facial_region_invalid_rates={k:1-v/frame_id for k,v in facial_valid.items()}
                                  if frame_id else {},
                              valid_ocular=valid if ocular else None,
                              invalid_ocular_rate=1-valid/frame_id if ocular and frame_id else None,
                              inference_ms=stats(durations), interval_fps=stats(speeds),
                              settings=asdict(settings) | {"model": settings.model.name},
                              os=platform.platform(), processor=platform.processor(),
                              python=platform.python_version(),
                              packages={p: version(p) for p in ("opencv-contrib-python", "numpy", "mediapipe")}),
                         indent=2))


def main(argv=None):
    settings = parse(argv)
    try:
        if not settings.model.is_file():
            raise RuntimeError(f"Missing {settings.model}. Run: python scripts/download_model.py")
        consent = input("Local camera preview; no recording. Keep others out of frame. Type YES to enable camera: ")
        if consent.strip().upper() != "YES":
            return 0
        with landmarker(settings) as engine, camera(settings) as cap:
            try:
                preview(cap, engine, settings)
            finally:
                cv2.destroyAllWindows()
    except EOFError:
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"JANE: {exc}", file=sys.stderr)
        return 1
    return 0
