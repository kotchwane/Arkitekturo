"""Grid over one of his drawings, to read the pixel position of its engraved letters.
usage: grid.py <file name> <out.png> [x0 y0 x1 y1]   (crop in original pixels; the grid is in original pixels)"""
import sys
from PIL import Image, ImageDraw, ImageFont
name, out = sys.argv[1], sys.argv[2]
im = Image.open(f"data/raw/figures/{name}").convert("RGB")
w, h = im.size
box = tuple(map(int, sys.argv[3:7])) if len(sys.argv) >= 7 else (0, 0, w, h)
im = im.crop(box)
s = max(1, 1100 / max(im.size))
im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)
d = ImageDraw.Draw(im); f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 13)
step = 10 if box != (0, 0, w, h) and (box[2] - box[0]) < 300 else 25 if box != (0, 0, w, h) else 50
for x in range((box[0] // step) * step, box[2], step):
    X = (x - box[0]) * s
    if X < 0: continue
    big = x % (step * 4) == 0
    d.line([(X, 0), (X, im.size[1])], fill=(0, 150, 255) if big else (175, 220, 255), width=1)
    if big: d.text((X + 2, 2), str(x), fill=(0, 0, 230), font=f)
for y in range((box[1] // step) * step, box[3], step):
    Y = (y - box[1]) * s
    if Y < 0: continue
    big = y % (step * 4) == 0
    d.line([(0, Y), (im.size[0], Y)], fill=(0, 150, 255) if big else (175, 220, 255), width=1)
    if big: d.text((2, Y + 2), str(y), fill=(0, 0, 230), font=f)
im.save(out); print(out, "original size", w, h)
