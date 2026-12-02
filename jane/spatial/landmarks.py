"""Subset of the MediaPipe canonical face model v0.10.21. Apache-2.0.
Original vertex order, zero-based indices; see docs/SPATIAL_INTELLIGENCE.md.
"""
import numpy as np

INDICES = (1, 4, 6, 168, 10, 33, 133, 362, 263, 127, 356, 234, 454)
CANONICAL = np.array([
    (0.000000, -1.126865, 7.475604),  # 1
    (0.000000, -0.463170, 7.586580),  # 4
    (0.000000, 2.473255, 5.788627),  # 6
    (0.000000, 3.271027, 5.236015),  # 168
    (0.000000, 8.261778, 4.481535),  # 10
    (-4.445859, 2.663991, 3.173422),  # 33
    (-1.856432, 2.585245, 3.757904),  # 133
    (1.856432, 2.585245, 3.757904),  # 362
    (4.445859, 2.663991, 3.173422),  # 263
    (-7.743095, 2.364999, -2.005167),  # 127
    (7.743095, 2.364999, -2.005167),  # 356
    (-7.664182, 0.673132, -2.435867),  # 234
    (7.664182, 0.673132, -2.435867),  # 454
], dtype=np.float64)
# OpenGL-style face basis to a frontal OpenCV camera-aligned model.
MODEL = (CANONICAL - CANONICAL[0]) * [1, -1, -1]
