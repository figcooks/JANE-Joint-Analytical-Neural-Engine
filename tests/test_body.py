from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
import pytest
from jane.config import Settings, parse
from jane.body.detector import detector, vision
from jane.body.engine import Body, Sample
from jane.body.geometry import measure, points
from jane.body.runtime import Runtime
from jane.body.overlay import panel, project, skeleton

P = {11:(200,100),12:(100,100),13:(200,200),14:(100,200),
     15:(300,200),16:(100,300),23:(200,300),24:(100,300)}


def sample(i,p=P):
    return Sample(i,i/10,i/10+.01,tuple(p.items()),(),"ok" if p else "lost")


def test_ground_truth():
    m = measure(P)
    assert m["shoulder.width_px"] == 100
    assert m["shoulder.x_px"] == m["hip.x_px"] == 150
    assert m["torso.y"] == m["left.lift"] == 2
    assert m["torso.lean_deg"] == m["torso.alignment_deg"] == 0
    assert m["left.elbow_deg"] == 90 and m["right.elbow_deg"] == 180
    assert m["difference.elbow_deg"] == -90
    assert m["left.wrist_x"] == 1 and m["left.wrist_y"] == -1
    assert m["right.fore_deg"] == -90 and m["left.raise_deg"] == 0
    assert measure(P|{11:(200,200)})["shoulder.tilt_deg"] == 45
    assert measure(P|{23:(0,300),24:(-100,300)})["torso.lean_deg"] == 45
    moved = measure({i:(2*x+10,2*y-5) for i,(x,y) in P.items()})
    for k in m:
        if not k.endswith("_px"):
            assert moved[k] == pytest.approx(m[k])


@pytest.mark.parametrize("missing",[23,24,13,15,11])
def test_partial(missing):
    m = measure({i:p for i,p in P.items() if i!=missing})
    assert m["right.elbow_deg"] == 180
    if missing in (23,24):
        assert "torso.y" not in m and "left.elbow_deg" in m
    else:
        assert "left.elbow_deg" not in m
    if missing==15:
        assert "left.raise_deg" in m
    if missing==13:
        assert "left.wrist_x" in m


@pytest.mark.parametrize("field",["visibility","presence","x","y"])
def test_quality(field):
    raw = [SimpleNamespace(x=.5,y=.5,visibility=.9,presence=.9) for _ in range(33)]
    setattr(raw[11],field,float("nan") if field in "xy" else .1)
    p,_ = points(raw,201,101,Settings())
    assert 11 not in p and p[12]==(100,50)


def test_time():
    b = Body()
    assert b.accept(sample(2))
    assert not b.accept(sample(2)) and not b.accept(sample(1))
    assert b.state(.22,2)=="fresh" and b.state(.24,3)=="cached"
    assert len(b.history)==1 and b.state(.5,4)=="stale" and not b.raw
    assert not b.accept(sample(6,{}))
    assert b.state(.63,6)=="unavailable"
    assert b.accept(sample(7)) and not b.velocity


def test_calibration_events_and_recovery():
    b = Body()
    b.calibrate(0)
    for i in range(52):
        b.accept(sample(i))
    assert b.refs["left.elbow_deg"]==90
    raised = P|{15:(200,300)}
    for i in range(52,61):
        b.accept(sample(i,raised))
    assert b.events["left.elbow_deg"]==1
    for i in range(61,71):
        b.accept(sample(i))
    assert "left.elbow_deg" not in b.active and b.completed
    b.accept(sample(80,raised))
    assert not b.velocity and not b.active
    b.calibrate(9)
    b.accept(sample(91))
    b.finish(15)
    assert b.refs["left.elbow_deg"]==90


def test_partial_calibration():
    b = Body()
    b.calibrate(0)
    for i in range(51):
        b.accept(sample(i,{k:v for k,v in P.items() if k<23}))
    assert "left.elbow_deg" in b.refs and "torso.y" not in b.refs


def test_optional_and_cleanup(tmp_path,monkeypatch):
    with detector(Settings()) as model:
        assert model is None
    path = tmp_path/"pose.task"
    s = Settings(body=True,body_model=path)
    with detector(s) as model:
        assert model is None
    path.write_bytes(b"fake")
    fake = Mock()
    monkeypatch.setattr(vision.PoseLandmarker,"create_from_options",lambda _:fake)
    with pytest.raises(RuntimeError), detector(s):
        raise RuntimeError()
    fake.close.assert_called_once()


def test_failure_and_display():
    r = Runtime(Settings(),Mock())
    r.model.detect_for_video.side_effect = RuntimeError()
    image = np.zeros((400,400,3),np.uint8)
    assert r.update(image,0,0,1)=="unavailable" and r.model is None
    r = Runtime(Settings(),Mock())
    assert r.body.accept(sample(1))
    skeleton(image,r,"fresh",True)
    assert image.any() and project((10,20),400,True)==(389,20)
    r.key("0",0)
    assert panel(r,"fresh",.12).shape[0]>400


def test_cli():
    assert parse(["--body"]).body and not parse(["--no-body"]).body
    with pytest.raises(SystemExit):
        parse(["--body-hz","nan"])


def test_preview_shared_capture_and_shutdown(monkeypatch,tmp_path):
    from jane import app
    for name in ("namedWindow","resizeWindow","imshow","getWindowProperty"):
        monkeypatch.setattr(app.cv2,name,Mock(return_value=1))
    monkeypatch.setattr(app.cv2,"waitKey",Mock(side_effect=[-1,ord("q")]))
    cap,face,pose = Mock(),Mock(),Mock()
    cap.read.return_value = True,np.zeros((360,640,3),np.uint8)
    face.detect_for_video.return_value.face_landmarks = []
    pose.detect_for_video.return_value.pose_landmarks = []
    path = tmp_path/"model"
    path.write_bytes(b"test")
    monkeypatch.setattr(vision.PoseLandmarker,"create_from_options",lambda _:pose)
    monkeypatch.setattr(app,"perf_counter_ns",lambda:1000000000)
    app.preview(cap,face,Settings(body=True,body_model=path))
    assert cap.read.call_count == face.detect_for_video.call_count == 2
    pose.detect_for_video.assert_called_once()
    pose.close.assert_called_once()


def test_gap_and_debounce():
    b = Body()
    b.refs["left.elbow_deg"] = 90
    b.accept(sample(0))
    b.accept(sample(1,P|{15:(200,300)}))
    assert not b.events
    b.interrupt()
    assert b.state(.12,2)=="unavailable"
    b.accept(sample(2))
    assert not b.velocity
