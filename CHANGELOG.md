# Changelog

## 0.5.0 (unreleased)

Added a Full HD dashboard, capture fallback diagnostics, shared model input, bounded stage profiling, hip recovery checks and separate active and completed facial event labels. The maintainer reported 41/41 cumulative live checks passed. Both body modes exceeded 20 FPS in sustained testing.

Added optional scheduled CPU Pose Lite, independent projected shoulder, torso and arm measurements, neutral calibration, motion events, diagnostics and camera-free benchmarks. Existing face-only startup remains the default.

## v0.4.0 - Facial Kinematics (unreleased)

Added face-local brow, mouth, lip and chin geometry, region-specific neutral calibration, temporal movement and geometric events, optional MediaPipe blendshapes, facial overlays and tracking diagnostics. The facial history graph fits inside the preview window at the captured frame size. The compact HUD now exposes lip thickness, corner displacement and jaw opening. Partial landmark failures preserve supported geometry. All 120 automated tests passed. The stabilization retest passed all five outstanding live checks, bringing combined acceptance to 23/23. The targeted post-fix live regression passed seven checks. Mouth Aspect Ratio remains pending.

## v0.3.0 - Spatial Intelligence (unreleased)

Adds CPU head pose fitting, neutral calibration, angular motion and geometric movement events, approximate translation, pose-aware iris validity, projected axes, a cube, a graph and spatial benchmark statistics. Reuses the existing Face Landmarker and installed dependencies. The maintainer reported 18 of 18 live acceptance checks passed, including the 30-second hardware benchmark and camera release. See the [validation record](docs/VALIDATION.md).

- Allow stable, well-supported RANSAC fits to contribute to neutral calibration even when some landmarks are excluded. Add progress, failure reasons and optional correspondence diagnostics. Improve cube depth cues and small-angle graph scaling.

## v0.2.0 - Ocular Intelligence

Added in-memory per-eye calibration, raw and smoothed EAR, timestamped blink and closure events, relative iris measurements, validity checks, ocular overlays and a rolling graph. Benchmark output includes ocular and processing latency and the invalid measurement rate.

The complete regression suite passed (44 tests). The maintainer confirmed all ten live Windows acceptance checks, including the sustained benchmark and webcam release. [Acceptance record](docs/VALIDATION.md)

## v0.1 — Visual Intelligence Foundation

- Added a consent-gated Windows webcam preview with configurable capture settings and offline CPU inference through MediaPipe Tasks.
- Added single-face mesh, landmark points, bounding box, mirrored preview and keyboard controls.
- Added measured loop FPS, inference latency, delivered frame dimensions, landmark count and an optional aggregate benchmark.
- Added an explicit model installer, pinned dependencies, camera-free tests and Windows CI configuration.
- A maintainer-run session confirmed an aligned live mesh with 478 landmarks. The session readings and remaining hardware checks are recorded in [Validation](docs/VALIDATION.md).
