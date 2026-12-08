"""The letters an article's text names that no drawing carries (so they stay plain text): what is left to place.
usage: unlinked.py <article title>   →  figure number, file, letter, block, context"""
import json, re, sys
sys.path.insert(0, "pipeline")
from captions import text_of
from letters import refs
title = sys.argv[1]
a = next(a for a in json.load(open("build/dictionnaire.json"))["articles"] if a["title"] == title)
bl = a["blocks"]
on = {}
for line in open("pipeline/letters.tsv", encoding="utf-8"):
    if line.strip() and not line.startswith("#"):
        f, l, *_ = line.rstrip("\n").split("\t"); on.setdefault(f, set()).add(l)
num = {re.sub(r"\s+", " ", b["n"]): b["f"] for b in bl if b.get("t") == "fig" and b.get("n")}
shown = [(k, b["f"]) for k, b in enumerate(bl) if b.get("t") == "fig" and b.get("f")]
for i, s, e, letter, n, _ in refs(bl):
    t = text_of(bl[i])
    named = [num[m] for m in re.findall(r"\bfig(?:ure)?s?\.?\s*(\d+)", t, re.I) if m in num]
    before = [f for k, f in reversed(shown) if k < i][:2]
    parts = re.findall(r"[A-Z]′?", letter)
    if any(f in on and all(p in on[f] for p in parts) for f in [num.get(n)] + named + before): continue
    print(f"fig. {n}\t{num.get(n)}\t{letter}\t[{i}]\t…{t[max(0, s-90):e+60]}…")
