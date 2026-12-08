"""Download each Wikisource page's Parsoid HTML through the cached REST endpoint. Resumable."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
UA = "architecture-app-research/0.1 (open-source prototype)"
BASE = "https://fr.wikisource.org/api/rest_v1/page/html/"
titles = json.load(open(sys.argv[1])); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
for n, t in enumerate(titles):
    path = os.path.join(outdir, t.split("/", 1)[1].replace("/", "_") + ".html")
    if os.path.exists(path): continue
    url = BASE + urllib.parse.quote(t.replace(" ", "_"), safe="")
    for attempt in range(12):
        try:
            html = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90).read(); break
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                time.sleep(max(int(e.headers.get("Retry-After") or 10), 5) + 5 * attempt); continue
            print("FAIL", t, e.code, flush=True); html = None; break
    if html: open(path, "wb").write(html); print(n, len(html), flush=True)
    time.sleep(2.5)
