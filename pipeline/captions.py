"""His sentence that calls each drawing: "La figure 3 donne l’aspect extérieur…", "…les contreforts (fig. 12)".

calls(blocks) → {number: (block index, sentence)} for the drawings of one article (blocks as in dictionnaire.json).
The call nearest to the drawing wins, before it rather than after (he announces a figure, then shows it).
"""
import re

# "fig. 3", "figure 3", "figures 3 et 4", "(fig. 16 bis)", "(3)", "(fig. 3, 4 et 5)", "(fig. 3 à 6)"
NUM = r"\d+(?:\s*(?:bis|ter))?"
CALL = re.compile(r"(?:\bfig(?:ure)?s?\b\.?\s*|\((?=\s*" + NUM + r"\s*[),;]|\s*" + NUM + r"\s+(?:et|à)\s))"
                  r"(" + NUM + r"(?:\s*(?:,|et|à)\s*" + NUM + r")*)", re.I)
# A sentence ends at ". " before a capital, except after the abbreviations he uses.
ABBR = re.compile(r"(?:\bfig|\bvoy|\bcf|\bM|\bS|\bSt|\bp|\bt|\bchap|\bliv|\bv|\bpl|\bn[os]|\bart|\bid|\bibid|\bJ\.-C|\bet c)$", re.I)
WIDTH = 300


def _numbers(group):
    """'3 et 4' → ['3', '4']; '3 à 6' → ['3', '4', '5', '6']; '16 bis' → ['16 bis']."""
    out = []
    parts = re.split(r"\s*(,|et|à)\s*", group)
    nums, ops = parts[0::2], parts[1::2]
    for k, n in enumerate(nums):
        n = re.sub(r"\s+", " ", n.strip())
        if k and ops[k - 1] == "à" and out and out[-1].isdigit() and n.isdigit():
            out += [str(i) for i in range(int(out[-1]) + 1, int(n) + 1)]
        else:
            out.append(n)
    return out


SHORT = 70


