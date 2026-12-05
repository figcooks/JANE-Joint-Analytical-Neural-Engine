import cv2
from .typography import write
import numpy as np

from .iris import direction

CYAN, VIOLET = (238,211,34), (248,140,129)
PANEL, BORDER, TEXT = (41,28,19), (65,48,36), (249,245,241)


def point(p):
    return tuple(round(v) for v in p)


def geometry(frame, reading, display):
    for m in reading.eyes:
        eye = m.geometry
        if not eye:
            continue
        if display.contour:
            cv2.polylines(frame, [np.int32(eye.contour)], True, VIOLET, 1, cv2.LINE_AA)
            for p in (eye.six[0], eye.six[3]):
                cv2.circle(frame, point(p), 2, VIOLET, -1)
        if display.iris and m.iris:
            center, *rim = eye.iris
            cv2.polylines(frame, [np.int32(rim)], True, CYAN, 1)
            cv2.circle(frame, point(center), 2, CYAN, -1)
            origin = np.mean([eye.six[0], eye.six[3]], axis=0)
            cv2.arrowedLine(frame, point(origin), point(center), CYAN, 1)


def graph(frame, engine, x, y, w, h):
    cv2.rectangle(frame, (x,y), (x+w,y+h), (18,12,8), -1)
    if not engine.history:
        return
    end = engine.history[-1][0]
    def ordinate(v):
        return y+h-int(min(v/.6,1)*h)
    for i,color in enumerate((CYAN,VIOLET)):
        level = ordinate(engine.cal.thresholds()[i])
        cv2.line(frame,(x,level),(x+w,level),color,1)
        previous = None
        for t,values,event in engine.history:
            px = x+w-round(w*(end-t)/(1000*engine.s.graph_seconds))
            current = None if values[i] is None else (px,ordinate(values[i]))
            if previous and current:
                cv2.line(frame,previous,current,color,1)
            if event and i == 0:
                cv2.line(frame,(px,y),(px,y+5),TEXT,2)
            previous = current


def panel(frame, engine, reading, display, elapsed, docked=False):
    def fmt(value):
        return "--" if value is None else f"{value:.2f}"
    lines = []
    if display.ocular_hud:
        lines = [f"JANE v0.5.0 | Ocular   {elapsed:.0f}s",
                 "Joint Analytical Neural Engine", reading.quality + " | " + engine.cal.status]
        for side,m,state in zip(("L","R"),reading.eyes,engine.blinks.states):
            lines.extend([f"{side}  EAR {fmt(m.ear)}   open {fmt(m.openness)}   {state}",
                          f"    {direction(m.iris,display.mirror)}   shift {fmt(m.magnitude)}   v {fmt(m.velocity)}"])
        b = engine.blinks
        lines.extend([f"Blinks {b.total}   Last {b.last_blink.duration if b.last_blink else '--'} ms   BPM {b.bpm:.1f}",
                      f"Unilateral L/R {b.unilateral[0]}/{b.unilateral[1]}   Prolonged {b.prolonged}"])
        if b.overlap is not None and b.states == ["CLOSED","CLOSED"] and engine.last-b.overlap >= engine.s.prolonged_ms:
            lines.append("PROLONGED CLOSURE")
    if not lines and not display.graph:
        return
    h,w = frame.shape[:2]
    width = min(352,w)
    x = w-width
    y = 0 if docked else (94 if w < 670 else 0)
    step = 24 if docked else 19
    height = len(lines)*step + (75 if display.graph else 0) + 8
    cv2.rectangle(frame,(x,y),(w-1,y+height),PANEL,-1)
    cv2.rectangle(frame,(x,y),(w-1,y+height),BORDER,1)
    for i,line in enumerate(lines):
        color = (11,158,245) if i==2 and (reading.quality!="VALID" or not engine.cal.reference) else TEXT
        write(frame,line,x+7,y+step-4+i*step,width-14,color,19 if docked else 16)
    if display.graph:
        graph(frame,engine,x+4,y+5+len(lines)*step,width-9,65)
