import cv2
from ..typography import write
import numpy as np

from .geometry import INNER_LIP, JAW, LEFT_BROW, OUTER_LIP, RIGHT_BROW

COLORS = ((238,211,34),(248,140,129),(11,158,245),(153,211,52),(170,163,148))
PANEL = (41,28,19)
TEXT = (249,245,241)


def contours(frame,points,display):
    paths = []
    if display.brows:
        paths.extend(((LEFT_BROW,COLORS[0]),(RIGHT_BROW,COLORS[1])))
    if display.lips:
        paths.extend(((INNER_LIP,COLORS[2]),(OUTER_LIP,COLORS[2])))
    if display.jaw:
        paths.append((JAW,COLORS[3]))
    for path,color in paths:
        for i,j in zip(path,path[1:]):
            if max(i,j)<len(points) and points[i] is not None and points[j] is not None:
                cv2.line(frame,points[i],points[j],color,2,cv2.LINE_AA)


def _value(row,key,field="delta"):
    values = getattr(row,field)
    return values.get(key) if values else None


def _fmt(value):
    return "--" if value is None else f"{value:+.3f}"


def _rows(engine,reading,expanded,blend):
    left,right,mouth,jaw = reading.regions.values()
    rows = []
    if expanded is not None:
        rows = [f"FACIAL KINEMATICS | {reading.pose_status}",
                f"Brow L/R {_fmt(_value(left,'height'))} / {_fmt(_value(right,'height'))}"
                f"   L-R {_fmt(reading.brow_asymmetry)}",
                f"MAR {_fmt(_value(mouth,'mar','raw'))}   Width {_fmt(_value(mouth,'width','raw'))}"
                f"   Mouth opening change {_fmt(_value(mouth,'opening'))}",
                f"Lip gap {_fmt(_value(mouth,'lip_contact_gap','raw'))}"
                f"   Thickness {_fmt(_value(mouth,'lip_thickness','raw'))}"
                f"   Thickness change {_fmt(_value(mouth,'lip_thickness'))}",
                f"Corner L change X/Y {_fmt(_value(mouth,'left_x'))} / {_fmt(_value(mouth,'left_y'))}"
                f"   R {_fmt(_value(mouth,'right_x'))} / {_fmt(_value(mouth,'right_y'))}",
                f"Jaw opening change {_fmt(_value(jaw,'chin_y'))}"
                f"   Lateral change {_fmt(_value(jaw,'chin_x'))}"
                f"   Chin Y {_fmt(_value(jaw,'chin_y','raw'))}",
                "Active " + (", ".join(k for k,v in engine.events.candidates.items() if v[2]) or "--"),
                 f"Last completed {engine.events.last.label if engine.events.last else '--'}   Count {engine.events.total}"]
        cal = engine.cal
        if cal.start_ms is not None:
            duration = engine.settings.facial_seconds
            rows.append(f"Neutral {min(100,cal.elapsed/(10*duration)):.0f}%   {cal.elapsed/1000:.1f}s")
        for name,region in reading.regions.items():
            status = cal.status[name]
            if cal.start_ms is not None:
                counts = cal.rejected[name]
                issue = counts.most_common(1)[0][0] if counts else "--"
                status = f"{len(cal.samples[name])} kept / {sum(counts.values())} skipped   {issue}"
            reason = f" | {region.reason}" if region.reason else ""
            rows.append(f"{name}: {region.quality} | {status}{reason}")
        if expanded:
            rows.extend([f"Corner L/R Y {_fmt(_value(mouth,'left_y'))} / {_fmt(_value(mouth,'right_y'))}"
                         f"   L-R elevation {_fmt(reading.corner_asymmetry)}",
                         "Region RMS " + " / ".join(_fmt(r.magnitude) for r in reading.regions.values()),
                         f"Chin Y speed {_fmt(_value(jaw,'chin_y','velocity'))} span/s"])
    if blend:
        rows.append("BLENDSHAPES | MODEL ESTIMATES")
        for keys in (("browInnerUp","jawOpen"),("mouthPressLeft","mouthPressRight")):
            rows.append("   ".join(f"{key} {_fmt(reading.blendshapes.get(key))}" for key in keys))
    return rows


def _graph(panel,history,last_time,seconds,top):
    w = panel.shape[1]
    labels = ("Brow L","Brow R","MAR","Chin Y","Brow L-R")
    limits = [.02]*len(labels)
    for _,trace,_ in history:
        if trace is not None:
            for i,value in enumerate(trace):
                if value is not None:
                    limits[i] = max(limits[i],abs(value))
    lane = 25
    left = min(110,w//2)
    for i,(label,limit,color) in enumerate(zip(labels,limits,COLORS)):
        y = top+(i+1)*lane-12
        write(panel,f'{label} +/-{limit:.2f}',4,y+4,105,color,14)
        cv2.line(panel,(left,y),(w-1,y),(82,72,60),1)
        prior = None
        for stamp,trace,event in history:
            x = w-1-round((w-left-1)*(last_time-stamp)/(seconds*1000))
            if x<left:
                continue
            value = trace[i] if trace is not None else None
            current = None if value is None else (x,round(y-10*value/limit))
            if prior is not None and current is not None:
                cv2.line(panel,prior,current,color,1)
            if event:
                cv2.line(panel,(x,y-10),(x,y-7),TEXT,1)
            prior = current


def draw(image,engine,reading,display):
    if not (display.facial_hud or display.facial_graph or display.blend_panel):
        return image
    rows = _rows(engine,reading,display.facial_expanded if display.facial_hud else None,display.blend_panel)
    height,width = image.shape[:2]
    graph_height = 145 if display.facial_graph else 0
    side_by_side = display.facial_graph and bool(rows) and width >= 900
    graph_x = width//2 if side_by_side else 0
    text_height = len(rows)*18+4 if rows else 0
    graph_y = 0 if side_by_side else text_height
    panel = np.full((max(text_height,graph_y+graph_height),width,3),PANEL,np.uint8)
    text_width = graph_x if side_by_side else width
    for i,row in enumerate(rows):
        scale = min(.46, .46*max(1,text_width-8)/max(1,cv2.getTextSize(row,0,.46,1)[0][0]))
        cv2.putText(panel,row,(4,15+18*i),0,scale,TEXT,1,cv2.LINE_AA)
    if display.facial_graph:
        graph = panel[graph_y:graph_y+graph_height,graph_x:]
        title = "FACIAL HISTORY | Z calibrates movement traces"
        cv2.putText(graph,title,(4,14),0,.4,TEXT,1,cv2.LINE_AA)
        if graph.shape[1] >= 180 and engine.last_time is not None:
            _graph(graph,engine.history,engine.last_time,engine.settings.facial_graph_seconds,18)

    # Fit the composition into the original OpenCV frame footprint. Keeping
    # aspect ratio also preserves the apparent geometry of the preview.
    composed = np.vstack((image,panel))
    fitted_width = max(1,round(width*height/composed.shape[0]))
    fitted = cv2.resize(composed,(fitted_width,height),interpolation=cv2.INTER_AREA)
    left = (width-fitted_width)//2
    return cv2.copyMakeBorder(fitted,0,0,left,width-fitted_width-left,
                              cv2.BORDER_CONSTANT,value=(18,12,8))
