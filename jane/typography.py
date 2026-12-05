"""Antialiased, baseline-aligned HUD text. Cache masks, never camera pixels."""
from functools import lru_cache
from pathlib import Path
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont


@lru_cache(maxsize=64)
def font(size, mono=False):
    root = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    names = ("consola.ttf", "DejaVuSansMono.ttf") if mono else ("seguisb.ttf", "segoeui.ttf", "DejaVuSans.ttf")
    for name in names:
        try:
            return ImageFont.truetype(str(root/name) if not name.startswith("DejaVu") else name,
                                      size, layout_engine=ImageFont.Layout.BASIC)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


@lru_cache(maxsize=384)
def mask(text, size, width, mono):
    while True:
        face = font(size, mono)
        left, top, right, bottom = face.getbbox(text, anchor="ls")
        if right-left <= width or size <= 9:
            break
        size = max(9, min(size-1, int(size*width/(right-left))))
    alpha = Image.new("L", (max(1,right-left),max(1,bottom-top)))
    ImageDraw.Draw(alpha).text((-left,-top),text,font=face,anchor="ls",fill=255)
    return alpha,top


def write(dst, text, x, baseline, width, color, size=19, mono=False):
    if not text or width <= 0:
        return
    alpha,top = mask(str(text),size,width,mono)
    y = baseline+top
    x0,y0 = max(0,x),max(0,y)
    x1 = min(dst.shape[1],x+min(width,alpha.width))
    y1 = min(dst.shape[0],y+alpha.height)
    if x1<=x0 or y1<=y0:
        return
    roi = dst[y0:y1,x0:x1]
    # Pillow only blends channels here. Keep both pixels and ink in BGR order.
    patch = Image.fromarray(roi)
    coverage = alpha.crop((x0-x,y0-y,x1-x,y1-y))
    patch.paste(tuple(map(int,color)),(0,0,x1-x0,y1-y0),coverage)
    roi[:] = np.asarray(patch)
