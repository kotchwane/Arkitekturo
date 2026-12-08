"""The launcher icon: a cathedral turned by 30°, its west front with two spires, drawn as an engraving in the app's
ink on its paper (adaptive-icon foreground, 108 units). The west front is a flat drawing; the turned view is a parallel
projection of a simple model (towers, nave, aisle, flying buttresses, spires) with the front drawing laid on its face.
usage: cathedral.py RES_DIR (writes drawable/ic_launcher_foreground, ic_launcher_monochrome and splash_icon)"""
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


# ---------------------------------------------------------------------------------------------------------- turned views
class View:
    def __init__(self, yaw, pitch):
        self.c, self.s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.cp, self.sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def p(self, x, v, w):
        """World point (x right, v down, w depth backwards) to the screen."""
        z1 = x * self.s - w * self.c
        return (x * self.c + w * self.s, v * self.cp + z1 * self.sp)

    def plane(self, o, du, dv):
        """SVG matrix mapping decal coordinates (u, v) to the screen, for the plane o + u*du + v*dv (3D vectors)."""
        O = self.p(*o)
        U = self.p(o[0] + du[0], o[1] + du[1], o[2] + du[2]); V = self.p(o[0] + dv[0], o[1] + dv[1], o[2] + dv[2])
        a, b = U[0] - O[0], U[1] - O[1]; c, d = V[0] - O[0], V[1] - O[1]
        return f"matrix({a:.4f} {b:.4f} {c:.4f} {d:.4f} {O[0]:.3f} {O[1]:.3f})"


def face(view, pts3, body, defs, cid=None, step=None, w=LW):
    pts = [view.p(*q) for q in pts3]
    body.append(f'<path d="{poly(pts)}" fill="{PAPER}" stroke="{INK}" stroke-width="{w}" stroke-linejoin="round"/>')
    if step:
        defs.append(f'<clipPath id="{cid}"><path d="{poly(pts)}"/></clipPath>')
        xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
        body.append(hatch(cid, min(xs), min(ys), max(xs), max(ys), 90, step, 0.35))
    return pts


def signed_area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2


def pyramid(view, cx, v0, cw, r, h, n, body, defs, pid, crockets=True, step=0.8):
    """An n-sided spire on (cx, v0, cw): faces drawn back to front, the right-facing ones hatched."""
    base = [(cx + r * math.cos(2 * math.pi * k / n + math.pi / n), v0, cw + r * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)]
    apex = (cx, v0 - h, cw)
    faces = []
    for k in range(n):
        a, b = base[k], base[(k + 1) % n]
        mid = ((a[0] + b[0]) / 2 - cx, (a[2] + b[2]) / 2 - cw)        # outward direction in plan
        # depth for sorting: nearer the viewer = larger z1
        z = ((a[0] + b[0]) / 2) * view.s - ((a[2] + b[2]) / 2) * view.c
        scr = [view.p(*a), view.p(*b), view.p(*apex)]
        faces.append((z, k, scr, mid))
    faces.sort()
    for z, k, scr, mid in faces:
        # outward normal in plan (mx, mw); facing the viewer if it points to +x·s - w·c
        facing = mid[0] * view.s - mid[1] * view.c
        if facing < -0.05:
            continue
        right = mid[0] * view.c + mid[1] * view.s   # points right on screen: in shade
        body.append(f'<path d="{poly(scr)}" fill="{PAPER}" stroke="{INK}" stroke-width="0.55" stroke-linejoin="round"/>')
        if right > 0.25 * r:
            defs.append(f'<clipPath id="{pid}{k}"><path d="{poly(scr)}"/></clipPath>')
            xs = [q[0] for q in scr]; ys = [q[1] for q in scr]
            body.append(hatch(f"{pid}{k}", min(xs), min(ys), max(xs), max(ys), 90, step if right > 0.6 * r else step * 1.6, 0.32))
    if crockets:
        # small hooks on the two outline edges
        scr_base = [view.p(*q) for q in base]; A = view.p(*apex)
        L = min(scr_base, key=lambda q: q[0]); R = max(scr_base, key=lambda q: q[0])
        for (bx, by), sg in ((L, -1), (R, 1)):
            for t in (0.15, 0.3, 0.45, 0.6, 0.75):
                px, py = bx + (A[0] - bx) * t, by + (A[1] - by) * t
                body.append(f'<path d="M{f(px)},{f(py)}q{sg * 1.1:.2f},0 {sg:.2f},-1.2" stroke="{INK}" stroke-width="0.5" fill="none"/>')
    A = view.p(*apex)
    body.append(f'<path d="M{f(A[0])},{f(A[1])}l-0.8,-1.8 0.8,-1.6 0.8,1.6z" fill="{INK}"/>')


