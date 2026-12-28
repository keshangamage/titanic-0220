"""The operators' bedroom. Known from the plan alone: the places are measured, the shapes are typical of 1912 and our own."""
import math

import numpy as np

from rooms import common as c
from rooms.wireless_kit import B, E, M, knurl, lathe, out, panel_face, plinth, ring

fine = {'light': 'fine'}
BLUE, LINEN, WOOL, CHINA = 'cloth_blue', 'cloth_linen', 'cloth_blanket', 'paint_china'


def weave(V, nu, nv):
    """Metres along a grid of nv + 1 rows of nu + 1 points, one (u, v) per face corner, without a seam: the cloth runs on
    over its folds, and neighbours share their vertices."""
    G = np.asarray(V[:(nu + 1) * (nv + 1)], float).reshape(nv + 1, nu + 1, 3)
    long = lambda a, axis: np.concatenate([np.zeros((1, G.shape[1 - axis]) if axis == 0 else (G.shape[0], 1)),
                                           np.cumsum(np.linalg.norm(np.diff(a, axis=axis), axis=2), axis=axis)], axis=axis)
    U = np.broadcast_to(long(G, 1).mean(0), G.shape[:2])
    W = np.broadcast_to(long(G, 0).mean(1)[:, None], G.shape[:2])
    return np.column_stack([U.ravel(), W.ravel()])


