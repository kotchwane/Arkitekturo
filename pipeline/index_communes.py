"""Read the fr.wikisource "Index communes" of the Dictionnaire (26 pages, one per letter) into a list of
places: commune, département, monuments, and for each monument the articles that speak of it, with the
century, the volume and the references (printed pages, figure numbers, or anchors in the text).

The index is the work of Wikisource contributors, not of Viollet-le-Duc; it is a starting point for the
gazetteer, the app finds every mention in the text itself (build_places.py).

Usage: python -I pipeline/index_communes.py DUMP_JSONL OUT_JSON
"""
import json, re, sys

PREFIX = "Dictionnaire raisonné de l’architecture française du XIe au XVIe siècle"
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}


def strip_markup(s):
    s = re.sub(r"<span[^>]*>|</span>|<div[^>]*>|</div>|'''|''", "", s)
    s = re.sub(r"\{\{e\}\}", "e", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    return re.sub(r"\s+", " ", s).strip()


def cells_of(row):
    """A table row's cells as (attributes, content). Cells start a line with '|' (or '||' on one line)."""
    out = []
    for line in row.split("\n"):
        line = line.rstrip()
        if not line.startswith("|") or line.startswith("|}") or line.startswith("|-"):
            if out and line and not line.startswith(("{|", "|}", "|-", "!")):
                out[-1] = (out[-1][0], out[-1][1] + "\n" + line)  # a cell's content can run over lines
            continue
        for cell in re.split(r"\|\|", line[1:]):
            # "attrs | content": the first single '|' outside [[ ]] and {{ }} separates them
            depth, cut = 0, None
            for i, ch in enumerate(cell):
                if cell.startswith(("[[", "{{"), i): depth += 1
                elif cell.startswith(("]]", "}}"), i): depth -= 1
                elif ch == "|" and depth == 0: cut = i; break
            if cut is not None and re.match(r"\s*(style|rowspan|colspan|width|align|class)\b", cell[:cut]):
                out.append((cell[:cut], cell[cut + 1:]))
            else:
                out.append(("", cell))
    return out


def article_of(content):
    m = re.search(r"\[\[([^|\]]+)(?:\|([^\]]*))?\]\]", content)
    if not m:
        return None
    target = m.group(1)
    if "/" in target:
        name = target.rsplit("/", 1)[1]
    else:
        name = re.sub(r"^.*Tome \d+,\s*", "", target)
    return name.split("#")[0].strip()


def refs_of(content):
    s = content.strip()
    out = {}
    for m in re.finditer(r"lien\s*=\s*[^|}]*#([^|}\s]+)", s):
        out.setdefault("anchors", []).append(m.group(1))
    t = strip_markup(re.sub(r"\{\{Lien sur icône[^}]*\}\}", "", s))
    if not t:
        return out
    m = re.fullmatch(r"p\.?\s*(\d+)", t)
    if m:
        out.setdefault("pages", []).append(int(m.group(1)))
    elif re.fullmatch(r"\d+\s*(bis|ter|[A-Z])?", t):
        out.setdefault("figs", []).append(t.replace(" ", ""))
    else:
        out.setdefault("other", []).append(t)
    return out


BUILDING = re.compile(r"(?i)^(ancien(ne)?s?\s+|ruines?\s+(de\s+|du\s+|des\s+)?|grande?\s+|petite?\s+|vieux\s+|vieille\s+)?"
                      r"(église|cathédrale|abbaye|abbatiale|basilique|chapelle|sainte-chapelle|prieuré|monastère|couvent|"
                      r"cloître|collégiale|baptistère|château|châtelet|donjon|manoir|maison|hôtel|palais|évêché|"
                      r"archevêché|tour|porte|pont|ville|cité|enceinte|remparts?|fort|forteresse|bastille|beffroi|"
                      r"hôpital|hôtel-dieu|maladrerie|léproserie|collège|grange|grenier|halle|moulin|fontaine|puits|"
                      r"musée|cimetière|croix|lanterne|salle|synagogue|mosquée|temple|commanderie|logis|presbytère|"
                      r"bibliothèque|école|église \(abb\.\)|siège|loge|bourg|village|camp|oppidum|théâtre|arc|"
                      r"aqueduc|thermes|amphithéâtre|mur|murailles|fortifications|bailliage|tribunal|chartreuse|"
                      r"hospice|confrérie|portail|clocher|chapelles?)\b")


CENTURY = re.compile(r"(?:[IVX]+e?(?:\s*s\.)?[\s,–-]*(?:et\s+)?)+")


def is_building(name):
    return bool(BUILDING.match(name.strip()))


def parse_letter(text):
    """Rows are told apart by their content, not by rowspan counts (some counts are wrong in the source):
    a cell with a bold [[w:...]] link starts a commune; a following cell with a rowspan starts a monument."""
    places = []
    commune = monument = part = sticky = None
    body = text[text.find("{|"):]
    for row in re.split(r"\n\|-[^\n]*", body):
        cells = cells_of(row)
        if not cells or (len(cells) == 1 and "colspan" in cells[0][0]):
            continue
        if any("background:#fcffe5" in a for a, _ in cells):  # header row
            continue
        if all(not strip_markup(c) and "lien" not in c for _, c in cells):
            continue
        i = 0
        first = cells[0][1]
        bold = re.search(r"'''(.+?)'''", first)
        if bold and (re.search(r"'''\s*\(", first) or "[[w:" in bold.group(1)):
            i = 1
            m = re.search(r"\[\[w:(?:fr:)?([^|\]]+)\|([^\]]+)\]\]", bold.group(1))
            dept = re.search(r"\(\s*\[\[w:([^|\]]+)\|([^\]]+)\]\]\s*\)", first)
            commune = {"name": m.group(2).strip() if m else strip_markup(bold.group(1)),
                       "wiki": m.group(1).strip() if m else None,
                       "dept": dept.group(2).strip() if dept else strip_markup(first[bold.end():]).strip("() ") or None,
                       "monuments": []}
            places.append(commune); monument = None
        if commune is None:
            continue
        after_commune = i == 1
        if i < len(cells) and (after_commune or "rowspan" in cells[i][0]) and not CENTURY.fullmatch(strip_markup(cells[i][1])):
            name = strip_markup(cells[i][1]); i += 1
            if monument and monument["name"] and not after_commune and not is_building(name):
                part = name  # Amiens: Cathédrale, then Abside, Arc-boutant… are parts of the cathedral
            else:
                monument = {"name": name, "refs": []}; part = None
                commune["monuments"].append(monument)
        elif after_commune:
            part = None
        # A century cell spanning several rows (Carcassonne, Saint-Denis): the next rows lack that column.
        rest = cells[i:]
        if len(rest) > 1 and "rowspan" in rest[1][0] and CENTURY.fullmatch(strip_markup(rest[1][1])):
            rs = re.search(r"rowspan\s*=\s*\"?(\d+)", rest[1][0])
            sticky = [strip_markup(rest[1][1]), int(rs.group(1)) if rs else 1]
        elif sticky and sticky[1] > 0 and rest:
            rest = rest[:1] + [("", sticky[0])] + rest[1:]
        if sticky: sticky[1] -= 1
        cells = cells[:i] + rest
        if monument is None:
            monument = {"name": "", "refs": []}; commune["monuments"].append(monument)
        rest = cells[i:]
        if not rest:
            continue
        ref = {"article": article_of(rest[0][1])}
        joined = "".join(c for _, c in rest)
        if len(rest) > 1: ref["century"] = strip_markup(rest[1][1])
        if len(rest) > 2:
            v = strip_markup(rest[2][1]); ref["vol"] = ROMAN.get(v, v)
        for _, c in rest[3:]:
            for k, v in refs_of(c).items():
                ref.setdefault(k, []).extend(v)
        anchors = re.findall(r"<span id=\"?([^\">]+)\"?>", joined)
        anchors += [a for a in ref.get("anchors", []) if a not in anchors]
        if anchors: ref["anchors"] = anchors
        files = re.findall(r"lien\s*=\s*m:(?:Image|File|Fichier):([^|}]+)", joined)
        if files: ref["files"] = [f.strip().replace("_", " ") for f in files]
        if part: ref["part"] = part
        if not ref["article"]:  # older rows link the article only through the anchor
            m = re.search(r"lien\s*=\s*[^|}]*?(?:/|Tome \d+,\s*)([^/#|}]+)#", joined)
            if m: ref["article"] = m.group(1).strip()
        monument["refs"].append(ref)
    return places


def main(dump, out):
    pages = {}
    for line in open(dump):
        d = json.loads(line)
        m = re.fullmatch(re.escape(PREFIX) + r"/Index communes ([A-Z])", d["title"])
        if m: pages[m.group(1)] = d["text"]
    places = []
    for letter in sorted(pages):
        places += parse_letter(pages[letter])
    json.dump(places, open(out, "w"), ensure_ascii=False, indent=1)
    nm = sum(len(p["monuments"]) for p in places); nr = sum(len(m["refs"]) for p in places for m in p["monuments"])
    print(f"{len(places)} communes, {nm} monuments, {nr} references, letters: {''.join(sorted(pages))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
