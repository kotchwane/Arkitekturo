#!/usr/bin/env python3
"""Fetch open data (Wikidata, CC0) about the places of the Dictionnaire.

Usage:
    .venv/bin/python -I tools/fetch_wikidata.py build/index-communes.json data/raw/wikidata-places.json

Output (one JSON object):
  places      input wiki title (or "name:<name>") -> {qid, label_fr, lat, lon, insee, country_qid}
  unresolved  titles that no Wikipedia page / Wikidata item could be found for
  cathedrals  items in France that are (or were) cathedrals
  churches    churches, abbeys, chapels and castles located in the French communes of `places`

Every HTTP response is cached under data/raw/wikidata-cache/ (keyed by a hash of the
request), so a rerun replays the cache and does not hit the servers again.
Delete the cache directory to force a fresh download.

Standard library only.
"""

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = ("Arkitekturo-data-build/0.1 (https://github.com/kotchwane; "
              "open-source offline app, build script)")
SPARQL_URL = "https://query.wikidata.org/sparql"
CACHE_DIR = os.path.join("data", "raw", "wikidata-cache")

FRANCE = "Q142"
CATHEDRAL = "Q2977"
FORMER_CATHEDRAL = "Q15077318"   # probed at run time; skipped if it is not a class
CHURCH_CLASSES = {
    "Q16970": "church building",
    "Q160742": "abbey",
    "Q108325": "chapel",
    "Q23413": "castle",
    "Q751876": "château",
}

_last_request = {"sparql": 0.0, "wiki": 0.0}


def log(*args):
    print(*args, file=sys.stderr, flush=True)


# --------------------------------------------------------------------------- HTTP

