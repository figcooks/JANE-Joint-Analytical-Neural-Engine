# JANE validation

## v0.5 stabilization

The original 143 tests passed before stabilization. The updated camera-free suite passed 157/157 in 4.03 seconds. Dependency consistency, compilation, CLI help and tracked diff whitespace checks passed. Synthetic canvas tests cover 1280×720, 1600×900, 1920×1080 and a 4:3 output. These tests do not exercise physical Windows display scaling.

The maintainer reported **41/41 cumulative live acceptance checks passed** across the original 25 checks and the 16 stabilization checks below. Explicit final confirmations include body tracking loss and recovery, missing pose model fallback, and sustained hardware performance. The cumulative result does not provide individual logs for each check, including the stabilized Mouth Aspect Ratio check. The historical v0.4 targeted record remains as originally reported.

| Live 30-second configuration | Frames | Elapsed seconds | Aggregate FPS |
|---|---:|---:|---:|
| Facial-only | 818 | 30.00688 | 27.26 |
| Full dashboard with body tracking | 679 | 30.01494 | 22.62 |
| Reduced rendering with body tracking | 873 | 30.02597 | 29.07 |

Both body configurations passed the **20 FPS minimum** at 1280 × 720 capture with a 1920 × 1080 interface. Each made 356 pose calls, about 11.86 Hz, with zero reported stale observations. See the [performance report](V0.5_PERFORMANCE_STABILIZATION.md) for latency, memory and measurement windows.

The final camera-free audit passed **158/158** tests in 3.83 seconds. The previous 157-test stabilization suite and the additional typography test are included.

### Original 25 checks

1. Pose and skeleton alignment
2. Independent body calibration
3. Partial calibration
4. Shoulder tilt
5. Individual shoulder elevation
6. Bilateral asymmetry
7. Torso lean
8. Shoulder and hip alignment
9. Left elbow
10. Right elbow
11. Arm elevation
12. Wrist displacement
13. Missing hips
14. Occluded elbows and wrists
15. Velocity
16. Events and hysteresis
17. Tracking loss and recovery
18. Mirror consistency
19. Graphs
20. HUD readability
21. Ocular regression
22. Spatial regression
23. Facial regression including MAR
24. Sustained performance
25. Graceful release

### Additional 16 checks

1. Full HD dashboard at 720p, 900p and 1080p output, maximized and fullscreen
2. Correct 720p aspect in Full HD
3. Facial alignment after resize
4. Skeleton alignment after resize
5. Anatomical and numerical mirror consistency
6. Native 1080p negotiation or documented fallback
7. Cube clear of face
8. Panels clear of body
9. All critical measurements accessible
10. Combined mean at least 20 FPS on supported default
11. Understandable torso rejection and recovery
12. Active versus completed events during stillness, rotation and depth changes
13. Missing pose asset fallback
14. Both windows, camera and models release
15. Outstanding stabilized Mouth Aspect Ratio response
16. Ambiguous association suppresses combined presentation

## v0.5 development

Windows camera-free run on the feature branch based on 8abefc1 passed 143/143 tests in 3.80 seconds (120 baseline, five scheduler checks and 18 further checks). Dependency consistency, compilation and CLI help passed. The scheduled portrait fixture produced 52 fresh and 78 cached observations. Hardware acceptance remains open.

Synthetic checks cover projected geometry, partial visibility, calibration, timing, event recovery and fake-resource shutdown. See the [body guide](BODY_KINEMATICS.md) for the original fixture results and the stabilization section above for the final v0.5 live results.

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

## v0.3.0 spatial engine

All 84 automated tests passed on the Windows development machine, including all 44 earlier tests. CLI help, dependency consistency and compilation succeeded. A synthetic preview exercised spatial, ocular and face rendering through one Face Landmarker call. Tests cover both solvers, signed and compound rotations, camera calibration inputs, singularities and wrapping, inlier rejection, invalid depth, motion, loss/recovery, neutral calibration, six movement directions, rapid rotation, projection mirroring and iris gating.

