"""The app's Esperanto data: what the app shows in Esperanto besides the articles themselves, built from the database
and the translated articles (app/src/main/assets/eo/articles/<id>.json, by eo_article.py build).

Usage: python -I pipeline/build_eo_db.py [OUT.db]      (default app/src/main/assets/eo.db; run from the repo root)

Every Esperanto sentence comes from the translations: a French sentence of his (a caption, the sentence of a mention)
is found in its paragraph, and the "fr" ranges of the article's JSON (for each paragraph or note: the Esperanto
characters that render each French sentence) give the Esperanto that renders it. Nothing French is repeated here: the
app keeps reading dictionnaire.db, and asks this one for the Esperanto.

Tables
  titles(id, title, sort_key, letter)    the Esperanto title of each article (eo_article.eo_title); sort_key: in the
                                         Esperanto alphabet (ĉ after c…); letter: its group in the list ("Ĉ")
  captions(figure, caption)              the Esperanto of his sentence that calls each drawing (dictionnaire captions)
  place_captions(place, figure, caption) the same for a drawing of a place, where its caption differs from captions
  intros(article, text)                  the Esperanto opening of each article: the Esperanto of his (dictionnaire
                                         intros), else cut from the Esperanto as captions.intro cuts his
  mentions(id, snippet, hs, he, start, end, ctx, cat, cnote)
                                         id: dictionnaire mentions.id; the Esperanto sentence of the mention, the
                                         place at [hs, he) (hs = he = 0 when it is not found in the Esperanto);
                                         start, end: the place in the Esperanto paragraph or note (else the sentence);
                                         ctx, cat, cnote: as in dictionnaire.db, in Esperanto (mention_text)
  notices(building, text)                the Esperanto summary of a building (pipeline/notices.tsv)
  search (FTS4, unicode61)               docid: article id; title and body in Esperanto (accents ignored: ĉ = c)
"""
import glob, json, os, re, sqlite3, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from captions import calls, text_of, INTRO, WIDTH
import mention_text as mt
import eo_article

DB = "app/src/main/assets/dictionnaire.db"
ARTICLES = "app/src/main/assets/eo/articles"
EO_LETTERS = {"ĉ": "c", "ĝ": "g", "ĥ": "h", "ĵ": "j", "ŝ": "s", "ŭ": "u"}
UP = "A-ZÀ-ÝŒĈĜĤĴŜŬ"


def sort_key(t):
    """In the Esperanto alphabet: ĉ after every c ("c~" sorts after "cz"), other accents dropped, punctuation as spaces."""
    t = t.lower()
    t = "".join(EO_LETTERS[c] + "~" if c in EO_LETTERS else c for c in t)
    t = unicodedata.normalize("NFD", t)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").replace("œ", "oe").replace("æ", "ae")
    return " ".join(re.sub(r"[^a-z0-9~]+", " ", t).split())


def letter(t):
    c = t[:1].lower()
    if c in EO_LETTERS: return c.upper()
    c = unicodedata.normalize("NFD", c)[:1]
    return c.upper() if c.isalpha() else "#"


def squeeze(t):
    """t without its spaces, and for each kept character its index in t."""
    idx = [i for i, c in enumerate(t) if not c.isspace()]
    return "".join(t[i] for i in idx), idx


