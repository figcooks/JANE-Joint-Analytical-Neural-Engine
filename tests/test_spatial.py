from dataclasses import replace

import cv2
import numpy as np
import pytest

from jane.config import Settings, parse
from jane.ocular import OcularEngine
from jane.observation import FrameObservation, Landmark
from jane.spatial.calibration import NeutralCalibration
from jane.spatial.engine import SpatialEngine
from jane.spatial.events import Events
from jane.spatial.landmarks import INDICES, MODEL
from jane.spatial.pose import camera, estimate
from jane.spatial.rotations import angles, interpolate, log_vector


def rotation(yaw=0,pitch=0,roll=0):
    x,y,z = np.eye(3)
    def turn(axis,degrees):
        return cv2.Rodrigues(axis*np.radians(degrees))[0]
    return turn(z,roll) @ turn(y,yaw) @ turn(x,pitch)


def observation(t=0,r=None,translation=(0.,0.,55.),noise=0,outlier=False):
    r = np.eye(3) if r is None else r
    k = camera(1280,720,60)
    pts = cv2.projectPoints(MODEL,log_vector(r),np.array(translation,dtype=float),k,None)[0].reshape(-1,2)
    pts += np.random.default_rng(42).normal(0,noise,pts.shape)
    if outlier:
        pts[3] += [55,-70]
    landmarks = [Landmark(.5,.5,0)]*478
    for index,(x,y) in zip(INDICES,pts):
        landmarks[index] = Landmark(x/1280,y/720,0)
    return FrameObservation(0,t,1280,720,tuple(landmarks),0.)


@pytest.mark.parametrize("width,height",[(640,480),(1280,720)])
def test_camera(width,height):
    k=camera(width,height,90)
    assert k[0,0]==pytest.approx(width/2)
    assert k[1,2]==(height-1)/2
    assert camera(width,height,90,(400,405,310,200))[1,1]==405
    with pytest.raises(ValueError):
        camera(width,height,180)
    with pytest.raises(ValueError):
        camera(width,height,60,(-1,1,0,0))


@pytest.mark.parametrize("args", [["--intrinsics","0","2","0","0"],["--fov","nan"],
                                  ["--distortion","1"],["--min-points","14"],["--move-exit","16"]])
def test_cli(args):
    with pytest.raises(SystemExit):
        parse(args)


@pytest.mark.parametrize("triple",[(0,0,0),(20,0,0),(-20,0,0),(0,15,0),(0,-15,0),
                                    (0,0,25),(0,0,-25),(-22,12,17)])
@pytest.mark.parametrize("method",["ransac","iterative"])
def test_pose(triple,method):
    r=rotation(*triple)
    p=estimate(observation(r=r,translation=(2,-3,65)),Settings(pose_method=method))
    assert p.quality=="VALID" and p.count==p.inliers==13
    assert angles(p.rotation)==pytest.approx(triple,abs=1e-5)
    assert p.translation==pytest.approx((2,-3,65),abs=1e-5)
    assert np.linalg.det(p.rotation)==pytest.approx(1)
    assert p.rotation.T @ p.rotation==pytest.approx(np.eye(3),abs=1e-10)
    assert p.rmse<1e-5


def test_outlier_and_rejections(monkeypatch):
    s=Settings()
    obs=observation(r=rotation(10,5,2),noise=.35,outlier=True)
    pose=estimate(obs,s)
    assert pose.quality=="DEGRADED" and pose.inliers<pose.count
    assert angles(pose.rotation)==pytest.approx((10,5,2),abs=1)
    assert estimate(obs,replace(s,pose_method="iterative",max_reprojection=.1)) is None
    assert estimate(replace(obs,landmarks=()),s) is None
    assert estimate(replace(obs,landmarks=(Landmark(.5,.5,0),)*478),s) is None
    monkeypatch.setattr(cv2,"solvePnPRansac",lambda *a,**kw:(False,None,None,None))
    assert estimate(obs,s) is None


@pytest.mark.parametrize("z",[-100,np.nan])
def test_bad_depth(monkeypatch,z):
    monkeypatch.setattr(cv2,"solvePnPRefineLM",lambda *a:(np.zeros(3),np.array([0,0,z])))
    assert estimate(observation(),Settings()) is None


@pytest.mark.parametrize("yaw",[90,-90])
def test_lock_and_wrap(yaw):
    r=rotation(yaw,12,17)
    assert rotation(*angles(r))==pytest.approx(r,abs=1e-8)
    mid=interpolate(rotation(roll=179),rotation(roll=-179),.5)
    assert abs(angles(mid)[2])==pytest.approx(180)


def test_calibration_motion():
    s=Settings(neutral_seconds=.4,rotation_alpha=1)
    e=SpatialEngine(s)
    ocular=OcularEngine(s)
    ocular.cal.reference=(.3,.4)
    e.calibrate(0)
    base=rotation(7,4,-3)
    for t in range(0,401,40):
        result=e.update(observation(t,base))
    assert e.cal.status=="CALIBRATED"
    assert result.relative==pytest.approx((0,0,0),abs=1e-5)
    for t in (440,510,620):
        r=rotation(roll=(t-400)*.02) @ base
        result=e.update(observation(t,r,(1,2,56)))
    assert result.relative==pytest.approx((0,0,4.4),abs=1e-5)
    assert result.velocity==pytest.approx((0,0,20),abs=1e-4)
    assert result.acceleration==pytest.approx((0,0,0),abs=.001)
    assert result.displacement==pytest.approx((1,2,1),abs=1e-5)
    assert result.peak_speed==pytest.approx(20,abs=.001)
    assert result.movement_degrees>4
    assert e.update(observation(620)) is None
    assert e.update(observation(900)).velocity is None
    e.calibrate(950)
    assert e.cal.rotation is None and ocular.cal.reference==(.3,.4)


