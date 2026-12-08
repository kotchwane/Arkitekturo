"""Launcher icon proposals, drawn as vectors in the manner of Viollet-le-Duc's engravings (ink lines,
hatched shadows; no red: the user dislikes it). Adaptive icon geometry: 108x108 canvas,
72x72 visible, 66 diameter safe zone. Writes OUT_DIR/icons.html (the proposals page, with C inline; the
engraved proposals come from vld_icons.py) and, given RES_DIR, C as the app's launcher icon (VectorDrawables).
Usage: python3 make_icons.py OUT_DIR [RES_DIR]"""
import math, sys

INK, PAPER, RED = "#2B2119", "#F4EEE1", "#9A2A1C"  # the app's ink and paper (res/values/colors.xml)
C = 54


def hatch(cid, x0, y0, x1, y1, step=2.0, angle=45, w=0.55):
    """Parallel lines over a box, clipped to clipPath #cid: the engraver's shading."""
    a = math.radians(angle); dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; R = math.hypot(x1 - x0, y1 - y0)
    lines = []
    k = -R
    while k <= R:
        px, py = cx + nx * k, cy + ny * k
        lines.append(f"M{px - dx * R:.2f},{py - dy * R:.2f}L{px + dx * R:.2f},{py + dy * R:.2f}")
        k += step
    return f'<path clip-path="url(#{cid})" d="{"".join(lines)}" stroke="{INK}" stroke-width="{w}" fill="none"/>'


def pol(r, deg, c=(C, C)):
    t = math.radians(deg - 90)
    return c[0] + r * math.cos(t), c[1] + r * math.sin(t)


def pointed(x1, x2, y):
    """Equilateral pointed arch from (x1,y) to (x2,y): each arc is centred on the opposite springing."""
    r = x2 - x1
    return f"M{x1:.2f},{y:.2f}A{r:.2f},{r:.2f} 0 0 1 {(x1 + x2) / 2:.2f},{y - r * math.sqrt(3) / 2:.2f}A{r:.2f},{r:.2f} 0 0 1 {x2:.2f},{y:.2f}"


# ---------------------------------------------------------------- A. La rose (rose window)
def rose():
    s = []
    s.append(f'<circle cx="{C}" cy="{C}" r="31" fill="{PAPER}" stroke="{INK}" stroke-width="2.2"/>')
    s.append(f'<circle cx="{C}" cy="{C}" r="25" fill="{INK}"/>')  # the glass, dark as seen from outside
    n = 12
    for i in range(n):  # radiating colonnettes
        a = i * 360 / n
        x0, y0 = pol(8, a); x1, y1 = pol(20.5, a)
        s.append(f'<path d="M{x0:.2f},{y0:.2f}L{x1:.2f},{y1:.2f}" stroke="{PAPER}" stroke-width="1.7" stroke-linecap="round"/>')
    for i in range(n):  # pointed heads between colonnettes, and a small oculus above each
        a0, a1 = i * 360 / n, (i + 1) * 360 / n; am = (a0 + a1) / 2
        p0, p1 = pol(20.5, a0), pol(20.5, a1); ap = pol(24.2, am)
        c0, c1 = pol(23.2, a0 + 6), pol(23.2, a1 - 6)
        s.append(f'<path d="M{p0[0]:.2f},{p0[1]:.2f}Q{c0[0]:.2f},{c0[1]:.2f} {ap[0]:.2f},{ap[1]:.2f}Q{c1[0]:.2f},{c1[1]:.2f} {p1[0]:.2f},{p1[1]:.2f}" stroke="{PAPER}" stroke-width="1.4" fill="none"/>')
        q = pol(16, am)
        s.append(f'<circle cx="{q[0]:.2f}" cy="{q[1]:.2f}" r="2.1" fill="none" stroke="{PAPER}" stroke-width="0.9"/>')
    s.append(f'<circle cx="{C}" cy="{C}" r="25" fill="none" stroke="{PAPER}" stroke-width="1.3"/>')
    s.append(f'<circle cx="{C}" cy="{C}" r="28" fill="none" stroke="{INK}" stroke-width="0.8"/>')
    for i in range(24):  # the stone ring's carved beads
        x, y = pol(29.6, i * 15 + 7.5)
        s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.9" fill="{INK}"/>')
    s.append(f'<circle cx="{C}" cy="{C}" r="8" fill="{PAPER}" stroke="{PAPER}" stroke-width="0.8"/>')
    s.append(f'<circle cx="{C}" cy="{C}" r="5" fill="{RED}" stroke="{INK}" stroke-width="1"/>')
    return "".join(s)


