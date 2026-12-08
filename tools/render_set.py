"""Render ink masks in a named theme. Usage: render_set.py THEME OUT_DIR INK_FILE..."""
import sys, os
from PIL import Image
themes = {"paper": ((246, 240, 227), (52, 40, 30)), "slate": ((28, 31, 36), (233, 226, 210)),
          "blueprint": ((22, 52, 92), (226, 236, 248))}
bg, fg = themes[sys.argv[1]]; out = sys.argv[2]; os.makedirs(out, exist_ok=True)
for f in sys.argv[3:]:
    ink = Image.open(f); base = Image.new("RGB", ink.size, bg)
    base.paste(Image.new("RGB", ink.size, fg), mask=ink.getchannel("A"))
    name = os.path.splitext(os.path.basename(f))[0]
    base.save(os.path.join(out, f"{name}.{sys.argv[1]}.png"), optimize=True)