def turned(yaw, pitch=12, spire_h=50, pid="P", size=58):
    view = View(yaw, pitch)
    body, defs = [], []
    base = 100
    tower_top, w_t = 30, 18          # towers: 18 deep
    NX0, NX1, eave, ridge, W1 = 36, 64, 46, 22, 92
    AX1, aeave = 78, 76
    # --- the nave's roof (left slope, then right), its clerestory wall, the aisle's roof and wall
    face(view, [(NX0, eave, w_t), (50, ridge, w_t), (50, ridge, W1), (NX0, eave, W1)], body, defs)
    face(view, [(50, ridge, w_t), (NX1, eave, w_t), (NX1, eave, W1), (50, ridge, W1)], body, defs, pid + "rr", 1.0)
    face(view, [(NX1, eave, w_t), (NX1, 66, w_t), (NX1, 66, W1), (NX1, eave, W1)], body, defs, pid + "nw", 1.5)
    face(view, [(NX1, 66, w_t), (AX1, aeave, w_t), (AX1, aeave, W1), (NX1, 66, W1)], body, defs, pid + "ar", 1.1)
    face(view, [(AX1, aeave, w_t), (AX1, base, w_t), (AX1, base, W1), (AX1, aeave, W1)], body, defs, pid + "aw", 1.5)
    # windows: clerestory and aisle lancets, as decals on the side planes (u = depth)
    side_n = view.plane((NX1, 0, 0), (0, 0, 1), (0, 1, 0))
    side_a = view.plane((AX1, 0, 0), (0, 0, 1), (0, 1, 0))
    for wc in range(w_t + 9, W1, 18):
        pts, _ = lancet(wc - 3, 6, 52, 64); body.append(f'<path transform="{side_n}" d="{poly(pts)}" fill="{INK}"/>')
        pts, _ = lancet(wc - 3, 6, 84, 97); body.append(f'<path transform="{side_a}" d="{poly(pts)}" fill="{INK}"/>')
    # the crossing spire, far back on the ridge
    pyramid(view, 50, ridge + 2, W1 - 30, 3.2, 40, 8, body, defs, pid + "x", True, 0.9)
    # flying buttresses and their piers, from the back forwards
    for wc in range(W1 - 12, w_t, -18):
        tr = view.plane((0, 0, wc), (1, 0, 0), (0, 1, 0))
        body.append(f'<path transform="{tr}" d="M{AX1 + 1},66Q71,55 {NX1},49L{NX1},53Q71.5,60 {AX1 + 1},70Z" fill="{PAPER}" stroke="{INK}" stroke-width="0.7"/>')
        face(view, [(AX1, 64, wc - 1.6), (AX1 + 4, 64, wc - 1.6), (AX1 + 4, base, wc - 1.6), (AX1, base, wc - 1.6)], body, defs, w=0.6)
        face(view, [(AX1 + 4, 64, wc - 1.6), (AX1 + 4, 64, wc + 1.6), (AX1 + 4, base, wc + 1.6), (AX1 + 4, base, wc - 1.6)], body, defs, f"{pid}bp{wc}", 1.0, 0.6)
        pyramid(view, AX1 + 2, 64, wc, 2.2, 9, 4, body, defs, f"{pid}bq{wc}", False, 1.0)
    # --- the towers: the right one's side face (with its twin bays), the tops
    face(view, [(80, tower_top, 0), (80, tower_top, w_t), (80, base, w_t), (80, base, 0)], body, defs, pid + "ts", 1.4)
    side_t = view.plane((80, 0, 0), (0, 0, 1), (0, 1, 0))
    for lu in (3.2, 9.6):
        pts, _ = lancet(lu, 5.2, 47, 61); body.append(f'<path transform="{side_t}" d="{poly(pts)}" fill="{INK}"/>')
    for xa, xb, top in ((20, 40, tower_top), (40, 60, 31), (60, 80, tower_top)):
        face(view, [(xa, top, 0), (xb, top, 0), (xb, top, w_t), (xa, top, w_t)], body, defs, w=0.6)
    # --- the west front itself, as a decal on the plane w = 0
    fb, fd = west_front(True, pid + "f", raw=True)
    front = view.plane((0, 0, 0), (1, 0, 0), (0, 1, 0))
    body.append(f'<g transform="{front}">{"".join(fb)}</g>')
    defs.extend(fd)
    # --- the spires on the towers, with their corner pinnacles (back ones first)
    for cx in (30, 70):
        for (px, pw) in ((cx - 8.5, w_t - 1.5), (cx + 8.5, w_t - 1.5)):
            pyramid(view, px, tower_top, pw, 1.5, 11, 4, body, defs, f"{pid}pb{cx}{int(px)}", False, 1.0)
        pyramid(view, cx, tower_top, w_t / 2, 7.2, spire_h, 8, body, defs, f"{pid}s{cx}", True, 0.8)
        for (px, pw) in ((cx - 8.5, 1.5), (cx + 8.5, 1.5)):
            pyramid(view, px, tower_top, pw, 1.5, 11, 4, body, defs, f"{pid}pf{cx}{int(px)}", False, 1.0)
    # ground line under the front and the side
    g0, g1, g2 = view.p(14, base, 0), view.p(80, base, 0), view.p(AX1 + 6, base, W1)
    body.append(f'<path d="M{f(g0[0])},{f(g0[1])}L{f(g1[0])},{f(g1[1])}L{f(g2[0])},{f(g2[1])}" stroke="{INK}" stroke-width="1.6" fill="none" stroke-linejoin="round"/>')
    # bounding box of everything that matters
    pts = [view.p(x, v, w) for x in (14, 80, AX1 + 6) for v in (base, tower_top - spire_h - 3) for w in (0, W1)]
    pts += [view.p(50, ridge - 42, W1 - 30)]
    xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
    top = min(view.p(30, tower_top - spire_h - 3, w_t / 2)[1], view.p(70, tower_top - spire_h - 3, w_t / 2)[1], view.p(50, ridge - 42, W1 - 30)[1])
    bb = (min(view.p(14, base, 0)[0], view.p(20, tower_top, 0)[0]) - 1, top, max(view.p(AX1 + 6, base, W1)[0], view.p(AX1 + 4, 64, W1)[0]) + 1, max(g1[1], g0[1], g2[1]) + 1)
    return svg(f'<g transform="{fit(*bb, size)}">{"".join(body)}</g>', "".join(defs))