def _cached_request(kind, url, data=None, pause=1.0, retries=6):
    """GET (data=None) or POST form `data`; returns parsed JSON. Cached on disk."""
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    key = hashlib.sha256((url + "\n" + (body or b"").decode()).encode()).hexdigest()
    path = os.path.join(CACHE_DIR, kind, key[:2], key + ".json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    attempt = 0
    while True:
        wait = _last_request[kind] + pause - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, data=body, headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/sparql-results+json" if kind == "sparql" else "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                raw = resp.read()
            _last_request[kind] = time.monotonic()
            result = json.loads(raw)
            if kind == "wiki" and "error" in result:
                if result["error"].get("code") == "maxlag" and attempt < retries:
                    attempt += 1
                    time.sleep(5 * attempt)
                    continue
                raise RuntimeError("Wikipedia API error: %r" % result["error"])
            break
        except urllib.error.HTTPError as e:
            _last_request[kind] = time.monotonic()
            # 502/504 usually mean the query timed out: retrying helps little.
            limit = retries if e.code in (429, 503) else 2
            if e.code in (429, 500, 502, 503, 504) and attempt < limit:
                attempt += 1
                ra = e.headers.get("Retry-After")
                delay = int(ra) if ra and ra.isdigit() else 10 * attempt
                log("  HTTP %d, retry %d in %ds" % (e.code, attempt, delay))
                time.sleep(delay)
                continue
            raise RuntimeError("HTTP %d for %s: %s" % (
                e.code, url, e.read()[:500].decode("utf-8", "replace")))
        except (urllib.error.URLError, TimeoutError) as e:
            _last_request[kind] = time.monotonic()
            if attempt < retries:
                attempt += 1
                log("  network error %r, retry %d" % (e, attempt))
                time.sleep(10 * attempt)
                continue
            raise

    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
    os.replace(tmp, path)
    return result


def sparql(query):
    res = _cached_request("sparql", SPARQL_URL, {"query": query, "format": "json"}, pause=1.0)
    rows = []
    for b in res["results"]["bindings"]:
        rows.append({k: v["value"] for k, v in b.items()})
    return rows


def wiki_api(lang, params):
    params = dict(params, format="json", formatversion="2", maxlag="5")
    url = "https://%s.wikipedia.org/w/api.php?%s" % (lang, urllib.parse.urlencode(params))
    return _cached_request("wiki", url, pause=0.5)


# --------------------------------------------------------------------------- helpers

def qid(uri):
    return uri.rsplit("/", 1)[-1] if uri else None


def parse_point(wkt):
    # "Point(lon lat)"
    if not wkt or not wkt.startswith("Point("):
        return None, None
    lon, lat = wkt[len("Point("):-1].split()
    return round(float(lat), 6), round(float(lon), 6)


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def values(qids):
    return " ".join("wd:" + q for q in qids)


def add_unique(lst, v):
    if v is not None and v not in lst:
        lst.append(v)


# --------------------------------------------------------------------------- step 1: places

def split_title(raw):
    """'fr:Foo' -> ('fr', 'Foo'); 'en:Bar' -> ('en', 'Bar'); 'Foo' -> ('fr', 'Foo')."""
    if len(raw) > 3 and raw[2] == ":" and raw[:2].isalpha() and raw[:2].islower():
        return raw[:2], raw[3:]
    return "fr", raw


def resolve_titles(lang, titles, disambig):
    """Map each title -> QID (or None) through the Wikipedia sitelink, following redirects.
    Disambiguation pages map to None (their item is not a place) and are listed in `disambig`."""
    out = {}
    for batch in chunks(sorted(set(titles)), 50):
        res = wiki_api(lang, {"action": "query", "titles": "|".join(batch), "redirects": "1",
                              "prop": "pageprops", "ppprop": "wikibase_item|disambiguation"})
        q = res.get("query", {})
        norm = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redir = {r["from"]: r["to"] for r in q.get("redirects", [])}
        pages = {p["title"]: p for p in q.get("pages", [])}
        for t in batch:
            final = norm.get(t, t)
            final = redir.get(final, final)
            p = pages.get(final)
            props = (p or {}).get("pageprops", {})
            out[t] = None if "disambiguation" in props else props.get("wikibase_item")
            if "disambiguation" in props:
                disambig.add((lang, t))
    return out


def fetch_place_items(qids):
    data = {}
    for batch in chunks(sorted(qids), 100):
        rows = sparql("""
SELECT ?item ?label ?coord ?insee ?country WHERE {
  VALUES ?item { %s }
  OPTIONAL { ?item rdfs:label ?label FILTER(LANG(?label) = "fr") }
  OPTIONAL { ?item wdt:P625 ?coord }
  OPTIONAL { ?item wdt:P374 ?insee }
  OPTIONAL { ?item wdt:P17 ?country }
}""" % values(batch))
        for r in rows:
            q = qid(r["item"])
            d = data.setdefault(q, {"label_fr": None, "coords": [], "insee": [], "country": []})
            if r.get("label"):
                d["label_fr"] = r["label"]
            add_unique(d["coords"], r.get("coord"))
            add_unique(d["insee"], r.get("insee"))
            add_unique(d["country"], qid(r.get("country")))
    return data


def build_places(index):
    requests = []          # (key, lang, title)
    for p in index:
        w = p.get("wiki")
        if w:
            lang, title = split_title(w.strip())
            key = title if lang == "fr" else w.strip()
            requests.append((key, lang, title))
        elif p.get("name"):
            requests.append(("name:" + p["name"], "fr", p["name"]))

    by_lang = {}
    for _, lang, title in requests:
        by_lang.setdefault(lang, set()).add(title)
    resolved, disambig = {}, set()
    for lang, titles in sorted(by_lang.items()):
        log("Resolving %d titles on %s.wikipedia" % (len(titles), lang))
        for t, q in resolve_titles(lang, titles, disambig).items():
            resolved[(lang, t)] = q

    qids = {q for q in resolved.values() if q}
    log("Fetching %d place items from Wikidata" % len(qids))
    items = fetch_place_items(qids)

    places, unresolved = {}, []
    for key, lang, title in requests:
        q = resolved.get((lang, title))
        if not q:
            add_unique(unresolved, key + (" (disambiguation page)" if (lang, title) in disambig else ""))
            continue
        d = items.get(q, {})
        if not d.get("coords") and not d.get("country"):
            # e.g. a name lookup that landed on "Pont" (bridge) or a saint: not a place
            add_unique(unresolved, "%s (%s is not a place: no P625, no P17)" % (key, q))
            continue
        lat, lon = parse_point(d["coords"][0]) if d.get("coords") else (None, None)
        country = d.get("country") or []
        country_qid = FRANCE if FRANCE in country else (country[0] if country else None)
        insee = d.get("insee") or []
        places[key] = {
            "qid": q,
            "label_fr": d.get("label_fr"),
            "lat": lat,
            "lon": lon,
            "insee": (sorted(insee)[0] if insee and country_qid == FRANCE else None),
            "country_qid": country_qid,
        }
    return places, unresolved


# --------------------------------------------------------------------------- step 2: cathedrals

def class_exists(q):
    rows = sparql("SELECT ?l WHERE { OPTIONAL { wd:%s rdfs:label ?l FILTER(LANG(?l)='en') } "
                  "FILTER EXISTS { { wd:%s wdt:P279 ?x } UNION { ?y wdt:P31 wd:%s } } }" % (q, q, q))
    return bool(rows), (rows[0].get("l") if rows else None)


def collect(rows, extra=None):
    """Aggregate SPARQL rows (one per combination of multi-valued props) per item."""
    out = {}
    for r in rows:
        q = qid(r["item"])
        d = out.setdefault(q, {"qid": q, "label_fr": None, "_coords": [], "p131": [],
                               "dedication": [], "merimee": [], "types": []})
        if r.get("label"):
            d["label_fr"] = r["label"]
        add_unique(d["_coords"], r.get("coord"))
        add_unique(d["p131"], qid(r.get("admin")))
        add_unique(d["dedication"], r.get("dedLabel") or (qid(r["ded"]) if r.get("ded") else None))
        add_unique(d["merimee"], r.get("merimee"))
        add_unique(d["types"], r.get("typeLabel") or (qid(r["type"]) if r.get("type") else None))
        if extra:
            extra(d, r)
    for d in out.values():
        coords = d.pop("_coords")
        d["lat"], d["lon"] = parse_point(coords[0]) if coords else (None, None)
        d["merimee"].sort()
    return out


ITEM_DETAILS = """
  OPTIONAL { ?item rdfs:label ?label FILTER(LANG(?label) = "fr") }
  OPTIONAL { ?item wdt:P625 ?coord }
  OPTIONAL { ?item wdt:P380 ?merimee }
  OPTIONAL { ?item wdt:P825 ?ded .
             OPTIONAL { ?ded rdfs:label ?dedLabel FILTER(LANG(?dedLabel) = "fr") } }
"""


def build_cathedrals():
    log("Querying cathedrals in France")
    exists, label = class_exists(FORMER_CATHEDRAL)
    log("  %s exists as a class: %s (%s)" % (FORMER_CATHEDRAL, exists, label))
    notes = []
    # Step a: the list of items (cheap), then details in batches.
    rows = sparql("""
SELECT DISTINCT ?item WHERE {
  ?item wdt:P31/wdt:P279* wd:%s ; wdt:P17 wd:%s .
}""" % (CATHEDRAL, FRANCE))
    items = {qid(r["item"]) for r in rows}
    n_main = len(items)
    if exists:
        rows = sparql("SELECT DISTINCT ?item WHERE { ?item wdt:P31 wd:%s ; wdt:P17 wd:%s . }"
                      % (FORMER_CATHEDRAL, FRANCE))
        items |= {qid(r["item"]) for r in rows}
    else:
        notes.append("%s (former cathedral) not found as a class; skipped" % FORMER_CATHEDRAL)
    log("  %d items (%d via P31/P279* %s)" % (len(items), n_main, CATHEDRAL))

    result = {}
    for batch in chunks(sorted(items), 80):
        rows = sparql("""
SELECT ?item ?label ?coord ?merimee ?ded ?dedLabel ?admin WHERE {
  VALUES ?item { %s }
  %s
  OPTIONAL { ?item wdt:P131 ?admin }
}""" % (values(batch), ITEM_DETAILS))
        result.update(collect(rows))
    cathedrals = []
    for q in sorted(result, key=lambda q: int(q[1:])):
        d = result[q]
        cathedrals.append({
            "qid": q,
            "label_fr": d["label_fr"],
            "commune_qid": d["p131"][0] if d["p131"] else None,
            "p131": d["p131"],
            "dedication": d["dedication"][0] if d["dedication"] else None,
            "dedications": d["dedication"],
            "lat": d["lat"],
            "lon": d["lon"],
            "merimee": d["merimee"],
        })
    return cathedrals, notes, exists


# --------------------------------------------------------------------------- step 3: churches

def church_types():
    """All subclasses (P279*) of the wanted classes -> French label (or None)."""
    types = {}
    for cls in sorted(CHURCH_CLASSES):
        rows = sparql("""
SELECT DISTINCT ?t ?label WHERE {
  ?t wdt:P279* wd:%s .
  OPTIONAL { ?t rdfs:label ?label FILTER(LANG(?label) = "fr") }
}""" % cls)
        for r in rows:
            t = qid(r["t"])
            if r.get("label") or t not in types:
                types[t] = r.get("label")
    return types


def build_churches(communes):
    log("Querying churches in %d French communes" % len(communes))
    # The combined query (P131/P131? plus P31/P279* in one go) times out on the
    # endpoint, so: (1) fetch the subclass trees once, (2) list every item located
    # in the communes with its P31 values, (3) keep the items whose P31 is in a tree.
    types = church_types()
    log("  %d church/abbey/chapel/castle classes" % len(types))
    queries = [
        # directly in the commune
        "?item wdt:P131 ?commune .",
        # in a sub-unit of the commune (arrondissement, commune déléguée...)
        "?sub wdt:P131 ?commune . ?item wdt:P131 ?sub .",
    ]
    found = {}   # item -> {"communes": [...], "types": [...]}
    batches = list(chunks(sorted(communes), 40))
    for i, batch in enumerate(batches):
        log("  communes batch %d/%d" % (i + 1, len(batches)))
        for pattern in queries:
            rows = sparql("""
SELECT DISTINCT ?item ?commune ?type WHERE {
  VALUES ?commune { %s }
  %s
  ?item wdt:P31 ?type .
}""" % (values(batch), pattern))
            for r in rows:
                t = qid(r["type"])
                if t not in types:
                    continue
                q = qid(r["item"])
                d = found.setdefault(q, {"communes": [], "types": []})
                add_unique(d["communes"], qid(r["commune"]))
                add_unique(d["types"], types[t] or t)
    log("  %d items; fetching details" % len(found))

    details = {}
    batches = list(chunks(sorted(found), 150))
    for i, batch in enumerate(batches):
        if i % 10 == 0:
            log("  details batch %d/%d" % (i + 1, len(batches)))
        rows = sparql("""
SELECT ?item ?label ?coord ?merimee ?ded ?dedLabel WHERE {
  VALUES ?item { %s }
  %s
}""" % (values(batch), ITEM_DETAILS))
        details.update(collect(rows))

    churches = []
    for q in sorted(found, key=lambda q: int(q[1:])):
        f, d = found[q], details.get(q, {})
        churches.append({
            "qid": q,
            "label_fr": d.get("label_fr"),
            "types": f["types"],
            "commune_qid": f["communes"][0],
            "commune_qids": f["communes"],
            "dedication": d["dedication"][0] if d.get("dedication") else None,
            "dedications": d.get("dedication", []),
            "lat": d.get("lat"),
            "lon": d.get("lon"),
            "merimee": d.get("merimee", []),
        })
    return churches


# --------------------------------------------------------------------------- main

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        index = json.load(f)

    places, unresolved = build_places(index)
    cathedrals, notes, former_class = build_cathedrals()
    french = sorted({p["qid"] for p in places.values() if p["country_qid"] == FRANCE})
    churches = build_churches(french)

    out = {
        "source": "Wikidata (CC0), via query.wikidata.org and fr.wikipedia.org sitelinks",
        "fetched": time.strftime("%Y-%m-%d"),
        "notes": notes,
        "places": places,
        "unresolved": unresolved,
        "cathedrals": cathedrals,
        "churches": churches,
    }
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    tmp = dst + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=False)
    os.replace(tmp, dst)
    log("places %d, unresolved %d, cathedrals %d, churches %d"
        % (len(places), len(unresolved), len(cathedrals), len(churches)))


if __name__ == "__main__":
    main()
