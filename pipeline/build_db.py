"""Build the app's SQLite database from build/dictionnaire.json and the figure metadata.

Usage: python -I pipeline/build_db.py build/dictionnaire.json data/raw/figures/figures-info.json build/places.json OUT.db

Tables
  articles(id, slug, title, sort_key, vol, page, nfig, blocks, notes)   blocks/notes: JSON (see wikitext.py)
  figures(id, name, w, h)              the asset is figures/<id>.webp
  links(src, dst)                      article → article ("voy. ARC-BOUTANT")
  search (FTS4, unicode61, contentless) title and body, the index only (snippets: the app, from the articles); case and accents ignored
  meta(key, value)
  places(id, name, names, dept, lat, lon, nmention, nfig, fold)     towns; names: other spellings (JSON)
  buildings(id, place, name, kind, dedication, nmention, nfig, fold)
  mentions(id, place, building, article, part, idx, start, end, snippet, hs, he, kind, ctx, cat, cnum, cnote)
      part 0 = paragraph blocks[idx], 1 = note notes[idx]; start/end in that text; snippet: the sentence
      (note calls taken out); kind 1: a book reference in a note (shown apart); ctx: for a note, the sentence
      that calls it; cat: for a line of the church catalogue of Église, "Seine · Arrond. de Paris", the snippet
      then being the one church, and cnum/cnote its note (number, text)
      around it, with the name at [hs, he)
  place_figures(place, building, figure, article, n, caption, cblock)
      n: the figure's number in that article; caption: his sentence that calls it, in blocks[cblock]
  captions(figure, caption)       his sentence that calls the drawing (pipeline/captions.py)
  labels, labelled, part_points   "Toucher le dessin" (pipeline/labels.tsv, labelled.tsv, parts_map.tsv)
  intros                          the opening of each article, in his words (captions.intro)
  letters(figure, letter, x, y)   the engraved letters of the drawings (pipeline/letters.tsv); in the text,
                                  {"lf": figure} on a letter, {"ff": figure} on the number of a call "fig. 3"
  centuries(place, building, article, century)   from the Wikisource index ("XIIe, XIIIe"); building may be null
"""
import json, re, sqlite3, sys, os, unicodedata

DB_VERSION = 1