A spatial-only benchmark processed 1,200 valid 1280x720 synthetic projections at simulated 33 ms intervals, cycling 120 poses with seeded 0.35-pixel coordinate noise and one displaced landmark every tenth frame. Update latency in one measured run was 0.501 ms mean, 0.464 ms median and 0.616 ms p95. Raw rotation error was 0.090 degrees mean and 0.106 degrees p95. Inlier reprojection RMSE was 0.346 px mean and 0.358 px p95. Input generation, inference, rendering and camera acquisition are outside this timing. The ground truth and solver share a face model. Quantitative live head-angle accuracy and end-to-end FPS remain unreported. The participant-run acceptance results follow below.

## v0.3 calibration stabilization

The reported live sessions returned 11/13 inliers and 0.93 to 1.81 px inlier RMSE. The earlier calibration collected only frames marked VALID, so each frame with an excluded correspondence was skipped even when its inlier fit was stable. The revised calibration evaluates inlier count, distribution, and pixel and span-relative residual limits before applying the existing temporal checks. A synthetic sequence with two persistently excluded landmarks and low nonzero RMSE calibrated successfully while every pose still reported DEGRADED. The IDs in that synthetic test were deliberately selected. Live outlier IDs require a fresh diagnostic run.

All 93 tests passed, including 84 existing tests and nine stabilization cases. The new cases exercise the 11/13 sequence, geometry and residual guards, short and interrupted attempts, unstable rotation, cube and graph behavior, and stationary jitter followed by rapid rotation. Dependency consistency, compilation and CLI help passed.

The repeated 1,200-frame synthetic benchmark measured 0.766 ms mean, 0.676 ms median and 1.079 ms p95 for the spatial update. Mean and p95 raw orientation error were 0.090 and 0.106 degrees. Inlier RMSE was 0.346 px mean and 0.358 px p95. The timed update excludes capture, inference and rendering. The live retest is recorded below.


## v0.3.0 live acceptance

On 2 December 2026, the maintainer reported **18/18 checks passed** on the local Windows development machine.

| Check | Result |
|---|---|
| Neutral spatial calibration succeeds | PASS |
| Calibration progress and sample counts render correctly | PASS |
| Calibration failure reasons are informative | PASS |
| P toggles inlier and outlier diagnostics | PASS |
| Neutral-relative angles approach zero | PASS |
| Yaw direction is correct | PASS |
| Pitch direction is correct | PASS |
| Roll direction is correct | PASS |
| Orientation cube clearly represents rotation | PASS |
| Projected 3D axes follow head movement | PASS |
| Spatial graph displays small rotations | PASS |
| Angular velocity responds to movement | PASS |
| Relative translation responds to movement | PASS |
| Mirroring preserves numerical conventions | PASS |
| Tracking loss and recovery work correctly | PASS |
| Ocular calibration and blink detection remain functional | PASS |
| 30-second hardware benchmark passes | PASS |
| Camera releases correctly after exiting | PASS |

The maintainer reported the hardware benchmark outcome without aggregate measurements. No saved aggregate output was found in the workspace. The synthetic timings above describe the camera-free spatial computation.

The full automated regression suite was rerun and all 93 tests passed in 3.71 seconds.

## v0.4.0 facial kinematics

The pre-change v0.3 baseline passed 93 tests. The integrated v0.4 suite passed 116 tests, including 23 new cases. Tests cover normalized geometry under translation, scale, resolution and roll, region loss and partial calibration, noisy samples and stable DEGRADED pose, timestamps and events, contour indices, blendshape mapping, preview integration and camera-free rendering.

The synthetic geometry benchmark timed 1,200 facial updates after 30 warm-up iterations. It used calibrated regional profiles, 0.35-pixel seeded noise, changing brow and lip positions and varying roll. All four regions returned geometry on every timed update. Mean latency was 0.298 ms, median 0.264 ms and p95 0.485 ms.

A second camera-free benchmark used the CPU Face Landmarker with MediaPipe's public static test portrait in memory, resized and padded to 1280x720. Each configuration warmed up for 30 frames and timed 120. Capture, output drawing and window updates were excluded.