# ---------------------------------------------------------------- B. La croisée d'ogives, seen from below
def vault():
    a, b = 29, 79; m = C
    s = [f'<defs><clipPath id="vR"><path d="M{b},{a}L{b},{b}L{m},{m}Z"/></clipPath>'
         f'<clipPath id="vB"><path d="M{a},{b}L{b},{b}L{m},{m}Z"/></clipPath></defs>']
    s.append(f'<rect x="{a}" y="{a}" width="{b - a}" height="{b - a}" fill="{PAPER}"/>')
    s.append(hatch("vR", a, a, b, b, 1.7, 0))
    s.append(hatch("vB", a, a, b, b, 1.25, 0))
    # stone courses of the webs, parallel to the wall ribs
    for t in range(1, 5):
        d = t * 5.0
        s.append(f'<path d="M{a + d},{a + d}L{b - d},{a + d}M{a + d},{a + d}L{a + d},{b - d}M{b - d},{a + d}L{b - d},{b - d}M{a + d},{b - d}L{b - d},{b - d}" stroke="{INK}" stroke-width="0.5" fill="none"/>')
    s.append(f'<rect x="{a}" y="{a}" width="{b - a}" height="{b - a}" fill="none" stroke="{INK}" stroke-width="2.6"/>')
    s.append(f'<rect x="{a + 2.6}" y="{a + 2.6}" width="{b - a - 5.2}" height="{b - a - 5.2}" fill="none" stroke="{INK}" stroke-width="0.7"/>')
    # diagonal ribs, drawn as a moulding: two lines and a fillet
    for x0, y0, x1, y1 in ((a, a, b, b), (b, a, a, b)):
        s.append(f'<path d="M{x0},{y0}L{x1},{y1}" stroke="{INK}" stroke-width="3.4"/>')
        s.append(f'<path d="M{x0},{y0}L{x1},{y1}" stroke="{PAPER}" stroke-width="1.1"/>')
    s.append(f'<circle cx="{m}" cy="{m}" r="6.2" fill="{RED}" stroke="{INK}" stroke-width="1.3"/>')
    for k in range(4):
        x, y = pol(3.2, k * 90 + 45)
        s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.3" fill="{PAPER}" opacity="0.85"/>')
    return "".join(s)


# ---------------------------------------------------------------- C. L'arc-boutant (section)
# Centre and scale of C: the smallest circle around the drawing (ground line, cornice, pinnacle tip) is centred
# on (54.25, 53.25) with radius 44.6; scaled by 0.76 it stays within the 66-unit safe zone, but for the ground
# line's two ends, which a round mask may clip.
BT_C, BT_S = (54.25, 53.25), 0.76