def search_key(s):
    """The searched form: folded, punctuation as spaces ("saint leu d esserent")."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", fold(s)).split())


def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("œ", "oe").replace("æ", "ae").replace("’", "'")


def sentence(text, start, end, width=220):
    """The sentence around [start, end), cut to about `width` characters; returns (snippet, hs, he)."""
    a = max((m.end() for m in re.finditer(r"[.;!?]\s", text[:start])), default=0)
    b = next((m.start() + 1 for m in re.finditer(r"[.;!?](\s|$)", text[end:]) ), len(text) - end) + end
    if end - a > width * 0.6: a = max(a, start - int(width * 0.45)); a = text.find(" ", a) + 1 or a
    if b - a > width: b = min(b, max(end + int(width * 0.4), a + width)); b = text.rfind(" ", end, b) if text.rfind(" ", end, b) > end else b
    pre = "…" if a > 0 and (text[a - 2:a].strip() not in (".", "!", "?") or text[a:a + 1].islower()) else ""
    post = "…" if b < len(text) and text[b - 1] not in ".;!?" else ""
    snip = pre + text[a:b].strip() + post
    hs = len(pre) + (start - a) - (len(text[a:b]) - len(text[a:b].lstrip()))
    return snip, hs, hs + (end - start)


def main(src, info_path, places_path, out):
    d = json.load(open(src))
    info = json.load(open(info_path)) if os.path.exists(info_path) else {}
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE articles(id INTEGER PRIMARY KEY, slug TEXT UNIQUE, title TEXT, sort_key TEXT, vol INTEGER,
                              page INTEGER, nfig INTEGER, blocks TEXT, notes TEXT);
        CREATE TABLE figures(id INTEGER PRIMARY KEY, name TEXT UNIQUE, w INTEGER, h INTEGER);
        CREATE TABLE links(src INTEGER, dst INTEGER, PRIMARY KEY(src, dst)) WITHOUT ROWID;
        CREATE VIRTUAL TABLE search USING fts4(title, body, content="", tokenize=unicode61);
        CREATE TABLE places(id INTEGER PRIMARY KEY, name TEXT, names TEXT, dept TEXT, lat REAL, lon REAL,
                            nmention INTEGER, nfig INTEGER, fold TEXT);
        CREATE TABLE buildings(id INTEGER PRIMARY KEY, place INTEGER, name TEXT, kind TEXT, dedication TEXT,
                               nmention INTEGER, nfig INTEGER, fold TEXT);
        CREATE TABLE mentions(id INTEGER PRIMARY KEY, place INTEGER, building INTEGER, article INTEGER, part INTEGER,
                              idx INTEGER, start INTEGER, "end" INTEGER, snippet TEXT, hs INTEGER, he INTEGER,
                              kind INTEGER, ctx TEXT, cat TEXT, cnum INTEGER, cnote TEXT);
        CREATE TABLE place_figures(place INTEGER, building INTEGER, figure INTEGER, article INTEGER, n TEXT,
                                   caption TEXT, cblock INTEGER);
        CREATE TABLE centuries(place INTEGER, building INTEGER, article INTEGER, century TEXT);
    """)
    arts = d["articles"]
    renumber(arts, os.path.join(os.path.dirname(__file__), "extras.tsv"))
    ids = {a["id"]: i + 1 for i, a in enumerate(arts)}  # ids follow alphabetical order
    fig_ids = {}
    frozen = {}
    for line in open(os.path.join(os.path.dirname(__file__), "figure_ids.tsv"), encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            i, n = line.rstrip("\n").split("\t"); frozen[n] = int(i)
    taken = set(frozen.values())

    def fig_id(name):
        """Its frozen id (pipeline/figure_ids.tsv), else the next one free: the ids never shift."""
        if name not in fig_ids:
            if name in frozen: fig_ids[name] = frozen[name]
            else:
                fig_ids[name] = max(taken) + 1; taken.add(fig_ids[name])
            ii = info.get(name) or info.get(name.replace("_", " ")) or {}
            db.execute("INSERT INTO figures VALUES (?,?,?,?)", (fig_ids[name], name, ii.get("width"), ii.get("height")))
        return fig_ids[name]

    for a in arts:
        aid = ids[a["id"]]; body = []; targets = set()
        for b in a["blocks"]:
            if b["t"] == "fig":
                b["fi"] = fig_id(b.pop("f"))
                ii = db.execute("SELECT w, h FROM figures WHERE id=?", (b["fi"],)).fetchone()
                if ii[0]: b["w"], b["h"] = ii
            for s in b.get("s", []):
                if "l" in s:
                    s["l"] = ids[s["l"]]; targets.add(s["l"])
                if "n" not in s:
                    body.append(s["x"])
            body.append("\n")
        for note in a["notes"]:
            for s in note:
                if "l" in s:
                    s["l"] = ids[s["l"]]; targets.add(s["l"])
            body.append(" ".join(s["x"] for s in note))
        db.execute("INSERT INTO articles VALUES (?,?,?,?,?,?,?,?,?)",
                   (aid, a["id"], a["title"], a["key"], a["vol"], a["page"], sum(1 for b in a["blocks"] if b["t"] == "fig"),
                    json.dumps(a["blocks"], ensure_ascii=False, separators=(",", ":")),
                    json.dumps(a["notes"], ensure_ascii=False, separators=(",", ":"))))
        db.executemany("INSERT INTO links VALUES (?,?)", [(aid, t) for t in targets if t != aid])
        db.execute("INSERT INTO search(docid, title, body) VALUES (?,?,?)", (aid, a["title"], "".join(body)))
    if places_path and os.path.exists(places_path):
        add_places(db, json.load(open(places_path)), arts, ids, fig_ids)
    add_captions(db, arts, ids, fig_ids)
    add_intros(db, arts, ids)
    add_parts(db, os.path.join(os.path.dirname(__file__), "parts.tsv"))
    add_labels(db, os.path.join(os.path.dirname(__file__), "labels.tsv"), os.path.join(os.path.dirname(__file__), "labelled.tsv"))
    add_parts_map(db, os.path.join(os.path.dirname(__file__), "parts_map.tsv"))
    add_letters(db, os.path.join(os.path.dirname(__file__), "letters.tsv"))
    add_engravers(db, os.path.join(os.path.dirname(__file__), "extras.tsv"))
    db.executemany("INSERT INTO meta VALUES (?,?)", [
        ("version", str(DB_VERSION)),
        ("source", "fr.wikisource.org, Dictionnaire raisonné de l’architecture française du XIe au XVIe siècle (CC BY-SA 4.0)"),
    ])
    db.execute("INSERT INTO search(search) VALUES ('optimize')")
    db.commit(); db.execute("VACUUM"); db.close()
    print(f"{len(arts)} articles, {len(fig_ids)} figures, {os.path.getsize(out) // 1024} KB")


def renumber(arts, path):
    """The figure numbers as engraved on the drawings (read by eye, pipeline/extras.tsv), where the transcription's
    differ or are missing: in some articles they shift by one from a plate holding two figures on (Clocher: the plate
    engraved 2 and 3 is "fig. 2", so the drawing engraved 4 is "fig. 3"…), and a call "fig. 3" opened the wrong
    drawing. A plate holding several figures gets all its numbers ("2 et 3"). Only well-formed numbers, only for a
    drawing of one article, and never a number another drawing of the article already carries."""
    if not os.path.exists(path): return
    eng = {}
    for line in open(path, encoding="utf-8"):
        c = line.rstrip("\n").split("\t")
        if line.startswith("#") or len(c) < 7 or c[1] != "number": continue
        t = re.sub(r"\s+", " ", c[6].strip().rstrip(".")).lower()
        if re.fullmatch(r"\d{1,3}(?: (?:bis|ter|quater))?", t): eng.setdefault(c[0], set()).add(t)
    homes = {}
    for a in arts:
        for b in a["blocks"]:
            if b.get("t") == "fig" and b.get("f"): homes.setdefault(b["f"].replace(" ", "_"), set()).add(a["id"])
    hand = {}
    hp = os.path.join(os.path.dirname(path), "figure_numbers.tsv")
    if os.path.exists(hp):
        for line in open(hp, encoding="utf-8"):
            c = line.rstrip("\n").split("\t")
            if line.strip() and not line.startswith("#"): hand[c[0]] = c[1]
    key = lambda n: (int(re.match(r"\d+", n).group()), n)
    changed = 0
    for a in arts:
        figs = [b for b in a["blocks"] if b.get("t") == "fig" and b.get("f")]
        for b in figs:
            f = b["f"].replace(" ", "_")
            if f in hand and b.get("n") != hand[f]: b["n0"] = b.get("n"); b["n"] = hand[f]; changed += 1
        figs = [b for b in figs if b["f"].replace(" ", "_") not in hand]
        want = {}
        for b in figs:
            f = b["f"].replace(" ", "_")
            e = eng.get(f)
            if not e or len(homes.get(f, ())) > 1: continue
            n = re.sub(r"\s+", " ", b.get("n") or "").lower()
            if n in e and len(e) == 1: continue
            want[id(b)] = sorted(e, key=key)
        # a number the engraving gives to two drawings of the article: a misreading, leave both
        claimed = {}
        for b in figs:
            for n in want.get(id(b), [re.sub(r"\s+", " ", b.get("n") or "").lower()]):
                claimed.setdefault(n, []).append(id(b))
        for b in figs:
            ns = want.get(id(b))
            if not ns or any(len(claimed.get(n, [])) > 1 for n in ns): continue
            new = _numbers(ns)
            if new != (b.get("n") or ""):
                b["n0"] = b.get("n"); b["n"] = new; changed += 1
                if len(ns) > 1: b["ns"] = ns          # each of them, for the calls "fig. 58"
    print(f"figure numbers set from the engraving on {changed} drawings")


def _numbers(ns):
    """"2 et 3", "29, 30 et 31", "57 à 72" (a run of four or more)."""
    if len(ns) == 1: return ns[0]
    if len(ns) >= 4 and all(n.isdigit() for n in ns) and [int(n) for n in ns] == list(range(int(ns[0]), int(ns[0]) + len(ns))):
        return f"{ns[0]} à {ns[-1]}"
    return ", ".join(ns[:-1]) + " et " + ns[-1]


def add_parts(db, path):
    """ "Où regardez-vous ?": parts(id, name, figure) in the order of a visit; part_articles(part, article, n)."""
    db.executescript("""
        CREATE TABLE parts(id INTEGER PRIMARY KEY, name TEXT, figure INTEGER);
        CREATE TABLE part_articles(part INTEGER, article INTEGER, n INTEGER);
    """)
    by_title = {t: i for i, t in db.execute("SELECT id, title FROM articles")}
    by_fig = {n: i for i, n in db.execute("SELECT id, name FROM figures")}
    seen, k = {}, 0
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"): continue
        name, cover, titles = line.split("\t")
        k += 1
        if cover not in by_fig: sys.exit(f"parts.tsv: no drawing {cover!r}")
        db.execute("INSERT INTO parts VALUES (?,?,?)", (k, name, by_fig[cover]))
        for n, t in enumerate(titles.split("|")):
            if t not in by_title: sys.exit(f"parts.tsv: no article {t!r} ({name})")
            if t in seen: sys.exit(f"parts.tsv: {t!r} in {seen[t]!r} and {name!r}")
            seen[t] = name
            db.execute("INSERT INTO part_articles VALUES (?,?,?)", (k, by_title[t], n))


def add_parts_map(db, path):
    """part_points(figure, x, y, part): the parts of the church placed on his ideal cathedral."""
    db.execute("CREATE TABLE part_points(figure INTEGER, x REAL, y REAL, part INTEGER)")
    figs = {n: (i, w, h) for i, n, w, h in db.execute("SELECT id, name, w, h FROM figures")}
    parts = {n: i for i, n in db.execute("SELECT id, name FROM parts")}
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        f, x, y, part = line.rstrip("\n").split("\t")
        if f not in figs: sys.exit(f"parts_map.tsv: no drawing {f!r}")
        if part not in parts: sys.exit(f"parts_map.tsv: no part {part!r}")
        i, w, h = figs[f]
        db.execute("INSERT INTO part_points VALUES (?,?,?,?)", (i, int(x) / w, int(y) / h, parts[part]))


def add_captions(db, arts, ids, fig_ids):
    """captions(figure, caption): his sentence that calls each numbered drawing, in its article."""
    sys.path.insert(0, os.path.dirname(__file__))
    from captions import calls
    db.execute("CREATE TABLE captions(figure INTEGER PRIMARY KEY, caption TEXT)")
    for a in arts:
        c = calls(a["blocks"])
        for b in a["blocks"]:
            # by now the block holds the drawing's id ("fi") rather than its file
            fi = b.get("fi") or fig_ids.get(b.get("f"))
            if b.get("t") == "fig" and b.get("n") in c and fi:
                db.execute("INSERT OR IGNORE INTO captions VALUES (?,?)", (fi, c[b["n"]][1]))


def add_letters(db, path):
    """letters(figure, letter, x, y, guess): the engraved letters of his drawings, x and y as fractions of it; guess = 1
    for a letter his text names but the engraving lacks, placed where the text puts it (letters.tsv, 5th column "?").
    In the text, two kinds of span pointing at a drawing of the same article:
      {"x": "L", "lf": figure id}: an engraved letter ("en L"), when the drawing it refers to carries it (the one
          letters.refs() gives, else another named in the paragraph, else one of the drawings shown just before);
      {"x": "3", "ff": figure id}: the number of a call to a drawing ("fig. 3", "(fig. 3 et 4)"), not "voy. X, fig. 3"."""
    sys.path.insert(0, os.path.dirname(__file__))
    from letters import refs, FIG
    from captions import text_of, CALL
    db.execute("CREATE TABLE letters(figure INTEGER, letter TEXT, x REAL, y REAL, guess INTEGER)")
    figs = {n: (i, w, h) for i, n, w, h in db.execute("SELECT id, name, w, h FROM figures")}
    on = {}
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        f, letter, x, y, *q = line.rstrip("\n").split("\t")
        if f not in figs and f.replace("_", " ") in figs: f = f.replace("_", " ")   # the file name on disk
        if f not in figs: sys.exit(f"letters.tsv: no drawing {f!r}")
        i, w, h = figs[f]
        db.execute("INSERT INTO letters VALUES (?,?,?,?,?)", (i, letter, int(x) / w, int(y) / h, int(q[:1] == ["?"])))
        on.setdefault(i, set()).add(letter)
    nl = nf = 0
    used = set()                      # (figure id, letter) that the text links to
    for aid, blocks in db.execute("SELECT id, blocks FROM articles").fetchall():
        bl = json.loads(blocks)
        num = {}                      # figure number -> id
        shown = []                    # (block index, figure id), in order
        for k, b in enumerate(bl):
            if b.get("t") == "fig" and "fi" in b:
                shown.append((k, b["fi"]))
                full = re.sub(r"\s+", " ", b.get("n") or "")
                for n in [full] + b.get("ns", []):
                    if n: num.setdefault(n, b["fi"])
        if not num: continue
        cuts = {}
        if any(fi in on for _, fi in shown):
            for i, s, e, letter, n, said in refs(bl):
                named = [num[a or b] for a, b in FIG.findall(text_of(bl[i])) if (a or b) in num]
                before = [fi for k, fi in reversed(shown) if k < i][:2]
                after = [fi for k, fi in shown if k > i][:1]   # the text often comes before its drawing
                # every letter of a group ("FG") must be on the drawing
                parts = re.findall(r"[A-Za-z]′?", letter)
                # the drawing named in the sentence; else one named in the paragraph (« Deux autres tours A » after
                # « (voy. fig. 12) »), else the last ones shown
                order = ([num.get(n)] + named + before if said else named + [num.get(n)] + before) + after
                fig = next((fi for fi in order if fi in on and (letter in on[fi] or all(p in on[fi] for p in parts))), None)
                if fig: cuts.setdefault(i, []).append((s, e, "lf", fig)); nl += 1; used.update((fig, q) for q in parts + [letter])
        for i, b in enumerate(bl):
            if b.get("t") not in ("p", "h"): continue
            t = text_of(b)
            for m in CALL.finditer(t):
                o = t.rfind("(", 0, m.start())
                # « (voy. Architecture religieuse, fig. 3) » is another article's; « (voy. le plan de ce premier
                # étage, fig. 3) » is this one's
                v = t.rfind("voy", o + 1, m.start())
                if v >= 0 and o > t.rfind(")", 0, m.start()) and re.match(r"voy\.?\s+(?:l’article\s+|les articles\s+)?[A-ZÉÈÀ]", t[v:m.start()]): continue
                for d in re.finditer(r"\d+(?:\s*(?:bis|ter))?", m.group(1)):
                    fi = num.get(re.sub(r"\s+", " ", d.group(0)))
                    if fi: cuts.setdefault(i, []).append((m.start(1) + d.start(), m.start(1) + d.end(), "ff", fi)); nf += 1
        for i, cs in cuts.items():
            bl[i]["s"] = _cut(bl[i]["s"], cs)
        if cuts: db.execute("UPDATE articles SET blocks = ? WHERE id = ?", (json.dumps(bl, ensure_ascii=False, separators=(",", ":")), aid))
    # a letter no text links to is not drawn (the user, 2026-12-06: a ring that leads nowhere looks broken)
    rows = db.execute("SELECT rowid, figure, letter FROM letters").fetchall()
    gone = [(r,) for r, f, l in rows if (f, l) not in used]
    db.executemany("DELETE FROM letters WHERE rowid = ?", gone)
    print(f"{len(rows) - len(gone)} letters drawn ({len(gone)} engraved but named by no text, left out); in the text, {nl} letters and {nf} figure calls linked")


KNOWN_ENGRAVERS = {
    "PÉGARD": "Pégard", "A. PÉGARD": "A. Pégard", "E. GUILLAUMOT": "E. Guillaumot", "GUILLAUMOT": "Guillaumot",
    "GUILLAUMOT JEUNE": "Guillaumot jeune", "LOUIS GUILLAUMOT": "Louis Guillaumot", "BADOUREAU": "Badoureau",
    "HU": "Hu", "LACOSTE": "Lacoste", "LACOSTE AÎNÉ": "Lacoste aîné", "DEBRAINE": "Debraine", "F. SIMON": "F. Simon", "GAUCHEREL": "Gaucherel", "ROSE": "Rose", "BESCHERER": "Bescherer", "J. BESCHERER": "J. Bescherer",
}


def add_engravers(db, path):
    """The engraver of a drawing, read from his signature on it ("PÉGARD SC."), which the improved drawings leave
    out: kept as "g" in the article's drawing blocks, for the caption ("gravé par Pégard")."""
    if not os.path.exists(path): return
    by = {}
    for line in open(path, encoding="utf-8"):
        if line.startswith("#") or not line.strip(): continue
        c = line.rstrip("\n").split("\t")
        if len(c) > 6 and c[1] == "signature":
            name = re.sub(r"\b(?:SC|SCULP\w*|DEL|DELIN\w*|INV)\b\.?", "", c[6], flags=re.I).strip(" .,")
            name = re.sub(r"\s*\([^)]*\)", "", name).strip(" .,")            # "(1/2)", "(vertical)": the agents' notes
            name = re.sub(r"\s+S$", "", name)                                 # the S of a split "SC."
            name = re.sub(r"\s+", " ", name.upper().replace("PEGARD", "PÉGARD").replace("BAUDUREAU", "BADOUREAU").replace("AINÉ", "AÎNÉ"))
            # only names read with confidence; a faint or half-read one ("?OUARD", "G. JUNIOR": Guillaumot jeune?) gets
            # no credit rather than a guess
            name = KNOWN_ENGRAVERS.get(name)
            if not name: continue
            by.setdefault(c[0], name)
    ids = {n: i for i, n in db.execute("SELECT id, name FROM figures")}
    eng = {ids[f]: n for f, n in by.items() if f in ids}
    n = 0
    for aid, blocks in db.execute("SELECT id, blocks FROM articles").fetchall():
        bl = json.loads(blocks); hit = False
        for b in bl:
            if b.get("t") == "fig" and b.get("fi") in eng: b["g"] = eng[b["fi"]]; hit = True; n += 1
        if hit: db.execute("UPDATE articles SET blocks = ? WHERE id = ?", (json.dumps(bl, ensure_ascii=False, separators=(",", ":")), aid))
    print(f"engravers named on {n} drawings")


def _cut(spans, cuts):
    """The spans with each [s, e) of the text (footnote calls left out, as text_of) in a span of its own carrying
    {key: figure id}. Text inside a link to an article stays as it is; overlapping cuts keep the first."""
    out, pos = [], 0
    kept, end = [], -1
    for c in sorted(cuts):
        if c[0] >= end: kept.append(c); end = c[1]
    for sp in spans:
        if "n" in sp: out.append(sp); continue
        x = sp.get("x", ""); a = pos; pos += len(x)
        inner = [(s - a, e - a, k, f) for s, e, k, f in kept if s >= a and e <= pos]
        if not inner or "l" in sp: out.append(sp); continue
        k0 = 0
        for s, e, key, f in inner:
            if s > k0: out.append({**sp, "x": x[k0:s]})
            out.append({**sp, "x": x[s:e], key: f})
            k0 = e
        if k0 < len(x): out.append({**sp, "x": x[k0:]})
    return out


def add_intros(db, arts, ids):
    """intros(article, text): the opening of each article in his words, shown under a name touched on a drawing."""
    from captions import intro
    db.execute("CREATE TABLE intros(article INTEGER PRIMARY KEY, text TEXT)")
    db.executemany("INSERT INTO intros VALUES (?,?)", [(ids[a["id"]], t) for a in arts if (t := intro(a["blocks"]))])


def add_labels(db, path, titles_path):
    """Names placed on drawings: labels(figure, x, y, name, article), x and y as fractions of the drawing;
    labelled(figure, title, ord): each such drawing's title, in the order shown."""
    db.execute("CREATE TABLE labels(figure INTEGER, x REAL, y REAL, name TEXT, article INTEGER, source INTEGER, n TEXT)")
    db.execute("CREATE TABLE labelled(figure INTEGER PRIMARY KEY, title TEXT, ord INTEGER, grp TEXT)")
    # The article each drawing belongs to, and its number there: "Cathédrale, fig. 4".
    home = {}
    for aid, blocks in db.execute("SELECT id, blocks FROM articles"):
        for b in json.loads(blocks):
            if b.get("t") == "fig" and "fi" in b: home.setdefault(b["fi"], (aid, b.get("n")))
    by_title = {t: i for i, t in db.execute("SELECT id, title FROM articles")}
    figs = {n: (i, w, h) for i, n, w, h in db.execute("SELECT id, name, w, h FROM figures")}
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"): continue
        f, x, y, name, title = line.split("\t")
        if f not in figs: sys.exit(f"labels.tsv: no drawing {f!r}")
        if title not in by_title: sys.exit(f"labels.tsv: no article {title!r}")
        i, w, h = figs[f]
        src, n = home.get(i, (None, None))
        db.execute("INSERT INTO labels VALUES (?,?,?,?,?,?,?)", (i, int(x) / w, int(y) / h, name, by_title[title], src, n))
    for k, line in enumerate(l for l in open(titles_path, encoding="utf-8") if l.strip() and not l.startswith("#")):
        f, title, grp = line.rstrip("\n").split("\t")
        if f not in figs: sys.exit(f"labelled.tsv: no drawing {f!r}")
        db.execute("INSERT INTO labelled VALUES (?,?,?,?)", (figs[f][0], title, k, grp))
    untitled = db.execute("SELECT DISTINCT f.name FROM labels l JOIN figures f ON f.id = l.figure WHERE l.figure NOT IN (SELECT figure FROM labelled)").fetchall()
    if untitled: sys.exit(f"labelled.tsv: no title for {[u[0] for u in untitled]}")


def add_places(db, pl, arts, ids, fig_ids):
    """Places and buildings that have at least one mention or drawing; ids renumbered from 1."""
    sys.path.insert(0, os.path.dirname(__file__))
    import mention_text as mt
    spans = {}
    for i, a in enumerate(arts):
        for j, b in enumerate(a["blocks"]):
            if b.get("t") in ("p", "h"): spans[(i, "b", j)] = b.get("s", [])
        for j, n in enumerate(a["notes"]):
            spans[(i, "n", j)] = n
    # Places of publication ("Amiens, 1847.") are no mentions.
    pl["mentions"] = [m for m in pl["mentions"] if m["where"] == "b" or not mt.is_publication(
        "".join(s.get("x", "") for s in spans[(m["article"], "n", m["index"])]), m["start"], m["end"])]
    labels = {}  # (article, block) → catalogue label
    for i, a in enumerate(arts):
        dept = None
        for j, b in enumerate(a["blocks"]):
            if b.get("t") != "p" or not b.get("s"): continue
            lab = mt.catalogue_label(b["s"], dept)
            if lab: dept = lab[0]; labels[(i, j)] = lab
    call_block = {}  # (article, note number) → block that calls it
    for i, a in enumerate(arts):
        for j, b in enumerate(a["blocks"]):
            for s in b.get("s", []):
                if "n" in s: call_block.setdefault((i, int(s["n"])), j)
    used_p = {m["place"] for m in pl["mentions"]} | {f["place"] for f in pl["figures"]}
    used_b = {m["building"] for m in pl["mentions"] if m["building"] is not None and "merged_into" not in pl["buildings"][m["building"]]} | \
             {f["building"] for f in pl["figures"] if f["building"] is not None}
    pid = {p["id"]: k + 1 for k, p in enumerate(sorted((p for p in pl["places"] if p["id"] in used_p), key=lambda p: fold(p["name"])))}
    bid = {b["id"]: k + 1 for k, b in enumerate(b for b in pl["buildings"] if b["id"] in used_b)}
    nm_p, nm_b, nf_p, nf_b = {}, {}, {}, {}
    rows = []
    for m in pl["mentions"]:
        sp = spans[(m["article"], m["where"], m["index"])]
        st = m.get("from", m["start"])  # from the building's name when there is one ("Saint-Eustache de Paris")
        snip, hs, he = mt.snippet(sp, st, m["end"])
        kind, ctx, cat, cnum, cnote = 0, None, None, None, None
        if m["where"] == "n":
            if mt.is_book(snip): kind = 1
            cb = call_block.get((m["article"], m["index"] + 1))
            if cb is not None and (m["article"], cb) in labels:     # a note of the church catalogue
                cat = mt.catalogue_cat(labels[(m["article"], cb)])
                ctx = mt.catalogue_item_of_call(arts[m["article"]]["blocks"][cb]["s"], m["index"] + 1)
            elif cb is not None: ctx = mt.calling_sentence(arts[m["article"]]["blocks"][cb]["s"], m["index"] + 1)
        elif (m["article"], m["index"]) in labels:
            cat = mt.catalogue_cat(labels[(m["article"], m["index"])])
            snip, hs, he, cnum = mt.catalogue_item(sp, m["start"], m["end"])
            st = m["start"]  # the catalogue's line shows the town
            if cnum and cnum <= len(arts[m["article"]]["notes"]):
                cnote = "".join(s.get("x", "") for s in arts[m["article"]]["notes"][cnum - 1]).strip()
            else: cnum = None
        b = bid.get(m["building"]) if m["building"] is not None else None
        rows.append((pid[m["place"]], b, ids[arts[m["article"]]["id"]], 0 if m["where"] == "b" else 1, m["index"],
                     st, m["end"], snip, hs, he, kind, ctx, cat, cnum, cnote))
        if kind: continue
        nm_p[pid[m["place"]]] = nm_p.get(pid[m["place"]], 0) + 1
        if b: nm_b[b] = nm_b.get(b, 0) + 1
    rows.sort(key=lambda r: (r[0], r[2], r[3], r[4], r[5]))
    db.executemany('INSERT INTO mentions(place, building, article, part, idx, start, "end", snippet, hs, he, kind, ctx, cat, cnum, cnote) '
                   "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    # His sentence that calls each drawing, and the paragraph it is in.
    sys.path.insert(0, os.path.dirname(__file__))
    from captions import calls
    called = {}
    seen = set()
    for f in pl["figures"]:
        fi = fig_ids.get(f["file"])
        if not fi: continue
        b = bid.get(f["building"]) if f["building"] is not None else None
        key = (pid[f["place"]], fi)
        if key in seen: continue
        seen.add(key)
        if f["article"] not in called: called[f["article"]] = calls(arts[f["article"]]["blocks"])
        cb, cap = called[f["article"]].get(f.get("cap_n") or f.get("n"), (None, None))
        db.execute("INSERT INTO place_figures VALUES (?,?,?,?,?,?,?)",
                   (pid[f["place"]], b, fi, ids[arts[f["article"]]["id"]], f.get("n"), cap, cb))
        nf_p[pid[f["place"]]] = nf_p.get(pid[f["place"]], 0) + 1
        if b: nf_b[b] = nf_b.get(b, 0) + 1
    for p in pl["places"]:
        if p["id"] not in pid: continue
        k = pid[p["id"]]
        others = [n for n in p.get("names", []) if n != p["name"]]
        db.execute("INSERT INTO places VALUES (?,?,?,?,?,?,?,?,?)",
                   (k, p["name"], json.dumps(others, ensure_ascii=False), p.get("dept"), p.get("lat"), p.get("lon"),
                    nm_p.get(k, 0), nf_p.get(k, 0), search_key(" ".join([p["name"]] + others))))
    for b in pl["buildings"]:
        if b["id"] not in bid: continue
        k = bid[b["id"]]; place = pl["places"][b["place"]]
        db.execute("INSERT INTO buildings VALUES (?,?,?,?,?,?,?,?)",
                   (k, pid[b["place"]], b["name"], b["kind"], b.get("dedication"), nm_b.get(k, 0), nf_b.get(k, 0),
                    search_key(b["name"] + " " + place["name"])))
    # Centuries from the index, tied to a building when the index's monument is one of the place's buildings.
    by_title = {fold(a["title"]): ids[a["id"]] for a in arts}
    bnames = {}
    for b in pl["buildings"]:
        if b["id"] in bid: bnames.setdefault(b["place"], []).append((search_key(b["name"]), bid[b["id"]]))
    crow = set()
    for c in pl.get("centuries", []):
        if c["place"] not in pid: continue
        aid = by_title.get(fold((c["article"] or "").replace("--", "—")))
        if aid is None: continue
        mk = search_key(re.sub(r"\(abb\.\)", "", c["monument"] or ""))
        b = next((k for n, k in bnames.get(c["place"], []) if mk and (n == mk or n.startswith(mk + " "))), None)
        crow.add((pid[c["place"]], b, aid, c["century"]))
    db.executemany("INSERT INTO centuries VALUES (?,?,?,?)", sorted(crow, key=lambda r: (r[0], r[1] or 0, r[2])))
    db.executescript("""
        CREATE INDEX mentions_place ON mentions(place, article);
        CREATE INDEX mentions_building ON mentions(building);
        CREATE INDEX mentions_article ON mentions(article);
        CREATE INDEX place_figures_place ON place_figures(place);
        CREATE INDEX buildings_place ON buildings(place);
    """)
    db.execute("CREATE TABLE notices(building INTEGER PRIMARY KEY, wiki TEXT, text TEXT, figure INTEGER)")
    n = notices(db)
    for b, w, fr, _, fig in n:
        f = None
        if fig:
            r = db.execute("SELECT pf.figure FROM place_figures pf JOIN figures f ON f.id = pf.figure WHERE f.name = ? AND pf.building = ?", (fig, b)).fetchone()
            if not r: sys.exit(f"notices.tsv: no drawing {fig!r} of building {b}")
            f = r[0]
        db.execute("INSERT INTO notices VALUES (?,?,?,?)", (b, w, fr, f))
    print(f"{len(pid)} places, {len(bid)} buildings, {len(rows)} mentions, {len(seen)} drawings placed, {len(n)} notices")


NOTICES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notices.tsv")


def notices(db):
    """[(building id, French Wikipedia title, French text, Esperanto text or None, drawing file or None)] from
    pipeline/notices.tsv: the short summary written for a building (place, building as named in the app, Wikipedia
    title, fr, eo, the drawing shown above it). The place may be "Name|Département"."""
    out = []
    if not os.path.exists(NOTICES): return out
    for line in open(NOTICES, encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        place, name, wiki, fr, eo, fig = (line.rstrip("\n").split("\t") + [""] * 6)[:6]
        pname, _, dept = place.partition("|")  # "Montréal|Yonne" when two towns share the name
        ids = db.execute("SELECT b.id FROM buildings b JOIN places p ON p.id = b.place WHERE p.name = ? AND b.name = ?"
                         + (" AND p.dept = ?" if dept else ""), (pname, name) + ((dept,) if dept else ())).fetchall()
        if len(ids) != 1: sys.exit(f"notices.tsv: {name!r} in {place!r} is {len(ids)} buildings")
        # French spacing: no line break inside « » nor before ; : ! ?
        fr = re.sub(r" ([;:!?»])", "\u00a0\\1", fr.replace("« ", "«\u00a0"))
        eo = eo.replace("« ", "«\u00a0").replace(" »", "\u00a0»").replace(" –", "\u00a0–")
        out.append((ids[0][0], wiki, fr.replace("\\n", "\n"), eo.replace("\\n", "\n") or None, fig or None))
    return out


if __name__ == "__main__":
    main(*sys.argv[1:5])
