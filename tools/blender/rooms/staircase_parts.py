"""Building parts of the grand staircase: panelling, balustrades of wrought iron, posts, columns, windows, doors, lamps, seats.

All in the local frame that is open when a part is made (see common.py). Measures come from William Rau's photograph of
Olympic's staircase, whose camera was recovered from the plan; docs/research/room-staircase.md has the sources.
"""
import hashlib
import math
from pathlib import Path

import numpy as np

from rooms import common as c
from rooms import staircase_clock as CL
from rooms import staircase_sculpt as SC
from rooms.staircase_relief import Relief, smooth_path, spiral

SHADE = 'wood_shade'                             # the same oak where polish and dust have gathered: quirks and grounds
OAK, IRON, GILT, BRASS = 'wood_oak', 'metal_iron', 'metal_gilt', 'metal_brass'
CACHE = c.ROOT / 'tools/blender/out/rooms/staircase-carving'
GRADE = [2]                                      # how much is spent on what is being built: 2 boat and A decks, 1 B deck, 0 C deck
FLAT = 30.25                                     # this limit marks a framed panel, which takes one flat piece of the light map
CARVED = 78                                      # degrees: folds of carving softer than this are shaded round


# ------------------------------------------------------------------ carving, made once and kept

_shelf = {}


def carving(name, make, *key):
    """(V, F) of a carving, from the shelf if the scripts have not changed since."""
    src = b''.join((Path(__file__).parent / f'staircase_{m}.py').read_bytes() for m in ('relief', 'clock', 'sculpt')) + make.__code__.co_code + repr((name, key, make.__code__.co_consts)).encode()
    h = hashlib.sha1(src).hexdigest()[:12]
    if h not in _shelf:
        f = CACHE / f'{name}-{h}.npz'
        if not f.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            for old in CACHE.glob(f'{name}-*.npz'):
                old.unlink()
            V, F = make()
            np.savez_compressed(f, V=V, F=F)
        d = np.load(f)
        _shelf[h] = d['V'], d['F']
    return _shelf[h]


def carve(vf, mat, grain='y', light='fine', angle=CARVED, flip=False):
    """Lays a carving down in the current frame."""
    V, F = vf
    if flip:
        V, F = V * [-1, 1, 1], F[:, ::-1]
    if mat.startswith('wood') and len(F) > 700:                                 # small leaves are cut across the grain: none to see
        a, b = (1, 0) if grain == 'y' else (0, 1)
        P = V[F.ravel()]
        uv = np.round(np.column_stack([P[:, a], P[:, b]]) * 128) / 128
    else:
        uv = np.zeros((F.size, 2))
    c.mesh(V, F, mat, uv=uv, light=light, angle=angle)


MM = .001


def swirl(rx=.055, ry=.104, n=8, high=.017, rows=((.30, .95, 0), (.68, .84, .72), (1.0, .0, 1.30))):
    """An oval boss of leaves turning about its middle: ridges and furrows wound outwards. (V, F)."""
    V, F, m = [(0, 0, high * .80)], [], 2 * n
    for r, h, w in rows:
        for k in range(m):
            a = 2 * math.pi * k / m + w
            up = k % 2 == 0
            q = r * (1.0 if up or r < .9 else .90)
            V.append((rx * q * math.cos(a), ry * q * math.sin(a), high * h * (1.0 if up else .46) if h else 0))
    F += [[0, 1 + k, 1 + (k + 1) % m] for k in range(m)]
    for i in range(len(rows) - 1):
        for k in range(m):
            j = (k + 1) % m
            a, b, d, e = 1 + i * m + k, 1 + i * m + j, 1 + (i + 1) * m + j, 1 + (i + 1) * m + k
            F += [[a, e, d], [a, d, b]] if k % 2 else [[a, e, b], [b, e, d]]
    return np.array(V), np.array(F)


def _bow():
    s = Relief((-128, 128), (-52, 46), 1.4)
    for sx in (-1, 1):
        s.stroke([(sx * 14, 2), (sx * 48, 26), (sx * 86, 24), (sx * 108, 6), (sx * 98, -12), (sx * 82, -6)], [11, 17, 17, 14, 10, 7], 13, 3, fn=lambda t, q: np.clip(1 - q * q, 0, 1) ** .5 * (1 - .3 * np.exp(-(q / .25) ** 2)))
        s.leaf([(sx * 8, 0), (sx * 34, 2), (sx * 60, -10)], 13, 10, 4, lobes=3, veins=0)
        s.leaf([(sx * 6, -4), (sx * 18, -22), (sx * 22, -44)], 11, 12, 6, lobes=3, veins=0)
    s.leaf([(0, -6), (0, -24), (0, -50)], 12, 15, 8, lobes=3, veins=0)
    s.leaf([(0, 0), (0, 20), (0, 42)], 15, 13, 5, lobes=3, veins=0)
    s.dome(0, 0, 14, 11, 20)
    return s


def _cluster():
    s = Relief((-92, 92), (-34, 36), 1.4)
    for sx in (-1, 1):
        s.leaf([(sx * 18, 0), (sx * 48, 12), (sx * 88, 2)], 15, 9, 3, lobes=3, veins=0)
        s.flower(sx * 44, -4, 21, 13, 5, 4, 20)
    s.flower(0, 2, 30, 17, 6, 5)
    return s


class Bunch:
    """Leaves, fruit and flowers cut with few, sure strokes. Collects one mesh."""

    def __init__(self, seed):
        self.V, self.F, self.rng = [], [], np.random.default_rng(seed)

    def _add(self, V, F):
        n = len(self.V)
        self.V += [tuple(v) for v in V]
        self.F += [[i + n for i in f] for f in F]

    def leaf(self, p, a, L, w, z=.002, h=.008, bend=.35):
        """From p at angle a (radians), L long, w to each side; its tip turns by `bend`."""
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([math.cos(a + bend), math.sin(a + bend)])
        q1, q2, e = p + u * L * .32, p + u * L * .36 + v * L * .32, p + u * L * .40 + v * L * .62
        n1, n2 = np.array([-u[1], u[0]]), np.array([-v[1], v[0]])
        P = [(*p, z + h * .5), (*(q1 + n1 * w), z), (*q1, z + h * 1.15), (*(q1 - n1 * w), z), (*(q2 + n2 * w * .82), z + h * .3), (*q2, z + h * 1.1), (*(q2 - n2 * w * .82), z + h * .3), (*e, z + h * .15)]
        self._add(P, [[0, 2, 1], [0, 3, 2], [1, 2, 5, 4], [2, 3, 6, 5], [4, 5, 7], [5, 6, 7]])

    def blade(self, p, a, L, w, z=.001, h=.012):
        """The same, seen from far: two facets."""
        u = np.array([math.cos(a), math.sin(a)])
        n = np.array([-u[1], u[0]])
        q = p + u * L * .5
        self._add([(*p, z + h * .6), (*(q + n * w), z), (*(p + u * L), z), (*(q - n * w), z), (*q, z + h)], [[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])

    def fruit(self, x, y, r, z=.002, h=None, n=7, ry=None):
        h, ry = h or r * 1.1, ry or r
        w = self.rng.uniform(0, 1)
        V = [(x, y, z + h)] + [(x + r * q * math.cos(2 * math.pi * (k + w) / n), y + ry * q * math.sin(2 * math.pi * (k + w) / n), z + h * e) for q, e in ((.62, .80), (1.0, .0)) for k in range(n)]
        self._add(V, [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)] + [[1 + k, 1 + n + k, 1 + n + (k + 1) % n, 1 + (k + 1) % n] for k in range(n)])

    def flower(self, x, y, r, z=.004, h=.012):
        w = self.rng.uniform(0, 1)
        V = [(x, y, z + h * .55)] + [(x + q * r * math.cos(math.pi * (k + w) / 5), y + q * r * math.sin(math.pi * (k + w) / 5), z + e) for q0, q1, e0, e1 in ((.55, .40, h, h * .7), (1.05, .72, h * .35, 0)) for k in range(10) for q, e in (((q0, e0) if k % 2 else (q1, e1)),)]
        self._add(V, [[0, 1 + k, 1 + (k + 1) % 10] for k in range(10)] + [[1 + k, 11 + k, 11 + (k + 1) % 10, 1 + (k + 1) % 10] for k in range(10)])

    def mesh(self):
        F = [t for f in self.F for t in ([f] if len(f) == 3 else [[f[0], f[1], f[2]], [f[0], f[2], f[3]]])]
        return np.array(self.V), np.array(F)


