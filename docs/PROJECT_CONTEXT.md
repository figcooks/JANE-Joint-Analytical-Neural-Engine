# JANE project context for Codex

## Current milestone v0.5.0

Review the [recording evidence](V0.5_VIDEO_ANALYSIS.md), [performance report](V0.5_PERFORMANCE_STABILIZATION.md) and [interface guide](V0.5_FULL_HD_INTERFACE.md). Keep synchronous scheduling. Both tested body modes passed the live 20 FPS requirement. Keep the recording and extracted images outside the repository.

Body tracking is opt-in. Preserve the completed scheduler and independent facial paths. See [body conventions](BODY_KINEMATICS.md). The maintainer reported 41/41 cumulative v0.5 checks. The historical v0.4 Mouth Aspect Ratio record is unchanged. Earlier milestone scope below is historical. No v0.6 authorization.

v0.2.0 is implemented and manually validated on Windows. The validation record distinguishes the ten live checks, the screenshot readings and synthetic timings. The originally supplied v0.1 brief below remains historical.

The current authorized milestone is v0.4.0. The facial engine adds observable brow, lip, mouth and chin geometry with independent neutral profiles. See FACIAL_KINEMATICS.md for calibration, benchmark results and live acceptance. The v0.3 record in this paragraph is historical. The spatial engine fits the existing face observation to an attributed canonical model. The maintainer reported 18 of 18 live v0.3 acceptance checks passed. See VALIDATION.md for the outcomes and SPATIAL_INTELLIGENCE.md for coordinate conventions and limitations. The v0.2 release record below is historical. The ocular engine extends existing observations with calibrated EAR, closure events and eye-local iris movement. See OCULAR_INTELLIGENCE.md for current behavior and limitations. v0.5 requires separate authorization.

The complete supplied master brief follows as a historical snapshot. JANE_Prompt.md is the master specification in this checkout. Interpret Antigravity workspace instructions as Codex workspace instructions. AGENTS.md governs ongoing development. See VALIDATION.md for observed results and IMPLEMENTATION_PLAN.md for the v0.1 sequence. Later milestones require explicit authorization.

# JANE — Joint Analytical Neural Engine
## Master context and v0.1 implementation brief for Gemini in Antigravity

**Role:** Act as the lead computer vision engineer, Python developer, software architect, QA engineer and technical documentation maintainer for JANE. Work directly in the current Antigravity workspace. Build a working, maintainable application, not merely a proposal or snippets.

## 1. Permanent project context

JANE (Joint Analytical Neural Engine) is a local-first, experimental observational intelligence platform inspired by Patrick Jane's attention to detail in the television series *The Mentalist*. Its long-term ambition is to combine measurable visual and acoustic signals with contextual conversation analysis in consent-based, fictional investigative simulations. It is not a lie detector, a real-world interrogation or surveillance system, or a tool for determining a person's intentions, emotions, honesty or guilt.

**Tagline:** Every detail tells a story.

**Engineering philosophy:** Observe → Quantify → Validate → Contextualize. First establish reliable measurement, then add temporal context, then explore multimodal integration. Keep observable facts distinct from interpretations. When a measurement is unavailable, report it as unavailable, not zero or an invented confidence score. The core technical value should be explainable, reproducible signal processing, not a flashy interface or unsupported psychological claims.

**Primary audience:** developers, computer vision students and consenting participants in controlled demonstrations. Do not build for consequential decisions about real suspects, employees, candidates, students or other people. No covert capture, identity recognition, profiling, suspicion scores, deception scores, automated accusations or coercive questioning. All future interview features must be limited to consent-based, non-coercive simulations and grounded in the actual conversation, not inferences from appearance or movements.

## 2. Long-term architecture (context only; do not implement now)