| Configuration | Inference mean / median / p95 (ms) | Facial mean / median / p95 (ms) | Total mean / median / p95 (ms) |
|---|---|---|---|
| A. Ocular and spatial | 8.840 / 8.756 / 10.026 | unavailable | 12.254 / 12.173 / 13.722 |
| B. Facial geometry | 10.399 / 9.812 / 13.226 | 0.294 / 0.260 / 0.467 | 15.009 / 14.173 / 20.317 |
| C. Geometry and blendshapes | 10.393 / 9.596 / 15.420 | 0.309 / 0.262 / 0.574 | 14.894 / 13.681 / 23.331 |

Ocular and spatial updates averaged 0.385 / 0.901 ms in A, 0.438 / 1.122 ms in B, and 0.443 / 1.115 ms in C. Both facial modes returned all four regions on all 120 measured frames. The C run confirmed named jawOpen output. Relative to B, C changed mean inference by -0.006 ms and p95 by +2.194 ms in this single sequential run. Test order and runtime variability limit attribution of the difference to blendshapes. No live FPS or hardware accuracy measurements were taken. [Manual acceptance procedure](FACIAL_KINEMATICS.md#validation)

The facial history graph layout was corrected after a maintainer screenshot showed the telemetry band clipped at the bottom of the window. The full suite subsequently passed 118 tests. The added regressions verify that the 720p output retains its original window footprint and renders the graph when toggled, with and without the facial HUD. The corrected layout was verified with rendered synthetic frames. The subsequent initial live acceptance report included passing graph visibility and HUD readability checks.

## v0.4.0 live acceptance and follow-up

The maintainer reported **18 passes, three failures and two unverified checks out of 23**. The sustained performance check passed. Aggregate live benchmark measurements were not supplied.

| Outcome | Checks |
|---|---|
| Pass (18) | Facial calibration, calibration diagnostics, calibration independence, bilateral eyebrow movement, individual eyebrow movement, Mouth Aspect Ratio, mouth width, translation invariance, pose-aware validity, tracking recovery, mirroring consistency, temporal graphs, blendshape fallback, HUD readability, ocular regression, spatial regression, sustained performance, graceful shutdown |
| Fail (3) | Lip geometry, mouth corners, jaw opening |
| Not verified (2) | Lateral jaw movement, facial asymmetry |

Follow-up changes expose lip thickness, corner displacement and jaw opening directly in the compact HUD. Inner-lip geometry and corner measurements can survive independent failures, and a missing jaw contour point can be tolerated when the chin and both sides still have valid support. These code paths were verified with synthetic data. The full suite passed 120 tests. At this stage, three failed checks and two unverified checks remained. The stabilization retest below records their outcome.

## v0.4.0 stabilization retest

The maintainer reported the following five live passes after stabilization.

| Test | Result |
|---|---|
| 08. Lip geometry | PASS |
| 09. Mouth corners | PASS |
| 10. Jaw opening | PASS |
| 11. Lateral jaw movement | PASS |
| 12. Facial asymmetry | PASS |

The 18 initial passes and five retest passes account for **23/23 combined live acceptance checks**. Full live regression on the stabilized build remains unconfirmed. The complete automated suite independently passed **120/120 in 5.36 seconds**. The prior sustained hardware performance check remains a reported pass with no aggregate figures supplied.

## v0.4.0 final targeted live regression

The maintainer reported seven passes and one pending check on the stabilized build.

| Check | Result |
|---|---|
| All four facial regions calibrate successfully | PASS |
| Mouth Aspect Ratio continues to respond correctly | PENDING |
| Pose-aware regional validity works correctly | PASS |
| Tracking loss and recovery produce no artificial events | PASS |
| Facial, ocular and spatial HUDs remain readable | PASS |
| Ocular calibration and blink detection remain functional | PASS |
| Spatial calibration and head pose remain functional | PASS |
| Camera resources release correctly | PASS |

Mouth Aspect Ratio passed in the initial live acceptance run. Its post-fix live response remains the outstanding check in this targeted regression.

The release audit independently reran the automated suite and passed **120/120 in 3.85 seconds**. Dependency consistency, compilation and CLI help also passed. The latest supplied targeted live result is 7/8, with Mouth Aspect Ratio pending. [Release-readiness audit](V0.4_RELEASE_READINESS.md)