def _drop(kind, grade=2):
    """The carving in a post's sunk panel: four clusters of fruit hung from a bow. 0.066 wide, 0.58 high, middle at 0.
    grade: 2 to be looked at closely, 1 beside the way, 0 far off."""
    s = Bunch(70 + kind)
    r = s.rng
    n = (4, 4, 5)[grade]
    if grade:
        for sx in (-1, 1):                                                   # the bow
            s.leaf(np.array([0, .264]), math.pi / 2 - sx * .75, .040, .0085, .001, .008, -sx * 1.5)
            if grade > 1:
                s.leaf(np.array([sx * .004, .262]), -math.pi / 2 + sx * .85, .050, .0055, .001, .006, -sx * .6)
    tops = [.232, .108, -.024, -.150] if kind != 1 else [.232, .092, -.040, -.160]
    for i, y in enumerate(tops):
        low = tops[i + 1] if i < 3 else -.262
        d = (y - low) / .132
        for q in range((1, 1, 2)[grade]):                                    # leaves fall to both sides and lap over
            for sx in (-1, 1):
                yy = y - (.004 + .048 * q + (.02 if not grade else 0)) * d + r.uniform(-.004, .004)
                if grade == 0:
                    s.blade(np.array([sx * .002, yy]), -math.pi / 2 + sx * .85, .060, .016)
                else:
                    s.leaf(np.array([sx * .004, yy]), -math.pi / 2 + sx * (1.0 - .25 * q), .045 + r.uniform(-.003, .004), .0125, .001 + .001 * q, .010, -sx * r.uniform(.5, .9))
        if grade:
            s.leaf(np.array([0, y - .066 * d]), -math.pi / 2, .050 * d, .012, .002, .010, 0)
        k = (i + kind) % 4
        if grade == 0:
            s.fruit(0, y - .046 * d, .021, .004, .021, 4)
        elif k == 0:                                                         # an apple between small ones
            s.fruit(0, y - .040 * d, .0215, .004, .021, n)
            s.fruit(-.017, y - .018 * d, .012, .004, .016, 4)
            s.fruit(.017, y - .062 * d, .012, .004, .015, 4)
        elif k == 1:                                                         # grapes
            m = 5 if grade > 1 else 3
            for w in range(m):
                a = (-.6, .55, 0, -.45, .5, -.1, .1)[w]
                s.fruit(.019 * a * (1 - w / 14), y - (.016 + w * .060 / m) * d, .0098 if grade > 1 else .012, .006 + .003 * (1 - abs(a)), .012, 4)
        elif k == 2 and grade > 1:                                           # a flower over two pears
            s.flower(0, y - .026 * d, .0225)
            s.fruit(-.010, y - .064 * d, .0115, .003, .016, 4, .018)
            s.fruit(.011, y - .070 * d, .0115, .003, .015, 4, .018)
        else:                                                                # pomegranate and buds
            s.fruit(0, y - .052 * d, .0200, .004, .020, n, .0235)
            s.fruit(-.013, y - .018 * d, .0115, .006, .013, 4)
            s.fruit(.014, y - .026 * d, .0110, .006, .013, 4)
    for q in range(3 if grade > 1 else grade):
        s.leaf(np.array([0, -.240]), -math.pi / 2 + ((q - 1) * .55 if grade > 1 else 0), .048, .0085, .002, .008, 0)
    return s.mesh()


def _acanthus(wide, high):
    """One repeat of the carved band: an upright leaf, and halves of the next between."""
    s = Relief((-wide / 2, wide / 2), (-1, high + 1), high / 62)
    k = high / 90
    for x in (-wide / 2, wide / 2):
        s.leaf([(x, 0), (x, high * .5), (x, high * .97)], 20 * k, 9 * k, 1, lobes=4, veins=0)
    s.leaf([(0, 0), (0, high * .55), (0, high)], 31 * k, 14 * k, 3, lobes=5, veins=0)
    for sx in (-1, 1):
        s.leaf([(sx * 5 * k, 0), (sx * 22 * k, high * .36), (sx * 34 * k, high * .52)], 12 * k, 10 * k, 3, lobes=3, veins=0)
    s.dome(0, high * .90, 11 * k, 8 * k, 20 * k)
    return s


def _capital(kind):
    """One face of a column's head, 0.25 wide at the top, 0.16 high; y up from its foot. 'scroll' for A deck, 'leaf' for the boat deck."""
    s = Relief((-128, 128), (0, 162), 1.7)
    s.area([(-80, 0), (80, 0), (86, 100), (-86, 100)], 4, 3)
    if kind == 'scroll':
        s.area([(-104, 118), (104, 118), (110, 140), (-110, 140)], 26, 5)
        for sx in (-1, 1):
            s.stroke(spiral(sx * 88, 98, 36, 5, 90, sx * -1.8, 40), [12, 11, 8, 6], 22, 12, n=1)
            s.dome(sx * 88, 98, 8, 8, 36)
            s.leaf([(sx * 50, 4), (sx * 56, 26), (sx * 44, 52)], 19, 13, 3, lobes=4, veins=0)
        s.garland([(-66, 104), (-34, 66), (0, 54), (34, 66), (66, 104)], [11, 15, 18, 15, 11], 24, np.random.default_rng(2), 6, step=.7, leaves=False)
        s.leaf([(0, 4), (0, 26), (0, 54)], 21, 15, 3, lobes=4, veins=0)
        s.flower(0, 124, 24, 18, 6, 22)
    else:
        s.area([(-98, 128), (98, 128), (108, 144), (-108, 144)], 22, 5)
        for sx in (-1, 1):
            s.stroke(spiral(sx * 86, 116, 24, 4, 90, sx * -1.6, 30), [9, 8, 6, 4], 20, 14, n=1)
            s.stroke([(sx * 26, 48), (sx * 42, 92), (sx * 76, 138)], [8, 8, 9], 15, 8)
            s.leaf([(sx * 44, 0), (sx * 48, 34), (sx * 50, 70)], 25, 22, 3, lobes=5, veins=0, lift=8)
            s.leaf([(sx * 84, 0), (sx * 88, 44), (sx * 92, 92)], 23, 22, 4, lobes=5, veins=0, lift=10)
        s.leaf([(0, 0), (0, 46), (0, 100)], 29, 25, 4, lobes=5, veins=0, lift=10)
        s.flower(0, 130, 22, 18, 5, 18)
    s.area([(-112, 142), (112, 142), (120, 161), (-120, 161)], 36, 4)
    return s


def _keep(name, make):
    if name not in _shelf:
        _shelf[name] = make()
    return _shelf[name]


def tidy(name):
    """Names to carvings: how each is made and how many triangles it may take."""
    R = lambda s, n, eps=None: s.mesh(n, scale=MM, eps=eps)
    P = lambda s, n: s.mesh(n, scale=CL.PX)
    return {
        'medallion': lambda: swirl(n=6),
        'medallion_lo': lambda: swirl(n=4, rows=((.45, .95, 0), (1.0, .0, .7))),
        'bow': lambda: carving('bow', lambda: R(_bow(), 76)),
        'bow_lo': lambda: carving('bow_lo', lambda: R(_bow(), 30)),
        'cluster_lo': lambda: carving('cluster_lo', lambda: R(_cluster(), 24)),
        'cluster': lambda: carving('cluster', lambda: R(_cluster(), 52)),
        'drop0': lambda: _keep('drop0', lambda: _drop(0)),
        'drop1': lambda: _keep('drop1', lambda: _drop(1)),
        'drop2': lambda: _keep('drop2', lambda: _drop(2)),
        'drop_lo': lambda: _keep('drop_lo', lambda: _drop(0, 1)),
        'drop_far': lambda: _keep('drop_far', lambda: _drop(0, 0)),
        'acanthus': lambda: carving('acanthus', lambda: R(_acanthus(112, 96), 52)),
        'acanthus_wall': lambda: carving('acanthus_wall', lambda: R(_acanthus(170, 118), 34)),
        'capital_scroll': lambda: carving('capital_scroll', lambda: R(_capital('scroll'), 80)),
        'capital_lo': lambda: carving('capital_lo', lambda: R(_capital('scroll'), 40)),
        'capital_leaf': lambda: carving('capital_leaf', lambda: R(_capital('leaf'), 88)),
        'figures': lambda: carving('figures', lambda: P(CL.figures(), 9000)),
        'tympanum': lambda: carving('tympanum', lambda: P(CL.tympanum(), 2400)),
        'spandrel': lambda: carving('spandrel', lambda: P(CL.spandrel(), 800)),
        'side_drop': lambda: carving('side_drop', lambda: P(CL.side_drop(), 1000)),
        'apron': lambda: carving('apron', lambda: P(CL.apron(), 2300)),
        'clock_capital': lambda: carving('clock_capital', lambda: P(CL.capital(), 520)),
        'keystone': lambda: carving('keystone', lambda: P(CL.keystone(), 420)),
        'cherub': lambda: carving('cherub', lambda: SC.cherub().mesh(6300)),
        'cherub_head': lambda: carving('cherub_head', lambda: SC.cherub_head().mesh(3500)),
        'urn': lambda: carving('urn', lambda: SC.urn().mesh(540)),
        'urn_lo': lambda: carving('urn_lo', lambda: SC.urn().mesh(200)),
        'flame': lambda: carving('flame', lambda: SC.flame().mesh(700)),
    }[name]()


# ------------------------------------------------------------------ plain joinery

def inset(P, d):
    return c._inset(P, d)