| Phase | Planned capability |
|---|---|
| I — Visual intelligence | Webcam capture, facial geometry, ocular movement measurements, head orientation, optional upper-body tracking and local temporal processing. |
| II — Personal reference signals | Consented calibration, within-session descriptive comparisons, uncertainty and missing-data handling; never a behavioral risk score. |
| III — Acoustic intelligence | Consented microphone input, transcription, descriptive pitch, pauses and response timing. |
| IV — Contextual reasoning | Transcript-grounded statement comparisons, timeline discrepancies and neutral clarification questions for fictional interviews. No linking movements to honesty. |
| V — Multimodal integration | Timestamp alignment, separate quality-aware signal channels and reproducible event timelines. |
| VI — Investigation simulation console | Local dashboard, consent controls, user-directed fictional interviews, session review and deletion. |

Potential future technologies (not dependencies today): FastAPI, WebSockets, React/TypeScript, SQLite, SciPy, speech recognition, and an optional locally hosted LLM. Each must justify its inclusion through a later milestone. Do not scaffold empty services for these technologies.

### Phase I version plan

- **v0.1 — Camera & facial mesh:** current task; a functioning standalone Python desktop application.
- v0.2 — Eye openness and blink measurements with validation.
- v0.3 — Head pose estimation with documented coordinate conventions and calibration limitations.
- v0.4 — Descriptive facial movement metrics.
- v0.5 — Optional upper-body landmarks.
- v0.6 — Temporal processing and explicitly opted-in numerical session logging.
- v0.7 — Local backend and dashboard integration.
- v1.0 — Validated Phase I release, contingent on completed tests and measured performance.

Version numbers are planning identifiers, not claims of existing releases. Stop after v0.1.

## 3. Current assignment: JANE v0.1 — Visual Intelligence Foundation

Implement a CPU-first, offline-at-runtime Python application that reads a webcam, runs facial landmark inference and renders an optional live face mesh. The application should be useful immediately without a server, frontend build process, API keys, training dataset or GPU requirement.

### Scope contract

**In scope:** local webcam preview, one intended participant, face landmarks, mesh or point overlays, face bounding box, face-present/no-face status, measured processing FPS, inference latency, keyboard controls, explicit consent, model setup, clean shutdown, unit tests and clear setup documentation.

**Out of scope:** blink detection or Eye Aspect Ratio, gaze estimation, head pose, face blendshape analytics, expression recognition, emotion classification, audio, LLMs, databases, video recording, web dashboards, remote access, custom neural network training and all future phases. Eye and iris landmark points may appear as ordinary mesh geometry; do not infer gaze. Do not assign participant-level confidence, attention, stress or deception metrics.

### Platform and dependencies

- Target Windows 11 x64 first; keep portable paths and avoid needless platform assumptions.
- Start with Python 3.11 in a virtual environment as a conservative compatibility choice. Verify installed Python and available package wheels before locking dependencies; use another supported Python version only if required and document the reason.
- Use OpenCV with desktop GUI support, MediaPipe Tasks Vision Face Landmarker, NumPy, and pytest for testing. Prefer standard-library argparse, pathlib, logging, dataclasses and time.
- Verify current compatible package versions and APIs against official docs. Record exact tested versions in requirements files; do not invent version numbers. Install only one compatible OpenCV distribution providing `cv2`; do not combine GUI and headless wheels or duplicate OpenCV wheels unnecessarily. Run `python -m pip check`.
- Use the supported MediaPipe Tasks API (`FaceLandmarker`, `FaceLandmarkerOptions`, `RunningMode.VIDEO`, `detect_for_video`) rather than depending on legacy `mp.solutions.face_mesh` availability. The supported full face landmarker model exposes 478 estimated landmarks. Check returned counts in practice; avoid hard-coded assumptions when accessing indices.
- Default to CPU. No CUDA, PyTorch, TensorFlow, paid APIs or additional AI frameworks are required.

Official references:
- https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker/python
- https://ai.google.dev/edge/mediapipe/solutions/setup_python
- https://developers.google.com/edge/api/mediapipe/python/mp/tasks/vision/FaceLandmarker
- https://docs.opencv.org/4.x/

## 4. Proposed architecture