def buttress():
    s = [f'<g transform="translate(54 54) scale({BT_S}) translate({-BT_C[0]} {-BT_C[1]})">', '<defs><clipPath id="bP"><path d="M73,86L73,50L80,50L80,86Z"/></clipPath>'
         '<clipPath id="bW"><path d="M26,86L26,30L29.5,30L29.5,86Z"/></clipPath>'
         '<clipPath id="bF"><path d="M34,57Q50,64 66,71L66,74Q49,67 34,62Z"/></clipPath></defs>']
    # nave wall with its cornice
    s.append(f'<path d="M26,86L26,32L35,32L35,86" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    s.append(f'<path d="M24,32L37,32L37,29L24,29Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>')
    s.append(hatch("bW", 26, 30, 30, 86, 1.3, 90))
    # the flyer: straight coping, curved intrados, voussoir joints
    s.append(f'<path d="M35,46L66,59L66,74Q48,66 35,60Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    for t in (0.2, 0.4, 0.6, 0.8):
        x = 35 + 31 * t; yt = 46 + 13 * t; yb = 60 + 14 * t - 4.2 * math.sin(math.pi * t)
        s.append(f'<path d="M{x:.2f},{yt:.2f}L{x + 1.3:.2f},{yb:.2f}" stroke="{INK}" stroke-width="0.7"/>')
    s.append(f'<path d="M35,50.5L66,63.5" stroke="{INK}" stroke-width="0.6"/>')
    s.append(hatch("bF", 30, 50, 70, 80, 1.4, 45))
    # pier and pinnacle
    s.append(f'<path d="M66,86L66,48L80,48L80,86" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    s.append(hatch("bP", 72, 48, 80, 86, 1.3, 90))
    for y in (56, 64, 72, 80):
        s.append(f'<path d="M66,{y}L80,{y}" stroke="{INK}" stroke-width="0.6"/>')
    s.append(f'<path d="M64.5,48L81.5,48L81.5,45L64.5,45Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>')
    s.append(f'<path d="M67,45L67,38L79,38L79,45" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>')
    s.append(f'<path d="{pointed(69.5, 76.5, 43)}" fill="{INK}"/><path d="M69.5,43L69.5,45L76.5,45L76.5,43Z" fill="{INK}"/>')
    s.append(f'<path d="M66,38L73,19L80,38Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.6" stroke-linejoin="round"/>')
    s.append(f'<path d="M73,19L80,38L75.5,38Z" fill="{INK}" opacity="0.35"/>')
    for y in (25, 30.5, 36):  # crockets climbing the pinnacle
        x = 73 + (y - 19) * 7 / 19
        s.append(f'<path d="M{x:.2f},{y:.2f}q2.2,-0.6 1.6,-2.4" stroke="{INK}" stroke-width="1" fill="none" stroke-linecap="round"/>')
        s.append(f'<path d="M{146 - x:.2f},{y:.2f}q-2.2,-0.6 -1.6,-2.4" stroke="{INK}" stroke-width="1" fill="none" stroke-linecap="round"/>')
    s.append(f'<path d="M73,19.5L71.2,16.5L73,12.8L74.8,16.5Z" fill="{INK}" stroke="{INK}" stroke-width="0.7"/>')
    s.append(f'<path d="M24,86L84,86" stroke="{INK}" stroke-width="2"/>')
    s.append("</g>")
    return "".join(s)


# ---------------------------------------------------------------- D. La façade (west front of a cathedral)
def facade():
    s = ['<g transform="translate(54 55) scale(0.8) translate(-54 -57)">']
    # towers and centre
    s.append(f'<path d="M24,88L24,26L42,26L42,88Z M66,88L66,26L84,26L84,88Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    s.append(f'<path d="M42,88L42,44L66,44L66,88Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    # balustrades at the top of the towers and the centre gallery
    for x0 in (24, 66):
        s.append(f'<path d="M{x0 - 1},26L{x0 + 19},26L{x0 + 19},23L{x0 - 1},23Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>')
        for k in range(6):
            s.append(f'<path d="M{x0 + 1.5 + k * 3.2:.2f},23.4L{x0 + 1.5 + k * 3.2:.2f},25.6" stroke="{INK}" stroke-width="0.7"/>')
    s.append(f'<path d="M42,44L42,40L66,40L66,44" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>')
    for k in range(8):
        s.append(f'<path d="{pointed(43 + k * 2.8, 45.2 + k * 2.8, 44)}" stroke="{INK}" stroke-width="0.6" fill="none"/>')
    # belfry lancets
    for x0 in (24, 66):
        for xl in (x0 + 3.5, x0 + 10.5):
            s.append(f'<path d="{pointed(xl, xl + 4, 34)}L{xl + 4},48L{xl},48Z" fill="{INK}"/>')
    # string courses and the gallery of kings
    s.append(f'<path d="M24,52L84,52M24,64L84,64M24,70L84,70" stroke="{INK}" stroke-width="0.9"/>')
    for k in range(20):
        x = 25 + k * 3
        s.append(f'<path d="{pointed(x, x + 2.2, 69.2)}L{x + 2.2},69.4L{x},69.4Z" fill="{INK}" opacity="0.85"/>')
    # the rose
    s.append(f'<circle cx="54" cy="56" r="8.8" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>')
    s.append(f'<circle cx="54" cy="56" r="7.2" fill="{INK}"/>')
    for i in range(12):
        p, q = pol(2.4, i * 30, (54, 56)), pol(7.2, i * 30, (54, 56))
        s.append(f'<path d="M{p[0]:.2f},{p[1]:.2f}L{q[0]:.2f},{q[1]:.2f}" stroke="{PAPER}" stroke-width="0.8"/>')
    s.append(f'<circle cx="54" cy="56" r="2.4" fill="{RED}"/>')
    # portals
    for x1, x2, y in ((27, 39, 79), (69, 81, 79), (46, 62, 78)):
        s.append(f'<path d="{pointed(x1, x2, y)}L{x2},88L{x1},88Z" fill="{INK}"/>')
        s.append(f'<path d="{pointed(x1 - 1.6, x2 + 1.6, y)}" stroke="{INK}" stroke-width="0.8" fill="none"/>')
    s.append(f'<path d="M18,88L90,88" stroke="{INK}" stroke-width="2"/>')
    s.append('</g>')
    return "".join(s)


# ---------------------------------------------------------------- E. Le chapiteau à crochets
def capital():
    s = ['<g transform="translate(54 54) scale(0.86) translate(-54 -58)">', '<defs><clipPath id="cR"><path d="M54,70L62,70Q63,52 71,41L54,41Z"/></clipPath>'
         '<clipPath id="cS"><path d="M56,74L62,74L62,92L56,92Z"/></clipPath></defs>']
    # shaft and astragal
    s.append(f'<path d="M46,92L46,73L62,73L62,92" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    s.append(hatch("cS", 56, 74, 62, 92, 1.2, 90))
    s.append(f'<rect x="44" y="69" width="20" height="4.2" rx="2" fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>')
    # the bell (corbeille), flaring out under the abacus
    s.append(f'<path d="M46,69Q45,52 37,41L71,41Q63,52 62,69Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    s.append(hatch("cR", 54, 40, 72, 70, 1.5, 70))
    # leaf stems running up to the crockets
    for d in (f"M48.5,68Q48,54 39.5,43.5", f"M59.5,68Q60,54 68.5,43.5", "M54,68L54,47"):
        s.append(f'<path d="{d}" stroke="{INK}" stroke-width="1.1" fill="none"/>')
    # crockets: curled buds at the corners and in the middle
    for cx, cy, sgn, r in ((38, 43, -1, 4.6), (70, 43, 1, 4.6), (54, 45.5, 1, 3.2)):
        s.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>')
        s.append(f'<path d="M{cx - r * 0.55 * sgn:.2f},{cy + r * 0.2:.2f}q{r * 0.3 * sgn:.2f},{-r * 0.7:.2f} {r * 0.75 * sgn:.2f},{-r * 0.35:.2f}q{r * 0.2 * sgn:.2f},{r * 0.35:.2f} {-r * 0.25 * sgn:.2f},{r * 0.5:.2f}" stroke="{INK}" stroke-width="1" fill="none"/>')
        s.append(f'<path d="M{cx + r * 0.1 * sgn:.2f},{cy + r * 0.25:.2f}m0,0a{r * 0.55:.2f},{r * 0.55:.2f} 0 0 {1 if sgn > 0 else 0} {r * 0.7 * sgn:.2f},{r * 0.4:.2f}" stroke="{INK}" stroke-width="0.6" fill="none" opacity="0.8"/>')
    # abacus (tailloir) with its chamfer; the red is the abacus' fillet
    s.append(f'<path d="M30,38L78,38L78,31L30,31Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
    s.append(f'<path d="M30,34.6L78,34.6" stroke="{INK}" stroke-width="0.8"/>')
    s.append(f'<path d="M31,38L77,38L75.5,40.6L32.5,40.6Z" fill="{RED}" stroke="{INK}" stroke-width="0.9"/>')
    s.append(f'<path d="M66,31.6L66,34M70,31.6L70,34M74,31.6L74,34M66,35.2L66,37.6M70,35.2L70,37.6M74,35.2L74,37.6" stroke="{INK}" stroke-width="0.5"/>')
    s.append("</g>")
    return "".join(s)


# ---------------------------------------------------------------- G. La cathédrale idéale (side elevation)
def ideal():
    s = ['<g transform="translate(54 57) scale(0.8) translate(-54 -50)">']
    g = 82
    body = []
    body.append("M22,%d L22,48 L34,48 L34,%d Z" % (g, g))                       # west towers (one seen from the side)
    body.append("M34,%d L34,62 L48,62 L48,%d Z" % (g, g))                       # nave
    body.append("M34,62 L41,53 L48,62 Z")                                       # nave roof
    body.append("M48,%d L48,50 L60,50 L60,%d Z" % (g, g))                       # transept and crossing tower base
    body.append("M60,%d L60,62 L76,62 L76,%d Z" % (g, g))                       # choir
    body.append("M60,62 L68,53 L76,62 Z")
    body.append("M76,%d L76,62 A9,9 0 0 1 85,71 L85,%d Z" % (g, g))           # apse
    s.append(f'<path d="{" ".join(body)}" fill="{INK}"/>')
    # spires: west pair, transept pair, crossing (tallest), and two at the choir's ends
    for x, base, top, w in ((25, 48, 22, 3.2), (31, 48, 24, 3.2), (49.5, 50, 30, 2.4), (58.5, 50, 30, 2.4), (54, 46, 13, 3.6), (63, 62, 40, 1.8), (73, 62, 40, 1.8)):
        s.append(f'<path d="M{x - w},{base}L{x},{top}L{x + w},{base}Z" fill="{INK}"/>')
    s.append(f'<path d="M50.4,46L57.6,46L57.6,50L50.4,50Z" fill="{INK}"/>')
    # windows as paper: lancets on the towers, clerestory, rose on the transept
    def lancet(x, y, w, h):
        r = w
        return f"M{x},{y + h}L{x},{y}A{r},{r} 0 0 1 {x + w / 2:.2f},{y - w * 0.87:.2f}A{r},{r} 0 0 1 {x + w},{y}L{x + w},{y + h}Z"
    win = [lancet(24.5, 54, 2.6, 7), lancet(29, 54, 2.6, 7), lancet(25.5, 68, 5, 10)]
    win += [lancet(36 + k * 4, 67, 2, 7) for k in range(3)] + [lancet(62 + k * 4, 67, 2, 7) for k in range(4)]
    win += [lancet(51, 70, 2.4, 9), lancet(55.6, 70, 2.4, 9), lancet(78, 70, 2, 7)]
    s.append(f'<path d="{" ".join(win)}" fill="{PAPER}"/>')
    s.append(f'<circle cx="54" cy="59" r="3.4" fill="{PAPER}"/><circle cx="54" cy="59" r="1.4" fill="{RED}"/>')
    # flying buttresses along the nave and choir
    for x in (36, 42, 62, 68, 74):
        s.append(f'<path d="M{x},62 q2.5,0.5 3,6" stroke="{PAPER}" stroke-width="0.7" fill="none"/>')
    s.append(f'<path d="M54,13 L54,8 M52.2,10 L55.8,10" stroke="{RED}" stroke-width="1.2"/>')
    s.append(f'<path d="M16,{g + 0.8}L92,{g + 0.8}" stroke="{INK}" stroke-width="1.6"/>')
    s.append("</g>")
    return "".join(s)


# ---------------------------------------------------------------- F. the current icon, for comparison
def current():
    return (f'<path d="M36,84 L36,60 A36,36 0 0,1 54,28.8 A36,36 0 0,1 72,60 L72,84" stroke="{INK}" stroke-width="5.5" fill="none"/>'
            f'<path d="M30,84 L78,84" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M49.2,22 L58.8,22 L57,35 L51,35 Z" fill="{RED}"/>')


ICONS = [("rose", rose), ("vault", vault), ("buttress", buttress), ("facade", facade), ("capital", capital), ("ideal", ideal), ("current", current)]

def to_vector(svg, mono=False):
    """Turn one of these drawings (paths, clip paths, one translate/scale group) into an Android VectorDrawable.
    mono: the themed-icon layer, where only the alpha counts: paper fills (used to hide what is behind) are dropped."""
    import re
    clips = dict(re.findall(r'<clipPath id="(\w+)"><path d="([^"]+)"/></clipPath>', svg))
    out = []
    g = re.search(r'translate\(([\d.]+) ([\d.]+)\) scale\(([\d.]+)\) translate\((-?[\d.]+) (-?[\d.]+)\)', svg)
    if g:
        tx, ty, k, ox, oy = map(float, g.groups())
        out.append(f'  <group android:scaleX="{k}" android:scaleY="{k}" android:translateX="{tx + k * ox:.3f}" android:translateY="{ty + k * oy:.3f}">')
    for el in re.findall(r'<path [^>]*/>', re.sub(r'<defs>.*?</defs>', '', svg)):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', el))
        fill, stroke = a.get("fill"), a.get("stroke")
        if mono and fill == PAPER: fill = None
        if fill == "none": fill = None
        if fill is None and stroke is None and "stroke-width" not in a: fill = INK  # SVG default fill is black
        attrs = [f'android:pathData="{a["d"]}"']
        if fill: attrs.append(f'android:fillColor="{fill}"')
        if stroke: attrs += [f'android:strokeColor="{stroke}"', f'android:strokeWidth="{a.get("stroke-width", "1")}"']
        if "opacity" in a: attrs.append(f'android:fillAlpha="{a["opacity"]}"')
        if a.get("stroke-linecap") == "round": attrs.append('android:strokeLineCap="round"')
        if a.get("stroke-linejoin") == "round": attrs.append('android:strokeLineJoin="round"')
        if not fill and not stroke: continue
        path = "<path " + " ".join(attrs) + "/>"
        cid = re.search(r'url\(#(\w+)\)', a.get("clip-path", ""))
        if cid:  # a clip path applies to its whole group: one group per hatched area
            out.append(f'    <group><clip-path android:pathData="{clips[cid.group(1)]}"/>{path}</group>')
        else:
            out.append("    " + path)
    if g: out.append("  </group>")
    return ("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n"
            "<!-- Generated by tools/icon/make_icons.py (C, the flying buttress): do not edit by hand. -->\n"
            '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '        android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
            + "\n".join(out) + "\n</vector>\n")


if __name__ == "__main__":
    out = sys.argv[1]
    # the proposals page: C inline (viewBox on the visible 72 units), the engraved proposals as vld/*.page.png
    page = open(f"{__file__.rsplit('/', 1)[0]}/page.template.html").read()
    c = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="18 18 72 72"><rect width="108" height="108" fill="{PAPER}"/>{buttress()}</svg>'
    open(f"{out}/icons.html", "w").write(page.replace("%%C_SVG%%", c))
    if len(sys.argv) > 2:  # RES_DIR: write the chosen icon (C) as the app's launcher foreground and monochrome layer
        res = sys.argv[2]
        open(f"{res}/drawable/ic_launcher_foreground.xml", "w").write(to_vector(buttress()))
        open(f"{res}/drawable/ic_launcher_monochrome.xml", "w").write(to_vector(buttress(), mono=True))
