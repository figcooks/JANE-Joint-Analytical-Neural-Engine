"""Compose capture-space annotations and separate, cached telemetry."""
import cv2
import numpy as np
from .profile import timed
from .typography import write
from .ocular_overlay import panel, graph as eye_graph
from .body.overlay import COLORS
from .spatial.overlay import draw
from .facial.overlay import _rows, _graph

BG = (18,12,8)
SURFACE = (41,28,19)
INK = (240,240,238)
ACCENT = (238,211,34)


def fit(width,height,w,h):
    scale = min(w/width,h/height)
    a,b = max(1,round(width*scale)),max(1,round(height*scale))
    return (w-a)//2,(h-b)//2,a,b


def place(dst,src):
    x,y,w,h = fit(src.shape[1],src.shape[0],dst.shape[1],dst.shape[0])
    if x or y or w!=dst.shape[1] or h!=dst.shape[0]:
        cv2.rectangle(dst,(0,0),(dst.shape[1]-1,dst.shape[0]-1),BG,-1)
    timed("resize",cv2.resize,src,(w,h),dst=dst[y:y+h,x:x+w],
          interpolation=cv2.INTER_AREA if w<src.shape[1] else cv2.INTER_LINEAR)


def label(dst,text,x,y,width,color=INK,size=.52):
    write(dst,text,x,y,width,color,round(38*size))


class Dashboard:
    def __init__(self,w,h):
        self.validity = None
        self.canvas = np.full((1080,1920,3),BG,np.uint8)
        self.output = np.empty((h,w,3),np.uint8)
        self.next = 0

    def refresh(self,d,ocular,eye,spatial,pose,facial,face,elapsed):
        side = self.canvas[54:,1440:]
        bottom = self.canvas[864:,:1440]
        side[:] = bottom[:] = SURFACE
        if ocular and (d.ocular_hud or d.graph):
            panel(side[:335,:352],ocular,eye,d,elapsed,docked=True)
        tile = None
        if spatial and (d.spatial_hud or d.widget or d.pose_graph):
            # Separate the existing renderer's three independent regions.
            tile = np.full((410,800,3),BG,np.uint8)
            draw(tile,spatial,pose,d,docked=True)
            side[5:95,360:470] = tile[:90,345:455]
            side[334:599,:400] = tile[145:,:400]
            side[601:691,:360] = tile[-90:,-360:]
        if facial and (d.facial_hud or d.blend_panel):
            rows = _rows(facial,face,d.facial_expanded if d.facial_hud else None,d.blend_panel)
            count = max(1,(len(rows)+1)//2)
            step = min(23,206//count)
            for i,row in enumerate(rows):
                write(bottom,row,10+480*(i//count),step-4+step*(i%count),465,INK,min(19,step-3))
        graph = bottom[:,970:]
        if d.graph_page == 1 and ocular and d.graph:
            label(graph,"OCULAR / EAR",5,20,450,ACCENT)
            eye_graph(graph,ocular,5,35,450,145)
        elif d.graph_page == 2 and tile is not None and d.pose_graph:
            label(graph,"SPATIAL / degrees",5,20,450,ACCENT)
            place(graph[35:],tile[-90:,-360:])
        elif d.graph_page == 0 and facial and d.facial_graph:
            label(graph,"FACIAL HISTORY   /   Z calibrates",5,20,450,ACCENT)
            if facial.last_time is not None:
                timed("facial_graph",_graph,graph,facial.history,facial.last_time,
                      facial.settings.facial_graph_seconds,28)

    def compose(self,image,obs,fps,d,now,elapsed,modules,body_text,body=None):
        if d.clean:
            place(self.output,image)
            label(self.output,'LOCAL CAMERA ACTIVE   /   Space restores panels',10,24,self.output.shape[1]-20,ACCENT)
            return self.output
        validity = (obs.face_present,modules[3] is not None,tuple(body.body.raw) if body else ())
        if now >= self.next or validity != self.validity:
            self.validity = validity
            timed("telemetry_graphs",self.refresh,d,*modules,elapsed)
            if d.graph_page == 3 and body and body.graph:
                graph = self.canvas[864:,970:1440]
                label(graph,"BODY / threshold multiples / 10 s",5,20,455,ACCENT)
                for i,(k,color) in enumerate(COLORS.items()):
                    label(graph,k,5+110*i,45,105,color)
                    prev = None
                    for t,m in body.body.history:
                        if k not in m or now-t>10:
                            prev = None
                            continue
                        pt = (465-round(46*(now-t)),205-round(72*min(2,m[k])))
                        if prev and t-prev[0]<=body.body.limit:
                            cv2.line(graph,prev[1],pt,color,2)
                        prev = t,pt
            self.next = now+.1
        summary = self.canvas[750:,1440:]
        cv2.rectangle(summary,(0,0),(479,329),SURFACE,-1)
        label(summary,"BODY   /   4 details window   0 expand   6 neutral",8,24,454,ACCENT)
        if body:
            b = body.body
            def fmt(k):
                return f"{b.raw[k]:+.2f}" if k in b.raw else "--"
            rows = ["Independent pose   |   "+("source aligned" if body.associated and b.raw else "unpaired"),
                    f"References {len(b.refs)}   "+("calibrating" if b.start is not None else "6 sets neutral"),
                    f"Tilt {fmt('shoulder.tilt_deg')}   Lean {fmt('torso.lean_deg')}   Align {fmt('torso.alignment_deg')} deg"]
            for k in ("lift","elbow_deg","raise_deg","wrist_x","wrist_y"):
                rows.append(f"{k}   L {fmt('left.'+k)}   R {fmt('right.'+k)}")
            rows += ["Active "+(", ".join(sorted(b.active)) or "--"),
                     "Last ended "+(b.completed[-1][0]+" / "+b.completed[-1][-1] if b.completed else "--")]
            for i,row in enumerate(rows):
                label(summary,row,8,52+24*i,455)
        label(summary,"Tab graph / "+("facial (1)","ocular (G)","spatial (T)","body (7)")[d.graph_page],8,315,450,ACCENT)
        cv2.rectangle(self.canvas,(0,0),(1919,53),BG,-1)
        label(self.canvas,f"JANE 0.5.0   /   LOCAL CAMERA ACTIVE   {elapsed:.0f}s",16,34,350,ACCENT,.56)
        if d.hud:
            text = (f"Capture {obs.frame_width}x{obs.frame_height}   Display "
                    f"{self.output.shape[1]}x{self.output.shape[0]}   Loop {fps or 0:.1f} FPS   "
                    f"Face {obs.inference_ms:.1f} ms   Points {obs.landmark_count}")
            label(self.canvas,text,375,34,750)
        label(self.canvas,body_text,1140,34,760,ACCENT)
        place(self.canvas[54:864,:1440],image)
        if self.output.shape == self.canvas.shape:
            return self.canvas
        place(self.output,self.canvas)
        return self.output
