"""His text around one drawing, with the letters it names: what to look for on the drawing.
usage: context.py <article title> <figure number>"""
import json, re, sys
sys.path.insert(0, "pipeline")
from captions import text_of
from letters import refs
title, n = sys.argv[1], sys.argv[2]
a = next(a for a in json.load(open("build/dictionnaire.json"))["articles"] if a["title"] == title)
bl = a["blocks"]
at = next(i for i, b in enumerate(bl) if b.get("t") == "fig" and b.get("n") == n)
print("file:", bl[at]["f"])
rs = refs(bl)
print("letters the text gives to it:", " ".join(sorted({l for _, _, _, l, f, _ in rs if f == n})))
# the paragraphs from the one before the drawing to the next drawing, and any paragraph naming "fig. n"
end = next((i for i in range(at + 1, len(bl)) if bl[i].get("t") == "fig"), len(bl))
shown = set(range(max(0, at - 2), end)) | {i for i, b in enumerate(bl) if b.get("t") == "p" and re.search(rf"\bfig\.?\s*{n}\b", text_of(b))}
for i in sorted(shown):
    if bl[i].get("t") == "p": print(f"\n[{i}] " + text_of(bl[i]))
