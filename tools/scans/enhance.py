"""A drawing from the page scan, cleaned: only what the Commons copy also has (so not the page's text around
it, nor what was added to the copy, like a handwritten place name), paper made white, ink deep, lines sharpened.
usage: enhance.py <commons png> <scan crop png> <out png> [x0,y0,x1,y1 ...]  (boxes in Commons px to blank out:
the figure number, the engraver's signature)"""
import sys
import cv2, numpy as np
from PIL import Image

def grey(p):
    im = Image.open(p)
    if im.mode in ("P", "LA", "RGBA"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    return np.array(im.convert("L"))

src, crop, out, *boxes = sys.argv[1:]
fig, scan = grey(src), grey(crop)
H, W = scan.shape
k = W / fig.shape[1]
big = cv2.resize(fig, (W, H), interpolation=cv2.INTER_CUBIC)
ink_c = (big < 160).astype(np.uint8)
# ink: clearly darker than the page (scans vary: fig. 2 of tome 2 is printed light)
ink_s = (scan < np.median(scan) - 45).astype(np.uint8)
# groups of the copy's ink (pieces a few px apart join); keep a group if the scan has ink there too
r = max(3, int(round(4 * k)))
groups = cv2.dilate(ink_c, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
n, lab, stats, _ = cv2.connectedComponentsWithStats(groups)
keep = np.zeros_like(groups)
near_s = cv2.dilate(ink_s, np.ones((5, 5), np.uint8))
for i in range(1, n):
    m = lab == i
    c = ink_c[m].sum()
    if c == 0: continue
    if (ink_c[m] & near_s[m]).sum() / c > 0.5: keep[m] = 1
for b in boxes:
    x0, y0, x1, y1 = (int(int(v) * k) for v in b.split(","))
    keep[y0:y1, x0:x1] = 0
# tones: paper (and the faint show-through of the other side) to white, ink to near black
f = scan.astype(np.float32)
paper = np.percentile(f[keep == 0], 60) if (keep == 0).any() else 235
inkv = np.percentile(f[ink_s == 1], 5) if ink_s.any() else 20
t = np.clip((f - inkv) / (paper - inkv - 12), 0, 1)
# a soft S-curve: the paper's grain and show-through go white, thin lines keep their grey edges
t = np.clip(1.15 * t - 0.05, 0, 1)
t = np.where(t > 0.95, 1, t)
# a gentle unsharp mask, for crisper hatching
blur = cv2.GaussianBlur(t, (0, 0), 1.0)
t = np.clip(t + 0.6 * (t - blur), 0, 1)
t[keep == 0] = 1
Image.fromarray((t * 255).astype(np.uint8)).save(out)
print("kept", int(keep.sum() * 100 / keep.size), "% of the area; scale", round(k, 2))
