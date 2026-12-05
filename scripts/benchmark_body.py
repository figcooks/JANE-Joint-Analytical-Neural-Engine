"""Run from repository root with python -m scripts.benchmark_body PATH."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter as clock
from collections import defaultdict
import json
import sys
import time
import cv2
import numpy as np
from jane.config import Settings
from jane.face import landmarker, observe
from jane.body.detector import detector, detect
from jane.body.runtime import Runtime
from jane.body.geometry import measure
from jane.body.scheduler import BodyScheduler
from jane.telemetry import stats


def run(path):
    data = Path(path).read_bytes()
    digest = sha256(data).hexdigest()
    portrait = digest == "a6f11efaa834706db23f275b6115058fa87fc7f14362681e6abe14e82749de3e"
    if not portrait and digest != "c8a830ed683c0276d713dd5aeda28f415f10cd6291972084a40d0d8b934ed62b":
        raise ValueError("Expected public MediaPipe pose.jpg")
    src = cv2.imdecode(np.frombuffer(data,np.uint8),1)
    frame = cv2.resize(src,(1280,720))
    if portrait:
        w = round(720*src.shape[1]/src.shape[0])
        frame[:] = 0
        x = (1280-w)//2
        frame[:,x:x+w] = cv2.resize(src,(w,720))
    s = Settings(body=True)
    metrics = defaultdict(list)
    scheduler = BodyScheduler()
    hits = 0
    with landmarker(s) as face, detector(s) as pose:
        if pose is None:
            raise RuntimeError("Install Pose Lite")
        if "--crop" in sys.argv:
            nose = detect(pose,frame,0)[0]
            x = max(0,min(640,int(nose.x*1280)-320))
            y = max(0,min(360,int(nose.y*720)-90))
            frame = cv2.resize(frame[y:y+360,x:x+640],(1280,720))
        r = Runtime(s,pose)
        scheduled = "--scheduled" in sys.argv
        origin = clock()
        states = defaultdict(int)
        for i in range(150):
            if scheduled:
                time.sleep(max(0,origin+i/30-clock()))
            start = clock()
            obs = observe(face,frame,i,i*34+1)
            # Force one pose per iteration for worst-case dual model cost.
            if not scheduled:
                r.scheduler.deadline = None
            before = clock()
            state = r.update(frame,i,start,i*34+1,obs.landmarks)
            end = clock()
            if i < 20:
                continue
            hits += bool(obs.landmarks)
            states[state] += 1
            metrics["face"].append(obs.inference_ms)
            if r.body.last.frame == i:
                metrics["pose"].append(r.times[-1])
                metrics["body_dispatch_and_geometry"].append((end-before)*1000-r.times[-1])
                joints = dict(r.body.last.points)
                tick = clock()
                measure(joints)
                metrics["geometry_only"].append((clock()-tick)*1000)
            metrics["combined"].append((end-start)*1000)
            metrics["age"].append(r.ages[-1])
            t = clock()
            for j in range(100):
                scheduler.due((100*i+j)/30)
            metrics["scheduler"].append((clock()-t)*10)
    print(json.dumps(dict(face_hits=hits,states=states,hz=r.hz,ms={k:stats(v) for k,v in metrics.items()}),indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
