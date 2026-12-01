from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from jane import telemetry
from jane.config import parse
from jane.face import observe, topology
from jane.geometry import bounds, project
from jane.observation import FrameObservation, Landmark
from jane.overlay import Display, render


@pytest.mark.parametrize("args", [["--width", "0"], ["--camera", "-1"], ["--tracking", "nan"],
                                  ["--benchmark-seconds", "0"], ["--fps", "-1"]])
def test_invalid_options(args):
    with pytest.raises(SystemExit):
        parse(args)


def test_defaults_and_overrides():
    s = parse([])
    assert (s.width, s.height, s.camera, s.fps, s.mirror) == (1280, 720, 0, 30, True)
    assert not parse(["--no-mirror"]).mirror


def test_projection():
    points = [project(Landmark(x, y, z), 10, 20) for x, y, z in
              [(-2, 1, 0), (1, 0, 0), (0, 0, float("nan"))]]
    assert points == [(0, 19), (9, 0), None]
    assert bounds(points) == ((0, 0), (9, 19))
    assert bounds([]) is None


def test_observation_uses_current_frame_only():
    engine = Mock()
    engine.detect_for_video.side_effect = [SimpleNamespace(face_landmarks=[[Landmark(0, 1, 0)]]),
                                           SimpleNamespace(face_landmarks=[])]
    frame = np.full((8, 10, 3), [1, 2, 3], dtype=np.uint8)
    assert observe(engine, frame, 0, 10).face_present
    empty = observe(engine, frame, 1, 11)
    assert empty.landmark_count == 0 and not empty.face_present
    img, ts = engine.detect_for_video.call_args.args
    assert ts == 11 and img.numpy_view()[0, 0].tolist() == [3, 2, 1]


def test_time_and_stats(monkeypatch):
    monkeypatch.setattr(telemetry, "monotonic_ns", lambda: 2_000_000)
    clock = telemetry.Timestamp()
    assert [clock.next() for _ in range(3)] == [2, 3, 4]
    rates = telemetry.LoopRate()
    assert rates.fps is None
    for t in (0, 0):
        rates.complete(t)
        assert rates.fps is None
    rates.complete(1)
    assert rates.fps == 2
    assert telemetry.stats([]) == {"samples": 0}
    assert telemetry.stats([3])["p95"] == 3
    assert telemetry.stats([1, 2, 3]) == pytest.approx(dict(samples=3, mean=2, median=2, p95=2.9))


def test_controls_and_mirror():
    d = Display()
    for key, attr in zip("MLBHF", ("mesh", "landmarks", "box", "hud", "mirror")):
        previous = getattr(d, attr)
        assert not d.key(ord(key))
        assert getattr(d, attr) != previous
    assert d.key(27) and d.key(ord("Q"))
    obs = FrameObservation(0, 1, 201, 201, (Landmark(.25, .75, 0),), 1)
    frame = np.zeros((201, 201, 3), np.uint8)
    d.mirror = True
    d.mesh = True
    result = render(frame, obs, ((-1, 0), (0, 1000)), d, None)
    assert result[150, 150].any() and not result[150, 50].any()
    assert result[:23].any()
    assert len(topology()) > 0
