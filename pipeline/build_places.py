"""Every place and building Viollet-le-Duc names in the Dictionnaire, with every mention.

Sources:
- the fr.wikisource "Index communes" (build/index-communes.json): the list of places (commune, département)
  and drawings linked to them;
- Wikidata (data/raw/wikidata-places.json, optional): coordinates, cathedral dedications;
- pipeline/place_aliases.tsv: a few hand-checked names (Sainte-Chapelle → Paris, Notre-Dame du Port → Clermont);
- the text itself: each occurrence of a place name is a mention; the words before it tell the building
  ("cathédrale de", "Saint-Urbain de", "des églises de Paris, de Reims…").

Output build/places.json:
  places:    [{id, name, dept, lat, lon, qid, wiki}]
  buildings: [{id, place, name, kind, dedication}]
  mentions:  [{article, where: "b"|"n", index, start, end, place, building|null, figs: [fig numbers]}]
  figures:   [{article, file, place, building|null, how: "file"|"text"|"index"}]

Usage: python -I pipeline/build_places.py DICTIONARY_JSON INDEX_JSON ALIASES_TSV WIKIDATA_JSON|- OUT_JSON
"""
import collections, json, os, re, sys, unicodedata

KINDS = {  # building words as he writes them → the kind shown in the app
    "cathédrale": "cathédrale", "cathédrales": "cathédrale",
    "église": "église", "églises": "église",
    "abbaye": "abbaye", "abbayes": "abbaye", "abbatiale": "abbaye", "abbatiales": "abbaye",
    "collégiale": "collégiale", "collégiales": "collégiale",
    "prieuré": "prieuré", "prieurés": "prieuré",
    "chapelle": "chapelle", "chapelles": "chapelle",
    "cloître": "cloître", "cloîtres": "cloître",
    "chartreuse": "chartreuse", "couvent": "couvent", "couvents": "couvent",
    "château": "château", "châteaux": "château", "donjon": "donjon", "donjons": "donjon",
    "manoir": "manoir", "palais": "palais", "évêché": "évêché", "archevêché": "archevêché",
    "salle": "salle", "salles": "salle", "maison": "maison", "maisons": "maison",
    "hôtel": "hôtel", "hôtels": "hôtel", "hôtel-Dieu": "hôtel-Dieu", "hôpital": "hôpital", "hôpitaux": "hôpital",
    "beffroi": "beffroi", "beffrois": "beffroi", "halle": "halle", "halles": "halle",
    "grange": "grange", "granges": "grange", "pont": "pont", "ponts": "pont",
    "porte": "porte", "portes": "porte", "tour": "tour", "tours": "tour",
    "enceinte": "enceinte", "enceintes": "enceinte", "cité": "cité", "remparts": "enceinte",
    "ville": "ville", "villes": "ville",
}
QUALIF = r"(?:abbatiale|collégiale|paroissiale|cathédrale|priorale|métropolitaine|haute|basse|ancienne|vieille|grande|petite|neuve|romane|primitive|actuelle)"
DEDIC = r"(?:Notre-Dame|Saint(?:e)?-[A-ZÉÈÊ][\w’'-]*?(?:-(?:et|ès|des|de|du|la|le|aux)-[\w’'-]+)*)"
PREP = r"(?:de\s+la\s+|de\s+l’|des\s+|du\s+|de\s+|d’|à\s+la\s+|à\s+l’|au\s+|aux\s+|à\s+)"


