"""Shell plating, bulwarks, stem and stern gear, anchors, names, propellers and rudder."""
import math

import numpy as np

from . import geo as g
from .dims import *                                                       # noqa: F403

H = "hull"
CENTRE_BLADES = 3


def stations(n):
    """0..1 along the hull, crowded towards both ends."""
    return 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, n))


def spread(n=190):
    s = 0.72 * stations(n) + 0.28 * np.linspace(0, 1, n)
    t = np.linspace(0, .10, 26)[1:] ** 2 * 1.6                      # extra stations round the counter
    return np.sort(np.concatenate([s, t, [2e-5, 1.5e-4, 5e-4, 1 - 5e-4, 1 - 1.5e-4]]))


def shell(mat, rows, light=None, x_range=None):
    """Loft between the stem and stern profiles. rows: list of functions y(x)."""
    s = spread()
    if x_range:
        x = hl.STERN_END + s * (hl.STEM_TOP - hl.STERN_END)
        cut = x_range[0] if x_range[0] > -130 else x_range[1]
        s = s[(x > x_range[0] + .25) & (x < x_range[1] - .25)]
        s = np.append(s, np.nan) if cut == x_range[1] else np.insert(s, 0, np.nan)      # nan: exactly at the break
    P = np.zeros((len(s), len(rows), 3))
    for j, f in enumerate(rows):
        x = np.where(np.isnan(s), 0, -138 + s * 268)
        for _ in range(12):                                   # the ends depend on y, and y on x
            yy = f(x)
            x = hl.stern_x(yy) + s * (hl.stem_x(yy) - hl.stern_x(yy))
            if x_range:
                x = np.where(np.isnan(s), cut, x)
        P[:, j] = np.stack([x, yy, hb(x, yy)], 1)
        if not x_range or x_range[0] < -139:
            P[0, j, 2] = 0
        if not x_range or x_range[1] > 131:
            P[-1, j, 2] = 0
    for sgn in (1, -1):
        Q = P * np.array([1, 1, sgn])
        g.grid(H, mat, Q, lambda c: np.stack([0 * c[:, 0], 0 * c[:, 0], np.full(len(c), float(sgn))], 1), light)


def edge(level=None, d=0.0):
    """Stations along the deck edge or the paint line, matching the shell."""
    s = spread(); x = -138 + s * 268
    for _ in range(12):
        yy = y_arr(level, x, d) if level else paint(x)
        x = hl.stern_x(yy) + s * (hl.stem_x(yy) - hl.stern_x(yy))
    return x


def y_arr(level, x, d=0.0):
    return BASE[level] + d + SHEER(x)


def band(mat, x0, x1, y0, y1, light=None, inset=0.0, step=1.6, out=1, node=H, ny=2, width=None, both=True):
    """Strip of ship's side between two heights, following the hull (or `width(x)`)."""
    xs = np.linspace(x0, x1, max(2, int(abs(x1 - x0) / step) + 1))
    t = np.linspace(0, 1, ny)
    ya, yb = g.height(y0, xs, 0 * xs), g.height(y1, xs, 0 * xs)
    P = np.zeros((len(xs), ny, 3))
    for j, u in enumerate(t):
        yy = ya + (yb - ya) * u
        w = width(xs, yy) if width else hb(xs, np.minimum(yy, hl.TOP - .1))
        P[:, j] = np.stack([xs, yy, np.maximum(w - inset, 0)], 1)
    for sgn in ((1, -1) if both else (1,)):
        g.grid(node, mat, P * np.array([1, 1, sgn]), (0, 0, sgn * out), light)