class Part:
    """One paragraph (or note) of an article: his French and the Esperanto, with the French range of each Esperanto
    range ("fr" of the article's JSON)."""

    def __init__(self, fr_spans, eo_spans, segs):
        self.fr = "".join(s.get("x", "") for s in fr_spans)                 # with the note calls, as mentions count
        self.fr_spans = fr_spans
        self.eo = "".join(s.get("x", "") for s in eo_spans)
        self.eo_spans = eo_spans
        self.eo_note = set()                                                # Esperanto positions of note calls
        at = 0
        for s in eo_spans:
            if "n" in s: self.eo_note.update(range(at, at + len(s["x"])))
            at += len(s["x"])
        # the French text without note calls, and where each of its characters is in self.fr
        fr_pos, at = [], 0
        for s in fr_spans:
            if "n" not in s: fr_pos += range(at, at + len(s.get("x", "")))
            at += len(s.get("x", ""))
        nonote = "".join(self.fr[i] for i in fr_pos)
        self.segs, self.lost = [], 0                                        # (fr start, fr end, eo start, eo end)
        for es, ee, fa, fb in segs:                                         # French: a range of the text without notes
            if fb <= fa or fb > len(nonote): self.lost += 1; continue
            self.segs.append((fr_pos[fa], fr_pos[fb - 1] + 1, es, ee))
        self.nonote, self.fr_pos = nonote, fr_pos

    def eo_range(self, a, b):
        """The Esperanto range that renders the French [a, b) (positions in self.fr), or None."""
        hit = [s for s in self.segs if s[0] < max(b, a + 1) and s[1] > a]
        return (min(s[2] for s in hit), max(s[3] for s in hit)) if hit else None

    def eo_plain(self, a, b):
        """The Esperanto [a, b) without its note calls."""
        return "".join(c for i, c in enumerate(self.eo[a:b], a) if i not in self.eo_note)

    def find_nonote(self, t):
        """The range in self.fr of the text t (spaces aside), searched in the French without note calls; or None."""
        sq, sidx = squeeze(self.nonote)
        f, _ = squeeze(t)
        k = sq.find(f) if f else -1
        if k < 0: return None
        return self.fr_pos[sidx[k]], self.fr_pos[sidx[k + len(f) - 1]] + 1


