"""Without a better scan: the Commons drawing enlarged and its jagged, broken lines smoothed into clean ink.
An S-curve on a lightly blurred, enlarged copy: edges come out anti-aliased instead of stair-stepped. The curve's
centre sets the weight (higher: thicker, darker lines), its slope the crispness; --curve 0 keeps the tones as they
are (only enlarged, specks removed).
usage: smooth.py <commons png> <out png> [--k 2.5] [--blur 0.4] [--centre 0.74] [--slope 12] [--curve 1]
                 [--specks 0] [--blank x0,y0,x1,y1 ...]   (blank boxes in Commons px: figure number, signature, notes)"""
import argparse
import cv2, numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--k", type=float, default=2.5)
ap.add_argument("--blur", type=float, default=0.4, help="gaussian sigma, in Commons px")
ap.add_argument("--centre", type=float, default=0.74)
ap.add_argument("--slope", type=float, default=12)
ap.add_argument("--curve", type=float, default=1, help="1: full S-curve, 0: none, between: a mix")
ap.add_argument("--specks", type=int, default=0, help="remove ink specks up to this many Commons px")
ap.add_argument("--blank", nargs="*", default=[])
a = ap.parse_args()

im = Image.open(a.src)
if im.mode in ("P", "LA", "RGBA"):
    im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
g = np.array(im.convert("L")).astype(np.float32) / 255
for b in a.blank:
    x0, y0, x1, y1 = map(int, b.split(",")); g[y0:y1, x0:x1] = 1
if a.specks:
    # the grain of the copy: tiny isolated dots of ink, not the drawing's own dots (kept above the size given)
    ink = (g < 0.6).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    small = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] <= a.specks])
    g[small] = 1
g = cv2.resize(g, None, fx=a.k, fy=a.k, interpolation=cv2.INTER_CUBIC)
g = np.clip(cv2.GaussianBlur(g, (0, 0), a.blur * a.k), 0, 1)
S = lambda v: 1 / (1 + np.exp(-(v - a.centre) * a.slope))
curved = (S(g) - S(0)) / (S(1) - S(0))          # white stays white, black stays black
g = a.curve * curved + (1 - a.curve) * g
Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(a.out)
