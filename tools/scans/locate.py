"""Find one of the Commons drawings on a higher-resolution page scan (Internet Archive), and crop it there.
usage: locate.py <commons png> <page jpg> <out png>   → prints scale (scan px per Commons px), box, score"""
import sys
import cv2, numpy as np
from PIL import Image

def grey(p):
    im = Image.open(p)
    if im.mode in ("P", "LA", "RGBA"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    return np.array(im.convert("L"))

src, page, out = sys.argv[1:4]
fig, scan = grey(src), grey(page)
# match on a reduced page (the figure at about its Commons size), then refine at full size
k = 4.0
small = cv2.resize(scan, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
best = None
for s in np.arange(0.5, 1.2, 0.01):                  # Commons px → reduced-page px
    t = cv2.resize(fig, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if t.shape[0] >= small.shape[0] or t.shape[1] >= small.shape[1]: continue
    r = cv2.matchTemplate(cv2.GaussianBlur(small, (3, 3), 0), cv2.GaussianBlur(t, (3, 3), 0), cv2.TM_CCOEFF_NORMED)
    _, v, _, loc = cv2.minMaxLoc(r)
    if best is None or v > best[0]: best = (v, s, loc)
v, s, (x, y) = best
scale = s * k
h, w = fig.shape
x0, y0 = int(x * k), int(y * k)
box = (x0, y0, x0 + int(w * scale), y0 + int(h * scale))
Image.fromarray(scan).crop(box).save(out)
print(f"scale {scale:.3f}  box {box}  score {v:.3f}")
