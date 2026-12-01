from io import BytesIO
from zipfile import BadZipFile, ZipFile

import pytest

from scripts import download_model as model


def test_atomic_install(tmp_path, monkeypatch):
    target = tmp_path / "face_landmarker.task"
    target.write_bytes(b"old")
    monkeypatch.setattr(model, "urlopen", lambda *a, **kw: BytesIO(b"broken"))
    with pytest.raises(BadZipFile):
        model.install(target)
    assert target.read_bytes() == b"old" and list(tmp_path.iterdir()) == [target]
    data = BytesIO()
    with ZipFile(data, "w") as z:
        for name in ("face_detector.tflite", "face_landmarks_detector.tflite"):
            z.writestr(name, b"0000TFL3")
    data.seek(0)
    monkeypatch.setattr(model, "urlopen", lambda *a, **kw: data)
    digest = model.install(target)
    monkeypatch.setattr(model, "urlopen", lambda *a, **kw: pytest.fail("unexpected download"))
    assert model.install(target) == digest
