# Body kinematics · v0.5.0 development

The optional body path estimates projected motion for one consenting participant. The maintainer reported 41/41 cumulative live acceptance checks passed. Keep other people out of view. No identity, intent, emotion or clinical interpretation follows from these measurements.

## Windows setup

From the repository root with the existing virtual environment and face model installed, run

```powershell
.\.venv\Scripts\python.exe scripts\download_pose.py
.\.venv\Scripts\python.exe -m jane --body --body-diagnostics
```

Only type YES with current participant consent. Omit --body or use --no-body for facial operation alone. A missing or failed pose model logs a warning and leaves the facial path running. Restart after correcting the asset. No automatic downloads or new dependencies.

Google [Pose Landmarker Lite](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task), float16 revision 1, SHA-256
`59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a`.
The installer verifies the bundle and digest. --body-model accepts a trusted local alternative. MediaPipe code carries Apache 2.0 notices. Separate redistribution rights for these weights remain unverified. Keep the bundle outside Git and review [Google's model information](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker) before redistribution.

## Stabilization update

See the [Full HD interface](V0.5_FULL_HD_INTERFACE.md) and [preview profiling](V0.5_PERFORMANCE_STABILIZATION.md). Both models now share one capture-sized RGB image. After rejection each hip needs two consecutive eligible observations to recover. Press 8 for the reason, including score or framing failures. The earlier inference-only measurements below predate shared conversion. The separate window displays timestamped snapshots and the main header updates freshness every frame.

## Timing and validity

One synchronous capture feeds one face invocation and at most one CPU VIDEO pose invocation. --body-hz defaults to 12 (5–30). The monotonic scheduler skips intermediate frames and drops backlog. Each result stores source ID, capture and completion seconds, immutable joint tuples, quality and status. Age runs from capture. Fresh means measured this frame, cached means reused for display, stale means older than --body-stale-ms (250), unavailable means no usable result. Duplicate and backwards results cannot advance state. Gaps reset derivatives and event arming. Hidden panels do not disable inference.

Of 33 landmarks the engine selects nose 0, anatomical left/right shoulders 11/12, elbows 13/14, wrists 15/16 and hips 23/24. Each point needs finite in-frame coordinates and both visibility and presence at least 0.5 (adjust --body-visibility-threshold and --body-presence-threshold). Segments under two pixels cannot define angles. Missing features disappear. A wrist loss preserves upper-arm elevation. Hidden hips preserve elbow and shoulder tilt. Quality mode shows joint scores and exclusions.

Face and body calibration and histories remain separate. When a face is visible, the skeleton requires the source pose nose inside the same frame's face bounds. This weak spatial check cannot establish identity. Cached overlays can lag movement. Avoid multiple people.

## Reading the measurements

Mirroring changes drawing only. Raw pixels increase right and down in the original camera image. Normalized offsets use right and up, divided by projected shoulder width. All angles are projected degrees. Depth, perspective and foreshortening can change apparent motion. No metric distance or anatomical 3D joint angle is claimed.

- Shoulder and hip centers average endpoints. Line tilt runs from anatomical right to left, positive down clockwise. Lift measures shoulder height above the same-side hip in shoulder widths.
- The hip-to-shoulder midpoint vector gives torso x/y and lean from upright toward image right. Alignment subtracts hip tilt from shoulder tilt.
- Arm raise measures departure from hanging down. Forearm direction runs counterclockwise from image right. Elbow angle is the included angle between rays to shoulder and wrist (straight is 180). Wrist x/y use the same-side shoulder origin.
- Differences subtract right from left for lift, raise and elbow angle. Neutral deltas subtract the corresponding personal reference after smoothing. Angular differences wrap across 180 degrees.

## Controls and calibration

See the [complete keyboard table](../README.md#keyboard-controls). Press 6 while seated comfortably and stay still for five seconds. Include hips for torso and lift. Each scalar independently needs 15 unique observations spanning 3.5 seconds. The median becomes neutral if median absolute deviation is at most 15 pixels, 7 degrees or 0.07 shoulder widths as applicable. Failed features retain previous references. Restart calibration after changing framing. Use 8 for excluded joints and 0 for per-feature sample counts, deltas, signed velocity per second and event counts. Resize the separate panel for long lists.

Smoothing uses a 120 ms exponential time constant and capture intervals. Regional magnitude is the largest absolute calibrated displacement divided by its event threshold, excluding pixel coordinates, hip and difference channels. The graph shows up to ten seconds (360 samples), clipped at twice threshold. Colors label each region.

Each eligible feature arms near neutral. Entry requires sustained displacement above the larger of four calibration deviations and the configured threshold (--body-event-degrees 20 or --body-event-distance 0.2). Default dwell is 0.15 seconds (--body-event-seconds). Exit occurs at 55 percent. Counts represent feature excursions and can overlap. The last 100 completed records retain start, end, absolute peak and termination reason in memory. Reacquisition requires neutral before another event. No recording or persistent calibration.

## Camera-free evidence

MediaPipe 1.2.3 on Windows CPU. Reproduce with Google's public [portrait.jpg](https://storage.googleapis.com/mediapipe-assets/portrait.jpg) saved outside the repository. The script checks SHA-256 before decoding.

```powershell
.\.venv\Scripts\python.exe -m scripts.benchmark_body "$env:TEMP\jane_public_face_05.jpg" --scheduled
```

One repeated letterboxed 1280×720 still, paced at 30 input frames/s, 20 warmups then 130 measured frames. Face detected on 130. Pose produced 52 fresh and 78 cached observations, zero stale or unavailable. Rolling pose rate was 11.96 Hz.

| Milliseconds | Mean | Median | p95 |
|---|---:|---:|---:|
| Face inference | 8.362 | 8.217 | 9.470 |
| Pose including conversion | 13.071 | 12.925 | 14.558 |
| Body dispatch, association and geometry excluding inference | 0.332 | 0.321 | 0.450 |
| Projected geometry alone, timed separately | 0.01247 | 0.01185 | 0.01537 |
| Combined frame work | 15.450 | 10.562 | 25.120 |
| Observation age at update | 42.078 | 42.864 | 76.848 |
| Scheduler per call, batches of 100 | 0.000256 | 0.000237 | 0.000385 |

A separate full [pose.jpg](https://storage.googleapis.com/mediapipe-assets/pose.jpg) run forced both models every frame and returned body geometry but zero facial detections. Its face timing cannot represent positive tracking. The portrait results support retaining synchronous 12 Hz provisionally. These measurements exclude camera, facial analytics, drawing and display. They establish neither live throughput nor accuracy.

## Live acceptance procedure

- Confirm consent, optional startup, missing-model fallback and face-only operation.
- Check anatomical sides, skeleton alignment, mirror invariance and all panel toggles.
- Calibrate seated, then repeat with hidden hips and verify retained references after a failed attempt.
- Tilt and lift each shoulder, lean both ways and check neutral return and alignment.
- Flex each elbow, raise each arm and move wrists independently. Check signs, asymmetry and graph response.
- Hide individual wrists, elbows and hips. Inspect quality and unaffected features.
- Verify hysteresis, count reset, stale suppression and recovery without spikes.
- Check ocular blinks, spatial orientation, all facial regions and the outstanding stabilized v0.4 Mouth Aspect Ratio response.
- With consent compare 30-second runs using --benchmark-seconds 30 with and without --body. Record resolution, rates, latency, age and responsiveness.
- Quit with Q/Esc and confirm camera release. Record actual outcomes before release.
