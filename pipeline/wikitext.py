"""Convert proofread Wikisource wikitext (fr.wikisource, Viollet-le-Duc's Dictionnaire) into a small
block model the app renders natively.

Block model (JSON):
  {"t": "p", "s": [span...], "al": "c"|"r" (optional), "v": 1 (verse, optional)}
  {"t": "h", "s": [span...]}                    heading
  {"t": "fig", "f": "File name.png", "n": "62"}   figure; "n" is the figure number when the text gives one
  {"t": "hr"}
Span: {"x": text, "i": 1, "b": 1, "sc": 1, "sup": 1, "l": "Article title", "pl": "Index letter#anchor", "n": note number}
Notes: list of span lists, numbered from 1.
"""
import re
import mwparserfromhell as mw
from mwparserfromhell.nodes import Text, Template, Tag, Wikilink, Comment, HTMLEntity, Heading, ExternalLink, Argument

DICT_PREFIX = "Dictionnaire raisonné de l’architecture française du XIe au XVIe siècle/"
FILE_NS = ("fichier", "file", "image", "ficheir")
SUP_TEMPLATES = {"e": None, "er": "er", "re": "re", "es": "es", "ers": "ers", "res": "res", "o": "o", "exp": None,
                 "me": "me", "mes": "mes", "d": "d", "ème": "e", "ieme": "e", "Ie": "e"}
DROP_TEMPLATES = {"nr", "clr", "interligne", "brn", "ts", "corrbandeau", "nosp", "pagequality", "documentation", "refl",
                  "references", "-"}
unknown_templates = {}


def _arg(t, key, default=None):
    key = str(key)
    return t.get(key).value if t.has(key) else default


def _num_fr(s):
    # {{formatnum:0.30}} renders with a French decimal comma.
    return s.replace(".", ",")


