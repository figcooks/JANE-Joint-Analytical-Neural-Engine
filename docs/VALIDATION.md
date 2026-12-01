# JANE v0.1 validation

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

## Pending manual checks

- Verify the consent prompt and decline behavior on hardware, and the visible camera-active indicator.
- Verify alignment during movement and after toggling F. Exercise M, L, B and H independently and confirm the camera-active indicator remains visible with the detailed HUD hidden.
- Leave and re-enter the frame and confirm that geometry clears and returns.
- Verify camera release after Q, Esc, window close and Ctrl+C in separate sessions.
- Run the 30-second benchmark using the README command and review aggregate metrics, sample count and delivered resolution against the 720p performance target.
