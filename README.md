<div align="center">

# J A N E

### Joint Analytical Neural Engine

*Every detail tells a story.*

![Stage](https://img.shields.io/badge/stage-v0.3.0%20validated-22D3EE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20Landmarker-0097A7?style=flat-square)
![Privacy](https://img.shields.io/badge/design-Local--first-34D399?style=flat-square)

**Observational intelligence · Computer vision · Experimental multimodal AI**

[Vision](#-vision) · [v0.3](#-current-milestone--v03) · [Architecture](#-architecture) · [Getting started](#-getting-started) · [Roadmap](#-roadmap)

</div>

---

## ◈ Vision

Inspired by Patrick Jane's observational abilities in *The Mentalist*, **JANE** is an experimental computer vision and multimodal intelligence project exploring how visual, acoustic and conversational signals can be measured, organized and reviewed in consent-based interview simulations.

The idea is to build a reliable observation engine before adding more complex AI. Instead of attempting to read minds or detect lies, JANE focuses on observable measurements, their limitations, and transparent contextual reasoning.

> Observe → Quantify → Validate → Contextualize

**v0.2.0 validation:** All 44 automated tests and all ten maintainer-run Windows acceptance checks passed. Live checks covered calibration, blink and closure counts, four-direction iris movement, tracking recovery, mirror consistency, a sustained 30-second benchmark and webcam release. See the [validation record](docs/VALIDATION.md).

## ◈ Current milestone — v0.3

**Spatial Intelligence**

v0.3.0 fits head orientation and approximate translation from the same face landmarks used by the ocular engine. Press N to calibrate neutral. The preview shows axes, angular motion, movement events, an orientation cube and a scrolling graph. All 93 automated tests passed. The maintainer reported 18 of 18 live acceptance checks passed, including a 30-second hardware benchmark. Aggregate hardware measurements are unavailable. [Validation record](docs/VALIDATION.md) [Spatial settings, conventions and manual checks](docs/SPATIAL_INTELLIGENCE.md)

The first milestone is a lightweight standalone Python application using an ordinary webcam and MediaPipe Face Landmarker. No cloud AI, API keys or dedicated GPU is required by design.

| Implemented v0.1 feature | Description |
|---|---|
| Camera pipeline | Local webcam capture, configurable resolution and clean resource management. |
| Facial geometry | A single-face landmark model producing up to 478 estimated landmark points per detected face. |
| Live visualization | Toggleable facial mesh, landmark points and bounding box. |
| Runtime telemetry | Actual processing FPS, frame resolution and inference latency. |
| Face availability | Clear face-present/no-face state without identity or emotion inference. |
| Privacy controls | Explicit consent before capture; no recording, uploads or persistent face data. |

v0.2 adds per-eye EAR and openness, calibration, bilateral blink timing and counting, unilateral and prolonged closures, relative iris motion, validity checks and a scrolling graph. Press C to calibrate. Use --no-spatial for the v0.2 pipeline, or --no-spatial --no-ocular for face-only operation. See [ocular configuration and manual validation](docs/OCULAR_INTELLIGENCE.md).

<!-- Add a real consented application screenshot or a synthetic demonstration here after v0.1 is validated. Do not commit a participant's raw camera frames without explicit permission. -->

## ◈ Architecture

```mermaid
flowchart TD
    A[Participant consent] --> B[OpenCV camera]
    B --> C[Frame preprocessing]
    C --> D[MediaPipe Face Landmarker]
    D --> E[Frame observation]
    E --> F[Geometry and overlay]
    E --> G[Runtime telemetry]
    F --> H[Local visual console]
    G --> H
```

The system separates capture, inference, geometric processing, telemetry and rendering. This allows future modules to consume consistent observation data without coupling the underlying computer vision engine to a particular interface.

## ◈ Technology stack

| Layer | Technology |
|---|---|
| Application | Python 3.13 (tested on 3.13.2) |
| Camera and rendering | OpenCV |
| Facial landmarks | MediaPipe Tasks Vision |
| Numerical processing | NumPy |
| Runtime interface | Native OpenCV window + CLI |
| Testing | pytest |

All v0.3 processing remains on the device. Future web interfaces, audio engines and databases are not part of this milestone.

## ◈ Getting started

> Run these commands from the repository root in Windows PowerShell. This installation uses Python 3.13.2 because Python 3.11 was unavailable. Direct dependency versions are pinned in the requirements files.

### Prerequisites

- Python 3.13 x64
- A working webcam and local camera permission
- Internet access for initial dependency installation and official model download; no runtime network connection is intended

### Installation (Windows PowerShell)

From the root of your local JANE repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/download_model.py
```

### Run JANE

```powershell
.\.venv\Scripts\python.exe -m jane
```

Type YES at the consent prompt to enable capture. Keep other people out of the frame. For a custom camera or capture configuration:

```powershell
.\.venv\Scripts\python.exe -m jane --camera 0 --width 1280 --height 720 --fps 30
```

Actual camera resolution and processed FPS may differ from the requested values. Use `python -m jane --help` inside an activated environment, or the equivalent virtual environment executable above, for available arguments.

### Keyboard controls

| Key | Action |
|:---:|---|
| `M` | Toggle mesh edges |
| `L` | Toggle landmark points |
| `B` | Toggle bounding box |
| `H` | Toggle detailed HUD |
| `F` | Toggle mirrored preview |
| O / E / I / G | Toggle ocular panel / eye contours / iris overlay / EAR graph |
| C / R | Start or restart calibration / reset blink statistics |
| S / A / D / W / T | Toggle spatial HUD / 3D axes / forward arrow with axes / orientation cube / spatial graph |
| P | Toggle labeled PnP inliers and outliers |
| N / X / U | Calibrate neutral head pose / reset movement statistics / show raw or smoothed absolute angles |
| `Q` / `Esc` | Quit and release the camera |

### Tests and benchmarking

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m jane --benchmark-seconds 30
```

Automated tests run without a webcam. The benchmark requires consent and a local camera. The initial performance goal is 20–30 processed FPS at 720p on suitable hardware; this is a target, not a measured result. For v0.2, the maintainer confirmed the sustained 30-second test passed. Its aggregate numerical output was unavailable during release preparation.

## ◈ Repository layout

Runtime and supporting files:

```text
JANE/
├── jane/               # Core application and visual engine
│   ├── __main__.py
│   ├── app.py
│   ├── config.py
│   ├── camera.py
│   ├── face.py
│   ├── observation.py
│   ├── geometry.py
│   ├── overlay.py
│   └── telemetry.py
├── models/             # Official model provenance and local assets
├── scripts/            # Model setup utilities
├── tests/              # Deterministic unit and lifecycle tests
├── docs/               # Project context, architecture and validation
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## ◈ Roadmap

### Phase I — Visual Intelligence

- [x] **v0.1** — Camera pipeline and live facial mesh *(live mesh observed; sustained benchmark pending)*
- [x] **v0.2** — Eye openness and blink measurement *(manually validated)*
- [x] **v0.3** — Head orientation estimation *(manually validated)*
- [ ] **v0.4** — Descriptive facial movement metrics
- [ ] **v0.5** — Optional upper-body tracking
- [ ] **v0.6** — Temporal processing and opt-in numerical observations
- [ ] **v0.7** — Local backend and real-time dashboard
- [ ] **v1.0** — Validated Phase I release

### Beyond Phase I

| Phase | Research direction |
|---|---|
| II | Personal reference signals and descriptive comparisons |
| III | Acoustic signal processing and transcription |
| IV | Transcript-grounded contextual reasoning |
| V | Time-aligned multimodal observation |
| VI | Consent-based fictional interview simulation console |

All future capabilities are proposals and subject to scientific feasibility, privacy review and measured validation.

## ◈ Responsible use and limitations

JANE is intended for educational research and voluntary simulations. Facial landmarks are estimates of geometry, not evidence of emotions, intent, honesty or guilt. Lighting, occlusion, camera angle and individual differences affect tracking quality. The one-face configuration limits returned results; it does not guarantee that only one person is present.

The project does not perform facial identification, covert monitoring, deception classification, psychological profiling or consequential assessment of real people. Camera access must be visible and consented. Raw video and persistent face data are excluded from v0.3. The planned system is not a substitute for validated forensic methods or human judgment.

## ◈ References

- [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker/python)
- [MediaPipe Python setup](https://ai.google.dev/edge/mediapipe/solutions/setup_python)
- [Face Landmarker API reference](https://developers.google.com/edge/api/mediapipe/python/mp/tasks/vision/FaceLandmarker)
- [OpenCV documentation](https://docs.opencv.org/4.x/)

## ◈ Contributing and license

Contributions should prioritize reliable measurement, reproducibility, accessibility and participant privacy. Use synthetic inputs for automated tests. Do not include personal footage, biometric data or local environment files in commits.

A project license has not yet been selected. The maintainer should choose and add one before representing JANE as open-source or permitting redistribution. Third-party dependencies and models retain their respective terms.

---

<div align="center">

**JANE — Joint Analytical Neural Engine**

*The intelligence is in the observation, not the assumption.*

</div>
