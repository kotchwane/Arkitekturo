"""The launcher icon: a cathedral's west front with two spires, drawn as an engraving in the app's ink on its paper
(adaptive-icon foreground, 108 units, inside the 66-unit safe circle).
usage: cathedral.py RES_DIR"""
import sys
import math, json

INK, PAPER = "#2B2119", "#F4EEE1"
W = 108


def f(v):
    return f"{v:.2f}"


def fit(x0, y0, x1, y1, size=54, cx=54, cy=54):
    """Transform that fits a design box into a size×size box centred on (cx, cy) (inside the 66-unit safe circle)."""
    s = size / max(x1 - x0, y1 - y0)
    return f'translate({cx} {cy}) scale({s:.4f}) translate({-(x0 + x1) / 2:.2f} {-(y0 + y1) / 2:.2f})'


def hatch(cid, x0, y0, x1, y1, angle, step, w=0.5, colour=INK):
    """Parallel lines at angle (degrees) covering the box, clipped to clipPath cid."""
    a = math.radians(angle)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = math.hypot(x1 - x0, y1 - y0) / 2 + 2
    d = []
    k = -r
    while k <= r:
        px, py = cx + nx * k, cy + ny * k
        d.append(f"M{f(px - dx * r)},{f(py - dy * r)}L{f(px + dx * r)},{f(py + dy * r)}")
        k += step
    return f'<path clip-path="url(#{cid})" d="{"".join(d)}" stroke="{colour}" stroke-width="{w}" fill="none"/>'


def arc_pts(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def poly(pts, close=True):
    return "M" + "L".join(f"{f(x)},{f(y)}" for x, y in pts) + ("Z" if close else "")


def pointed_arch(span, x, y, r_ratio=1.0, n=24):
    """Full intrados polyline of a pointed arch from left springing to right springing."""
    r = span * r_ratio
    cxl, cxr = x + r, x + span - r
    apx = x + span / 2
    apy = y - math.sqrt(r * r - (cxl - apx) ** 2)
    a_l = math.degrees(math.atan2(apy - y, apx - cxl))  # negative (upwards), e.g. -60
    a_r = math.degrees(math.atan2(apy - y, apx - cxr))  # e.g. -120
    left = arc_pts(cxl, y, r, -180, a_l, n)
    right = arc_pts(cxr, y, r, a_r, 0, n)
    return left + right[1:], (apx, apy), (cxl, cxr, r)


def svg(body, defs="", extra_bg=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="18 18 72 72"><rect width="108" height="108" fill="{PAPER}"/>'
            f'{extra_bg}<defs>{defs}</defs>{body}</svg>')




LW = 1.1   # main line weight (design units; scaled down by fit)


def lancet(x, w, spring, bottom, r=1.0, n=14):
    a, ap, _ = pointed_arch(w, x, spring, r, n)
    return a + [(x + w, bottom), (x, bottom)], ap


def dark(pts, body):
    body.append(f'<path d="{poly(pts)}" fill="{INK}"/>')


def line(body, d, w=LW):
    body.append(f'<path d="{d}" stroke="{INK}" stroke-width="{w}" fill="none" stroke-linecap="square"/>')


def rose(body, defs, cx, cy, r, pid, spokes=12):
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 1.6}" fill="{PAPER}" stroke="{INK}" stroke-width="{LW}"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{INK}"/>')
    # tracery in paper: spokes, an inner ring, small lobes at the rim
    d = []
    for k in range(spokes):
        a = math.radians(k * 360 / spokes)
        d.append(f"M{f(cx + r * 0.32 * math.cos(a))},{f(cy + r * 0.32 * math.sin(a))}L{f(cx + r * math.cos(a))},{f(cy + r * math.sin(a))}")
    body.append(f'<path d="{"".join(d)}" stroke="{PAPER}" stroke-width="{r * 0.09:.2f}"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r * 0.32:.2f}" fill="none" stroke="{PAPER}" stroke-width="{r * 0.09:.2f}"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r * 0.66:.2f}" fill="none" stroke="{PAPER}" stroke-width="{r * 0.07:.2f}"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r * 0.12:.2f}" fill="{PAPER}"/>')


def arcade(body, x0, x1, y0, y1, n, pid, defs):
    """A row of small pointed arches, dark between thin colonnettes."""
    w = (x1 - x0) / n
    for k in range(n):
        g = w * 0.22
        pts, _ = lancet(x0 + k * w + g, w - 2 * g, y0 + (w - 2 * g) * 0.9, y1, 1.0, 8)
        dark(pts, body)