def fillet(node, mat, corner, dx, dy, r, light=None, width=None, n=7, t=0.12):
    """Rounded web that softens a square corner in the ship's side. corner (x, y); dx, dy = +-1 give the open quadrant."""
    cx, cy = corner[0] + dx * r, corner[1] + dy * r
    a = np.linspace(0, np.pi / 2, n)
    arc = np.stack([cx - dx * r * np.cos(a), cy - dy * r * np.sin(a)], 1)
    pts = np.vstack([[corner], arc])
    for sgn in (1, -1):
        for off, o in ((0, 1), (t, -1)):
            w = width(pts[:, 0], pts[:, 1]) if width else hb(pts[:, 0], pts[:, 1])
            V = np.stack([pts[:, 0], pts[:, 1], (w - off) * sgn], 1)
            F = np.array([[0, k, k + 1] for k in range(1, len(pts) - 1)])
            if g.normals(V, F).sum(0) @ np.array([0, 0, sgn * o]) < 0:
                F = F[:, ::-1]
            uv = (pts - pts.min(0))[F]
            g.raw(node, mat, V, F, uv, g.chart(r, r, light) if light else None)


def cap(node, mat, x0, x1, yy, w=0.2, h=0.09, inset=0.02, width=None, step=2.5, xs=None):
    """Rail along the top of a bulwark."""
    xs = xs if xs is not None else np.linspace(x0, x1, max(2, int(abs(x1 - x0) / step) + 1))
    ys = g.height(yy, xs, 0 * xs)
    b = width(xs, ys) if width else hb(xs, np.minimum(ys, hl.TOP - .1))
    for sgn in (1, -1):
        o, i = (b + inset) * sgn, np.maximum(b + inset - w, 0) * sgn
        ring = [(o, ys - h / 2), (o, ys + h / 2), (i, ys + h / 2), (i, ys - h / 2)]
        P = np.stack([np.stack([xs, yy_, z_], 1) for z_, yy_ in ring], 0)       # (4, n, 3)
        mid = lambda c: c - np.stack([c[:, 0], np.interp(c[:, 0], xs, ys), np.interp(c[:, 0], xs, (o + i) / 2)], 1)
        g.grid(node, mat, P, mid, close=True)


