"""Convert the downloaded drawings into the app's assets: greyscale WebP with the paper made pure white
(so the app can tint them), at most MAX_W pixels wide. Names are the database's figure ids.

Usage: python -I pipeline/build_figures.py DB OUT_DIR SOURCE_DIR...
"""
import hashlib, io, json, os, sqlite3, struct, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, UnidentifiedImageError

MAX_W = 1400
GREYS = 8  # engravings are ink lines: 8 grey levels, stored lossless, look the same as the original even
           # zoomed 3x, and take two thirds of the space of lossy WebP (which also smudges the lines)
PAPER, INK = 232, 40  # levels: lighter than PAPER is paper, darker than INK is full ink


def open_image(src):
    """Some Commons PNGs carry a damaged metadata chunk (e.g. a bad CRC on iCCP) that Pillow refuses;
    the picture itself is fine, so retry with only the chunks needed to draw it."""
    if src.lower().endswith(".svg"):  # a few drawings were redrawn as vectors: rasterize (rsvg-convert, librsvg)
        png = subprocess.run(["rsvg-convert", "--width", "1200", "--background-color", "white", src],
                             check=True, capture_output=True).stdout
        return Image.open(io.BytesIO(png))
    try:
        return Image.open(src)
    except UnidentifiedImageError:
        d = open(src, "rb").read()
        if not d.startswith(b"\x89PNG"): raise
        out, i = [d[:8]], 8
        while i < len(d):
            n, = struct.unpack(">I", d[i:i + 4]); kind = d[i + 4:i + 8]
            if kind in (b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"): out.append(d[i:i + 12 + n])
            i += 12 + n
        print("repaired", src, file=sys.stderr)
        return Image.open(io.BytesIO(b"".join(out)))


def convert(src, dst):
    im = open_image(src)
    if im.mode in ("LA", "RGBA", "P"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    g = im.convert("L")
    if g.width > MAX_W:
        g = g.resize((MAX_W, round(g.height * MAX_W / g.width)), Image.LANCZOS)
    step = 255 / (GREYS - 1)
    g = g.point(lambda v: 255 if v >= PAPER else 0 if v <= INK else round(round((v - INK) / (PAPER - INK) * (GREYS - 1)) * step))
    g.save(dst, "WEBP", lossless=True, quality=100, method=6)


def main(db_path, out, *sources):
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    files = {}
    for s in sources:
        for f in os.listdir(s):
            # Wikisource-local files can be stored with a lowercase first letter; titles are capitalized.
            files.setdefault((f[:1].upper() + f[1:]).replace("_", " "), os.path.join(s, f))
    # Figure ids can change between builds: remember which source each output came from.
    manifest_path = os.path.join(os.path.dirname(os.path.abspath(db_path)), "figures-manifest.json")  # not in the APK
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
    settings = f"w{MAX_W} g{GREYS} l{PAPER}-{INK}"  # a change of settings reconverts everything
    wanted, todo, missing = {}, [], 0
    for fid, name in sqlite3.connect(db_path).execute("SELECT id, name FROM figures"):
        src = files.get(name)
        if not src:
            missing += 1; print("not available:", name, file=sys.stderr); continue
        dst = os.path.join(out, f"{fid}.webp")
        # the source, the settings and the source's content: a drawing is converted again only when one of them
        # changes (not because its file was rewritten unchanged)
        head = f"{os.path.relpath(src)} | {settings}"
        key = wanted[f"{fid}.webp"] = f"{head} | {hashlib.sha1(open(src, 'rb').read()).hexdigest()[:16]}"
        old = manifest.get(f"{fid}.webp")
        # a manifest from before the content hashes: up to date if the old test says so
        if old == head and os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src): continue
        if old != key or not os.path.exists(dst): todo.append((src, dst))
    # one drawing per core: a lossless WebP at the smallest setting takes about a second
    if todo:
        print(f"converting {len(todo)} drawings")
        with ProcessPoolExecutor() as ex: list(ex.map(convert, *zip(*todo), chunksize=4))
    done = len(wanted)
    for f in os.listdir(out):
        if f not in wanted: os.remove(os.path.join(out, f))
    json.dump(wanted, open(manifest_path, "w"), ensure_ascii=False, indent=0)
    size = sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out))
    print(f"{done} drawings ({size // 1024} KB), {missing} not downloaded yet")


if __name__ == "__main__":
    main(*sys.argv[1:])