def fold(s):
    s = unicodedata.normalize("NFD", s.lower().replace("œ", "oe").replace("æ", "ae"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def load_text(arts):
    """(article id, 'b'|'n', index, text) for every paragraph and note."""
    out = []
    for aid, a in enumerate(arts):
        for i, b in enumerate(a["blocks"]):
            if b.get("t") in ("p", "h"):
                out.append((aid, "b", i, "".join(s.get("x", "") for s in b.get("s", []))))
        for i, n in enumerate(a["notes"]):
            out.append((aid, "n", i, "".join(s.get("x", "") for s in n)))
    return out


def display_name(name):
    """'Blanc (Le)' → 'Le Blanc'; 'Bec (du)' → 'Le Bec'."""
    m = re.match(r"^(.+?)\s*\((Le|La|Les|L’|du|de la)\)$", name)
    if m:
        art = {"du": "Le", "de la": "La"}.get(m.group(2), m.group(2))
        return (art + ("" if art.endswith("’") else " ") + m.group(1)).strip()
    return name


def variants(name):
    """The spellings to look for. The article goes with the preposition in his text (Le Mans → du Mans,
    La Charité → de la Charité), so the name is matched without it."""
    out = {name}
    m = re.match(r"^(?:(?:Le|La|Les)\s+|L’|L')(.+)$", name)
    if m:
        out.add(m.group(1))
    return out


# Regions, countries and words that follow "église de" without being a town.
NOT_TOWNS = set("""France Dieu Jésus-Christ Notre-Seigneur Bourgogne Normandie Champagne Picardie Auvergne Provence
Languedoc Poitou Berry Bretagne Île-de-France Angleterre Allemagne Italie Espagne Orient Occident Europe Grèce Syrie
Palestine Égypte Flandre Flandres Lorraine Alsace Saintonge Périgord Limousin Guyenne Gascogne Anjou Maine Touraine
Nivernais Bourbonnais Lyonnais Dauphiné Savoie Beauvoisis Vexin Valois Soissonnais Laonnais Champagne Brie Gâtinais
Orléanais Blésois Vendômois Quercy Rouergue Albigeois Velay Forez Beaujolais Mâconnais Charolais Morvan Ardennes
Artois Hainaut Vermandois Ponthieu Boulonnais Rhin Loire Seine Saône Rhône Garonne Marne Oise Yonne Aisne Midi Nord
Sicile Lombardie Toscane Venise Constantinople Asie Afrique Rome Jérusalem Saint-Esprit Cîteaux Cluny Clairvaux
Bénédictins Cisterciens Prémontrés Templiers Chartreux Cordeliers Jacobins Célestins Augustins Carmes Mathurins
Roi Reine Évêque Comte Duc Louis Philippe Charles Henri Jean Pierre Paul Jacques Guillaume François
""".split()) - {"Rome", "Venise", "Constantinople", "Jérusalem", "Cluny", "Clairvaux", "Cîteaux"}

REGIONS = {"Champagne", "Bourgogne", "Normandie", "Bretagne", "Provence", "Auvergne", "Picardie", "Lorraine",
           "Alsace", "Berry", "Poitou", "Anjou", "Maine", "Touraine", "Languedoc", "Gascogne", "Guyenne", "Flandre"}
RISKY = {"Thiers", "Constance", "Baron", "Charmant", "Vertus", "Salon", "Moulins", "Aiguillon", "Romans", "Rivière",
         "Val", "Roc", "Rue", "Cordes", "Celles", "Salles", "Sauve", "Poix", "Pont", "Tour", "Tours", "Sens",
         "Saintes", "Vienne", "Sienne", "Viviers", "Vitré", "Charité", "Cercles"}
NOT_TOWNS |= {"Thélème", "Le Haouran", "Haouran", "Angély", "Philippe-Auguste", "La Nativité", "La Charente", "L’Angoumois", "MM", "Charente", "Angoumois"}


def norm_key(name):
    k = fold(name)
    k = re.sub(r"^(?:le|la|les)\s+|^l[’']", "", k)
    return re.sub(r"[^a-z0-9]+", "-", k).strip("-")


# Index "départements" that are countries or regions abroad.
FOREIGN = {"Angleterre", "Allemagne", "Italie", "Espagne", "Suisse", "Belgique", "Turquie", "Syrie", "Palestine",
           "Grèce", "Hongrie", "Autriche", "Pays-Bas", "Portugal", "Écosse", "Irlande", "Égypte", "Israël", "Liban",
           "Chypre", "Malte", "Sicile", "Northumberland", "Rhénanie", "Bavière", "Prusse", "Toscane", "Lombardie"}

HIS_CATHEDRAL = {"Carcassonne": "Saint-Nazaire"}

ARTICLE = {"du": "Le", "au": "Le", "des": "Les", "aux": "Les", "de la": "La", "à la": "La", "de l’": "L’", "à l’": "L’"}

# Départements as the index spells them (1860s names), and the modern ones by INSEE number for the places
# the index lacks. The index's typos are reported to the Wikisource editors.
DEPTS = """Ain Aisne Allier Basses-Alpes Hautes-Alpes Alpes-Maritimes Ardèche Ardennes Ariège Aube Aude Aveyron
Bouches-du-Rhône Calvados Cantal Charente Charente-Inférieure Charente-Maritime Cher Corrèze Côte-d’Or Côtes-du-Nord
Creuse Dordogne Doubs Drôme Eure Eure-et-Loir Finistère Gard Haute-Garonne Gers Gironde Hérault Ille-et-Vilaine
Indre Indre-et-Loire Isère Jura Landes Loir-et-Cher Loire Haute-Loire Loire-Inférieure Loiret Lot Lot-et-Garonne
Lozère Maine-et-Loire Manche Marne Haute-Marne Mayenne Meurthe Meurthe-et-Moselle Meuse Morbihan Moselle Nièvre
Nord Oise Orne Pas-de-Calais Puy-de-Dôme Basses-Pyrénées Hautes-Pyrénées Pyrénées-Orientales Bas-Rhin Haut-Rhin
Rhône Haute-Saône Saône-et-Loire Sarthe Savoie Haute-Savoie Seine Seine-Inférieure Seine-et-Marne Seine-et-Oise
Deux-Sèvres Somme Tarn Tarn-et-Garonne Var Vaucluse Vendée Vienne Haute-Vienne Vosges Yonne Val-d’Oise""".split()
DEPT_TYPOS = {"Lorèze": "Lozère", "Haute-Garone": "Haute-Garonne", "Drome": "Drôme", "Deux-Sévres": "Deux-Sèvres",
              "Côtes d'Or": "Côte-d’Or", "C√¥te d'Or": "Côte-d’Or", "Puy-de-Dome": "Puy-de-Dôme", "Syre": "Syrie",
              "Egypte": "Égypte", "Prov. rhénane": "Province rhénane", "Ile de Lérins": "Île de Lérins"}
INSEE_DEPT = dict(zip("""01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 21 22 23 24 25 26 27 28 29 2A 2B 30
31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67 68 69
70 71 72 73 74 75 76 77 78 79 80 81 82 83 84 85 86 87 88 89 90 91 92 93 94 95""".split(), """Ain Aisne Allier
Alpes-de-Haute-Provence Hautes-Alpes Alpes-Maritimes Ardèche Ardennes Ariège Aube Aude Aveyron Bouches-du-Rhône
Calvados Cantal Charente Charente-Maritime Cher Corrèze Côte-d’Or Côtes-d’Armor Creuse Dordogne Doubs Drôme Eure
Eure-et-Loir Finistère Corse-du-Sud Haute-Corse Gard Haute-Garonne Gers Gironde Hérault Ille-et-Vilaine Indre
Indre-et-Loire Isère Jura Landes Loir-et-Cher Loire Haute-Loire Loire-Atlantique Loiret Lot Lot-et-Garonne Lozère
Maine-et-Loire Manche Marne Haute-Marne Mayenne Meurthe-et-Moselle Meuse Morbihan Moselle Nièvre Nord Oise Orne
Pas-de-Calais Puy-de-Dôme Pyrénées-Atlantiques Hautes-Pyrénées Pyrénées-Orientales Bas-Rhin Haut-Rhin Rhône
Haute-Saône Saône-et-Loire Sarthe Savoie Haute-Savoie Paris Seine-Maritime Seine-et-Marne Yvelines Deux-Sèvres Somme
Tarn Tarn-et-Garonne Var Vaucluse Vendée Vienne Haute-Vienne Vosges Yonne Territoire-de-Belfort Essonne Hauts-de-Seine
Seine-Saint-Denis Val-de-Marne Val-d’Oise""".split()))


def clean_dept(d):
    """'Seine inférieure', 'w:Haute-Loire', 'Puy-de-dôme' → the one spelling; others (countries) as they are."""
    if not d: return None
    d = re.sub(r"^w:|\s*\(département\)?$|\s*\($", "", d.strip()).replace("'", "’")
    d = DEPT_TYPOS.get(d.replace("’", "'"), DEPT_TYPOS.get(d, d))
    k = re.sub(r"[^a-z]+", "-", fold(d))
    return next((x for x in DEPTS if re.sub(r"[^a-z]+", "-", fold(x)) == k), d)


# Given names: "Guillaume d’Orange", "Raymond de Saint-Gilles", "Pierre de Montereau" are persons, not places.
FIRST_NAMES = set("""Pierre Jean Jehan Guillaume Raymond Raimond Hugues Hugue Eudes Robert Raoul Simon Thibaut Thibault
Gautier Gauthier Geoffroy Foulques Foulque Enguerrand Philippe Louis Charles Henri Jacques François Étienne Bernard Gui
Guy Renaud Hervé Gilles Nicolas Thomas Mathieu Martin Michel Gérard Girard Hubert Odon Aimery Alix Jeanne Marie
Marguerite Blanche Isabelle Isabeau Agnès Anne Catherine Bureau Colin Clément Huon Baudouin Bohémond Tancrède Godefroy
Arnaud Amaury Bertrand Olivier Roland Ogier Galeran Suger Maurice Fulbert Lanfranc Anselme Villard Évrard Regnault
Alphonse Boniface Urbain Grégoire Gaston Jourdain Amédée Adam Josselin Mathilde Yolande Béatrix Gaucher Aubry Milon
Anseau Érard Dreux Pons Bérenger Gaucelme Roger Richard Édouard Jean-Baptiste Antoine Claude Jules Georges Victor Hector
Gaspard Imbert Lambert Ermengarde Héloïse Abeilard Abélard Rodolphe Othon Frédéric Conrad Sigismond Ferry Gérald Garnier""".split())


def main(dict_path, index_path, aliases_path, wikidata_path, out_path):
    d = json.load(open(dict_path)); arts = d["articles"] if isinstance(d, dict) else d
    # the figure numbers as the app shows them (engraved, or set by hand), so that captions match
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build_db import renumber
    renumber(arts, os.path.join(os.path.dirname(__file__), "extras.tsv"))
    index = json.load(open(index_path))
    wd = json.load(open(wikidata_path)) if wikidata_path != "-" and os.path.exists(wikidata_path) else {}
    extra_path = wikidata_path.replace(".json", "-extra.json")  # the towns found in the text, looked up later
    if wd and os.path.exists(extra_path):
        extra = json.load(open(extra_path))
        wd.setdefault("places", {}).update(extra.get("places") or {})
        seen = {c["qid"] for c in wd.get("cathedrals", [])}
        wd["cathedrals"] = wd.get("cathedrals", []) + [c for c in extra.get("cathedrals") or [] if c["qid"] not in seen]
    texts = load_text(arts)
    corpus = "\n".join(t for *_, t in texts)
    lower_words = collections.Counter(re.findall(r"(?<![\w’-])[a-zà-ÿ][\w-]*", corpus))

    # ---- places --------------------------------------------------------------------------------
    # One place per normalised key (no accents, no leading article, punctuation as hyphens); every
    # spelling met (index, aliases, text) is kept as a name to look for.
    places, by_key = [], {}

    def place_for(name, key=None, **extra):
        k = key or norm_key(name)
        if k in by_key:
            pl = places[by_key[k]]
            if name not in pl["names"]: pl["names"].append(name)
            for f, v in extra.items():
                if pl.get(f) is None and v is not None: pl[f] = v
            return pl
        pl = {"id": len(places), "name": name, "names": [name], "dept": None, "wiki": None, "qid": None,
              "lat": None, "lon": None}
        pl.update({f: v for f, v in extra.items() if v is not None})
        by_key[k] = pl["id"]; places.append(pl)
        return pl

    wdp = wd.get("places") or {}
    # The articles the index cites for each place: a name that is also a word, a saint or another town
    # counts only there, unless the index cites that place in several articles (see `ambiguous` below).
    title_aid = {}
    for aid, a in enumerate(arts):
        title_aid.setdefault(fold(a["title"]), aid)

    def ref_aid(title):
        t = re.sub(r"^.*Tome \d+ ", "", title or "").split(" -- ")[0].replace("_", " ")
        return title_aid.get(fold(t))
    idx_arts = collections.defaultdict(set)
    # Two communes of one name (Clermont in the Oise and in the Puy-de-Dôme, Saint-Gilles in the Aube and
    # in the Gard) stay two places; the bare name goes to the one the index cites most.
    depts_of = collections.defaultdict(set)
    for p in index:
        depts_of[norm_key(display_name(p["name"]))].add(clean_dept(p.get("dept")))
    homonyms = collections.defaultdict(list)
    for p in index:
        if p["name"] in REGIONS:  # "Champagne": he means the region, not the village of that name
            continue
        name, dept = display_name(p["name"]), clean_dept(p.get("dept"))
        k = norm_key(name)
        w = wdp.get((p.get("wiki") or "").removeprefix("fr:")) or wdp.get("name:" + p["name"]) or {}
        two = len(depts_of[k]) > 1
        pl = place_for(name, key=(k + "|" + norm_key(dept or "")) if two else None, dept=dept, wiki=p.get("wiki"),
                       qid=w.get("qid"), lat=w.get("lat"), lon=w.get("lon"), insee=w.get("insee"), source="index")
        p["pid"] = pl["id"]
        idx_arts[pl["id"]] |= {x for x in (ref_aid(r["article"]) for mo in p["monuments"] for r in mo["refs"]) if x is not None}
        if two and pl["id"] not in homonyms[k]: homonyms[k].append(pl["id"])
    weight = lambda pid: len(idx_arts.get(pid, ()))
    for k, ids in homonyms.items():  # the bare key → the one the index cites most
        by_key[k] = max(ids, key=weight)

    aliases = {}  # alias → (place id, building name or None, building kind)
    for line in open(aliases_path):
        line = line.rstrip("\n")
        if not line or line.startswith("#"): continue
        alias, place, building, kind = (line.split("\t") + ["", "", ""])[:4]
        pl = place_for(place, source="aliases")
        if building == "-":  # the place, not a building: « le concile de Latran »
            aliases[alias] = (pl["id"], None, None)
        elif not building:
            if alias not in pl["names"]: pl["names"].append(alias)
        else:
            aliases[alias] = (pl["id"], building, kind or None)

    def short_forms():
        """Semur for Semur-en-Auxois, when no other place shares the short form."""
        heads = collections.defaultdict(set)
        for pl in places:
            for nm in pl["names"]:
                m = re.match(r"^([A-ZÉÈÂ][\w’'-]*?)[- ](?:sur|en|lès|les|le|la|de|du|d’|aux|sous)[- ]", nm)
                if m and len(m.group(1)) >= 3 and not re.match(DEDIC, m.group(1)):  # not "Saint-Nicolas"
                    heads[m.group(1)].add(pl["id"])
        return {h: next(iter(ids)) for h, ids in heads.items() if len(ids) == 1}

    # Towns the index lacks (Le Mans…): any capitalised name right after "cathédrale du", "abbaye de"…
    kinds_disc = r"(?:cathédrales?|églises?|abbayes?|abbatiales?|collégiales?|prieurés?|châteaux?|château|donjons?|cité|villes?|enceintes?)"
    disc_re = re.compile(r"\b(?:" + kinds_disc + r"(?:\s+" + QUALIF + r")*|" + DEDIC + r")\s+"
                         r"(de\s+la\s+|de\s+l’|des\s+|du\s+|de\s+|d’)"
                         r"((?:[A-ZÉÈÂÎ][\w’'-]+)(?:\s(?:sur|en|lès|sous)\s[A-ZÉÈÂ][\w’'-]+)?)")
    # Persons are named after a title elsewhere ("le roi Dagobert", "l’évêque Fulbert"): not towns.
    persons = set(re.findall(r"\b(?:roi|reine|saint|sainte|évêque|abbé|comte|comtesse|duc|duchesse|sire|seigneur|"
                             r"pape|empereur|moine|maître|frère|messire|dom)\s+([A-ZÉÈ][\w’'-]+)", corpus))
    known_short = short_forms()
    disc = collections.Counter()
    for *_, t in texts:
        for m in disc_re.finditer(t):
            prep, name = m.group(1).strip(), m.group(2)
            art = ARTICLE.get(re.sub(r"\s+", " ", prep))
            full = (art + ("" if art.endswith("’") else " ") + name) if art else name
            if (name in NOT_TOWNS or full in NOT_TOWNS or re.match(DEDIC, name) or re.search(r"\d", name)
                    or re.fullmatch(r"[IVXLM]+e?s?|[A-Z]{1,3}", name) or lower_words[name.lower()] >= 3
                    or name in persons or len(name) < 4):
                continue
            disc[full] += 1
    spelled = {nm for pl in places for nm in pl["names"]} | set(aliases)
    spelled |= {v for nm in list(spelled) for v in variants(nm)}
    for n, c in sorted(disc.items()):
        if variants(n) & spelled or any(n == nm.split(" ")[-1] or n == nm.split("-")[-1] for nm in spelled if len(n) > 4):
            continue  # "Esserent" is Saint-Leu-d’Esserent, "Latran" is Saint-Jean-de-Latran
        k = norm_key(n)
        if k in by_key:
            place_for(n)  # another spelling of a known place
        elif n.split(" ")[-1] in known_short or norm_key(n.split(" ")[0]) in by_key:
            pid = known_short.get(n.split(" ")[-1]) or by_key.get(norm_key(n.split(" ")[0]))
            if n not in places[pid]["names"]: places[pid]["names"].append(n)
        elif c >= 2:
            place_for(n, source="text", discovered=c)

    # Names to look for: every spelling, without its article (it goes with the preposition: "du Mans").
    look = collections.defaultdict(set)
    for pl in places:
        for nm in pl["names"]:
            for v in variants(nm):
                look[v].add(pl["id"])
    for h, pid in short_forms().items():
        if h not in look: look[h].add(pid)
    # A name two places share stays unmatched, unless both are communes of the index (Clermont).
    look = {k: v for k, v in look.items() if len(v) == 1 or all(places[i].get("source") == "index" for i in v)}
    # Names that are also ordinary words (Tours, Sens, Eu…) need a preposition or a building word before them.
    risky = {n for n in look if lower_words[n.lower()] >= 3 or len(n) <= 3} | RISKY
    # Ambiguous names: shared by two communes, ordinary words, or a saint's name alone (Saint-Victor is a
    # village of the Seine-Inférieure, and the Paris abbey he names far more often). They count in the
    # articles the index cites for that place, and elsewhere only for a place the index cites in at least
    # three articles, three times more than its namesake (Saint-Denis, Clermont in the Puy-de-Dôme, Tours).
    def resolve(n, aid):
        cands = look[n]
        ambiguous = len(cands) > 1 or n in risky or re.fullmatch(DEDIC, n)
        if not ambiguous or not any(places[i].get("source") == "index" for i in cands):
            return next(iter(cands))
        cited = [i for i in cands if aid in idx_arts.get(i, ())]
        if cited:
            return max(cited, key=weight)
        top = max(cands, key=weight)
        second = max((weight(i) for i in cands if i != top), default=0)
        return top if weight(top) >= 3 and weight(top) >= 3 * second else None
    names = sorted(look, key=len, reverse=True)
    name_re = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in names) + r")(?![^\W\d_]|-)")
    alias_re = re.compile(r"(?<![\w-])(" + "|".join(re.escape(a) for a in sorted(aliases, key=len, reverse=True)) + r")(?![^\W\d_]|-)")

    kind_words = "|".join(sorted((re.escape(k) for k in KINDS), key=len, reverse=True))
    # "la cathédrale de", "les églises abbatiales de", "l’église Saint-Étienne de", "Notre-Dame de"
    before_re = re.compile(
        r"(?:(?P<kind>" + kind_words + r")(?:\s+" + QUALIF + r")*\s+(?:(?P<ded1>" + DEDIC + r")\s+)?|(?P<ded2>" + DEDIC + r")\s+)"
        + PREP + r"$")
    list_re = re.compile(r"(?:\s*\([^)]{0,20}\))?\s*(?:,\s*(?:et\s+|ou\s+)?|\s+et\s+|\s+ou\s+)" + PREP + r"$")
    plain_prep_re = re.compile(r"(?i:(?:\b(?:de|du|des|à|au|aux|en|près|vers|par|pour|sur|et)\s+(?:la\s+|le\s+|l’)?|d’|l’|,\s*))$")
    street_re = re.compile(r"(?i:\b(?:rue|quai|place|faubourg|porte|pont|boulevard)\s+(?:de\s+|du\s+|des\s+|d’)?)$")
    person_re = re.compile(r"\b([A-ZÉÈ][\w-]+)\s+(?:de\s+la\s+|de\s+l’|de\s+|d’|du\s+)$")
    skipped, skipped_ex = collections.Counter(), []
    fig_after_re = re.compile(r"^\s*(?:\((?:fig\.\s*)?(\d+(?:\s*bis|\s*ter)?)[’″′]*\)|,?\s*fig\.\s*(\d+))")

    buildings, bkey = [], {}

    def building(pid, kind, ded, label=None):
        if label:  # a building named by an alias: Sainte-Chapelle, Château du Louvre
            key = (pid, label, "")
            if key not in bkey:
                bkey[key] = len(buildings)
                buildings.append({"id": len(buildings), "place": pid, "name": label, "kind": kind or "église", "dedication": None})
            return bkey[key]
        if not kind and not ded:
            return None
        kind = KINDS.get(kind, kind) if kind else ("église" if ded else None)
        if kind in ("ville", "cité") and not ded:
            return None  # "la ville de Laon" is the place itself
        key = (pid, ded or "", "" if ded else kind)
        if key not in bkey:
            bkey[key] = len(buildings)
            name = (kind[:1].upper() + kind[1:] + " " + ded) if ded else kind[:1].upper() + kind[1:]
            if ded and kind == "église": name = "Église " + ded
            buildings.append({"id": len(buildings), "place": pid, "name": name, "kind": kind, "dedication": ded})
        return bkey[key]

    not_building_re = re.compile(r"\b(?:pont|chanoines?|chapitres?|cartulaires?|archidiacres?|doyens?|titres|recherches"
                                 r"|historiques?|fief|censive|seigneurie|terres?|biens)\b[^.;:()]*$", re.I)
    mentions = []
    import mention_text
    eglise = next((i for i, a in enumerate(arts) if a.get("title") == "Église"), None)
    for aid, where, idx, t in texts:
        # the church catalogue of Église: "Arrond. d’Argentan." names the district, not the town
        head = mention_text._head(arts[aid]["blocks"][idx].get("s", [])) if aid == eglise and where == "b" else None
        district_end = head[2] if head and head[1] else 0
        found = []  # (start, end, place, building)
        for m in alias_re.finditer(t):
            pid, bname, bkind = aliases[m.group(1)]
            bid = building(pid, bkind, None, label=bname) if bname else None
            found.append((m.start(), m.end(), pid, bid))
        last_kind, last_end = None, -1
        for m in name_re.finditer(t):
            if any(s <= m.start() < e for s, e, *_ in found):
                continue
            n = m.group(1); pid = resolve(n, aid)
            if pid is None:
                skipped["ambiguous"] += 1; continue
            head = t[max(0, m.start() - 90):m.start()]
            if street_re.search(head) and n not in ("Paris",):  # rue Saint-Denis, porte Saint-Antoine
                continue
            pm = person_re.search(head)
            if pm and (pm.group(1) in FIRST_NAMES or pm.group(1) in persons and lower_words[pm.group(1).lower()] < 3
                       and pm.group(1) not in ("Vierge", "Trinité", "Croix", "Chapelle", "Église", "Madeleine")):
                skipped["person"] += 1; skipped_ex.append(pm.group(0) + n); continue
            b = before_re.search(head)
            kind = ded = None
            if b:
                kind, ded = b.group("kind"), b.group("ded1") or b.group("ded2")
                kind = kind.lower() if kind else None
            elif last_kind and list_re.search(t[last_end:m.start()]) and m.start() - last_end < 60:
                kind = last_kind  # "des cathédrales de Paris, de Reims, d’Amiens…"
            if n in risky and not b and not plain_prep_re.search(head) and not (kind and kind == last_kind):
                continue
            if b and ded and not kind:
                # "Notre-Dame de Paris" is a building; "Saint-Denis" alone is a place
                pass
            # "chanoine de l’église Notre-Dame de Paris", "le cartulaire de Notre-Dame", "le pont Notre-Dame": the
            # chapter, its archives, a bridge, not the building.
            if (ded or kind) and not_building_re.search(head[-70:]):
                kind = ded = None
            bid = building(pid, kind, ded)
            if kind: last_kind = kind
            last_end = m.end()
            figs = [x for x in fig_after_re.match(t[m.end():m.end() + 25]).groups() if x] if fig_after_re.match(t[m.end():m.end() + 25]) else []
            # where the building's name starts ("Saint-Eustache de Paris", "cathédrale de Reims"): the highlight
            frm = max(0, m.start() - 90) + b.start() if b and bid is not None else None
            found.append((m.start(), m.end(), pid, bid, figs, frm))
        for f in found:
            s, e, pid, bid = f[:4]
            if s < district_end and bid is None: continue
            mt = {"article": aid, "where": where, "index": idx, "start": s, "end": e, "place": pid,
                  "building": bid, "figs": f[4] if len(f) > 4 else []}
            if len(f) > 5 and f[5] is not None: mt["from"] = f[5]
            mentions.append(mt)

    # ---- churches named without their town -------------------------------------------------------
    # "à Saint-Urbain", "à Saint-Front": when he names that church with its town elsewhere, and only one
    # town has a church of that name, the bare name is a mention of it too. (A hyphenated, capitalised
    # Saint-X is his way of naming a church or a place; "saint Urbain" is the person.)
    by_ded = collections.defaultdict(set)
    count_b = collections.Counter(m["building"] for m in mentions if m["building"] is not None)
    for b in buildings:
        if b["dedication"] and count_b[b["id"]] >= 2:
            by_ded[b["dedication"]].add(b["id"])
    place_names = {nm for pl in places for nm in pl["names"]} | set(look)
    # Towns each dedication goes with anywhere in the text, known places or not ("Sainte-Madeleine de
    # Châteaudun", "Sainte-Croix de Zam"): a dedication seen with two towns is too common to guess.
    towns_of = collections.defaultdict(collections.Counter)
    for m in re.finditer("(" + DEDIC + r")\s+" + PREP + r"([A-ZÉÈÂÎ][^\W\d_]*(?:[’'-][^\W\d_]+)*)", corpus):
        towns_of[m.group(1)][m.group(2)] += 1

    def dominant(d, b):  # the building's town accounts for 85 % of the dedication's uses with a town
        c = towns_of[d]; total = sum(c.values())
        names = {v for nm in places[buildings[b]["place"]]["names"] for v in variants(nm)}
        return total == 0 or sum(n for t, n in c.items() if t in names) >= 0.85 * total
    unique = {d: next(iter(ids)) for d, ids in by_ded.items()
              if len(ids) == 1 and d not in place_names and dominant(d, next(iter(ids)))}
    if unique:
        ded_re = re.compile(r"(?<![\w-])(" + "|".join(re.escape(d) for d in sorted(unique, key=len, reverse=True)) + r")(?![^\W\d_]|-)")
        spans = collections.defaultdict(list)
        for m in mentions: spans[(m["article"], m["where"], m["index"])].append((m["start"], m["end"]))
        added = skipped_bare = skipped_other = 0
        # "l’autel Saint-Eustache", "les autels de Saint-Firmin, de la Vierge, de Saint-Eustache" (but "le maître-autel de
        # Saint-Urbain" is the church's), "les quartiers de Saint-Honoré et de Saint-Eustache"
        nxt = r"(?:[^.;:()]{0,50}?(?:,\s*|\s+et\s+)(?:et\s+)?(?:de\s+|d’))?\s*$"
        not_church_before = re.compile(r"(?:\bautels?\s+|\bautels\s+(?:de|d’)|\b(?:reliques?|châsses?|quartiers?|rues?|faubourgs?"
                                       r"|paroisses?)\s+(?:de\s+la|de\s+l’|du|des|de|d’)?)" + nxt)
        before_person = re.compile(r"(?:\b(?:" + "|".join(sorted(FIRST_NAMES)) + r")\s+de\s+|\bpar\s+(?:le\s+même\s+)?)$")
        for aid, where, idx, t in texts:
            taken = spans[(aid, where, idx)]
            for m in ded_re.finditer(t):
                # already counted when the town follows ("Saint-Urbain de Troyes")
                if any(m.start() <= s0 <= m.end() + 8 for s0, _ in taken) or any(s0 <= m.start() < e0 for s0, e0 in taken):
                    continue
                # a person: "Jean de Saint-Romain", "sculpté par Saint-Romain", "par le même Saint-Romain"
                if before_person.search(t, 0, m.start()):
                    skipped_bare += 1; continue
                # not the church: an altar or relics of that saint, a district or street named after it ("l’autel
                # Saint-Eustache" of Saint-Denis, "les quartiers de Saint-Honoré et de Saint-Eustache")
                if not_church_before.search(t, max(0, m.start() - 80), m.start()):
                    skipped_other += 1; continue
                b = buildings[unique[m.group(1)]]
                mentions.append({"article": aid, "where": where, "index": idx, "start": m.start(), "end": m.end(),
                                 "place": b["place"], "building": b["id"], "figs": []})
                added += 1
        print(f"{added} mentions of churches named without their town ({skipped_bare} persons, {skipped_other} altars, districts or streets left out)")
    print("skipped:", dict(skipped), "e.g.", "; ".join(sorted(set(skipped_ex))))

    # Coordinates for the places that came from the aliases or the text, looked up by name.
    for pl in places:
        if pl.get("qid"): continue
        for nm in pl["names"]:
            w = wdp.get("name:" + nm)
            if w and w.get("lat") is not None:
                pl.update(qid=w.get("qid"), lat=w.get("lat"), lon=w.get("lon"), insee=w.get("insee")); break
    # By hand (pipeline/place_coords.tsv), for those Wikidata didn't find
    for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "place_coords.tsv"), encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        name, dept, lat, lon = line.rstrip("\n").split("\t")
        hit = [pl for pl in places if pl["name"] == name and (not dept or pl.get("dept") == dept)]
        if len(hit) != 1: sys.exit(f"place_coords.tsv: {name!r} is {len(hit)} places")
        hit[0].update(lat=float(lat), lon=float(lon), coords="hand")   # also over a wrong page's
    # The département of the places the index lacks (Dijon, Le Mans…), from their INSEE code.
    for pl in places:
        if not pl.get("dept") and pl.get("insee"):
            pl["dept"] = INSEE_DEPT.get(pl["insee"][:2])

    # A French département but coordinates outside metropolitan France: a name looked up on the wrong
    # page (Saint-Gabriel, Bouches-du-Rhône, came back in Quebec). No coordinates rather than wrong ones.
    # French départements: those of the index's places that Wikidata gives an INSEE code.
    french_depts = {p.get("dept") for p in index
                    if (wdp.get((p.get("wiki") or "").removeprefix("fr:")) or {}).get("insee")} - {None}
    dropped = []
    for pl in places:
        if pl.get("lat") is None or not pl.get("dept"): continue
        if pl["dept"] in french_depts and not (41.0 <= pl["lat"] <= 51.6 and -5.6 <= pl["lon"] <= 9.9):
            dropped.append(pl["name"]); pl.update(lat=None, lon=None, qid=None)
    if dropped: print("coordinates outside France dropped:", ", ".join(dropped))

    # ---- cathedrals (Wikidata) ---------------------------------------------------------------------
    # "la cathédrale de Paris" and "Notre-Dame de Paris" are one building: the town's cathedral, whose
    # dedication Wikidata gives in its French name ("cathédrale Notre-Dame de Paris").
    merged = 0
    if wd.get("cathedrals"):
        # The town is read from the name ("cathédrale Notre-Dame de Paris": Wikidata places that one in
        # an arrondissement) and from Wikidata's location.
        cath_ded = collections.defaultdict(set)
        by_qid = {pl["qid"]: pl["id"] for pl in places if pl.get("qid")}
        for c in wd["cathedrals"]:
            label = (c.get("label_fr") or "").replace("'", "’")
            if re.search(r"(?i)primitive|ancienne|^ancien", label): continue
            m = re.match(r"(?i)(?:co-?)?cathédrale\s+(" + DEDIC + r")(?:\s+" + PREP + r"(.+))?$", label)
            if not m: continue
            towns = set()
            if m.group(2) and norm_key(m.group(2)) in by_key: towns.add(by_key[norm_key(m.group(2))])
            for q in (c.get("p131") or [c.get("commune_qid")]):
                if q in by_qid: towns.add(by_qid[q])
            for t in towns: cath_ded[t].add(m.group(1))
        for pl in places:
            deds = cath_ded.get(pl["id"]) or set()
            # Two cathedrals in town (Carcassonne: Saint-Nazaire, then Saint-Michel): the one he names most.
            deds = sorted(deds, key=lambda d: -count_b.get(bkey.get((pl["id"], d, ""), -1), 0))
            # His cathedral, when it isn't today's: "l’ancienne cathédrale de Carcassonne (Saint-Nazaire)".
            if pl["name"] in HIS_CATHEDRAL: deds = [HIS_CATHEDRAL[pl["name"]]]
            if not deds: continue
            d = deds[0]
            # Merge only when he names that dedication in that town; rename only when the town has one
            # cathedral (Carcassonne's today is Saint-Michel, his "ancienne cathédrale" is Saint-Nazaire).
            if (pl["id"], d, "") not in bkey and len(deds) > 1: continue
            kc, kd = (pl["id"], "", "cathédrale"), (pl["id"], d, "")
            if kc not in bkey and kd not in bkey: continue
            keep = bkey.get(kc, bkey.get(kd))
            buildings[keep].update(name="Cathédrale " + d, kind="cathédrale", dedication=d)
            other = bkey.get(kd) if keep == bkey.get(kc) else None
            if other is not None and other != keep:
                for m in mentions:
                    if m["building"] == other: m["building"] = keep
                buildings[other]["merged_into"] = keep
                merged += 1
            bkey[kc] = bkey[kd] = keep
        print(f"{merged} cathedrals merged with their dedication")

    # Hand-checked buildings (pipeline/building_names.tsv): "l’église de Vézelay" is the Madeleine. A row whose building
    # only drawings make ("Église Saint-Benigne", from a file name) waits until the drawings are placed.
    def building_names(rows, last):
        left = []
        for pname, old, new, to, kind in rows:
            def place_id(spec):  # "Name" or "Name|Département"
                name, _, dept = spec.partition("|")
                ids = [pl["id"] for pl in places if pl["name"] == name and (not dept or pl.get("dept") == dept)]
                if len(ids) != 1: sys.exit(f"building_names.tsv: {spec!r} is {len(ids)} places")
                return ids[0]
            pid = place_id(pname)
            olds = [b for b in buildings if b["place"] == pid and b["name"] == old and "merged_into" not in b]
            if not olds and not last: left.append((pname, old, new, to, kind)); continue
            if len(olds) != 1: sys.exit(f"building_names.tsv: {old!r} in {pname!r} is {len(olds)} buildings")
            target = place_id(to) if to else pid  # a fourth column: the building is in another town
            into = [b for b in buildings if b["place"] == target and b["name"] == new and "merged_into" not in b
                    and b is not olds[0]]  # the same name: a change of kind only (Bastille)
            if into:
                for m in mentions + figures:
                    if m["building"] == olds[0]["id"]: m["building"] = into[0]["id"]; m["place"] = target
                olds[0]["merged_into"] = into[0]["id"]
            else:
                olds[0]["name"] = new
                # the kind goes with the new name: "Cathédrale Saint-Denis" renamed "Église abbatiale" is a church
                w = new.split()[0].lower()
                if w in KINDS: olds[0]["kind"] = KINDS[w]
                if kind: olds[0]["kind"] = kind  # a fifth column: the kind, when the name doesn't say it (Bastille)
                if target != pid:
                    olds[0]["place"] = target
                    for m in mentions + figures:
                        if m["building"] == olds[0]["id"]: m["place"] = target
        return left
    rows = []
    for line in open(os.path.join(os.path.dirname(__file__), "building_names.tsv"), encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        pname, old, new, *rest = line.rstrip("\n").split("\t") + ["", ""]
        rows.append((pname, old, new, rest[0] or None, rest[1] or None))
    figures = []
    rows_left = building_names(rows, last=False)

    # ---- drawings ------------------------------------------------------------------------------
    # File names end with the town ("Coupe.tour.Charlemagne.Pierrefonds.png"): the rightmost full name wins,
    # the building word nearest before it gives the kind, a Saint-X/Notre-Dame just before it the dedication.
    fold_names = {}  # "saint.denis" → the name looked for in the text ("Saint-Denis")
    for v in look:
        fold_names.setdefault(re.sub(r"[^a-z0-9]+", ".", fold(v)).strip("."), v)
    file_kind = {"cathedrale": "cathédrale", "eglise": "église", "abbaye": "abbaye", "chateau": "château",
                 "chapelle": "chapelle", "cloitre": "cloître", "maison": "maison", "hotel": "hôtel",
                 "palais": "palais", "donjon": "donjon", "prieure": "prieuré", "collegiale": "collégiale"}
    ded_file = re.compile(r"(?:^|\.)((?:notre\.dame)|(?:saint|sainte)\.[a-z]+(?:\.(?:des|de|du|la|le|les|en|sur|aux|d)\.[a-z]+)*)$")
    for aid, a in enumerate(arts):
        mentioned_figs = {}
        for mt in mentions:
            if mt["article"] == aid:
                for fn in mt["figs"]:
                    mentioned_figs.setdefault(re.sub(r"\s+", "", fn), (mt["place"], mt["building"]))
        for b in a["blocks"]:
            if b.get("t") != "fig":
                continue
            file = b["f"]
            stem = re.sub(r"(?i)\.(png|jpe?g|gif|svg|tiff?)$", "", file).replace(" ", ".").replace("_", ".")
            orig = [t for t in stem.split(".") if t and not t.isdigit()]
            toks = [fold(t) for t in orig]
            hit = None
            for i in range(len(toks)):
                for j in range(len(toks), i, -1):
                    cand = ".".join(toks[i:j])
                    if cand in fold_names and (hit is None or j > hit[2] or (j == hit[2] and j - i > hit[2] - hit[1])):
                        hit = (fold_names[cand], i, j)
            if hit:
                # A word or a saint's name ("Tour.romaine", "Pont.levis", "Plan.abbaye.Saint.Germain.des.Pres")
                # is the town only when written with a capital, after the subject, and (a saint) last.
                v, i, j = hit
                ambiguous = len(look[v]) > 1 or v in risky or re.fullmatch(DEDIC, v)
                if ambiguous and (i == 0 or not orig[i][:1].isupper() or (re.fullmatch(DEDIC, v) and j < len(toks))):
                    hit = None
                else:
                    pid = resolve(v, aid)
                    hit = (pid, i, j) if pid is not None else None
            if hit:
                pid, i, j = hit
                kind = next((file_kind[t] for t in reversed(toks[:i]) if t in file_kind), None)
                ded = None
                # "Arc.boutant.Notre.Dame.de.Paris": the dedication ends before "de".
                m = ded_file.search(re.sub(r"(?:\.(?:de|d|du|des))+$", "", ".".join(toks[:i])))
                if m:
                    ded = "-".join(w if w in ("des", "de", "du", "la", "le", "les", "en", "sur", "aux", "d") else w.capitalize()
                                   for w in m.group(1).split("."))
                    ded = ded.replace("Notre-Dame", "Notre-Dame")
                    if kind in (None, "chapelle") and "sainte.chapelle" in m.group(1): kind = "chapelle"
                if ded:  # file names have no accents: "Saint.Etienne" is the town's Saint-Étienne when it has one
                    same = [x for x in buildings if x["place"] == pid and x["dedication"] and "merged_into" not in x
                            and fold(x["dedication"]) == fold(ded)]
                    if len(same) == 1 and same[0]["dedication"] != ded:
                        ded, kind = same[0]["dedication"], same[0]["kind"]
                figures.append({"article": aid, "file": file, "n": b.get("n"), "place": pid,
                                "building": building(pid, kind, ded), "how": "file"})
            elif b.get("n") and b["n"] in mentioned_figs:
                pid, bid = mentioned_figs[b["n"]]
                figures.append({"article": aid, "file": file, "n": b.get("n"), "place": pid, "building": bid, "how": "text"})

    # The Wikisource index also links drawings to places ("m:Image:Beffroi.cathedrale.Chartres.png"):
    # those the file name didn't place are added.
    placed = {f["file"] for f in figures}
    where_fig = {}
    for aid, a in enumerate(arts):
        for b in a["blocks"]:
            if b.get("t") == "fig": where_fig.setdefault(b["f"], (aid, b.get("n")))
    for p in index:
        if "pid" not in p: continue
        for mo in p["monuments"]:
            for r in mo["refs"]:
                for file in r.get("files", []):
                    file = file[:1].upper() + file[1:]
                    if file in placed or file not in where_fig: continue
                    aid, n = where_fig[file]
                    figures.append({"article": aid, "file": file, "n": n, "place": p["pid"], "building": None, "how": "index"})
                    placed.add(file)
    building_names(rows_left, last=True)  # the rows whose building only drawings make
    for f in figures:
        while f["building"] is not None and "merged_into" in buildings[f["building"]]:
            f["building"] = buildings[f["building"]]["merged_into"]

    # Hand-checked corrections (pipeline/figure_places.tsv): drawings his sentence places, that the file
    # name doesn't, or places elsewhere.
    by_file = {f["file"]: f for f in figures}
    where_fig = {}
    for aid, a in enumerate(arts):
        for b in a["blocks"]:
            if b.get("t") == "fig": where_fig.setdefault(b["f"], (aid, b.get("n")))
    for line in open(os.path.join(os.path.dirname(__file__), "figure_places.tsv"), encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        file, pname, bname, cap_n = (line.rstrip("\n").split("\t") + ["", ""])[:4]
        if file not in where_fig: sys.exit(f"figure_places.tsv: no drawing {file!r}")
        if pname == "-":
            figures.remove(by_file.pop(file)); continue
        name, _, dept = pname.partition("|")
        pids = [i for i, p in enumerate(places) if p["name"] == name and (not dept or p.get("dept") == dept)]
        if len(pids) != 1: sys.exit(f"figure_places.tsv: {pname!r} is {len(pids)} places")
        bid = None
        if bname:
            bids = [b["id"] for b in buildings if b["place"] == pids[0] and b["name"] == bname and "merged_into" not in b]
            if len(bids) != 1: sys.exit(f"figure_places.tsv: {bname!r} in {pname!r} is {len(bids)} buildings")
            bid = bids[0]
        f = by_file.get(file)
        if f is None or f.get("how") == "hand":
            # a second line for a drawing: a plate of two figures made in two places (Bague, figs. 5 and 5 bis)
            aid, n = where_fig[file]
            f = {"article": aid, "file": file, "n": n}
            if file not in by_file: by_file[file] = f
            figures.append(f)
        f.update(place=pids[0], building=bid, how="hand")
        if cap_n: f["cap_n"] = cap_n  # the drawing holds several figures: the caption of this one
    # The centuries the index gives for each place, monument and article ("Cathédrale … XIIe, XIIIe").
    centuries = []
    for p in index:
        if "pid" not in p: continue
        for mo in p["monuments"]:
            for r in mo["refs"]:
                c = (r.get("century") or "").strip()
                if re.fullmatch(r"[IVX]+e(?:, [IVX]+e)*", c):
                    centuries.append({"place": p["pid"], "monument": mo.get("name"), "article": r["article"], "century": c})
    json.dump({"places": places, "buildings": buildings, "mentions": mentions, "figures": figures, "centuries": centuries},
              open(out_path, "w"), ensure_ascii=False)
    used = {m["place"] for m in mentions} | {f["place"] for f in figures}
    print(f"{len(places)} places ({len(used)} mentioned), {len(buildings)} buildings, {len(mentions)} mentions "
          f"({sum(1 for m in mentions if m['building'] is not None)} with a building), {len(figures)} drawings placed")


if __name__ == "__main__":
    main(*sys.argv[1:])
