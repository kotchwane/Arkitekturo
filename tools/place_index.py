"""Prototype of the 'Viollet-le-Duc en parle' index: for a place pattern, list the
Dictionnaire articles that mention it, with mention and figure counts.
Usage: place_index.py DUMP_JSONL 'regex for text' 'regex for figure file names'"""
import json, re, sys, collections
dump, text_re, fig_re = sys.argv[1], re.compile(sys.argv[2], re.I), re.compile(sys.argv[3], re.I)
pages, articles = {}, []
for l in open(dump):
    d = json.loads(l); t = d["title"]
    if t.startswith("Page:Viollet-le-Duc - Dictionnaire raisonné de l’architecture"):
        vol, n = re.search(r"tome (\d+)\.djvu/(\d+)", t).groups(); pages[(int(vol), int(n))] = d["text"]
    elif t.startswith("Dictionnaire raisonné de l’architecture française du XIe au XVIe siècle/") and "Index" not in t:
        for tag in re.findall(r"<pages\b[^>]*>", d["text"]):
            attr = dict((k, v.strip('"\'')) for k, v in re.findall(r"(\w+)=(\"[^\"]*\"|'[^']*'|\S+)", tag))
            vm = re.search(r"tome (\d+)", attr.get("index", ""))
            if vm and "from" in attr:
                a = int(attr["from"]); b = int(attr.get("to", a))
                articles.append((t.split("/", 1)[1], int(vm.group(1)), a, b))
stats = collections.defaultdict(lambda: [0, 0, set()])
for name, v, a, b in articles:
    for n in range(a, b + 1):
        txt = pages.get((v, n), "")
        k = len(text_re.findall(txt))
        figs = [f for f in re.findall(r"\[\[(?:Fichier|File|Image):([^\]|]+)", txt) if fig_re.search(f)]
        if k or figs:
            s = stats[name]; s[0] += k; s[1] += len(figs); s[2].add(n)
tot = [sum(s[0] for s in stats.values()), sum(s[1] for s in stats.values())]
print(f"{len(articles)} articles mapped, {len(pages)} pages; place: {len(stats)} articles, {tot[0]} mentions, {tot[1]} figures")
for name, (k, f, ps) in sorted(stats.items(), key=lambda x: -(x[1][0] + 3 * x[1][1]))[:30]:
    print(f"{name:40} mentions={k:3} figures={f:3}")
