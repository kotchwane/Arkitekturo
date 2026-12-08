"""Download every figure the Dictionnaire's Wikisource pages reference.
1) imageinfo (URL, size, sha1) through the Commons API, 50 titles per call, cached in figures-info.json
2) the files themselves from upload.wikimedia.org, politely, resumable, honouring Retry-After.
Usage: fetch_figures.py DUMP_JSONL OUT_DIR"""
import json, os, re, sys, time, urllib.request, urllib.parse, urllib.error
UA = "Arkitekturo-data-build/0.1 (https://github.com/kotchwane; open-source offline app, build script)"
dump, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
names = []
for l in open(dump):
    d = json.loads(l)
    if d["title"].startswith("Page:Viollet-le-Duc - Dictionnaire raisonné de l’architecture"):
        refs = re.findall(r"\[\[\s*(?:Fichier|File|Image|Ficheir)\s*:\s*([^\]|]+)", d["text"], re.I)
        refs += re.findall(r"\{\{\s*DrafIm\s*\|\s*([^|}]+)", d["text"], re.I)
        refs += re.findall(r"\{\{\s*img float\s*\|[^}]*?file\s*=\s*([^|}]+)", d["text"], re.I)
        for f in refs:
            f = f.strip().replace("_", " "); f = f[:1].upper() + f[1:]
            if f not in names: names.append(f)

def get(url, data=None):
    for attempt in range(15):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                print("throttled", e.code, "retry-after", e.headers.get("Retry-After"), flush=True)
                time.sleep(max(int(e.headers.get("Retry-After") or 15), 5) + 10 * attempt); continue
            raise
    raise RuntimeError("gave up: " + url)

info_path = os.path.join(out, "figures-info.json")
info = json.load(open(info_path)) if os.path.exists(info_path) else {}
todo = [n for n in names if n not in info]
for i in range(0, len(todo), 50):
    batch = todo[i:i + 50]
    q = {"action": "query", "prop": "imageinfo", "iiprop": "url|size|sha1|mime", "format": "json", "formatversion": "2",
         "titles": "|".join("File:" + n for n in batch)}
    # Commons API answers for files hosted on Commons; local frwikisource files are looked up there afterwards.
    for api in ("https://commons.wikimedia.org/w/api.php", "https://fr.wikisource.org/w/api.php"):
        d = json.loads(get(api, urllib.parse.urlencode(q).encode()))
        norm = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
        for p in d["query"]["pages"]:
            if p.get("imageinfo"):
                name = norm.get(p["title"], p["title"]).split(":", 1)[1]
                info[name] = p["imageinfo"][0]
        if all(n in info for n in batch): break
    json.dump(info, open(info_path, "w"), ensure_ascii=False, indent=0)
    print("info", len(info), "/", len(names), flush=True); time.sleep(2)
missing = [n for n in names if n not in info]
print("no imageinfo for", len(missing), missing[:20], flush=True)
for n, ii in info.items():
    path = os.path.join(out, n.replace(" ", "_"))
    if os.path.exists(path): continue
    data = get(ii["url"]); open(path, "wb").write(data)
    print("got", n, len(data), flush=True); time.sleep(1)
print("done")
