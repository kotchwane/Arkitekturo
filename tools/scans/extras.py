"""Proposes the engraved extras of a drawing, for an eye to check (pipeline/extras.tsv): the figure number and the
engraver's signature. The Commons copies share one scale, so the marks have fixed sizes in pixels (measured on the
86 marked by eye in Cathédrale):
  number: digits 15-26 px tall, alone (nothing else within a few px), in the top 30 % of the drawing; Tesseract
          must read digits there, or the glyph is a single thin stroke (a "1");
  signature: a line of 3 or more small capitals (5-13 px tall: "PÉGARD SC.", "GUILLAUMOT") in the bottom 15 %, or a
          lone "Hu" (10-18 px) in the bottom 8 %.
extras(path) -> [(x0, y0, x1, y1, kind)] in the drawing's pixels, with a 3 px margin."""
import os, subprocess, tempfile
import cv2, numpy as np
from PIL import Image

def raw_path(f, root="."):
    """The downloaded copy of drawing `f` (its name as in the articles): files with spaces in their names are
    stored with underscores, and some with a lowercase first letter (as build_figures.py reads them)."""
    d = os.path.join(root, "data/raw/figures")
    for g in (f, f.replace(" ", "_")):
        for h in (g, g[:1].lower() + g[1:]):
            if os.path.exists(os.path.join(d, h)): return os.path.join(d, h)
    return os.path.join(d, f)


def _grey(p):
    im = Image.open(p)
    if im.mode in ("P", "LA", "RGBA"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    return np.array(im.convert("L"))


def _ocr(crop, chars, psm=7):
    big = cv2.resize(crop, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    big = cv2.copyMakeBorder(big, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=255)
    fd, path = tempfile.mkstemp(suffix=".png"); os.close(fd); Image.fromarray(big).save(path)
    out = subprocess.run(["tesseract", path, "stdout", "--psm", str(psm), "-c", f"tessedit_char_whitelist={chars}"], capture_output=True, text=True).stdout
    os.unlink(path)
    return out.strip()


def _groups(stats, idx, gap, same_line):
    """Components (indices into stats) joined left to right when the gap is small and they share a line."""
    idx = sorted(idx, key=lambda i: stats[i][0])
    groups = []
    for i in idx:
        x, y, w, h = stats[i][:4]
        for g in groups:
            gx0, gy0, gx1, gy1 = g["box"]
            if x - gx1 <= gap and x + w >= gx0 - gap and min(y + h, gy1) - max(y, gy0) >= same_line * min(h, gy1 - gy0):
                g["ids"].append(i); g["box"] = (min(gx0, x), min(gy0, y), max(gx1, x + w), max(gy1, y + h)); break
        else:
            groups.append({"ids": [i], "box": (x, y, x + w, y + h)})
    return groups


def _alone(ink, lab, ids, box, pad):
    x0, y0, x1, y1 = box
    H, W = ink.shape
    a, b, c, d = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    around = ink[b:d, a:c].astype(bool) & ~np.isin(lab[b:d, a:c], ids)
    return not around.any()


def extras(path):
    g = _grey(path); H, W = g.shape
    ink = (g < 150).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    # glyphs (often broken into bits on the black-and-white copies) against the drawing's own big shapes
    is_small = np.zeros(n, bool)
    for i in range(1, n): is_small[i] = st[i][3] <= 26 and st[i][2] <= 24
    small = is_small[lab] & (lab > 0)
    big = (lab > 0) & ~small
    near_big = cv2.dilate(big.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    joined = cv2.dilate(small.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_RECT, (7, 3)))
    m, glab, gst, _ = cv2.connectedComponentsWithStats(joined, connectivity=8)
    out = []
    for j in range(1, m):
        x, y, w, h = gst[j][:4]
        x0, y0, x1, y1 = x + 3, y + 1, x + w - 3, y + h - 1          # undo the dilation
        if x1 <= x0 or y1 <= y0: continue
        mine = (glab[y0:y1, x0:x1] == j) & small[y0:y1, x0:x1]
        if (near_big[y0:y1, x0:x1] & mine).any(): continue
        parts = len(set(np.unique(lab[y0:y1, x0:x1][mine])))
        gh, gw = y1 - y0, x1 - x0
        if y1 < 0.3 * H and 10 <= gh <= 27 and 3 <= gw <= 48:
            # no reading required: Tesseract misses most of these broken digits, and an eye checks each proposal
            out.append((x0 - 3, y0 - 3, x1 + 3, y1 + 3, "number"))
        elif y0 > 0.85 * H and 4 <= gh <= 20 and gw >= 14 and gw >= 2.2 * gh and parts >= 3:
            out.append((x0 - 3, y0 - 3, x1 + 3, y1 + 3, "signature"))
        elif y0 > 0.9 * H and 9 <= gh <= 18 and 12 <= gw <= 20 and _ocr(g[y0:y1, x0:x1], "HUhu").lower() == "hu":
            out.append((x0 - 3, y0 - 3, x1 + 3, y1 + 3, "signature"))
    # the number is the highest lone mark: keep the two highest proposals
    nums = sorted((b for b in out if b[4] == "number"), key=lambda b: b[1])[:2]
    return nums + [b for b in out if b[4] != "number"]


if __name__ == "__main__":
    import sys
    print(extras(sys.argv[1]))
