"""The forward grand staircase in the wreck: an open shaft from the torn boat deck down to a heap on D deck.

What is there, and what is not, follows docs/research/wreck.md, section 2. Every outline is ours.
"""
import math

import numpy as np

from rooms import common as c
from rooms import wreck_kit as k
from rooms.wreck_kit import BRASS, GLASS, STEEL, WOOD, hole, n2, noise, rect, ring, wall

Y = {'boat': 28.35, 'A': 25.45, 'B': 22.73, 'C': 19.86, 'D': 17.08}
X0, X1, FWD, AFT, SIDE = 23.5, 37.4, 35.15, 25.30, 8.5
RISE = lambda x: (np.asarray(x) - 30) * .0099                  # the sheer
# ------------------------------------------------------------------ decks

def boat(x, z):
    """Where the dome and the house round it stood there is now a hole about 12 metres across."""
    r = ring(x, z, 30.9, .5, 5.7, 5.5) + 1.15 * n2(x, z, 2.1, 3) + .42 * n2(x, z, .7, 4)
    return np.minimum(r, .75 + 1.1 * n2(x, z, 1.5, 6))


def well(seed, x0=27.9, x1=35.4, w=3.15, eat=.9):
    def f(x, z):
        r = hole(x, z, x0, x1, -w, w) + .55 * n2(x, z, 1.3, seed) + .22 * n2(x, z, .4, seed + 1)
        return np.minimum(r, eat + 1.25 * n2(x, z, 1.35, seed + 2))
    return f


DECKS = {'boat': boat, 'A': well(21), 'B': well(31, x0=28.2, eat=.8), 'C': well(41, x0=28.0, w=3.0, eat=.85)}


