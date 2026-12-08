"""Sanity checks on the built database: every article parses into the shapes the app expects."""
import json, sqlite3, sys
db = sqlite3.connect(sys.argv[1]); errors = 0
ids = {r[0] for r in db.execute("SELECT id FROM articles")}
figs = {r[0] for r in db.execute("SELECT id FROM figures")}
def spans(ss, where):
    global errors
    for s in ss:
        if not isinstance(s.get("x"), str) or not s["x"]: errors += 1; print("empty span", where)
        if "l" in s and s["l"] not in ids: errors += 1; print("bad link", where, s["l"])
        if "n" in s and not isinstance(s["n"], int): errors += 1; print("bad note", where, s["n"])
for aid, title, blocks, notes in db.execute("SELECT id, title, blocks, notes FROM articles"):
    blocks, notes = json.loads(blocks), json.loads(notes)
    if not blocks: errors += 1; print("empty article", title)
    for b in blocks:
        if b["t"] == "fig":
            if b["fi"] not in figs: errors += 1; print("bad figure", title)
        elif b["t"] in ("p", "h"): spans(b["s"], title)
    for n in notes: spans(n, title + " (note)")
    calls = sum(1 for b in blocks for s in b.get("s", []) if "n" in s)
    if calls and calls < len(notes) // 2: print("warning: few note calls", title, calls, len(notes))
# Places: each mention points at the name in the text the app shows, and its snippet highlights the same.
texts = {}
for aid, blocks, notes in db.execute("SELECT id, blocks, notes FROM articles"):
    texts[aid] = ([ "".join(x.get("x", "") for x in b.get("s", [])) for b in json.loads(blocks)],
                  ["".join(x.get("x", "") for x in n) for n in json.loads(notes)])
places = {r[0] for r in db.execute("SELECT id FROM places")}
bad = 0
for pl, bid, art, part, idx, start, end, snip, hs, he in db.execute(
        'SELECT place, building, article, part, idx, start, "end", snippet, hs, he FROM mentions'):
    t = texts[art][part][idx]
    if pl not in places or not (0 <= start < end <= len(t)) or snip[hs:he] != t[start:end]:
        bad += 1
        if bad <= 5: print("bad mention", art, part, idx, repr(t[start:end]), repr(snip[hs:he]))
errors += bad
print("errors:", errors)
sys.exit(1 if errors else 0)