def cut(t, at=None, width=WIDTH):
    """t cut to about [width] characters around position [at] (or from its start), at spaces, with "…"."""
    t = t.strip()
    if len(t) <= width: return t
    at = at if at is not None else 0
    a = max(0, min(at - width * 2 // 3, len(t) - width))
    if a > 0: a = t.find(" ", a) + 1
    b = min(len(t), a + width)
    if b < len(t): b = t.rfind(" ", a, b) if t.rfind(" ", a, b) > a else b
    return ("…" if a > 0 else "") + t[a:b].strip(" ,;:") + ("…" if b < len(t) else "")


def by_fragments(parts, blocks, i, core):
    """A caption shortened with "…" between its pieces ("Nous donnons (21) une vue…;… et (22) une vue…"): each piece
    found in blocks[i] or the paragraph before, and for each paragraph the whole range from its first piece to its
    last, so the Esperanto is the sentences they were cut from."""
    prev = next((k for k in range(i - 1, -1, -1) if blocks[k].get("t") == "p"), None)
    found = {}
    for f in (x.strip(" ,;:.") for x in core.split("…")):
        if len(f) < 4: continue
        for k in (i, prev):
            r = parts[("p", k)].find_nonote(f) if k is not None and ("p", k) in parts else None
            if r: found.setdefault(k, []).append(r); break
        else: return []
    return [(k, (min(r[0] for r in rs), max(r[1] for r in rs))) for k, rs in sorted(found.items())]


def eo_caption(parts, blocks, i, fr_caption, figure):
    """The Esperanto of his caption, a sentence of blocks[i] (maybe after the end of the paragraph before)."""
    core = fr_caption.strip().strip("…").strip()
    pieces = []
    r = parts[("p", i)].find_nonote(core) if ("p", i) in parts else None
    if r: pieces = [(i, r)]
    else:
        prev = next((k for k in range(i - 1, -1, -1) if blocks[k].get("t") == "p"), None)
        if prev is not None and ("p", prev) in parts and ("p", i) in parts:
            for m in re.finditer(" ", core):
                ra = parts[("p", prev)].find_nonote(core[:m.start()]); rb = parts[("p", i)].find_nonote(core[m.end():])
                if ra and rb: pieces = [(prev, ra), (i, rb)]; break
    if not pieces: pieces = by_fragments(parts, blocks, i, core)
    if not pieces: return None
    out, at = [], None
    for k, (a, b) in pieces:
        p = parts[("p", k)]
        r = p.eo_range(a, b)
        if not r: return None
        text = p.eo_plain(*r).strip()
        # where the call to the drawing is, to cut around it
        pos = 0
        for s in p.eo_spans:
            if s.get("ff") == figure and r[0] <= pos < r[1]: at = len(" ".join(out)) + (1 if out else 0) + len(p.eo_plain(r[0], pos).lstrip())
            pos += len(s["x"])
        out.append(text)
    t = re.sub(r"\s+", " ", " ".join(out)).strip()
    t = cut(t, at)
    if t[:1].islower(): t = "…" + t
    return t


def eo_intro(blocks):
    """The opening of the Esperanto article (captions.intro): its first sentences, without the headword and the
    French word in brackets after it ("ABAKO (TAILLOIR.)")."""
    ps = []
    for b in blocks:
        if b.get("t") != "p": continue
        sp = [s for s in b["s"] if "n" not in s]
        k = 0
        while k < len(sp) and sp[k].get("b"): k += 1
        t = "".join(s["x"] for s in sp[k:]) if k and not ps else "".join(s["x"] for s in sp)
        if k and not ps: t = re.sub(r"^[\s.,]*(?:\([^()]{0,60}\)\.?)?[\s.,]*", "", t)
        ps.append(t.strip())
        if len(ps) >= 30: break
    if not ps or not ps[0]: return None
    t = next((q for q in ps if q and not q.startswith("«") and len(q) >= 60), ps[0]).lstrip(" .,;")
    if not t: return None
    m = re.match(r"([^.;:]{1,90})\.\s+(?=[" + UP + r"])", t)
    if m and all(len(i.split()) <= 3 for i in m.group(1).split(",")) and len(t) > m.end() + 60: t = t[m.end():]
    ends = [m.end() for m in re.finditer(r"[.!?»](?=\s+[«" + UP + r"]|\s*$)", t) if not re.search(r"\b(?:vd|ekz|k\.?t\.?p|s-ro|fig|p|t)$", t[:m.start()], re.I)]
    fit = [e for e in ends if e <= INTRO + 60]
    c = next((e for e in fit if e >= 120), fit[-1] if fit and fit[-1] >= 60 else None)
    if c is not None: return t[:c].strip()
    if len(t) <= INTRO: return t
    b = t.rfind(" ", 0, INTRO)
    return t[:b].rstrip(" ,;:") + "…"


def mapped_intro(fr_intro, blocks, parts, eo_blocks):
    """The Esperanto of his opening (dictionnaire intros): the Esperanto sentences that render it, without the
    headword and the French word in brackets after it ("ABAKO (TAILLOIR.)"), cut as captions.intro cuts; or None."""
    core = fr_intro.strip().rstrip("…").strip()
    for i, b in enumerate(blocks):
        p = parts.get(("p", i))
        if b.get("t") != "p" or not p: continue
        r = p.find_nonote(core)
        if not r: continue
        er = p.eo_range(*r)
        if not er: return None
        start = er[0]
        lead = 0
        for sp in eo_blocks[i]["s"]:
            if sp.get("b") and "ff" not in sp: lead += len(sp["x"])
            else: break
        start = max(start, lead) if er[0] < lead else start
        t = p.eo_plain(start, er[1])
        if start == lead and lead: t = re.sub(r"^[\s.,]*(?:\([^()]{0,60}\)\.?)?[\s.,]*", "", t)
        t = re.sub(r"\s+", " ", t).strip()
        if len(t) <= INTRO + 60: return t or None
        ends = [m.end() for m in re.finditer(r"[.!?»](?=\s+[«" + UP + r"]|\s*$)", t)]
        fit = [e for e in ends if 120 <= e <= INTRO + 60]
        if fit: return t[:fit[0]]
        k = t.rfind(" ", 0, INTRO)
        return t[:k].rstrip(" ,;:") + "…"
    return None


def eo_mention(p, start, end, fr_name, tag):
    """(snippet, hs, he, start, end) in Esperanto for the place at [start, end) of his French; None when not mapped."""
    r = p.eo_range(start, end)
    if not r: return None
    es, ee = r
    hit = None
    pos = 0
    if tag:
        for s in p.eo_spans:
            if s.get("pl") == tag and es <= pos < ee: hit = (pos, pos + len(s["x"])); break
            pos += len(s["x"])
    if not hit and fr_name.strip():
        k = p.eo.find(fr_name, es, ee)
        if k >= 0: hit = (k, k + len(fr_name))
    if hit: return (*mt.snippet(p.eo_spans, *hit), *hit)
    plain, pos, _ = mt.plain(p.eo_spans)                                # note calls taken out
    t = cut(plain[mt.to_plain(pos, es):mt.to_plain(pos, ee)], 0, 220)
    return t, 0, 0, es, ee


def main(out="app/src/main/assets/eo.db"):
    src = sqlite3.connect(DB)
    fr_title = dict(src.execute("SELECT id, title FROM articles"))
    if os.path.exists(out): os.remove(out)
    db = sqlite3.connect(out)
    db.executescript("""
        CREATE TABLE titles(id INTEGER PRIMARY KEY, title TEXT, sort_key TEXT, letter TEXT);
        CREATE TABLE captions(figure INTEGER PRIMARY KEY, caption TEXT);
        CREATE TABLE place_captions(place INTEGER, figure INTEGER, caption TEXT, PRIMARY KEY(place, figure)) WITHOUT ROWID;
        CREATE TABLE intros(article INTEGER PRIMARY KEY, text TEXT);
        CREATE TABLE mentions(id INTEGER PRIMARY KEY, snippet TEXT, hs INTEGER, he INTEGER, start INTEGER, "end" INTEGER,
                              ctx TEXT, cat TEXT, cnote TEXT);
        CREATE VIRTUAL TABLE search USING fts4(title, body, content="", tokenize=unicode61);
    """)
    caps = dict(src.execute("SELECT figure, caption FROM captions"))
    pcaps = src.execute("SELECT place, figure, article, caption, cblock FROM place_figures WHERE caption IS NOT NULL").fetchall()
    mentions = {}
    for row in src.execute('SELECT id, article, part, idx, start, "end", ctx IS NOT NULL, cat IS NOT NULL, cnum FROM mentions'):
        mentions.setdefault(row[1], []).append(row)
    stats = dict(articles=0, lost=0, captions=0, captions_missed=0, pcaptions=0, mentions=0, mentions_lit=0, mentions_missed=0, intros=0)
    eo_parts = {}
    for f in sorted(glob.glob(os.path.join(ARTICLES, "*.json")), key=lambda f: int(os.path.basename(f)[:-5])):
        d = json.load(open(f))
        aid = d["article"]
        blocks, notes = [json.loads(x) for x in src.execute("SELECT blocks, notes FROM articles WHERE id = ?", (aid,)).fetchone()]
        notes = notes or []
        if len(blocks) != len(d["blocks"]):
            print(f"{aid}: {len(blocks)} blocks, the translation {len(d['blocks'])}: skipped", file=sys.stderr); continue
        stats["articles"] += 1
        parts = {}
        for i, b in enumerate(blocks):
            if b.get("t") in ("p", "h"): parts[("p", i)] = Part(b["s"], d["blocks"][i]["s"], d["fr"]["blocks"].get(str(i), []))
        for i, n in enumerate(notes):
            parts[("n", i)] = Part(n, d["notes"][i], d["fr"]["notes"].get(str(i + 1), []))
        stats["lost"] += sum(p.lost for p in parts.values())
        eo_parts[aid] = (blocks, parts)
        # the title, from the same translated lines as the links' texts (eo_article.title_of)
        t = eo_article.title_of(fr_title[aid]) or fr_title[aid]
        db.execute("INSERT INTO titles VALUES (?,?,?,?)", (aid, t, sort_key(t), letter(t)))
        body = []
        for b in d["blocks"]:
            body += [s["x"] for s in b.get("s", []) if "n" not in s]; body.append("\n")
        body += [" ".join(s["x"] for s in n) for n in d["notes"]]
        db.execute("INSERT INTO search(docid, title, body) VALUES (?,?,?)", (aid, t, "".join(body)))
        fr_intro = src.execute("SELECT text FROM intros WHERE article = ?", (aid,)).fetchone()
        it = (mapped_intro(fr_intro[0], blocks, parts, d["blocks"]) if fr_intro else None) or eo_intro(d["blocks"])
        if fr_intro and it and not mapped_intro(fr_intro[0], blocks, parts, d["blocks"]): stats["intros_unmapped"] = stats.get("intros_unmapped", 0) + 1
        if it: db.execute("INSERT INTO intros VALUES (?,?)", (aid, it)); stats["intros"] += 1
        # captions: his sentence that calls each drawing of this article
        c = calls(blocks)
        for b in blocks:
            fi = b.get("fi")
            if b.get("t") == "fig" and b.get("n") in c and fi in caps and c[b["n"]][1] == caps[fi]:
                e = eo_caption(parts, blocks, c[b["n"]][0], caps[fi], fi)
                if e: db.execute("INSERT OR IGNORE INTO captions VALUES (?,?)", (fi, e)); stats["captions"] += 1
                else: stats["captions_missed"] += 1; print("MISSED", aid, fr_title[aid], b["n"], fi, caps[fi][:200], sep="\t", file=sys.stderr)
        # the church catalogue's labels and the paragraph that calls each note, in Esperanto
        labels, dept, call_block = {}, None, {}
        for i, b in enumerate(d["blocks"]):
            if blocks[i].get("t") == "p" and b.get("s"):
                lab = mt.catalogue_label(b["s"], dept)
                if lab: dept = lab[0]; labels[i] = lab
            for sp in b.get("s", []):
                if "n" in sp: call_block.setdefault(int(sp["n"]), i)
        for m_id, _, part, idx, s, e, has_ctx, has_cat, cnum in mentions.get(aid, []):
            p = parts.get(("p" if part == 0 else "n", idx))
            if not p: stats["mentions_missed"] += 1; continue
            # the place's tag in his text ("P#Paris"), if the name is in such a span
            pos, tag = 0, None
            for sp in p.fr_spans:
                if pos <= s < pos + len(sp.get("x", "")) and "pl" in sp: tag = sp["pl"]
                pos += len(sp.get("x", ""))
            r = eo_mention(p, s, e, p.fr[s:e], tag)
            if not r: stats["mentions_missed"] += 1; continue
            ctx = cat = cnote = None
            if part == 1 and has_ctx:
                cb = call_block.get(idx + 1)
                if cb is not None and cb in labels:
                    cat = mt.catalogue_cat(labels[cb]); ctx = mt.catalogue_item_of_call(d["blocks"][cb]["s"], idx + 1)
                elif cb is not None:
                    ctx = mt.calling_sentence(d["blocks"][cb]["s"], idx + 1)
            elif part == 0 and has_cat and idx in labels:
                cat = mt.catalogue_cat(labels[idx])
                if r[2] > r[1]:
                    item, hs, he, _ = mt.catalogue_item(d["blocks"][idx]["s"], r[3], r[4])
                    r = (item, hs, he, r[3], r[4])
                if cnum and cnum <= len(d["notes"]):
                    cnote = "".join(x.get("x", "") for x in d["notes"][cnum - 1]).strip()
            if has_ctx and not ctx: stats["ctx_missed"] = stats.get("ctx_missed", 0) + 1
            if has_cat and not cat: stats["cat_missed"] = stats.get("cat_missed", 0) + 1
            db.execute("INSERT INTO mentions VALUES (?,?,?,?,?,?,?,?,?)", (m_id, *r, ctx, cat, cnote)); stats["mentions"] += 1
            if r[2] > r[1]: stats["mentions_lit"] += 1
    known = dict(db.execute("SELECT figure, caption FROM captions"))
    for place, fi, aid, cap, cb in pcaps:
        if cap == caps.get(fi) and fi in known: continue
        if aid not in eo_parts or cb is None: continue
        blocks, parts = eo_parts[aid]
        e = eo_caption(parts, blocks, cb, cap, fi)
        if e: db.execute("INSERT OR IGNORE INTO place_captions VALUES (?,?,?)", (place, fi, e)); stats["pcaptions"] += 1
    from build_db import notices
    db.execute("CREATE TABLE notices(building INTEGER PRIMARY KEY, text TEXT)")
    db.executemany("INSERT INTO notices VALUES (?,?)", [(b, eo) for b, _, _, eo, _ in notices(src) if eo])
    db.execute("INSERT INTO search(search) VALUES ('optimize')")
    db.commit(); db.execute("VACUUM"); db.close()
    print(", ".join(f"{k} {v}" for k, v in stats.items()) + f"; {os.path.getsize(out) // 1024} KB")


if __name__ == "__main__":
    main(*sys.argv[1:])