def soft(x, z, height, mat, nx=24, nz=10, skirt=0.0, light='fine'):
    """A cloth surface over x and z ranges, y given by height(u, v) with u, v from 0 to 1. skirt: how far its edge hangs."""
    V, F = [], []
    us, vs = np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1)
    for v in vs:
        for u in us:
            V.append((x[0] + (x[1] - x[0]) * u, height(u, v), z[0] + (z[1] - z[0]) * v))
    n, T = nx + 1, weave(V, nx, nz)
    for j in range(nz):
        for i in range(nx):
            F.append([(j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1, j * n + i])
    if skirt:
        rim = [i for i in range(n)] + [j * n + nx for j in range(1, nz + 1)] + [nz * n + i for i in range(nx - 1, -1, -1)] + [j * n for j in range(nz - 1, 0, -1)]
        at = len(V)
        V += [(V[i][0], V[i][1] - skirt, V[i][2]) for i in rim]
        m = len(rim)
        mid = T[:n * (nz + 1)].mean(0)
        T = np.vstack([T, [T[i] + skirt * np.sign(T[i] - mid) * [i % n in (0, nx), i // n in (0, nz)] for i in rim]])
        F += [[at + (q + 1) % m, at + q, rim[q], rim[(q + 1) % m]] for q in range(m)]
    c.mesh(V, F, mat, uv=[T[q] for f in F for q in f], light=light, angle=75)


def wave(seed, n=5):
    """A smooth random function of two variables, about -1 to 1."""
    rnd = np.random.default_rng(seed)
    K = [(rnd.uniform(2, 9), rnd.uniform(1, 6), rnd.uniform(0, 6.3), rnd.uniform(.4, 1)) for _ in range(n)]
    s = sum(k[3] for k in K)
    return lambda u, v: sum(a * math.sin(p * u + q * v * (1 if i % 2 else -1) + f) for i, (p, q, f, a) in enumerate(K)) / s


def pillow(x, z, y, seed=0, light='fine'):
    w = wave(seed)
    puff = lambda u, v: max(0.0, (1 - abs(2 * u - 1) ** 3.2) * (1 - abs(2 * v - 1) ** 3.2)) ** .5
    soft(x, z, lambda u, v: y + .015 + .085 * puff(u, v) * (1 + .12 * w(u, v)) - .018 * math.exp(-((u - .5) ** 2 + (v - .5) ** 2) / .05), LINEN, 16, 12, .02, light)


def berths():
    """Two berths, one above the other, over drawers. Local x 0 to 1.85 from the wardrobe to the after wall, back at z = 0, 0.62 deep."""
    L, D = 1.85, .60
    for y0, open_ in ((.42, True), (1.36, False)):
        c.box((0, L), (y0 - .02, y0 + .02), (0, D), M, bevel=.004, light='map')
        # lee board with a moulded top, lower in the middle so that one can climb in
        P = [(0, y0 + .24), (.30, y0 + .24), (.42, y0 + .15), (L - .42, y0 + .15), (L - .30, y0 + .24), (L, y0 + .24)]
        P = [(x, y) for x, y in c.curve([(x, y, 0) for x, y in P], 5)[:, :2]]
        n = len(P)
        for z, s in ((D, 1), (D - .026, -1)):
            V = [(x, y0 - .02, z) for x, _ in P] + [(x, y, z) for x, y in P]
            F = [[i, i + 1, n + i + 1, n + i][::s] for i in range(n - 1)]
            c.mesh(V, F, M, uv=[V[q][:2] for f in F for q in f], light='map')
        c.tube([(x, y, D - .013) for x, y in P], .017, M, seg=10, light='fine')
        c.box((0, L), (y0 - .035, y0 - .012), (D - .02, D + .012), M, bevel=.005, light='map')
        # mattress, sheet, pillow, blanket
        w = wave(3 if open_ else 8)
        edge = lambda u, v: .03 * (max(0, abs(2 * v - 1) - .82) / .18) ** 2 + .02 * (max(0, abs(2 * u - 1) - .95) / .05) ** 2
        soft((.01, L - .01), (.01, D - .035), lambda u, v: y0 + .135 - edge(u, v) + .003 * w(u, v), LINEN, 22, 8, .09)
        pillow((L - .47, L - .05), (.05, D - .08), y0 + .13, 1 if open_ else 2)
        if open_:                                                          # thrown back by someone who got up in a hurry
            w2 = wave(12, 7)

            def fold(u, v):
                pile = math.exp(-((u - .62 - .10 * math.sin(3 * v)) / .16) ** 2)
                return y0 + .150 - .5 * edge(u, v) + .012 * w2(u * 1.3, v) + .075 * pile * (1 + .45 * w2(u * 2.2, v * 1.7)) + .012 * abs(w2(3 * u, 2 * v))
            soft((.02, 1.10), (.005, D - .030), fold, WOOL, 34, 14, .035)
            soft((.96, 1.24), (.02, D - .05), lambda u, v: y0 + .152 + .035 * math.sin(math.pi * u) + .010 * w2(u, 2 * v), LINEN, 10, 12, .02)
        else:
            soft((.02, 1.36), (.005, D - .030), lambda u, v: y0 + .149 - .6 * edge(u, v) + .004 * w(2 * u, v), WOOL, 20, 8, .03)
            soft((1.16, 1.38), (.004, D - .029), lambda u, v: y0 + .156 - .6 * edge(.5, v) + .004 * w(u, 2 * v), LINEN, 6, 8, .02)
    # drawers below, and the kicking board
    c.box((0, L), (.08, .41), (0, D - .02), M, bevel=.003, drop='z- y+', light='map')
    c.box((.0, L), (-.01, .085), (0, D - .07), M, bevel=0, drop='z- y+', light='map')
    for i in range(2):
        a, b = .02 + i * L / 2, L / 2 * (i + 1) - .02
        c.box((a, b), (.105, .385), (D - .022, D - .004), M, bevel=.005, drop='z-', light='map')
        ring(a + .035, b - .035, .135, .355, D - .004, [(0, -.003), (0, .003), (.004, .005), (.010, .001), (.010, -.003)], M, 'map')
        for q in (.25, .75):
            pull(a + (b - a) * q, .245, D - .004)
    # end post, and brass rails with the curtains drawn back
    for x in (.0, L - .035):
        c.box((x, x + .035), (0, 2.12), (D - .035, D + .005), M, bevel=.005, drop='y-', light='map')
    c.box((0, L), (2.10, 2.15), (D - .045, D + .015), M, bevel=.007, light='map')
    for y0, y1 in ((.60, 1.30), (1.56, 2.06)):
        y = y1 - .02
        c.tube([(.035, y, D - .055), (L - .035, y, D - .055)], .0065, B, seg=10, light='fine')
        for a, b, f in ((.045, .24, 6), (L - .22, L - .045, 5)):
            drape(a, b, y0, y - .010, D - .055, f, seed=int(y0 * 10 + a * 7))
            for q in range(f + 1):
                x = a + (b - a) * q / f
                c.tube([(x, y + .011 * math.cos(t), D - .055 + .011 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], .0016, B, seg=5, closed=True, light='fine')


def drape(x0, x1, y0, y1, z, folds, seed=0):
    """A gathered curtain hanging from y1 to y0."""
    rnd = np.random.default_rng(seed)
    n = folds * 8
    ys = np.linspace(y1, y0, 6)
    V, ph = [], rnd.uniform(-.5, .5, folds + 1)
    for j, y in enumerate(ys):
        g = j / 5
        for i in range(n + 1):
            u = i / n
            k = min(folds, int(u * folds))
            a = 2 * math.pi * folds * u
            V.append((x0 + (x1 - x0) * u + .010 * math.sin(a * .5 + ph[k]) * g, y + (.006 * math.cos(a) if j == 5 else 0), z + (.014 + .012 * g) * math.sin(a) + .004 * math.sin(2 * a + ph[k]) * g))
    m = n + 1
    F = [[(j + 1) * m + i, (j + 1) * m + i + 1, j * m + i + 1, j * m + i] for j in range(5) for i in range(n)]
    T = weave(V, n, 5)
    for back in (False, True):
        G = [f[::-1] for f in F] if back else F
        c.mesh([(x, y, z - .002 * back) for x, y, z in V], G, BLUE, uv=[T[q] for f in G for q in f], light='fine', angle=100)


def pull(x, y, z):
    """A brass drop ring on a plate."""
    with out(x, y, z):
        lathe([(.020, 0), (.020, .002), (.016, .004), (.007, .005), (.006, .012), (0, .013)], B, seg=14, **fine)
    c.tube([(x + .017 * math.sin(t), y - .017 + .017 * math.cos(t), z + .011) for t in np.linspace(0, 2 * math.pi, 14)[:-1]], .0026, B, seg=5, closed=True, **fine)


def sofa():
    """A cabin sofa along the partition: 1.70 long, 0.57 deep, back at z = 0."""
    L, D = 1.70, .57
    c.box((0, L), (.075, .30), (0, D - .03), M, bevel=.004, drop='z- y+', light='map')
    c.box((0, L), (-.01, .08), (0, D - .09), M, bevel=0, drop='z- y+', light='map')
    with c.frame((0, .080, D - .028)):
        panel_face(L, .215, (1, 1, 1), (1,), M, stile=.06, rail=.045, deep=.007)
    # seat: a sprung cushion with a rolled front edge, tufted
    w = wave(21)
    n = 7

    def dents(u, v, nu, nv):
        """Buttons in a diamond pattern."""
        d = 0.0
        for j in range(nv):
            for i in range(nu + (j % 2)):
                bu, bv = (i + (0 if j % 2 else .5)) / nu, (j + .5) / nv
                d = max(d, math.exp(-(((u - bu) * nu / .30) ** 2 + ((v - bv) * nv / .42) ** 2)))
        return d
    soft((.004, L - .004), (.07, D + .010), lambda u, v: .435 - .055 * max(0, (v - .80) / .20) ** 2.2 - .02 * max(0, (abs(2 * u - 1) - .96) / .04) ** 2 + .004 * w(u, v) - .014 * dents(u, v, n, 3), BLUE, 64, 14, .11)
    # buttoned back, leaning a little, with a wooden cap
    with c.frame((0, .42, .095), (1, 0, 0), (0, 1, -.16)):
        with c.frame((0, 0, 0), (1, 0, 0), (0, 0, 1)):                      # so that soft()'s height comes out at the viewer
            soft((.004, L - .004), (-.44, .0), lambda u, v: .020 + .030 * (1 - abs(2 * v - 1) ** 6) - .026 * dents(u, v, n, 3) + .003 * w(u, v), BLUE, 64, 16, .05)
        for j in range(3):
            for i in range(n + (j % 2)):
                x = L * (i + (0 if j % 2 else .5)) / n
                if .02 < x < L - .02:
                    with out(x, .44 - .44 * (j + .5) / 3, .022):
                        lathe([(.0095, 0), (.008, .004), (0, .006)], BLUE, seg=10, **fine)
    c.box((0, L), (.855, .895), (0, .075), M, bevel=.008, drop='z-', light='map')
    # a round bolster at the after end
    with c.frame((.085, .500, .10), (1, 0, 0), (0, 0, 1)):
        lathe([(0, 0), (.045, .003), (.070, .012), (.078, .035), (.079, .20), (.078, .385), (.070, .408), (.045, .417), (0, .42)], BLUE, seg=28, light='fine', angle=80)
        lathe([(.012, .419), (.009, .425), (0, .427)], B, seg=14, **fine)


def wardrobe():
    """A hanging cupboard with two panelled doors: 0.93 wide, 0.51 deep, 2.12 high. Left foot at the origin."""
    w, h, d = .93, 2.12, .49
    c.box((0, w), (.08, h - .002), (0, d - .02), M, bevel=.003, drop='z- y+ y-', light='map')
    c.box((0, w), (-.01, .085), (0, d - .05), M, bevel=0, drop='z- y+', light='map')
    for x0, x1, side in ((.012, w / 2 - .002, 1), (w / 2 + .002, w - .012, -1)):
        with c.frame((x0, .095, d - .001)):
            panel_face(x1 - x0, h - .16, (1,), (.55, 1), M, stile=.075, rail=.085)
            c.box((0, x1 - x0), (0, h - .16), (-.02, -.0005), M, bevel=0, drop='z- z+', light='map')
            x = x1 - x0 - .036 if side > 0 else .036
            with out(x, .86, 0):
                lathe([(.016, 0), (.016, .003), (.007, .007), (.013, .018), (.011, .024), (0, .026)], B, seg=20, **fine)
            with out(x, .80, 0):
                lathe([(.009, 0), (.009, .0015), (0, .002)], B, seg=14, **fine)
    V, n = [], 5
    prof = [(0, -.055), (.010, -.055), (.016, -.038), (.032, -.016), (.036, 0)]
    for x in (-.0, w):
        V += [(x, h + y, d + a - .02) for a, y in prof]
    c.mesh(V, [[q, n + q, n + q + 1, q + 1] for q in range(n - 1)], M, light='map', angle=40)
    c.quad((0, h, d + .016), (w, h, d + .016), (w, h, 0), (0, h, 0), M, light='map')


def washstand():
    """A folding washstand, let down for use, with a china basin; a mirror over it. 0.48 wide, centred, on a wall."""
    w = .48
    c.box((-w / 2, w / 2), (.62, 1.42), (0, .15), M, bevel=.005, drop='z-', light='map')
    ring(-w / 2, w / 2, .62, 1.42, .15, [(0, 0), (0, .006), (.004, .010), (.030, .010), (.036, .004), (.036, 0)], M, 'map')
    # the leaf that has come down, with the basin in it
    y, d = .80, .32
    outer = [(-w / 2 + .01, .15), (w / 2 - .01, .15), (w / 2 - .01, .15 + d), (-w / 2 + .01, .15 + d)]
    n = 36
    cz, rx, rz = .15 + d * .53, .160, .112
    hole = [(rx * math.sin(2 * math.pi * q / n), cz + rz * math.cos(2 * math.pi * q / n)) for q in range(n)]
    edge = []
    for x, z in hole:                                                       # push each point out to the leaf's border
        dx, dz = x, z - cz
        k = min((w / 2 - .01) / abs(dx) if dx else 9, ((outer[2][1] - cz) / dz if dz > 0 else (.15 - cz) / dz) if dz else 9)
        edge.append((dx * k, cz + dz * k))
    rows = [[(a + (e - a) * t, y, b + (f - b) * t) for (a, b), (e, f) in zip(hole, edge)] for t in (0, .3, .7, 1)]
    c.mesh([q for r in rows for q in r], [[j * n + q, j * n + n + q, j * n + n + (q + 1) % n, j * n + (q + 1) % n] for j in range(3) for q in range(n)], CHINA, light='fine', angle=30)
    bowl = [(1.06, .003), (1.03, .008), (.98, .002), (.93, -.02), (.80, -.075), (.55, -.115), (.22, -.128), (.0, -.13)]
    V, F = [], []
    for s, h in bowl:
        V += [(rx * s * math.sin(2 * math.pi * q / n), y + h, cz + rz * s * math.cos(2 * math.pi * q / n)) for q in range(n)]
    for j in range(len(bowl) - 1):
        F += [[j * n + q, j * n + (q + 1) % n, (j + 1) * n + (q + 1) % n, (j + 1) * n + q] for q in range(n)]
    c.mesh(V, F, CHINA, light='fine', angle=60)
    c.box((-w / 2 + .008, w / 2 - .008), (y - .055, y - .001), (.15 + d - .02, .15 + d + .002), M, bevel=.005, light='map')
    for s in (-1, 1):
        c.box((s * (w / 2 - .009) - .011, s * (w / 2 - .009) + .011), (y - .055, y + .002), (.14, .15 + d), M, bevel=.004, light='map')
        c.tube([(s * (w / 2 - .02), y + .22, .16), (s * (w / 2 - .02), y - .01, .15 + d * .70)], .004, B, seg=8, **fine)
    with c.frame((0, y - .126, cz)):
        lathe([(.018, .0015), (.018, .0025), (.010, .003)], B, seg=16, **fine)
    lathe_under = [(.0, -.150), (.06, -.145), (.13, -.10), (.158, -.02)]
    with c.frame((0, y, cz)):
        lathe(lathe_under, CHINA, seg=30, **fine)
    # tap, soap dish, glass
    c.tube(c.curve([(0, .93, .15), (0, .935, .185), (0, .925, .215), (0, .895, .222)], 5), .0085, B, seg=12, **fine)
    with c.frame((0, .94, .180)):
        lathe([(.006, 0), (.006, .016), (0, .018)], B, seg=12, **fine)
    c.tube([(-.030, .957, .180), (.030, .957, .180)], .0045, B, seg=8, **fine)
    c.box((-w / 2 + .035, w / 2 - .035), (1.005, 1.020), (.12, .21), M, bevel=.004, light='fine')
    with c.frame((-.12, 1.02, .165)):
        lathe([(.026, 0), (.031, .085), (.0295, .085), (.0245, .004), (0, .004)], 'glass_clear', seg=24, **fine)
    with c.frame((.10, 1.02, .165), scale=(1.35, 1, .9)):
        lathe([(.020, 0), (.030, .006), (.036, .018), (.033, .018), (.024, .008), (0, .006)], CHINA, seg=26, **fine)
        lathe([(0, .009), (.021, .010), (.024, .017), (.020, .023), (0, .024)], LINEN, seg=20, **fine)
    ring(-w / 2 + .036, w / 2 - .036, 1.06, 1.384, .15, [(-.003, 0), (-.003, .004), (.004, .006), (.012, .002), (.012, -.002)], M, 'fine')
    c.quad((-w / 2 + .04, 1.064, .1505), (w / 2 - .04, 1.064, .1505), (w / 2 - .04, 1.38, .1505), (-w / 2 + .04, 1.38, .1505), 'metal_mirror', light='fine')
    # cupboard below with the slop can behind a door
    c.box((-w / 2 + .02, w / 2 - .02), (.10, .60), (0, .20), M, bevel=.004, drop='z-', light='map')
    with c.frame((-w / 2 + .035, .115, .2145)):
        panel_face(w - .07, .47, (1,), (1,), M, stile=.05, rail=.055, deep=.007)
        c.box((0, w - .07), (0, .47), (-.016, -.0005), M, bevel=0, drop='z- z+', light='map')
    with out(w / 2 - .06, .36, .2145):
        lathe([(.012, 0), (.012, .002), (.006, .005), (.010, .014), (.008, .019), (0, .020)], B, seg=18, **fine)


def dresser(w=.64, d=.44, h=.80):
    """A small chest with three drawers, centred, on a wall."""
    c.box((-w / 2, w / 2), (.08, h - .03), (0, d - .02), M, bevel=.004, drop='z- y+', light='map')
    c.box((-w / 2 + .01, w / 2 - .01), (-.01, .085), (0, d - .06), M, bevel=0, drop='z- y+', light='map')
    plinth(w, d - .01, h - .030, M, .030, .012, light='map')
    ys = [.095, .325, .555, h - .045]
    for a, b in zip(ys[:-1], ys[1:]):
        c.box((-w / 2 + .02, w / 2 - .02), (a, b - .012), (d - .022, d - .004), M, bevel=.005, drop='z-', light='map')
        for x in (-w * .27, w * .27):
            pull(x, (a + b) / 2, d - .004)


def looking_glass(w=.40, h=.52):
    c.box((-w / 2, w / 2), (-h / 2, h / 2), (0, .010), M, bevel=0, drop='z-', **fine)
    ring(-w / 2 - .004, w / 2 + .004, -h / 2 - .004, h / 2 + .004, .004, [(0, -.004), (0, .014), (.006, .020), (.020, .020), (.030, .012), (.040, .010), (.040, .004)], M, 'map')
    c.quad((-w / 2 + .034, -h / 2 + .034, .0105), (w / 2 - .034, -h / 2 + .034, .0105), (w / 2 - .034, h / 2 - .034, .0105), (-w / 2 + .034, h / 2 - .034, .0105), 'metal_mirror', light='fine')


def carafe():
    """A water bottle with a tumbler turned over its neck."""
    lathe([(0, .003), (.048, .003), (.056, .014), (.060, .045), (.052, .085), (.030, .118), (.020, .132), (.019, .175), (.024, .182)], 'glass_clear', seg=30, **fine)
    lathe([(.052, .015), (.055, .046), (.049, .080), (.032, .108), (0, .108)], 'glass_clear', seg=30, **fine)
    lathe([(.031, .135), (.0265, .215), (0, .217)], 'glass_clear', seg=26, **fine)
    lathe([(.062, 0), (.066, .004), (.062, .006), (0, .006)], B, seg=30, **fine)


def candle():
    """A candle in a brass chamber stick: they had candles ready that night, and did not need them."""
    lathe([(.050, .001), (.062, .012), (.066, .014), (.063, .016), (.048, .006), (.018, .005), (.014, .010), (.0135, .042), (.018, .044), (.018, .047), (.0125, .047)], B, seg=36, **fine)
    c.tube([(.062, .012, 0), (.082, .010, 0), (.094, .022, 0), (.086, .038, 0), (.068, .034, 0), (.060, .016, 0)], .0032, B, seg=8, flat=.6, **fine)
    lathe([(.0108, .040), (.0106, .150), (.0085, .154), (.004, .152), (0, .152)], LINEN, seg=16, **fine)
    c.tube([(0, .151, 0), (.0008, .158, 0), (.003, .163, 0)], .0009, E, seg=5, **fine)


def berth_lamp():
    """A small bracket lamp by the lower berth, on a wall."""
    with out(0, 0, 0):
        lathe([(.034, 0), (.034, .004), (.028, .008), (.012, .012), (0, .013)], B, seg=26, **fine)
    c.tube(c.curve([(0, 0, .010), (0, -.012, .045), (0, .004, .080), (0, .034, .090)], 5), .0055, B, seg=10, **fine)
    with c.frame((0, .030, .090)):
        lathe([(.013, 0), (.020, .006), (.020, .018), (.014, .022)], B, seg=20, **fine)
        lathe([(.026, .014), (.040, .034), (.050, .064), (.058, .088)], 'glow_opal', seg=30, **fine)
        lathe([(.057, .088), (.049, .064), (.039, .034), (.024, .016)], 'glow_opal', seg=30, **fine)
        lathe([(.009, .02), (.014, .04), (.013, .058), (0, .066)], 'glow_bulb', seg=16, **fine)
    knurl_at = (0, -.004, .013)
    with out(*knurl_at):
        knurl(.006, 0, .008, B, 9)
