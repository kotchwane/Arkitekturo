"""Proposals of engraved extras (extras.py) for every drawing not yet in pipeline/extras.tsv, and batches of about
50 drawings for the agents who check them by eye, articles richest in drawings first.
usage: propose.py  -> build/extras/proposals.tsv, build/extras/batches.json"""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from extras import extras

def one(f):
    try: return f, extras(f"data/raw/figures/{f}")
    except Exception as e: return f, []

if __name__ == "__main__":
    os.makedirs("build/extras", exist_ok=True)
    done = {l.split("\t")[0] for l in open("pipeline/extras.tsv", encoding="utf-8") if l.strip() and not l.startswith("#")}
    done |= {"Cathédrale"}
    arts = json.load(open("build/dictionnaire.json"))["articles"]
    cath = next(a for a in arts if a["title"] == "Cathédrale")
    seen = {b["f"] for b in cath["blocks"] if b.get("t") == "fig" and b.get("f")}
    by_art = []
    for a in arts:
        fs = []
        for b in a["blocks"]:
            f = b.get("f") if b.get("t") == "fig" else None
            if f and f not in seen and not f.lower().endswith(".svg") and os.path.exists(f"data/raw/figures/{f}"):
                seen.add(f); fs.append((b.get("n") or "", f))
        if fs: by_art.append((a["title"], fs))
    by_art.sort(key=lambda x: -len(x[1]))
    files = [f for _, fs in by_art for _, f in fs]
    with Pool(8) as p: props = dict(p.map(one, files, chunksize=8))
    with open("build/extras/proposals.tsv", "w") as o:
        for f in files:
            for x0, y0, x1, y1, k in props[f]: o.write(f"{f}\t{k}\t{x0}\t{y0}\t{x1}\t{y1}\n")
    batches, cur = [], []
    for title, fs in by_art:
        for n, f in fs:
            cur.append({"article": title, "n": n, "file": f, "proposals": [list(map(int, b[:4])) + [b[4]] for b in props[f]]})
            if len(cur) >= 50: batches.append(cur); cur = []
    if cur: batches.append(cur)
    json.dump(batches, open("build/extras/batches.json", "w"), ensure_ascii=False)
    print(len(files), "drawings,", len(batches), "batches; first articles:", [t for t, _ in by_art[:8]])