def nest(P, rings, mat, light='auto', field=True, field_mat=None, quirk=()):
    """Moulded face over a convex outline (x, y) facing +z: rings of (distance in from the edge, height), then the flat field."""
    P = np.asarray(P, float)
    n = len(P)
    if ((P[:, 0] * np.roll(P[:, 1], -1)) - (np.roll(P[:, 0], -1) * P[:, 1])).sum() < 0:
        P = P[::-1]
    V, F = [], []
    for d, z in rings:
        V += [(x, y, z) for x, y in (inset(P, d) if d else P)]
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            F.append([k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i])
    last = [(len(rings) - 1) * n + i for i in range(n)]
    if field and field_mat is None:
        F.append(last)
    along = np.array([1.0, 0, 0]) if np.ptp(P[:, 0]) > np.ptp(P[:, 1]) * 1.15 else np.array([0, 1.0, 0])
    uv, dark = [], []
    A = np.asarray(V)
    for f, face in enumerate(F):
        if f < n * (len(rings) - 1):
            e = A[face[1]] - A[face[0]]
            g = e / (np.linalg.norm(e) + 1e-9)
        else:
            g = along
        N = np.cross(A[face[1]] - A[face[0]], A[face[-1]] - A[face[0]])
        w = np.cross(N / (np.linalg.norm(N) + 1e-12), g)
        off = .37 * (f % n) + .61 * (f // n)                                   # another board, another place in the grain
        uv.append(np.column_stack([A[face] @ g + off, A[face] @ w + off * .7]))
    if mat == 'paint_white':                                                   # no grain to place: the light map takes the sides folded out
        rise = np.concatenate([[0], np.cumsum([math.hypot(b[0] - a[0], b[1] - a[1]) - abs(b[0] - a[0]) for a, b in zip(rings[:-1], rings[1:])])])
        W = np.concatenate([inset(P, d - (rise[-1] - e)) for (d, _), e in zip(rings, rise)])
        uv = [W[face] for face in F]
    cut = [f for f in range(len(F)) if quirk and f // n in quirk and f < n * (len(rings) - 1)] if mat == OAK else []
    keep = [f for f in range(len(F)) if f not in set(cut)]
    for part, m in ((keep, mat), (cut, SHADE)):
        if part:
            c.mesh(V, [F[f] for f in part], m, uv=np.concatenate([uv[f] for f in part]), light=light, angle=FLAT)
    if field_mat:
        W = [V[q] for q in last]
        c.mesh(W, [list(range(n))], field_mat, uv=c._metres(W, [list(range(n))], along), light=light)
    return inset(P, rings[-1][0])


def panel(P, stile=.055, deep=1.0, light='auto', raised=True):
    """A framed panel: stile, moulding that stands proud, sunk band, bevel, raised field."""
    d = deep
    if GRADE[0] == 0:
        return nest(P, [(0, 0), (stile, 0), (stile + .010, .011), (stile + .024, -.004)], OAK, light, quirk=(2,))
    if GRADE[0] == 1:
        return nest(P, [(0, 0), (stile, 0), (stile + .008, .011), (stile + .022, -.005), (stile + .046, -.005), (stile + .068, .001)], OAK, light, quirk=(2,))
    r = [(0, 0), (stile, 0), (stile + .004, .010 * d), (stile + .015, .010 * d), (stile + .021, .001 * d), (stile + .030, -.006 * d)]
    if raised:
        r += [(stile + .052, -.006 * d), (stile + .072, .001 * d)]
    return nest(P, r, OAK, light, quirk=(3, 4))


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def run(profile, pts, mat, light='fine', step=.42, closed=False, shut=False):
    """A moulding along a path, cut short enough to hold its light."""
    c.sweep(profile, pts, mat, closed=closed, shut=shut, step=step, light=light)


SKIRT = [(.026, -.02), (.026, .125), (.014, .148), (.006, .165), (-.002, .168)]
DADO = [(-.002, -.034), (.011, -.028), (.013, -.010), (.031, .004), (.031, .022), (.014, .034), (-.002, .036)]


def loft(profile, C, R, U, mat, light='fine', caps=(False, False)):
    """A closed outline carried through frames: centres, right and up vectors."""
    Q = np.asarray(profile, float)
    n, m = len(Q), len(C)
    V = np.concatenate([np.asarray(C[i]) + Q[:, :1] * np.asarray(R[i]) + Q[:, 1:] * np.asarray(U[i]) for i in range(m)])
    F = []
    for i in range(m - 1):
        for k in range(n):
            q = (k + 1) % n
            F.append([i * n + q, i * n + k, (i + 1) * n + k, (i + 1) * n + q])
    if caps[0]:
        F.append(list(range(n)))
    if caps[1]:
        F.append([(m - 1) * n + k for k in range(n)][::-1])
    c.mesh(V, F, mat, light=light, angle=36)


# ------------------------------------------------------------------ balustrades

class Run:
    """The line a balustrade follows: plan points (x, z) and, for each, the height the balustrade is measured from."""

    def __init__(self, P, h):
        self.P, self.h = np.asarray(P, float), np.broadcast_to(np.asarray(h, float), len(P)).copy()
        d = np.diff(self.P, axis=0)
        self.s = np.concatenate([[0], np.cumsum(np.hypot(d[:, 0], d[:, 1]))])
        self.L = float(self.s[-1])
        t = np.gradient(self.P, self.s, axis=0) if len(P) > 2 else np.repeat(d / self.L, 2, 0)
        self.t = t / np.linalg.norm(t, axis=1, keepdims=True)

    def at(self, s, t=0.0, d=0.0):
        """World points. d is to the right of travel."""
        s = np.asarray(s, float)
        x, z = np.interp(s, self.s, self.P[:, 0]), np.interp(s, self.s, self.P[:, 1])
        tx, tz = np.interp(s, self.s, self.t[:, 0]), np.interp(s, self.s, self.t[:, 1])
        q = np.hypot(tx, tz)
        return np.stack([x - tz / q * d, np.interp(s, self.s, self.h) + t, z + tx / q * d], -1)

    def straight(self):
        return len(self.P) == 2

    def marks(self, a, b, lift=None, tol=.0014, most=.80):
        """Places to cut a moulding between a and b, no more than the bends need."""
        s = np.linspace(a, b, max(2, math.ceil((b - a) / .035)) + 1)
        Q = self.at(s)
        if lift is not None:
            Q[:, 1] += [lift(q) for q in s]
        keep = [0]
        while keep[-1] < len(s) - 1:
            i = keep[-1]
            j = i + 1
            while j < len(s) - 1 and s[j + 1] - s[i] <= most:
                d = (Q[j + 1] - Q[i]) / np.linalg.norm(Q[j + 1] - Q[i])
                e = Q[i + 1:j + 1] - Q[i]
                if np.linalg.norm(e - np.outer(e @ d, d), axis=1).max() > tol:
                    break
                j += 1
            keep.append(j)
        if len(keep) == 2 and .3 < b - a:                                      # both ends stand in posts: light is needed between
            return np.array([a, a + .13, b - .13, b])
        return s[keep]

    def sweep(self, prof, mat, a=0.0, b=None, lift=None, caps=False, light='fine', shut=True, tol=.0014):
        """An outline (out to the right, up) carried along the line, sheared on slopes so that uprights stay upright."""
        b = self.L if b is None else b
        s = self.marks(a, b, lift, tol)
        n = len(s) - 1
        Q, m = np.asarray(prof, float), len(prof)
        up = np.array([lift(q) for q in s]) if lift else np.zeros(n + 1)
        V = np.concatenate([self.at(np.full(m, q), Q[:, 1] + u, Q[:, 0]) for q, u in zip(s, up)])
        wide = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([Q, Q[:1]]), axis=0).T))])
        F, uv = [], []
        for i in range(n):
            for k in range(m if shut else m - 1):
                q = (k + 1) % m
                F.append([i * m + q, i * m + k, (i + 1) * m + k, (i + 1) * m + q])
                uv += [(s[i], wide[k + 1]), (s[i], wide[k]), (s[i + 1], wide[k]), (s[i + 1], wide[k + 1])]
        if caps:
            F += [list(range(m)), [n * m + k for k in range(m)][::-1]]
            uv += [tuple(q) for q in Q] * 2
        c.mesh(V, F, mat, uv=uv, light=light, angle=48)


_cap = [(.046, .674), (.058, .692), (.046, .704), (.046, .784), (.066, .800), (.087, .828), (.060, .857)]
CAP = _cap + [(-a, b) for a, b in _cap[::-1]]
_foot = [(.066, -.02), (.066, .020), (.082, .036), (.058, .072), (.056, .162), (.062, .174), (.050, .195)]
FOOT = _foot + [(-a, b) for a, b in _foot[::-1]]
# hanging on the open side of a gallery or a flight: ledge, great half-round, fillets
FASCIA = [(.0, -.395), (.050, -.395), (.056, -.290), (.078, -.264), (.060, -.244), (.086, -.212), (.094, -.158), (.086, -.106), (.062, -.082), (.080, -.056), (.062, -.030), (.0, -.020)]
STRING = [(-.050, -.300), (.050, -.300), (.064, -.274), (.056, -.256), (.080, -.226), (.090, -.172), (.080, -.118), (.060, -.094), (.078, -.066), (.062, -.040), (.062, 0), (-.050, 0), (-.050, -.030), (-.050, -.100)]                      # the last two catch light between the steps


