"""Assemble every article of the Dictionnaire raisonné from the Wikisource dump extract and convert it
to the app's block model. Writes build/dictionnaire.json and prints a quality report.

Usage: python -I pipeline/build_dictionary.py data/raw/vld-wikisource-dump.jsonl build/dictionnaire.json
"""
import json, re, sys, os, unicodedata, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wikitext

PREFIX = "Dictionnaire raisonné de l’architecture française du XIe au XVIe siècle/"
PAGE_PREFIX = "Page:Viollet-le-Duc - Dictionnaire raisonné de l’architecture"
SKIP = re.compile(r"^(Index |Table)")


def sort_key(title):
    s = unicodedata.normalize("NFD", title.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", s.replace("œ", "oe").replace("æ", "ae")).strip()


def page_body(text):
    text = re.sub(r"<noinclude>.*?</noinclude>", "", text, flags=re.S)
    text = re.sub(r"</?includeonly>", "", text)
    return text.replace("<nowiki/>", "")


def section(text, name, which):
    """which='from': from the begin marker of `name` to the end of the page;
    'to': from the start of the page to the end marker of `name`; 'only': just that section."""
    b = re.search(r'<section\s+begin\s*=\s*"?%s"?\s*/>' % re.escape(name), text)
    e = re.search(r'<section\s+end\s*=\s*"?%s"?\s*/>' % re.escape(name), text)
    start = b.end() if b and which in ("from", "only") else 0
    end = e.start() if e and which in ("to", "only") else len(text)
    if which == "from" and e:  # the section ends on this page: stop there too
        end = e.start()
    return text[start:end]


FIG_REF = re.compile(r"\((?:fig(?:\.|ures?)\s*)?(\d+)(?:\s*(bis|ter))?\)|\bfig(?:\.|ures?)\s*(\d+)(?:\s*(bis|ter))?")


def merge_spans(spans):
    out = []
    for s in spans:
        s = {k: v for k, v in s.items() if k != "_pg"}
        if out and "n" not in s and "n" not in out[-1] and {k: v for k, v in out[-1].items() if k != "x"} == {k: v for k, v in s.items() if k != "x"}:
            out[-1]["x"] += s["x"]
        else:
            out.append(s)
    return out


def missing_figures(blocks):
    """Numbers inside the run of figures (between the first and last numbered drawing) that the text
    mentions as "(N)" or "fig. N" but that no drawing carries: probably drawings missing on Wikisource."""
    have = [b["n"] for b in blocks if b["t"] == "fig" and "n" in b and b["n"].isdigit()]
    if len(have) < 2:
        return []
    nums = {int(n) for n in have}; lo, hi = min(nums), max(nums)
    text = " ".join(s["x"] for b in blocks for s in b.get("s", []) if "n" not in s)
    said = {int(m.group(1) or m.group(3)) for m in FIG_REF.finditer(text) if not (m.group(2) or m.group(4))}
    return sorted(n for n in said if lo < n < hi and n not in nums)


def number_figures(blocks):
    """Viollet-le-Duc introduces figures in increasing order: "(62)", "fig. 62", "(62 bis)".
    Collect those first mentions (keeping only an increasing sequence, to skip back-references),
    then give each figure the nearest unused number within a few blocks, keeping the order."""
    cand = []
    for i, b in enumerate(blocks):
        if b["t"] == "fig":
            continue
        pos, text = [], ""
        for s in b.get("s", []):
            if "n" in s: continue
            pos.append((len(text), s.get("_pg", 0))); text += s["x"]
        for m in FIG_REF.finditer(text):
            pg = [p for start, p in pos if start <= m.start()][-1] if pos else 0
            cand.append((int(m.group(1) or m.group(3)), m.group(2) or m.group(4) or "", i, pg))
    # Align figures with mentions: choose pairs (figure, mention) within 3 blocks of each other such that
    # figure order, mention order and figure numbers all increase together; maximise the number of pairs,
    # then prefer mentions close to their figure.
    rank = {"": 0, "bis": 1, "ter": 2}
    figs = [i for i, b in enumerate(blocks) if b["t"] == "fig"]
    fpage = [blocks[f].get("_pg", 0) for f in figs]
    def dist(fi, ci):  # same page first, then the nearest block
        return abs(cand[ci][3] - fpage[fi]) * 10 + abs(cand[ci][2] - figs[fi])
    pairs = [(fi, ci) for fi, f in enumerate(figs) for ci, c in enumerate(cand)
             if abs(c[3] - fpage[fi]) <= 1 and abs(c[2] - f) <= 6]
    best, back = {}, {}
    for p in pairs:  # pairs are sorted by figure index, then mention index
        fi, ci = p; num = (cand[ci][0], rank[cand[ci][1]])
        score, prev = (1, -dist(fi, ci)), None
        for q in pairs:
            if q[0] >= fi: break
            qn = (cand[q[1]][0], rank[cand[q[1]][1]])
            if q[1] < ci and qn < num and q in best:
                s2 = (best[q][0] + 1, best[q][1] - dist(fi, ci))
                if s2 > score: score, prev = s2, q
        best[p], back[p] = score, prev
    for b in blocks:
        if b["t"] == "fig": b.pop("n", None)
    p = max(best, key=best.get) if best else None
    while p is not None:
        c = cand[p[1]]
        blocks[figs[p[0]]]["n"] = str(c[0]) + (" " + c[1] if c[1] else "")
        p = back[p]
    # Second pass: between two numbered drawings, if the unnumbered ones are exactly as many as the
    # numbers the text mentions in that gap, give them those numbers in order.
    mentioned = sorted({(c[0], rank[c[1]], c[1]) for c in cand})
    def key(n):
        num, _, suf = n.partition(" "); return (int(num), rank.get(suf, 0))
    numbered = [(k, key(blocks[f]["n"])) for k, f in enumerate(figs) if "n" in blocks[f]]
    bounds = [(-1, (0, -1))] + numbered + [(len(figs), (10 ** 6, 0))]
    for (k1, n1), (k2, n2) in zip(bounds, bounds[1:]):
        gap = [figs[k] for k in range(k1 + 1, k2)]
        if not gap: continue
        nums = [m for m in mentioned if n1 < (m[0], m[1]) < n2]
        if k1 == -1: nums = nums[-len(gap):] if len(nums) >= len(gap) and nums and nums[0][0] >= 1 else []
        if len(nums) == len(gap) and (k2 < len(figs) or k1 >= 0):
            for f, m in zip(gap, nums):
                blocks[f]["n"] = str(m[0]) + (" " + m[2] if m[2] else "")


def main(dump, out):
    pages, mains = {}, {}
    for l in open(dump):
        d = json.loads(l); t = d["title"]
        if t.startswith(PAGE_PREFIX):
            m = re.search(r"tome (\d+)\.djvu/(\d+)$", t)
            pages[(int(m.group(1)), int(m.group(2)))] = d["text"]
        elif t.startswith(PREFIX):
            mains[t[len(PREFIX):]] = d

    redirects, articles, problems, missing_report = {}, [], collections.Counter(), []
    for name, d in mains.items():
        txt = d["text"]
        r = re.match(r"#REDIRECT(?:ION)?\s*\[\[([^\]|#]+)", txt, re.I)
        if r:
            redirects[name] = r.group(1).replace(PREFIX, "").strip(); continue
        if SKIP.match(name):
            continue
        tags = re.findall(r"<pages\b[^>]*>", txt)
        if not tags:
            problems["no <pages>"] += 1; continue
        parts = []
        for tag in tags:
            attr = dict((k, v.strip('"\'')) for k, v in re.findall(r"(\w+)=(\"[^\"]*\"|'[^']*'|[^\s/>]+)", tag))
            vol = int(re.search(r"tome (\d+)", attr["index"]).group(1))
            a, b = int(attr["from"]), int(attr.get("to", attr["from"]))
            fs, ts = attr.get("fromsection"), attr.get("tosection")
            if attr.get("onlysection"):
                fs = ts = attr["onlysection"]
            for n in range(a, b + 1):
                body = pages.get((vol, n))
                if body is None:
                    problems["missing page"] += 1; continue
                body = page_body(body)
                if n == a and n == b and fs and ts and fs != ts:
                    body = body[re.search(r'<section\s+begin\s*=\s*"?%s"?\s*/>' % re.escape(fs), body).end():
                                re.search(r'<section\s+end\s*=\s*"?%s"?\s*/>' % re.escape(ts), body).start()]
                elif n == a and fs:
                    body = section(body, fs, "from" if n != b or not ts else "only")
                elif n == b and ts:
                    body = section(body, ts, "to")
                parts.append("<!--PAGE:%d-->" % (vol * 10000 + n) + body)
        # Join pages: a page ending with {{tiret}} is followed by {{tiret2}} on the next one; join without space.
        src = ""
        for p in parts:
            if re.search(r"\{\{\s*tiret\s*\|[^}]*\}\}\s*$", src):
                src = src.rstrip() + p.lstrip()
            else:
                src = src + ("\n" if src and not src.endswith("\n") else "") + p
        blocks, notes = wikitext.convert(src)
        number_figures(blocks)
        for b in blocks:
            b.pop("_pg", None)
            if "s" in b: b["s"] = merge_spans(b["s"])
        notes = [merge_spans(n) for n in notes]
        miss = missing_figures(blocks)
        if miss: missing_report.append((name, miss))
        title = name.replace(" -- ", " — ")
        figs = [b["f"] for b in blocks if b["t"] == "fig"]
        articles.append({"id": name, "title": title, "key": sort_key(title), "vol": int(re.search(r"tome (\d+)", tags[0]).group(1)),
                         "page": int(re.search(r"from=\"?(\d+)", tags[0]).group(1)), "blocks": blocks, "notes": notes, "figs": figs})

    articles.sort(key=lambda a: a["key"])
    ids = {a["id"] for a in articles}
    resolve = lambda t: t if t in ids else redirects.get(t) if redirects.get(t) in ids else None
    unresolved = collections.Counter()
    for a in articles:
        for spans in [b.get("s", []) for b in a["blocks"]] + a["notes"]:
            for s in spans:
                if "l" in s:
                    tgt = s["l"].split("#")[0].strip().replace("_", " ")
                    r = resolve(tgt) or resolve(tgt[:1].upper() + tgt[1:])
                    if r: s["l"] = r
                    else: unresolved[tgt] += 1; del s["l"]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump({"articles": articles, "redirects": redirects}, open(out, "w"), ensure_ascii=False)

    nfig = sum(len(a["figs"]) for a in articles); numbered = sum(1 for a in articles for b in a["blocks"] if b["t"] == "fig" and "n" in b)
    print(f"{len(articles)} articles, {len(redirects)} redirects, {nfig} figures ({numbered} with a number), "
          f"{sum(len(a['notes']) for a in articles)} notes, {sum(len(json.dumps(a['blocks'])) for a in articles)//1024} KB blocks")
    print("problems:", dict(problems))
    with open(os.path.join(os.path.dirname(out), "missing-figures.tsv"), "w") as f:
        f.write("article\tfigure numbers mentioned in the text, with no drawing on Wikisource\n")
        for name, miss in sorted(missing_report):
            f.write(f"{name}\t{', '.join(map(str, miss))}\n")
    print("possibly missing drawings:", sum(len(m) for _, m in missing_report), "in", len(missing_report), "articles")
    print("unresolved links:", sum(unresolved.values()), unresolved.most_common(15))
    print("unknown templates:", sorted(wikitext.unknown_templates.items(), key=lambda x: -x[1])[:25])


if __name__ == "__main__":
    main(*sys.argv[1:3])
