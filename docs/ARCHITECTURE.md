# Runtime architecture

## v0.5 runtime

The [Full HD compositor](V0.5_FULL_HD_INTERFACE.md) fits annotated capture pixels into a separate canvas. Models reuse one RGB image. The synchronous loop refreshes expensive panels independently of inference. [Profiling details](V0.5_PERFORMANCE_STABILIZATION.md)

One capture feeds the existing face path and an optional synchronous Pose Lite path. Runtime schedules inference and passes immutable timestamped samples to Body. Only fresh samples advance regional signals. Rendering mirrors coordinates separately. Context managers close both models. See [body architecture](BODY_KINEMATICS.md). Earlier sections describe the facial foundation.

The CLI validates settings, checks the model path and asks the participant for consent. After YES, the program constructs one CPU Face Landmarker, opens the camera, and requests the configured capture size and rate. Nested context managers release the camera and model even on exceptions. The preview closes HighGUI windows on exit.

Each valid BGR frame becomes a contiguous RGB MediaPipe image with a strictly increasing monotonic millisecond timestamp. The synchronous VIDEO call yields at most one face. Each immutable observation owns its landmarks and actual frame dimensions. Empty observations remove geometry immediately. Coordinates are normalized model outputs, including model-relative z.

The renderer clips finite coordinates, checks Tasks tessellation indices, draws geometry, flips the completed image if requested and then draws readable telemetry. The FPS display uses the last 61 completed loop timestamps. Only explicit benchmark sessions retain latency and inter-frame rate samples (up to the most recent 100,000 each). Benchmark JSON goes to the terminal. No frame or geometry is written to disk.

## v0.2 ocular path

One Face Landmarker call supplies the same FrameObservation to the mesh and OcularEngine. Pixel-space eye geometry feeds calibration, raw hysteresis detection, display smoothing and eye-local iris motion. OcularObservation carries current per-eye measurements. Geometry renders before mirroring and text and the history graph render after it. Invalid reads interrupt temporal continuity. The benchmark times ocular analysis separately and reports the fraction of frames lacking paired EAR. Processing latency covers inference through display and keyboard polling, excluding acquisition.

## v0.3.0 spatial engine

The face observation feeds SpatialEngine before ocular processing. Camera intrinsics are cached by resolution and settings. PnP produces a model-to-camera transform and inlier fit diagnostics. SpatialEngine owns the neutral reference, SO(3) filter, derivatives, event state and bounded histories. A single pose-limited flag reaches the iris measurement path. Blink and EAR processing retain their independent state. Project axes before preview mirroring; draw text and graphs afterward.

## v0.4.0 facial kinematics

The facial module shares FrameObservation and uses the spatial fit only for geometry eligibility. It normalizes the four regions independently. Calibration, temporal filters and event state remain local to FacialEngine. With opt-in blendshapes the existing landmarker graph returns category-name coefficients in the same inference call. An optional footer lays out facial telemetry below the camera preview.