def build():
    # ---------------------------------------------------------------- shell
    low = [0, .06, .16, .32, .55, .85, 1.25, 1.75, 2.4, 3.2, 4.2, 5.4, 6.8, 8.2, 9.4, RED]
    shell("hull_red", [lambda x, v=v: np.full_like(x, v) for v in low])
    frac = np.array([0, .1, .21, .32, .42, .52, .61, .69, .755, .81, .86, .905, .945, .975, 1.0])
    shell("hull_black", [lambda x, k=k: RED + k * (paint(x) - RED) for k in frac], light=0.62)
    # The thin gold line, and the white strake above it at both ends.
    xs = edge(); ys = paint(xs)
    w = hb(xs, ys) + .025
    w[0] = w[-1] = 0
    xs[0] -= .025; xs[-1] += .025
    for sgn in (1, -1):
        g.grid(H, "hull_gold", np.stack([np.stack([xs, ys + d, w * sgn], 1) for d in (-.085, .03)], 1), (0, 0, sgn))
    for rng in ((-140, POOP), (FCSTLE, 132)):
        shell("white", [lambda x, k=k: paint(x) + k * (BASE["B"] + SHEER(x) + .1 - paint(x)) for k in (0, .34, .67, 1)], 0.9, rng)
        ex = edge("B", .1)
        ex = ex[(ex > rng[0]) & (ex < rng[1])]
        ex = np.append(ex, POOP) if rng[0] < -139 else np.insert(ex, 0, FCSTLE)
        cap(H, "white", 0, 0, Y("B", .12), .22, .1, .03, xs=ex)
    # stem bar
    ys = np.linspace(.4, 25.7, 34)
    g.tube(H, "hull_black", [(float(hl.stem_x(v)) - .03, v, 0) for v in ys if RED < v < 24], .09, 6)
    g.tube(H, "hull_red", [(float(hl.stem_x(v)) - .03, v, 0) for v in np.linspace(.3, RED, 16)], .09, 6)
    g.tube(H, "white", [(float(hl.stem_x(v)) - .03, v, 0) for v in (24, 24.9, 25.75)], .09, 6)

    # ---------------------------------------------------------------- well-deck bulwarks and breaks
    for x0, x1 in (WELL_F, WELL_A):
        band("white", x0, x1, Y("C"), Y("C", PAINT), 0.9, inset=.16, out=-1)
        cap("fittings", "metal_dark", x0, x1, Y("C", PAINT + .03), .26, .1, .04)
        for x in np.arange(x0 + 1.2, x1 - .6, 1.83):          # bulwark stays
            for s in (1, -1):
                w = float(hb(x, y("C", x, .6))) - .16
                V = np.array([[x, y("C", x), (w - .55) * s], [x, y("C", x), w * s], [x, y("C", x, PAINT - .1), w * s]])
                g.raw(H, "white", V, [[0, 1, 2]]); g.raw(H, "white", V, [[2, 1, 0]])
    for x, d in ((FCSTLE, -1), (POOP, 1), (SIDE[1], 1), (SIDE[0], -1)):       # rounded breaks in the side
        fillet(H if x in (FCSTLE, POOP) else "superstructure", "white", (x, float(paint(x))), d, 1, 1.45, 0.9)
    for x, d in ((FCSTLE, -1), (POOP, 1)):                    # bulkheads under the breaks
        P = np.stack([np.stack([np.full(9, x), np.full(9, y("C", x, v)), np.linspace(-1, 1, 9) * (float(hb(x, y("C", x, v))) - .02)], 1)
                      for v in (0, .9, 1.9, 2.86)], 1)
        g.grid("superstructure", "white", P, (d, 0, 0), 1.0)

    rudder(); propellers(); anchors(); names()
    # bilge keels, about 300 ft long amidships (E)
    for s in (1, -1):
        xs = np.linspace(-44, 47, 40)
        yb = 1.15 + .0004 * np.abs(xs) ** 1.6
        z = hb(xs, yb)
        t = np.clip(np.minimum(xs + 44, 47 - xs) / 6, .05, 1) * .62
        P = np.stack([np.stack([xs, yb + .05, z * s], 1), np.stack([xs, yb - .43 * t, (z + .9 * t) * s], 1), np.stack([xs, yb - .05, z * s], 1)], 1)
        g.grid(H, "hull_red", P[:, :2], (0, 1, s)); g.grid(H, "hull_red", P[:, 1:], (0, -1, s))


def rudder():
    """Solid-looking cast rudder, 78 ft 8 in high; profile from the side plan."""
    prof = np.array([(1.0, -131.2), (1.6, -132.0), (2.7, -132.9), (4.2, -133.8), (6.0, -134.45), (8.0, -134.75), (9.6, -134.6), (10.4, -134.3),
                     (12, -133.0), (13.6, -132.0), (15.2, -131.2), (16.8, -130.85), (18.1, -130.7)])
    ys = np.linspace(1.0, 18.1, 40)
    aft = np.interp(ys, prof[:, 0], prof[:, 1])
    fwd = np.full_like(ys, -129.5)
    for mat, m in (("hull_red", ys <= RED + .25), ("hull_black", ys >= RED - .25)):
        yy = ys[m].copy()
        yy[-1 if mat == "hull_red" else 0] = RED
        a = np.interp(yy, ys, aft); f = np.interp(yy, ys, fwd)
        c = np.array([0, .12, .4, .75, 1.0])                 # along the chord
        th = np.array([.26, .27, .2, .12, .03])
        for s in (1, -1):
            P = np.stack([np.stack([f + (a - f) * k, yy, np.full_like(yy, t * s)], 1) for k, t in zip(c, th)], 0)
            g.grid(H, mat, P, (0, 0, s))
        P = np.stack([np.stack([a, yy, np.full_like(yy, .03 * s)], 1) for s in (1, -1)], 0)
        g.grid(H, mat, P, (-1, 0, 0))
    g.box(H, "hull_red", (-130.3, 1.0, 0), (1.7, .12, .5))
    for v in np.linspace(3, 15.6, 6):                         # arms and pintles
        m = "hull_red" if v < RED else "hull_black"
        a = np.interp(v, prof[:, 0], prof[:, 1])
        g.box(H, m, ((-129.3 + a * .75 + -129.3 * .25) / 2, v, 0), (abs(a * .75 - 129.3 * .25 + 129.3) + .3, .3, .58))