class Flat:
    """Ironwork drawn flat: s along the panel, t up, d out towards +; laid onto a Run afterwards."""

    def __init__(self):
        self.g = {}

    def add(self, mat, V, F):
        v, f, n = self.g.setdefault(mat, [[], [], 0])
        V = np.asarray(V, float)
        v.append(V)
        f += [[i + n for i in q] for q in F]
        self.g[mat][2] = n + len(V)

    def bar(self, P, w=.0105, d=.014, mat=IRON, closed=False, taper=None, caps=False, sides=4):
        """Flat bar bent in the plane of the panel: w across it, d deep. sides: 3 leaves the back a ridge, for bars far off."""
        P = np.asarray(P, float)
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
        N = np.column_stack([-T[:, 1], T[:, 0]])
        W = np.full(len(P), w / 2) if taper is None else np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(taper)), taper) / 2
        # square corners of a bent bar keep their width
        if not closed and len(P) > 2:
            a = np.diff(P, axis=0)
            a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-12
            W[1:-1] /= np.maximum(np.einsum('ij,ij->i', T[1:-1], a[:-1]), .5)
        A, B = P + N * W[:, None], P - N * W[:, None]
        m = len(P)
        rows = ((A, d / 2), (B, d / 2), (B, -d / 2), (A, -d / 2)) if sides == 4 else ((A, d / 2), (B, d / 2), (P, -d / 2)) if sides == 3 else ((A, 0), (B, 0))
        V = np.concatenate([np.column_stack([q, np.full(m, z)]) for q, z in rows])
        F = []
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            for k in range(sides if sides > 2 else 1):
                q = (k + 1) % sides
                F.append([k * m + i, q * m + i, q * m + j, k * m + j])
        if caps:
            F += [[k * m for k in range(sides)][::-1], [k * m + m - 1 for k in range(sides)]]
        self.add(mat, V, F)

    def ring(self, x, y, rx, ry, w=.0105, d=.014, seg=22, mat=IRON, sides=4):
        a = np.linspace(0, 2 * math.pi, seg + 1)[:-1]
        self.bar(np.column_stack([x + rx * np.cos(a), y + ry * np.sin(a)]), w, d, mat, closed=True, sides=sides)

    def carved(self, vf, x, y, z=.004, sx=1.0, sy=1.0, both=True, mat=GILT, back=None):
        V, F = vf
        self.add(mat, V * [sx, sy, 1] + [x, y, z], F.tolist())
        if both:
            V, F = back or vf
            self.add(mat, V * [sx, sy, -1] + [x, y, -z], F[:, ::-1].tolist())

    def rose(self, x, y, r=.026, both=True, fine=True):
        """The square plate with a rosette, where bars cross."""
        q = .029
        if fine is not None:
            self.bar([(x - q, y), (x + q, y)], 2 * q, .010, sides=4 if fine else 2)
        n = 8 if fine else 6
        V = [(x, y, .0215)] + [(x + r * (1.08 if k % 2 else .66) * math.cos(k * math.tau / n + .3), y + r * (1.08 if k % 2 else .66) * math.sin(k * math.tau / n + .3), .011 if k % 2 else .0055) for k in range(n)]
        F = [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)]
        self.add(GILT, V, F)
        if both:
            self.add(GILT, np.array(V) * [1, 1, -1], [f[::-1] for f in F])

    def chain(self, P, r, seg=6, mat=GILT):
        """A garland of leafy buds hanging free."""
        P = np.asarray(P, float)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        N = np.column_stack([-T[:, 1], T[:, 0]])
        V = []
        for i, (p, n, q) in enumerate(zip(P, N, r)):
            for k in range(seg):
                a = 2 * math.pi * (k + .5 * (i % 2)) / seg
                V.append((p[0] + n[0] * q * math.cos(a), p[1] + n[1] * q * math.cos(a), q * .85 * math.sin(a)))
        F = []
        for i in range(len(P) - 1):
            for k in range(seg):
                j = (k + 1) % seg
                if i % 2:
                    F += [[i * seg + k, (i + 1) * seg + j, i * seg + j], [i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j]]
                else:
                    F += [[i * seg + k, (i + 1) * seg + k, i * seg + j], [i * seg + j, (i + 1) * seg + k, (i + 1) * seg + j]]
        self.add(mat, V, [f[::-1] for f in F])

    def lay(self, line, s0, base, face=1):
        """Bends it all onto a Run, starting s0 along it, base above its line."""
        for mat, (V, F, _) in self.g.items():
            V = np.concatenate(V)
            W = line.at(np.clip(V[:, 0] + s0, 0, line.L), V[:, 1] + base, -V[:, 2] * face)
            if face > 0:
                F = [f[::-1] for f in F]
            c.mesh(W, F, mat, uv=np.zeros((sum(map(len, F)), 2)), light='fine', angle=130 if mat == IRON else 66)


def _volute(x, y, r, a0, turns, n):
    return spiral(x, y, r, r * .16, a0, turns, n)


_panels = {}


