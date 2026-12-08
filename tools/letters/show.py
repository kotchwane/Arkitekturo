"""Draws the letters of a letters file onto the drawing, to check them: a red circle on each, with the letter.
usage: show.py <letters.tsv> <file name> <out.png> [x0 y0 x1 y1]"""
import sys
from PIL import Image, ImageDraw, ImageFont
tsv, name, out = sys.argv[1:4]
im = Image.open(f"data/raw/figures/{name}").convert("RGB")
w, h = im.size
box = tuple(map(int, sys.argv[4:8])) if len(sys.argv) >= 8 else (0, 0, w, h)
rows = [l.rstrip("\n").split("\t")[:4] for l in open(tsv, encoding="utf-8") if l.strip() and not l.startswith("#")]
rows = [r for r in rows if r[0] == name]
im = im.crop(box); s = max(1, 1100 / max(im.size))
im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)
d = ImageDraw.Draw(im); f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15)
for _, letter, x, y in rows:
    X, Y = (int(x) - box[0]) * s, (int(y) - box[1]) * s
    r = 9 * s ** .5
    d.ellipse([X - r, Y - r, X + r, Y + r], outline=(220, 0, 0), width=2)
    d.text((X + r + 2, Y - r - 4), letter, fill=(220, 0, 0), font=f)
im.save(out); print(out, len(rows), "letters")
