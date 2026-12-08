"""What the app shows for one town: its buildings, with their mentions and drawings (the sentence that captions each),
to check by eye that each drawing and mention is under the right building.
usage: report.py <place name> [<département>]   (reads build/dictionnaire.db)"""
import json, sqlite3, sys
db = sqlite3.connect("build/dictionnaire.db")
name, dept = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
pl = db.execute("SELECT id, name, dept FROM places WHERE name = ?" + (" AND dept = ?" if dept else ""), (name, dept) if dept else (name,)).fetchall()
if len(pl) != 1: sys.exit(f"{len(pl)} places: {pl}")
pid = pl[0][0]
art = dict(db.execute("SELECT id, title FROM articles"))
fig = dict(db.execute("SELECT id, name FROM figures"))
bs = [(None, "(the town itself)")] + db.execute("SELECT id, name FROM buildings WHERE place = ? ORDER BY nmention DESC", (pid,)).fetchall()
for bid, bname in bs:
    cond = "building IS NULL" if bid is None else "building = ?"
    args = (pid,) if bid is None else (pid, bid)
    ms = db.execute(f"SELECT article, snippet FROM mentions WHERE place = ? AND {cond}", args).fetchall()
    fs = db.execute(f"SELECT figure, article, n, caption FROM place_figures WHERE place = ? AND {cond}", args).fetchall()
    print(f"\n## {bname}: {len(ms)} mentions, {len(fs)} drawings")
    for f, a, n, c in fs:
        print(f"  [fig] {art[a]}, fig. {n} — {fig[f]} — {(c or '').strip()[:170]}")
    for a, sn in ms[:400]:
        print(f"  [txt] {art[a]} — {(sn or '').strip()[:150]}")
