import json
import platform
import sys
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
    rate, clock = LoopRate(), Timestamp()
    durations, speeds = deque(maxlen=100_000), deque(maxlen=100_000)
    start = perf_counter()
    frame_id = failures = 0
    actual = None
    while True:
        if settings.benchmark_seconds and perf_counter() - start >= settings.benchmark_seconds:
            break
        ok, frame = cap.read()
        if not valid_frame(ok, frame):
            failures += 1
            if failures >= 10:
                raise RuntimeError("Camera returned ten invalid frames. Reconnect it or try a different camera index.")
            sleep(0.03)
            continue
        failures = 0
        obs = observe(engine, frame, frame_id, clock.next())
        actual = (obs.frame_width, obs.frame_height)
        cv2.imshow(TITLE, render(frame, obs, edges, display, rate.fps))
        quit_requested = display.key(cv2.waitKey(1))
        now = perf_counter()
        if settings.benchmark_seconds:
            durations.append(obs.inference_ms)
            if rate.times and now > rate.times[-1]:
                speeds.append(1 / (now - rate.times[-1]))
        rate.complete(now)
        frame_id += 1
        if quit_requested or cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) == 0:
            break
    if settings.benchmark_seconds:
        print(json.dumps(dict(frames=frame_id, elapsed_seconds=perf_counter() - start,
                              sample_limit=durations.maxlen, resolution=actual,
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
