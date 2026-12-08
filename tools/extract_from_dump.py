"""Read a frwikisource pages-articles XML dump on stdin (decompressed) and keep the
Viollet-le-Duc pages: the Page: namespace of his scanned books and main-namespace pages
whose title starts with one of his works. Writes JSON lines."""
import sys, json, xml.etree.ElementTree as ET
keep_prefixes = ("Page:Viollet-le-Duc", "Dictionnaire raisonné de l’architecture",
                 "Dictionnaire raisonné du mobilier", "Histoire d’une maison", "Histoire d'une maison",
                 "Comment on construit une maison", "Histoire d’une cathédrale", "Histoire d’une forteresse",
                 "Entretiens sur l’architecture", "Histoire de l’habitation humaine", "Auteur:Eugène Viollet-le-Duc",
                 "Livre:Viollet-le-Duc")
out = open(sys.argv[1], "w"); n = 0
ns = ""
root = None
for ev, el in ET.iterparse(sys.stdin.buffer, events=("start", "end")):
    if root is None: root = el
    if ev == "start": continue
    tag = el.tag.rsplit("}", 1)[-1]
    if tag != "page": continue
    q = lambda name: el.find("{*}" + name)
    title = q("title").text or ""
    if title.startswith(keep_prefixes) or ("Viollet" in title and title.startswith(("Page:", "Livre:"))):
        rev = q("revision"); text = rev.find("{*}text").text or ""
        out.write(json.dumps({"title": title, "ns": q("ns").text, "revid": rev.find("{*}id").text, "text": text}, ensure_ascii=False) + "\n")
        n += 1
        if n % 500 == 0: print(n, title, flush=True)
    el.clear(); root.clear()
print("done", n)
