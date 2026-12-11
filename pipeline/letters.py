"""The engraved letters of his drawings that his text refers to: « derrière l’abside en L », « En E était une
galerie », « les fenêtres B du double bas-côté », « de T en V », « en Q, fig. 3 ».

refs(blocks) → [(block index, start, end, letter, figure number, whether the sentence names it)] for one article (blocks as in dictionnaire.json):
each capital letter standing alone in a paragraph, with the drawing it belongs to: the figure named in the same
sentence ("en Q, fig. 3"), else the last drawing shown above the paragraph
(the first drawing, for the text before it). Whether the letter is really on that
drawing is checked against pipeline/letters.tsv (build_db.py); the others are left as plain text.
"""
import re

from captions import text_of

# A capital alone, maybe with a prime (A′), or two or three run together ("l’espace FG", "de AB"); not
# "L’évêque", "C’était", "M. Vitet", nor a Roman numeral ("XII").
LETTER = re.compile(r"(?<![\w’'.\-])([A-Z]{1,3})(′|')?(?![\w’'\-])")
ROMAN = re.compile(r"[IVXLCDM]{2,3}")
# "fig. 3", or a bare "(42)" as in « Nous donnons (42), en A, la coupe… »
FIG = re.compile(r"\bfig(?:ure)?s?\.?\s*(\d+)|\((\d{1,3})\)", re.I)
WORDS = {"et", "de", "le", "la", "les", "in", "ad", "an", "au", "en", "un", "du", "il", "ut", "ex", "id", "is", "os",
         "us", "est", "per", "pro", "sur", "par", "des", "aux", "ou", "si", "ne", "on", "ce", "se", "sa", "son", "qui",
         "que", "sic", "vel", "non", "cum", "sub", "die"}
SENT = re.compile(r"(?<=[.!?;])\s+")


def _sentence_bounds(text):
    # not after an abbreviation: « tours B (voy. fig. 12) », « fig. 3 », « M. Vitet »
    starts = [0] + [m.end() for m in SENT.finditer(text) if not re.search(r"(?:\bvoy|\bfig|\bp|\b[A-Z])\.$", text[:m.start()])]
    return starts + [len(text)]


def refs(blocks):
    out = []
    # before the first drawing, the text speaks of the one that follows it (« La figure 1 donne en A… »)
    current = next((re.sub(r"\s+", " ", b["n"]) for b in blocks if b.get("t") == "fig" and b.get("n")), None)
    for i, b in enumerate(blocks):
        if b.get("t") == "fig":
            if b.get("n"): current = re.sub(r"\s+", " ", b["n"])
            continue
        if b.get("t") != "p" or current is None: continue
        t = text_of(b)
        bounds = _sentence_bounds(t)
        for m in LETTER.finditer(t):
            s, e = m.start(), m.end()
            before, after = t[max(0, s - 12):s], t[e:e + 14]
            if len(m.group(1)) > 1 and ROMAN.fullmatch(m.group(1)): continue
            # "M. Vitet", "S. Denis", "N.-S.": an abbreviation before a name
            if m.group(1) in ("M", "S", "N", "J") and re.match(r"\.(?: [A-ZÉ][a-zé]|-|,|\)| [A-Z]\. )", after) and not re.search(r"\b(?:en|point|lettre)\s$", before): continue
            # "M. A. Thierry": an initial
            if re.search(r"\bM+\.\s$", before) and after.startswith("."): continue
            # "A cette époque": the preposition at the start of a sentence
            # but a legend keeps it: « A est le chœur », « A indique le plan », « A l’église ; B le grand cloître »
            if m.group(1) == "A" and re.match(r"\s+[a-zàâéèêîôûç]", after) and (s == 0 or re.search(r"[.!?;:«]\s*$", t[:s])) \
                    and not re.match(r"\s+(?:est|sont|était|étaient|étant|indique|donne|représente|montre|marque)\b", t[e:]) \
                    and not re.search(r"[;,]\s+[B-Z]′?\s+[a-zàâéèêîôûç’]", t[e:e + 160]): continue
            # the figure named in the same sentence, or the last one shown
            k = max(j for j in range(len(bounds) - 1) if bounds[j] <= s)
            named = [a or b for a, b in FIG.findall(t[bounds[k]:bounds[k + 1]])]
            fig = named[0] if len(set(named)) == 1 else current
            out.append((i, s, e, m.group(1) + ("′" if m.group(2) else ""), fig, len(set(named)) == 1))
        # lowercase letters: only when set alone in italics, as in his legends (« *b* le jardin potager ; *d* le
        # verger »), so that « il y a » never counts; whether the drawing carries it is checked later (build_db)
        at = 0
        for sp in b.get("s", []):
            if "n" in sp: continue
            x = sp.get("x", "")
            lm = re.fullmatch(r"\s*([a-z]{1,3})([′'’]?)\s*", x) if sp.get("i") else None
            # « ab », « cdef » are pairs of points; « et », « de », « in » are words
            if lm and len(lm.group(1)) > 1 and (lm.group(1) in WORDS or len(set(lm.group(1))) < len(lm.group(1)) and lm.group(1) not in ("aa", "bb")): lm = None
            if lm:
                s = at + lm.start(1); e = at + lm.end(2 if lm.group(2) else 1)
                k = max(j for j in range(len(bounds) - 1) if bounds[j] <= s)
                named = [a or b2 for a, b2 in FIG.findall(t[bounds[k]:bounds[k + 1]])]
                fig = named[0] if len(set(named)) == 1 else current
                out.append((i, s, e, lm.group(1) + ("′" if lm.group(2) else ""), fig, len(set(named)) == 1))
            at += len(x)
    out.sort(key=lambda r: (r[0], r[1]))
    return out
