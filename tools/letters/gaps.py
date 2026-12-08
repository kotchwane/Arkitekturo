"""The letters the text names that no drawing carries yet (left as plain text), per drawing the text points to:
what a last pass by eye should look at (build/letters/gaps.json, batches of drawings like batches.json).
usage: gaps.py [per batch]"""
import json, os, re, sqlite3, sys, collections
sys.path.insert(0, "pipeline")
from letters import refs
from captions import text_of
per = int(sys.argv[1]) if len(sys.argv) > 1 else 30
db = sqlite3.connect("build/dictionnaire.db")
name = dict(db.execute("SELECT id, name FROM figures"))
gaps = collections.OrderedDict()
src = {a["title"]: a for a in json.load(open("build/dictionnaire.json"))["articles"]}
for title, blocks in db.execute("SELECT title, blocks FROM articles"):
    bl = json.loads(blocks)
    a = src.get(title)
    if not a: continue
    linked = collections.Counter()
    for i, b in enumerate(bl):
        for sp in b.get("s", []) if isinstance(b, dict) else []:
            if isinstance(sp, dict) and "lf" in sp: linked[i] += 1
    num = {re.sub(r"\s+", " ", b["n"]): b.get("f") for b in a["blocks"] if b.get("t") == "fig" and b.get("n")}
    per_block = collections.defaultdict(list)
    for i, s, e, l, n, _ in refs(a["blocks"]): per_block[i].append((l, n, s))
    for i, rs in per_block.items():
        if linked[i] >= len(rs): continue
        # which of them are unlinked: compare the letters in linked spans
        got = collections.Counter(sp["x"] for sp in bl[i].get("s", []) if isinstance(sp, dict) and "lf" in sp)
        for l, n, s in rs:
            if got[l] > 0: got[l] -= 1; continue
            f = (num.get(n) or "").replace(" ", "_")
            if not f: continue
            t = text_of(a["blocks"][i])
            d = gaps.setdefault((title, n), {"article": title, "n": n, "file": f, "letters": set(), "context": []})
            d["letters"].add(l)
            if len(d["context"]) < 6: d["context"].append(t[max(0, s - 80):s + 60])
items = [{**d, "letters": sorted(d["letters"])} for d in gaps.values()]
b = [items[i:i + per] for i in range(0, len(items), per)]
os.makedirs("build/letters", exist_ok=True)
json.dump(b, open("build/letters/gaps.json", "w"), ensure_ascii=False)
print(len(items), "drawings,", sum(len(d["letters"]) for d in items), "letters,", len(b), "batches")
