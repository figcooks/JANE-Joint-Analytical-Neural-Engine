from dataclasses import replace

import numpy as np
import pytest

from jane.config import Settings
from jane.spatial.calibration import NeutralCalibration
from jane.spatial.engine import SpatialEngine
from jane.spatial.landmarks import INDICES, MODEL
from jane.spatial.overlay import cube_projection, graph_range
from jane.spatial.pose import calibration_issue
from test_spatial import observation, rotation


def test_calibrate_despite_two_persistent_outliers(capsys):
    engine = SpatialEngine(Settings(neutral_seconds=.5, spatial_diagnostics=True))
    obs = observation(noise=.85)
    points = list(obs.landmarks)
    for index in (168,454):
        points[index] = replace(points[index],x=points[index].x+.06)
    engine.calibrate(0)
    for t in range(0,501,25):
        reading = engine.update(replace(obs,timestamp_ms=t,landmarks=tuple(points)))
        assert reading.pose.quality == "DEGRADED" and reading.pose.inliers == 11
        assert .2 < reading.pose.rmse < 2.5
    assert engine.cal.status == "CALIBRATED" and engine.cal.accepted == 21
    assert engine.cal.outliers == {168:21,454:21}
    assert "outlier_vertex_counts=" in capsys.readouterr().err
    assert reading.relative == pytest.approx([0,0,0],abs=1e-5)


@pytest.mark.parametrize("case",["support","spread","one side","normalized error","pixel error"])
def test_calibration_quality_guards(case):
    model = MODEL.copy()
    xy = model[:,:2]*15
    rmse = 1.
    if case=="support":
        model,xy=model[:10],xy[:10]
    if case=="spread":
        xy[:,1] *= .001
    if case=="one side":
        model[:,0] = abs(model[:,0])
    if case=="normalized error":
        xy *= .1
    if case=="pixel error":
        rmse=3.
    assert calibration_issue(model,xy,len(INDICES),rmse,5)


def test_diagnostics_on_short_interrupted_and_unstable_attempts():
    cal=NeutralCalibration(.5)
    cal.start(0)
    cal.update(500,None,"insufficient RANSAC inliers")
    assert cal.detail=="insufficient RANSAC inliers"
    engine=SpatialEngine(Settings(neutral_seconds=.5))
    engine.calibrate(0)
    for t in range(0,501,25):
        result=engine.update(observation(t,rotation(15 if t%50 else -15)))
    assert engine.cal.detail=="unstable rotation"
    cal.start(0)
    for t in range(0,401,50):
        cal.update(t,result.pose)
    cal.interrupt()
    cal.update(500,None)
    assert cal.accepted==0 and cal.detail=="tracking interrupted"
    cal.start(0)
    cal.update(500,result.pose)
    assert cal.detail=="insufficient pose samples"


def test_perspective_and_adaptive_graph():
    xy,_=cube_projection(np.eye(3),False)
    assert abs(xy[0,0]) > abs(xy[1,0])
    tilted,_=cube_projection(rotation(20,10,5),False)
    mirrored,_=cube_projection(rotation(20,10,5),True)
    assert np.allclose(mirrored,tilted*[-1,1])
    assert not np.allclose(xy,tilted)
    assert graph_range([(0,None,False),(1,np.array([1,-3,2]),False)])==5
    assert graph_range([(0,np.array([110,1,0]),False)])==180


def test_stationary_jitter_and_fast_rotation():
    engine=SpatialEngine(Settings())
    speeds=[]
    for i in range(20):
        reading=engine.update(observation(i*33,rotation(roll=.05*(-1)**i)))
        if reading.speed is not None:
            speeds.append(reading.speed)
    assert max(speeds)<4 and engine.events.last is None
    for i in range(20,32):
        reading=engine.update(observation(i*33,rotation(roll=(i-20)*4)))
    assert reading.speed>90 and "RAPID ROTATION" in engine.events.active
