"""Print the plain text of a Wikisource Parsoid HTML article (for exploration)."""
import sys, re
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s): super().__init__(); s.out=[]; s.skip=0
    def handle_starttag(s, t, a):
        cls = dict(a).get("class") or ""
        if t in ("style","script") or "pagenum" in cls or "ws-noexport" in cls or s.skip: s.skip += 1
        if t in ("p","br","div","h2","h3") and not s.skip: s.out.append("\n")
        if t == "img" and not s.skip and "Fichier:" in (dict(a).get("resource") or ""):
            s.out.append(" [[IMG:" + dict(a)["resource"].split("Fichier:")[1] + "]] ")
    def handle_endtag(s, t):
        if s.skip: s.skip -= 1
    def handle_data(s, d):
        if not s.skip: s.out.append(d)
p = P(); p.feed(open(sys.argv[1]).read())
t = re.sub(r"\n\s*\n+", "\n\n", "".join(p.out))
a, b = (int(x) for x in (sys.argv[2:4] if len(sys.argv) > 3 else (0, 3000)))
print(t[a:b])
