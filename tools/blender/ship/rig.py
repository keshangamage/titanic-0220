"""Railings (node `railings`) and wire rigging (node `rigging`)."""
import numpy as np

from . import geo as g
from . import upper
from .dims import *                                                       # noqa: F403
from .funnels import LEN, at, skin, stay_ring
from .gear import mast_x

R, W = "railings", "rigging"


def rail(pts, h=1.1, bars=4, step=1.55, top="wood", mat="white"):
    """Open rail along a polyline of deck points."""
    p = np.asarray(pts, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(1, round(d[-1] / step))
    s = np.linspace(0, d[-1], n + 1)
    q = np.stack([np.interp(s, d, p[:, k]) for k in range(3)], 1)
    for a in q:
        g.tube(R, mat, [a, a + [0, h, 0]], .024, 4, caps=False)
    keep = [0] + [k for k in range(1, len(p) - 1)] + [len(p) - 1]
    for b in range(1, bars):
        g.tube(R, mat, p[keep] + [0, h * b / bars, 0], .014, 3, caps=False)
    g.tube(R, top, p[keep] + [0, h, 0], .034 if top == "wood" else .024, 4)


def side_line(x0, x1, level, inset, dy=.05, step=2.0, width=None):
    xs = np.linspace(x0, x1, max(2, int(abs(x1 - x0) / step) + 1))
    f = width or (lambda x: hb(x, y(level, 0) + SHEER(x)))
    return [(x, y(level, x, dy), max(float(f(x)) - inset, 0)) for x in xs]


def both(pts, **kw):
    for s in (1, -1):
        rail([(a, b, c * s) for a, b, c in pts], **kw)


def rails():
    # forecastle and poop
    both(side_line(FCSTLE + .1, 126.5, "B", .16, .14, 2.2) + [(128.6, y("B", 128.6, .14), .75), (129.6, y("B", 129.6, .14), 0)], bars=4, top="white")
    w = float(hb(FCSTLE, y("B", FCSTLE))) - .16
    rail([(FCSTLE + .1, y("B", FCSTLE, .08), z) for z in (-w, -5.9)], top="white")
    rail([(FCSTLE + .1, y("B", FCSTLE, .08), z) for z in (-4.9, 4.9)], top="white")
    rail([(FCSTLE + .1, y("B", FCSTLE, .08), z) for z in (5.9, w)], top="white")
    xs = np.concatenate([np.linspace(POOP - .1, -130, 14), -138.3 + 8.3 * np.linspace(1, 0, 15)[1:-1] ** 2])
    st = [(x, y("B", x, .14), max(float(hb(x, y("B", x))) - .16, 0)) for x in xs] + [(-138.3, y("B", -138.3, .14), 0)]
    both(st, top="wood")
    w = float(hb(POOP, y("B", POOP))) - .16
    for a, b in ((-w, -7.5), (-6.5, 6.5), (7.5, w)):
        rail([(POOP - .1, y("B", POOP, .08), z) for z in (a, b)])
    # after ends of A and B decks
    f = lambda x: plate(x)
    for lv in ("A", "B"):
        w = float(plate(AFT_END)) - .12
        gap = 8.2 if lv == "B" else 99
        for a, b in (((-w, -gap - .5), (-gap + .5, gap - .5), (gap + .5, w)) if gap < 20 else ((-w, w),)):
            rail([(AFT_END + .1, y(lv, AFT_END, .05), z) for z in np.linspace(a, b, 5)])
        both(side_line(AFT_END + .1, SIDE[0] if lv == "B" else A_BULWARK, lv, .1, .05, 2.4, f))
    # boat deck: open rail abreast the boats, round the after end
    e = .1
    pts = [(BOAT_END + .1, y("boat", BOAT_END, .1), 0), (BOAT_END + .1, y("boat", BOAT_END, .1), BOAT_END_Z - .1), (BOAT_AFT, y("boat", BOAT_AFT, .1), BOAT_END_Z - .1),
           (BOAT_AFT + .1, y("boat", BOAT_AFT, .1), float(plate(BOAT_AFT)) + e)]
    both(pts, bars=4)
    cuts = [BOAT_AFT + .1] + [v for bx in (-68.6, -58.5, -48.6, -38.6) for v in (bx - 5.0, bx + 5.0)] + [-33.2]
    for a, b in zip(cuts, cuts[1:]):
        if b - a > 1.2:
            both(side_line(a + .12, b - .12, "boat", -e, .1, 3.3, f), bars=3)
    cuts = [23.8] + [v for bx in (29.0, 39.2, 49.1) for v in (bx - 5.0, bx + 5.0)] + [55.2]
    for a, b in zip(cuts, cuts[1:]):
        if b - a > .5:
            both(side_line(a + .06, b - .06, "boat", -e, .1, 3.3, f), bars=3)
    # roofs
    h = upper.HOUSE_H + .12
    def roof(x0, x1, z0, z1, dy=h, skip=(), **kw):
        q = lambda x, z: (x, y("boat", x, dy), z)
        sides = {"s": [q(x0, z1), q(x1, z1)], "p": [q(x0, z0), q(x1, z0)], "a": [q(x0, z0), q(x0, z1)], "f": [q(x1, z0), q(x1, z1)]}
        for k, v in sides.items():
            if k not in skip:
                rail(v, **{"h": 1.0, "bars": 3, "top": "white", **kw})
    roof(35.3, 63.7, -6.85, 6.85, skip="af")
    roof(25.5, 34.9, -8.5, 8.5, skip="f"); roof(10.6, 25.1, 3.3, 8.5, skip="pf")
    roof(-23.8, -11.2, -2.95, 2.95); roof(-36.8, -28.2, -6.7, 6.7, 2.87)
    roof(-59.1, -43.8, -2.95, 2.95, 3.17); roof(-74.8, -67.0, -3.25, 3.25, 3.07)
    roof(-66.0, -45.8, -8.55, 8.55, 1.02, skip="f"); roof(-14.4, 1.4, -8.5, 8.5, 1.22, skip="f")
    # docking bridge
    x0, x1 = DOCKING
    xm = (x0 + x1) / 2
    w = float(hb(xm, y("B", xm))) + .45
    t = y("B", xm, 2.82)
    rail([(x0 + .06, t, z) for z in np.linspace(-w, w, 9)]); rail([(x1 - .06, t, z) for z in np.linspace(-w, w, 9)])
    for s in (1, -1):
        rail([(x0 + .06, t, w * s), (x1 - .06, t, w * s)])


def wire(a, b, r=.02, sag=0.0, n=1, sides=3, mat="rope", node=W):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if sag:
        n = max(n, 10)
    t = np.linspace(0, 1, n + 1)[:, None]
    p = a + (b - a) * t
    p[:, 1] -= sag * 4 * (t * (1 - t))[:, 0]
    g.tube(node, mat, p, r, sides, caps=False)


def stay(a, b, r=.022, node=W, end="metal_dark"):
    """Galvanised wire with a tarred lower end and a turnbuckle."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    k = b + (a - b) * min(2.4 / L, .3)
    wire(a, k, r, node=node)
    wire(k, b, r * 1.25, mat=end, node=node)
    m = b + (a - b) * min(.9 / L, .1)
    g.tube(node, end, [m, m + (a - b) / L * .55], .055, 5)


def shrouds(m, hy, xs, zs, foot, rat):
    """Shrouds each side; ratlines between the last two make the climbing ladder of the photographs."""
    top = np.array([mast_x(m, hy), hy, 0])
    for s in (1, -1):
        ends = [np.array([x, foot(x), z * s]) for x, z in zip(xs, zs)]
        for e in ends:
            stay(top + [0, 0, .3 * s], e)
        if rat:
            a, b = ends[rat[0]], ends[rat[1]]
            t0 = top + [0, 0, .3 * s]
            for t in np.arange(.04, .96, .4 / np.linalg.norm(t0 - a)):
                wire(a + (t0 - a) * t, b + (t0 - b) * t, .012)


def rigging():
    f, mn = FORE, MAIN
    P = lambda m, yy: np.array([mast_x(m, yy), yy, 0])
    side_b = lambda x: y("B", x, .15)
    # foremast: three forestays, shrouds to the forecastle and well-deck sides, long backstays
    stay(P(f, 68.1), (129.3, y("B", 129.3, .3), 0)); stay(P(f, 57.9), (127.9, y("B", 127.9, .2), 0)); stay(P(f, 48.8), (117.0, y("B", 117, .1), 0), .028)
    fz = lambda x, lv="B": float(hb(x, y(lv, x))) - .1
    shrouds(f, 48.8, (93.6, 91.9, 88.9, 87.3), (fz(93.6), fz(91.9), fz(88.9, "C"), fz(87.3, "C")), lambda x: side_b(x) if x > FCSTLE else y("C", x, PAINT + .05), (2, 3))
    for hy, x in ((57.9, 78.6), (68.1, 77.2)):
        for s in (1, -1):
            stay(P(f, hy) + [0, 0, .2 * s], (x, y("C", x, PAINT + .05), fz(x, "C") * s))
    # mainmast
    stay(P(mn, 67.5), (-57.2, y("boat", -57, 3.2), 0)); stay(P(mn, 57.9), (-59.0, y("boat", -59, 3.2), 0)); stay(P(mn, 48.8), (-74.6, y("boat", -74.6, 3.2), 0), .028)
    stay(P(mn, 67.0), (-121.8, y("B", -121.8, .1), 0))
    mz = lambda x: float(plate(x)) - .05
    shrouds(mn, 48.8, (-86.2, -88.6, -91.0, -92.6), [mz(x) for x in (-86.2, -88.6, -91.0, -92.6)], lambda x: y("A", x, .1), (2, 3))
    for hy, x in ((57.9, -93.4), (67.0, -94.0)):
        for s in (1, -1):
            stay(P(mn, hy) + [0, 0, .2 * s], (x, y("A", x, .1), mz(x) * s))
    # signal halyards beside each mast
    for m, x, lv in ((f, 88.0, "C"), (mn, -92.0, "A")):
        for s in (1, -1):
            wire(P(m, m[3] - .3), (x, y(lv, x, 1.0), 2.2 * s), .009, sag=-1.2)
    # funnel stays: six a side, from the ring under the black
    for k, fx in enumerate(FUNNEL_X):
        for s in (1, -1):
            for ang, x, z in ((24, 14.0, 9.9), (48, 9.2, 11.6), (74, 3.4, 12.6), (106, -3.4, 12.6), (132, -8.8, 11.6), (156, -13.2, 9.9)):
                xx = fx + x
                a = np.radians(ang)
                top = stay_ring(k, ang * s)
                if xx > 63.5:
                    xx = 63.5 + (xx - 63.5) * .3
                stay(top, (xx, y("boat", xx, .15), z * s), .02, f"stays_{k + 1}", "rope")     # these fall with their funnel
    # stay from the first funnel to the foremast
    wire(at(0, skin(0)[0], 0, LEN - .3), P(f, 57.9), .014, sag=.5, node="stays_1")
    # cargo span over the forward hatches, with its two falls (Queenstown photograph)
    k = np.array([81.5, 34.3, 0])
    wire(P(f, 57.9), k, .016); wire(k, (71.6, y("boat", 71.6, 3.05), 0), .016)
    for x in (79.8, 83.6):
        wire(k, (x, y("C", x, 1.0), 0), .014)
    g.tube(W, "metal_dark", [k + [0, .25, 0], k - [0, .3, 0]], .1, 6)
    aerial()


AERIAL = []


def aerial():
    """Marconi aerial: four parallel wires between two spreaders, with the down-lead to the silent room."""
    a, b = np.array([mast_x(FORE, 68.0), 68.0, 0]), np.array([mast_x(MAIN, 67.9), 67.9, 0])
    s0, s1 = np.array([77.1, 67.3, 0]), np.array([-40.8, 64.4, 0])
    lead = 24.0
    line = lambda x, z: np.array([x, 62.8 + (67.3 - 62.8) * ((x + 18) / 95.1) ** 2 if x > -18 else 62.8 + 1.6 * ((x + 18) / 22.8) ** 2, z])
    wire(a, s0, .016); wire(b, s1, .016, sag=1.0)
    zs = (-1.35, -.45, .45, 1.35)
    for sp in (s0, s1):
        g.tube(W, "metal_dark", [sp + [0, 0, -1.5], sp + [0, 0, 1.5]], .05, 5)
        d = 1.6 if sp is s0 else -1.6
        for z in (-1.4, 1.4):
            wire(sp + [0, 0, z], sp + [d, .1, 0], .012)
    xs = np.linspace(77.1, -40.8, 26)
    for z in zs:
        g.tube(W, "metal_dark", [line(x, z) for x in xs], .012, 3, caps=False)
        wire(line(lead, z), (40.5, 34.6, z * .22), .01, mat="metal_dark")
    wire((40.5, 34.6, 0), (40.5, y("boat", 40.5, 3.2), 0), .03, mat="metal_dark")
    AERIAL[:] = [[round(float(v), 2) for v in p] for p in ([a] + [line(x, 0) for x in np.linspace(77.1, -40.8, 9)] + [b])]


def build():
    rails(); rigging()
