"""The break: torn decks and plating, seen only after the ship has parted.

ILLUSTRATIVE. Nobody recorded the open ends that night. The browser cuts both
halves along the same ragged line near x = BREAK_X; what is modelled here crosses
that line, so whichever half is drawn shows bent plate, frames and pipes instead
of a clean slice. Unlike the rest of the interior it spans both sides.
"""
import math

import numpy as np

from . import kit as k
from . import plan as p
from .plan import dy, hull
from .shell import facing

LO, HI = p.TORN
TOP = {'boat': 13.2, 'A': 13.7, 'B': 13.8}


def edge(y):
    """Mean line of the break, as the browser draws it."""
    return p.BREAK_X - .22 * (y - 12)


def half(x, y):
    return float(min(hull.half_breadth(x, min(y, hull.TOP)), 14.05)) - .22


def droop(x, y, z, rng_z):
    """Plates sag and curl the closer they come to the tear."""
    d = np.abs(x - edge(y))
    near = np.exp(-(d / 2.6) ** 2)
    return -near * (.55 + .5 * np.sin(z * .9 + rng_z) + .25 * np.sin(z * 2.3 + 2 * rng_z))


def plates(M):
    rng = M.rng
    for deck in ('tank', 'F', 'E', 'D', 'C', 'B', 'A', 'boat'):
        ph = rng.uniform(0, 6)
        y0 = float(dy(deck, p.BREAK_X))
        xs = np.concatenate([[LO, LO + 3], np.linspace(LO + 5, HI - 5, 9) + (edge(y0) - (LO + HI) / 2) * .6, [HI - 3, HI]])
        W = np.array([half(x, y0 + .1) for x in xs])
        if deck in TOP:
            W = np.minimum(W, TOP[deck])
        vs = np.linspace(-1, 1, 15)
        G = np.zeros((len(xs), len(vs), 3))
        for i, x in enumerate(xs):
            z = vs * W[i]
            s = .25 if deck == 'tank' else 1.0
            G[i] = np.column_stack([np.full(15, x), float(dy(deck, x)) + s * droop(x, y0, z, ph), z])
        hole = (lambda x, z: abs(z) < 3.0 and -23.6 < x) if deck not in ('tank', 'F') else (lambda x, z: False)
        for t, d in ((0.0, 1), (-.14, -1)):
            keep = []
            for i in range(len(xs) - 1):
                for j in range(14):
                    c = G[i:i + 2, j:j + 2].mean((0, 1))
                    if hole(c[0], c[2]):
                        continue
                    keep.append([G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]])
            Q = np.array(keep) + [0, t, 0]
            M.add('break_core', 'torn', facing(k.quads(Q[:, 0], Q[:, 1], Q[:, 2], Q[:, 3]), (0, d, 0)), 1.0 if d > 0 else .8)
        # Beams under the deck, bent with it.
        for x in np.arange(LO + 2.8, HI - 1, 1.83):
            z = np.linspace(-1, 1, 9) * half(x, y0 + .1)
            y = float(dy(deck, x)) - .14 + droop(np.full(9, x), y0, z, ph) * (.25 if deck == 'tank' else 1.0)
            for a, b, u, v in zip(z[:-1], z[1:], y[:-1], y[1:]):
                for s in (.03,):
                    g = k.quads((x + s, u, a), (x + s, v, b), (x + s, v - .28, b), (x + s, u - .28, a))
                    M.add('break_core', 'torn', facing(g, (s, 0, 0)), .85)


def strips(M):
    """Tongues of plate curling away from the tear."""
    rng = M.rng
    for deck in ('F', 'E', 'D', 'C', 'B', 'A', 'boat'):
        y0 = float(dy(deck, p.BREAK_X))
        w = min(half(p.BREAK_X, y0 + .1), TOP.get(deck, 99))
        for _ in range(9):
            z, s = rng.uniform(-w + 1.2, w - 1.2), rng.choice([-1, 1])
            b, L, down = rng.uniform(.35, 1.1), rng.uniform(1.6, 3.8), rng.choice([-1, -1, 1])
            x0 = edge(y0) - s * rng.uniform(.2, 1.4)
            rows = []
            for t in np.linspace(0, 1, 6):
                a = t * rng.uniform(1.1, 1.4) * 1.1
                x = x0 + s * L * math.sin(a) / 1.2
                y = y0 + down * L * (1 - math.cos(a)) / 1.1
                q = b * (1 - .55 * t)
                tw = .5 * t * down
                rows.append([(x, y - q * tw, z - q), (x, y + q * tw, z + q)])
            M.add('break_core', 'torn', k.sheet(np.array(rows), smooth=False), M.tone(.3))


