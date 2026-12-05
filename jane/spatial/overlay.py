import cv2
from ..typography import write
import numpy as np

from .rotations import angles

COLORS = ((238,211,34),(248,140,129),(11,158,245))
CUBE = np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)],float)


def cube_projection(rotation, mirror):
    vertices = CUBE @ rotation.T
    xy = vertices[:,:2] * (100 / (5 + vertices[:,2:3]))
    if mirror:
        xy[:,0] *= -1
    return xy, vertices[:,2]


def graph_range(history):
    peak = max((max(abs(values)) for _,values,_ in history if values is not None), default=0)
    return next((limit for limit in (5,10,20,45,90,180) if peak <= limit),180)


def axes(frame,reading,forward=False):
    if reading:
        origin,*ends = np.rint(reading.pose.axes).astype(int)
        for end,color in zip(ends,((0,0,255),(0,255,0),(255,0,0))):
            cv2.line(frame,origin,end,color,2,cv2.LINE_AA)
        if forward:
            cv2.arrowedLine(frame,origin,ends[-1],(255,255,255),2,cv2.LINE_AA)


def draw(frame,engine,reading,display,docked=False):
    h,w = frame.shape[:2]
    area = min(w,390)
    if display.spatial_hud:
        def vector(v):
            return "--" if v is None else " ".join(f"{x:+.1f}" for x in v)
        rows = [f"SPATIAL   {reading.pose.quality if reading else 'UNAVAILABLE'}",
                engine.cal.status]
        cal = engine.cal
        if cal.start_ms is not None:
            step = "--" if cal.rotation_delta is None else f"{cal.rotation_delta:.2f}"
            rows += [f"{min(100,100*cal.elapsed/cal.duration):.0f}%   {cal.elapsed/1000:.1f}s   "
                     f"accepted {cal.accepted}   rejected {sum(cal.rejections.values())}",
                     f"Rotation step {step} deg   Skip: {cal.common_reason}"]
            if not reading:
                rows.append("RMSE --   Inliers --")
        elif cal.detail:
            rows.append(cal.detail)
        if reading:
            absolute = angles(reading.pose.rotation) if display.raw_pose else reading.absolute
            mode = "raw" if display.raw_pose else "smooth"
            rows += [f"Abs {mode} Y/P/R   {vector(absolute)}",
                     f"Neutral Y/P/R   {vector(reading.relative)}",
                     f"Delta XYZ (model)   {vector(reading.displacement)}",
                     f"Speed {vector([reading.speed]) if reading.speed is not None else '--'} deg/s",
                     f"Accel XYZ deg/s2   {vector(reading.acceleration)}",
                     f"RMSE {reading.pose.rmse:.2f}px   Inliers {reading.pose.inliers}/{reading.pose.count}"]
        rows.append(engine.events.last.name if engine.events.last else "Event --")
        step = min(24,256//len(rows)) if docked else 18
        y = 146 if docked else max(94,h-len(rows)*18-6)
        cv2.rectangle(frame,(0,y),(area,y+len(rows)*step+5),(41,28,19),-1)
        for i,line in enumerate(rows):
            write(frame,line,7,y+step-4+step*i,area-14,(249,245,241),min(19,step-2))
    if display.widget and reading and w>=500:
        xy,depth = cube_projection(reading.rotation,display.mirror)
        center = w//2
        cv2.rectangle(frame,(center-48,2),(center+48,85),(41,28,19),-1)
        write(frame,'Orientation',center-40,16,84,(249,245,241),15)
        pts = np.int32(xy+[center,51])
        edges = [(i,i|bit) for i in range(8) for bit in (1,2,4) if not i & bit]
        for i,j in sorted(edges,key=lambda edge: depth[edge[0]]+depth[edge[1]],reverse=True):
            front = CUBE[i,2] == CUBE[j,2] == -1
            cv2.line(frame,pts[i],pts[j],COLORS[0] if front else COLORS[1],2 if front else 1,cv2.LINE_AA)
    if display.pose_graph and engine.history and w>=700:
        width = min(345,w-area-10)
        x,y = w-width-5,h-68
        cv2.rectangle(frame,(x,y-16),(w,h),(41,28,19),-1)
        cv2.line(frame,(x,y+32),(w,y+32),(100,100,100),1)
        basis = "Neutral" if engine.cal.rotation is not None else "Absolute"
        write(frame,basis,x+195,y-2,61,(249,245,241),15)
        limit = graph_range(engine.history)
        write(frame,f'+/-{limit} deg',x+258,y-2,84,(249,245,241),15)
        for axis,label in enumerate(("Yaw","Pitch","Roll")):
            write(frame,label,x+axis*65,y-2,62,COLORS[axis],15)
            previous = None
            for t,values,event in engine.history:
                px = w-5-int(width*(engine.last_time-t)/(engine.s.pose_graph_seconds*1000))
                if px<x:
                    continue
                if axis==0 and event:
                    cv2.line(frame,(px,y),(px,y+5),(255,255,255),1)
                if values is None:
                    previous = None
                    continue
                value = values[axis]
                pt = (px,int(y+32-30*min(limit,max(-limit,value))/limit))
                if previous and abs(value-previous[1])<180:
                    cv2.line(frame,previous[0],pt,COLORS[axis],1)
                previous = pt,value
