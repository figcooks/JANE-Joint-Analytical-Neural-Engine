from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
import pytest
from jane.config import parse, Settings
from jane.dashboard import Dashboard,fit,place
from jane.overlay import Display
from jane.facial.events import Events
from jane.body.engine import Sample
from jane.body.geometry import points
from jane.body.overlay import torso
from jane.body.runtime import Runtime
from jane.profile import Profile,current,timed


@pytest.mark.parametrize("w,h",[(1280,720),(1600,900),(1920,1080),(1024,768)])
def test_canvas(w,h):
    dash = Dashboard(w,h)
    obs = SimpleNamespace(face_present=False,frame_width=640,frame_height=480,
                          inference_ms=0,landmark_count=0)
    src = np.full((480,640,3),255,np.uint8)
    image = dash.compose(src,obs,30,Display(),1,1,(None,)*6,"off")
    assert image.shape==(h,w,3)
    assert fit(640,480,1440,810)==(180,0,1080,810)
    assert dash.canvas[400,720].min()==255
    assert dash.canvas[400,50].max()<50
    assert dash.canvas[400,1700].max()<50


def test_mirror_and_letterbox():
    src = np.zeros((100,200,3),np.uint8)
    src[48:53,18:23] = 255
    dst = np.empty((400,400,3),np.uint8)
    place(dst,src[:,::-1])
    assert dst[200,359].min()==255
    assert dst[200,40].max()==0


def test_resolution_and_controls():
    s = parse(["--capture-width","1920","--capture-height","1080","--display-width","1280",
               "--display-height","720","--fullscreen","--no-body-window"])
    assert (s.width,s.height,s.display_width,s.display_height)==(1920,1080,1280,720)
    assert s.fullscreen and not s.body_window
    assert parse([]).display_width==1920 and parse([]).width==1280
    d = Display()
    for page in (1,2,3,0):
        assert not d.key(9) and d.graph_page==page
    with pytest.raises(SystemExit):
        parse(["--display-height","0"])


def test_hip_fluctuation():
    r = Runtime(Settings(),None)
    raw = [SimpleNamespace(x=.5,y=.5,visibility=.9,presence=.9) for _ in range(33)]
    for i,xy in {11:(.7,.3),12:(.3,.3),23:(.7,.8),24:(.3,.8)}.items():
        raw[i].x,raw[i].y = xy
    for n,v in enumerate((.51,.49,.51)):
        raw[23].visibility = v
        p,q = points(raw,801,601,Settings())
        r.body.accept(Sample(n,n/10,n/10+.01,tuple(p.items()),tuple(q.items()),"ok"))
        assert "shoulder.tilt_deg" in r.body.raw
        assert ("torso.lean_deg" in r.body.raw)==(v>.5)
        if v<.5:
            assert "low visibility" in q[23] and "L hip" in torso(r,"fresh")
    assert "torso.lean_deg" not in r.body.velocity


def test_event_semantics():
    e = Events(100)
    for t in (0,120):
        e.update(t,{"jaw":(2,1)})
    assert e.candidates["jaw"][2] and not e.total and e.last is None
    e.update(200,{"jaw":(0,1)})
    assert not e.candidates and e.total==1 and e.last.end_ms==200


def test_stage_metrics_and_reset():
    p = Profile()
    token = current.set(p)
    try:
        assert timed("stage",lambda:42)==42
        report = p.report()["stage"]
        assert report["max"]>=report["median"]>=0
    finally:
        current.reset(token)


def test_recovery_requires_two_distinct_hip_samples():
    r = Runtime(Settings(),None)
    for t,visible,expected in [(0,False,False),(.1,True,False),(.2,False,False),
                               (.3,True,False),(.4,True,True)]:
        p = {11:(1,2),24:(3,4)}
        if visible:
            p[23] = (1,4)
        r.filter_hips(p,{23:"",24:""},t)
        assert (23 in p)==expected and 11 in p and 24 in p


def test_scale_changes_do_not_trigger_articulation():
    from test_facial import FacialEngine,calibrate,frame,pose
    engine = FacialEngine(Settings(facial_seconds=.5))
    calibrate(engine)
    for i in range(60):
        engine.update(frame(550+30*i,scale=110+4*min(i,60-i)),pose())
    assert not engine.events.total and not engine.events.candidates


def test_cache_and_camera_isolation():
    d = Dashboard(1280,720)
    d.refresh = Mock()
    frame = np.zeros((720,1280,3),np.uint8)
    obs = SimpleNamespace(face_present=False,frame_width=1280,frame_height=720,
                          inference_ms=0,landmark_count=0)
    for t in (1,1.02,1.04,1.12):
        d.compose(frame,obs,30,Display(),t,t,(None,)*6,"off")
    assert d.refresh.call_count==2
    assert not d.canvas[54:864,:1440].any()


def test_full_hd_fallback_and_hidden_panel(monkeypatch):
    from jane import app
    from jane.observation import FrameObservation
    cap = Mock()
    cap.read.side_effect = [(False,None)]*3+[(True,np.zeros((720,1280,3),np.uint8))]
    monkeypatch.setattr(app,"sleep",lambda _:None)
    monkeypatch.setattr(app.cv2,"waitKey",lambda _:ord("q"))
    monkeypatch.setattr(app.cv2,"imshow",Mock())
    monkeypatch.setattr(app.body_overlay,"panel",Mock(side_effect=AssertionError))
    monkeypatch.setattr(app,"observe",lambda *args:FrameObservation(0,1,1280,720,(),1))
    s = Settings(width=1920,height=1080,display_width=1920,display_height=1080,
                 body=True,body_window=False)
    app.run_preview(cap,Mock(),s,Runtime(s,None))
    cap.set.assert_any_call(app.cv2.CAP_PROP_FRAME_WIDTH,1280)
    cap.set.assert_any_call(app.cv2.CAP_PROP_FRAME_HEIGHT,720)
    assert app.cv2.imshow.call_args.args[1].shape==(1080,1920,3)


def test_clean_mode_skips_panels():
    d = Dashboard(640,360)
    d.refresh = Mock(side_effect=AssertionError)
    display = Display()
    display.key(32)
    d.compose(np.zeros((720,1280,3),np.uint8),None,0,display,0,0,(),"")
    display.key(32)
    assert not display.clean


def test_antialiased_text_respects_panel_bounds_and_bgr():
    from jane.typography import write
    image = np.zeros((60,240,3),np.uint8)
    write(image[:,20:220],"Shoulder tilt +12.5",5,32,155,(255,0,0),19)
    assert not image[:,:25].any() and not image[:,180:].any()
    assert not image[:,:,1:].any()
    assert len(np.unique(image[:,:,0])) > 8
    write(image,"Clipped safely",-8,2,90,(255,255,255))