def _sentence(text, start, end, before=""):
    """The sentence of text around [start, end), cut to about WIDTH characters around the call. A short one
    ("Voici (fig. 7)") takes the sentence before it, from [before] (the paragraph before) if need be."""
    starts = [0] + [m.end() for m in re.finditer(r"[.!?»]\s+(?=[«A-ZÀÂÉÈÊÎÔÛÇŒ])", text[:start]) if not ABBR.search(text[:m.start()])]
    a = starts[-1]
    b = len(text)
    for m in re.finditer(r"[.!?](?=\s+[«A-ZÀÂÉÈÊÎÔÛÇŒ]|\s*$)", text[end:]):
        if not ABBR.search(text[:end + m.start()]): b = end + m.end(); break
    if b - a < SHORT and len(starts) > 1:
        a = starts[-2]
    elif b - a < SHORT and before:
        prev = _sentence(before, len(before), len(before))
        if len(prev) < WIDTH: return prev + " " + text[a:b].strip()
    pre = post = ""
    if b - a > WIDTH:
        a2 = max(a, start - WIDTH * 2 // 3)
        if a2 > a: a = text.find(" ", a2) + 1; pre = "…"
        b2 = min(b, max(end + WIDTH // 3, a + WIDTH))
        if b2 < b: b = text.rfind(" ", end, b2) if text.rfind(" ", end, b2) > end else b2; post = "…"
    if b == len(text) and text[a:b].rstrip()[-1:] not in ".!?»": post = "…"
    if not pre and text[a:a + 1].islower(): pre = "…"  # the sentence began before a drawing
    return pre + text[a:b].strip() + post


def text_of(block):
    """The block's text without its footnote calls."""
    return "".join(s.get("x", "") for s in block.get("s", []) if "n" not in s)


def calls(blocks):
    fig_at = {}
    for i, b in enumerate(blocks):
        if b.get("t") == "fig" and b.get("n"):
            for n in [b["n"]] + b.get("ns", []): fig_at.setdefault(n, i)   # "2 et 3": a plate of two figures
    found = {}
    for i, b in enumerate(blocks):
        if b.get("t") not in ("p", "h"): continue
        t = text_of(b)
        prev = next((text_of(blocks[k]) for k in range(i - 1, -1, -1) if blocks[k].get("t") == "p"), "")
        for m in CALL.finditer(t):
            # "(voy. Cathédrale, fig. 2 et 4)" is a figure of another article.
            inside = t[t.rfind("(", 0, m.start()) + 1:m.start()]
            if ("voy" in inside or "voir" in inside) and t.rfind("(", 0, m.start()) > t.rfind(")", 0, m.start()):
                continue
            for n in _numbers(m.group(1)):
                if n not in fig_at: continue
                d = fig_at[n] - i  # > 0: the call is before the drawing
                rank = (0 if d >= 0 else 1, abs(d))
                if n not in found or rank < found[n][0]:
                    found[n] = (rank, i, _sentence(t, m.start(), m.end(), prev))
    return {n: (i, s) for n, (_, i, s) in found.items()}


# "ARC-BOUTANT.", "CATHÉDRALE, s. f.", "ABAQUE, s. m. (tailloir.)", "CORNICHE, s. f, Entablement." stays: his words.
HEAD = re.compile(r"^\s*[A-ZÀ-ÖØ-ÞŒÆ0-9’' ,.\-()—]*?[A-ZÀ-ÖØ-ÞŒÆ]{2}[A-ZÀ-ÖØ-ÞŒÆ’' \-()]*[.,]\s*"
                  r"(?:(?:s|adj|v|subst)\.\s*(?:[mf]\.?\s*)?(?:(?:et\s+[mf]\.?|pl\.?)\s*)?[.,]?\s*)?(?:\([^)]{0,40}\)\s*)?")
# "CHAIRE à prêcher, s. f.", "JOINT s. m.", "ARTS (libéraux), s. m. p.", "TOURELLE (Tournelle), s. f."
HEAD2 = re.compile(r"^\s*[A-ZÀ-ÖØ-ÞŒÆ’'\-]{2,}[^.]{0,70}?[ ,]\s*(?:s|adj|v)\.\s*(?:[mf][.,]?\s*)?(?:(?:p|pl)\.\s*)?[,.]?\s*")
INTRO = 260


def _head(p):
    q = HEAD2.sub("", p, count=1)
    q = q if q != p else HEAD.sub("", p, count=1)
    # a remark in brackets right after it: "(tailloir.)", "(du lat. tribuna).", "(S’emploie au pluriel.)"
    return re.sub(r"^\s*\([^)]{0,40}\)\.?\s*", "", q)


def intro(blocks):
    """The opening of an article, in his words: its first sentences (about INTRO characters), without the
    headword and its grammar ("CATHÉDRALE, s. f."). None when it opens with something else than a paragraph."""
    ps = [text_of(b).strip() for b in blocks if b.get("t") == "p"][:30]
    if not ps or not ps[0]: return None
    ps[0] = _head(ps[0]).strip()
    # An article opening on verses he quotes (Cloître): the first paragraph of his own after them.
    t = _head(next((q for q in ps if q and not q.startswith("«") and len(q) >= 60), ps[0])).lstrip(" .,;")
    if not t: return None
    # Old names or the etymology first ("Fenestre, fenestrele (petite fenêtre), voirrière.", "Pilier, pilare."):
    # from the sentence after them, when there is one.
    m = re.match(r"([^.;:]{1,90})\.\s+(?=[A-ZÀÂÉÈÊÎÔÛÇŒ])", t)
    if m and all(len(i.split()) <= 3 for i in m.group(1).split(",")) and len(t) > m.end() + 60: t = t[m.end():]
    ends = [m.end() for m in re.finditer(r"[.!?»](?=\s+[«A-ZÀÂÉÈÊÎÔÛÇŒ]|\s*$)", t) if not ABBR.search(t[:m.start()])]
    fit = [e for e in ends if e <= INTRO + 60]
    cut = next((e for e in fit if e >= 120), fit[-1] if fit and fit[-1] >= 60 else None)
    if cut is not None: return t[:cut].strip()
    if len(t) <= INTRO: return t
    b = t.rfind(" ", 0, INTRO)
    return t[:b].rstrip(" ,;:") + "…"
