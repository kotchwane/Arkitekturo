"""Download the wikitext of every listed Wikisource page into one JSON file."""
import json, sys, time, urllib.request, urllib.parse
UA = "architecture-app-research/0.1 (open-source prototype)"
API = "https://fr.wikisource.org/w/api.php"
titles = json.load(open(sys.argv[1]))
out = {}
for i in range(0, len(titles), 50):
    batch = titles[i:i+50]
    q = {"action":"query","prop":"revisions","rvprop":"content|ids","rvslots":"main","titles":"|".join(batch),"format":"json","formatversion":"2"}
    req = urllib.request.Request(API, data=urllib.parse.urlencode(q).encode(), headers={"User-Agent":UA})
    d = json.load(urllib.request.urlopen(req))
    for p in d["query"]["pages"]:
        r = p["revisions"][0]
        out[p["title"]] = {"revid": r["revid"], "wikitext": r["slots"]["main"]["content"]}
    time.sleep(0.5)
json.dump(out, open(sys.argv[2],"w"), ensure_ascii=False)
print(len(out), sum(len(v["wikitext"]) for v in out.values()))