def sides(M):
    """Shell plating buckled outward or inward along the break, with its frames."""
    rng = M.rng
    ys = np.concatenate([np.linspace(.6, 4, 3), np.linspace(5.5, 24.5, 11)])
    xs = np.linspace(LO, HI, 12)
    for s in (-1, 1):
        ph = rng.uniform(0, 6)
        G = np.zeros((len(xs), len(ys), 3))
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                near = math.exp(-((x - edge(y)) / 2.4) ** 2)
                pull = near * (.35 + .35 * math.sin(y * .8 + ph) + .2 * math.sin(y * 2.1))
                G[i, j] = (x, y, s * (half(x, y) - max(pull, 0)))
        M.add('break_core', 'torn', facing(k.sheet(G, smooth=False), (0, 0, -s)), .9)
        for x in np.arange(LO + .5, HI, .915 * 2):
            z = np.array([half(x, y) - .02 for y in ys])
            bend = np.array([math.exp(-((x - edge(y)) / 2.2) ** 2) * .5 * math.sin(y * .7 + ph + x) for y in ys])
            a = np.column_stack([x + bend, ys, s * z])
            b = np.column_stack([x + bend, ys, s * (z - .3)])
            M.add('break_core', 'torn', k.quads(a[:-1], a[1:], b[1:], b[:-1]), .8)


def pipes(M):
    rng = M.rng
    for deck in ('F', 'E', 'D', 'C', 'B', 'A'):
        y0 = float(dy(p.above(deck), p.BREAK_X)) - .5
        for _ in range(6):
            w = min(half(p.BREAK_X, y0), 13) - .8
            z, r = rng.uniform(-w, w), rng.choice([.05, .07, .11, .16])
            s = rng.choice([-1, 1])
            e = edge(y0)
            sag = rng.uniform(.5, 2.0)
            path = [(e - s * 7.5, y0, z), (e - s * 1.6, y0, z), (e - s * .2, y0 - .15 * sag, z + .1), (e + s * .9, y0 - .6 * sag, z + rng.uniform(-.4, .4)),
                    (e + s * 1.5, y0 - 1.3 * sag, z + rng.uniform(-.7, .7))]
            M.add('break_core', 'pipe', k.tube(k.bend(path, .8, 2), r, 5), M.tone(.3))
    # Main steam pipes, sheared.
    for z, y in ((-2.45, 8.55), (2.45, 8.55), (-7.5, 8.75), (7.5, 8.75)):
        for s in (-1, 1):
            e = edge(y)
            M.add('break_core', 'pipe', k.tube([(e + s * 8, y, z), (e + s * 2, y, z), (e + s * .9, y - .1, z), (e + s * .15, y - .4, z + .15)], .21, 9), .95)


def walls(M):
    """Stumps of partitions between the decks, so the openings are not hollow."""
    rng = M.rng
    for deck in ('F', 'E', 'D', 'C', 'B', 'A'):
        y0, y1 = float(dy(deck, p.BREAK_X)), float(dy(p.above(deck), p.BREAK_X)) - .14
        w = min(half(p.BREAK_X, y0 + .5), TOP.get(deck, 99))
        for z in (-9.6, -6.1, -3.05, 3.05, 6.1, 9.6):
            if abs(z) > w - .5:
                continue
            xs = np.linspace(LO + 1, HI - 1, 10)
            e = np.array([math.exp(-((x - edge(y0)) / 1.8) ** 2) for x in xs])
            q = rng.uniform(-.5, .5)
            G = np.array([[(x, y0 + (y1 - y0) * t - .5 * n * (1 - t * .5), z + n * q * math.sin(3 * t + x)) for t in np.linspace(0, 1, 3)] for x, n in zip(xs, e)])
            M.add('break_core', 'torn', k.sheet(G, smooth=False), .95)
        for x in (LO + 2.2, HI - 2.2):                            # and cross walls behind, closing the view
            G = np.array([[(x, y, z) for y in (y0, y1)] for z in np.linspace(-w, w, 11)])
            M.add('break_core', 'torn', k.sheet(G, smooth=False), .7)


def machinery_ends(M):
    """Below F deck: the watertight bulkheads either side of boiler room 1, buckled."""
    for x, s in ((p.BX['J'], 1), (p.BX['K'] - .3, -1)):
        y0, y1 = float(dy('tank', x)), float(dy('F', x)) - .14
        ys = np.linspace(y0, y1, 6)
        W = [half(x, y) for y in ys]
        G = np.array([[(x + s * .18 * math.sin(y * .9 + z * .6), y, z) for z in np.linspace(-w, w, 15)] for y, w in zip(ys, W)])
        M.add('break_core', 'torn', facing(k.sheet(G, smooth=False), (-s, 0, 0)), .95)
        for z in np.arange(-12.6, 12.7, 1.4):                     # stiffeners
            lo = next((y for y, w in zip(ys, W) if w > abs(z) + .2), None)
            if lo is not None:
                a, b = sorted((x - s * .16, x - s * .42))
                M.add('break_core', 'torn', k.box(a, b, lo, y1, z - .06, z + .06, 'tb'), .8)


def build(M):
    before = M.rng
    M.rng = np.random.default_rng(220)
    plates(M)
    strips(M)
    sides(M)
    pipes(M)
    walls(M)
    machinery_ends(M)
    M.rng = before
