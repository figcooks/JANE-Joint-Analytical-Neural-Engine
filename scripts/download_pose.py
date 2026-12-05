"""Explicit installation only. Never download during preview."""
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
from io import BytesIO
from zipfile import ZipFile

URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
target = Path(__file__).resolve().parents[1] / "models/pose_landmarker_lite.task"

if __name__ == "__main__":
    with urlopen(URL, timeout=45) as response:
        data = response.read()
    with ZipFile(BytesIO(data)) as bundle:
        for name in ("pose_detector.tflite", "pose_landmarks_detector.tflite"):
            if bundle.read(name)[4:8] != b"TFL3":
                raise ValueError(name)
    if sha256(data).hexdigest() != "59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a":
        raise ValueError("Unexpected Pose Lite checksum")
    print(sha256(data).hexdigest())
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(data)