def test_failed_calibration_and_loss():
    e=SpatialEngine(Settings(neutral_seconds=.5))
    e.calibrate(0)
    for t in range(0,501,50):
        e.update(observation(t,rotation(20 if t%100 else -20)))
    assert e.cal.status=="CALIBRATION FAILED"
    e.calibrate(600)
    e.update(observation(610))
    e.update(replace(observation(1100),landmarks=()))
    assert e.cal.status=="CALIBRATION FAILED"
    assert e.events.last.name=="TRACKING LOST"
    assert e.update(observation(1200)).velocity is None
    assert e.events.last.name=="TRACKING RECOVERED"


@pytest.mark.parametrize("axis,sign,name",[(0,1,"RIGHT TURN"),(0,-1,"LEFT TURN"),
    (1,1,"DOWNWARD ROTATION"),(1,-1,"UPWARD ROTATION"),(2,1,"LEFT TILT"),(2,-1,"RIGHT TILT")])
def test_events(axis,sign,name):
    e=Events(Settings())
    values=np.zeros(3)
    values[axis]=sign*21
    for t in (0,90,160,200):
        e.update(t,values,0)
    assert e.last.name==name and e.last.start==0
    values[axis]=sign*12
    e.update(300,values,0)
    assert name in e.active
    e.update(400,np.zeros(3),0)
    assert e.last.name=="RETURN TO NEUTRAL"
    assert len(e.completed)==1 and e.completed[0].end==400 and e.completed[0].peak==21
    for t in (600,800):
        e.update(t,None,100)
    assert e.last.name=="RAPID ROTATION"
    e.tracking(900,False)
    assert not e.active


def test_axes_and_iris_guard():
    from jane.overlay import Display, render
    from test_ocular import frame
    obs=observation(r=rotation(40))
    engine=SpatialEngine(Settings())
    pose=engine.update(obs)
    assert pose.iris_limited
    eye=OcularEngine(Settings()).update(frame(),iris_limited=True)
    assert eye.combined_ear is not None and eye.eyes[0].iris is None
    src=np.zeros((720,1280,3),np.uint8)
    d=Display(mirror=False,mesh=False,landmarks=False,box=False,hud=False)
    image=render(src.copy(),obs,(),d,None,spatial=pose)
    d.mirror=True
    mirrored=render(src.copy(),obs,(),d,None,spatial=pose)
    assert image[100:].any()
    assert np.array_equal(mirrored[100:],image[100:,::-1])


def test_synthetic_benchmark():
    """Run with pytest -s to inspect host-specific timing. Camera and GUI are unused."""
    from time import perf_counter_ns
    from jane.telemetry import stats
    engine = SpatialEngine(Settings())
    templates = []
    for i in range(120):
        phase = i * 2*np.pi/120
        r = rotation(25*np.sin(phase), 12*np.cos(phase), 8*np.sin(2*phase))
        templates.append((observation(r=r, noise=.35, outlier=(i%10==0)), r))
    times, errors, pixels = [], [], []
    for i in range(1200):
        template, truth = templates[i%len(templates)]
        obs = replace(template,timestamp_ms=i*33)
        start = perf_counter_ns()
        result = engine.update(obs)
        times.append((perf_counter_ns()-start)/1e6)
        assert result is not None
        delta = result.pose.rotation @ truth.T
        errors.append(np.degrees(np.linalg.norm(log_vector(delta))))
        pixels.append(result.pose.rmse)
    print("Synthetic spatial update ms",stats(times))
    print("Raw rotation error degrees",stats(errors))
    print("Inlier reprojection RMSE px",stats(pixels))
    assert max(errors)<2


def test_history_gaps_and_acceleration():
    engine = SpatialEngine(Settings(rotation_alpha=1,pose_graph_seconds=.2))
    for i in range(15):
        t=i*50
        result = engine.update(observation(t,rotation(roll=10*(t/1000)**2)))
    assert result.acceleration[2]==pytest.approx(20,abs=.01)
    assert len(engine.history)<=5
    engine.update(replace(observation(760),landmarks=()))
    recovered = engine.update(observation(800))
    assert recovered.velocity is None and recovered.acceleration is None
    assert any(angles is None for _,angles,_ in engine.history)


def test_spatial_preview_benchmark(monkeypatch,capsys):
    import json
    from unittest.mock import Mock
    from jane import app
    cap,model = Mock(),Mock()
    cap.read.return_value = True,np.full((720,1280,3),100,np.uint8)
    model.detect_for_video.return_value.face_landmarks = [observation().landmarks]
    monkeypatch.setattr(app.cv2,"imshow",Mock())
    monkeypatch.setattr(app.cv2,"waitKey",lambda _: ord("q"))
    app.preview(cap,model,Settings(benchmark_seconds=30))
    model.detect_for_video.assert_called_once()
    report=json.loads(capsys.readouterr().out)
    assert report["valid_pose"]==1 and report["invalid_pose_rate"]==0
    assert report["spatial_ms"]["samples"]==report["reprojection_px"]["samples"]==1
