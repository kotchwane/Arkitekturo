"""Proposes where the letters his text names sit on a drawing, for an eye to check: template matching against the
letters placed by eye so far (pipeline/letters.tsv, the engravings share one lettering and one scale on the Commons
copies), at a few sizes. propose(path, letters, k) -> {letter: [(x, y, score)]}, the k best spots per letter."""
import os, random, cv2, numpy as np
from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True   # a few Commons copies have a bad checksum on their colour profile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
R = 8  # half size of a template
SAMPLE = 60  # templates kept per letter
cv2.setNumThreads(1)  # one per process: batches.py runs several


def grey(p):
    im = Image.open(p)
    if im.mode in ("P", "LA", "RGBA"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    return np.array(im.convert("L")).astype(np.float32)


def templates(skip=None):
    out = {}
    cache = {}
    for line in open(os.path.join(ROOT, "pipeline/letters.tsv"), encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        c = line.rstrip("\n").split("\t")
        if len(c) > 4 and c[4] == "?" or c[0] == skip: continue
        f, l, x, y = c[0], c[1], int(c[2]), int(c[3])
        if f not in cache: cache[f] = grey(os.path.join(ROOT, "data/raw/figures", f))
        g = cache[f]
        if R <= x < g.shape[1] - R and R <= y < g.shape[0] - R:
            out.setdefault(l.rstrip("′"), []).append(g[y - R:y + R + 1, x - R:x + R + 1].copy())
    # a sample of each letter is enough: with ~12,000 letters placed, matching them all took an hour per batch
    rnd = random.Random(0)
    return {l: rnd.sample(ts, min(len(ts), SAMPLE)) for l, ts in out.items()}


def propose(path, letters, T, k=3):
    g = grey(path)
    res = {}
    for l in letters:
        ts = T.get(l.rstrip("′"), [])
        if not ts: continue
        best = None
        for t in ts:
            for s in (0.85, 1.0, 1.2):
                tt = cv2.resize(t, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s != 1 else t
                if tt.shape[0] >= g.shape[0] or tt.shape[1] >= g.shape[1]: continue
                m = cv2.matchTemplate(g, tt, cv2.TM_CCOEFF_NORMED)
                m = np.pad(m, ((tt.shape[0] // 2, g.shape[0] - m.shape[0] - tt.shape[0] // 2), (tt.shape[1] // 2, g.shape[1] - m.shape[1] - tt.shape[1] // 2)), constant_values=-1)
                best = m if best is None else np.maximum(best, m)
        if best is None: continue
        best = np.nan_to_num(best, nan=-1)
        spots = []
        b = best.copy()
        for _ in range(k):
            y, x = np.unravel_index(np.argmax(b), b.shape)
            spots.append((int(x), int(y), round(float(b[y, x]), 2)))
            b[max(0, y - 10):y + 11, max(0, x - 10):x + 11] = -1
        res[l] = spots
    return res
