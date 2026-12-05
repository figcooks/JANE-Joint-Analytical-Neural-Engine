<div align="center">
<img width="735" height="245" alt="header red jhon logo the mentalist" src="https://github.com/user-attachments/assets/3320e6fa-22a2-4fe4-9ea8-3cc88706d2b8" />

# J A N E

### Joint Analytical Neural Engine

*Every detail tells a story.*

![Stage](https://img.shields.io/badge/stage-v0.5.0%20development-22D3EE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20Landmarker-0097A7?style=flat-square)
![Privacy](https://img.shields.io/badge/design-Local--first-34D399?style=flat-square)

**Observational intelligence · Computer vision · Experimental multimodal AI**

[Vision](#-vision) · [v0.5](#-current-milestone--v05) · [Architecture](#-architecture) · [Getting started](#-getting-started) · [Roadmap](#-roadmap)

</div>

---

## ◈ Vision

Inspired by Patrick Jane's observational abilities in *The Mentalist*, **JANE** is an experimental computer vision and multimodal intelligence project exploring how visual, acoustic and conversational signals can be measured, organized and reviewed in consent-based interview simulations.

The idea is to build a reliable observation engine before adding more complex AI. Instead of attempting to read minds or detect lies, JANE focuses on observable measurements, their limitations, and transparent contextual reasoning.

> Observe → Quantify → Validate → Contextualize

## ◈ Current milestone — v0.5

**Body Kinematics (development)**

Optional CPU pose tracking measures shoulders, torso and arms alongside the existing face pipeline. The maintainer reported 41/41 cumulative live acceptance checks passed. See the [body guide, benchmark and acceptance checklist](docs/BODY_KINEMATICS.md).

**Existing facial pipeline**

JANE is a CPU-first Windows desktop application that estimates head orientation and approximate movement from a single MediaPipe Face Landmarker observation. The preview combines the facial mesh, ocular measurements, and spatial tracking.

- **Facial kinematics** measures brows, mouth opening, lips and projected chin movement in face-local coordinates. Press Z to calibrate the four regions independently, then use K for telemetry and 1 for history. Blendshapes are opt-in through --blendshapes. [Facial guide](docs/FACIAL_KINEMATICS.md)
- **Spatial tracking** shows yaw, pitch, roll, angular motion, and translation relative to a neutral pose. Use the projected axes, orientation cube, and graph to see how the estimate changes as you move. [Spatial guide](docs/SPATIAL_INTELLIGENCE.md)
- **Ocular tracking** measures eye openness and blink duration, counts closures, shows relative iris movement, and plots the eye aspect ratio (EAR). [Ocular guide](docs/OCULAR_INTELLIGENCE.md)

**Historical v0.4 validation.** All 120 tests passed, including all 93 v0.3 regressions. The maintainer previously reported 18 of 18 live v0.3 checks passed. The initial v0.4 run passed 18 checks and the stabilization retest passed the remaining five. The combined result is 23/23 reported passes across both runs. The targeted live regression passed seven of eight checks. Mouth Aspect Ratio remains pending. [Validation record](docs/VALIDATION.md#v040-final-targeted-live-regression)

| Core feature | Description |
|---|---|
| Camera pipeline | Local webcam capture, configurable resolution and clean resource management. |
| Facial geometry | A single-face landmark model producing up to 478 estimated landmark points per detected face. |
| Live visualization | Toggleable facial mesh, landmark points and bounding box. |
| Runtime telemetry | Actual processing FPS, frame resolution and inference latency. |
| Face availability | Clear face-present/no-face state without identity or emotion inference. |
| Privacy controls | Explicit consent before capture; no recording, uploads or persistent face data. |

## ◈ Architecture

### How the architecture evolved

| Version | What changed | How it connects |
|---|---|---|
| **v0.1 · Visual Intelligence** | Established consent-gated OpenCV capture, CPU face landmark inference, and the local preview. | One timed frame observation supplies the landmarks used by the mesh overlay and runtime telemetry. [Architecture notes](docs/ARCHITECTURE.md) |
| **v0.2 · Ocular Intelligence** | Added eye-local geometry, neutral eye calibration, and time-based blink detection. | The ocular engine reads the existing landmarks and maintains its own calibration, event state, and EAR history. [Ocular guide](docs/OCULAR_INTELLIGENCE.md) |
| **v0.3 · Spatial Intelligence** | Added head pose via OpenCV PnP, neutral-relative orientation, and motion tracking. | The spatial engine fits the shared landmarks to a canonical face model. Its pose estimate helps determine when iris measurements are reliable. [Spatial guide](docs/SPATIAL_INTELLIGENCE.md) |
| **v0.4 · Facial Kinematics** | Added face-local brow, lip, mouth, and chin measurements with region-specific calibration. | The facial engine reads the same landmarks and uses the spatial fit to assess regional validity. Optional blendshapes come from the same MediaPipe call. [Facial guide](docs/FACIAL_KINEMATICS.md) |
| **v0.5 Body Kinematics** | Adds optional scheduled Pose Lite inference. | The same capture feeds independent regional calibration, motion history and a [body panel](docs/BODY_KINEMATICS.md). |

### Shared frame pipeline

Solid arrows show measurement flow. Dotted arrows show where head pose informs ocular and facial measurement validity.

```mermaid
flowchart TD
    Capture("v0.1 - Consent-gated webcam capture") --> Landmarker("Shared CPU Face Landmarker")
    Landmarker --> Observation("One frame observation: up to 478 landmarks and optional blendshapes")

    Observation --> Ocular("v0.2 - Ocular:</br> EAR, blinks, iris")
    Observation --> Spatial("v0.3 - Spatial:</br> head pose and fit quality")
    Observation --> Facial("v0.4 - Facial </br> Kinematics")
    Spatial -.->|Pose limits| Ocular
    Spatial -.->|Regional validity| Facial

    Facial --> Brows("Brows: elevation</br> and </br>displacement")
    Facial --> Mouth("Mouth and lips:</br> MAR, stretch & </br> corners")
    Facial --> Jaw("Jaw: projected</br> chin movement")
    Brows --> Signals("Regional neutral calibration</br> and movement </br> history")
    Mouth --> Signals
    Jaw --> Signals

    Signals --> HUD("JANE Visual</br> Intelligence HUD")
    Ocular --> HUD
    Spatial --> HUD
    Capture --> Schedule("v0.5 optional pose scheduler")
    Schedule --> PoseLite("CPU Pose Lite")
    PoseLite --> BodySignals("Shoulders, torso and arms")
    BodySignals --> BodyPanel("Independent calibration and body HUD")

    classDef foundation fill:#171a1d,stroke:#7a8da4,color:#f1f5f9,stroke-width:2px
    classDef established fill:#102321,stroke:#139c91,color:#f1f5f9,stroke-width:2px
    classDef facial fill:#10212a,stroke:#16a7c8,color:#f1f5f9,stroke-width:2px
    classDef temporal fill:#1c1931,stroke:#8b80ff,color:#f1f5f9,stroke-width:2px
    class Capture,Landmarker,Observation,HUD foundation
    class Ocular,Spatial established
    class Facial,Brows,Mouth,Jaw facial
    class Signals temporal
```

Each frame goes through the face landmarker once. The spatial engine runs first so the ocular and facial engines can use its pose estimate. Numerical pose uses the original camera coordinates even when the preview is mirrored.

## ◈ Technology stack

| Layer | Technology |
|---|---|
| Application | Python 3.13 (tested on 3.13.2) |
| Camera and rendering | OpenCV |
| Facial landmarks | MediaPipe Tasks Vision |
| Numerical processing | NumPy |
| Runtime interface | Native OpenCV window + CLI |
| Testing | pytest |

All v0.5 processing remains on the device. Future web interfaces, audio engines and databases are outside this milestone.

## ◈ Getting started

> Run these commands from the repository root in Windows PowerShell. JANE was tested with Python 3.13.2. Direct dependency versions are pinned in the requirements files.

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

With the preview focused, press **N** and hold a comfortable forward-facing pose to set your neutral orientation. Press **C** to calibrate eye openness and **P** to inspect which landmarks support the pose estimate. Use `--no-facial` for the v0.3 pipeline, `--no-facial --no-spatial` for ocular-only tracking, or all three disable switches including `--no-ocular` for the mesh-only preview. Actual camera resolution and processed FPS may differ from the requested values. Use `python -m jane --help` inside an activated environment, or the equivalent virtual environment executable above, for available arguments.

### Full HD preview

The dashboard uses Pillow to render antialiased Segoe UI text on Windows, with a fallback font on other systems. For the sharpest text on a 1920 × 1080 monitor, use `--fullscreen` at the default canvas size. Other monitors can match their native dimensions with `--display-width` and `--display-height`.

The default interface uses a 1920 × 1080 canvas with 1280 × 720 requested capture. Maximize the window or use `--fullscreen`. The orientation cube and telemetry sit outside the camera viewport. See the [interface and capture guide](docs/V0.5_FULL_HD_INTERFACE.md), [recording review](docs/V0.5_VIDEO_ANALYSIS.md) and [benchmark comparisons](docs/V0.5_PERFORMANCE_STABILIZATION.md). Live aggregate throughput reached 29.07 FPS with `--body --reduced-rendering` and 22.62 FPS in full dashboard mode. Use `--body --facial-expanded` for detailed diagnostics.

### Optional body tracking

```powershell
.\.venv\Scripts\python.exe scripts\download_pose.py
.\.venv\Scripts\python.exe -m jane --body --body-hz 12
```

Press 6 and sit comfortably for five seconds. Use 0 for detailed measurements. Hiding the panel leaves inference running.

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
| K / V / Y / J | Toggle facial HUD / brow / lip / jaw overlays |
| Z / 1 / 2 / 3 | Calibrate facial neutral / facial graph / blendshape panel / reset facial events |
| Space / Tab | Toggle camera-focused mode / cycle the bottom graph |
| 4 / 5 / 6 | Body panel / skeleton / start neutral calibration |
| 7 / 8 / 9 / 0 | Body history / joint quality / reset event counts / expanded details |
| `Q` / `Esc` | Quit and release the camera |

### Tests and benchmarking

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m jane --benchmark-seconds 30
```

Automated tests run without a webcam. The 30-second live benchmark requires camera consent and prints frame count, elapsed time, mean loop FPS, inference and processing latencies, pose validity, and reprojection error to the terminal. To time the spatial update in isolation with synthetic landmarks, run `.\.venv\Scripts\python.exe -m pytest -qs tests/test_spatial.py::test_synthetic_benchmark`.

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
- [x] **v0.4** — Descriptive facial movement metrics *(23/23 checks passed across two sessions; targeted live regression 7/8, with Mouth Aspect Ratio pending)*
- [x] **v0.5** — Optional upper-body tracking, with 41/41 cumulative live checks reported and both body configurations above 20 FPS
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

The project does not perform facial identification, covert monitoring, deception classification, psychological profiling or consequential assessment of real people. Camera access must be visible and consented. Raw video and persistent face data are excluded from v0.4. The planned system is not a substitute for validated forensic methods or human judgment.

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
