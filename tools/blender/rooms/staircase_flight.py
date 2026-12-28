"""One storey of the grand staircase: the splayed central flight, its landing, and the two side flights along the clock wall.

Heights here are local: A deck is 0 and every deck is level. staircase.py bends the whole to the ship's sheer afterwards.
"""
import math

import numpy as np

from rooms import common as c
from rooms import staircase_parts as p
from rooms.staircase_parts import BRASS, GILT, OAK, Run

AFT, GO = 30.25, .2818                                   # nosing of the bottom step on the centre line, and the going
LAND, WALL = 33.35, 35.10                                # edge of the landing, face of the clock wall
IN, OUT = 1.20, 3.05                                     # half the landing, half the opening
STEP = (OUT - IN) / 6                                    # going of the side flights
HALF = [2.62, 2.453, 2.158, 1.885, 1.702, 1.572, 1.472, 1.398, 1.350, 1.313, 1.281, 1.240]      # half breadth of each tread
NEWEL, TOP = (31.07, 2.55), (33.30, 1.31)                # centres of the outer newel and the landing newel


def bow(k, z):
    return .568 * max(0.0, 1 - k / 11) ** 1.25 * (z / 2.6) ** 2


def front(k, z):
    return AFT + k * GO + bow(k, z)


class Flight:
    """Measures of one storey. low, high: the decks it joins."""

    def __init__(self, low, high):
        self.low, self.high = low, high
        self.r = (high - low) / 19
        self.land = low + 12 * self.r

    def side(self, z):
        """The line of nosings of a side flight at |z|."""
        return self.land + self.r * (1 + (abs(z) - IN) / STEP)

    def mid(self, x):
        return self.low + self.r * (1 + (x - AFT) / GO)


# ------------------------------------------------------------------ steps