# ---------------------------------------------------------------------------------------------------------- to Android
# A VectorDrawable's groups can only scale, rotate and translate: the turned views' decals are skewed. So every path
# is flattened: its coordinates are carried through all the transforms above it, and written in the 108-unit space.

def circle_path(cx, cy, r):
    k = 0.5523 * r
    return (f"M{cx + r},{cy}C{cx + r},{cy + k} {cx + k},{cy + r} {cx},{cy + r}C{cx - k},{cy + r} {cx - r},{cy + k} {cx - r},{cy}"
            f"C{cx - r},{cy - k} {cx - k},{cy - r} {cx},{cy - r}C{cx + k},{cy - r} {cx + r},{cy - k} {cx + r},{cy}Z")


def parse_path(d):
    """Absolute segments [(cmd, points)] with cmd in M L Q C Z, from the path syntax these drawings use."""
    import re
    toks = re.findall(r"[MLHVQCZmlhvqcz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    out, i, cmd, cur, start = [], 0, None, (0.0, 0.0), (0.0, 0.0)
    def num():
        nonlocal i
        v = float(toks[i]); i += 1; return v
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in "Zz":
                out.append(("Z", [])); cur = start; continue
        rel = cmd.islower(); C = cmd.upper()
        ox, oy = cur if rel else (0.0, 0.0)
        if C in "ML":
            p = (num() + ox, num() + oy); out.append((C, [p])); cur = p
            if C == "M": start = p; cmd = "l" if rel else "L"
        elif C == "H":
            p = (num() + (cur[0] if rel else 0), cur[1]); out.append(("L", [p])); cur = p
        elif C == "V":
            p = (cur[0], num() + (cur[1] if rel else 0)); out.append(("L", [p])); cur = p
        elif C == "Q":
            c1 = (num() + ox, num() + oy); p = (num() + ox, num() + oy); out.append(("Q", [c1, p])); cur = p
        elif C == "C":
            c1 = (num() + ox, num() + oy); c2 = (num() + ox, num() + oy); p = (num() + ox, num() + oy); out.append(("C", [c1, c2, p])); cur = p
    return out


def mat_mul(A, B):
    a, b, c, d, e, f_ = A; a2, b2, c2, d2, e2, f2 = B
    return (a * a2 + c * b2, b * a2 + d * b2, a * c2 + c * d2, b * c2 + d * d2, a * e2 + c * f2 + e, b * e2 + d * f2 + f_)


def parse_transform(t):
    import re
    M = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(\w+)\(([^)]*)\)", t or ""):
        v = [float(x) for x in re.split(r"[ ,]+", args.strip())]
        if name == "translate": T = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale": T = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "matrix": T = tuple(v)
        else: raise ValueError(name)
        M = mat_mul(M, T)
    return M