def portal(body, defs, x, w, spring, bottom, pid, rings=3, gable=None):
    """A portal: archivolt rings stepping out, the tympanum (paper, with a lintel), the doors dark."""
    if gable:
        gx0, gx1, gtop = x - rings * 1.6 - 2, x + w + rings * 1.6 + 2, gable
        g = [(gx0, spring + 1), ((gx0 + gx1) / 2, gtop), (gx1, spring + 1)]
        body.append(f'<path d="{poly(g)}" fill="{PAPER}" stroke="{INK}" stroke-width="{LW}" stroke-linejoin="round"/>')
        # crockets on the gable's rakes
        for t in (0.25, 0.5, 0.75):
            for (ax, ay), (bx, by), s in ((g[0], g[1], -1), (g[2], g[1], 1)):
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                line(body, f"M{f(px)},{f(py)}q{s * 1.2:.2f},-0.2 {s * 1.1:.2f},-1.3", 0.6)
        body.append(f'<path d="M{f((gx0 + gx1) / 2)},{f(gtop)}l-0.9,-1.8 0.9,-1.6 0.9,1.6z" fill="{INK}"/>')
    for k in range(rings, 0, -1):
        e = k * 1.6
        pts, _ = lancet(x - e, w + 2 * e, spring, bottom, 1.0, 16)
        body.append(f'<path d="{poly(pts)}" fill="{PAPER}" stroke="{INK}" stroke-width="{0.55 if k < rings else LW}"/>')
    pts, ap = lancet(x, w, spring, bottom, 1.0, 16)
    body.append(f'<path d="{poly(pts)}" fill="{PAPER}" stroke="{INK}" stroke-width="0.8"/>')
    lintel = spring + (bottom - spring) * 0.22
    # tympanum lightly hatched (carved), doors dark, the trumeau between them
    defs.append(f'<clipPath id="{pid}t"><path d="{poly([p for p in pts if p[1] <= lintel] + [(x + w, lintel), (x, lintel)])}"/></clipPath>')
    body.append(hatch(f"{pid}t", x, ap[1], x + w, lintel, 0, 1.05, 0.35))
    line(body, f"M{x},{f(lintel)}H{x + w}", 0.8)
    body.append(f'<path d="M{x},{f(lintel + 1)}H{x + w}V{bottom}H{x}Z" fill="{INK}"/>')
    body.append(f'<path d="M{x + w / 2 - 0.6},{f(lintel + 1)}h1.2V{bottom}h-1.2Z" fill="{PAPER}"/>')


