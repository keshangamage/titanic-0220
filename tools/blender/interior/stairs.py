"""Staircases, lifts and the glass domes.

The first-class staircases follow the plans and the Olympic photographs: a wide
flight of twelve risers climbing forward to a landing with the clock, then a flight
of seven going outboard along the wall on each side (docs/research/room-staircase.md,
section 1.2). The ironwork is simplified.
"""
import math

import numpy as np

from . import furniture as f
from . import kit as k
from . import plan as p
from .plan import dy, under
from .shell import cut_rect

GRAND = dict(tread='int_wood', riser='int_wood', post='brass', rail='int_wood', newel='int_wood', scroll=True)
SECOND = dict(tread='int_wood', riser='int_wood', post='int_wood', rail='int_wood', newel='int_wood', scroll=False)
THIRD = dict(tread='int_wall', riser='int_wall', post='pipe', rail='pipe', newel='int_wall', scroll=False)


def _node(mat):
    return 'machinery' if mat in ('pipe', 'engine', 'boiler') else 'rooms'


def balustrade(M, a, b, st, h=.95, n=None, newels=''):
    """Railing between two points of a floor or a flight."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    n = n or max(2, int(L / .34))
    up = np.array([0, h, 0])
    M.add(_node(st['rail']), st['rail'], k.beam(a + up, b + up, .09, .07), 1.25)
    M.add(_node(st['post']), st['post'], k.beam(a + up * .12, b + up * .12, .03, .03), .9)
    if st['scroll']:
        M.add('rooms', 'brass', k.beam(a + up * .84, b + up * .84, .025, .03), 1.0)
    for i in range(1, n):
        q = a + (b - a) * i / n
        M.add(_node(st['post']), st['post'], k.box(q[0] - .014, q[0] + .014, q[1] + .02, q[1] + h, q[2] - .014, q[2] + .014, 'tb'), .95)
    if st['scroll']:
        d = (b - a) / n
        e = d / np.linalg.norm(d)
        th = np.linspace(0, k.TAU, 9)
        for i in range(n):
            c = a + d * (i + .5) + up * .48
            o = np.array([c + e * .13 * math.cos(t) + np.array([0, .27, 0]) * math.sin(t) for t in th])
            i_ = np.array([c + e * .095 * math.cos(t) + np.array([0, .235, 0]) * math.sin(t) for t in th])
            g = k.quads(o[:-1], o[1:], i_[1:], i_[:-1])
            M.add('rooms', 'brass', g if g[1][:, 0, 2].sum() > 0 else k.flip(g), 1.05)
    for q, c in ((a, '0'), (b, '1')):
        if c in newels:
            newel(M, q, st)


def newel(M, q, st, h=1.18):
    x, y, z = q
    z = min(z, -.1)
    M.add(_node(st['newel']), st['newel'], k.box(x - .1, x + .1, y, y + h, z - .1, z + .1, 'b'), 1.05)
    M.add(_node(st['newel']), st['newel'], k.box(x - .14, x + .14, y + h, y + h + .07, z - .1, z + .1, ''), 1.2)
    if st['scroll']:
        M.add('rooms', 'int_wood', k.lathe((x, y + h + .07, z), (0, 1, 0), [(.04, 0), (.11, .06), (.12, .14), (.07, .24), (0, .28)], 8, crease=False), 1.2)


def flight(M, a, b, z0, z1, n, st, rails=(1, 1)):
    """Steps from a = (x, y) up to b. A flight that reaches z = 0 is sliced."""
    (xa, ya), (xb, yb) = a, b
    t, h = (xb - xa) / n, (yb - ya) / n
    cut = z1 == 0
    s = 1 if t > 0 else -1
    soff = lambda i: max(ya, ya + h * i - .2)
    T, R, F = [], [], []
    for i in range(n):
        x0, x1, y0, y1 = xa + t * i, xa + t * (i + 1), ya + h * i, ya + h * (i + 1)
        nose = x0 - s * .03
        lo, hi = sorted((nose, x1))
        T.append(k.rect('y', y1, lo, hi, z0, z1, 1))
        R.append(k.rect('x', x0, z0, z1, y0, y1 - .02, -s))
        F.append([(x0, soff(i)), (x1, soff(i + 1)), (x1, y1), (x0, y1)])
    M.add(_node(st['tread']), st['tread'], k.join(*T), 1.2)
    M.add(_node(st['riser']), st['riser'], k.join(*R), .72)
    P = np.array(F)
    C = np.dstack([P, np.full(P.shape[:2], z1)])
    g = k.quads(*(C[:, j] for j in range(4)))
    bad = g[1][:, 0, 2] < 0
    g[0][bad] = g[0][bad][:, ::-1]
    g[1][bad] *= -1
    M.add('section' if cut else _node(st['riser']), 'cut' if cut else st['riser'], g, 1.0)
    e0, e1 = np.array([xa, ya - .2, z1]), np.array([xb, yb - .2, z1])
    g = k.quads(e0, e1, e1 * [1, 1, 0] + [0, 0, z0], e0 * [1, 1, 0] + [0, 0, z0])
    M.add(_node(st['riser']), st['riser'], g if g[1][0, 0, 1] < 0 else k.flip(g), .8)
    for z, on in ((z0, rails[0]), (z1, rails[1])):
        if on:
            z_ = z + (.05 if z == z0 else -.05)
            balustrade(M, (xa + t * .5, ya + h, z_), (xb - t * .3, yb, z_), st, n=n)


def dogleg(M, xa, xb, xl, zc, zf, lo, hi, st):
    """Sliced flight up to a landing, then a flight back to the deck above."""
    y0, y1 = float(dy(lo, xa)), float(dy(hi, xa))
    ym = (y0 + y1) / 2
    n = max(6, int(round((ym - y0) / .175)))
    s = 1 if xb > xa else -1
    flight(M, (xa, y0), (xb, ym), zc, 0, n, st, (1, 0))
    flight(M, (xb, ym), (xa, y1), zf, zc - .06, n, st, (0, 1))
    a, b = sorted((xb, xl))
    M.add(_node(st['tread']), st['tread'], k.box(a, b, ym - .2, ym, zf, 0, 'f', 1.4), 1.15)
    cut_rect(M, a, b, ym - .2, ym)
    newel(M, (xb, ym, zc), st)
    newel(M, (xa - s * .05, y0, zc + .05), st)
    # Guard round the well on the deck above.
    balustrade(M, (min(xa, xl), y1, zf - .07), (max(xa, xl), y1, zf - .07), st)
    return ym


class Athwart:
    """Takes parts made along the ship and puts them in turned to run outboard to port: x becomes -z, z becomes x."""
    def __init__(self, M):
        self.M = M

    def add(self, node, mat, g, val=1.0):
        turn = lambda a: np.stack([a[..., 2], a[..., 1], -a[..., 0]], -1)
        self.M.add(node, mat, (turn(g[0]), turn(g[1])), val)


def grand_flights(M, xa, xb, xl, zc, zf, lo, hi, st):
    """Sliced flight up to the landing, then one along the wall and outboard to the deck above."""
    y0, y1 = float(dy(lo, xa)), float(dy(hi, xb))
    ym = y0 + (y1 - y0) * 12 / 19
    flight(M, (xa, y0), (xb, ym), zc, 0, 12, st, (1, 0))
    flight(Athwart(M), (-zc, ym), (-zf, y1), xb, xl, 7, st, (1, 0))
    M.add(_node(st['tread']), st['tread'], k.box(xb, xl, ym - .2, ym, zc, 0, 'f', 1.4), 1.15)
    cut_rect(M, xb, xl, ym - .2, ym)
    newel(M, (xb, ym, zc), st)
    newel(M, (xa - .05, y0, zc + .05), st)
    newel(M, (xb, y1, zf), st)
    # Guard round the well on the deck above.
    balustrade(M, (xa, y1, zf), (xb, y1, zf), st)
    return ym


def candelabra(M, x, y, z, h=1.5):
    M.add('rooms', 'brass', k.cyl((x, y, z), (x, y + h, z), .045, .025, n=7))
    M.add('rooms', 'brass', k.cyl((x, y, z), (x, y + .08, z), .15, .08, n=9, caps='1'))
    for a in (0, 1.26, 2.5, 3.8, 5.0):
        q = np.array([math.cos(a) * .22, h - .12, math.sin(a) * .1])
        M.add('rooms', 'brass', k.beam((x, y + h - .3, z), np.array([x, y, z]) + q, .02, .02))
        globe(M, x + q[0], y + q[1], z + q[2], .065)
    globe(M, x, y + h + .05, z, .09)


def globe(M, x, y, z, r=.12):
    pr = [(0, -r), (r * .75, -r * .6), (r, 0), (r * .75, r * .6), (0, r)]
    M.add('rooms', 'int_white', k.lathe((x, y, z), (0, 1, 0), pr, 7, crease=False), 2.0)


def clock(M, x, y, z):
    """Carved panel and clock on the half landing, facing down the stairs."""
    M.add('rooms', 'int_wood', k.box(x - .1, x, y + .35, y + 2.35, -1.5, 0, 'rbf'), 1.1)
    M.add('rooms', 'int_wood', k.box(x - .16, x - .1, y + .55, y + 2.15, -.95, 0, 'r'), 1.25)
    M.add('rooms', 'brass', k.cyl((x - .22, y + 1.45, -.36), (x - .16, y + 1.45, -.36), .3, n=16, caps='0'))
    M.add('rooms', 'int_white', k.cyl((x - .235, y + 1.45, -.36), (x - .22, y + 1.45, -.36), .23, n=16, caps='0'))
    cut_rect(M, x - .1, x, y, y + 2.35)


def dome(M, x0, x1, b, base, h, wall0):
    """Oval glass dome under its skylight, with gilt ribs."""
    cx, a = (x0 + x1) / 2, (x1 - x0) / 2
    n, m = 18, 7
    th = np.linspace(0, math.pi, n + 1)                    # port half
    ph = np.linspace(0, math.pi / 2, m + 1)

    def S(t, q, s=1.0, d=0.0):
        return np.array([cx + a * s * math.cos(t) * math.cos(q), base + h * s * math.sin(q) + d, -b * s * math.sin(t) * math.cos(q)])
    G = np.array([[S(t, q) for q in ph] for t in th])
    g = k.sheet(G, smooth=True)
    M.add('rooms', 'int_white', g if g[1][:, 0, 1].mean() < 0 else k.flip(g), 1.0)
    M.add('rooms', 'int_white', k.flip(g) if g[1][:, 0, 1].mean() < 0 else g, .8)
    for i, t in enumerate(th):                             # ribs
        P = np.array([S(t, q, .985) for q in ph[:-1]])
        M.add('rooms', 'brass', k.tube(P, .035 if i % 3 else .05, 4), 1.0)
    for q in ph[1:-1:2]:
        M.add('rooms', 'brass', k.tube(np.array([S(t, q, .985) for t in th]), .03, 4), .95)
    M.add('section', 'cut', k.ribbon([(cx + a * math.cos(t), base + h * math.sin(t)) for t in np.linspace(0, math.pi, 25)], .1))
    # The drum, from the ceiling up to the springing.
    ring = np.array([[cx + a * math.cos(t), -b * math.sin(t)] for t in th])
    W = np.array([[(x, y, z) for y in (wall0, base)] for x, z in ring])
    g = k.sheet(W, smooth=True)
    M.add('rooms', 'int_white', g if (g[1][:, 0, 2] * -1).mean() < 0 else k.flip(g), .95)
    M.add('rooms', 'brass', k.tube(np.array([(x, base - .03, z) for x, z in ring * [1, .985]]), .06, 5), 1.0)
    corners = [(x0, wall0 - .02), (x1, wall0 - .02)]
    for x, s in ((x0, -1), (x1, 1)):
        cut_rect(M, *sorted((x, x + s * .1)), wall0 - .1, base)
    # Flat ceiling round the oval, filling the rectangular opening.
    R = np.array([[cx + max(-a, min(a, 1.45 * a * math.cos(t))), -min(b, 1.45 * b * math.sin(t))] for t in th])
    C = np.array([[(x, wall0, z), (u, wall0, w)] for (x, z), (u, w) in zip(ring, R)])
    g = k.sheet(C, smooth=False)
    M.add('rooms', 'int_white', k.join(g, k.flip(g)), .9)
    # Chandelier.
    y = base + h * .9
    M.add('rooms', 'brass', k.cyl((cx, y - 1.5, -.35), (cx, y, -.35), .02, n=5))
    for r, d in ((.5, 1.5), (.3, 1.25)):
        M.add('rooms', 'brass', k.lathe((cx, y - d, -.36), (0, 1, 0), [(r, 0), (r + .03, .05), (r, .08)], 12), 1.0)
    for i in range(8):
        t = i * k.TAU / 8
        globe(M, cx + .5 * math.cos(t), y - 1.58, -.6 + .22 * math.sin(t), .07)
    M.lamps.append((cx, y - 1.3, -.6, 'grandStair' if cx > 0 else 'aftStair', 1.6))


def grand(M):
    xa, xb, xl, zc, zf = 30.28, 33.35, 34.88, -1.3, -3.1
    for lo, hi in (('D', 'C'), ('C', 'B'), ('B', 'A'), ('A', 'boat')):
        ym = grand_flights(M, xa, xb, xl, zc, zf, lo, hi, GRAND)
        if lo in ('A', 'D'):
            candelabra(M, xa - .1, float(dy(lo, xa)) + (1.0 if lo == 'A' else 0), -.2, 1.2 if lo == 'A' else 2.0)
        if lo == 'A':
            M.add('rooms', 'int_wood', k.box(xa - .22, xa + .02, float(dy(lo, xa)), float(dy(lo, xa)) + 1.0, -.32, -.08, 'b'), 1.1)
            clock(M, 34.88, ym, 0)
    # One plain flight carries on to E deck.
    flight(M, (31.0, float(dy('E', 31))), (34.55, float(dy('D', 34.6))), -1.62, 0, 15, GRAND, (1, 0))
    for lo in 'DCBA':                                       # wall between the stairs and the lifts
        y0, y1 = float(dy(lo, 35)), float(under(p.above(lo), 35))
        cut_rect(M, 34.9, 35.15, y0, y1, cell=1.6)
        M.add('rooms', 'int_wood', k.rect('x', 34.9, -3.2, 0, y0, y1, -1, 1.0), 1.0)
    dome(M, 27.6, 34.2, 2.7, float(dy('boat', 31)) + 3.1, .95, float(under('roof', 31)))
    # After staircase: A deck to C deck only.
    for lo, hi in (('C', 'B'), ('B', 'A')):
        grand_flights(M, -44.32, -41.3, -39.78, -1.25, -2.92, lo, hi, GRAND)
    candelabra(M, -44.45, float(dy('C', -44)), -.2, 1.9)
    dome(M, -42.1, -37.6, 2.5, float(dy('boat', -40)) + 1.45, .85, float(under('boat', -40)))


def lifts(M):
    """The middle one of three lift shafts, sliced, with the port one behind."""
    x0, x1 = 35.15, 37.3
    for lo in 'EDCBA':
        y0, y1 = float(dy(lo, 36.2)), float(under(p.above(lo), 36.2))
        M.add('rooms', 'int_wall', k.rect('x', x0, -3.2, 0, y0, y1, 1, 1.4), .8)
        M.add('rooms', 'int_wall', k.rect('x', x1, -3.2, 0, y0, y1, -1, 1.4), .8)
        M.add('rooms', 'int_wall', k.rect('z', -3.2, x0, x1, y0, y1, 1, 1.4), .8)
        cut_rect(M, x1, x1 + .12, y0, y1, cell=1.6)
        M.add('rooms', 'int_white', k.rect('x', x1 + .12, -3.2, 0, y0, y1, 1, 1.4), .95)
        for z in (-.86, -2.55):                             # gates in the forward wall
            M.add('rooms', 'brass', k.box(x1 + .12, x1 + .15, y0, y0 + 2.1, z - .5, z + .5, 'l'), .85)
        M.add('rooms', 'int_wall', k.box(x0, x1, y1, y1 + .2, -1.72, -1.66, 'tb'), .9)
    y0, y1 = float(dy('E', 36)), float(under('boat', 36))
    for z in (-.84, -1.68):
        for x in (x0 + .12, x1 - .12):
            M.add('machinery', 'pipe', k.box(x - .03, x + .03, y0, y1, z - .03, z + .03, 'tb', 3.0), .9)
    for (z0, z1), deck, cut in (((-.78, 0), 'B', True), ((-2.62, -1.8), 'D', False)):
        y = float(dy(deck, 36.2)) + .05
        a, b, t = x0 + .22, x1 - .1, 2.2
        M.add('rooms', 'int_wood', k.rect('z', z0, a, b, y, y + t, 1, .7), 1.1)
        for x, s in ((a, 1), (b, -1)):
            M.add('rooms', 'int_wood', k.both(k.rect('x', x, z0, z1, y, y + t, s, .8)), 1.0)
        M.add('rooms', 'int_wood', k.box(a - .04, b + .04, y - .1, y, z0, z1, 'f' if cut else ''), .9)
        M.add('rooms', 'int_wood', k.box(a - .04, b + .04, y + t, y + t + .12, z0, z1, 'f' if cut else ''), 1.1)
        for q in (.35, .7, 1.05, 1.4):
            M.add('rooms', 'int_wood', k.box(a + q - .02, a + q + .02, y + .1, y + t - .1, z0, z0 + .02, 'kbt'), 1.3)
        M.add('rooms', 'int_white', k.box(a + .15, b - .15, y + 1.2, y + 1.9, z0 + .02, z0 + .035, 'k'), .8)
        M.add('rooms', 'int_wood', k.box(a + .1, b - .1, y + .3, y + .46, z0, z0 + .45, 'k'), 1.3)
        if cut:
            for q in ((a - .04, b + .04, y - .1, y), (a - .04, b + .04, y + t, y + t + .12), (a - .04, a + .02, y, y + t), (b - .02, b + .04, y, y + t)):
                cut_rect(M, *q)
            M.lamps.append(((a + b) / 2, y + t - .2, -.35, 'grandStair', .25))
        M.add('machinery', 'pipe', k.box((a + b) / 2 - .02, (a + b) / 2 + .02, y + t + .1, y1, (z0 + z1) / 2 - .02, (z0 + z1) / 2 + .02, 'tb', 3))
    M.add('machinery', 'engine', k.cyl((35.6, y1 - .35, -.45), (35.6, y1 - .35, -.3), .3, n=12, caps='1'))


def build(M):
    grand(M)
    lifts(M)
    for name, levels, st in (('stair2fwd', 'FEDCBA', SECOND), ('stair2aft', 'GFEDC', SECOND), ('stair3aft', 'FED', THIRD), ('stair3mid', 'F', THIRD)):
        _, x0, x1, zf, _ = p.HOLES[name]
        for lo in levels:
            dogleg(M, x0 + .05, x1 - 1.25, x1 - .03, zf / 2, zf + .08, lo, p.above(lo), st)
