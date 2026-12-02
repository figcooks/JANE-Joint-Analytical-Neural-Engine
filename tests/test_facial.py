from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from jane.config import Settings, parse
from jane.facial.blendshapes import coefficients
from jane.facial.engine import FacialEngine
from jane.facial.events import Events
from jane.facial.geometry import ANCHORS, JAW, LEFT_BROW, RIGHT_BROW, measure, reference
from jane.facial.overlay import draw
from jane.observation import FrameObservation, Landmark
from jane.overlay import Display
from test_spatial import rotation


def frame(t=0, left=0, right=0, opening=0, stretch=0, chin=(0,0), corner=0,
          shift=(480,260), scale=180, roll=0, size=(1280,720), noise=0):
    points = dict(zip(ANCHORS,((-0.5,0),(0.5,0))))
    for i,k in enumerate(LEFT_BROW):
        points[k] = (.47-.07*i,-.14-left)
    for i,k in enumerate(RIGHT_BROW):
        points[k] = (-.47+.07*i,-.11-right)
    points.update({61:(-.24-stretch/2,.48),291:(.24+stretch/2,.48-corner),
                   0:(0,.46-opening/2),17:(0,.50+opening/2)})
    for i,(a,b) in enumerate(((82,87),(13,14),(312,317))):
        x = (i-1)*.09
        points[a],points[b] = (x,.48-opening/2),(x,.48+opening/2)
    for i,k in enumerate(JAW):
        points[k] = ((i-3)*.08+chin[0], .86-abs(i-3)*.025+chin[1])
    landmarks = [Landmark(float("nan"),0,0)]*478
    a = np.radians(roll)
    rot = np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
    rng = np.random.default_rng(t+10000)
    for k,p in points.items():
        x,y = (rot @ p)*scale + shift + rng.normal(0,noise,2)
        landmarks[k] = Landmark(x/size[0],y/size[1],0)
    return FrameObservation(0,t,*size,tuple(landmarks),0)


def pose(yaw=0,pitch=0, issue=None):
    return SimpleNamespace(pose=SimpleNamespace(rotation=rotation(yaw,pitch),
                                               calibration_issue=issue,quality="DEGRADED"))


def invalid(obs,index):
    points = list(obs.landmarks)
    points[index] = Landmark(float("inf"),0,0)
    return replace(obs,landmarks=tuple(points))


def calibrate(engine, missing=None, noise=.35):
    engine.cal.start(0)
    for t in range(0,501,25):
        obs = frame(t,noise=noise)
        if missing is not None:
            obs = invalid(obs,missing)
        engine.update(obs,pose())


@pytest.mark.parametrize("kwargs",[
    {},{"size":(960,540),"shift":(390,220)},{"scale":110},
    {"roll":-35},{"shift":(700,340),"roll":21,"scale":225},
])
def test_face_local_similarity_invariance(kwargs):
    obs = frame(left=.03,right=-.02,opening=.12,stretch=.1,chin=(.03,.04),corner=.02,**kwargs)
    ref = reference(obs)
    assert measure(obs,ref,"left_brow")[1]["height"] == pytest.approx(.17)
    assert measure(obs,ref,"right_brow")[1]["height"] == pytest.approx(.09)
    mouth = measure(obs,ref,"mouth")[1]
    assert mouth["mar"] == pytest.approx(.12/.58)
    assert mouth["left_y"] == pytest.approx(.46)
    assert mouth["upper"] == pytest.approx(.40)
    assert mouth["lower"] == pytest.approx(.56)
    assert measure(obs,ref,"jaw")[1] == pytest.approx({"chin_x":.03,"chin_y":.90})


