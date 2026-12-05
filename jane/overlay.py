from dataclasses import dataclass

import cv2
from .profile import record, timed
from time import perf_counter_ns

from . import ocular_overlay
from .spatial.overlay import axes
from .facial.overlay import contours
from .geometry import bounds, project

TITLE = "JANE | Body Kinematics v0.5.0"
CYAN = (238, 211, 34)
WHITE = (249, 245, 241)
GREEN = (153, 211, 52)
AMBER = (11, 158, 245)


@dataclass
class Display:
    mirror: bool = True
    ocular_hud: bool = True
    contour: bool = True
    iris: bool = True
    graph: bool = True
    mesh: bool = True
    landmarks: bool = False
    box: bool = True
    hud: bool = True

    spatial_hud: bool = True
    axes: bool = True
    widget: bool = True
    pose_graph: bool = True
    raw_pose: bool = False
    pnp_points: bool = False
    forward: bool = False

    facial_hud: bool = False
    facial_expanded: bool = False
    facial_graph: bool = False
    blend_panel: bool = False
    brows: bool = False
    lips: bool = False
    jaw: bool = False
    graph_page: int = 0
    clean: bool = False

    def key(self, code):
        char = chr(code & 255).lower()
        if char == ' ':
            self.clean = not self.clean
        if char == "\t":
            self.graph_page = (self.graph_page+1)%4
        field = {"m": "mesh", "l": "landmarks", "b": "box", "h": "hud", "f": "mirror",
                 "o":"ocular_hud", "e":"contour", "i":"iris", "g":"graph", "s":"spatial_hud", "a":"axes", "w":"widget",
                 "t":"pose_graph", "u":"raw_pose", "d":"forward", "p":"pnp_points",
                 "k":"facial_hud", "v":"brows", "y":"lips", "j":"jaw", "1":"facial_graph", "2":"blend_panel"}.get(char)
        if field:
            setattr(self, field, not getattr(self, field))
            if char in '1gt' and getattr(self,field):
                self.graph_page = '1gt'.index(char)
        return char in ("q", "\x1b")


def render(frame, obs, edges, display, fps, ocular=None, spatial=None, facial=False, dashboard=False):
    start = perf_counter_ns()
    points = [project(p, obs.frame_width, obs.frame_height) for p in obs.landmarks]
    if display.mesh:
        for a, b in edges:
            if 0 <= a < len(points) and 0 <= b < len(points) and points[a] and points[b]:
                cv2.line(frame, points[a], points[b], CYAN, 1)
    record('mesh',start)
    if display.landmarks:
        for p in points:
            if p:
                cv2.circle(frame, p, 1, WHITE, -1)
    box = bounds(points)
    if display.box and box:
        cv2.rectangle(frame, *box, GREEN, 1)
    if ocular is not None:
        ocular_overlay.geometry(frame, ocular, display)
    if display.axes and spatial:
        axes(frame,spatial,display.forward)
    if facial:
        contours(frame,points,display)
    if display.mirror:
        frame = timed('mirror_copy',cv2.flip,frame,1)
    if display.pnp_points and spatial:
        pose = spatial.pose
        for index, pixel, kept in zip(pose.indices, pose.pixels, pose.mask):
            xy = tuple(round(v) for v in pixel)
            if display.mirror:
                xy = frame.shape[1]-1-xy[0], xy[1]
            color = GREEN if kept else (50,50,255)
            cv2.circle(frame,xy,4,color,2)
            cv2.putText(frame,str(index),(xy[0]+4,xy[1]-4),0,.35,color,1)
    if dashboard:
        return frame
    lines = [("LOCAL | CAMERA ACTIVE", GREEN)]
    if display.hud:
        rate = f"{fps:.1f}" if fps is not None else "--"
        lines.extend([("TRACKING" if obs.face_present else "NO FACE", GREEN if obs.face_present else AMBER),
                      (f"{obs.frame_width}x{obs.frame_height}  Loop FPS {rate}", WHITE),
                      (f"Inference {obs.inference_ms:.1f} ms  Points {obs.landmark_count}", WHITE)])
    for i, (line, color) in enumerate(lines):
        y = i * 23
        cv2.rectangle(frame, (0, y), (310, y + 23), (41, 28, 19), -1)
        cv2.putText(frame, line, (6, y + 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    return frame
