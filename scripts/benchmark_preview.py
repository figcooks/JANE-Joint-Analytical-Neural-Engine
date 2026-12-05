"""Exercise the real preview with a verified still and stubbed HighGUI."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import sys
import time
import cv2
import numpy as np
from jane import app
from jane.config import parse
from jane.face import landmarker


class Fixture:
    def __init__(self, image):
        self.image = image
        self.deadline = 0

    def read(self):
        time.sleep(max(0,self.deadline-time.perf_counter()))
        self.deadline = max(self.deadline+1/30,time.perf_counter())
        return True,self.image.copy()


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    if sha256(data).hexdigest() != "a6f11efaa834706db23f275b6115058fa87fc7f14362681e6abe14e82749de3e":
        raise ValueError("Expected Google's public portrait.jpg")
    s = parse(sys.argv[2:])
    if not s.benchmark_seconds:
        raise ValueError("Supply --benchmark-seconds")
    src = cv2.imdecode(np.frombuffer(data,np.uint8),1)
    image = np.zeros((s.height,s.width,3),np.uint8)
    w = round(s.height*src.shape[1]/src.shape[0])
    x = (s.width-w)//2
    image[:,x:x+w] = cv2.resize(src,(w,s.height))
    def noop(*args):
        return 1
    with patch.multiple(cv2,**dict.fromkeys(("namedWindow","resizeWindow","imshow","waitKey",
                                            "getWindowProperty","setWindowProperty","destroyWindow"),noop)):
        cv2.waitKey = lambda delay: -1
        with landmarker(s) as model:
            app.preview(Fixture(image),model,s)