def blade(node, mat, hub, r0, r1, chord, pitch, ang, thick=.09, rake=.12):
    """One propeller blade: twisted ellipse."""
    n, m = 9, 5
    P = np.zeros((2, n, m, 3))
    for i, t in enumerate(np.linspace(0, 1, n)):
        r = r0 + (r1 - r0) * t
        c = chord * math.sqrt(max(1 - ((t - .52) / .56) ** 2, .02)) / 2
        beta = math.atan2(pitch, 2 * math.pi * max(r, .3))
        for j, u in enumerate(np.linspace(-1, 1, m)):
            th = thick * (1 - u * u) * (1 - .75 * t) + .008
            al = ang + u * c * math.cos(beta) / r
            ax = u * c * math.sin(beta) - rake * r
            for k, s in enumerate((1, -1)):
                P[k, i, j] = (hub[0] + ax * 1 + s * th * math.cos(beta) / 2, hub[1] + r * math.cos(al), hub[2] + r * math.sin(al))
    g.grid(node, mat, P[0], (1, 0, 0), soft=True)
    g.grid(node, mat, P[1], (-1, 0, 0), soft=True)


def propellers():
    """Centre 17 ft, wings 23 ft 6 in, all bronze. Harland & Wolff's notebook gives Titanic's centre screw three
    blades; most books show four, as on Olympic. CENTRE_BLADES is the only thing to change."""
    c = (-126.9, 3.7, 0)
    g.lathe(H, "bronze", (c[0] + .9, c[1], 0), [(.42, 0), (.5, .4), (.52, 1.0), (.44, 1.5), (.2, 1.95), (0.01, 2.05)], (-1, 0, 0), 18, soft=True, cap1=False)
    for k in range(CENTRE_BLADES):
        blade(H, "bronze", c, .4, 2.59, 1.6, 3.4, k * 2 * math.pi / CENTRE_BLADES + .3)
    g.lathe(H, "hull_red", (c[0] + 3.0, c[1], 0), [(1.0, -1.4), (.85, 0), (.62, 1.5), (.52, 2.2)], (-1, 0, 0), 16, soft=True)
    # wings, on bossed-out plating; shafts splay slightly
    for s in (1, -1):
        w = np.array([-120.2, 3.7, 5.94 * s])
        g.lathe(H, "bronze", w + [.75, 0, 0], [(.5, 0), (.62, .5), (.62, 1.2), (.5, 1.75), (.2, 2.3), (.01, 2.42)], (-1, 0, 0), 20, soft=True, cap1=False)
        for k in range(3):
            blade(H, "bronze", w, .5, 3.55, 1.95, 5.2, s * (k * 2 * math.pi / 3 + .5))
        # bossing: a tapering horizontal web that swallows the shaft
        n = 15
        xs = np.linspace(-119.4, -98.0, n)
        P = []
        for i, x in enumerate(xs):
            t = i / (n - 1)
            cy, cz = 3.7 + .5 * t, 5.94 - .3 * t
            root = float(hb(x, cy))
            r = .78 + .18 * math.sin(math.pi * min(1, t * 1.6)) - .1 * t
            r *= math.sqrt(max(1 - ((t - .55) / .46) ** 2, .0)) if t > .55 else 1
            a = np.linspace(-math.pi / 2, math.pi / 2, 9)
            tip = np.stack([np.full(9, x), cy + r * np.sin(a), cz + r * np.cos(a)], 1)
            lo = [x, cy - r * 1.25 - .15, min(root, cz) - .5]; hi = [x, cy + r * 1.25 + .15, min(float(hb(x, cy + r + .1)), cz) - .4]
            P.append(np.vstack([[lo], tip, [hi]]))
        P = np.array(P) * [1, 1, s]
        g.grid(H, "hull_red", P, lambda c, s=s: np.stack([0 * c[:, 0], (c[:, 1] - 3.95), .8 * np.sign(s) * np.ones(len(c))], 1), soft=True)
        end = P[0]
        F = np.array([[0, k, k + 1] for k in range(1, len(end) - 1)])
        if g.normals(end, F).sum(0)[0] > 0:
            F = F[:, ::-1]
        g.raw(H, "hull_red", end, F)