```mermaid
flowchart TD
    A[Explicit participant consent] --> B[OpenCV webcam capture]
    B --> C[Frame validation and monotonic timestamp]
    C --> D[BGR to RGB conversion]
    D --> E[MediaPipe Face Landmarker in VIDEO mode]
    E --> F[Typed frame observation]
    F --> G[Coordinate projection and bounding box]
    F --> H[Runtime telemetry]
    G --> I[OpenCV visual overlay]
    H --> I
    I --> J[Local preview and keyboard controls]
```

Choose a simple synchronous loop initially. Avoid asynchronous queues, multiprocessing and elaborate dependency injection until profiling demonstrates a need. Drop or skip invalid frames; never render landmarks from a previous frame on a new image. Keep frame processing, observation data and display responsibilities separate so later modules can consume observations independently.

## 5. Implementation specification

### A. Camera lifecycle

- Open the requested camera index (default 0) only after explicit opt-in. Use a console consent prompt with an affirmative answer required; decline or EOF exits without opening a camera. No bypass flag.
- Request 1280×720 at 30 FPS by default, but read and display the actual negotiated resolution; cameras may ignore requested settings. Do not label requested FPS as measured FPS.
- Validate `isOpened()`, failed reads, empty frames and invalid shapes. Report actionable errors for permissions, camera-in-use or unavailable camera. A bounded consecutive-read failure threshold should end the session cleanly rather than busy-looping.
- Start from the default OpenCV backend; optionally offer a documented Windows DirectShow fallback if verified, not as a cross-platform requirement.
- Use a context manager or `try/finally` to release the capture, close landmarker resources and destroy windows on quit, window close, Ctrl+C or exceptions. Make release safe if initialization only partially succeeds.
- Do not save frames, take snapshots, transmit video or open a microphone. No automatic capture in tests or agent-run commands.

### B. Model acquisition and inference

- Provide an explicit `python scripts/download_model.py` setup command. Obtain the model URL from the official Google AI Edge documentation or its official model repository. Prefer an immutable versioned artifact; record provenance and the version in `models/README.md`. Verify expected content and a trusted checksum if published; if not published, state that and record the downloaded digest for reproducibility without claiming independent verification.
- Use standard-library HTTPS downloading with a timeout, temporary file, atomic rename and useful errors. Reject empty or obviously invalid downloads. Avoid overwriting a known valid model by default. No arbitrary third-party model source.
- Store it at `models/face_landmarker.task`, resolve default paths robustly, and exclude the binary from Git. An absent or unreadable model must fail with the exact setup instructions before accessing the camera. Runtime must not automatically download anything.
- Convert OpenCV BGR frames to contiguous RGB MediaPipe images (`mp.Image`, SRGB).
- Create a Face Landmarker once, using VIDEO running mode, `num_faces=1`, configurable detection/presence/tracking thresholds defaulting to 0.5, and no blendshape or transformation-matrix outputs. These thresholds are model configuration, not measured participant confidence.
- Generate strictly increasing integer milliseconds from a monotonic clock; handle repeated rounded values with `max(previous + 1, current)`. Do not use wall-clock timestamps for the MediaPipe call.
- Use `detect_for_video()` and adapt its result to your own domain types. The model is configured to return at most one face; it is not a guarantee that only one person is present. Instruct the consenting participant to keep others out of the frame.
- If no face is returned, clear the current observation and show `NO FACE`. Never identify or persist face geometry. Treat z coordinates as model-relative, not physical depth measurements.

### C. Observation contract

Define immutable or clearly owned dataclasses, independent of MediaPipe and UI APIs, similar to:

```python
@dataclass(frozen=True)
class Landmark:
    x: float
    y: float
    z: float

@dataclass(frozen=True)
class FrameObservation:
    frame_id: int
    timestamp_ms: int
    frame_width: int
    frame_height: int
    landmarks: tuple[Landmark, ...]
    inference_ms: float
```

