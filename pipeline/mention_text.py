"""What the Lieux pages show around a mention, in either language (the French spans of an article, or the Esperanto
spans of its translation, which keep the same note calls {"n": 12, "x": "12"}).

- snippet: the sentence around the name, note calls taken out, not cut at "voy." or "t.";
- a mention in a note: the sentence of the article that calls the note (calling_sentence);
- a line of the church catalogue in Église ("SEINE. Arrond. de Paris. Ég. …, ég. Saint-Eustache, id.215, …"): the
  department and district (catalogue_label), the one church (catalogue_item) and its note;
- book references and places of publication in notes (is_book, is_publication).
"""
import re

# A full stop after these is not the end of a sentence (French and Esperanto).
ABBREV = {"voy", "voyez", "v", "t", "p", "pp", "m", "mm", "id", "ib", "ibid", "ég", "egl", "cathéd", "abb", "anc",
          "collég", "arrond", "st", "ste", "s", "fig", "pl", "liv", "chap", "vol", "fol", "édit", "éd", "ms", "man",
          "hist", "mém", "monogr", "descript", "bib", "imp", "nat", "dioc", "eccl", "civ", "concern", "inéd", "docum",
          "mèt", "pr", "env", "pub", "publ", "biblioth", "alb", "aug", "rev", "exempl", "lib", "part", "suiv", "c", "ch", "n", "no", "vd", "ktp", "ekz", "k", "s-ro", "inkl", "j", "jc", "kp", "pĝ"}
END = re.compile(r"[.;!?]")


def plain(spans):
    """(text without note calls, the raw position of each of its characters, [(plain position, note number)])."""
    text, pos, calls, at = [], [], [], 0
    for s in spans:
        x = s.get("x", "")
        if "n" in s:
            calls.append((len(text), int(s["n"])))
        else:
            text += x; pos += range(at, at + len(x))
        at += len(x)
    return "".join(text), pos, calls


def to_plain(pos, raw):
    """The plain position of a raw one (a note call maps to where it was taken out)."""
    lo, hi = 0, len(pos)
    while lo < hi:
        mid = (lo + hi) // 2
        if pos[mid] < raw: lo = mid + 1
        else: hi = mid
    return lo


def _is_end(text, i):
    """Is text[i] (one of . ; ! ?) the end of a sentence?"""
    if text[i] != ".": return True
    w = re.search(r"([\wÀ-ÿĉĝĥĵŝŭĈĜĤĴŜŬ’'-]+)$", text[:i])
    if not w: return True
    word = w.group(1).split("’")[-1].split("'")[-1]
    if word.lower() in ABBREV: return False
    if len(word) == 1 and word.isupper(): return False      # an initial: "M. H. Dusevel"
    if re.fullmatch(r"[IVXLC]+", word) and i + 1 < len(text) and text[i + 1:i + 3].strip()[:1].islower(): return False
    return True


def sentence(text, start, end, width=220):
    """The sentence around [start, end), cut to about `width` characters; returns (snippet, hs, he)."""
    a = max((m.end() for m in re.finditer(r"[.;!?]\s", text[:start]) if _is_end(text, m.start())), default=0)
    b = next((m.start() + 1 for m in re.finditer(r"[.;!?](\s|$)", text[end:]) if _is_end(text, end + m.start())),
             len(text) - end) + end
    if end - a > width * 0.6: a = max(a, start - int(width * 0.45)); a = text.find(" ", a) + 1 or a
    if b - a > width: b = min(b, max(end + int(width * 0.4), a + width)); b = text.rfind(" ", end, b) if text.rfind(" ", end, b) > end else b
    pre = "…" if a > 0 and (text[a - 2:a].strip() not in (".", "!", "?") or text[a:a + 1].islower()) else ""
    post = "…" if b < len(text) and text[b - 1] not in ".;!?" else ""
    snip = pre + text[a:b].strip() + post
    hs = len(pre) + (start - a) - (len(text[a:b]) - len(text[a:b].lstrip()))
    return snip, hs, hs + (end - start)


def snippet(spans, start, end):
    """sentence() for the raw range [start, end) of the spans, note calls taken out."""
    t, pos, _ = plain(spans)
    return sentence(t, to_plain(pos, start), to_plain(pos, end))


