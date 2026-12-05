# JANE implementation plan

## v0.5 progress

Full HD composition and profiling are implemented. The maintainer reported 41/41 cumulative live checks. Both combined configurations passed the 20 FPS threshold. Keep synchronous inference and see VALIDATION.md for the results.

Camera-free integration, geometry, calibration, temporal processing, overlays and fixture timing are implemented. Next run the [consented acceptance checklist](BODY_KINEMATICS.md), compare hardware timings and review regressions before release. Earlier plans follow.

1. Inspect Windows, select an available wheel-compatible interpreter, create an isolated environment and verify a single desktop OpenCV provider.
2. Define CLI settings, immutable observations, clipped projection and monotonic telemetry.
3. Integrate the official offline model, consent gate, camera lifecycle and synchronous native preview.
4. Exercise failure paths with synthetic frames, verify real model loading separately and document manual hardware checks.
5. Synchronize the public README and durable Codex instructions.

## v0.2 ocular implementation sequence

Audit the clean v0.1 baseline and branch. Verify topology and implement pixel-space EAR, bounded signals, calibration, closure events and local iris geometry. Integrate the existing observation once per frame, extend the native HUD and benchmark, then exercise synthetic tests and document outstanding hardware validation.

## v0.2.0 completion

Implementation and automated regression are complete. All ten manual acceptance checks passed. The remaining release work is to review and commit the documentation and resolve the published tag target before distribution. See [release readiness](RELEASE_READINESS.md).

## v0.3.0 spatial engine

Completed the baseline audit and feature branch, canonical data licensing, camera geometry, PnP fitting, synthetic sign checks, neutral calibration, temporal motion and events, ocular integration, HUD and benchmark reporting. Automated verification is complete. The maintainer reported 18 of 18 live acceptance checks passed. The 30-second hardware benchmark passed. Numerical comparison of live CPU performance remains open because aggregate output is unavailable.

## v0.4.0 facial kinematics

Created the feature branch from the validated v0.3 baseline with the newer README logo commit. Verified topology, projection and units, implemented region-specific calibration and temporal movement, integrated shared blendshape output and OpenCV overlays, then ran regression and CPU measurements. Initial live acceptance passed 18 checks. The stabilization retest passed the remaining five. The targeted post-fix live regression passed seven checks. The Mouth Aspect Ratio recheck and quantitative hardware benchmark comparison remain open.