class Converter:
    def __init__(self, file_sizes=None):
        self.blocks, self.notes, self.note_names = [], [], {}
        self.cur, self.pending_figs = [], []
        self.para_attrs = {}
        self.page = 0  # the scanned page being read: set by <!--PAGE:n--> markers (build_dictionary.py)
        self.anchors = []  # <span id> anchors met since the last paragraph: attached to the next one

    # ---- output helpers -------------------------------------------------
    def text(self, s, st):
        if not s:
            return
        span = dict(st); span["x"] = s; span["_pg"] = self.page
        if self.cur and {k: v for k, v in self.cur[-1].items() if k != "x"} == {k: v for k, v in span.items() if k != "x"}:
            self.cur[-1]["x"] += s
        else:
            self.cur.append(span)

    def para_break(self):
        spans = _clean_spans(self.cur)
        if spans:
            b = {"t": "p", "s": spans}; b.update(self.para_attrs)
            if self.anchors: b["a"] = self.anchors; self.anchors = []
            self.blocks.append(b)
        self.cur, self.para_attrs = [], {}
        for f in self.pending_figs:
            self.blocks.append(f)
        self.pending_figs = []

    def figure(self, name):
        name = name.strip().replace("_", " ")
        name = name[:1].upper() + name[1:]  # MediaWiki file names start with a capital
        if not name or name.lower().endswith(".svg") and "OOjs" in name:
            return
        fig = {"t": "fig", "f": name, "_pg": self.page}
        self.pending_figs.append(fig)
        # In a long paragraph, don't push the drawing to its end: cut the paragraph after the last sentence
        # before the drawing, show the drawing there, and go on with the rest of the paragraph.
        text = "".join(sp["x"] for sp in self.cur)
        if len(text) >= 300:
            cut = max((m.end() for m in re.finditer(r"[.;!?»)]\s", text)), default=0)
            if cut >= 120:
                before, after, pos = [], [], 0
                for sp in self.cur:
                    n = len(sp["x"])
                    if pos + n <= cut: before.append(sp)
                    elif pos >= cut: after.append(sp)
                    else:
                        before.append(dict(sp, x=sp["x"][:cut - pos])); after.append(dict(sp, x=sp["x"][cut - pos:]))
                    pos += n
                attrs = self.para_attrs
                self.cur = before; self.para_break()
                self.cur, self.para_attrs = after, attrs

    # ---- tree walk --------------------------------------------------------
    def walk(self, nodes, st):
        for node in nodes:
            self.node(node, st)

    def node(self, n, st):
        if isinstance(n, Text):
            self.plain(str(n), st)
        elif isinstance(n, HTMLEntity):
            self.text(n.normalize(), st)
        elif isinstance(n, Comment):
            m = re.fullmatch(r"PAGE:(\d+)", str(n.contents).strip())
            if m: self.page = int(m.group(1))
            m = re.fullmatch(r"ANCHOR:(.+)", str(n.contents).strip())
            if m: self.anchors.append(m.group(1))
        elif isinstance(n, Template):
            self.template(n, st)
        elif isinstance(n, Wikilink):
            self.wikilink(n, st)
        elif isinstance(n, Tag):
            self.tag(n, st)
        elif isinstance(n, Heading):
            self.para_break(); self.walk(n.title.nodes, dict(st, b=1)); self.para_break()
            if self.blocks and self.blocks[-1]["t"] == "p":
                self.blocks[-1]["t"] = "h"
        elif isinstance(n, ExternalLink):
            if n.title: self.walk(n.title.nodes, st)
        elif isinstance(n, Argument):
            pass
        else:
            self.text(str(n), st)

    def plain(self, s, st):
        # Blank lines separate paragraphs; single newlines are spaces. Leading ':' indents are dropped.
        parts = re.split(r"\n[ \t]*\n+", s)
        for i, p in enumerate(parts):
            if i:
                self.para_break()
            p = re.sub(r"(^|\n)[:*#;]+ ?", r"\1", p)
            p = p.replace("</span>", "")  # the end of an anchor span removed by prepare()
            if st.get("v"):
                self.text(p, st)
            else:
                self.text(re.sub(r"\s*\n\s*", " ", p), st)

    def wikilink(self, n, st):
        target = str(n.title).strip()
        ns = target.split(":", 1)[0].strip().lower() if ":" in target else ""
        if ns in FILE_NS:
            self.figure(target.split(":", 1)[1])
            return
        label = n.text if n.text is not None else None
        if target.startswith(DICT_PREFIX) or target.startswith("../"):
            art = target[len(DICT_PREFIX):] if target.startswith(DICT_PREFIX) else target[3:].rstrip("/")
            if label is not None: self.walk(label.nodes, dict(st, l=art))
            else: self.text(art, dict(st, l=art))
        elif label is not None:
            self.walk(label.nodes, st)
        else:
            self.text(target.split(":")[-1].split("#")[0], st)

    def tag(self, n, st):
        name = str(n.tag).lower().strip()
        if name in ("i", "em"):
            self.walk(n.contents.nodes if n.contents else [], dict(st, i=1))
        elif name in ("b", "strong"):
            self.walk(n.contents.nodes if n.contents else [], dict(st, b=1))
        elif name == "sup":
            self.walk(n.contents.nodes if n.contents else [], dict(st, sup=1))
        elif name == "ref":
            self.ref(n, st)
        elif name in ("references", "section", "pagequality", "templatestyles"):
            pass
        elif name == "br":
            self.text("\n", st) if st.get("v") else self.text(" ", st)
        elif name == "poem":
            self.para_break()
            self.walk(mw.parse(str(n.contents or "")).nodes, dict(st, v=1))
            self.para_attrs = {"v": 1}; self.para_break()
        elif name == "math":
            self.text(str(n.contents or ""), st)
        elif name in ("nowiki",):
            self.text(str(n.contents or ""), st)
        elif name in ("table",) or str(n.wiki_markup or "").startswith("{|"):
            self.table(n, st)
        elif name in ("p", "div", "center"):
            self.para_break(); self.walk(n.contents.nodes if n.contents else [], st); self.para_break()
        elif name in ("li", "dd", "dt"):
            self.para_break(); self.walk(n.contents.nodes if n.contents else [], st)
        elif name in ("tr", "td", "th"):
            self.walk(n.contents.nodes if n.contents else [], st); self.text(" ", st)
        else:
            if n.contents: self.walk(n.contents.nodes, st)

    def table(self, n, st):
        # Tables are rare in articles (dimension lists). Render each row as a line of text.
        self.para_break()
        for row in n.contents.filter_tags(matches=lambda t: str(t.tag).lower() == "tr", recursive=False) if n.contents else []:
            cells = [c for c in row.contents.filter_tags(recursive=False) if str(c.tag).lower() in ("td", "th")]
            for i, c in enumerate(cells):
                if i: self.text(" · ", st)
                self.walk(c.contents.nodes if c.contents else [], st)
            self.para_break()

    def ref(self, n, st):
        name = n.get("name").value.strip().strip('"') if n.has("name") else None
        follow = n.get("follow").value.strip().strip('"') if n.has("follow") else None
        saved_cur, saved_attrs, saved_figs = self.cur, self.para_attrs, self.pending_figs
        self.cur, self.para_attrs, self.pending_figs = [], {}, []
        self.walk(n.contents.nodes if n.contents else [], {})
        spans = _clean_spans(self.cur)
        self.cur, self.para_attrs, self.pending_figs = saved_cur, saved_attrs, saved_figs + self.pending_figs
        if follow and follow in self.note_names:
            idx = self.note_names[follow]
            self.notes[idx - 1] += [{"x": " "}] + spans
            return
        if name and name in self.note_names and not spans:
            idx = self.note_names[name]
        else:
            self.notes.append(spans); idx = len(self.notes)
            if name: self.note_names[name] = idx
        self.cur.append({"x": str(idx), "n": idx})

    def template(self, t, st):
        name = str(t.name).strip()
        key = name[0].lower() + name[1:] if name else name
        lk = name.lower()
        a1 = _arg(t, 1)
        if lk.startswith("formatnum:"):
            self.text(_num_fr(name.split(":", 1)[1].strip()), st); return
        if lk in DROP_TEMPLATES or lk == "tiret":  # {{tiret}} shows nothing outside Page:; {{tiret2}} gives the whole word
            return
        if lk.startswith("lettrine/"):
            self.text(name.split("/", 1)[1], st); return
        if lk == "s":
            num = str(a1 or "").strip(); sup = str(_arg(t, 2, "e") or "e").strip() or "e"; mode = str(_arg(t, 3, "") or "").strip()
            self.text(num, dict(st, sc=1)); self.text(sup, dict(st, sup=1))
            self.text({"": " siècle", "-": "", "s": " siècles", "s.": " s.", "ss.": " s."}.get(mode, " siècle"), st)
        elif lk in ("sc", "pc", "petites capitales"):
            if a1: self.walk(a1.nodes, dict(st, sc=1))
        elif lk in ("rom", "rom-min"):
            if a1: self.walk(a1.nodes, dict(st, sc=1))
        elif lk in ("rom-maj", "rom-maj-sc", "romain"):
            if a1: self.text(str(a1).strip().upper(), st)
        elif name in SUP_TEMPLATES or lk in SUP_TEMPLATES:
            v = SUP_TEMPLATES.get(name) or SUP_TEMPLATES.get(lk) or (str(a1).strip() if a1 else "e")
            self.text(v, dict(st, sup=1))
        elif lk == "drafl":
            target = str(a1 or "").strip(); label = _arg(t, 2)
            stl = dict(st, sc=1, l=target)
            if label is not None and str(label).strip(): self.walk(label.nodes, stl)
            else: self.text(target, stl)
        elif lk == "drafl2":
            letter = str(a1 or "").strip(); anchor = str(_arg(t, 2, "") or "").strip(); label = _arg(t, 3)
            stl = dict(st, pl=letter + "#" + anchor)
            if label is not None and str(label).strip(): self.walk(label.nodes, stl)
            else: self.text(anchor.replace(".", " "), stl)
        elif lk in ("ancre",):
            lab = _arg(t, 2)
            if lab is not None: self.walk(lab.nodes, st)
        elif lk in ("motancre",):
            if a1: self.walk(a1.nodes, st)
        elif lk == "drafim":
            self.figure(str(a1 or ""))
        elif lk == "img float":
            f = _arg(t, "file") or a1
            if f is not None: self.figure(str(f))
        elif lk == "tiret2":
            whole = _arg(t, "motcomplet")
            self.text(str(whole).strip() if whole is not None else str(a1 or "").strip() + str(_arg(t, 2, "") or "").strip(), st)
        elif lk in ("sic2", "lang", "taille", "t", "espacé", "nobr", "lettrine", "coloré", "souligné", "nowrap", "ls", "gauche", "g"):
            # Content-carrying templates: render the text argument.
            if lk == "lang":
                txt = _arg(t, "texte") or (_arg(t, 3) if str(a1 or "").strip() in ("ltr", "rtl") else _arg(t, 2))
                if txt is not None: self.walk(txt.nodes, dict(st, i=1) if not st.get("i") else st)
            elif lk == "espacé":
                txt = _arg(t, 2) or a1
                if txt is not None: self.walk(txt.nodes, st)
            elif lk == "coloré":
                txt = _arg(t, 2)
                if txt is not None: self.walk(txt.nodes, st)
            elif a1 is not None:
                self.walk(a1.nodes, st)
        elif lk in ("corr", "corr2"):
            c = _arg(t, 2)
            if c is not None: self.walk(c.nodes, st)
        elif lk == "roi":
            self.text(str(a1 or "").strip()[:1].upper() + str(a1 or "").strip()[1:], st)
            n2 = str(_arg(t, 2, "") or "").strip()
            if n2.lower() == "ier": self.text(" I", st); self.text("er", dict(st, sup=1))
            elif n2: self.text(" " + n2.upper(), st)
        elif lk in ("centré", "c", "centrer", "center", "centre"):
            self.para_break()
            if a1 is not None: self.walk(a1.nodes, st)
            self.para_attrs = {"al": "c"}; self.para_break()
        elif lk in ("d", "droite"):
            self.para_break()
            if a1 is not None: self.walk(a1.nodes, st)
            self.para_attrs = {"al": "r"}; self.para_break()
        elif lk in ("a", "alinéa", "colonnes"):
            self.para_break()
            body = a1 if lk != "colonnes" else (_arg(t, 1) or _arg(t, "texte"))
            if body is not None: self.walk(body.nodes, st)
            self.para_break()
        elif lk in ("t2", "t3", "t4", "t5"):
            self.para_break()
            if a1 is not None: self.walk(a1.nodes, dict(st, b=1))
            self.para_break()
            if self.blocks and self.blocks[-1]["t"] == "p": self.blocks[-1]["t"] = "h"
        elif lk in ("—", "separateur", "séparateur", "filet", "astérisme"):
            if lk == "filet": self.text(" … ", st)
            else: self.para_break(); self.blocks.append({"t": "hr"})
        elif lk in ("pds", "pointsdesuite"):
            if a1 is not None: self.walk(a1.nodes, st)
            a2 = _arg(t, 2)
            if a2 is not None and str(a2).strip(): self.text(" … ", st); self.walk(a2.nodes, st)
        elif lk == "m.":
            self.text("M.", st)
        elif lk == "mm.":
            self.text("MM.", st)
        elif lk == "mme":
            self.text("M", st); self.text("me", dict(st, sup=1))
        elif lk == "n°":
            self.text("n", st); self.text("o", dict(st, sup=1)); self.text(" " + str(a1 or "").strip(), st)
        elif lk in ("ellipse", "…"):
            self.text("…", st)
        elif lk in ("em", "espaces", "esp"):
            self.text(" ", st)
        elif re.fullmatch(r"\d+(e|o|er|re|es|os|me)|[ivxlc]+(er|e|re)", lk):
            m = re.fullmatch(r"(\d+|[ivxlc]+)(.*)", name.strip(), re.I)
            self.text(m.group(1), st); self.text(m.group(2), dict(st, sup=1))
        elif lk in ("fo", "vo", "ro", "nos", "dr", "mgr", "mlle", "mme"):
            head, tail = {"fo": ("f", "o"), "vo": ("v", "o"), "ro": ("r", "o"), "nos": ("n", "os"), "dr": ("D", "r"),
                          "mgr": ("M", "gr"), "mlle": ("M", "lle"), "mme": ("M", "me")}[lk]
            self.text(head, st); self.text(tail, dict(st, sup=1))
            if a1 is not None: self.text("\u00a0" + str(a1).strip(), st)
        elif lk in ("fig.", "t.", "p."):
            self.text(name.strip() + ((" " + str(a1).strip()) if a1 else ""), st)
        elif lk == "pg":
            self.text("p." + (("\u00a0" + str(a1).strip()) if a1 else ""), st)
        elif lk == "unité":
            self.text(_num_fr(str(a1 or "").strip()), st)
            if _arg(t, 2) is not None: self.text("\u00a0" + str(_arg(t, 2)).strip(), st)
        elif lk in ("abréviation", "abr", "abbr"):
            if a1 is not None: self.walk(a1.nodes, st)
        elif lk in ("vert", "rouge", "lié", "sp"):
            if a1 is not None: self.walk(a1.nodes, st)
            elif lk == "sp": self.text(" ", st)
        elif lk == "table":
            self.para_break()
            ti = _arg(t, "titre")
            if ti is not None: self.walk(ti.nodes, st)
            pg = _arg(t, "page")
            if pg is not None and str(pg).strip(): self.text(" … ", st); self.walk(pg.nodes, st)
            self.para_break()
        elif lk in ("pli", "page link"):
            self.text(str(_arg(t, 3) or a1 or ""), st)
        else:
            unknown_templates[name] = unknown_templates.get(name, 0) + 1
            if a1 is not None:
                self.walk(a1.nodes, st)

    def finish(self):
        self.para_break()
        return self.blocks, self.notes


