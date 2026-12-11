"""The drawings as they are on Commons, with only the engraved extras taken off: the figure number, the engraver's
signature and notes added to the copy (boxes marked by eye in pipeline/extras.tsv), painted over in white,
except the ink that runs out of a box (a line of the drawing crossing it).
Writes drawings/cleaned/<file>, which build_figures.py takes before the Commons copy.

The user compared the 1875 scans and smoothing with the originals (Cathédrale, 2026-12-06) and kept the originals:
only the removal of numbers and signatures stays. (improve.py, enhance.py, smooth.py: that trial.)
usage: clean.py"""
import os, sys
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "pipeline"))
sys.path.insert(0, os.path.dirname(__file__))
from extras import raw_path
from build_figures import open_image  # repairs the PNGs with a damaged metadata chunk

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
out = os.path.join(ROOT, "drawings/cleaned"); os.makedirs(out, exist_ok=True)
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(ROOT, "pipeline/extras.tsv"), encoding="utf-8")
        if l.strip() and not l.startswith("#")]
# a plate of several figures (shields 57 to 72, "28" and "28 bis") keeps its numbers: they tell its figures apart
numbers = {}
for c in rows:
    if c[1] == "number": numbers.setdefault(c[0], set()).add(c[6].strip() if len(c) > 6 else "")
plates = {f for f, ns in numbers.items() if len(ns) > 1}
# never paint over a reference letter placed in letters.tsv (a script "D." read as a signature may be one)
letters = {}
for l in open(os.path.join(ROOT, "pipeline/letters.tsv"), encoding="utf-8"):
    c = l.rstrip("\n").split("\t")
    if l.strip() and not l.startswith("#") and len(c) > 4 and c[4] == "?": continue
    if l.strip() and not l.startswith("#"): letters.setdefault(c[0], []).append((int(c[2]), int(c[3])))
spared = 0
boxes = {}
for c in rows:
    x0, y0, x1, y1 = map(int, c[2:6])
    if any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in letters.get(c[0], [])): spared += 1; continue
    if c[1] == "number" and c[0] in plates: continue
    boxes.setdefault(c[0], []).append(tuple(map(int, c[2:6])))
for f in os.listdir(out):
    if f not in boxes: os.remove(os.path.join(out, f))
kept_px = written = 0
for f, bs in boxes.items():
    im = open_image(raw_path(f, ROOT))
    if im.mode in ("P", "LA", "RGBA"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    g = np.array(im.convert("L"))
    inside = np.zeros(g.shape, bool)
    for x0, y0, x1, y1 in bs: inside[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    # a line of the drawing running through a box is kept: only ink lying wholly inside the boxes goes
    n, lab = cv2.connectedComponents((g < 200).astype(np.uint8), connectivity=8)
    out_of = np.unique(lab[~inside & (lab > 0)])
    keep = np.isin(lab, out_of) & (lab > 0)
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    kept_px += int((keep & inside & (g < 200)).sum())
    g[inside & ~keep] = 255
    # written only when it changes, so the build doesn't convert it again for nothing
    dst = os.path.join(out, f)
    if os.path.exists(dst) and np.array_equal(np.array(Image.open(dst).convert("L")), g): continue
    Image.fromarray(g).save(dst); written += 1
print(f"{len(boxes)} drawings cleaned ({written} changed); numbers kept on {len(plates)} plates of several figures; {spared} boxes spared over a reference letter; {kept_px} px of lines kept inside boxes")