def ironwork(W, H=.485, ends='oval', fine=True, bend=False):
    """One panel of the balustrade, W wide. ends: oval, key or none."""
    key = (round(W, 2), round(H, 3), ends, fine, bend)
    if key in _panels:
        return _panels[key]
    f = Flat()
    q = .62 if fine else .36
    sd = 3 if fine is not None else 2
    seg = lambda n: max(6, round(n * q))
    bar = lambda P, w=.0105, d=.014, **k: f.bar(P, w, d, sides=sd, **k)
    ring = lambda x, y, rx, ry, w=.0105, d=.014, seg=22: f.ring(x, y, rx, ry, w, d, seg, sides=sd)
    small = lambda x, y, r=.0125: f.ring(x, y, r, r, .0065, .010, 5 if fine else 4, sides=2)
    rose = lambda x, y, r=.026: f.rose(x, y, r, True, fine)
    med, bow = tidy('medallion' if fine else 'medallion_lo'), tidy('bow' if fine else 'bow_lo')
    lo, hi, mid = .060, H - .060, H / 2
    both = True
    cut = .17 if bend else .60
    rail = lambda a, b, y, w=.008: f.bar(np.column_stack([np.linspace(a, b, math.ceil((b - a) / cut) + 1), np.full(math.ceil((b - a) / cut) + 1, y)]), w, .012, sides=min(3, sd))
    post = lambda x, a=lo, b=hi: bar([(x, a), (x, b)], .0105, .014)
    peg = lambda x, a, b: f.bar([(x, a), (x, b)], .010, .010, sides=min(3, sd))
    if W < .62:                                                              # the short panels: a single oval
        x = W / 2
        k = min(1.0, W / .30)
        f.carved(med, x, mid, sx=.95 * k, sy=1.0, both=both, back=tidy('medallion_lo'))
        ring(x, mid, .076 * k, .140, seg=seg(24))
        for y in (mid + .155, mid - .155):
            small(x, y)
        for e in (.030, W - .030):
            post(e)
            for y in (lo, hi):
                rose(e, y, .021)
        for y in (lo, hi):
            rail(.03, W - .03, y)
        for e in (.03, W - .03):
            peg(e, 0, .036)
            peg(e, H - .036, H)
        _panels[key] = f
        return f
    k = W / 1.80 if ends != 'none' else 1.0
    e = {'oval': .345 * min(k, 1.12), 'key': .16, 'none': .03}[ends]          # width of the cell at each end
    g = (.095 if ends == 'oval' else .0) * min(k, 1.1)
    c0, c1 = e + g, W - e - g
    half = (c1 - c0) / 2
    x0 = W / 2
    for sx, a in ((1, 0.0), (-1, W)):
        X = lambda v: a + sx * v
        if ends == 'oval':
            m = X(e / 2 + .02)
            f.carved(med, m, mid, sx=1.02, sy=1.05, both=both, back=tidy('medallion_lo'))
            ring(m, mid, .094 * min(k, 1.05), .150, seg=seg(22))
            for y in (mid + .164, mid - .164):
                small(m, y)
            post(X(.030))
            post(X(e))
            for y in (lo, hi):
                rail(*sorted((X(.03), X(e))), y)
                rose(X(.030), y)
                rose(X(e), y)
                rose(X(e + g), y)
                peg(X(.030), *((0, .034) if y == lo else (H - .034, H)))
                peg(X(e + g / 2), *((lo - .010, lo + .010)))
                peg(X(e), *((0, .034) if y == lo else (H - .034, H)))
            bar([(X(e), lo), (X(e + g), lo)], .012, .010)
            bar([(X(e), hi), (X(e + g), hi)], .012, .010)
        elif ends == 'key':                                                   # bars set like a key, a small ring between them
            u, v = X(.028), X(e - .035)
            for y0, y1, st in ((hi, H - .028, 1), (lo, .028, -1)):
                bar([(u, mid), (u, y0 - st * .02), (X(.050), y0 - st * .02), (X(.050), y1), (X(e - .057), y1), (X(e - .057), y0 - st * .02), (v, y0 - st * .02), (v, mid)], .0085, .012)
                peg(X(e / 2 - .004), *sorted((y1, H if st > 0 else 0)))
            small((u + v) / 2, mid)
            bar([(u, mid), ((u + v) / 2 - .012, mid)] if sx > 0 else [((u + v) / 2 + .012, mid), (u, mid)], .006, .010)
            bar([((u + v) / 2 + .012, mid), (v, mid)] if sx > 0 else [(v, mid), ((u + v) / 2 - .012, mid)], .006, .010)
            for y in (lo, hi):
                rose(X(e), y)
                peg(X(e), *((0, .034) if y == lo else (H - .034, H)))
                bar([(v, y + (.02 if y == lo else -.02)), (X(e), y + (.02 if y == lo else -.02))] if sx > 0 else [(X(e), y + (.02 if y == lo else -.02)), (v, y + (.02 if y == lo else -.02))], .0085, .012)
        post(X(e + g))
        # scrolls between the upright and the garland
        b = X(e + g)
        w = half - .115                                                        # room for them
        z = lambda p: (b + sx * p[0] * w, p[1] * H)
        r1, r2 = min(.052, w * .16), min(.064, w * .20)
        # upper C: small eye above, great eye below, back towards the middle
        p1, p2 = np.array(z((.23, .690))), np.array(z((.27, .415)))
        turn0 = lambda q: q if sx > 0 else 180 - q
        up = _volute(p1[0], p1[1], r1, turn0(35), sx * 1.30, seg(16))[::-1]
        dn = _volute(p2[0], p2[1], r2, turn0(-35), -sx * 1.40, seg(18))
        back = smooth_path([up[-1], z((.505, .690)), z((.560, .570)), z((.525, .440)), dn[0]], 2)
        bar(np.vstack([up, back[1:-1], dn]), .0105, .014)
        # lower S: from the upright, along the foot, up beside the garland to a small eye under the bow
        p3 = np.array(z((.80, .755)))
        r3 = min(.034, w * .11)
        eye = _volute(p3[0], p3[1], r3, turn0(25), sx * 1.15, seg(12))
        low = smooth_path([(b, H * .56), z((.05, .34)), z((.20, .175)), z((.46, .145)), z((.72, .29)), z((.90, .52)), eye[0]], 2)
        bar(np.vstack([low[:-1], eye]), .0105, .014)
        for p, r in ((p1, .010), (p2, .012), (p3, .008)):
            bar([(p[0] - r * .7, p[1]), (p[0] + r * .7, p[1])], r * 1.4, .016)
        rail(*sorted((b, x0 - sx * .11)), hi, .007)
        rail(*sorted((b, x0 - sx * min(.30, half * .72))), lo, .007)
        # garland
        fall = min(.285, half * .66)
        n = 12 if fine else 8
        G = smooth_path([(x0 - sx * .060, H * .885), (x0 - sx * .115, H * .70), (x0 - sx * .170, H * .47), (x0 - sx * fall * .86, H * .27), (x0 - sx * fall, H * .185)], 4)
        run_ = np.linspace(0, 1, n)
        G = np.column_stack([np.interp(run_, np.linspace(0, 1, len(G)), G[:, i]) for i in (0, 1)])
        rad = [(.0080, .0200, .0170)[i % 3] * (1 + .25 * i / n) for i in range(n)]
        rad[-1] = .006
        f.chain(G, rad, 5 if fine else 4)
        # key pattern along the foot
        u = lambda v: x0 - sx * v
        bar([(u(.085), .018), (u(.085), .072), (u(.150), .072), (u(.150), .040), (u(.115), .040), (u(.115), .018), (u(min(.215, fall * .9)), .018), (u(min(.215, fall * .9)), lo)], .0078, .012)
        peg(u(.13), 0, .018)
        peg(u(.075), H - .034, H)
    f.carved(med, x0, mid, sx=1.0, sy=1.03, both=both, back=tidy('medallion_lo'))
    ring(x0, mid - .002, .080, .152, .0115, .015, seg(24))
    for v in (-1, 1):
        small(x0 + v * .0655, mid)
    small(x0, mid - .1205)
    f.carved(bow, x0, H - .058, .006, both=both, back=tidy('bow_lo'))
    f.carved(tidy('cluster' if fine else 'cluster_lo'), x0, .038, .004, .86, .92, both=both, back=tidy('cluster_lo'))
    peg(x0, 0, .02)
    peg(x0, H - .03, H)
    _panels[key] = f
    return f


def laurel(line, a, b, side, lift=None, fine=True):
    """Leaves of the frieze under the rail: bound outwards from the middle, tied at intervals. One mesh for each side."""
    V, F, uv = [], [], []
    step = .068 if fine else .120
    m = (a + b) / 2
    n = max(1, int((b - a) / 2 / step))
    for sg in (-1, 1):
        for i in range(n):
            x = m + sg * (i + .35) * step
            for row, (y, dy) in enumerate(((.7275, -.013), (.7635, .013))):
                xx = x + sg * step * .5 * row
                if xx + step > b or xx - step < a:
                    continue
                k = len(V)
                L = step * 1.62
                for s, t, d in ((xx, y - dy * .5, .0500), (xx + sg * L * .45, y - .0165, .0465), (xx + sg * L, y + dy * .75, .0550), (xx + sg * L * .45, y + .0165, .0465)):
                    V.append((s, t + (lift(s) if lift else 0), d))
                    uv.append((s, t))
                f = [[k, k + 1, k + 2], [k, k + 2, k + 3]]
                F += f if (sg > 0) == (side > 0) else [q[::-1] for q in f]
    for i in range(-int((b - a) / 2 / .42), int((b - a) / 2 / .42) + 1):                        # ribbon crossed over
        x = m + i * .42
        if x - .03 < a or x + .03 > b:
            continue
        for sl in (-1, 1):
            k = len(V)
            for s, t, d in ((x - .024, .7455 - sl * .036, .049), (x - .010, .7455 - sl * .036, .049), (x + .024, .7455 + sl * .036, .049), (x + .010, .7455 + sl * .036, .049), (x - .005, .7455 - sl * .008, .060), (x + .005, .7455 + sl * .008, .060)):
                V.append((s, t + (lift(s) if lift else 0), d))
                uv.append((s, t))
            f = [[k, k + 1, k + 5, k + 4], [k + 4, k + 5, k + 2, k + 3]]
            F += f if (sl > 0) == (side > 0) else [q[::-1] for q in f]
    if not F:
        return
    V = np.array(V)
    P = line.at(V[:, 0], V[:, 1], side * V[:, 2])
    c.mesh(P, F, OAK, uv=np.array([uv[i] for q in F for i in q]), light='fine', angle=80)


def balustrade(line, cells, hang=None, fine=True, lift=None, foot=True, cap=True, H=.485, sides=(-1, 1), carved=(-1, 1)):
    """Rails, frieze, iron and stiles along a Run. cells: (from, to, ends) for each iron panel; between them stand posts, made elsewhere.
    hang: outline of the woodwork on the open side below, and which side it is (1 right of travel)."""
    tol = .0016 if fine else .005 if fine is False else .009
    if foot:
        line.sweep(FOOT, OAK, tol=tol, shut=False)
    if cap:
        line.sweep(CAP, OAK, lift=lift, tol=tol)
    if hang:
        P, side = hang
        line.sweep(P if side > 0 else [(-a, b) for a, b in P[::-1]], OAK, caps=True, tol=tol, shut=P is STRING)
    for a, b, ends in cells:
        W = b - a
        ironwork(W, H, ends, fine, not line.straight()).lay(line, a, .190, face=-1 if hang and hang[1] < 0 else 1)
        for s, sg in ((a, -1), (b, 1)):                                          # stiles, stepped like the rails
            Q = []
            for ds, dd in ((0, .034), (.008 * sg, .034), (.012 * sg, .044), (.050 * sg, .046)):
                Q.append((s + ds, dd))
            top = lambda x: .673 + (lift(x) if lift else 0)
            for face in sides:
                V = [line.at(np.clip(x, 0, line.L), y if y < .5 else top(x), face * d) for y in (.196, .673) for x, d in Q]
                n = len(Q)
                F = [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)]
                if (sg > 0) != (face > 0):
                    F = [q[::-1] for q in F]
                c.mesh(V, F, OAK, light='fine', angle=20)
            V = [line.at(np.clip(s, 0, line.L), y, d) for y, d in ((.196, -.034), (top(s), -.034), (top(s), .034), (.196, .034))]
            c.mesh(V, [[3, 2, 1, 0] if sg > 0 else [0, 1, 2, 3]], OAK, light='fine')
        for face in carved if fine is not None else ():
            laurel(line, a - .02, b + .02, face, lift, fine)