def apply(M, d):
    a, b, c, dd, e, f_ = M
    def tp(p): return f"{a * p[0] + c * p[1] + e:.2f},{b * p[0] + dd * p[1] + f_:.2f}"
    s = []
    for cmd, pts in parse_path(d):
        s.append(cmd + " ".join(tp(p) for p in pts))
    return "".join(s)


def to_vector_flat(svg_text, mono=False, comment=""):
    import xml.etree.ElementTree as ET, re
    svg_text = re.sub(r'<svg [^>]*>', '<svg>', svg_text, count=1)
    root = ET.fromstring(svg_text)
    clips = {}
    for cp in root.iter("clipPath"):
        clips[cp.get("id")] = cp.find("path").get("d")
    out = []
    def walk(el, M):
        for ch in el:
            if ch.tag in ("defs", "clipPath"):
                continue
            T = mat_mul(M, parse_transform(ch.get("transform")))
            if ch.tag == "g":
                walk(ch, T); continue
            if ch.tag == "rect" and ch.get("width") == "108":
                continue   # the paper: the adaptive icon's background layer
            if ch.tag == "circle":
                d = circle_path(float(ch.get("cx")), float(ch.get("cy")), float(ch.get("r")))
            elif ch.tag == "rect":
                x, y, w, h = (float(ch.get(k, 0)) for k in ("x", "y", "width", "height")); d = f"M{x},{y}h{w}v{h}h{-w}Z"
            elif ch.tag == "path":
                d = ch.get("d")
            else:
                continue
            fill, stroke = ch.get("fill"), ch.get("stroke")
            if fill == "none": fill = None
            if fill is None and stroke is None: fill = INK
            if mono and fill == PAPER: fill = None
            if mono and stroke == PAPER: stroke = None
            if not fill and not stroke: continue
            k = math.sqrt(abs(T[0] * T[3] - T[1] * T[2]))
            at = [f'android:pathData="{apply(T, d)}"']
            if fill: at.append(f'android:fillColor="{fill}"')
            if stroke: at += [f'android:strokeColor="{stroke}"', f'android:strokeWidth="{float(ch.get("stroke-width", "1")) * k:.3f}"']
            if ch.get("stroke-linejoin") == "round": at.append('android:strokeLineJoin="round"')
            if ch.get("stroke-linecap") == "round": at.append('android:strokeLineCap="round"')
            p = "<path " + " ".join(at) + "/>"
            cid = re.search(r"url\(#([\w-]+)\)", ch.get("clip-path", ""))
            if cid:
                out.append(f'  <group><clip-path android:pathData="{apply(T, clips[cid.group(1)])}"/>{p}</group>')
            else:
                out.append("  " + p)
    walk(root, (1, 0, 0, 1, 0, 0))
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f"<!-- Generated by tools/icon/cathedral.py ({comment}): do not edit by hand. -->\n"
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '        android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
            + "\n".join(out) + "\n</vector>\n")


if __name__ == "__main__":
    # usage: cathedral.py RES_DIR: the cathedral turned by 30°, as the launcher icon's foreground and monochrome layers
    res = sys.argv[1]
    art = turned(30, 12, 50, "P", size=64)
    for name, mono in (("ic_launcher_foreground", False), ("ic_launcher_monochrome", True)):
        open(f"{res}/drawable/{name}.xml", "w").write(to_vector_flat(art, mono, "the cathedral turned by 30°, its west front with two spires"))
    # the launch screen's icon (Android 12+): the same drawing, larger, on a 240 dp canvas whose middle 160 dp circle shows
    splash = to_vector_flat(turned(30, 12, 50, "P", size=67), False, "the launch screen's icon: the cathedral turned by 30°")
    open(f"{res}/drawable/splash_icon.xml", "w").write(splash.replace('android:width="108dp" android:height="108dp"', 'android:width="240dp" android:height="240dp"'))
