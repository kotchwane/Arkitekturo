"""Turn a scanned line drawing into an 'ink mask': a PNG whose alpha is the ink and whose
colour is a single ink colour. The app can then tint it (sepia on paper, chalk on slate,
highlight colours) with no new asset. Usage: ink.py OUT_DIR FILE..."""
import sys, os
from PIL import Image, ImageOps
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for f in sys.argv[2:]:
    im = Image.open(f)
    if im.mode in ("LA", "RGBA", "P"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    g = im.convert("L")
    # Levels: paper (>= 235) becomes fully transparent, ink (<= 60) fully opaque.
    lo, hi = 60, 235
    a = g.point(lambda v: 0 if v >= hi else 255 if v <= lo else int(255 * (hi - v) / (hi - lo)))
    ink = Image.new("RGBA", g.size, (20, 18, 16, 0)); ink.putalpha(a)
    ink.save(os.path.join(out, os.path.basename(f)), optimize=True)
    print(os.path.basename(f), g.size)