def test_closed_mouth_and_degenerate_regions():
    obs = frame()
    measured = measure(obs,reference(obs),"mouth")[1]
    assert measured["mar"] == pytest.approx(0)
    assert measured["lip_thickness"] == pytest.approx(.02)
    bad = frame(stretch=-.48)
    assert measure(bad,reference(bad),"mouth") is None
    assert reference(invalid(obs,33)) is None
    assert reference(replace(obs,landmarks=())) is None
    assert reference(frame(scale=2)) is None
    corners_only = measure(invalid(obs,13),reference(obs),"mouth")[1]
    assert corners_only["width"] == pytest.approx(.48)
    assert "mar" not in corners_only and "opening" not in corners_only
    assert measure(invalid(obs,152),reference(obs),"jaw") is None
    assert measure(invalid(obs,336),reference(obs),"left_brow") is None


def test_region_calibration_and_neutral_asymmetry(capsys):
    engine = FacialEngine(Settings(facial_seconds=.5,facial_diagnostics=True))
    calibrate(engine)
    assert set(engine.cal.profiles)=={"left_brow","right_brow","mouth","jaw"}
    assert all(status=="CALIBRATED" for status in engine.cal.status.values())
    neutral = engine.update(frame(550),pose())
    assert abs(neutral.brow_asymmetry)<.006
    result = engine.update(frame(620,left=.07,opening=.12,chin=(.03,.09)),pose())
    assert result.brow_asymmetry>.035
    assert result.regions["jaw"].magnitude>.08
    assert result.regions["mouth"].velocity["opening"]>0
    old_jaw = engine.cal.profiles["jaw"]
    engine.cal.start(650)
    for t in range(650,1151,25):
        engine.update(invalid(frame(t),152),pose())
    assert engine.cal.profiles["jaw"] is old_jaw
    assert "kept reference" in engine.cal.status["jaw"]
    assert "invalid region geometry" in capsys.readouterr().err


def test_partial_pose_and_tracking():
    engine = FacialEngine(Settings(facial_seconds=.5))
    calibrate(engine, missing=336)
    assert "left_brow" not in engine.cal.profiles
    assert len(engine.cal.profiles)==3
    tilted = engine.update(frame(540,opening=.1),pose(29,20))
    assert tilted.regions["mouth"].raw["mar"]>0
    assert "left_y" not in tilted.regions["mouth"].raw
    assert tilted.regions["jaw"].quality=="UNAVAILABLE"
    assert tilted.brow_asymmetry is None
    unsupported = engine.update(frame(580),pose(issue="poor support"))
    assert unsupported.pose_status=="POSE LIMITED"
    assert unsupported.regions["mouth"].velocity is None
    engine.update(replace(frame(610),landmarks=()),None)
    recovered = engine.update(frame(650),pose())
    assert recovered.regions["mouth"].velocity is None


def test_timeout_and_tracking_interruption():
    engine = FacialEngine(Settings(facial_seconds=.5))
    engine.cal.start(0)
    for t in range(0,401,25):
        engine.update(frame(t),pose())
    engine.update(replace(frame(425),landmarks=()))
    engine.update(frame(500),pose())
    assert not engine.cal.profiles
    assert all("tracking interrupted" in status for status in engine.cal.status.values())


def test_2d_mode_variable_intervals_and_nonmonotonic_time():
    engine = FacialEngine(Settings(spatial=False,facial_smoothing_ms=100))
    engine.update(frame(0))
    first = engine.update(frame(50,left=.1))
    assert first.pose_status=="2D ONLY" and first.brow_asymmetry is None
    assert first.regions["left_brow"].smooth["height"] == pytest.approx(.14+.1*(1-np.exp(-.5)))
    second = engine.update(frame(150,left=.1))
    assert second.regions["left_brow"].smooth["height"] == pytest.approx(.14+.1*(1-np.exp(-1.5)))
    for stamp in (150,140):
        assert engine.update(frame(stamp)).regions["mouth"].reason=="invalid timestamp"
    assert engine.update(frame(400)).regions["mouth"].velocity is None


