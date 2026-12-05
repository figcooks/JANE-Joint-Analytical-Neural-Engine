import cv2
from ..typography import write
import numpy as np
from .geometry import mid

TITLE = "JANE | Independent body telemetry"
COLORS = {"left": (255,210,50), "right": (40,190,255),
          "shoulder": (200,120,255), "torso": (100,230,120)}


def project(point, width, mirror):
    x, y = map(round, point)
    return (width-1-x if mirror else x, y)


def skeleton(image, runtime, state, mirror):
    if not runtime.skeleton or state not in ("fresh","cached"):
        return
    p = dict(runtime.body.last.points)
    if 'torso.lean_deg' in runtime.body.raw:
        p[-1], p[-2] = mid(p[11],p[12]), mid(p[23],p[24])
    xy = {i:project(v,image.shape[1],mirror) for i,v in p.items()}
    for a,b,k in ((11,12,"shoulder"),(23,24,"torso"),(-1,-2,"torso"),
                  (11,13,"left"),(13,15,"left"),(12,14,"right"),(14,16,"right")):
        if a in xy and b in xy:
            cv2.line(image,xy[a],xy[b],COLORS[k],2,cv2.LINE_AA)
    for i,k in ((15,'left'),(16,'right')):
        if i in xy:
            cv2.circle(image,xy[i],4,COLORS[k],-1)
    for i,k in ((13,"left"),(14,"right")):
        value = runtime.body.raw.get(k+".elbow_deg")
        if i in xy and value is not None:
            cv2.putText(image,f"{k[0].upper()} {value:.0f}",xy[i],0,.55,COLORS[k],2)


def torso(r,state):
    if state not in ("fresh","cached"):
        return "Torso unavailable"
    p = dict(r.body.last.points)
    missing = [name for i,name in ((11,"L shoulder"),(12,"R shoulder"),(23,"L hip"),(24,"R hip")) if i not in p]
    if missing:
        return "Torso needs "+", ".join(missing)+" (8 details)"
    return "Torso valid" if "torso.lean_deg" in r.body.raw else "Torso geometry too short"


def panel(r, state, now):
    b = r.body
    last = b.last
    age = f"{1000*(now-last.capture):.0f}" if last else "--"
    latency = f"{r.times[-1]:.1f}" if r.times else "--"
    status = last.status if last else "check model or wait for pose"
    rows = [f"BODY SNAPSHOT   {state}   {status}   frame {last.frame if last else '--'}",
            f"{r.hz:.1f} Hz   age {age} ms   inference {latency} ms   skipped {r.scheduler.skipped}",
            "4 panel   5 skeleton   6 neutral   7 graph   8 quality   9 reset counts   0 details",
            torso(r,state), b.message]
    rows.append("Source nose inside face bounds" if r.associated and state in ("fresh","cached")
                else "Independent pose only. Combined overlay requires a matching nose when a face is visible.")
    if b.completed:
        k,start,end,peak,reason = b.completed[-1]
        rows.append(f"Last {k} {end-start:.2f}s peak {peak:.3f} ({reason})")
    if b.start is not None:
        rows.append(f"Neutral {min(5,now-b.start):.1f}/5 s   need 15 samples spanning 3.5 s per feature")
    rows.append("Region         valid features / calibrated now / best sample count")
    for region in COLORS:
        keys = [k for k in b.raw if k.startswith(region+".")]
        rows.append(f"{region:14} {len(keys)} / {sum(k in b.refs for k in keys)} / "
                    f"{max((len(b.samples.get(k,())) for k in keys),default=0)}")
    rows.append(f"Events {sum(b.events.values())}   active features {len(b.active)}   * marks active")
    rows.append("Magnitude   "+"   ".join(f"{k} {v:.2f}" for k,v in b.motion.items()))
    if r.quality and last and state in ("fresh","cached"):
        rows.extend(f"{i} visibility/presence {q}  "+("usable" if i in dict(last.points) else "excluded")
                    for i,q in last.quality)
    rows.append("Feature                         raw          neutral delta       speed/s       samples   events")
    for k,x in sorted(b.raw.items()):
        if not r.details and not k.endswith(("tilt_deg","lean_deg","elbow_deg")):
            continue
        d = f"{b.relative[k]:+.3f}" if k in b.relative else "--"
        v = f"{b.velocity[k]:+.3f}" if k in b.velocity else "--"
        label = ("*" if k in b.active else "")+k
        rows.append(f"{label:28} {x:9.3f}       {d:>10}       {v:>10}         {len(b.samples.get(k,()))}       {b.events[k]}")
    if r.details:
        for reason in sorted(set(b.rejections.values())):
            keys = [k for k,v in b.rejections.items() if v==reason]
            for i in range(0,len(keys),3):
                rows.append(reason+"  "+", ".join(keys[i:i+3]))
    canvas = np.full((24*len(rows)+20+120*int(r.graph),950,3),(28,22,18),np.uint8)
    for i,row in enumerate(rows):
        write(canvas,row,10,22+24*i,930,(245,245,245),18,mono=True)
    if r.graph:
        for i,(k,color) in enumerate(COLORS.items()):
            write(canvas,k,15+i*150,len(canvas)-95,140,color,19)
            prev = None
            for t,m in b.history:
                if k not in m or now-t>10:
                    prev = None
                    continue
                pt = (int(940-92*(now-t)),len(canvas)-8-int(min(2,m[k])*38))
                if prev and t-prev[0]<=b.limit:
                    cv2.line(canvas,prev[1],pt,color,2)
                prev = t,pt
    return canvas