def deck(name, a_metre):
    y, f = Y[name], DECKS[name]
    pl = k.plate(lambda u, v: f(u, -v), (X0, X1), (-9.7, 9.7), (0, y, 0), (1, 0, 0), (0, 0, -1), t=.026, h=.12, inner=.5,
                 bend=lambda u, v: RISE(u) - .16 * np.exp(-np.maximum(f(u, -v), 0) * 1.6) * (1 + n2(u, -v, 1.7, 9)), seed=len(name) * 5 + ord(name[0]), wrinkle=.035)
    k.fringe(pl.edges, a_metre, L=(.08, .85), r=(.017, .046), seed=ord(name[0]), where=lambda p: 1 if abs(p[2]) < 7.6 and 24.4 < p[0] < 36.4 else .2)
    rng = k.dice(ord(name[0]) + 1)
    # the beams run across the ship and outlast the plate they carried
    for i, x in enumerate(np.arange(X0 + .3, X1, .914)):
        z = np.arange(-9.7, 9.71, .2)
        ok = f(np.full_like(z, x), z) > -rng.uniform(.05, .75)
        runs = np.flatnonzero(np.diff(np.r_[False, ok, False]))
        for a, b in zip(runs[::2], runs[1::2]):
            if b - a < 4:
                continue
            ends = [(x, z[a]), (x, z[b - 1])]
            path = [(x + rng.normal(0, .02), y + float(RISE(x)) - .03 - .05 * (abs(q) < 5.5), q) for q in np.linspace(z[a], z[b - 1], max(2, (b - a) // 6))]
            free = [abs(e[1]) < 9.4 for e in ends]
            for e, s in ((0, 1), (-1, -1)):                                          # the free end sags
                if free[0 if e == 0 else 1]:
                    path[e] = (path[e][0] + rng.normal(0, .05), path[e][1] - rng.uniform(.02, .24), path[e][2])
            P = k.bar(path, 0, 0, STEEL, seed=i + ord(name[0]), section=k.ANGLE, step=.4)
            low = np.array([P[:-1] - [0, .175, 0], P[1:] - [0, .175, 0]]).transpose(1, 0, 2)
            k.fringe(low, 4.4 if name == 'boat' or name == 'A' else 2.4, L=(.06, .50), r=(.013, .034), seed=i * 3 + ord(name[0]), sides=5, where=lambda p: float(np.clip(1.25 - .45 * f(np.array([p[0]]), np.array([p[2]]))[0], .03, 1)))
    for z in (-3.45, 3.45, -6.4, 6.4):                                               # and two girders each side along her
        x = np.arange(X0, X1, .25)
        ok = f(x, np.full_like(x, z)) > -.25
        runs = np.flatnonzero(np.diff(np.r_[False, ok, False]))
        for a, b in zip(runs[::2], runs[1::2]):
            if b - a > 4:
                P = k.bar([(q, y + float(RISE(q)) - .24, z + rng.normal(0, .015)) for q in np.linspace(x[a], x[b - 1], max(2, (b - a) // 6))], .05, .16, STEEL, seed=int(z * 9))
                k.fringe(np.array([P[:-1] - [0, .08, 0], P[1:] - [0, .08, 0]]).transpose(1, 0, 2), 1.6, L=(.05, .34), seed=int(z * 5) + 70, sides=5)


def silt(name, seed):
    f, y = DECKS[name], Y[name]
    k.ground((X0, X1), (-9.6, 9.6), lambda x, z: y + RISE(x) + .015 + .10 * np.clip(n2(x, z, 1.8, seed) + .2, 0, 1) + .16 * np.exp(-np.abs(np.abs(z) - 8.3) * 1.3) - .55 * np.exp(-np.maximum(f(x, z), 0) * 6),
             h=.25 if name in ('boat', 'A') else .38, keep=lambda x, z: f(x, z) + .01, seed=seed, lumps=.03)


# ------------------------------------------------------------------ walls

def panelling(p, right, w, h, seed):
    """What is left of an oak panel: its frame, and part of its field."""
    U = np.array(right, float)
    N = np.cross(U, (0, 1, 0))
    p = np.array(p, float) + N * .05
    rng = k.dice(seed)
    q = rng.uniform(.15, .75)
    k.plate(lambda s, y: np.minimum(q * .5 + .5 * noise(np.column_stack([s.ravel(), y.ravel() * .45, np.full(s.size, seed)]), .5, seed, 4).reshape(s.shape), rect(s, y, 0, w, 0, h)),
            (0, w), (0, h), p, U, (0, 1, 0), WOOD, t=.02, h=.055, inner=.3, seed=seed, wrinkle=.02)
    P = p + N * .022
    for s in (0, w):
        if rng.uniform() < .85:
            k.plank(P + U * s, P + U * (s + rng.normal(0, .03)) + [0, h * rng.uniform(.55, 1), 0], .10, .035, up=N, seed=seed + int(s * 10))
    for y in (.06, h * .36, h):
        if rng.uniform() < .75:
            k.plank(P + [0, y, 0], P + U * w * rng.uniform(.6, 1) + [0, y - rng.uniform(0, .06), 0], .10, .035, up=N, seed=seed + int(y * 20) + 3)


def walls():
    door = lambda s, y, w=.72, h=2.05: (s - w, s + w, y, y + h)
    for a, b, e, sd in (('C', 'D', .8, 61), ('B', 'C', .75, 62), ('A', 'B', .75, 63), ('boat', 'A', .62, 64)):
        y0, y1 = Y[b], Y[a] - .02
        dy = float(RISE(FWD))
        # the wall ahead, where the landings and the clock stood; the lifts are behind it
        wall((FWD, -9.6), (FWD, 9.6), y0 + dy, y1 + dy, [door(9.6 - 4.37, y0, .7), door(9.6 + 4.37, y0, .7)], e, sd, rot=(9.6 + (.9 if b == 'B' else -.5), 1.5, 2.1, 1.0) if b != 'D' else None)
        dy = float(RISE(AFT))
        wall((AFT, 9.6), (AFT, -9.6), y0 + dy, y1 + dy, [door(9.6 - 4.9, y0, .9), door(9.6 + 4.9, y0, .9)], e, sd + 10)
        for s in (1, -1):
            w = [door(q, y0, .8) for q in ((27.2 - X0, 33.6 - X0) if b != 'D' else (28.4 - X0,))]
            wall((X0, s * SIDE), (X1, s * SIDE), y0, y1, [(q[0], q[1], q[2], q[3]) for q in w], e, sd + 20 + s)
    # the house on the boat deck has fallen in: stumps of its walls, leaning
    y = Y['boat']
    rag = lambda seed, lo, hi: (lambda s: lo + (hi - lo) * np.clip(.5 + .9 * noise(np.column_stack([np.ravel(s), np.zeros(np.size(s)), np.zeros(np.size(s))]), 1.5, seed, 3), 0, 1).reshape(np.shape(s)))
    wall((FWD + .3, -8.2), (FWD + .3, 8.2), y + .05, y + 3.0, eat=.75, seed=81, lean=.34, crest=rag(82, .25, 2.7))
    wall((AFT - .1, 8.2), (AFT - .1, -8.2), y - .04, y + 2.7, eat=.7, seed=83, lean=-.42, crest=rag(84, .2, 1.9))
    wall((X0, SIDE - .1), (X1, SIDE - .1), y, y + 2.9, eat=.75, seed=85, lean=-.30, crest=rag(86, .3, 2.5))
    wall((X1, -SIDE + .1), (X0, -SIDE + .1), y, y + 2.9, eat=.75, seed=87, lean=-.22, crest=rag(88, .2, 2.2))
    # one sheet of its roof still hangs into the shaft from the forward edge
    pl = k.plate(lambda u, v: np.minimum(rect(u, v, -2.1, 1.7, -.1, 3.3), .42 + .9 * n2(u, v, 1.1, 91)), (-2.1, 1.7), (-.1, 3.3), (36.3, 28.75, 4.0), (0, 0, 1), np.array([-.86, -.51, 0]),
                 h=.1, inner=.4, bend=lambda u, v: .16 * u * u - .10 * v * v, seed=92, wrinkle=.06)
    k.fringe(pl.edges, 6, L=(.08, .8), r=(.012, .036), seed=93)


def lifts():
    """The shaft behind the forward wall, its iron grille still across part of it."""
    for z0 in (3.55, -5.2):
        for y in (Y['A'], Y['B']):
            x = FWD + .55
            y0 = y + float(RISE(x))
            rng = k.dice(int(z0 * 10 + y))
            for z in np.arange(z0, z0 + 1.66, .11):
                top = 2.1 * (1 if rng.uniform() < .8 else rng.uniform(.3, .8))
                k.tube(c.curve([(x, y0, z), (x + rng.normal(0, .02), y0 + top * .5, z + rng.normal(0, .012)), (x, y0 + top, z)], 3), .011, STEEL, 5, eat=.004, seed=int(z * 100))
            for h in (.06, .72, 1.4, 2.08):
                k.tube([(x, y0 + h, q) for q in np.linspace(z0, z0 + 1.62, 7)], .015, STEEL, 5, eat=.006, seed=int(h * 50))
            for i in range(7):                                                       # scrolls between the bars
                for h in (.40, 1.06, 1.74):
                    if rng.uniform() < .72:
                        a = np.linspace(0, 5.2, 12)
                        r = .085 * (1 - a / 7.5)
                        z = z0 + .11 + .23 * i
                        k.tube(np.column_stack([np.full(12, x - .012), y0 + h + r * np.cos(a), z + r * np.sin(a)]), .007, STEEL, 4, eat=.002)
            k.fringe([((x, y0 + 2.08, z0), (x, y0 + 2.08, z0 + 1.62))], 7, L=(.05, .5), seed=int(z0))


# ------------------------------------------------------------------ what still stands and hangs

def pillars():
    for name, top, spots in (
        ('A', 'boat', [(28.75, 6.3, 1, .02), (31.5, 6.3, 1, -.015), (28.75, -6.3, 1, .0), (31.5, -6.3, .62, .05), (26.95, 3.45, 1, .01), (26.95, -3.45, .8, -.03), (33.9, 6.35, 1, 0), (33.9, -6.3, 1, .01)]),
        ('B', 'A', [(26.95, 3.4, 1, 0), (26.95, -3.4, 1, .01), (29.6, 6.3, 1, .02), (29.6, -6.3, .7, .04), (32.6, 6.3, 1, 0), (32.6, -6.3, 1, -.02)]),
        ('C', 'B', [(26.95, 3.4, 1, 0), (26.95, -3.4, .55, .06), (31.0, 6.0, 1, .02), (31.0, -6.0, 1, 0)]),
        ('D', 'C', [(26.8, 3.4, 1, 0), (26.8, -3.4, 1, .03), (30.5, 5.6, 1, .0), (30.5, -5.6, 1, .02), (34, 5.6, 1, 0), (34, -5.6, 1, 0)])):
        for i, (x, z, much, lean) in enumerate(spots):
            y0 = Y[name] + float(RISE(x))
            full = Y[top] + float(RISE(x)) - .30 - y0
            k.pillar(x, z, y0, y0 + full * much, seed=i * 7 + ord(name[0]), lean=(lean, -lean * .6), top=much == 1)
            if much == 1:
                r = k.dice(i)
                k.fringe([((x - .1, y0 + full, z - .1), (x + .1, y0 + full, z + .1))], 14, L=(.05, .35), r=(.008, .02), seed=i + 5)


def lamp(at, seed=0, live=True, scale=1.0):
    """A small crystal lamp hanging by its wire: a ring, strings of beads, and what grows on it."""
    x, y, z = at
    R = .17 * scale
    k.tube([(x + R * math.cos(a), y, z + R * math.sin(a)) for a in np.linspace(0, math.tau, 21)], .017 * scale, BRASS, 7, eat=.005, seed=seed)
    k.tube([(x + R * .62 * math.cos(a), y + .10 * scale, z + R * .62 * math.sin(a)) for a in np.linspace(0, math.tau, 17)], .010 * scale, BRASS, 6, eat=.004, seed=seed + 1)
    rng = k.dice(seed)
    for i in range(26):
        a = i * math.tau / 26
        d = np.array([math.cos(a), 0, math.sin(a)])
        lost = rng.uniform() < .16
        path = [np.array([x, y, z]) + d * R * q + [0, h * scale, 0] for q, h in ((1, -.01), (.96, -.05), (.82, -.10), (.58, -.145), (.30, -.17), (.06, -.18))]
        if lost:
            path = path[:3] + [path[2] + [0, -.06 * scale, 0]]
        P = c.curve(path, 3)
        k.beads(P, .0105 * scale, GLASS, seed=seed + i)
        if i % 3 == 0:
            k.tube(c.curve([np.array([x, y, z]) + d * R * q + [0, h * scale, 0] for q, h in ((1, .0), (.9, .05), (.62, .10), (.2, .17), (0, .22))], 3), .006 * scale, BRASS, 5)
    k.fringe([((x + R * math.cos(a), y, z + R * math.sin(a)), (x + R * math.cos(a + .4), y, z + R * math.sin(a + .4))) for a in np.arange(0, 6.2, .4)], 11, L=(.03, .16), r=(.005, .012), seed=seed)
    if live:
        k.coral((x - R * .8, y + .02, z + R * .55), .30 * scale, seed + 3, 9)
        k.coral((x + R * .5, y + .09, z - R * .5), .18 * scale, seed + 8, 5)


def lamps():
    k.wire([(30.21, 28.14, -4.70), (30.20, 27.9, -4.72), (30.24, 27.62, -4.69), (30.2, 27.27, -4.7)], .008, seed=4)
    k.tube([(30.2, 27.27, -4.7), (30.2, 27.14, -4.7)], .022, BRASS, 7, eat=.006)
    lamp((30.2, 27.04, -4.7), 5, scale=1.35)
    for x, y, z, s in ((27.6, 24.92, 6.9, 6), (33.0, 24.88, -7.1, 7), (26.4, 27.6, 5.4, 8)):
        k.wire([(x, y + .42, z), (x + .02, y + .3, z + .02), (x, y + .22, z)], .007, seed=s)
        lamp((x, y, z), s, live=False)


def cables():
    rng = k.dice(17)
    for name, n in (('boat', 46), ('A', 30), ('B', 18), ('C', 14)):
        f = DECKS[name]
        got = 0
        while got < n:
            x, z = rng.uniform(X0 + .5, X1 - .5), rng.uniform(-8.2, 8.2)
            q = float(f(np.array([x]), np.array([z]))[0])
            if not .02 < q < (.5 if name != 'boat' else .9):
                continue
            k.dangle((x, Y[name] + float(RISE(x)) - .16, z), rng.uniform(.4, 2.3) ** 1.0, rng.uniform(.005, .013), seed=got * 3 + ord(name[0]))
            got += 1
    k.wire([(26.4, 28.1, -4.6), (28.6, 26.9, -3.0), (31.2, 26.2, -1.8), (33.6, 26.7, -1.2), (35.1, 27.9, -1.5)], .013, seed=71)
    k.wire([(27.8, 25.2, 3.0), (29.3, 23.6, 2.2), (31.8, 23.0, 2.4), (34.4, 24.4, 2.9)], .016, seed=72)
    k.wire([(28.3, 22.6, -2.9), (29.4, 20.6, -2.4), (30.2, 19.0, -2.0), (30.8, 18.6, -1.4)], .013, seed=73)


# ------------------------------------------------------------------ the bottom

def floor(x, z):
    return Y['D'] + .05 + 2.05 * np.exp(-(((x - 31.3) / 2.9) ** 2 + ((z - .1) / 2.3) ** 2)) + .75 * np.exp(-(((x - 28.4) / 1.7) ** 2 + ((z + 1.9) / 1.9) ** 2)) + .24 * n2(x, z, 1.5, 51) + .5 * np.exp(-np.abs(x - 35.0) * 1.6)


def heap():
    k.ground((22.4, 38.4), (-10.6, 10.6), floor, h=.26, seed=5, lumps=.05)
    at = lambda x, z: float(floor(np.array([x]), np.array([z]))[0])
    rng = k.dice(23)
    for i in range(34):
        x, z = rng.normal(31.0, 2.1), rng.normal(0, 1.9)
        k.hang(k.scrap((x, at(x, z) + rng.uniform(.02, .34), z), rng.uniform(.25, .95), 200 + i, .45), 5, L=(.05, .3), seed=i)
    for i in range(46):
        x, z = rng.normal(31.0, 1.9), rng.normal(0, 1.7)
        k.bent((x, at(x, z) - .1, z), rng.uniform(.7, 2.4), rng.uniform(.012, .034), 300 + i)
    for i in range(20):                                                              # timbers, rotted at the ends
        x, z = rng.normal(31.0, 2.3), rng.normal(0, 2.2)
        a, L, t = rng.uniform(0, math.tau), rng.uniform(.7, 2.2), rng.uniform(-.1, .45)
        q = np.array([x, at(x, z) + .10, z])
        k.plank(q, q + np.array([math.cos(a), t, math.sin(a)]) * L, rng.uniform(.06, .16), rng.uniform(.03, .08), seed=400 + i)
    # curved ribs of a frame, crushed: twisted iron, as one saw it from above
    for i in range(7):
        a0 = i * .42 - 1.2
        p = []
        for q in np.linspace(0, 1, 7):
            r = 2.6 * (1 - q * .92)
            p.append((31.4 + r * math.cos(a0 + q * .5), 18.0 + 1.75 * math.sin(q * 1.9) + .22 * math.sin(i * 2.1 + q * 7), .2 + r * math.sin(a0 + q * .5) * .9))
        P = k.bar(c.curve(p, 3), .05, .035, STEEL, step=.22, eat=.016, seed=500 + i)
        k.fringe(np.array([P[:-1], P[1:]]).transpose(1, 0, 2), 4, L=(.04, .3), r=(.008, .022), seed=i + 60, sides=5)
    for q in (.35, .62):
        r = 2.6 * (1 - q * .92)
        k.bar([(31.4 + r * math.cos(a + q * .5), 18.0 + 1.75 * math.sin(q * 1.9) + .1 * math.sin(a * 5), .2 + r * math.sin(a + q * .5) * .9) for a in np.linspace(-1.2, 1.35, 12)], .04, .03, STEEL, step=.25, eat=.016, seed=int(q * 100))
    k.flakes(500, (27.5, 35), (-4.5, 4.5), at, 9)


def strewn():
    """Fallen pieces on the decks that remain."""
    rng = k.dice(31)
    for name, n, m in (('A', 16, 260), ('B', 12, 120), ('C', 10, 60), ('boat', 9, 80)):
        f, y = DECKS[name], Y[name]
        solid = lambda x, z: float(f(np.array([x]), np.array([z]))[0])
        got = 0
        while got < n:
            x, z = rng.uniform(25.6, 34.8), rng.uniform(-8.1, 8.1)
            if solid(x, z) < .3:
                continue
            q = (x, y + float(RISE(x)) + .10, z)
            if got % 3:
                k.scrap(q, rng.uniform(.18, .55), 600 + got + ord(name[0]), .16)
            else:
                a = rng.uniform(0, math.tau)
                k.plank(q, np.array(q) + [math.cos(a) * 1.3, rng.uniform(-.02, .12), math.sin(a) * 1.3], .10, .05, seed=got + ord(name[0]))
            got += 1
        k.flakes(m, (25.4, 35.0), (-8.3, 8.3), lambda x, z: y + float(RISE(x)) + .03 if solid(x, z) > .15 else None, seed=ord(name[0]))


def build():
    for name, a_metre in (('boat', 11), ('A', 10), ('B', 6), ('C', 4)):
        deck(name, a_metre)
    for i, name in enumerate('ABC'):
        silt(name, 100 + i)
    silt('boat', 104)
    walls()
    lifts()
    for i, (p, r, w) in enumerate((
        ((AFT + .02, Y['A'], 3.55), (0, 0, -1), 1.15), ((AFT + .02, Y['A'], 2.2), (0, 0, -1), 1.25), ((AFT + .02, Y['A'], .75), (0, 0, -1), 1.25), ((AFT + .02, Y['A'], -.8), (0, 0, -1), 1.25),
        ((AFT + .02, Y['A'], -2.3), (0, 0, -1), 1.2), ((FWD - .02, Y['A'], 5.4), (0, 0, 1), 1.2), ((FWD - .02, Y['A'], 6.8), (0, 0, 1), 1.2), ((FWD - .02, Y['A'], -6.7), (0, 0, 1), 1.2), ((FWD - .02, Y['A'], -8.1), (0, 0, 1), 1.1),
        ((AFT + .02, Y['B'], 3.4), (0, 0, -1), 1.3), ((AFT + .02, Y['B'], 1.4), (0, 0, -1), 1.3), ((AFT + .02, Y['B'], -1.2), (0, 0, -1), 1.3), ((FWD - .02, Y['B'], 5.5), (0, 0, 1), 1.3), ((FWD - .02, Y['B'], -7.0), (0, 0, 1), 1.3),
        ((AFT + .02, Y['D'], 2.2), (0, 0, -1), 1.3), ((AFT + .02, Y['D'], .6), (0, 0, -1), 1.3), ((AFT + .02, Y['D'], -1.4), (0, 0, -1), 1.3), ((FWD - .02, Y['D'], 5.4), (0, 0, 1), 1.3), ((FWD - .02, Y['D'], -6.7), (0, 0, 1), 1.3),
        ((28.4, Y['A'], SIDE - .02), (-1, 0, 0), 0), ((32.4, Y['A'], SIDE - .02), (-1, 0, 0), 1.3), ((30.9, Y['A'], SIDE - .02), (-1, 0, 0), 1.3), ((29.2, Y['A'], -SIDE + .02), (1, 0, 0), 1.3), ((30.8, Y['A'], -SIDE + .02), (1, 0, 0), 1.3))):
        if w:
            panelling((p[0], p[1] + float(RISE(p[0])) + .04, p[2]), r, w, 2.15, 700 + i)
    pillars()
    lamps()
    cables()
    heap()
    strewn()
    stand = lambda x, y, z, yaw, pitch: {'x': x, 'y': y, 'z': z, 'yaw': yaw, 'pitch': pitch}
    thing = lambda id, at, r, s: {'id': id, 'at': [round(float(q), 3) for q in at], 'r': r, 'stand': stand(*s)}
    return {
        'start': stand(26.95, 27.08, .5, 3, 4),
        'roam': [[24.3, 36.6], [17.5, 30.9], [-9.0, 9.0]],
        'above': {'at': [25.6, 38.6, 4.6], 'to': [34.3, 21.2, -1.1], 'angle': 33},
        'things': [
            thing('stairs', (31.3, 23.6, 0), 3.6, (27.4, 26.6, .5, 4, -24)),
            thing('dome', (30.9, 28.5, .5), 6.0, (28.6, 24.6, 1.3, 12, 58)),
            thing('lamp', (30.2, 27.02, -4.7), .3, (29.0, 27.05, -3.75, 40, -1)),
            thing('pillars', (28.75, 26.75, 6.3), .3, (27.5, 26.9, 4.9, -47, -4)),
            thing('panelling', (25.42, 26.5, 1.5), .4, (27.5, 26.8, 1.3, 185, -7)),
            thing('clock', (34.98, 28.6, 0), 1.2, (31.9, 28.5, .6, 10, 5)),
            thing('cherub', (30.44, 27.22, 0), 3.0, (28.6, 27.35, .8, 22, -4)),
            thing('balustrade', (30.0, 25.5, 3.6), .5, (29.0, 26.7, 1.9, -58, -30)),
            thing('lifts', (35.55, 26.5, 4.37), .5, (33.3, 26.7, 4.3, -2, -4)),
            thing('heap', (31.2, 19.1, 0), .7, (28.5, 21.6, 1.2, 20, -40)),
        ],
    }
