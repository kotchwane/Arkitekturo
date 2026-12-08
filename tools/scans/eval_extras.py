"""How well extras.py finds the marks pipeline/extras.tsv has by eye: found / missed / false, per kind.
usage: eval_extras.py [--show]"""
import json, sys
sys.path.insert(0, "tools/scans")
from extras import extras
truth = {}
for line in open("pipeline/extras.tsv", encoding="utf-8"):
    if line.startswith("#") or not line.strip(): continue
    c = line.rstrip("\n").split("\t"); truth.setdefault(c[0], []).append((c[1], *map(int, c[2:6])))
a = next(a for a in json.load(open("build/dictionnaire.json"))["articles"] if a["title"] == "Cathédrale")
figs = [(b.get("n") or "", b["f"]) for b in a["blocks"] if b.get("t") == "fig" and b.get("f") and not b["f"].endswith(".svg")]
def hit(p, t):  # the centre of one inside the other
    cx, cy = (p[0] + p[2]) / 2, (p[1] + p[3]) / 2; tx, ty = (t[1] + t[3]) / 2, (t[2] + t[4]) / 2
    return (t[1] - 4 <= cx <= t[3] + 4 and t[2] - 4 <= cy <= t[4] + 4) or (p[0] - 4 <= tx <= p[2] + 4 and p[1] - 4 <= ty <= p[3] + 4)
stats = {}
for n, f in figs:
    got = extras(f"data/raw/figures/{f}")
    tr = [t for t in truth.get(f, []) if t[0] != "note"]
    for t in tr:
        ok = any(hit(p, t) for p in got)
        stats.setdefault(t[0], [0, 0, 0])[0 if ok else 1] += 1
        if not ok and "--show" in sys.argv: print("missed", t[0], f, t[1:])
    for p in got:
        if not any(hit(p, t) for t in tr):
            stats.setdefault(p[4], [0, 0, 0])[2] += 1
            if "--show" in sys.argv: print("false ", p[4], f, p[:4])
for k, (fo, mi, fa) in stats.items(): print(f"{k}: found {fo}, missed {mi}, false {fa}")
