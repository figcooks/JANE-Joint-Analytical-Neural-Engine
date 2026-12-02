# JANE v0.4.0 facial kinematics

JANE uses one CPU Face Landmarker invocation per frame. Its existing landmark observation feeds face rendering, ocular and spatial engines, and the facial engine. The optional blendshape output travels in the same frame observation. The app keeps measurements and calibration in memory.

## Geometry and units

Convert normalized coordinates to pixels with the delivered width and height. The anatomical right and left outer eye corners (33 and 263) define the horizontal axis, their midpoint the origin, and their pixel distance the scale. The perpendicular points down. This removes translation, uniform scale and in-plane rotation in the image exactly in ideal similarity-transformed geometry. It also accommodates resolution changes that preserve the underlying image geometry. Residual perspective, face-specific anatomy, motion of the anchors and landmark error affect measurement. Pose is used for eligibility in camera coordinates.

Anatomical left and right use the MediaPipe convention. Positive local x points toward the participant's left in a frontal view. Mirroring applies to rendered geometry after measurement. The Tasks eyebrow, lip and face-oval contour connections provide the outline indices in the geometry module. [MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker)

| Region | Measurements |
|---|---|
| Brows | Mean upward height, inner and outer elevation from paired ends of the top contour, and lateral position. Left contour 300, 293, 334, 296, 336. Right contour 70, 63, 105, 66, 107. |
| Mouth | Local width between 61 and 291. Inner vertical gaps use (82,87), (13,14) and (312,317). MAR divides the mean of these separations by corner width. Upper and lower lip positions use 0 and 17. Width change measures stretch. Corner X/Y tracks independent movement. |
| Lips | Mean inner gap provides a contact proxy. Mean central outer-to-inner thickness uses 0–13 and 14–17. Changes are available relative to neutral. These are visible geometry proxies. |
| Jaw | Chin position at 152, supported by the adjacent lower contour. Downward and lateral displacements are approximate projected movement. Pitch affects them. |

The engine clamps tiny crossed lip gaps to zero and rejects gaps crossed by more than 0.015 eye spans, narrow or reversed mouth geometry, invalid reference anchors and implausible regional spread. A missing mouth corner allows central lip measurements with width, MAR and corner motion unavailable. Incomplete or crossed inner-lip geometry can leave corner motion available while opening and MAR are unavailable. An inconsistent outer lip can leave the inner gap available while thickness is unavailable. Chin measurement requires landmark 152 and valid lower-contour support on both sides. Chin motion and its RMS use the chin point. Values use outer-eye spans, except dimensionless MAR and blendshape coefficients. Velocity uses spans per second, or MAR per second for the ratio. Movement magnitude is the RMS two-dimensional landmark displacement from the regional neutral geometry.

## Validity and neutral reference

| Measurement | Pose limits |
|---|---|
| Brows | Up to 32 degrees absolute yaw and 24 degrees pitch |
| Central mouth and approximate MAR | Up to 38 degrees yaw and 28 degrees pitch |
| Mouth width and corner motion | Up to 20 degrees yaw and pitch |
| Chin geometry | Up to 25 degrees yaw and 18 degrees pitch |
| Temporal derivatives, magnitudes and events | Supported pose and up to 20 degrees yaw and pitch, within each region's limits |
| Bilateral asymmetry | Both paired values calibrated, supported pose and at most 15 degrees yaw and pitch |

Supported pose means the v0.3 fit meets its geometric inlier count, spread and residual checks. A DEGRADED fit can qualify. With spatial tracking active and the pose unsupported, available geometry is flagged DEGRADED and motion derivatives, events and calibration are withheld. In explicit 2D-only mode, geometry, conditional derivatives and calibration are available under the forward-facing assumption. Bilateral differences remain unavailable. Out-of-plane limits are prototype safeguards requiring live testing.

