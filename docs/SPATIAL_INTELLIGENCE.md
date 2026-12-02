# JANE v0.3.0 spatial measurements

The spatial engine fits a rigid canonical face to the unmirrored image coordinates already returned by Face Landmarker. The same observation supplies the mesh, pose and ocular engine. Pose fitting, calibration and display run locally. Press N while facing the camera naturally to set a personal neutral pose. C still calibrates the eyes independently.

## Camera and reference geometry

For canonical model point P, the camera vector is R P + t. Perspective division, lens distortion and the intrinsic matrix K map it to pixels. K has focal lengths fx and fy on its first two diagonal entries, principal point cx and cy in the third column, and bottom row [0,0,1]. By default fx = fy = width / (2 tan(horizontal FOV / 2)), the principal point is ((width−1)/2,(height−1)/2), and lens distortion is zero. These are approximations. Supply calibrated intrinsics and OpenCV distortion coefficients for the **delivered** resolution, crop and zoom. Numeric observations use x × width and y × height from the incoming landmarks.

The fixed reference points are a subset of the official MediaPipe canonical face OBJ, release v0.10.21. Zero-based vertex order corresponds to the first 468 face landmarks; iris vertices are unnecessary. The subset includes the nose tip, ridge and forehead (1, 4, 6, 168, 10), four eye corners (33, 133, 362, 263) and bilateral outer face points (127, 356, 234, 454). Their lateral and depth spread constrains pose while avoiding the moving lips, jaw and eyelids. Outer-face points can become unreliable in profile. The original Google MediaPipe asset is Apache-2.0 licensed. The subset preserves the original coordinates and includes the upstream license. [Versioned canonical model](https://github.com/google-ai-edge/mediapipe/blob/v0.10.21/mediapipe/modules/face_geometry/data/canonical_face_model.obj) · [Bundled license](../models/MEDIAPIPE_LICENSE.txt)

## Pose estimation and validity

RANSAC with EPnP initializes each observation independently. Levenberg–Marquardt then refines the accepted inliers. Independent initialization avoids carrying an incorrect pose through tracking loss. An iterative least-squares alternative uses all correspondences and the same refinement and validity checks. The installed MediaPipe Tasks API also exposes optional facial transformation matrices. JANE leaves that output disabled and consistently uses the OpenCV model-to-camera transform. [OpenCV PnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html) · [MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker)

Reprojection RMSE is the square root of the mean squared Euclidean pixel residual on fitted points. The HUD reports the inlier count alongside the number of usable correspondences. RANSAC requires at least 65% inliers and the configured minimum count. Missing or degenerate geometry, solver failure, nonfinite results, nonpositive model depth, excess RMSE, or an inter-frame rotation jump over 60° makes pose unavailable. A fit above half the RMSE limit or with rejected outliers is degraded. RMSE measures consistency with a generic model; real head geometry, lens errors and motion can bias an apparently good fit.

## Frames, signs and motion

OpenCV camera coordinates point right, down and away from the camera. Translate the canonical model origin to vertex 1 and multiply its axes by (1,−1,−1), a proper rotation. A frontal face then has identity orientation and its forward direction is −Z. Display axes are red +X, green +Y and blue +Z. D adds a white forward arrow when axes are visible. Mirroring flips the completed geometry in image space.

Decompose R = Rz(roll) Ry(yaw) Rx(pitch), with column vectors and right-handed rotations. For a frontal participant, positive yaw turns toward the participant's right (unmirrored image left), positive pitch looks down, and positive roll tilts the top of the head toward the participant's left. Outputs are degrees. At yaw ±90° the decomposition fixes roll to zero; individual Euler components become ambiguous there.

- Rotational smoothing steps along the shortest rotation using Rodrigues log/exp: exp(alpha log(Rcurrent Rpreviousᵀ)) Rprevious, with the previous filtered rotation.
- Calibration uses a separate fit check over five seconds. A candidate needs at least eight inliers and at least 80% of available correspondences, with support beyond one model unit on both sides of the centerline. The smaller centered image-coordinate singular value must be at least 12% of the larger one to screen out near-collinear support. Inlier RMSE must be at most half the configured fit limit (2.5 px by default) and at most 2% of the horizontal inlier span. The span limit scales the allowable residual with the size of the face in the frame. A fit marked DEGRADED because RANSAC excluded points can still meet these checks. It projects the rotation sum onto SO(3) with an SVD and determinant correction, discards samples more than 4° from the center or farther than 3% of median depth from the median translation, then recomputes the reference. At least eight retained samples, 80% retention and 70% temporal coverage are required.
- Neutral-relative orientation is Rfiltered Rneutralᵀ in camera axes. Relative translation is tcurrent − tneutral. Its components and the one-second trajectory use generic model units. Individual face size, camera movement and focal-length errors affect scale.
- Velocity is the rotation log of consecutive filtered orientations divided by elapsed seconds, in camera-axis degrees/s. Acceleration differences those velocity vectors at interval midpoints in degrees/s². A one-second history supplies peak speed and accumulated angular travel. Unavailable measurements and gaps interrupt derivatives and unfinished events.
- Directional movement uses calibrated relative angles, entry/exit hysteresis, minimum elapsed duration and per-direction debouncing. Rapid rotation uses angular speed with a 70% exit level. Completed movements retain their start, end and peak in a bounded session buffer. Tracking transitions and return to neutral are instantaneous markers.
- Absolute yaw beyond 35° or pitch beyond 30° suppresses iris displacement and its derivatives. Raw EAR, calibration and valid blink detection continue. This heuristic addresses foreshortening and requires live validation. Relative iris movement remains an image-geometry measurement.

## Settings and display

| CLI option | Default | Meaning |
|---|---:|---|
| --spatial / --no-spatial | on | Pose analysis and HUD |
| --pose-method | ransac | ransac or iterative |
| --fov | 60 | Horizontal field of view, degrees |
| --intrinsics | estimated | FX FY CX CY, pixels at actual resolution |
| --distortion | zero | OpenCV coefficient vector of length 4, 5, 8, 12 or 14 |
| --rotation-alpha | 0.6 | New rotation weight in (0,1] |
| --neutral-seconds | 5 | Calibration interval |
| --max-reprojection / --min-points | 5 / 8 | Pixel limit and correspondence minimum |
| --move-entry / --move-exit | 15 / 10 | Relative-angle thresholds, degrees |
| --move-ms / --rapid-speed | 150 / 90 | Entry hold in milliseconds and rapid threshold in degrees/s |
| --pose-gap-ms / --pose-graph-seconds | 180 / 12 | Maximum continuous sample gap and graph span |
| --axes / --no-axes, --widget / --no-widget | on | Initial axes and cube visibility |

S toggles spatial telemetry, A axes, D the forward arrow, W the orientation cube, T the graph, U raw/smoothed absolute HUD angles, N neutral calibration and X movement statistics. X keeps the neutral reference. The graph shows filtered absolute angles until calibration, then neutral-relative angles. Graph lines break at missing samples and wrapped discontinuities. Colored lines are labeled yaw, pitch and roll. White ticks mark events. The graph selects the smallest range from 5, 10, 20, 45, 90 and 180 degrees per side that covers the visible history. The orientation cube uses a fixed perspective view of the measured rotation, so its near and far faces remain distinguishable when facing forward.

## Calibration diagnostics

Press N to start a new attempt. The spatial panel shows elapsed time, progress, accepted and rejected sample counts, the latest angular step between accepted rotations, and the most common rejection reason. The live fit row shows current inliers and RMSE when a pose exists. After the attempt, the HUD explains why calibration failed if applicable.

Press P to toggle labeled correspondence dots. Green points are RANSAC inliers and red points were excluded. Start with `--spatial-diagnostics` to print one summary per attempt to the diagnostic stream. It includes aggregate rejection reasons and excluded vertex IDs. The recurring IDs from the reported live sessions are still unknown. The canonical vertex order, pixel conversion and FOV approximation are described above. Canonical face shape and approximate intrinsics can both contribute to repeated exclusions.

## Validation

Run the full suite with `python -m pytest -q`. To reproduce the spatial-only benchmark run `python -m pytest -q -s tests/test_spatial.py::test_synthetic_benchmark`. This projects the versioned model with known rotations, adds deterministic pixel noise and periodic outliers, and reports raw geodesic rotation error, fitted pixel residuals and spatial-update wall time. It excludes model inference, camera capture and rendering. [Measured results](VALIDATION.md)

**Participant-run checklist**

The maintainer reported all 18 live acceptance checks passed. Use the checklist below for repeat testing. [Recorded outcomes](VALIDATION.md#v030-live-acceptance)

1. Start with consent. Confirm the mesh and ocular controls, calibration and blink counts still work. Use N, hold neutral, and verify that relative angles and translation settle near zero. Check that accepted samples accumulate for a stable 11/13 low-error fit when it passes the spread and span checks. Press P to inspect recurring excluded vertices. Try moving or briefly leaving the frame during calibration and check the failure reason. Keep benchmark numbers and HUD snapshots separate.
2. Turn, nod and tilt in both directions. Check event labels, graph traces, cube and axes with F on and off. Return to neutral and try a brisk rotation. Compare raw and smoothed HUD angles.
3. Move sideways and toward the camera while holding orientation steady. Inspect signed approximate displacement. At large turns, confirm iris limitations and the continued availability of valid EAR.
4. Cover the face, leave the frame and return. Check loss/recovery, gaps in the graph, disappearance of axes, and unavailable derivatives until fresh samples arrive. Test N, C and X independently.
5. Run a consented 30-second benchmark at the delivered 1280×720 resolution with spatial enabled and again with --no-spatial. Review actual loop FPS, inference, ocular and spatial latency, total processing percentiles, valid counts, invalid rate and inlier RMSE. Verify all exit methods release the camera.