def test_events_hysteresis_and_invalidating_pending_movement():
    events = Events(150)
    for i,t in enumerate((0,80,160,220,240,260)):
        v = .5 if i<3 else .08 if i==3 else 0
        events.update(t,{"A":(v,.1),"B":(v,.1),"C":(0,.1)})
    assert [(event.label,event.start_ms,event.end_ms) for event in events.completed] == [
        ("A",0,240),("B",0,240)]
    events.update(300,{"C":(1,.1)})
    events.update(450,{"C":(1,.1)})
    events.update(460,{})
    events.update(480,{"C":(0,.1)})
    assert len(events.completed)==2


def test_blendshape_name_mapping_and_single_inference():
    from jane.face import observe
    cats = [SimpleNamespace(category_name=name,score=score) for name,score in
            (("mouthPressRight",.7),("jawOpen",.5),("ignored",.9),("mouthPressLeft",float("nan")))]
    model = Mock()
    model.detect_for_video.return_value = SimpleNamespace(face_landmarks=[frame().landmarks],
                                                         face_blendshapes=[cats])
    result = observe(model,np.zeros((720,1280,3),np.uint8),0,1)
    reading = FacialEngine(Settings(spatial=False)).update(result)
    assert reading.blendshapes=={"mouthPressRight":.7,"jawOpen":.5}
    assert reading.regions["mouth"].raw is not None
    model.detect_for_video.assert_called_once()
    assert coefficients(SimpleNamespace(face_blendshapes=[]))==()


def test_hud_band_and_controls():
    engine = FacialEngine(Settings(spatial=False))
    reading = engine.update(frame())
    d = Display()
    img = np.zeros((240,320,3),np.uint8)
    assert draw(img,engine,reading,d) is img
    for key in "k12vyj":
        assert not d.key(ord(key))
    hud = draw(img,engine,reading,d)
    assert hud.shape == img.shape
    assert hud[-5:,80:240].any()