`face_present` and `landmark_count` can be derived properties. An empty tuple means no face. Reject malformed/non-finite geometry for rendering; do not silently substitute invented coordinates. Keep observations in memory only, with bounded telemetry history. Do not expose a network API in v0.1.

### D. Overlay and interface

Create a restrained scientific HUD in a native OpenCV window named `JANE | Visual Intelligence v0.1`.

- Draw mesh connections using the installed Tasks API's documented face landmark topology if available and verified. If unavailable, use a correctly sourced topology or a documented points-only fallback. Never generate arbitrary edges and call them an anatomical mesh. Validate connection indices.
- Render optional landmark points, mesh edges and a bounding box computed from valid projected coordinates. Clip pixel coordinates to the image and handle points outside the normalized frame. Use separate rendering helpers that are testable without a camera or GUI.
- Mirror the display by flipping the completed camera/geometry image before drawing readable HUD text, or use a consistent projection transform. Inference coordinates remain unmirrored. Test the transform so the overlay cannot drift away from the face.
- Show `TRACKING`/`NO FACE` (meaning only model output presence), actual frame resolution, measured processing FPS, last inference duration in milliseconds, landmark count and `LOCAL • CAMERA ACTIVE`. Do not claim sensor quality or model accuracy based on count alone.
- Theme: near-black `#080C12`, charcoal `#131C29`, cyan `#22D3EE`, off-white `#F1F5F9`, green `#34D399` for active status, amber `#F59E0B` for technical warnings. Convert RGB hex colors to OpenCV BGR tuples correctly. Avoid clutter and unnecessary animations. Use native fonts rather than adding heavy GUI/font dependencies.

Controls (document and implement consistently):

| Key | Action |
|---|---|
| M | Toggle mesh edges |
| L | Toggle landmark points |
| B | Toggle bounding box |
| H | Toggle detailed HUD; camera-active indicator remains visible |
| F | Toggle mirrored preview |
| Q / Esc | Exit and release resources |

Closing the window should exit where the OpenCV backend supports reliable window visibility checks. If unavailable, document the keyboard exit method.

### E. Runtime telemetry

- Compute inference latency with `perf_counter()` around inference only. Compute rolling processing/display-loop FPS from actual completed loop timestamps, not camera configuration or fabricated data. Use bounded rolling samples, handle warm-up and division by zero, and label each metric precisely.
- Benchmark target: aim for 20–30 processed FPS at 720p where hardware allows, but treat this as an aspiration, not an acceptance guarantee. Track mean, median and p95 inference latency and processed FPS over a user-run 30-second benchmark. Record OS, hardware, Python/package versions, frame size, settings and sample count alongside real measurements. Report missed targets honestly. Do not fabricate benchmark output.
- No FPS optimization that compromises correct frame-to-observation matching. Profile before increasing complexity.

### F. Command-line interface

Support the following canonical commands after installation:

```powershell
python scripts/download_model.py
python -m jane
python -m jane --camera 0 --width 1280 --height 720 --fps 30
python -m jane --model models/face_landmarker.task --no-mirror
python -m jane --benchmark-seconds 30
python -m jane --help
python -m pytest -q
```

Use `argparse` with positive dimensions/FPS, valid camera index and helpful validation. The benchmark path is still consent-gated and local, can be interrupted, and outputs aggregate runtime metrics only. Benchmark mode may stop at the configured duration; no footage, landmarks or identifying data are exported. Ensure README commands correspond to real code. Prefer a minimal CLI rather than YAML configuration for this milestone.

## 6. Repository structure

Use this as the initial layout; adapt it only for a justified technical reason and keep documentation synchronized.

