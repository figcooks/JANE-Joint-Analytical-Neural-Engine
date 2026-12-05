from contextlib import nullcontext
from unittest.mock import MagicMock, Mock
import json

import numpy as np
import pytest

from jane import app
from jane import camera as capture


@pytest.fixture(autouse=True)
def devices(monkeypatch):
    cap = MagicMock()
    monkeypatch.setattr(capture.cv2, "VideoCapture", Mock(return_value=cap))
    for name in ("namedWindow", "resizeWindow", "imshow", "waitKey", "destroyAllWindows", "getWindowProperty"):
        monkeypatch.setattr(app.cv2, name, Mock(return_value=1))
    return cap


@pytest.fixture
def installed(tmp_path):
    path = tmp_path / "model.task"
    path.write_bytes(b"test double")
    return ["--model", str(path)]


@pytest.mark.parametrize("answer", ["no", "", EOFError()])
def test_consent(monkeypatch, installed, answer):
    monkeypatch.setattr("builtins.input", Mock(side_effect=[answer]))
    assert app.main(installed) == 0
    capture.cv2.VideoCapture.assert_not_called()


def test_missing_model(tmp_path, capsys):
    assert app.main(["--model", str(tmp_path / "absent")]) == 1
    assert "python scripts/download_model.py" in capsys.readouterr().err
    capture.cv2.VideoCapture.assert_not_called()


@pytest.mark.parametrize("failure", ["open", "read", "inference"])
def test_failure_cleanup(monkeypatch, installed, devices, failure):
    engine = MagicMock()
    monkeypatch.setattr("builtins.input", lambda _: "YES")
    monkeypatch.setattr(app, "landmarker", lambda _: engine)
    monkeypatch.setattr(app, "sleep", lambda _: None)
    devices.isOpened.return_value = failure != "open"
    devices.read.return_value = (True, np.zeros((3, 4, 3), np.uint8) if failure == "inference" else None)
    monkeypatch.setattr(app, "observe", Mock(side_effect=RuntimeError("inference failed")))
    assert app.main(installed) == 1
    devices.release.assert_called_once()
    engine.__exit__.assert_called_once()
    if failure != "open":
        app.cv2.destroyAllWindows.assert_called_once()
    if failure == "read":
        assert devices.read.call_count == 10


def test_benchmark(monkeypatch, installed, devices, capsys):
    engine = Mock()
    engine.detect_for_video.return_value.face_landmarks = []
    monkeypatch.setattr(app, "landmarker", lambda _: nullcontext(engine))
    monkeypatch.setattr("builtins.input", lambda _: "YES")
    monkeypatch.setattr(app, "perf_counter", Mock(side_effect=[0, 0, .25, .25, .5, 1, 1]))
    devices.read.return_value = True, np.zeros((80, 120, 3), np.uint8)
    assert app.main(installed + ["--benchmark-seconds", "1"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["resolution"] == [120, 80] and report["frames"] == 2
    assert report["interval_fps"]["mean"] == 4
    assert report["inference_ms"]["samples"] == 2
    devices.release.assert_called_once()
