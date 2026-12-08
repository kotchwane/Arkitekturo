"""Appends the agents' letters (build/letters/batch-NN.tsv) to pipeline/letters.tsv, after the letters placed before:
drawings already there are left as they are, and a letter placed twice (two batches) within 5 px is kept once.
usage: merge.py"""
import glob, os
P = "pipeline/letters.tsv"
MARK = "# Other articles: placed by eye by agents (tools/letters/batches.py, proposals from match.py), checked on a review page"
head = open(P, encoding="utf-8").read().split("\n" + MARK)[0].rstrip("\n") + "\n"
before = {l.split("\t")[0] for l in head.splitlines() if l.strip() and not l.startswith("#")}
rows = []
for f in sorted(glob.glob("build/letters/batch-*.tsv")):
    for l in open(f, encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if len(c) < 4 or c[0] in before or not os.path.exists("data/raw/figures/" + c[0]): continue
        try: x, y = int(float(c[2])), int(float(c[3]))
        except ValueError: continue
        q = "?" if len(c) > 4 and c[4].strip() == "?" else ""
        if any(r[0] == c[0] and r[1] == c[1] and abs(r[2] - x) <= 5 and abs(r[3] - y) <= 5 for r in rows): continue
        rows.append((c[0], c[1].strip(), x, y, q))
with open(P, "w", encoding="utf-8") as out:
    out.write(head + MARK + "\n")
    for r in rows: out.write("\t".join(map(str, r[:4])) + ("\t?" if r[4] else "") + "\n")
print(len(rows), "letters on", len({r[0] for r in rows}), "more drawings,", sum(1 for r in rows if r[4]), "guessed")
