import json
import platform
import sys
from time import perf_counter_ns
from .spatial.engine import SpatialEngine
from .facial.engine import FacialEngine
from .ocular import OcularEngine
from collections import deque
from dataclasses import asdict, replace
from importlib.metadata import version
from time import perf_counter, sleep

import cv2

from .camera import camera, valid_frame
from .config import parse
from .face import landmarker, observe, topology, make_image
from .dashboard import Dashboard
from .profile import Profile,current,timed,record,peak_memory_bytes
from collections import Counter
from time import process_time
from .overlay import Display, TITLE, render
from .telemetry import LoopRate, Timestamp, stats


from .body.detector import detector
from .body.runtime import Runtime
from .body import overlay as body_overlay


def preview(cap, engine, settings):
    token = current.set(Profile() if settings.benchmark_seconds else None)
    try:
        with detector(settings) as model:
            return run_preview(cap, engine, settings, Runtime(settings, model) if settings.body else None)
    finally:
        current.reset(token)


def run_preview(cap, engine, settings, body):
    panel_open = False
    dashboard = None
    next_panel = 0
    previous_state = None
    states = Counter()
    first_capture = last_capture = None
    cpu_start = process_time()
    if body:
        body.panel = settings.body_window
    edges = tuple(dict.fromkeys(tuple(sorted(edge)) for edge in topology()))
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
    if settings.reduced_rendering:
        display.mesh = display.graph = display.pose_graph = display.facial_graph = False
        if body:
            body.graph = body.quality = False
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
        iteration = perf_counter_ns()
        ok, frame = timed("capture_read_wait_and_copy",cap.read)
        if not valid_frame(ok, frame):
            if frame_id == 0 and failures == 2 and (settings.width,settings.height)==(1920,1080):
                print("No usable Full HD frames. Retrying 1280x720.",file=sys.stderr)
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)
            if body:
                body.body.interrupt()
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
        capture = processing_start / 1e9
        if first_capture is None:
            first_capture = capture
        last_capture = capture
        stamp = clock.next()
        shared = timed("conversion_and_image_copy",make_image,frame)
        obs = observe(engine, frame, frame_id, stamp, shared)
        if body:
            body.update(frame, frame_id, capture, stamp, obs.landmarks, shared)
        size = (obs.frame_width, obs.frame_height)
        if actual != size and size != (settings.width,settings.height):
            print(f"Requested {settings.width}x{settings.height}, camera supplied {size}. Using actual dimensions.",file=sys.stderr)
        if spatial and size != actual and settings.intrinsics:
            if size != (settings.width,settings.height):
                print("Capture differs from calibrated dimensions. Using approximate FOV intrinsics.",file=sys.stderr)
                spatial = SpatialEngine(replace(settings,intrinsics=None,distortion=(0.,)*5))
            elif actual is not None:
                spatial = SpatialEngine(settings)
        actual = size
        if dashboard is None:
            dashboard = Dashboard(settings.display_width or size[0],settings.display_height or size[1])
        pose = None
        if spatial:
            spatial_start = perf_counter_ns()
            pose = timed('spatial',spatial.update,obs)
            if settings.benchmark_seconds:
                spatial_times.append((perf_counter_ns()-spatial_start)/1e6)
                if pose:
                    accepted += 1
                    errors.append(pose.pose.rmse)
        reading = None
        if ocular:
            ocular_start = perf_counter_ns()
            dim = frame[::32, ::32].mean() < 18
            reading = timed('ocular',ocular.update,obs, dim, bool(pose and pose.iris_limited))
            if settings.benchmark_seconds:
                ocular_times.append((perf_counter_ns()-ocular_start)/1e6)
                valid += reading.combined_ear is not None
        face = None
        if facial:
            facial_start = perf_counter_ns()
            face = timed('facial',facial.update,obs,pose)
            if settings.benchmark_seconds:
                facial_times.append((perf_counter_ns()-facial_start)/1e6)
                for name,region in face.regions.items():
                    facial_valid[name] += region.raw is not None
        render_start = perf_counter_ns()
        image = timed("annotations",render,frame,obs,edges,display,rate.fps,reading,pose,facial is not None,True)
        body_text = "Body off"
        if body:
            instant = perf_counter()
            state = body.body.state(instant, frame_id)
            states[state] += 1
            age = f"{1000*(instant-body.body.last.capture):.0f} ms" if body.body.last else "--"
            latency = f'{body.times[-1]:.1f}' if body.times else '--'
            body_text = f"Body {state}   {latency} ms   {body.hz:.1f} Hz   age {age}   {body_overlay.torso(body,state)}"
            if not obs.landmarks or body.associated:
                timed('skeleton',body_overlay.skeleton,image,body,state,display.mirror)
            if panel_open and cv2.getWindowProperty(body_overlay.TITLE,cv2.WND_PROP_VISIBLE)<1:
                body.panel = panel_open = False
            if body.panel and not display.clean:
                if not panel_open:
                    cv2.namedWindow(body_overlay.TITLE, cv2.WINDOW_NORMAL)
                    cv2.resizeWindow(body_overlay.TITLE, 860, 720)
                validity = (state in ("fresh","cached"),state=="stale",tuple(body.body.raw),body.associated)
                if not panel_open or instant>=next_panel or validity!=previous_state:
                    tile = timed("body_panel",body_overlay.panel,body,state,instant)
                    timed("body_imshow",cv2.imshow,body_overlay.TITLE,tile)
                    previous_state = validity
                    next_panel = instant+.1
            elif panel_open:
                cv2.destroyWindow(body_overlay.TITLE)
            panel_open = body.panel and not display.clean
        clock_now = perf_counter_ns()/1e9
        image = timed("dashboard",dashboard.compose,image,obs,rate.fps,display,clock_now,
                      clock_now-session_start/1e9,(ocular,reading,spatial,pose,facial,face),body_text,body)
        record("render_including_body_window",render_start)
        timed("main_imshow",cv2.imshow,TITLE,image)
        key = timed("waitKey",cv2.waitKey,1)
        if key in (9,32) or (key >= 0 and chr(key & 255).isalnum()):
            dashboard.next = next_panel = 0
        quit_requested = display.key(key)
        if body:
            body.key(chr(key & 255), perf_counter())
            if key == ord('7') and body.graph:
                display.graph_page = 3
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
        record('iteration',iteration)
        record('after_capture_including_gui',processing_start)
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
        elapsed = max(1e-9,perf_counter_ns()/1e9-start)
        print(json.dumps(dict(stage_ms=current.get().report(), freshness=dict(states),
                              stale_fraction=states["stale"]/max(1,frame_id),
                              process_cpu_percent_one_core=100*(process_time()-cpu_start)/elapsed,
                              body_calls_hz=len(body.times)/elapsed if body else None,
                              frames=frame_id, mean_loop_fps=mean_loop_fps, elapsed_seconds=perf_counter() - start,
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
                              peak_working_set_bytes=peak_memory_bytes(),
                              valid_capture_hz=((frame_id-1)/(last_capture-first_capture)
                                  if frame_id>1 and last_capture>first_capture else None),
                              face_hz=frame_id/elapsed,
                              body_ms=stats(body.times) if body else None,
                              body_age_ms=stats(body.ages) if body else None,
                              body_hz=body.hz if body else None,
                              body_skipped=body.scheduler.skipped if body else None,
                              settings=asdict(settings) | {"model": settings.model.name, "body_model": settings.body_model.name},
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
        if sys.platform == "win32":
            # Request native pixels before HighGUI creates its first window.
            # Windows keeps any DPI policy already set by the host process.
            import ctypes
            user32 = ctypes.windll.user32
            if hasattr(user32, "SetProcessDpiAwarenessContext"):
                user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
            else:
                user32.SetProcessDPIAware()
        with landmarker(settings) as engine, camera(settings) as cap:
            try:
                cv2.namedWindow(TITLE,cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
                cv2.resizeWindow(TITLE,min(1280,settings.display_width),min(720,settings.display_height))
                if settings.fullscreen:
                    cv2.setWindowProperty(TITLE,cv2.WND_PROP_FULLSCREEN,cv2.WINDOW_FULLSCREEN)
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
