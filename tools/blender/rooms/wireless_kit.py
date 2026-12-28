"""Small parts of 1912 electrical apparatus, and joinery, for the Marconi rooms. Local axes: +x right, +y up, +z to the viewer."""
import math
from pathlib import Path

import numpy as np

from rooms import common as c
from rooms.wireless_dials import FACES, PAPERS, SIZE

HERE = Path(__file__).resolve().parent
UP = (0, 1, 0)
ST = {}                                                          # recorded parts, made once a build


def materials():
    m = c.material
    m('paint_white', '#f3f1ea', rough=.42)
    m('paint_shade', '#a8a293', rough=.6)
    m('paint_ceiling', '#f1efe8', rough=.6)
    m('paint_china', '#f4f2ec', rough=.12)
    m('paint_machine', '#17191d', rough=.24)
    m('paint_green', '#22402f', rough=.34)
    m('paint_zinc', '#8f9696', rough=.5)
    m('wood_mahogany', '#7f583f', rough=.3)
    m('wood_teak', '#946c4a', rough=.44)
    m('grating_teak', '#9a7a55', rough=.7)
    m('lino_floor', '#5e4032', rough=.42)
    m('lino_slate', '#33201f', rough=.26)
    m('rubber_ebonite', '#14120f', rough=.3)
    m('metal_brass', '#cf9f4e', rough=.26, metal=1)
    m('metal_copper', '#cf9068', rough=.3, metal=1)
    m('metal_steel', '#a3a5a6', rough=.34, metal=1)
    m('metal_mirror', '#e3e7e8', rough=.04, metal=1)
    m('metal_lead', '#787c80', rough=.62, metal=1)
    m('cable_black', '#1b1a1b', rough=.7)
    m('cable_green', '#3f5236', rough=.62)
    m('cable_flex', '#b9a67c', rough=.75)
    m('cloth_blue', '#2d3f63', rough=.95)
    m('cloth_linen', '#efebe0', rough=.95)
    m('cloth_blanket', '#8c8f8a', rough=1)
    m('leather_brown', '#5d3a24', rough=.5)
    m('paper_white', '#efe6cd', rough=.9)
    m('dial_faces', '#ffffff', rough=.36, image=HERE / 'wireless_faces.png')
    m('dial_papers', '#ffffff', rough=.9, image=HERE / 'wireless_papers.png')
    m('glass_clear', '#ffffff', rough=.05)
    m('pane_night', '#0b1016', rough=.05)
    m('glow_opal', '#fff3dc', rough=.3, emit='#ffcf94', strength=2.6)
    m('glow_bulb', '#fff0d8', rough=.2, emit='#ffd9a2', strength=7)
    m('glow_pilot', '#ffdca0', rough=.2, emit='#ffb95c', strength=1.6)
    m('glowb_spark', '#ffffff', rough=.2, emit='#dfe9ff', strength=14)


B, E, S, M, T, W = 'metal_brass', 'rubber_ebonite', 'metal_steel', 'wood_mahogany', 'wood_teak', 'paint_white'


# ------------------------------------------------------------------ frames and pictures

def lathe(profile, mat, seg=32, arc=360, light='auto', angle=c.SMOOTH):
    """c.lathe with no more sides than the eye can use: the flats stay within half a millimetre of the circle."""
    r = max(q[0] for q in profile)
    n = math.ceil(math.pi / math.acos(1 - min(.5, .0005 / max(r, 1e-4))))
    c.lathe(profile, mat, seg=max(6, min(seg, n)) if seg > 6 else seg, arc=arc, light=light, angle=angle)


def out(x, y, z, scale=1.0):
    """Local +y points out of a face at the viewer: for lathes that stand on a wall or a panel."""
    return c.frame((x, y, z), (1, 0, 0), (0, 0, 1), scale)


def along(x, y, z, scale=1.0):
    """Local +y points to the viewer's right."""
    return c.frame((x, y, z), (0, -1, 0), (1, 0, 0), scale)


def put(name, x, y, z, face=False, scale=1.0):
    if face:
        c.stamp(ST[name], (x, y, z), (1, 0, 0), (0, 0, 1), scale)
    else:
        c.stamp(ST[name], (x, y, z), scale=scale)


def _cell(name):
    if name in FACES:
        return 'dial_faces', FACES[name]
    return 'dial_papers', PAPERS[name]


