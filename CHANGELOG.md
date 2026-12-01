# Changelog

## v0.2 - Ocular Intelligence (unreleased)

Added in-memory per-eye calibration, raw and smoothed EAR, timestamped blink and closure events, relative iris measurements, validity checks, ocular overlays and a rolling graph. Benchmark output includes ocular and processing latency and the invalid measurement rate.

## v0.1 — Visual Intelligence Foundation

- Added a consent-gated Windows webcam preview with configurable capture settings and offline CPU inference through MediaPipe Tasks.
- Added single-face mesh, landmark points, bounding box, mirrored preview and keyboard controls.
- Added measured loop FPS, inference latency, delivered frame dimensions, landmark count and an optional aggregate benchmark.
- Added an explicit model installer, pinned dependencies, camera-free tests and Windows CI configuration.
- A maintainer-run session confirmed an aligned live mesh with 478 landmarks. The session readings and remaining hardware checks are recorded in [Validation](docs/VALIDATION.md).
