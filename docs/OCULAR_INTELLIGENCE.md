# JANE v0.2 ocular measurements

One Face Landmarker VIDEO call supplies the face mesh and both eye measurements. All observations, rolling buffers and calibration values live in session memory. Press C and look naturally toward the camera to establish open-eye references. Recalibrate after changing position or lighting.

## Eye geometry and orientation

Left and right refer to the participant. Multiply the normalized x and y coordinates by the actual frame width and height before measuring Euclidean distances. The six EAR indices, ordered P1 through P6, are (362, 385, 387, 263, 373, 380) for the left eye and (33, 160, 158, 133, 153, 144) for the right. P1 and P4 are corners, P2/P3 are upper lid points and P5/P6 are lower lid points. The left inner corner is 362 and the right inner corner is 133. Tests compare both complete contour rings and both iris rim rings against the installed MediaPipe Tasks topology. The iris centers are 473 and 468, respectively. [MediaPipe eye and iris connections](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/python/solutions/face_mesh_connections.py)

EAR = (distance(P2,P6) + distance(P3,P5)) / (2 × distance(P1,P4)). Combined EAR is the arithmetic mean when both eyes are valid. The HUD displays raw EAR. The graph displays an exponential moving average with new-sample weight 0.55. Event detection uses raw EAR so display smoothing cannot erase a short observed closure. JANE uses its own timestamped hysteresis detector. [Soukupová and Čech, Real-Time Eye Blink Detection using Facial Landmarks (2016)](https://vision.fe.uni-lj.si/cvww2016/proceedings/papers/05.pdf)

## Calibration and event timing

The five-second calibration accepts paired finite measurements above the fallback closure thresholds. It requires eight samples covering at least 60% of the interval. For each eye it takes the median of samples within max(0.01, 3 × median absolute deviation) of its initial median. Closure defaults to 65% of the individual reference. Reopening adds the configured absolute EAR hysteresis. Openness is raw EAR divided by the reference and can exceed 1. Failed calibration returns to fallback thresholds and leaves calibrated openness unavailable. Low natural EAR may require lower fallback thresholds before calibration.

Both eyes must first be observed open. Each eye stays in its current open/closed state inside the hysteresis band. A candidate starts at the first closure and ends when both eyes reopen. The two closed intervals must overlap for at least the minimum blink duration. The measured event duration includes the first closing and last reopening timestamps. An ordinary bilateral blink increments the count once. Longer bilateral episodes and single-eye closures have separate counters. A missing eye, read failure or excessive sample gap interrupts the candidate. Reacquisition requires observed open eyes again. The rolling rate uses completed ordinary blinks in the configured trailing window, divided by its full duration in minutes. During warm-up it can understate the rate. Timestamp accuracy is limited by frame sampling.

## Relative iris movement and validity

The corner-to-corner axis points toward increasing image x. Its perpendicular points down the image. Project the iris center into that basis and divide coordinates by corner width and mean lid separation, respectively. Subtract 0.5 from both coordinates. Direction uses the dominant component outside a ±0.12 center band. Only the horizontal display label changes with mirrored preview. Magnitude is Euclidean displacement from geometric center, velocity is the norm of consecutive coordinate differences per second, and short-window scatter is the root-sum-square of axis standard deviations over 350 ms. Lower scatter indicates a more stable signal.

The engineering quality checks reject missing, nonfinite or out-of-frame contour points, widths below four pixels, reversed corner order, EAR above one, and horizontal width changes over 35% between samples. A coarse full-frame mean below 18 on the 0–255 pixel scale suppresses ocular readings. Iris measurements additionally require open eyes, valid center and rim points, lid separation of at least two pixels and a center within the local eye bounds. A valid EAR can coexist with an unavailable iris. Landmark estimates can still look plausible under occlusion. Lighting, glasses, head rotation and camera angle can affect every measurement. These signals do not establish gaze targets, clinical events or psychological states.

## CLI configuration

| Option | Default | Meaning |
|---|---:|---|
| --ocular / --no-ocular | on | Enable ocular processing |
| --eye-overlay / --no-eye-overlay | on | Initial contour and iris visibility |
| --ear-alpha | 0.55 | EMA weight in (0,1] |
| --calibration-seconds | 5 | Calibration interval |
| --left-threshold / --right-threshold | 0.17 each | Fallback closure EAR |
| --hysteresis | 0.035 | Reopening margin |
| --min-blink-ms | 60 | Minimum bilateral overlap or unilateral duration |
| --prolonged-ms | 500 | Upper boundary of ordinary blink duration |
| --blink-window-seconds | 60 | Trailing frequency window |
| --max-gap-ms | 180 | Maximum interval for continuous measurements |
| --graph-seconds | 12 | Visible history, capped at 4,096 samples |

These are engineering defaults. Press O for the ocular panel, E for contours and corner points, I for iris overlays and displacement arrows, G for the graph, C to calibrate and R to clear blink statistics. Cyan and violet traces show left and right smoothed EAR. Horizontal lines mark closure thresholds. White ticks mark completed bilateral blinks. Gaps break the traces.

## Participant-run validation procedure

The maintainer completed the ten v0.2.0 acceptance tests. The steps below remain available for repeat testing. [Recorded outcomes](VALIDATION.md)

1. Start the application, review consent, and confirm anatomical eye labels by closing one eye at a time. Toggle the old and new overlays individually. Confirm geometry and direction labels with mirroring on and off.
2. Press C in stable light. Check progress, success and per-eye openness near 1 with relaxed open eyes. Repeat with the face absent to check failure and try again.
3. Compare a manually counted sequence of ordinary bilateral blinks, unilateral closures and prolonged closures with the counters. Check the graph ticks and R reset.
4. Leave the frame mid-closure, return with eyes closed, then open them. Check for missing values and a gap in the traces. Verify that reacquisition adds no blink.
5. Move the eyes horizontally and vertically with a steady head. Inspect relative indicators and their disappearance during closure. Repeat in dim light and with partial occlusion to characterize failures.
6. Run the consent-gated 30-second benchmark at 1280×720 with ocular processing on and off. Record delivered resolution, mean FPS, inference/ocular/processing latency percentiles and invalid measurement rate. Verify keyboard, window-close and interrupt shutdowns release the camera.