def _clean_spans(spans):
    out = []
    for s in spans:
        if not s.get("x"):
            continue
        out.append(s)
    # Trim leading/trailing whitespace and collapse runs of spaces.
    for s in out:
        if "v" not in s:
            s["x"] = re.sub(r"[ \t]{2,}", " ", s["x"])
    while out and not out[0]["x"].strip() and "n" not in out[0]:
        out.pop(0)
    while out and not out[-1]["x"].strip() and "n" not in out[-1]:
        out.pop()
    if out:
        out[0]["x"] = out[0]["x"].lstrip(); out[-1]["x"] = out[-1]["x"].rstrip()
    for s in out:
        s.pop("v", None)
    return [s for s in out if s["x"]]


def prepare(wikitext):
    """Smooth over markup the parser would otherwise print as text."""
    w = re.sub(r"</?p\s*>", "\n\n", wikitext)  # a bare <p> used as a paragraph break
    # Anchors (often left unclosed): the Wikisource place index links to them. Keep them as markers.
    w = re.sub(r"<span\s+id\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)\s*/?>",
               lambda m: "<!--ANCHOR:%s-->" % m.group(1).strip("\"'"), w)
    w = w.replace("<i/i>", "")  # a typo in the source (Donjon)
    w = re.sub(r"<span\s+d\s*=\s*\"([^\"]*)\"\s*>", r"<!--ANCHOR:\1-->", w)  # another typo (id → d)
    # {{lang|xx|text}} only marks a language: unwrap it first, as italics sometimes straddle its edge.
    w = re.sub(r"\{\{\s*lang\s*\|\s*[\w-]+\s*\|\s*(?:texte\s*=\s*)?((?:(?!\{\{|\}\}).)*?)\}\}", r"\1", w, flags=re.S)
    # MediaWiki sets <ref> and <poem> aside before reading apostrophes: italics around a note stay italics,
    # and apostrophes inside the note pair up among themselves. Innermost first, then the text around.
    held = []
    inner = re.compile(r"<(ref|poem)\b([^>]*?)(?<!/)>((?:(?!<(?:ref|poem)\b).)*?)</\1\s*>", re.S)
    while True:
        w2 = inner.sub(lambda m: (held.append("<%s%s>%s</%s>" % (m[1], m[2], _quotes(m[3]), m[1])),
                                  "\x00%d\x00" % (len(held) - 1))[1], w)
        if w2 == w: break
        w = w2
    w = _quotes(w)
    while "\x00" in w:
        w = re.sub(r"\x00(\d+)\x00", lambda m: held[int(m[1])], w)
    return w