def picture(name, x, y, z=0.0, inset=1.5):
    """A drawing on a rectangle facing +z. x, y: ranges."""
    mat, (l, t, r, b) = _cell(name)
    l, t, r, b = l + inset, t + inset, r - inset, b - inset
    uv = [(l / SIZE, 1 - b / SIZE), (r / SIZE, 1 - b / SIZE), (r / SIZE, 1 - t / SIZE), (l / SIZE, 1 - t / SIZE)]
    c.quad((x[0], y[0], z), (x[1], y[0], z), (x[1], y[1], z), (x[0], y[1], z), mat, uv=uv, light='fine')


def sheet(name, x, y, curl=.004, n=5, seed=0, under=False):
    """A loose sheet that lifts a little at its edges. Lies in the x-y plane, facing +z. under: its blank back instead."""
    mat, (l, t, r, b) = _cell(name)
    rnd = np.random.default_rng(seed)
    a, k1, k2 = rnd.uniform(.3, 1), rnd.uniform(-1, 1), rnd.uniform(.2, 1)
    V, uv, F, at = [], [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n
            lift = curl * (a * abs(2 * u - 1) ** 3 + k2 * max(0, (u + v * k1) - .9) ** 2 * 3 + .12)
            V.append((x[0] + (x[1] - x[0]) * u, y[0] + (y[1] - y[0]) * v, lift))
            at.append(((l + 1.5 + (r - l - 3) * u) / SIZE, 1 - (b - 1.5 - (b - t - 3) * v) / SIZE))
    for j in range(n):
        for i in range(n):
            f = [j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i]
            F.append(f)
            uv += [at[q] for q in f]
    if under:
        c.mesh([(x_, y_, z_ - .0003) for x_, y_, z_ in V], [f[::-1] for f in F], 'paper_white', light='fine')
    else:
        c.mesh(V, F, mat, uv=uv, light='fine')


def round_picture(name, r, at=(0, 0, 0), seg=40, crop=.5, hole=0.0):
    """A drawing on a disc facing +z, or on a ring when `hole` is given. crop: radius within the drawing, as a part of its width."""
    mat, (l, t, rr, b) = _cell(name)
    cx, cy, w = (l + rr) / 2, (t + b) / 2, (rr - l) * crop - 1
    q = [2 * math.pi * k / seg for k in range(seg)]
    ring = lambda s: ([(at[0] + s * r * math.cos(a), at[1] + s * r * math.sin(a), at[2]) for a in q],
                      [((cx + s * w * math.cos(a)) / SIZE, 1 - (cy - s * w * math.sin(a)) / SIZE) for a in q])
    # several rings, so that the shade of the rim stays at the rim
    V, uv, steps = [], [], (1, hole) if hole else (1, .93, .6)
    for s in steps:
        a, b = ring(s)
        V, uv = V + a, uv + b
    F = [[j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k] for j in range(len(steps) - 1) for k in range(seg)]
    if not hole:
        F.append([(len(steps) - 1) * seg + k for k in range(seg)])
    c.mesh(V, F, mat, uv=[uv[i] for f in F for i in f], light='fine')


# ------------------------------------------------------------------ small parts

def knurl(r, y0, y1, mat=B, n=22, depth=.07):
    """A nut or knob edge cut with fine ribs, closed above and below, its upper edge broken."""
    V = []
    b = min((y1 - y0) * .18, .001)
    for y, s in ((y0, 1), (y1 - b, 1), (y1, 1 - b / r)):
        for k in range(2 * n):
            q = math.pi * k / n
            rr = r * s * (1 - (depth if k % 2 else 0))
            V.append((rr * math.sin(q), y, rr * math.cos(q)))
    m, F = 2 * n, []
    for j in range(2):
        for k in range(m):
            F.append([j * m + k, j * m + (k + 1) % m, (j + 1) * m + (k + 1) % m, (j + 1) * m + k])
    F += [[2 * m + k for k in range(m)], [k for k in range(m)][::-1]]
    c.mesh(V, F, mat, light='fine', angle=75)


def _terminal():
    lathe([(.0085, 0), (.0085, .002), (.0045, .0026), (.0045, .008), (.0076, .008), (.0076, .0122), (.0042, .0126), (.0042, .0155)], B, seg=9, light='fine', angle=40)
    knurl(.0085, .0155, .0215, n=10)
    lathe([(.0032, .0215), (.0032, .0268), (0, .0284)], B, seg=7, light='fine')


def _screw():
    lathe([(.0043, 0), (.0034, .0014), (0, .0021)], B, seg=8, light='fine')
    c.quad((-.003, .00225, .0004), (.003, .00225, .0004), (.003, .00225, -.0004), (-.003, .00225, -.0004), E, light='fine')


def _bolt():
    lathe([(.014, 0), (.014, .002)], S, seg=14, light='fine')
    lathe([(.0145, .002), (.0145, .009), (.0125, .0105), (0, .0105)], S, seg=6, light='fine')
    lathe([(.005, .0105), (.005, .016), (0, .017)], S, seg=8, light='fine')


def _stud():
    lathe([(.0037, 0), (.003, .0026), (0, .003)], B, seg=8, light='fine')


def _saddle():
    """Clip that holds a cable of 5 mm radius to a wall: facing +y."""
    c.tube([(-.0065, .001, 0), (-.0058, .0075, 0), (0, .0122, 0), (.0058, .0075, 0), (.0065, .001, 0)], .0022, B, seg=5, flat=.4, light='fine')
    for s in (-1, 1):
        c.box((min(s * .006, s * .015), max(s * .006, s * .015)), (0, .0015), (-.004, .004), B, bevel=0, drop='y-', light='fine')


def _wing():
    lathe([(.006, 0), (.006, .004), (.004, .008), (0, .009)], B, seg=10, light='fine')
    for s in (-1, 1):
        c.tube([(0, .004, 0), (s * .008, .009, 0), (s * .013, .016, 0)], [.0025, .0042, .003], B, seg=8, flat=.4, light='fine')


def _cleat():
    """Porcelain cleat for a pair of wires, facing +y."""
    c.box((-.02, .02), (0, .014), (-.008, .008), 'paint_china', bevel=.003, light='fine')
    c.stamp(ST['screw'], (0, .014, 0), scale=1.1)


def parts():
    ST.clear()
    for n, f in (('terminal', _terminal), ('screw', _screw), ('bolt', _bolt), ('stud', _stud), ('saddle', _saddle), ('wing', _wing), ('cleat', _cleat)):
        ST[n] = c.record(f)


def knob(r, h, dial=None, mat=E):
    """Ebonite knob standing along +y: a skirt with an engraved ring, and a grip."""
    lathe([(r * .2, 0), (r, 0), (r, h * .14), (r * .97, h * .2), (r * .5, h * .24), (r * .46, h * .5)], mat, seg=32, light='fine')
    if dial:
        with c.frame((0, h * .215, 0), (1, 0, 0), (0, 0, -1)):
            round_picture(dial, r * .97, hole=.52)
    knurl(r * .58, h * .5, h * .94, mat, n=17, depth=.06)
    lathe([(r * .54, h * .94), (r * .44, h), (0, h)], mat, seg=20, light='fine')
    c.stamp(ST['screw'], (0, h, 0))


def windings(r, y0, y1, n, mat, seg=28, bulge=.5):
    """A layer of round wire side by side, as a turned surface with one ridge a turn."""
    d = (y1 - y0) / n
    P = [(r, y0)]
    for k in range(n):
        P += [(r + d * bulge, y0 + d * (k + .5)), (r, y0 + d * (k + 1))]
    lathe(P, mat, seg=seg, light='fine', angle=100)


def helix(r, y0, y1, turns, wire, mat, seg=6, steps=22, flat=1.0):
    n = int(turns * steps)
    c.tube([(r * math.cos(2 * math.pi * k / steps), y0 + (y1 - y0) * k / n, r * math.sin(2 * math.pi * k / steps)) for k in range(n + 1)], wire, mat, seg=seg, flat=flat, light='fine')


def hang(a, b, drop, n=14, side=(0, 0, 0)):
    """A slack line between two points."""
    a, b, side = np.asarray(a, float), np.asarray(b, float), np.asarray(side, float)
    return [a + (b - a) * t + (np.array([0, -drop, 0]) + side) * 4 * t * (1 - t) for t in np.linspace(0, 1, n)]


def wire(points, r=.0016, mat='cable_black', n=4, seg=6):
    if r < .003 and n == 4:                                              # thin ones: smooth in their course, few sides
        n, seg = 7, 4
    c.tube(c.curve(points, n) if n > 1 else points, r, mat, seg=seg, light='fine')


def twin(points, r=.0016, mat='cable_flex', mat2=None, pitch=.03, n=7):
    """Two silk-covered strands twisted together along a path."""
    P = c.curve(points, n)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    m = max(6, int(s[-1] / pitch * 4.5))
    t = np.linspace(0, s[-1], m)
    Q = np.column_stack([np.interp(t, s, P[:, k]) for k in range(3)])
    D = np.gradient(Q, axis=0)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    u = np.cross(D, [.31, .22, .92])
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(D, u)
    a = (2 * math.pi * t / pitch)[:, None]
    w = (np.cos(a) * u + np.sin(a) * v) * r * .95
    c.tube(Q + w, r, mat, seg=4, light='fine')
    c.tube(Q - w, r, mat2 or mat, seg=4, light='fine')


def run(points, r=.006, mat='metal_lead', every=.24, face=(0, 0, 1), corner=.03, clip='saddle'):
    """A cable or pipe clipped to a wall, with rounded corners. The wall's outward direction is `face`; points lie on the wall."""
    P, f = [np.asarray(p, float) for p in points], np.asarray(face, float)
    path = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]
        k = min(corner, np.linalg.norm(a) * .45, np.linalg.norm(b) * .45)
        a, b = P[i] + a / np.linalg.norm(a) * k, P[i] + b / np.linalg.norm(b) * k
        path += [(1 - t) ** 2 * a + 2 * t * (1 - t) * P[i] + t * t * b for t in np.linspace(0, 1, 6)]
    path.append(P[-1])
    c.tube([p + f * r * 1.1 for p in path], r, mat, seg=8, light='fine')
    if not every:
        return
    for a, b in zip(P[:-1], P[1:]):
        d = b - a
        L = np.linalg.norm(d)
        n = max(1, round(L / every))
        side = np.cross(d / L, f)
        for k in range(n):
            c.stamp(ST[clip], a + d * (k + .5) / n, right=side, up=f, scale=r / .0055 if clip == 'saddle' else 1)