# ------------------------------------------------------------------ posts, columns

def sunk(w, y0, y1, drop=None, k=0, stile=None):
    """The face of a post, facing +z from z = 0: a moulded frame round a sunk panel, with a carved drop in it."""
    b = stile if stile is not None else max(.030, w * .20)
    f = nest(rect(-w / 2, w / 2, y0, y1), ([(0, 0), (b, 0), (b + .005, .005), (b + .013, -.003), (b + .015, -.013)] if GRADE[0] == 2 else [(0, 0), (b, 0), (b + .006, .005), (b + .014, -.013)]), OAK, light='fine', field_mat=SHADE if drop else None, quirk=(3,) if GRADE[0] == 2 else (2,))
    if drop:
        h = f[:, 1].max() - f[:, 1].min()
        ww = f[:, 0].max() - f[:, 0].min()
        sy = min(1.12, (h - .02) / .585)
        with c.frame((0, (y0 + y1) / 2, -.013), scale=(min(1.45, (ww - .006) / .068), sy, 1.15)):
            carve(tidy(drop), OAK, flip=bool(k % 2))


def faces(w, fn, which='abcd', d=None):
    """Runs fn(name) in the frame of each side of a square post. a faces +x, b +z, c -x, d -z."""
    d = w if d is None else d
    for n, (o, r) in {'a': ((w / 2, 0, 0), (0, 0, -1)), 'b': ((0, 0, d / 2), (1, 0, 0)), 'c': ((-w / 2, 0, 0), (0, 0, 1)), 'd': ((0, 0, -d / 2), (-1, 0, 0))}.items():
        if n in which:
            with c.frame(o, right=r):
                fn(n)


def square(prof, w, mat, light='fine', d=None):
    """Mouldings round a square post: profile of (out, height)."""
    h, k = w / 2, (w if d is None else d) / 2
    c.sweep(prof, [(-h, 0, -k), (-h, 0, k), (h, 0, k), (h, 0, -k)], mat, closed=True, shut=False, light=light)


def post(x, z, y0, y1, w=.21, carved='abcd', plain='', drops=('drop0', 'drop1', 'drop2'), seed=0, base=True, cap=True, turn=0.0, lesser=''):
    """A newel or a gallery post from y0 to y1 (top of the cap). carved: faces with a drop. plain: faces that are only framed."""
    r = (math.cos(turn), 0, -math.sin(turn))
    with c.frame((x, 0, z), right=r):
        b0 = y0 + (.20 if base else 0)
        t = y1 - (.105 if cap else 0)
        if base:
            square([(.030, y0 - .02), (.030, y0 + .125), (.024, y0 + .135), (.024, y0 + .150), (.012, y0 + .165), (.006, y0 + .185), (0, y0 + .20)], w, OAK)
        if cap:
            square([(0, t), (.006, t + .004), (.006, t + .016), (.002, t + .022), (.002, t + .050), (.010, t + .058), (.022, t + .072), (.036, t + .080), (.038, t + .096), (.030, t + .105)], w, OAK)
            q = w / 2 + .030
            c.quad((-q, y1, q), (q, y1, q), (q, y1, -q), (-q, y1, -q), OAK, light='fine')

        def face(n):
            if n in carved:
                sunk(w, b0, t, 'drop_lo' if n in lesser else drops[(seed + 'abcd'.index(n)) % len(drops)], seed + 'abcd'.index(n))
            elif n in plain:
                sunk(w, b0, t)
            else:
                c.quad((-w / 2, b0, 0), (w / 2, b0, 0), (w / 2, t, 0), (-w / 2, t, 0), OAK, light='fine')
        faces(w, face)


def finial(x, y, z, fine=True, scale=1.0):
    with c.frame((x, y - .001, z), scale=scale):
        carve(tidy('urn' if fine else 'urn_lo'), OAK)
        carve(SC.pineapple(10 if fine else 6, 7 if fine else 4), OAK, angle=70)


def column(x, z, y0, y1, r=.085, head='scroll', seg=13, turn=0.0, fine=True):
    """A plain round shaft with a turned foot and a carved head. y1 is the underside of what it carries."""
    k = r / .085
    cap = .162 * k
    t = y1 - cap
    with c.frame((x, 0, z), right=(math.cos(turn), 0, -math.sin(turn))):
        q = r * 1.42
        c.box((-q, q), (y0, y0 + .022), (-q, q), OAK, bevel=0, drop='y-', light='fine')
        a = lambda v: y0 + .022 + v * k
        seg = seg if fine else 8
        c.lathe([(r * 1.36, a(0)), (r * 1.42, a(.011)), (r * 1.34, a(.024)), (r * 1.16, a(.034)), (r * 1.22, a(.048)), (r * 1.05, a(.062)), (r, a(.12))] if fine else [(r * 1.40, a(0)), (r * 1.36, a(.024)), (r * 1.16, a(.036)), (r, a(.10))], OAK, seg=seg, light='fine')
        n = 3 if fine else 2
        y_ = np.linspace(a(.12 if fine else .10), t - .030, n + 1)
        c.lathe([(r * (1 - .10 * ((y - y_[0]) / (y_[-1] - y_[0])) ** 1.6), y) for y in y_], OAK, seg=seg, light='fine')
        c.lathe([(r * .90, t - .030), (r * 1.01, t - .022), (r * .99, t - .010), (r * .90, t - .002), (r * .90, t + .02)] if fine else [(r * .90, t - .030), (r * 1.0, t - .016), (r * .90, t), (r * .9, t + .02)], OAK, seg=seg, light='fine')
        for i in range(4 if GRADE[0] else 0):
            w = i * math.pi / 2
            with c.frame((r * .86 * math.sin(w), t, r * .86 * math.cos(w)), right=(math.cos(w), 0, -math.sin(w)), scale=k * .92):
                carve(tidy('capital_' + (head if fine else 'lo')), OAK)
        q = .128 * k * .92
        c.box((-q - .012, q + .012), (y1 - .018, y1 + .004), (-q - .012, q + .012), OAK, bevel=0, drop='y+', light='fine')
        c.lathe([(r * .88, t), (r * .98, t + cap * .5), (q * .86, y1 - .030)], OAK, seg=8, light='fine')


def pedestal(x, z, y0, y1, w=.25, d=None, drops=('drop_lo',), seed=0, plain='', near='abcd'):
    """The box a column stands on."""
    d = w if d is None else d
    with c.frame((x, 0, z)):
        b0, t = y0 + .165, y1 - .085
        square([(.034, y0 - .02), (.034, y0 + .105), (.026, y0 + .118), (.026, y0 + .128), (.010, y0 + .145), (0, y0 + .165)], w, OAK, d=d)
        square([(0, t), (.005, t + .006), (.005, t + .016), (.016, t + .030), (.032, t + .044), (.036, t + .056), (.036, t + .072), (.026, t + .085)], w, OAK, d=d)
        q, k = w / 2 + .026, d / 2 + .026
        c.quad((-q, y1, k), (q, y1, k), (q, y1, -k), (-q, y1, -k), OAK, light='fine')

        def face(n):
            ww = d if n in 'ac' else w
            sunk(min(ww, .30) if ww < .32 else ww, b0, t, (drops[(seed + 'abcd'.index(n)) % len(drops)] if n in near else 'drop_far') if drops and ww < .32 and n in near + ('c' if GRADE[0] == 2 else '') and n not in plain else None, seed + 'abcd'.index(n))
        faces(w, face, d=d)


