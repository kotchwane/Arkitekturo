"""Batches of drawings whose letters the text names, with template-matching proposals, for agents to place by eye
(build/letters/batches.json, one list per batch). Drawings already in letters.tsv are left out.
usage: batches.py [per batch]"""
import json, os, re, sys, collections
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "pipeline"); sys.path.insert(0, "tools/letters")
from letters import refs
from match import propose, templates

per = int(sys.argv[1]) if len(sys.argv) > 1 else 25
done = {l.split("\t")[0] for l in open("pipeline/letters.tsv", encoding="utf-8") if l.strip() and not l.startswith("#")}
arts = json.load(open("build/dictionnaire.json"))["articles"]
want = collections.OrderedDict()
for a in arts:
    bl = a["blocks"]
    num = {re.sub(r"\s+", " ", b["n"]): b.get("f") for b in bl if b.get("t") == "fig" and b.get("n")}
    for i, s, e, l, n, _ in refs(bl):
        f = num.get(n)
        f = f and f.replace(" ", "_")
        if not f or not os.path.exists("data/raw/figures/" + f) or f in done or f.endswith(".svg"): continue
        d = want.setdefault(f, {"article": a["title"], "n": n, "file": f, "letters": set()})
        if d["article"] == a["title"]: d["letters"].update(re.findall(r"[A-Z]′?", l))
T = templates()


def one(d):
    try: p = propose("data/raw/figures/" + d["file"], d["letters"], T, k=3)
    except Exception as e: print(d["file"], e); p = {}
    return {**d, "letters": sorted(d["letters"]), "proposals": p}


if __name__ == "__main__":
    with ProcessPoolExecutor(max(1, os.cpu_count() // 2)) as ex: items = list(ex.map(one, want.values(), chunksize=8))
    os.makedirs("build/letters", exist_ok=True)
    b = [items[i:i + per] for i in range(0, len(items), per)]
    json.dump(b, open("build/letters/batches.json", "w"), ensure_ascii=False)
    print(len(items), "drawings,", sum(len(d["letters"]) for d in items), "letters,", len(b), "batches")