Press Z and keep a relaxed forward-facing pose. The default calibration is five seconds. Each region needs 15 eligible observations spanning 60% of the attempt. Poses need to be within 15 degrees yaw and pitch by default when spatial processing is enabled. A timestamp gap or lost reference clears candidate samples. The engine rejects samples more than 0.035 eye spans RMS from the median regional geometry. After rejection at least 80% of collected candidates and the minimum sample count and span must remain. Each successful region stores median features and a robust noise estimate of 1.4826 times the median absolute deviation. Regions that fail retain any previous reference. Ocular and spatial references and counters are independent.

Neutral-relative movement subtracts each region's own median, preserving natural asymmetry. The displayed brow comparison uses left elevation change minus right elevation change. Mouth corner asymmetry uses the same difference in upward displacement. Time-aware smoothing uses 1 − exp(−elapsed/time constant), with a 70 ms default time constant. Missing or delayed observations interrupt temporal derivatives and pending events. The first sample after an interruption initializes the filter.

Event entry is the larger of four robust noise estimates or a regional configurable floor. A candidate must remain above entry for the minimum duration. A confirmed event completes on return below 65% of the entry threshold, recording the start, end and peak. The event list includes unilateral brow raises and lowers, mouth opening and stretch, chin opening and lateral shifts. Each channel has independent state and can run concurrently.

## Controls and configuration

| Key | Action |
|---|---|
| K | Toggle facial telemetry |
| V / Y / J | Toggle eyebrow / lip / jaw contours |
| Z | Start or restart facial calibration and show its panel |
| 1 / 2 | Toggle the facial graph / blendshape panel |
| 3 | Clear facial event statistics and graph history |

The optional telemetry band sits below the preview. JANE fits the preview and band together inside the original window area. On wide previews the graph sits beside the facial telemetry. Press the top-row 1 with the preview focused to show history. MAR appears as soon as the mouth geometry is available. Press Z to calibrate the neutral-relative traces. The graph shows each channel on its own adaptive scale and leaves gaps for unavailable values. Use `--facial-expanded` to start with extra movement telemetry and `--facial-overlay` to start with region outlines. The v0.1–v0.3 key bindings are retained. [Complete keyboard reference](../README.md#keyboard-controls)

Use `--no-facial` to restore the ocular-spatial processing path. `--blendshapes` enables opt-in category-name-based articulation values. Missing or nonfinite coefficients appear unavailable. Model coefficients describe estimated articulation. Use `--facial-diagnostics` for terminal summaries. The calibration duration, minimum samples, neutral angle, smoothing, maximum gap, event duration, regional noise floors and graph window are configurable via `python -m jane --help`.

## Validation

Run `python -m pytest -q` for camera-free tests and `python -m pytest -qs tests/test_facial.py::test_synthetic_facial_benchmark` for the synthetic timing. The regression tests exercise similarity transforms, partial measurements, injected pixel noise, pose conditions and timing failures. [Measured results](VALIDATION.md)

The initial and stabilization sessions together passed all 23 acceptance checks. Use this checklist for a full post-fix live regression. [Retest results](VALIDATION.md#v040-stabilization-retest)

1. Use Z at a relaxed, frontal pose. Check calibration counts, independent C and N calibration, and per-region failure messaging during partial occlusion.
2. After pressing Z and confirming mouth and jaw calibration, use K to check Lip gap and Thickness while opening and closing the lips. Move each corner in turn and compare the anatomical L and R X/Y rows. Open your jaw with your head steady and check Jaw opening change. Move the chin laterally and check Lateral change. Compare the brow difference during a unilateral movement while facing forward. Inspect the graph, events and mirror consistency.
3. Turn away while tracking. Check that unreliable metrics disappear independently and velocities recover without bridging gaps.
4. Compare three 30-second runs using `--no-facial`, default geometry, and `--blendshapes`. Keep lighting, framing and movement consistent. Record terminal metrics and close each run to verify camera release.
