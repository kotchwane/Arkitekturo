"""A review page for one article's improved drawings: each one as the app showed it before (the Commons copy) and
as it shows it now, side by side, painted in the app's paper and ink.
usage: review.py <article title> <out dir>   (reads build/improved-<article>.tsv)"""
import io, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "pipeline"))
from build_figures import convert

title, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
paper = np.array([0xF6, 0xF0, 0xE3], float); ink = np.array([0x34, 0x28, 0x1E], float)
W = 760

def app_look(src):
    """What the app paints: build_figures's conversion (levels, 8 greys), then the paper and ink tint."""
    b = io.BytesIO(); tmp = os.path.join("build", "review.webp"); convert(src, tmp)
    g = Image.open(tmp).convert("L")
    g = g.resize((W, round(g.height * W / g.width)), Image.LANCZOS)
    a = np.array(g, float)[..., None] / 255
    return Image.fromarray((ink + (paper - ink) * a).astype(np.uint8))

rows = []
for line in list(open(f"build/improved-{title}.tsv", encoding="utf-8"))[1:]:
    n, f, leaf, match, cover, choice, removed = (line.rstrip("\n").split("\t") + [""] * 7)[:7]
    if choice not in ("scan", "light"): continue
    key = f.rsplit(".", 1)[0]
    for tag, src in (("before", f"data/raw/figures/{f}"), ("after", f"drawings/improved/{f}")):
        app_look(src).save(f"{out}/{key}.{tag}.png", optimize=True)
    rows.append({"n": n, "key": key, "choice": choice, "cover": cover, "leaf": leaf, "removed": removed})
json.dump(rows, open(f"{out}/rows.json", "w"), ensure_ascii=False)
print(len(rows), "drawings")