def calling_sentence(spans, n, width=200):
    """The sentence of these spans that ends at note call n, without the call, or None."""
    t, pos, calls = plain(spans)
    at = next((p for p, k in calls if k == n), None)
    if at is None: return None
    a = max((m.end() for m in re.finditer(r"[.;!?]\s", t[:at]) if _is_end(t, m.start())), default=0)
    s = t[a:at].strip()
    if s.endswith(","): s = s[:-1]
    if len(s) > width:
        k = s.find(" ", len(s) - width)
        s = "…" + s[k + 1:]
    elif a > 0 and s[:1].islower():
        s = "…" + s
    return s


# The church catalogue of Église: each paragraph is "AIN. Arrond. de Bourg. Église de Brou14, ég. de …" or
# "Arrond. de Nantua. Ég. de Nantua15." (the department when it changes, then the district, in italics; the italics
# sometimes stop inside the district: "Arrond. de" + " Cahors.").
HEAD = re.compile(r"(?:([A-ZÉÈÔÂ][A-ZÉÈÔÂ’' ()-]+)\.+\s*)?((?:Arrond|Distrikto)\b.*?[.])(?=\s|$)")


def _head(spans):
    """(department or None, district, end of the district in the raw text) of a catalogue line, or None."""
    if not spans: return None
    raw = "".join(s.get("x", "") for s in spans)
    m = HEAD.match(raw)
    if not m or not any(s.get("i") for s in spans[:2]):
        # a department without district: "SAÔNE-ET-LOIRE. Ég. abb. de Saint-Vincent à Macon, …"
        d = re.match(r"([A-ZÉÈÔÂ][A-ZÉÈÔÂ’' ()-]{2,}[A-ZÉÈÔÂ)-])\.+\s+(?=[ÉE]g\.|Église|Preĝejo)", raw)
        if not d: return None
        dept = re.sub(r"\b(Du|De|Des|Et|La|Le|Les|Sur|D(?=’))\b", lambda w: w.group(1).lower(), d.group(1).strip().title())
        return dept, None, d.end()
    district = m.group(2)
    while district.endswith(".") and not _is_end(district, len(district) - 1):   # "Arrond. de Ste." is not the end
        n = re.match(r"[^.]*\.", raw[m.end():])
        if not n: break
        district += n.group(0)
    end = m.start(2) + len(district)
    dept = m.group(1)
    if dept:
        dept = re.sub(r"\b(Du|De|Des|Et|La|Le|Les|Sur|D(?=’))\b", lambda w: w.group(1).lower(), dept.strip().title())
    return dept, district.strip(" ."), end


def catalogue_label(spans, dept):
    """(department, district) of a catalogue paragraph, the department carried from the paragraph before; None when
    the paragraph is not a catalogue line."""
    h = _head(spans)
    if not h: return None
    return h[0] or dept, h[1]


def catalogue_cat(label):
    """"Seine · Arrond. de Paris" (or the department alone)."""
    return " · ".join(x for x in label if x)


def catalogue_item(spans, start, end):
    """The one church of a catalogue line around the raw range [start, end): (item, hs, he, note number or None)."""
    raw = "".join(s.get("x", "") for s in spans)
    first = _head(spans)[2]
    if start < first:                                               # the name is the district's ("Arrond. d’Amiens")
        d0 = raw.find("Arrond") if "Arrond" in raw else raw.find("Distrikto")
        if d0 < 0 or d0 > start: return raw[:first].strip(" ."), start, end, None
        t = raw[d0:first].strip()
        return t, start - d0, end - d0, None
    # items are separated by ", " outside parentheses; "id." / "samloke" (same town) belongs to the item before it
    seps, depth = [], 0
    for i, c in enumerate(raw):
        if c == "(": depth += 1
        elif c == ")": depth -= 1
        elif c == "," and depth == 0 and i >= first: seps.append(i)
    a = max([first] + [i + 1 for i in seps if i < start])
    nxt = [i for i in seps if i >= end]
    b = nxt[0] if nxt else len(raw)
    while nxt and re.match(r"\s*(id\.|samloke)", raw[b + 1:]):
        nxt = nxt[1:]; b = nxt[0] if nxt else len(raw)
    return _item(spans, a, b, start, end)