# ---------------------------------------------------------------------------------------------------------- west front, Paris
def west_front(spires=False, pid="W", spire_h=40, draw_spires=True, raw=False):
    body, defs = [], []
    X0, X1 = 20, 80          # façade
    TL, TR = (20, 40), (60, 80)  # towers
    base = 100
    y_kings, y_rose, y_gal, y_top = 70, 64, 40, 31
    tower_top = 8 if not spires else 30
    # masses: towers and the centre
    body.append(f'<path d="M{X0},{base}V{tower_top}H{TL[1]}V{y_top}H{TR[0]}V{tower_top}H{X1}V{base}Z" fill="{PAPER}" stroke="{INK}" stroke-width="{LW * 1.5}"/>')
    # buttresses: two lines each, with a light hatching on their shadowed side
    for bx in (20, 38.5, 59, 77.5):
        line(body, f"M{bx + 2.5},{base}V{tower_top + (2 if bx in (20, 77.5) else 0)}", 0.6)
        defs.append(f'<clipPath id="{pid}b{int(bx * 10)}"><path d="M{bx + 1.5},{base}V{tower_top}h1v{base - tower_top}Z"/></clipPath>')
    # horizontal bands: the gallery of the kings, the rose storey, the open gallery
    for y in (y_kings, y_rose, y_gal):
        line(body, f"M{X0},{y}H{X1}", 0.9)
        line(body, f"M{X0},{y + 1.2}H{X1}", 0.45)
    # 1. portals
    if spires:
        portal(body, defs, 43, 14, 82, base, pid + "p0", 3, gable=63)
        portal(body, defs, 25.5, 9.5, 86, base, pid + "p1", 2, gable=72)
        portal(body, defs, 65, 9.5, 86, base, pid + "p2", 2, gable=72)
    else:
        portal(body, defs, 43, 14, 82, base, pid + "p0", 3)
        portal(body, defs, 25.5, 9.5, 86, base, pid + "p1", 2)
        portal(body, defs, 65, 9.5, 86, base, pid + "p2", 2)
    # 2. the gallery of the kings: a row of niches
    if not spires:
        arcade(body, X0 + 1, X1 - 1, y_rose + 1.4, y_kings - 0.6, 14, pid + "k", defs)
    # 3. the rose and the tall twin bays of the towers
    rose(body, defs, 50, (y_gal + y_rose) / 2 + 0.5, 8.6, pid + "r")
    for tx in (TL[0], TR[0]):
        cx = (tx + tx + 20) / 2
        for k, lx in enumerate((cx - 6.2, cx + 0.8)):
            pts, _ = lancet(lx, 5.4, y_gal + 7, y_rose - 3)
            dark(pts, body)
        outer, _ = lancet(cx - 7.6, 15.2, y_gal + 9.5, y_rose - 2.4)
        body.append(f'<path d="{poly(outer[:-2], close=False)}" fill="none" stroke="{INK}" stroke-width="0.6"/>')
    # 4. the open gallery across the front
    arcade(body, X0 + 1, X1 - 1, y_top + 1.2, y_gal - 0.5, 12, pid + "g", defs)
    line(body, f"M{TL[1]},{y_top}H{TR[0]}", 0.9)
    # 5. the towers' belfry stage: two tall lancets in each, a balustrade on top
    belfry_top = tower_top + 4
    for tx in (TL[0], TR[0]):
        for lx in (tx + 3.2, tx + 11.4):
            pts, _ = lancet(lx, 5.4, belfry_top + 6, y_gal - 2.5)
            dark(pts, body)
            pts2, _ = lancet(lx - 1.2, 7.8, belfry_top + 6.8, y_gal - 2.5)
            body.append(f'<path d="{poly(pts2[:-2], close=False)}" fill="none" stroke="{INK}" stroke-width="0.5"/>')
        line(body, f"M{tx},{belfry_top - 1}H{tx + 20}", 0.8)
        # balustrade: a band of tiny openings
        for k in range(9):
            body.append(f'<rect x="{tx + 1 + k * 2.1:.2f}" y="{tower_top + 0.8}" width="1.1" height="1.8" fill="{INK}"/>')
    if raw:
        return body, defs
    if spires and draw_spires:
        # octagonal spires with corner pinnacles and crockets
        for tx in (TL[0], TR[0]):
            cx = tx + 10
            top = tower_top - spire_h + 34
            sp = [(tx + 3, tower_top), (cx, top - 34), (tx + 17, tower_top)]
            body.append(f'<path d="{poly(sp)}" fill="{PAPER}" stroke="{INK}" stroke-width="{LW}" stroke-linejoin="round"/>')
            line(body, f"M{cx},{tower_top}L{cx},{top - 34}", 0.5)
            defs.append(f'<clipPath id="{pid}s{tx}"><path d="{poly([(cx, tower_top), (cx, top - 34), (tx + 17, tower_top)])}"/></clipPath>')
            body.append(hatch(f"{pid}s{tx}", cx, top - 34, tx + 17, tower_top, 90, 0.95, 0.35))
            for t in (0.18, 0.36, 0.54, 0.72):
                for (ax, ay), s in (((tx + 3, tower_top), -1), ((tx + 17, tower_top), 1)):
                    px, py = ax + (cx - ax) * t, ay + (top - 34 - ay) * t
                    line(body, f"M{f(px)},{f(py)}q{s * 1.3:.2f},-0.1 {s * 1.2:.2f},-1.4", 0.6)
            # lucarnes: small gabled openings at the spire's foot
            dark([(cx - 1.6, tower_top - 1), (cx - 1.6, tower_top - 6), (cx, tower_top - 8.5), (cx + 1.6, tower_top - 6), (cx + 1.6, tower_top - 1)], body)
            for px in (tx + 1, tx + 19):
                body.append(f'<path d="M{px - 1.3},{tower_top}V{tower_top - 5}L{px},{tower_top - 11}L{px + 1.3},{tower_top - 5}V{tower_top}Z" fill="{PAPER}" stroke="{INK}" stroke-width="0.7"/>')
            body.append(f'<path d="M{cx},{top - 34}l-0.9,-2 0.9,-1.8 0.9,1.8z" fill="{INK}"/>')
    # ground
    line(body, f"M{X0 - 6},{base}H{X1 + 6}", 1.8)
    top = (tower_top - spire_h - 4) if spires else tower_top - 1
    bb = (X0 - 6, top, X1 + 6, base + 1)
    return svg(f'<g transform="{fit(*bb, 56)}">{"".join(body)}</g>', "".join(defs))

def shapes_to_paths(s):
    """Circles and rects as paths: the VectorDrawable converter reads paths only."""
    import re
    def attrs(m):
        return dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(0)))
    def rest(a):
        return " ".join(f'{k}="{v}"' for k, v in a.items())
    def circ(m):
        a = attrs(m); cx, cy, r = float(a.pop("cx")), float(a.pop("cy")), float(a.pop("r"))
        return f'<path d="M{cx - r:.3f},{cy}a{r},{r} 0 1,0 {2 * r:.3f},0a{r},{r} 0 1,0 {-2 * r:.3f},0Z" {rest(a)}/>'
    def rect(m):
        a = attrs(m); x, y, w, h = (float(a.pop(k, 0)) for k in ("x", "y", "width", "height"))
        return f'<path d="M{x},{y}h{w}v{h}h{-w}Z" {rest(a)}/>'
    s = re.sub(r"<circle [^>]*/>", circ, s)
    return re.sub(r"<rect [^>]*/>", rect, s)


if __name__ == "__main__":
    import os, re
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from make_icons import to_vector
    res = sys.argv[1]
    art = shapes_to_paths(west_front(True, "V"))
    art = re.sub(r'<rect width="108" height="108" fill="[^"]+"/>|<path d="M0.0,0.0h108.0v108.0h-108.0Z" fill="[^"]+"/>', "", art, count=1)
    for name, mono in (("ic_launcher_foreground", False), ("ic_launcher_monochrome", True)):
        xml = to_vector(art, mono).replace("Generated by tools/icon/make_icons.py (C, the flying buttress)",
                                           "Generated by tools/icon/cathedral.py (the west front with its two spires)")
        open(f"{res}/drawable/{name}.xml", "w").write(xml)
