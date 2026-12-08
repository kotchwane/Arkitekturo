"""Render a few display treatments of an ink mask, for comparison."""
import sys, os
from PIL import Image
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
ink = Image.open(src); a = ink.getchannel("A")
themes = {"paper": ((246, 240, 227), (52, 40, 30)), "slate": ((28, 31, 36), (233, 226, 210)),
          "blueprint": ((22, 52, 92), (226, 236, 248)), "white": ((255, 255, 255), (0, 0, 0))}
for name, (bg, fg) in themes.items():
    base = Image.new("RGB", ink.size, bg); layer = Image.new("RGB", ink.size, fg)
    base.paste(layer, mask=a); base.save(os.path.join(out, f"{name}.png"))