def catalogue_item_of_call(spans, n):
    """The catalogue item (text, None, None, n) that carries note call n, or None."""
    at = 0
    for s in spans:
        if "n" in s and int(s["n"]) == n:
            first = _head(spans)[2]
            raw = "".join(x.get("x", "") for x in spans)
            k = at - 1
            seps, depth = [], 0
            for i, c in enumerate(raw):
                if c == "(": depth += 1
                elif c == ")": depth -= 1
                elif c == "," and depth == 0 and i >= first: seps.append(i)
            a = max([first] + [i + 1 for i in seps if i < k])
            nxt = [i for i in seps if i > k]
            b = nxt[0] if nxt else len(raw)
            return _item(spans, a, b, a, a)[0]
        at += len(s.get("x", ""))
    return None


def _item(spans, a, b, start, end):
    note, sub, at = None, [], 0
    for s in spans:
        x = s.get("x", "")
        if "n" in s and a <= at < b: note = int(s["n"])
        lo, hi = max(at, a), min(at + len(x), b)
        if hi > lo: sub.append({**s, "x": x[lo - at:hi - at]})
        at += len(x)
    t, pos, _ = plain(sub)
    lead = len(t) - len(t.lstrip())
    lead += len(t.strip()) - len(t.strip().lstrip(". "))
    t = t.strip().lstrip(". ")
    if t.endswith(".") and _is_end(t, len(t) - 1): t = t[:-1]
    t = t[:1].upper() + t[1:]
    # pos: raw offsets from the item's start, of the characters kept
    hs = to_plain(pos, start - a) - lead
    he = to_plain(pos, end - a) - lead
    return t, max(0, hs), min(len(t), he), note


PUB = re.compile(r",\s*(1[4-9]\d\d|in-)")
TITLE = re.compile(r"^(?:Voy(?:ez|\.)\s+(?:la |le |les |l’|aussi )?)?(?:Hist\.|Histoire|Mém\.|Mémoires?|Monogr\.|Monographie|"
                   r"Descript\.|Description|Notice|Annales|Itinéraire|Statistique|Bulletin|Recueil|Antiquités|Archives|"
                   r"Essai|Revue|Collection|Docum|Dictionnaire|Glossaire|Inventaire|Cartulaire|Chronique)\b")
CITE = re.compile(r"\b(?:t\.\s*[IVX\d]|p\.\s*\d|in-(?:4|8|12|fol|f))\b|,\s*(?:publié\s+)?par\s+(?:M+\.|l’abbé|D\.|dom|[A-Z]\.)|\b(?:publ?\.|publié|éd\.|édit\.|édition)")


def is_publication(text, start, end):
    """The name is where a book was published: ". Amiens, 1847." / "Paris, 1864." at the start of a note."""
    return bool(PUB.match(text, end)) and (start == 0 or re.search(r"[.),(]\s*$", text[:start]) is not None)


def is_book(sent):
    """The sentence of a note is a book reference ("Monographie de l’église Saint-Eustache", "…, par M. Dusevel")."""
    s = sent.strip("… ")
    if re.search(r"\bnous\b", s): return False
    if TITLE.match(s): return True
    # "Voyez l’ouvrage de M. Caillat, Monographie de l’église Saint-Eustache."
    if re.match(r"Voy(?:ez|\.)\s", s) and len(s) < 200 and re.search(
            r"\b(?:Monographie|Monogr\.|Notice|Description|Descript\.|Histoire|Hist\.|ouvrage|Mémoire|Annales|Recueil)\b", s):
        return True
    if len(s) < 200 and CITE.search(s) and not re.search(r"\b(?:nous|est|sont|était|étaient|fut|furent|a|ont|avait|voit|existe|existait)\b", s):
        return True
    # "L’Église Saint-Eustache à Paris, par Victor Calliat." "Caillat, Monographie de l’église Saint-Eustache."
    return bool(re.search(r",\s*par\s+[A-Z][\w.-]*(?:\s+[A-Z][\w-]*)*\s*\.?$", s) or re.match(r"^[A-Z][\w-]+,\s+(?:Monographie|Histoire|Description|Notice)\b", s))
