from dataclasses import replace
from math import nan, inf
from unittest.mock import Mock

import pytest
from mediapipe.tasks.python.vision import FaceLandmarksConnections as Topology

from jane.blink import BlinkDetector
from jane.calibration import Calibration
from jane.config import Settings, parse
from jane.eyes import LEFT, RIGHT, extract
from jane.iris import relative, direction
from jane.observation import FrameObservation, Landmark
from jane.ocular import OcularEngine
from jane.signals import RollingSignalBuffer


def frame(t=0, ears=(.3,.28), iris=(.5,.5), size=(1280,720)):
    w,h = size
    points = [Landmark(.5,.5,0)] * 478
    for indices,x,ear in zip((LEFT,RIGHT),(220,100),ears):
        width = 40
        gap = width*ear
        cx,cy = iris[0]*width, (iris[1]-.5)*gap
        six = [(0,0),(12,-gap/2),(28,-gap/2),(40,0),(28,gap/2),(12,gap/2)]
        rim = [(cx,cy),(cx+2,cy),(cx,cy-2),(cx-2,cy),(cx,cy+2)]
        for index,(dx,dy) in zip(indices.six+indices.iris,six+rim):
            points[index] = Landmark((x+dx)/w,(130+dy)/h,0)
    return FrameObservation(0,t,w,h,tuple(points),0)


@pytest.mark.parametrize("indices,name",[(LEFT,"LEFT"),(RIGHT,"RIGHT")])
def test_installed_topology(indices,name):
    for suffix,ring in [("EYE",indices.contour),("IRIS",indices.iris[1:])]:
        edges = getattr(Topology,f"FACE_LANDMARKS_{name}_{suffix}")
        assert {frozenset((a,b)) for a,b in zip(ring,ring[1:]+ring[:1])} == {
            frozenset((e.start,e.end)) for e in edges}


@pytest.mark.parametrize("size",[(1280,720),(640,480),(360,900)])
def test_geometry(size):
    f = frame(size=size)
    eye = extract(f,LEFT)
    assert eye.ear == pytest.approx(.3)
    assert relative(eye,.2) == pytest.approx((0,0))
    closed = extract(frame(ears=(0,.3),size=size),LEFT)
    assert closed.ear == 0 and relative(closed,.2) is None


@pytest.mark.parametrize("bad",[nan,inf,-1])
def test_invalid_geometry(bad):
    f = frame()
    points = list(f.landmarks)
    points[362] = Landmark(bad,0,0)
    assert extract(replace(f,landmarks=tuple(points)),LEFT) is None
    points[362] = points[263]
    assert extract(replace(f,landmarks=tuple(points)),LEFT) is None
    assert extract(replace(f,landmarks=()),LEFT) is None
    assert extract(f,replace(LEFT,six=(-1,)*6)) is None


@pytest.mark.parametrize("pos,label,mirrored",[((.75,.5),"IMAGE RIGHT","IMAGE LEFT"),
                                             ((.5,.2),"UP","UP"),((.5,.5),"CENTER","CENTER")])
def test_iris(pos,label,mirrored):
    xy = relative(extract(frame(iris=pos),LEFT),.2)
    assert xy == pytest.approx((pos[0]-.5,pos[1]-.5))
    assert direction(xy)==label and direction(xy,True)==mirrored


def test_events():
    b = BlinkDetector(Settings())
    def step(t,left=.3,right=.3):
        return b.update(t,(left,right),(.17,.17))
    step(0)
    step(30,.1,.1)
    step(79,.18,.18)
    event = step(110)
    assert (event.kind,event.start,event.end,event.duration)==("BLINK",30,110,80)
    step(135)
    step(175,.1,.1)
    step(200)
    assert b.total==1
    step(240,.1,.1)
    step(320)
    assert b.total==2 and b.bpm==2
    step(350,.1,.3)
    assert step(430).kind=="LEFT"
    step(460,.1,.1)
    for t in (560,660,760,860):
        step(t,.1,.1)
    assert step(970).kind=="PROLONGED" and b.total==2
    step(61000)
    assert b.bpm==0
    b.reset()
    assert b.total==b.prolonged==0 and b.unilateral==[0,0]


@pytest.mark.parametrize("interruption",["loss","gap","backwards","dim"])
def test_reacquisition(interruption):
    engine = OcularEngine(Settings())
    engine.update(frame())
    engine.update(frame(40,(.1,.1)))
    if interruption=="loss":
        result = engine.update(replace(frame(90),landmarks=()))
    elif interruption=="dim":
        result = engine.update(frame(90),dim=True)
    elif interruption=="backwards":
        result = engine.update(frame(10))
    else:
        result = engine.update(frame(300,(.1,.1)))
    if interruption!="gap":
        assert result.combined_ear is None
    engine.update(frame(350))
    assert engine.blinks.total==0


def test_calibration():
    c = Calibration(Settings(calibration_seconds=1))
    c.start(0)
    for t in range(0,1001,50):
        c.update(t, (.9,.95) if t==200 else (.01,.01) if t==300 else (.3,.4))
    assert c.reference == pytest.approx((.3,.4))
    assert c.thresholds()==pytest.approx((.195,.26))
    c.start(2000)
    c.update(3000,(nan,inf))
    assert not c.reference and c.status.startswith("FAILED")


def test_temporal():
    s = RollingSignalBuffer(100,.5,maxlen=3)
    for t,v in [(0,1),(50,3),(100,3),(150,5)]:
        s.add(t,v)
    assert s.ema==3.75 and s.velocity==40 and len(s.samples)==3
    assert s.summary()==pytest.approx((11/3,3))
    s.add(200,None)
    assert s.ema is None and s.velocity is None
    s.add(200,1)
    assert not s.samples


def test_motion_and_calibrated_openness():
    engine = OcularEngine(Settings())
    engine.cal.reference=(.3,.28)
    engine.update(frame())
    sample=engine.update(frame(50,iris=(.6,.5)))
    eye=sample.eyes[0]
    assert eye.velocity==pytest.approx(2)
    assert eye.magnitude==pytest.approx(.1)
    assert eye.openness==pytest.approx(1)
    assert eye.stability==pytest.approx(.05)
    assert sample.combined_ear==pytest.approx(.29)


@pytest.mark.parametrize("args",[["--ear-alpha","nan"],["--ear-alpha","1.1"],
                                  ["--graph-seconds","0"],["--prolonged-ms","30"],
                                  ["--hysteresis",".95"]])
def test_options(args):
    with pytest.raises(SystemExit):
        parse(args)


def test_preview_uses_one_inference(monkeypatch):
    import numpy as np
    from jane import app
    cap,model=Mock(),Mock()
    cap.read.return_value=(True,np.full((240,320,3),100,np.uint8))
    model.detect_for_video.return_value.face_landmarks=[frame(size=(320,240)).landmarks]
    monkeypatch.setattr(app.cv2,"waitKey",lambda _:ord("q"))
    show=Mock()
    monkeypatch.setattr(app.cv2,"imshow",show)
    app.preview(cap,model,Settings())
    model.detect_for_video.assert_called_once()
    show.assert_called_once()
    assert show.call_args.args[1].shape==(240,320,3)
