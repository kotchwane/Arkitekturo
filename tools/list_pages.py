import json, sys, urllib.request, urllib.parse
UA = "architecture-app-research/0.1 (open-source prototype)"
API = "https://fr.wikisource.org/w/api.php"
prefix = "Dictionnaire raisonné de l’architecture française du XIe au XVIe siècle/"
titles, cont = [], {}
while True:
    q = {"action":"query","list":"allpages","apprefix":prefix,"apnamespace":0,"aplimit":"max","format":"json", **cont}
    req = urllib.request.Request(API+"?"+urllib.parse.urlencode(q), headers={"User-Agent":UA})
    d = json.load(urllib.request.urlopen(req))
    titles += [p["title"] for p in d["query"]["allpages"]]
    if "continue" not in d: break
    cont = d["continue"]
json.dump(titles, open(sys.argv[1],"w"), ensure_ascii=False, indent=0)
print(len(titles))