def anchor(node, mat, p, up, out, size=1.0):
    """Stockless bower anchor hanging in its hawse. p crown, `up` along the shank, `out` away from the plating."""
    p, up, out = (np.asarray(q, float) for q in (p, up, out))
    up /= np.linalg.norm(up); side_ = np.cross(up, out); side_ /= np.linalg.norm(side_)
    s = size
    g.beam(node, mat, p, p + up * 2.3 * s, .28 * s, .3 * s, out)
    g.beam(node, mat, p - side_ * .75 * s, p + side_ * .75 * s, .5 * s, .55 * s, out)
    for k in (1, -1):
        a = p + side_ * .78 * s * k
        g.tube(node, mat, [a + out * .05, a + side_ * .22 * k * s + out * .3 * s + up * .5 * s, a + side_ * .3 * k * s + out * .5 * s + up * 1.05 * s,
                           a + side_ * .22 * k * s + out * .55 * s + up * 1.5 * s], np.array([.24, .23, .17, .04]) * s, 6)


def anchors():
    x, yy = 125.1, 20.5
    for s in (1, -1):
        z = float(hb(x, yy)); e = .4
        tx = np.array([2 * e, 0, (float(hb(x + e, yy)) - float(hb(x - e, yy))) * s]); ty = np.array([0, 2 * e, (float(hb(x, yy + e)) - float(hb(x, yy - e))) * s])
        n = np.cross(tx, ty) if s < 0 else np.cross(ty, tx)
        n = n / np.linalg.norm(n)
        n = n if n[2] * s > 0 else -n
        up = ty / np.linalg.norm(ty)
        c = np.array([x, yy, z * s])
        oval = (.66, 1.42)
        g.lathe(H, "hull_black", c - n * .16, [(1.04, 0), (1.02, .3), (.92, .44), (.8, .4), (.7, .05)], n, 26, oval, soft=True, cap1=False)
        g.lathe("fittings", "metal_dark", c - n * .1, [(.72, .0), (.72, .06)], n, 20, oval)
        anchor("fittings", "metal_dark", c - up * 1.72 + n * .3, up, n, .95)
    # centre anchor in its well on the forecastle, with the hawse in the stem
    yd = y("B", 125.0)
    g.beam("fittings", "metal_dark", (121.3, yd + .5, 0), (126.0, yd + .62, 0), .42, .42)
    g.beam("fittings", "metal_dark", (121.4, yd + .45, -1.25), (121.4, yd + .45, 1.25), .75, .7)
    for s in (1, -1):
        g.tube("fittings", "metal_dark", [(121.5, yd + .5, s * 1.15), (122.2, yd + .75, s * 1.5), (123.1, yd + .9, s * 1.55), (123.7, yd + .95, s * 1.4)], [.3, .28, .2, .05], 6)
    v = 23.2
    g.lathe(H, "hull_black", (float(hl.stem_x(v)) - .35, v, 0), [(.55, 0), (.55, .42), (.44, .5), (.34, .44), (.3, .2)], (1, .05, 0), 16, (.8, 1.5), soft=True, cap1=False)


def _text(body, size, font):
    """Outline text as triangles in the xy plane, centred, extruded a little."""
    import bpy
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.font = body, size, font
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.resolution_u = 3
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); T = np.array([t.vertices[:] for t in me.loop_triangles])
    bpy.data.objects.remove(ob)
    if not len(T):
        raise RuntimeError("text produced no triangles")
    return V, T


