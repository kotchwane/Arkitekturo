"""Better drawings for one article: each one taken from the Internet Archive's scan of the 1875 edition when that
scan is good, else the Commons copy smoothed ("Light"); in both, the figure number, the engraver's signature and
notes added to the copy removed (pipeline/extras.tsv). Writes drawings/improved/<file> (build_figures.py takes it before the Commons copy) and
build/improved-<article>.tsv (what was chosen, for checking).

usage: improve.py <article title> <first leaf of the search> [tome]
  The pages (data/raw/scans/<item>/nNNN.jpg) are fetched from archive.org once. Drawings are searched in the
  article's order, each from the previous one's leaf onwards (a page can hold two).
Choice, as the user judged on figs. 1, 2, 6, 7 of Cathédrale: the scan, unless it covers less than 65 % of the
copy's ink (fig. 2: 48 %, printed light in that volume; the others 72-85 %)."""
import json, os, re, subprocess, sys, urllib.request
import cv2, numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PY = [os.path.join(ROOT, ".venv/bin/python"), "-I"]
COVER = 0.65
LIGHT = ["--k", "2.5", "--centre", "0.6", "--slope", "8", "--blur", "0.3", "--specks", "2"]


def grey(p):
    im = Image.open(p)
    if im.mode in ("P", "LA", "RGBA"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    return np.array(im.convert("L"))


def page(item, leaf):
    d = os.path.join(ROOT, "data/raw/scans", item); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"n{leaf}.jpg")
    if not os.path.exists(p):
        req = urllib.request.Request(f"https://archive.org/download/{item}/page/n{leaf}.jpg", headers={"User-Agent": "arkitekturo-build/0.1"})
        with urllib.request.urlopen(req, timeout=60) as r: open(p, "wb").write(r.read())
    return p


def locate(fig, scan, scales):
    k = 4.0
    small = cv2.GaussianBlur(cv2.resize(scan, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA), (3, 3), 0)
    best = (-1, 0, (0, 0))
    for s in scales:
        t = cv2.resize(fig, None, fx=s / k, fy=s / k, interpolation=cv2.INTER_AREA)
        if t.shape[0] >= small.shape[0] or t.shape[1] >= small.shape[1]: continue
        _, v, _, loc = cv2.minMaxLoc(cv2.matchTemplate(small, cv2.GaussianBlur(t, (3, 3), 0), cv2.TM_CCOEFF_NORMED))
        if v > best[0]: best = (v, s, loc)
    v, s, (x, y) = best
    h, w = fig.shape
    return v, s, (int(x * k), int(y * k), int(x * k + w * s), int(y * k + h * s))


def blanks(name):
    """Boxes (Commons px) of the figure number, the engraver's signature and notes added to the copy, marked by eye
    in pipeline/extras.tsv."""
    boxes, words = [], []
    for line in open(os.path.join(ROOT, "pipeline/extras.tsv"), encoding="utf-8"):
        if line.startswith("#") or not line.strip(): continue
        c = line.rstrip("\n").split("\t")
        if c[0] == name: boxes.append(",".join(c[2:6])); words.append(c[1])
    return boxes, words


def main(title, leaf, tome=None):
    leaf = int(leaf)
    arts = json.load(open(os.path.join(ROOT, "build/dictionnaire.json")))["articles"]
    a = next(a for a in arts if a["title"] == title)
    tome = int(tome or a.get("volume") or a.get("tome"))
    item = f"raisonnedelarchi{tome:02d}viol"
    figs = [(b.get("n"), b["f"]) for b in a["blocks"] if b.get("t") == "fig" and b.get("f")]
    out_dir = os.path.join(ROOT, "drawings/improved"); os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(ROOT, "build/improve"); os.makedirs(tmp, exist_ok=True)
    rows, scales = [], np.arange(2.0, 3.4, 0.04)
    keep = {l.split("\t")[0] for l in open(os.path.join(ROOT, "pipeline/keep-original.tsv"), encoding="utf-8") if l.strip() and not l.startswith("#")}
    for n, f in figs:
        src = os.path.join(ROOT, "data/raw/figures", f)
        if f in keep:
            if os.path.exists(os.path.join(out_dir, f)): os.remove(os.path.join(out_dir, f))
            rows.append((n, f, "", "", "", "original", "")); continue
        if not os.path.exists(src) or f.lower().endswith(".svg"): rows.append((n, f, "", "", "", "no copy", "")); continue
        fig = grey(src)
        found = None
        for l in range(leaf, leaf + 8):
            try: p = page(item, l)
            except Exception as e: print("fetch", l, e, file=sys.stderr); continue
            v, s, box = locate(fig, grey(p), scales)
            if found is None or v > found[0]: found = (v, s, box, l, p)
            if v > 0.6: break
        v, s, box, l, p = found
        bl, words = blanks(f)
        choice, cover = "light", 0.0
        if v > 0.45:
            crop = os.path.join(tmp, f"{f}.scan.png"); Image.fromarray(grey(p)).crop(box).save(crop)
            clean = os.path.join(tmp, f"{f}.clean.png")
            subprocess.run(PY + [os.path.join(ROOT, "tools/scans/enhance.py"), src, crop, clean, *bl], check=True, capture_output=True)
            sc = np.array(Image.open(clean).convert("L"), float) / 255
            cu = cv2.resize(fig.astype(float) / 255, (sc.shape[1], sc.shape[0]), interpolation=cv2.INTER_CUBIC)
            near = cv2.dilate((sc < 0.6).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
            cover = float(near[cu < 0.5].mean()) if (cu < 0.5).any() else 0
            if cover >= COVER: choice = "scan"; Image.open(clean).save(os.path.join(out_dir, f))
            leaf = l
        if choice == "light":
            subprocess.run(PY + [os.path.join(ROOT, "tools/scans/smooth.py"), src, os.path.join(out_dir, f), *LIGHT, "--blank", *bl] if bl else
                           PY + [os.path.join(ROOT, "tools/scans/smooth.py"), src, os.path.join(out_dir, f), *LIGHT], check=True)
        rows.append((n, f, f"n{l}", f"{v:.2f}", f"{cover:.2f}", choice, " ".join(words)))
        print(*rows[-1], sep="\t", flush=True)
    with open(os.path.join(ROOT, f"build/improved-{title}.tsv"), "w") as o:
        o.write("fig\tfile\tleaf\tmatch\tcover\tchoice\tremoved\n")
        for r in rows: o.write("\t".join(map(str, r)) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