def console(w=.085, k=1.0):
    """A scroll bracket: hangs from y = 0 down, stands out to +z."""
    a = _volute(.060, -.052, .046, 100, -1.2, 6)[::-1]
    b = _volute(.036, -.158, .026, -80, 1.1, 4)
    P = np.vstack([a, smooth_path([a[-1], (.104, -.066), (.086, -.120), b[0]], 2)[1:-1], b]) * k
    S = np.array([-.5, -.34, -.17, 0, .17, .34, .5]) * w
    out = np.array([-.002, .001, -.010, .003, -.010, .001, -.002]) * k
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.column_stack([-T[:, 1], T[:, 0]])
    V = [(s, p[1] + n[1] * o, p[0] + n[0] * o) for p, n in zip(P, N) for s, o in zip(S, out)]
    m = len(S)
    F = [[(i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1, i * m + j] for i in range(len(P) - 1) for j in range(m - 1)]
    c.mesh(V, F, OAK, light='fine', angle=40)
    for s in (-.5, .5):                                                          # cheeks
        Q = [(s * w, y, z) for z, y in np.vstack([smooth_path([(0, 0), (.07, 0), (.106, -.05), (.090, -.12), (.062, -.165), (.036, -.186), (0, -.17)], 3)]) * k]
        c.mesh(Q, [list(range(len(Q)))[::-1] if s < 0 else list(range(len(Q)))], OAK, light='fine')


# ------------------------------------------------------------------ openings

def grid_bars(P, xs, ys, w=.016, z=.0, mat=OAK, d=.018):
    x0, x1, y0, y1 = P
    for x in xs:
        a = [(x + u, z + v) for u, v in ((w / 2, 0), (w * .22, d), (-w * .22, d), (-w / 2, 0))]
        c.mesh([(u, y, v) for y in (y0, y1) for u, v in a], [[k + 1, k, k + 4, k + 5] for k in range(3)], mat, light='fine', angle=20)
    for y in ys:
        a = [(y + u, z + v * .98) for u, v in ((-w / 2, 0), (-w * .22, d), (w * .22, d), (w / 2, 0))]
        c.mesh([(x, u, v) for x in (x0, x1) for u, v in a], [[k + 1, k, k + 4, k + 5] for k in range(3)], mat, light='fine', angle=20)


def arched(w, h, y0, wall, deep=.16, bars=True):
    """An arched window in a wall tile. w, h: the opening, h to the crown. wall: (x0, x1, y0, y1) of the tile it is cut in. Faces +z."""
    r = w / 2
    ys = y0 + h - r
    n = 8
    arc = [(r * math.cos(a), ys + r * math.sin(a)) for a in np.linspace(0, math.pi, n + 1)]
    X0, X1, Y0, Y1 = wall
    hole = [(-r, y0), (r, y0)] + arc
    # the tile round it
    V = [(x, y, 0) for x, y in hole]
    F = []
    k = len(V)
    V += [(X0, Y0, 0), (X1, Y0, 0), (X1, y0, 0), (X1, ys, 0), (X1, Y1, 0), (X0, Y1, 0), (X0, ys, 0), (X0, y0, 0)]
    a = 2
    top = a + n // 2
    F += [[k, k + 1, k + 2, 1, 0, k + 7], [1, k + 2, k + 3, a], [k + 7, 0, a + n, k + 6]]
    F += [[a + i, k + 3, a + i + 1] if i else [a, k + 3, a + 1] for i in range(n // 2)]
    F += [[top, k + 3, k + 4], [top, k + 4, k + 5], [top, k + 5, k + 6]]
    F += [[a + i, k + 6, a + i + 1] for i in range(n // 2, n)]
    F = [f for f in F if len(set(f)) > 2]
    c.mesh(V, F, OAK, uv=c._metres(V, F, np.array([0, 1.0, 0])), light='map')
    # architrave, reveal, glass
    loop = [(x, y, 0) for x, y in [(r, y0)] + arc + [(-r, y0)]]
    trim = [(-.004, .0), (-.004, .012), (.006, .018), (.018, .010), (.052, .010), (.064, .021), (.076, .012), (.076, 0)][::-1]
    c.sweep(trim, loop, OAK, up=(0, 0, 1), shut=False, light='fine')
    c.sweep([(0, 0), (0, -deep)], loop, OAK, up=(0, 0, 1), shut=False, light='fine')
    c.box((-r - .09, r + .09), (y0 - .035, y0), (-deep, .045), OAK, bevel=.006, drop='z-', light='fine')
    q = [(x, y, -deep) for x, y in hole]
    c.mesh(q, [list(range(len(q)))], 'pane_night', light='fine')
    if bars:
        z = -deep + .002
        c.sweep([(0, .030), (-.030, .032), (-.036, .018), (-.036, 0)], loop, OAK, up=(0, 0, 1), shut=False, light='fine')
        grid_bars((-r + .03, r - .03, y0, ys), (-r / 3, r / 3), (y0 + .035, *np.linspace(y0, ys, 5)[1:]), .018, z)
        for a in (math.radians(60), math.radians(120)):
            c.tube([(r * .46 * math.cos(a), ys + r * .46 * math.sin(a), z + .008), (r * .96 * math.cos(a), ys + r * .96 * math.sin(a), z + .008)], .009, OAK, seg=4, caps=False, light='fine')
        c.tube([(r * .46 * math.cos(a), ys + r * .46 * math.sin(a), z + .008) for a in np.linspace(0, math.pi, 9)], .009, OAK, seg=4, caps=False, light='fine')


def handle(x, y, z, side=1):
    c.box((x - .024, x + .024), (y - .11, y + .11), (z, z + .005), BRASS, bevel=0, drop='z-', light='fine')
    with c.frame((x, y + .02, z), right=(1, 0, 0), up=(0, 0, 1)):
        c.lathe([(.010, 0), (.010, .034), (.026, .042), (.026, .058), (0, .070)], BRASS, seg=7, light='fine')


def door(w, h, kind='oak', leaves=1, z=-.05, louvre=False):
    """A door standing in an opening, on y = 0, from -w/2 to w/2. kind: oak, glazed, baize."""
    c.sweep(([(-.004, -.06), (-.004, .012), (.008, .020), (.022, .013), (.074, .013), (.090, .028), (.106, .016), (.106, 0)] if GRADE[0] == 2 else [(-.004, -.06), (-.004, .012), (.020, .014), (.090, .026), (.106, 0)])[::-1],
            [(w / 2, 0, 0), (w / 2, h, 0), (-w / 2, h, 0), (-w / 2, 0, 0)], OAK, up=(0, 0, 1), shut=False, light='fine', step=.7)
    lw = w / leaves
    c.quad((-w / 2 - .02, -.02, z - .025), (w / 2 + .02, -.02, z - .025), (w / 2 + .02, h + .02, z - .025), (-w / 2 - .02, h + .02, z - .025), SHADE, light='fine')      # no daylight through the chinks
    for i in range(leaves):
        m = -w / 2 + lw * (i + .5)
        with c.frame((m, 0, z)):
            a = lw / 2 - .003
            s = .105
            if kind == 'baize':
                u, v0, v1 = a * .52, h * .62, h * .84
                c.mesh([(-a, -.006, 0), (a, -.006, 0), (a, h, 0), (-a, h, 0), (-u, v0, 0), (u, v0, 0), (u, v1, 0), (-u, v1, 0)], [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], 'cloth_baize', light='map')
                nest(rect(-u - .014, u + .014, v0 - .014, v1 + .014), [(0, .0), (.003, .012), (.018, .012), (.026, -.006)], BRASS, light='fine', field_mat='pane_night')
                for y in np.arange(.08, h - .02, .15):
                    for x in (-a + .026, a - .026):
                        c.mesh([(x - .007, y, 0), (x, y - .007, 0), (x + .007, y, 0), (x, y + .007, 0), (x, y, .006)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], BRASS, uv=np.zeros((12, 2)), light='fine', angle=80)
            else:
                rail = [(.008, .23), (.88, 1.04), (h - .13, h)]
                c.mesh([(-a, -.006, 0), (a, -.006, 0), (a, h, 0), (-a, h, 0), (-a + s, .23, 0), (a - s, .23, 0), (a - s, .88, 0), (-a + s, .88, 0), (-a + s, 1.04, 0), (a - s, 1.04, 0), (a - s, h - .13, 0), (-a + s, h - .13, 0)],
                       [[0, 1, 5, 4], [1, 2, 10, 9, 6, 5], [2, 3, 11, 10], [3, 0, 4, 7, 8, 11], [7, 6, 9, 8]], OAK, light='map')
                mould = [(0, 0), (.003, .006), (.010, .006), (.016, -.004), (.024, -.012)]
                nest(rect(-a + s, a - s, .23, .88), mould + [(.045, -.012), (.062, -.004)], OAK, light='auto')
                if kind == 'oak':
                    nest(rect(-a + s, a - s, 1.04, h - .13), mould + [(.045, -.012), (.062, -.004)], OAK, light='auto')
                else:
                    f = nest(rect(-a + s, a - s, 1.04, h - .13), mould, OAK, light='fine', field_mat='pane_night')
                    gx, gy = np.linspace(-a + s, a - s, 4)[1:-1] if lw > .7 else [0], np.linspace(1.04, h - .13, 5)[1:-1]
                    grid_bars((-a + s, a - s, 1.04, h - .13), gx, gy, .014, -.012, d=.014)
                c.box((-a + .01, a - .01), (.02, .17), (0, .003), BRASS, bevel=0, drop='z- y-', light='fine')
            if leaves == 2:
                handle((lw / 2 - .055) * (1 if i == 0 else -1), 1.02, 0)
            else:
                handle(lw / 2 - .06, 1.02, 0)


# ------------------------------------------------------------------ lamps

def bowl(x, y, z, r=.165, seg=16, fine=True, power=34, show=True, glass='glow_bead'):
    """A bowl of glass beads in a gilt rim, hung close under a ceiling at y."""
    with c.frame((x, y, z)):
        seg = 12 if fine else 9
        c.lathe(([(r * .52, -.042), (r * .74, -.018), (r * .78, -.002)] if fine else [(r * .55, -.042), (r * .76, -.002)]), GILT, seg=seg, light='fine')
        c.lathe(([(r * .55, -.044), (r * .96, -.052), (r * 1.10, -.068), (r * 1.06, -.086), (r * .94, -.080)] if fine else [(r * .55, -.044), (r * 1.08, -.062), (r * .98, -.090)])[::-1], GILT, seg=seg, light='fine')
        n = seg * 2 - 2 if fine else seg + 1
        rows = [(1.00, -.086), (.94, -.134), (.72, -.182), (.38, -.208), (.08, -.216)] if fine else [(1.00, -.086), (.90, -.145), (.56, -.195), (.12, -.216)]
        V, F = [], []
        for j, (q, h) in enumerate(rows):
            for k in range(n):
                a = 2 * math.pi * k / n
                b = r * q * (1 + (.030 if (k + j) % 2 else -.012))
                V.append((b * math.sin(a), h, b * math.cos(a)))
        for j in range(len(rows) - 1):
            for k in range(n):
                q = (k + 1) % n
                a, b, d, e = j * n + k, j * n + q, (j + 1) * n + q, (j + 1) * n + k
                F += [[a, e, b], [b, e, d]] if (k + j) % 2 else [[a, e, d], [a, d, b]]
        c.mesh(V, F, glass, uv=np.zeros((len(F) * 3, 2)), light='fine', angle=5 if fine else 30)
        c.lathe([(0, -.262), (.012, -.250), (.008, -.234), (.024, -.214)], GILT, seg=5 if fine else 3, light='fine')
        c.lamp((0, -.235 - .05, 0), power, radius=.10, show=False)
        c.lamp((0, -.15, 0), .001, radius=r * .5, show=show)


# ------------------------------------------------------------------ furniture

def cushion(x, y, z, mat, puff=.02, n=5, hide=()):
    """A stuffed pad: rounded box, soft on every side."""
    lo, hi = [min(q) for q in (x, y, z)], [max(q) for q in (x, y, z)]
    m, h = [(a + b) / 2 for a, b in zip(lo, hi)], [(b - a) / 2 for a, b in zip(lo, hi)]
    r = min(h) * .85
    V, F = [], []
    t = np.linspace(-1, 1, n + 1)
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            if (ax, s) in hide:
                continue
            k = len(V)
            for i in t:
                for j in t:
                    p = np.zeros(3)
                    p[ax], p[u], p[v] = s, i, j
                    q = p * h
                    core = np.clip(q, -(np.array(h) - r), np.array(h) - r)
                    d = q - core
                    L = np.linalg.norm(d)
                    q = core + (d / L * r if L > 1e-9 else 0)
                    q[ax] += s * puff * (1 - i * i) * (1 - j * j)
                    V.append(q + m)
            for i in range(n):
                for j in range(n):
                    a, b, d, e = k + i * (n + 1) + j, k + (i + 1) * (n + 1) + j, k + (i + 1) * (n + 1) + j + 1, k + i * (n + 1) + j + 1
                    F.append([a, b, d, e] if s > 0 else [e, d, b, a])
    # weld the seams so the light runs round
    V = np.array(V)
    key, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True)
    F = [[int(inv[i]) for i in f] for f in F]
    F = [f for f in ([q for n_, q in enumerate(f) if q not in f[:n_]] for f in F) if len(f) > 2]
    c.mesh(key, F, mat, light='fine', angle=75)


def leg(x, z, h=.20, mat='wood_mahogany'):
    with c.frame((x, 0, z)):
        c.lathe([(.013, 0), (.013, h * .15), (.024, h * .78), (.026, h)], mat, seg=6, light='fine')


def sofa(w=1.75, cloth='cloth_blue'):
    """A sofa with its back to z = 0, facing +z, on y = 0, from -w/2 to w/2."""
    a = w / 2
    for x in (-a + .07, a - .07):
        for z in (.10, .70):
            leg(x, z, .17)
    c.box((-a + .03, a - .03), (.165, .235), (.06, .74), 'wood_mahogany', bevel=0, light='fine')
    n = 3 if w > 1.4 else 2 if w > 1 else 1
    s = (w - .30) / n
    for i in range(n):
        x = -a + .15 + s * i
        cushion((x + .004, x + s - .004), (.235, .430), (.20, .775), cloth, .016, 3, ((1, -1), (2, -1)))
        cushion((x + .004, x + s - .004), (.40, .86), (.085, .235), cloth, .018, 3, ((1, -1), (2, -1)))
    cushion((-a + .02, a - .02), (.80, .905), (.035, .175), cloth, .004, 3, ((1, -1),))
    c.box((-a + .05, a - .05), (.22, .84), (.03, .11), cloth, bevel=0, light='fine')
    for sx in (-1, 1):
        cushion((sx * (a - .155), sx * (a - .015)), (.22, .605), (.07, .76), cloth, .008, 3, ((1, -1), (2, -1)))
        c.box((sx * (a - .13), sx * (a - .035)), (.18, .52), (.757, .775), 'wood_mahogany', bevel=.008, drop='z-', light='fine')


def armchair(cloth='cloth_blue'):
    sofa(.78, cloth)


def heater(w=.62, h=.70, d=.13):
    """The oak case of a radiator, with louvres. Back at z = 0."""
    a = w / 2
    c.box((-a - .015, a + .015), (h - .03, h), (0, d + .015), OAK, bevel=.006, drop='z-', light='fine')
    c.box((-a, a), (0, h - .03), (0, d), OAK, bevel=.005, drop='z- y- y+ z+', light='fine')
    nest(rect(-a, a, 0, h - .03), [(0, d), (.055, d), (.060, d + .005), (.068, d - .002), (.070, d - .03)], OAK, light='fine')
    n = 9
    for i in range(n):
        y = .08 + (h - .19) * (i + .5) / n
        q = [(-a + .07, y - .022, d - .002), (a - .07, y - .022, d - .002), (a - .07, y + .020, d - .028), (-a + .07, y + .020, d - .028)]
        c.quad(*q, OAK, light='fine')
        q2 = [(p[0], p[1] - .007, p[2]) for p in q[:2]]
        c.quad(q2[0], q2[1], q[1], q[0], OAK, light='fine')


def piano():
    """An upright piano with its back to z = 0, keys towards +z, 1.45 m wide. Maker unknown, so it carries no name."""
    M = 'wood_mahogany'
    c.box((-.72, .72), (.06, 1.22), (.03, .34), M, bevel=.006, drop='z- y-', light='fine')
    c.box((-.745, .745), (1.22, 1.25), (.01, .37), M, bevel=.008, light='fine')
    c.box((-.735, .735), (0, .09), (.02, .37), M, bevel=.008, drop='y-', light='fine')
    for x0, x1 in ((-.68, -.24), (-.20, .20), (.24, .68)):
        with c.frame((0, 0, .34)):
            nest(rect(x0, x1, .80, 1.18), [(0, .001), (.020, .001), (.024, .007), (.032, .007), (.040, 0), (.060, 0), (.075, .004)], M, light='fine')
    with c.frame((0, 0, .34)):
        nest(rect(-.68, .68, .14, .56), [(0, .001), (.05, .001), (.054, .007), (.064, .007), (.072, -.002), (.10, -.002), (.12, .003)], M, light='fine')
    c.box((-.74, .74), (.60, .66), (.30, .66), M, bevel=.008, light='fine')
    for sx in (-1, 1):
        c.prism([(sx * .74, .30), (sx * .74, .67), (sx * .69, .67), (sx * .69, .30)], .655, .80, M, bevel=.010, light='fine')
        with c.frame((sx * .68, 0, .60)):
            c.lathe([(.040, 0), (.046, .02), (.036, .05), (.026, .08), (.036, .14), (.048, .26), (.040, .40), (.026, .46), (.040, .50), (.044, .60)], M, seg=14, light='fine')
    c.box((-.69, .69), (.66, .700), (.50, .64), 'paint_ivory', bevel=.003, drop='y-', light='fine')
    for i in range(51):                                                          # gaps between the keys
        x = -.69 + 1.38 * (i + 1) / 52
        c.box((x - .0007, x + .0007), (.699, .7008), (.50, .6405), 'metal_iron', bevel=0, drop='y- z-', light='fine')
    for i in range(52):
        if i % 7 in (0, 1, 3, 4, 5) and i < 51:
            x = -.69 + 1.38 * (i + 1) / 52
            c.box((x - .006, x + .006), (.70, .712), (.50, .592), 'metal_iron', bevel=.002, drop='y- z-', light='fine')
    c.box((-.36, .36), (.94, .955), (.35, .42), M, bevel=.003, light='fine')
    c.box((-.36, .36), (.955, 1.18), (.352, .362), M, bevel=.003, light='fine')
    for sx in (-1, 1):                                                           # candle arms
        with c.frame((sx * .46, 1.0, .346)):
            c.tube(c.curve([(0, 0, 0), (0, -.03, .05), (0, .0, .10), (0, .03, .11)], 5), .005, BRASS, seg=6, light='fine')
            with c.frame((0, .03, .11)):
                c.lathe([(.008, 0), (.032, .006), (.034, .012), (.010, .014), (.011, .045), (0, .045)], BRASS, seg=12, light='fine')