def _quotes(text):
    return "\n".join(quotes_to_tags(line) for line in text.split("\n"))


def quotes_to_tags(line):
    """MediaWiki's doQuotes: '' and ''' become <i> and <b>, line by line, and whatever is left open closes
    at the end of the line. The parser alone lets one unclosed ''' run on for pages."""
    arr = re.split(r"(''+)", line)
    if len(arr) == 1:
        return line
    ni = nb = 0
    for i in range(1, len(arr), 2):
        n = len(arr[i])
        if n == 4: arr[i - 1] += "'"; arr[i] = "'''"
        elif n > 5: arr[i - 1] += "'" * (n - 5); arr[i] = "'''''"
        n = len(arr[i])
        if n == 2: ni += 1
        elif n == 3: nb += 1
        elif n == 5: ni += 1; nb += 1
    if ni % 2 and nb % 2:  # one ''' is really an apostrophe followed by ''
        single = multi = space = None
        for i in range(1, len(arr), 2):
            if len(arr[i]) == 3:
                x1 = arr[i - 1][-1:] ; x2 = arr[i - 1][-2:-1]
                if x1 == " ":
                    space = space if space is not None else i
                elif x2 == " " or x2 == "":
                    single = i; break
                else:
                    multi = multi if multi is not None else i
        k = single if single is not None else multi if multi is not None else space
        if k is not None:
            arr[k] = "''"; arr[k - 1] += "’"
    out, buf, state = [], "", ""
    for i, piece in enumerate(arr):
        if i % 2 == 0:
            if state == "both": buf += piece
            else: out.append(piece)
            continue
        n = len(piece)
        if n == 2:
            if state == "i": out.append("</i>"); state = ""
            elif state == "bi": out.append("</i>"); state = "b"
            elif state == "ib": out.append("</b></i><b>"); state = "b"
            elif state == "both": out.append("<b><i>" + buf + "</i>"); state = "b"
            else: out.append("<i>"); state += "i"
        elif n == 3:
            if state == "b": out.append("</b>"); state = ""
            elif state == "bi": out.append("</i></b><i>"); state = "i"
            elif state == "ib": out.append("</b>"); state = "i"
            elif state == "both": out.append("<i><b>" + buf + "</b>"); state = "i"
            else: out.append("<b>"); state += "b"
        else:
            if state == "b": out.append("</b><i>"); state = "i"
            elif state == "i": out.append("</i><b>"); state = "b"
            elif state == "bi": out.append("</i></b>"); state = ""
            elif state == "ib": out.append("</b></i>"); state = ""
            elif state == "both": out.append("<i><b>" + buf + "</b></i>"); state = ""
            else: buf = ""; state = "both"
    if state == "both" and buf: out.append("<b><i>" + buf + "</i></b>")
    elif state in ("b", "ib"): out.append("</b>" + ("</i>" if state == "ib" else ""))
    elif state in ("i", "bi"): out.append(("</b>" if state == "bi" else "") + "</i>")
    return "".join(out)


def convert(wikitext):
    c = Converter()
    c.walk(mw.parse(prepare(wikitext), skip_style_tags=False).nodes, {})
    return c.finish()
