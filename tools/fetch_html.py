"""Download the rendered HTML of every listed Wikisource page (one file per page), politely, resumable."""
import json, os, sys, time, hashlib, urllib.request, urllib.parse, urllib.error
UA = "architecture-app-research/0.1 (open-source prototype)"
API = "https://fr.wikisource.org/w/api.php"
titles = json.load(open(sys.argv[1])); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
for n, t in enumerate(titles):
    name = t.split("/", 1)[1].replace("/", "_")
    path = os.path.join(outdir, name + ".json")
    if os.path.exists(path): continue
    q = {"action":"parse","page":t,"prop":"text|images|revid","format":"json","formatversion":"2","disablelimitreport":"1"}
    for attempt in range(6):
        try:
            req = urllib.request.Request(API+"?"+urllib.parse.urlencode(q), headers={"User-Agent":UA})
            d = json.load(urllib.request.urlopen(req, timeout=60)); break
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(30*(attempt+1)); continue
            raise
    p = d["parse"]
    json.dump({"title":t,"revid":p["revid"],"html":p["text"],"images":p["images"]}, open(path,"w"), ensure_ascii=False)
    print(n, name, len(p["text"]), flush=True)
    time.sleep(1.5)