@pytest.mark.parametrize("show_hud",[False,True])
def test_history_key_keeps_graph_in_720p_window(monkeypatch,show_hud):
    import cv2
    from jane.facial import overlay

    engine = FacialEngine(Settings(spatial=False))
    engine.update(frame(0))
    reading = engine.update(frame(33,opening=.1))
    display = Display(facial_hud=show_hud)
    image = np.zeros((720,1280,3),np.uint8)
    graph = Mock(wraps=overlay._graph)
    monkeypatch.setattr(overlay,"_graph",graph)
    display.key(ord("1"))
    output = draw(image,engine,reading,display)
    graph.assert_called_once()
    assert output.shape == image.shape
    graph_region = output[-120:,output.shape[1]//2:]
    assert np.any(cv2.inRange(graph_region,(0,110,180),(120,245,255)))
    display.key(ord("1"))
    graph.reset_mock()
    draw(image,engine,reading,display)
    graph.assert_not_called()


@pytest.mark.parametrize("args",[["--facial-gap-ms","0"],["--facial-smoothing-ms","nan"],
                                  ["--facial-samples","4097"],["--facial-neutral-angle","25"]])
def test_cli(args):
    with pytest.raises(SystemExit):
        parse(args)


def test_facial_cli_disabling():
    settings = parse(["--no-facial","--no-blendshapes"])
    assert not settings.facial and not settings.blendshapes


def test_missing_corner_preserves_opening():
    engine = FacialEngine(Settings(facial_seconds=.5))
    calibrate(engine)
    r = engine.update(invalid(frame(550,opening=.1),61),pose()).regions["mouth"]
    assert r.quality=="DEGRADED" and r.raw["opening"]==pytest.approx(.1)
    assert "mar" not in r.raw and "left_y" not in r.delta and r.magnitude is None


def test_lip_thickness_dropout_preserves_opening_and_corner_deltas():
    engine = FacialEngine(Settings(facial_seconds=.5))
    calibrate(engine)
    obs = frame(650,opening=.10,corner=.04)
    points = list(obs.landmarks)
    points[0] = replace(points[0],y=points[13].y+.02)
    mouth = engine.update(replace(obs,landmarks=tuple(points)),pose()).regions["mouth"]
    assert mouth.raw["mar"] == pytest.approx(.10/.48)
    assert mouth.delta["left_y"] < -.02
    assert mouth.reason == "lip thickness unavailable"
    assert "lip_thickness" not in mouth.raw


def test_jaw_deltas_survive_partial_contour_and_render_in_compact_hud():
    from jane.facial.overlay import _rows

    engine = FacialEngine(Settings(facial_seconds=.5))
    calibrate(engine)
    obs = invalid(frame(720,chin=(.04,.09)),149)
    reading = engine.update(obs,pose())
    assert reading.regions["jaw"].delta["chin_y"] > .08
    assert reading.regions["jaw"].delta["chin_x"] > .035
    lines = _rows(engine,reading,expanded=False,blend=False)
    assert any(line.startswith("Jaw opening change +0.0") for line in lines)
    assert any(line.startswith("Corner L change") for line in lines)
    assert any("Thickness change" in line for line in lines)


def test_bounded_history_and_no_gap_derivative():
    engine=FacialEngine(Settings(spatial=False,facial_graph_seconds=.12))
    for t in range(0,501,25):
        engine.update(frame(t))
    assert len(engine.history)<=5
    result=engine.update(frame(900,left=.12))
    assert result.regions["left_brow"].velocity is None
    assert result.regions["left_brow"].smooth["height"]==pytest.approx(.26)


def test_synthetic_facial_benchmark():
    from time import perf_counter_ns
    from jane.telemetry import stats

    engine = FacialEngine(Settings(facial_seconds=.5))
    calibrate(engine)
    templates = [frame(t=i,noise=.35,left=.06*(i%20)/20,
                       opening=.10*(i%40)/40,roll=i%21-10) for i in range(120)]
    spatial = pose()
    times = []
    for i in range(1230):
        obs = replace(templates[i%120],timestamp_ms=550+i*33)
        start = perf_counter_ns()
        result = engine.update(obs,spatial)
        elapsed = (perf_counter_ns()-start)/1e6
        if i>=30:
            times.append(elapsed)
        assert all(region.raw is not None for region in result.regions.values())
    print("synthetic facial update ms",stats(times))


def test_contours_match_installed_topology():
    from mediapipe.tasks.python.vision import FaceLandmarksConnections as topology
    from jane.facial.geometry import INNER_LIP, OUTER_LIP

    for paths,edges in (
        ((LEFT_BROW,),topology.FACE_LANDMARKS_LEFT_EYEBROW),
        ((RIGHT_BROW,),topology.FACE_LANDMARKS_RIGHT_EYEBROW),
        ((INNER_LIP,OUTER_LIP),topology.FACE_LANDMARKS_LIPS),
        ((JAW,),topology.FACE_LANDMARKS_FACE_OVAL),
    ):
        expected = {frozenset((edge.start,edge.end)) for edge in edges}
        assert all(frozenset(pair) in expected for path in paths for pair in zip(path,path[1:]))


def test_preview_reports_facial_benchmark_from_one_inference(monkeypatch,capsys):
    import json
    from jane import app
    cap,model = Mock(),Mock()
    cap.read.return_value = True,np.full((480,640,3),100,np.uint8)
    model.detect_for_video.return_value = SimpleNamespace(
        face_landmarks=[frame(size=(640,480),shift=(320,130),scale=120).landmarks])
    monkeypatch.setattr(app.cv2,"imshow",Mock())
    monkeypatch.setattr(app.cv2,"waitKey",lambda _: ord("q"))
    app.preview(cap,model,Settings(spatial=False,benchmark_seconds=30))
    report = json.loads(capsys.readouterr().out)
    model.detect_for_video.assert_called_once()
    assert report["facial_ms"]["samples"] == 1
    assert set(report["facial_region_counts"].values()) == {1}
    assert set(report["facial_region_invalid_rates"].values()) == {0}
