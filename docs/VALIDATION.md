# JANE validation

Local Windows x64 build 26300, Python 3.13.2. The 3.11 interpreter was unavailable. The isolated environment uses MediaPipe 1.2.3, opencv-contrib-python 5.1.0.95, NumPy 2.5.5 and pytest 9.2.0. OpenCV reported the WIN32 UI backend and was the only installed cv2 provider.

## Executed checks

- `python -m pytest -q` passed all 19 tests using synthetic images, fake devices and in-memory resources. Coverage includes consent and EOF, model absence, invalid camera settings, failed capture and inference cleanup, no-face transitions, projection, mirror alignment, controls, timestamps, benchmark aggregation and atomic model setup.
- `python -m pip check` reported no broken requirements.
- `python -m compileall -q jane scripts tests` and `python -m jane --help` completed successfully.
- The official version 1 bundle loaded on CPU and processed a black 256-by-256 RGB-equivalent frame in VIDEO mode. The result contained zero landmarks. The installed Tasks topology exposed 2,556 edge entries. No physical camera or preview window was opened.

## Maintainer-reported live Windows session

The maintainer launched JANE on a Windows laptop and visually confirmed that the facial mesh rendered and aligned with the face. The XNNPACK CPU delegate initialized successfully. MediaPipe emitted non-fatal startup warnings and the preview worked.

| Snapshot reading | Observed value |
|---|---|
| Delivered frame size | 1280x720 |
| Displayed loop FPS | 28.7 |
| Displayed inference latency | 10.4 ms |
| Returned landmarks | 478 |

These values describe one moment in one session. A sustained run is still needed to report mean, median and p95 performance.

## Historical v0.1 manual checklist

- Verify the consent prompt and decline behavior on hardware, and the visible camera-active indicator.
- Verify alignment during movement and after toggling F. Exercise M, L, B and H independently and confirm the camera-active indicator remains visible with the detailed HUD hidden.
- Leave and re-enter the frame and confirm that geometry clears and returns.
- Verify camera release after Q, Esc, window close and Ctrl+C in separate sessions.
- Run the 30-second benchmark using the README command and review aggregate metrics, sample count and delivered resolution against the 720p performance target.

## v0.2 automated and synthetic validation

All 44 tests passed in the existing Windows Python 3.13.2 environment, including the original 19. Dependency consistency, compilation and CLI help passed. Installed Tasks eye and iris topology matched the constants. A synthetic preview test verified one model call per frame.

A camera-free geometry benchmark fed 1,800 synthetic 1280x720 landmark observations at simulated 33 ms intervals, with three closed samples every 90 frames. The ocular update returned 1,800 valid paired EAR readings and counted all 20 scripted blinks. Measured update time was 0.139 ms mean, 0.138 ms median and 0.173 ms p95. These timings exclude acquisition, inference, rendering and display.

## v0.2.0 Windows release acceptance

The maintainer reported **10/10 passed** on the local Windows development machine. Each result below records the scope of the corresponding manual test.

| Test | Result |
|---|---|
| Individual ocular calibration and calibrated eye openness | PASS |
| Ten consecutive bilateral blinks with the corresponding count | PASS |
| Five independent anatomical left-eye closures | PASS |
| Five independent anatomical right-eye closures | PASS |
| Two-second prolonged bilateral eye closure | PASS |
| Relative iris movement left, right, up and down | PASS |
| Tracking loss and reacquisition without false blinks | PASS |
| Anatomical left/right consistency under mirrored preview | PASS |
| Sustained 30-second performance benchmark | PASS |
| Graceful shutdown and webcam resource release | PASS |

**Benchmark evidence.** The benchmark writes aggregate JSON to the terminal. No saved sustained-run statistics were located during release preparation. The manual pass is recorded above; mean FPS, latency percentiles, valid-frame counts and invalid rate remain unavailable for that run.

**Previously observed screenshot.** The HUD showed 1280x720, 30.0 processing FPS, 9.2 ms inference latency, 478 landmarks, left EAR 0.34 and right EAR 0.33. These figures describe a single instant. The earlier synthetic benchmark above measures ocular computation only.

**Release regression.** On the v0.2 implementation branch, all 44 automated tests passed in 2.35 seconds, including the original 19 v0.1 tests. Package consistency, compilation and CLI help passed. Release preparation used no webcam. The manual report confirms shutdown and release generally; it does not enumerate individual exit paths.

**Rolling BPM review.** The detector counts ordinary bilateral blink completions in the trailing window, drops a completion exactly one window old, and divides by the configured full window in minutes. With the default 60 seconds, three completed blinks in the first 15 seconds display 3 BPM. The elapsed-time extrapolation would be 12 per minute. The HUD uses the former definition during startup and after a reset. Missing tracking supplies no inferred events. This matches the documented behavior.
