"""The generic church page (church/index.html, a drawing and a 3D view made for the app) as an offline
asset: three.js from vendor/three-r147 instead of the CDN, the app's EB Garamond instead of Google Fonts.

usage: build_church.py <page> <vendor dir> <out dir>
"""
import os, re, shutil, sys

page, vendor, out = sys.argv[1:4]
s = open(page, encoding="utf-8").read()
s = re.sub(r'https://cdn\.jsdelivr\.net/npm/three@0\.147\.0/(?:build|examples/js/[a-z]+)/([A-Za-z0-9.]+\.js)', r'three/\1', s)
s = re.sub(r'<link rel="(?:preconnect|stylesheet)" href="https://fonts\.[^"]*"[^>]*>\n?', "", s)
if "https://" in re.sub(r'<a [^>]*>', "", s).split("<script")[0] + "".join(re.findall(r'src="[^"]*"', s)):
    sys.exit("build_church.py: the page still loads something from the network")
fonts = """<style>
@font-face { font-family: "EB Garamond"; src: url("file:///android_res/font/eb_garamond.ttf"); font-style: normal; }
@font-face { font-family: "EB Garamond"; src: url("file:///android_res/font/eb_garamond_italic.ttf"); font-style: italic; }
</style>
"""
s = "<!doctype html>\n<html lang=\"fr\"><head><meta charset=\"utf-8\">\n" \
    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n" + fonts + s + "\n</html>\n"
os.makedirs(os.path.join(out, "three"), exist_ok=True)
open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(s)
for f in os.listdir(vendor):
    shutil.copy(os.path.join(vendor, f), os.path.join(out, "three", f))
print(f"{out}/index.html, three.js from {vendor}")