def strip(rows, mat, out, light='map', uvs=None):
    """A grid of faces through rows of points, turned to face `out`."""
    R = np.asarray(rows, float)
    m, n = R.shape[:2]
    V = R.reshape(-1, 3)
    F = [[i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k] for i in range(m - 1) for k in range(n - 1)]
    Q = V[np.array(F)]
    n_ = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]) @ np.asarray(out, float)
    if n_[np.abs(n_).argmax()] < 0:                                            # judged by the face that shows it best
        F = [f[::-1] for f in F]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[0], axis=0), axis=1))])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[:, n // 2], axis=0), axis=1))])
    uv = [(s[i % n], t[i // n]) for f in F for i in f]
    c.mesh(V, F, mat, uv=uv, light=light, angle=40)


def tread(P, N, y0, y1, back, light='map', screws=0.0):
    """A step. P: the nosing in plan, N: which way it faces, y0-y1: riser, back: the line behind, point for point."""
    P, N = np.asarray(P, float), np.asarray(N, float)
    N = N / np.linalg.norm(N, axis=1, keepdims=True)
    at = lambda d, y: np.column_stack([P[:, 0] + N[:, 0] * d, np.full(len(P), y), P[:, 1] + N[:, 1] * d])
    m = len(P) // 2
    out = np.array([N[m, 0], .3, N[m, 1]])
    strip([at(-.030, y0 - .006), at(-.030, y1 - .044), at(-.012, y1 - .024)], OAK, out, light)
    strip([at(-.012, y1 - .024), at(.0015, y1 - .021), at(.0010, y1 - .001), at(-.041, y1 + .0012)], BRASS, out, 'fine')
    if screws:
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        for s in np.arange(screws / 2, L[-1], screws):
            x, z = np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])
            nx, nz = np.interp(s, L, N[:, 0]), np.interp(s, L, N[:, 1])
            q = .0042
            V = [(x - nx * .021 + q * math.cos(a), y1 + .0012, z - nz * .021 + q * math.sin(a)) for a in np.arange(5) * math.tau / 5] + [(x - nx * .021, y1 + .0022, z - nz * .021)]
            c.mesh(V, [[(k + 1) % 5, k, 5] for k in range(5)], BRASS, uv=np.zeros((15, 2)), light='fine', angle=5)
    a, b = at(-.040, y1), np.column_stack([np.asarray(back)[:, 0], np.full(len(P), y1), np.asarray(back)[:, 1]])
    strip([a, b], 'lino_cream', (0, 1, 0), light)


def steps(f, fine=True):
    """The twelve risers of the central flight; the last is the edge of the landing."""
    line = lambda k, n: [(front(k, z), z) for z in np.linspace(-HALF[k] - .03, HALF[k] + .03, n)]
    for k in range(12):
        n = ([13, 13, 11, 11, 9, 9, 7, 7, 5, 5, 5, 5] if fine is not None else [9, 9, 7, 7, 7, 5, 5, 5, 3, 3, 3, 3])[k]
        if k == 0:                                                             # the bottom step wraps round the newels
            U = np.linspace(-1, 1, n)
            P = [(front(0, 2.2 * u), 2.2 * u) for u in U]
            B = [(front(1, HALF[1] * u) + .036, HALF[1] * u) for u in U]
            end = c.curve([(front(0, 2.2), 2.2, 0), (30.735, 2.42, 0), (30.805, 2.66, 0), (30.925, 2.83, 0), (31.07, 2.885, 0), (31.23, 2.84, 0), (31.32, 2.70, 0), (31.33, 2.52, 0), (31.31, 2.30, 0)], 3)[:, :2]
            tan = np.gradient(end, axis=0)
            N1 = np.column_stack([-tan[:, 1], tan[:, 0]])
            N0 = np.array([(-1, bow(0, 1) * 2 * z) for _, z in P])
            tread(P, N0, f.low, f.low + f.r, B, screws=.16 if fine else 0)
            hub = np.repeat([(31.10, 2.50)], len(end), 0)
            for s in (1, -1):
                with c.frame((0, 0, 0), scale=(1, 1, s)):
                    tread(end, N1, f.low, f.low + f.r, hub, screws=.16 if fine else 0)
                    c.mesh([(P[-1][0], f.low + f.r - .0005, 2.2), (31.10, f.low + f.r - .0005, 2.50), (B[-1][0] + .1, f.low + f.r - .0005, B[-1][1]), (B[-1][0] - .1, f.low + f.r - .0005, B[-1][1] - .15)], [[0, 1, 2, 3]], 'lino_cream', light='fine')
            continue
        P = line(k, n)
        N = np.array([(-1, .568 * max(0, 1 - k / 11) ** 1.25 * 2 * z / 2.6 ** 2) for _, z in P])
        w = HALF[min(k + 1, 11)] + .03
        B = [(front(k + 1, z) + .036, z) for z in np.linspace(-w, w, n)] if k < 11 else [(LAND + .06, z) for z in np.linspace(-IN, IN, n)]
        tread(P, N, f.low + k * f.r, f.low + (k + 1) * f.r, B, screws=.16 if fine and k < 6 else 0)
    # the landing, and the side flights
    c.quad((LAND + .058, f.land, IN), (WALL, f.land, IN), (WALL, f.land, -IN), (LAND + .058, f.land, -IN), 'lino_cream', light='map')
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            for j in range(7):
                z = IN + j * STEP
                P = [(x, z) for x in np.linspace(LAND - .03, WALL, 4)]
                B = [(x, z + (STEP + .036 if j < 6 else .041)) for x, _ in P]
                tread(P, [(0, -1)] * len(P), f.land + j * f.r, f.land + (j + 1) * f.r, B, screws=.17 if fine else 0)


# ------------------------------------------------------------------ balustrades

def outer(f):
    """The line of the outer balustrade, starboard side."""
    r = f.r
    P = [(NEWEL[0], NEWEL[1], f.low + 1.98 * r)]
    for k in range(2, 11):
        P.append((front(k, HALF[k]), HALF[k] + .065, f.low + (k + 1) * r))
    P[1] = (P[1][0] + .012, P[1][1], P[1][2])
    P.append((TOP[0], TOP[1], f.mid(TOP[0])))
    Q = c.curve(P, 5)
    for _ in range(12):                                                        # one sweeping line, no kinks
        Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    return Run(Q[:, :2], Q[:, 2])


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def mid_post(line, s, w, fine, k=0):
    x, h, z = line.at(s)
    a, b = line.at(s - .05), line.at(s + .05)
    t = b - a
    slope = abs(t[1]) / math.hypot(t[0], t[2])
    p.post(x, z, h + .195 - slope * w / 2 - .02, h + .70 + slope * w / 2, w=w, carved='bd', base=False, cap=False, drops=('drop0', 'drop2') if fine else ('drop_far',), seed=k, turn=math.atan2(-t[2], t[0]))


def rails(f, fine=True, posts_above=True, centre=True):
    drops = ('drop0', 'drop1', 'drop2') if fine else ('drop_far',)
    y = f.low + f.r
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            L = outer(f)
            m = float(np.interp(31.87, L.P[:, 0], L.s))
            cells = [(.170, m - .115, 'key'), (m + .115, L.L - .150, 'key')]
            p.balustrade(L, cells, hang=(p.STRING, 1), fine=fine, lift=lambda q: .075 * (1 - ease(q / .42)))
            mid_post(L, m, .13, fine, 1)
            p.post(*NEWEL, y, f.low + 1.285, w=.25, carved='abc' if fine is not None else 'c', drops=drops, seed=0)
            p.finial(NEWEL[0], f.low + 1.285, NEWEL[1], fine)
            # landing newel, with a turned drop below
            p.post(*TOP, f.land - .02, f.land + 1.08, w=.21, carved='ad', drops=drops, seed=1)
            p.finial(TOP[0], f.land + 1.08, TOP[1], fine)
            pendant(TOP[0], f.land, TOP[1], .21)
            # along the side flight
            S = Run([(33.33, TOP[1]), (33.33, OUT)], [f.side(TOP[1]), f.side(OUT)])
            n = lambda q: .105 * ease((q - (S.L - .34)) / .22)
            p.balustrade(S, [(.150, S.L - .150, 'oval')], hang=(p.STRING, 1), fine=fine, lift=n)
    if centre:
        centre_rail(f, fine)
    soffits(f)


def pendant(x, y, z, w):
    with c.frame((x, 0, z)):
        p.square([(0, y - .354), (0, y - .335), (0, y - .19), (0, y - .06)], w, OAK)
        p.square([(-w / 2, y - .400), (-w / 2 + .03, y - .400), (-.030, y - .392), (-.014, y - .384), (.012, y - .376), (.012, y - .362), (0, y - .354)], w, OAK)
        c.lathe([(0, y - .525), (.018, y - .520), (.030, y - .505), (.024, y - .488), (.044, y - .470), (.052, y - .445), (.040, y - .420), (.030, y - .410), (.034, y - .398)], OAK, seg=10, light='fine')


def centre_rail(f, fine):
    """The balustrade up the middle: its rail curls down on to the pedestal, and ends against a slim post on the landing."""
    x0, x1 = 30.70, TOP[0]
    L = Run([(x0, 0), (x1, 0)], [f.mid(x0), f.mid(x1)])
    a = 30.98 - x0
    cells = [(30.885 - x0, 31.635 - x0, 'none'), (31.945 - x0, x1 - .065 - x0, 'none')]
    L.sweep(p.FOOT, OAK)
    L.sweep(p.CAP, OAK, a=a, caps=True)
    L.sweep([(-.052, -.30), (.052, -.30), (.052, 0), (-.052, 0)], OAK)
    p.balustrade(L, cells, fine=fine, foot=False, cap=False)
    mid_post(L, 31.79 - x0, .125, fine)
    # the curl
    P0 = np.array([30.98, f.mid(30.98) + .766])
    d = np.array([1, f.r / GO])
    P = [P0, P0 - d * .15, np.array([30.725, f.low + 1.215]), np.array([30.715, f.low + 1.045])]
    t = np.linspace(0, 1, 11)[:, None]
    B = (1 - t) ** 3 * P[0] + 3 * t * (1 - t) ** 2 * P[1] + 3 * t * t * (1 - t) * P[2] + t ** 3 * P[3]
    T = np.gradient(B, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    up = np.column_stack([T[:, 1], -T[:, 0]])                                   # square to the curl
    w = np.clip(t * 3, 0, 1)
    up = np.array([0, 1]) * (1 - w) + up * w
    Q = [(x, y - .766) for x, y in p.CAP]
    p.loft(Q, [(x, y, 0) for x, y in B][::-1], [(0, 0, 1)] * len(B), [(u[0], u[1], 0) for u in up][::-1], OAK)
    # the post at the top
    with c.frame((x1, 0, 0)):
        h = f.mid(x1)
        c.box((-.05, .05), (f.land - .1, h + .80), (-.055, .055), OAK, bevel=.006, drop='y- y+', light='fine')
        p.square([(0, f.land - .02), (.014, f.land - .01), (.014, f.land + .10), (.006, f.land + .115), (0, f.land + .13)], .10, OAK, d=.11)
        c.sweep([(.046, h + .784), (.060, h + .791), (.066, h + .806), (.083, h + .817), (.087, h + .833), (.079, h + .846), (.048, h + .858), (0, h + .862)], [(-.052, 0, .0), (.052, 0, .0), (.052, 0, -.0001), (-.052, 0, -.0001)], OAK, light='fine')


def soffits(f):
    """The undersides: seen from the deck below."""
    L = outer(f)
    keep = np.unique(np.searchsorted(L.s, L.marks(0, L.L, None, .004)).clip(0, len(L.P) - 1))
    A = np.array([(L.P[i, 0], L.h[i] - .285, L.P[i, 1]) for i in keep])
    B = A * [1, 1, -1]
    rows = [A + (B - A) * t for t in (0, 1)]
    strip(rows, OAK, (0, -1, 0), 'map')
    for x in (31.9, 32.7):                                       # ribs across
        z = float(np.interp(x, L.P[:, 0], L.P[:, 1]))
        h = f.mid(x) - .285
        c.sweep([(-.05, -.02), (.05, -.02), (.06, -.012), (.06, .01), (-.06, .01), (-.06, -.012)], [(x, h - .012, -z), (x, h - .012, z)], OAK, step=.42, light='fine', caps=False)
    c.box((33.24, 33.42), (f.land - .30, f.land - f.r - .003), (-IN - .02, IN + .02), OAK, bevel=.006, drop='y+ z- z+')   # under the last tread
    c.box((33.33, 33.42), (f.land - f.r - .01, f.land - .130), (-IN - .02, IN + .02), OAK, bevel=0, drop='y+ y- z- z+')
    y = f.land + f.r - .285
    c.quad((33.38, y, IN), (33.38, y, -IN), (WALL, y, -IN), (WALL, y, IN), OAK, light='map')
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            c.mesh([(33.33, y, IN), (WALL, y, IN), (WALL, f.high - .285, OUT), (33.33, f.high - .285, OUT)], [[3, 2, 1, 0][::-1]], OAK, light='map')
            for z in (2.12,):
                h = f.side(z) - .297
                c.sweep([(-.05, -.02), (.05, -.02), (.06, -.012), (.06, .01), (-.06, .01), (-.06, -.012)], [(33.36, h, z), (WALL, h, z)], OAK, step=.45, light='fine', caps=False)


def pedestal(f, fine=True, cherub=False):
    """The post at the foot of the flight, with the bronze boy on A deck."""
    x, y0, y1 = 30.46, f.low + f.r, f.low + 1.06
    w, d = .40, .30
    with c.frame((x, 0, 0)):
        b0, t = y0 + .19, y1 - .10
        prof0 = [(.040, y0 - .02), (.040, y0 + .115), (.030, y0 + .130), (.030, y0 + .142), (.012, y0 + .165), (0, y0 + .19)]
        prof1 = [(0, t), (.006, t + .006), (.006, t + .018), (.018, t + .034), (.036, t + .050), (.041, t + .064), (.041, t + .084), (.030, t + .10)]
        # corners set back in a notch
        q = .038
        X, Z = w / 2, d / 2
        O = [(-X, -Z + q), (-X, Z - q), (-X + q, Z - q), (-X + q, Z), (X - q, Z), (X - q, Z - q), (X, Z - q), (X, -Z + q), (X - q, -Z + q), (X - q, -Z), (-X + q, -Z), (-X + q, -Z + q)]
        ring = [(a, 0, b) for a, b in O]
        c.sweep(prof0, ring, OAK, closed=True, shut=False, light='fine')
        c.sweep(prof1, ring, OAK, closed=True, shut=False, light='fine')
        c.sweep([(0, b0), (0, (b0 + t) / 2), (0, t)], ring, OAK, closed=True, shut=False, light='fine')
        k = w / 2 + .028
        c.quad((-k, y1, Z + .028), (k, y1, Z + .028), (k, y1, -Z - .028), (-k, y1, -Z - .028), OAK, light='fine')
        dr = ('drop0', 'drop1', 'drop2', 'drop1')
        for i, (o, rt, ww) in enumerate((((-X, 0, 0), (0, 0, 1), d - 2 * q), ((0, 0, Z), (1, 0, 0), w - 2 * q), ((0, 0, -Z), (-1, 0, 0), w - 2 * q))):
            with c.frame(np.array(o) + np.cross(rt, (0, 1, 0)) * .001, right=rt):
                p.nest(p.rect(-ww / 2, ww / 2, b0 + .005, t - .005), [(0, .0), (.010, .006), (.022, .006), (.028, .0005)], OAK, light='fine', field_mat=p.SHADE)
                h = t - b0 - .10
                with c.frame((0, (b0 + t) / 2, .001), scale=((ww - .062) / .066, h / .585, 1.1)):
                    p.carve(p.tidy(dr[i] if fine else 'drop_far'), OAK)
    if cherub:
        with c.frame((x - .02, y1, 0), right=(0, 0, 1)):
            for n in ('cherub', 'cherub_head'):
                p.carve(p.tidy(n), 'metal_bronze', angle=80)
            c.lathe([(.150, -.036), (.158, -.030), (.156, -.010), (.140, .004), (.120, .012), (.0, .020)], 'metal_bronze', seg=24, light='fine')
            with c.frame((.119, 1.165, .123)):
                p.carve(p.tidy('flame'), 'glow_flame', angle=80)
                c.lamp((0, .12, 0), 22, radius=.05)
