# Face Landmarker model

Run `python scripts/download_model.py` during setup. The utility downloads Google's float16 version 1 bundle, checks the ZIP CRCs and the detector and landmark TensorFlow Lite headers, then atomically installs face_landmarker.task. A valid existing bundle is reused. The model is ignored by Git. Runtime reads it locally.

Observed SHA-256 on this installation: `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff`. This digest identifies the retrieved bytes. A publisher SHA-256 was unavailable in the model guide.

[Google AI Edge model guide](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) · [Versioned model](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task)