# ------------------------------------------------------------------ joinery

def ring(x0, x1, y0, y1, z, profile, mat, light='auto'):
    """A moulding round the inside of a rectangle in the x-y plane. profile: (inwards, towards the viewer) points, in either order."""
    P = [(-a, b) for a, b in profile]
    area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    c.sweep(P if area > 0 else P[::-1], [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat, up=(0, 0, 1), closed=True, light=light)


def cabinet(w, h, d, mat, z=0.0, edge=.004, light='auto', drop='z-'):
    """A case standing on y=0, its back at z."""
    c.box((-w / 2, w / 2), (0, h), (z, z + d), mat, bevel=edge, drop=drop, light=light)


def plinth(w, d, y, mat, h=.012, over=.008, z=0.0, light='fine'):
    """A thin board with a rounded edge, under or over a case. Centred on x, its back at z."""
    x, zb, zf = w / 2 + over, z - over * .5, z + d + over
    b = h * .45
    P = [(-b, 0), (0, b), (0, h - b), (-b, h)]
    outline = [(-x, zb), (x, zb), (x, zf), (-x, zf)]
    V, F = [], []
    for a, k in P:
        V += [(px + (a if px > 0 else -a), y + k, pz + (a if pz > (zb + zf) / 2 else -a)) for px, pz in outline]
    for j in range(3):
        for i in range(4):
            q = (i + 1) % 4
            F.append([j * 4 + q, j * 4 + i, (j + 1) * 4 + i, (j + 1) * 4 + q])
    F += [[15, 14, 13, 12], [0, 1, 2, 3]]
    c.mesh(V, F, mat, light=light, angle=30)


def panel_face(w, h, cols, rows, mat, stile=.09, rail=.1, deep=.008, light='map'):
    """Framed panelling w by h in the x-y plane, front at z = 0: stiles and rails, sunk fields and a moulding round each.
    cols, rows: relative sizes of the panels, from the left and from the bottom."""
    cw = (w - stile * (len(cols) + 1)) / sum(cols)
    rh = (h - rail * (len(rows) + 1)) / sum(rows)
    xs, ys = [0], [0]
    for q in cols:
        xs += [xs[-1] + stile, xs[-1] + stile + q * cw]
    for q in rows:
        ys += [ys[-1] + rail, ys[-1] + rail + q * rh]
    xs.append(w)
    ys.append(h)
    for j in range(1, len(ys) - 1, 2):
        for i in range(1, len(xs) - 1, 2):
            a, b, e, f = xs[i], xs[i + 1], ys[j], ys[j + 1]
            c.quad((a, e, -deep), (b, e, -deep), (b, f, -deep), (a, f, -deep), mat, light=light)
            ring(a, b, e, f, 0, [(-.004, -deep), (-.004, .003), (.003, .003), (.007, .001), (.013, -deep + .002), (.013, -deep)], mat, light)
    # the framework in one piece, so that the light runs on over its joints; the grain still follows each bar
    n = len(xs)
    F, uv = [], []
    for j in range(len(ys) - 1):
        for i in range(n - 1):
            if i % 2 and j % 2:
                continue
            f = [j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i]
            F.append(f)
            uv += [(xs[q % n], ys[q // n]) if i % 2 else (ys[q // n], -xs[q % n]) for q in f]
    c.mesh([(x, y, 0) for y in ys for x in xs], F, mat, uv=uv, light=light)
    return xs, ys


def boarding(L, H, mat, pitch=.115, groove=.007, deep=.0015, holes=(), light='map'):
    """Upright matchboarding from x 0 to L and y 0 to H, front at z = 0. holes: (x0, x1, y0, y1).
    One surface from end to end, so that the light on it has no breaks: the grooves slope less than half the limit of the
    unwrapping (50 degrees), or they would cut it into strips. A thin line lies in the bottom of each."""
    n = max(1, round(L / pitch))
    p = L / n
    cut = lambda x, y: any(h[0] < x < h[1] and h[2] < y < h[3] for h in holes)
    ys = sorted({0., H, *[q for h in holes for q in h[2:]]})
    P = [(q, 0.) for q in {0., L, *[q for h in holes for q in h[:2]]}]
    joints = [p * k for k in range(1, n) if not any(h[0] - .012 < p * k < h[1] + .012 for h in holes)]
    for x in joints:
        P += [(x - groove / 2, 0.), (x, -deep), (x + groove / 2, 0.)]
    P.sort()
    _strip(P, ys, mat, cut, light)
    for x in joints:
        ends = [(0., H)] if not cut(x, .5) else [(max(h[3] for h in holes if h[0] < x < h[1]), H)]
        for y0, y1 in ends:
            q = np.linspace(y0, y1, 5)
            V = [(x + s * .0016, y, -deep + .0008) for y in q for s in (-1, 1)]
            c.mesh(V, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(4)], 'paint_shade', light='fine')


def _strip(P, ys, mat, cut, light):
    """A surface through the points (x, z) of P, upright from the lowest to the highest of ys, in one piece."""
    n = len(P)
    F = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(ys) - 1) for i in range(n - 1)
         if not cut((P[i][0] + P[i + 1][0]) / 2, (ys[j] + ys[j + 1]) / 2)]
    V = [(x, y, z) for y in ys for x, z in P]
    c.mesh(V, F, mat, uv=[(V[q][1], -V[q][0]) for f in F for q in f], light=light, angle=25)


def flat_wall(L, H, mat, holes=(), light='map'):
    """A plain wall with openings, in one piece."""
    xs, ys = sorted({0., L, *[q for h in holes for q in h[:2]]}), sorted({0., H, *[q for h in holes for q in h[2:]]})
    _strip([(x, 0.) for x in xs], ys, mat, lambda x, y: any(h[0] < x < h[1] and h[2] < y < h[3] for h in holes), light)


BEADS = [(-.024, 0), (-.024, .006), (-.021, .008)] + [(-.0145 + .0065 * math.cos(q), .008 + .0065 * math.sin(q)) for q in np.linspace(math.pi, 0, 6)] + \
        [(-.0065, .0075), (.0065, .0075)] + [(.0145 + .0065 * math.cos(q), .008 + .0065 * math.sin(q)) for q in np.linspace(math.pi, 0, 6)] + [(.021, .008), (.024, .006), (.024, 0)]


def batten(x, y0, y1, mat=W):
    """The narrow raised strip with two beads that covers a joint of the wall lining."""
    V = [(x + a, y, b) for y in (y0, y1) for a, b in BEADS]
    n = len(BEADS)
    c.mesh(V, [[k, k + 1, n + k + 1, n + k] for k in range(n - 1)], mat, light='map', angle=50)


SKIRT = [(0, 0), (.018, 0), (.018, .105), (.014, .113), (.012, .122), (.006, .128), (0, .13)]
CORNICE = [(0, -.075), (.008, -.075), (.012, -.066), (.02, -.05), (.036, -.032), (.055, -.02), (.062, -.012), (.062, 0)]


def trim(L, y, profile, mat, holes=()):
    """Skirting or cornice along a wall, broken at the openings given. profile: (out of the wall, up)."""
    spans, x = [], 0.0
    for h in sorted(holes):
        spans.append((x, h[0]))
        x = h[1]
    spans.append((x, L))
    n = len(profile)
    for a, b in spans:
        if b - a > .02:
            V = [(px, y + q, p) for px in (a, b) for p, q in profile]
            c.mesh(V, [[k, n + k, n + k + 1, k + 1] for k in range(n - 1)] + [list(range(n)), [n + k for k in range(n)][::-1]], mat, light='map', angle=40)


def frame_round(x0, x1, y1, mat, w=.07, t=.018):
    """An architrave round a door opening, on the face of the wall."""
    P = [(0, -.001), (0, t * .8), (w * .12, t), (w * .55, t), (w * .7, t * .7), (w * .95, t * .55), (w, t * .4), (w, -.001)]
    # travelling up the left side, the wall beyond the frame lies to the left
    c.sweep([(-a, b) for a, b in P], [(x0, 0, 0), (x0, y1, 0), (x1, y1, 0), (x1, 0, 0)], mat, up=(0, 0, 1), light='map', caps=False)


def lining(x0, x1, y1, z0, z1, mat, step=0.0):
    """The inside of a door opening, from z0 (far) to z1 (near)."""
    c.quad((x0, step, z1), (x0, step, z0), (x0, y1, z0), (x0, y1, z1), mat, light='map')
    c.quad((x1, step, z0), (x1, step, z1), (x1, y1, z1), (x1, y1, z0), mat, light='map')
    c.quad((x0, y1, z1), (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), mat, light='map')


def lever_handle(side=1, seg=12, n=5):
    """A brass lever and rose on a door face, the lever pointing along side * x."""
    with out(0, 0, 0):
        lathe([(0, 0), (.026, 0), (.026, .003), (.02, .007), (.011, .009), (.009, .03), (0, .03)], B, seg=24, light='fine')
    P = c.curve([(0, 0, .034), (side * .03, .002, .036), (side * .075, 0, .035), (side * .105, -.006, .032)], n)
    c.tube(P, np.interp(np.linspace(0, 15, len(P)), [0, 5, 12, 15], [.0085, .0078, .007, .0078]), B, seg=seg, flat=.75, light='fine')
    with out(0, -.09, 0):
        lathe([(0, 0), (.012, 0), (.012, .002), (0, .003)], B, seg=16, light='fine')
        c.box((-.0015, .0015), (.0025, .0034), (-.004, .006), E, bevel=0, light='fine')


def door(w, h, t, mat, hinge='left', rows=(.42, 1.0, .3), cols=(1, 1), handle=True, knob_y=1.02):
    """A door leaf hinged at x = 0 on its left edge (or right edge), standing on y = 0, its thickness centred on z = 0."""
    x0 = 0 if hinge == 'left' else -w
    for s in (1, -1):
        with c.frame((x0 if s > 0 else x0 + w, .008, s * t / 2), (s, 0, 0), UP):
            panel_face(w, h - .008, cols, rows, mat, stile=.085, rail=.095)
    a, b = x0, x0 + w
    y0, y1, z0, z1 = .008, h, -t / 2, t / 2
    c.quad((a, y0, z0), (a, y0, z1), (a, y1, z1), (a, y1, z0), mat, light='map')
    c.quad((b, y0, z1), (b, y0, z0), (b, y1, z0), (b, y1, z1), mat, light='map')
    c.quad((a, y1, z1), (b, y1, z1), (b, y1, z0), (a, y1, z0), mat, light='map')
    if handle:
        e = b - .045 if hinge == 'left' else a + .045
        k = -1 if hinge == 'left' else 1
        for s in (1, -1):
            with c.frame((e, knob_y, s * t / 2), (s, 0, 0), UP):
                lever_handle(k * s)
    q = a if hinge == 'left' else b
    for y in (.22, h / 2, h - .2):
        c.tube([(q, y - .045, t / 2 + .004), (q, y + .045, t / 2 + .004)], .006, B, seg=10, light='fine')


def shut_door(w, h, mat, handle_right=True):
    """A closed door seen from one side only, set in its opening: front at z = 0."""
    panel_face(w, h, (1, 1), (.42, 1.0, .3), mat, stile=.085, rail=.095)
    with c.frame((w - .05 if handle_right else .05, 1.02, 0)):
        lever_handle(-1 if handle_right else 1, 8, 3)