```text
JANE/
├── jane/
│   ├── __init__.py          # version metadata
│   ├── __main__.py          # python -m jane
│   ├── app.py               # orchestration and lifecycle
│   ├── config.py            # typed settings and CLI parsing
│   ├── camera.py            # OpenCV capture wrapper
│   ├── face.py              # MediaPipe Tasks adapter
│   ├── observation.py       # domain data contracts
│   ├── geometry.py          # normalized coordinates / bounding boxes
│   ├── overlay.py           # display and keyboard state
│   └── telemetry.py         # rolling FPS and latency statistics
├── models/
│   └── README.md            # model provenance and setup
├── scripts/
│   └── download_model.py
├── tests/
│   ├── test_config.py
│   ├── test_geometry.py
│   ├── test_telemetry.py
│   ├── test_observation.py
│   └── test_lifecycle.py
├── docs/
│   ├── PROJECT_CONTEXT.md   # durable vision, roadmap, boundaries
│   ├── ARCHITECTURE.md
│   └── VALIDATION.md
├── .github/workflows/ci.yml # headless unit tests, if feasible
├── .gitignore
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

Keep the root README supplied separately as the baseline. Preserve its branding and roadmap, but adjust commands, feature status and setup to match implementation. Use `docs/PROJECT_CONTEXT.md` to preserve the long-term project context for subsequent agents. Ignore virtual environments, caches, logs, model binaries and private local artifacts. Do not invent a license or repository owner; ask the maintainer to select a license separately.

## 7. Test strategy and acceptance criteria

Automated tests must be deterministic and runnable without a physical camera, GUI display, downloaded model or network connection. Use synthetic arrays, fake camera/landmarker objects and fake clocks. Test:

- CLI argument defaults, validation and no-camera behavior when consent is declined or the model is missing.
- Normalized coordinate projection including boundaries, mirror behavior, out-of-frame values and invalid geometry.
- Bounding boxes, empty face observations and clearing old landmarks after no-face frames.
- Strictly increasing timestamps despite duplicate clock values; rolling FPS and latency with zero/one/many samples.
- Camera initialization failure, repeated read failures and cleanup after inference errors; no leaked camera handle or window resources.
- Overlay toggles where practical and benchmark statistics using fake times.

A separate, clearly documented manual smoke test requires the user to run the app with a consenting participant: verify camera preview, aligned mesh, each keyboard toggle, face leaving/re-entering view, actual resolution, measured telemetry and camera release after exit. Do not open the user's camera or record a screenshot of a person automatically. CI may run unit tests and import/compile checks; it must not try to open a webcam or download a model.

**Definition of done:** code files exist and are integrated; install instructions and CLI match code; automated tests pass in the tested environment or failures are clearly documented; camera-dependent checks are labeled pending until the user runs them; no recording, upload, fake metrics, future modules or unsupported psychological inferences. A tag/release should not be published automatically.

## 8. Antigravity execution protocol

1. Inspect the current workspace, existing files, Git status and Python environment. Do not delete or overwrite unrelated user work. If an existing JANE implementation exists, reconcile it with this brief rather than blindly replacing it.
2. Write a short implementation plan and task checklist in the workspace. Include file-level decisions and dependency compatibility checks. Then implement the approved-by-this-brief scope, not just a planning artifact.
3. Establish project files and virtual environment, implement configuration/domain types/geometry/telemetry, then model downloader, camera and inference adapter, overlay, application loop and tests. Use small coherent changes.
4. Run safe non-camera checks: dependency verification, `python -m jane --help`, compilation and pytest. If network or permission restrictions block installation or model setup, report the exact issue and continue with safe local code/test work where possible. Never claim a command passed unless it actually ran.
5. Review the diff for resource leaks, stale geometry, consent bypasses, unbounded state and inaccurate documentation. Repair problems and rerun applicable checks.
6. Update README, architecture and validation docs to reflect actual results. Keep the full future context, but clearly mark later phases as planned. Provide exact PowerShell setup and manual smoke-test commands.
7. Finish with a concise walkthrough: files created/changed, key technical decisions, actual test commands/results, known limitations, pending manual webcam validation and how to start the application. Do not commit, push, publish, add a license, enable external access or activate a camera unless separately authorized.

**Success is a small, real, well-tested and understandable JANE v0.1 foundation. Do not move to v0.2 or build a web dashboard until explicitly requested.**