LETTERS = (113.41, 114.04, 114.65, 115.50, 116.29, 117.05, 117.75)     # centres of T I T A N I C on the starboard bow, metres
CAP = .48                                                               # height of the bow letters (E): about 18 in, scaled off the same photograph


def names():
    """TITANIC on both bows, located against the portholes in the Southampton photograph of 10 April 1912.
    TITANIC / LIVERPOOL on the counter: wording and place documented, size and spacing estimated."""
    import bpy
    from pathlib import Path as P_
    fonts = sorted(P_(bpy.utils.system_resource("DATAFILES", path="fonts")).glob("Inter*"))
    font = bpy.data.fonts.load(str(fonts[0]))
    glyph = {c: _text(c, 1.0, font) for c in set("TITANICLIVERPOOL")}
    unit = np.ptp(glyph["T"][0][:, 1])                                  # cap height at size 1

    def place(c, height, at):
        """at(u, v) -> points; u right, v up, metres, centred on the letter."""
        V, T = glyph[c]
        k = height / unit
        mid = (V[:, :2].min(0) + V[:, :2].max(0)) / 2
        W = at((V[:, 0] - mid[0]) * k, (V[:, 1] - mid[1]) * k)
        return W, T.copy()

    for s in (1, -1):
        for n, c in enumerate("TITANIC"):
            x0 = LETTERS[n if s > 0 else 6 - n]                         # reads left to right from outside on either bow
            def at(u, v):
                x = x0 + u * s
                yy = paint(x) - .80 + v
                return np.stack([x, yy, (hb(x, yy) + .022) * s], 1)
            W, F = place(c, CAP, at)
            if g.normals(W, F).sum(0)[2] * s < 0:
                F = F[:, ::-1]
            g.raw(H, "hull_gold", W, F)
    # round the counter: u runs along the plan curve, v along the plating, which leans outwards
    top = float(paint(-138.2))
    yy = np.linspace(top + .3, top - 2.6, 600)
    slope = np.concatenate([[0], np.cumsum(np.hypot(np.diff(yy), np.diff(hl.stern_x(yy))))]) - np.interp(-top, -yy, np.concatenate([[0], np.cumsum(np.hypot(np.diff(yy), np.diff(hl.stern_x(yy))))]))
    for word, height, pitch, down in (("TITANIC", .50, .92, .62), ("LIVERPOOL", .36, .62, 1.42)):
        for n, c in enumerate(word):
            u0 = (n - (len(word) - 1) / 2) * pitch
            def at(u, v):
                h = np.interp(down - v, slope, yy)
                pts = np.zeros((len(u), 3))
                for q in range(len(u)):                                 # arc length along the waterline through this height
                    xs = float(hl.stern_x(h[q])) + np.linspace(0, 1, 260) ** 2 * 8
                    zs = hb(xs, np.full_like(xs, h[q])); zs[0] = 0
                    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff(zs)))])
                    t = u0 + u[q]
                    pts[q] = np.interp(abs(t), arc, xs), h[q], np.interp(abs(t), arc, zs) * np.sign(t)
                e = .05                                                 # stand proud along the surface normal
                nx = hb(pts[:, 0] + e, h) - hb(pts[:, 0] - e, h); ny = hb(pts[:, 0], h + e) - hb(pts[:, 0], h - e)
                nrm = np.stack([-nx, -ny, 2 * e * np.sign(pts[:, 2] + 1e-9)], 1)
                near = np.abs(pts[:, 2]) < .35                          # on the centreline the profile gives the normal
                dx = (hl.stern_x(h + e) - hl.stern_x(h - e)) / (2 * e)
                nrm[near] = np.stack([-np.ones(near.sum()), dx[near], 0 * dx[near]], 1)
                return pts + nrm / np.linalg.norm(nrm, axis=1)[:, None] * .03
            W, F = place(c, height, at)
            if g.normals(W, F).sum(0)[0] > 0:
                F = F[:, ::-1]
            g.raw(H, "hull_gold", W, F)
