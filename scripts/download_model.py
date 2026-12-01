"""Install Google's versioned Face Landmarker bundle explicitly."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import ZipFile, BadZipFile
import sys

TARGET = Path(__file__).resolve().parents[1] / "models" / "face_landmarker.task"
URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"


def validate(path):
    with ZipFile(path) as bundle:
        for name in ("face_detector.tflite", "face_landmarks_detector.tflite"):
            if bundle.read(name)[4:8] != b"TFL3":
                raise ValueError(f"Invalid model component {name}")
        if bundle.testzip():
            raise ValueError("Invalid bundle checksum")
    return sha256(path.read_bytes()).hexdigest()


def install(target=TARGET):
    if target.exists():
        try:
            return validate(target)
        except (BadZipFile, KeyError, ValueError):
            pass
    temp = None
    try:
        with NamedTemporaryFile(dir=target.parent, suffix=".part", delete=False) as out:
            temp = Path(out.name)
            with urlopen(URL, timeout=45) as response:
                copyfileobj(response, out)
        digest = validate(temp)
        temp.replace(target)
        return digest
    finally:
        if temp:
            temp.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        print(f"{TARGET}\nSHA-256 {install()}")
    except (OSError, ValueError, BadZipFile, KeyError) as exc:
        sys.exit(f"Model setup failed: {exc}")
