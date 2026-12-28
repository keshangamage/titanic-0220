"""Parts of a wreck: plates eaten into holes, rusticles, bent bars, silt and wreckage.

Everything is in the ship frame (see common.py): metres, +x bow, +y up, +z starboard. A part goes into common's list like any other,
with one of the materials below. Its uv carries one number instead of a picture: how far down a rusticle a point is, 0 at the root
and 1 at the tip. The renderer (src/wreck/material.ts) gives each kind its colour, so nothing here has a texture.

The shapes are ours (Illustrative). What stands, hangs or has gone follows docs/research/wreck.md.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from rooms import common as c

# In the order the renderer knows them (KINDS in src/wreck/material.ts).
KINDS = ('steel', 'rust', 'wood', 'bronze', 'brass', 'silt', 'china', 'cable', 'coral', 'paint', 'glass')
STEEL, RUST, WOOD, BRONZE, BRASS, SILT, CHINA, CABLE, CORAL, PAINT, GLASS = KINDS
ALBEDO = {'steel': '#4a3527', 'rust': '#7a4420', 'wood': '#3d2f24', 'bronze': '#5d4a30', 'brass': '#7d6436', 'silt': '#6d6350',
          'china': '#b9b6ab', 'cable': '#2a2724', 'coral': '#cdbdb0', 'paint': '#8d8a7c', 'glass': '#20302f'}


def materials():
    for k in KINDS:
        c.material(k, ALBEDO[k], rough=1)


def dice(seed):
    """The same throws every time for the same seed, whatever its sign."""
    return np.random.default_rng(int(seed) % (1 << 31))


# ------------------------------------------------------------------ noise

def _hash(i, j, k, s):
    n = (i.astype(np.uint32) * np.uint32(374761393)) ^ (j.astype(np.uint32) * np.uint32(668265263)) ^ (k.astype(np.uint32) * np.uint32(2246822519)) ^ np.uint32(s * 3266489917 & 0xffffffff)
    n = (n ^ (n >> np.uint32(15))) * np.uint32(2654435761)
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    return (n ^ (n >> np.uint32(16))).astype(np.float64) / 4294967295 * 2 - 1


def noise(P, size=1.0, seed=0, octaves=3):
    """Smooth noise at points (n, 3), about −1 to 1. size: metres from one lump to the next."""
    P = np.atleast_2d(np.asarray(P, float)) / size
    out, amp, total = np.zeros(len(P)), 1.0, 0.0
    with np.errstate(over='ignore'):
        for o in range(octaves):
            q = P * 2 ** o + o * 17.3
            i = np.floor(q)
            f = q - i
            f = f * f * (3 - 2 * f)
            i = i.astype(np.int64)
            v = 0
            for a in (0, 1):
                for b in (0, 1):
                    for d in (0, 1):
                        w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if d else 1 - f[:, 2])
                        v = v + w * _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + d, seed + o)
            out += v * amp
            total += amp
            amp *= .5
    return out / total * 1.35


def n2(x, z, size, seed, octaves=3):
    """Noise over a floor or the face of a wall."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return noise(np.column_stack([x.ravel(), np.full(x.size, seed * 7.7), z.ravel()]), size, seed, octaves).reshape(x.shape)


def rough(V, amount, size, seed=0):
    """Pushes points about by noise. The same place always moves the same way, so seams stay shut."""
    V = np.asarray(V, float)
    return V + np.column_stack([noise(V, size, seed + k * 7, 2) for k in range(3)]) * amount


# ------------------------------------------------------------------ laying a mesh down

def lay(V, F, mat, tip=None, angle=50):
    """tip: one number a vertex."""
    F = [list(map(int, f)) for f in F]
    if not F:
        return
    flat = np.fromiter((i for f in F for i in f), int)
    t = np.zeros(len(V)) if tip is None else np.asarray(tip, float)
    c.mesh(V, F, mat, uv=np.column_stack([t[flat], np.zeros(len(flat))]), light='fine', angle=angle)


class _Any(dict):
    def __contains__(self, _):
        return True


def corrode(build, to, amount=.006, size=.05, seed=0, keep=lambda V: None, angle=60):
    """Lays down what build() makes, eaten by the sea. to: {material: kind, or None to leave it out}; '*' for the rest."""
    was, c.MATS = c.MATS, _Any(c.MATS)                                               # names of 1912 materials only say what a part was
    try:
        parts = c.record(build)
    finally:
        c.MATS = was
    for mat, V, F, _, _, _, _ in parts:
        kind = to.get(mat, to.get(mat.split('_')[0] + '_*', to.get('*')))
        if kind is None:
            continue
        with np.errstate(all='ignore'):
            lay(rough(V, amount, size, seed), F, kind, angle=angle)


# ------------------------------------------------------------------ plates

def rect(u, v, u0, u1, v0, v1):
    """Distance inside a rectangle, negative outside it."""
    return np.minimum(np.minimum(u - u0, u1 - u), np.minimum(v - v0, v1 - v))


def hole(u, v, u0, u1, v0, v1):
    return -rect(u, v, u0, u1, v0, v1)


def ring(u, v, u0, v0, ru, rv):
    """Distance outside an ellipse, roughly."""
    return (np.hypot((u - u0) / ru, (v - v0) / rv) - 1) * min(ru, rv)


def _contour(f, us, vs):
    """Where f crosses zero on a grid. Returns points and the segments between them."""
    pts, segs, at = [], [], {}
    nu, nv = f.shape

    def cross(i, j, k, m):
        key = (i, j, k, m)
        if key not in at:
            a, b = f[i, j], f[k, m]
            t = min(max(a / (a - b), .02), .98)
            at[key] = len(pts)
            pts.append((us[i] + (us[k] - us[i]) * t, vs[j] + (vs[m] - vs[j]) * t))
        return at[key]
    on = f > 0
    mixed = np.argwhere((on[:-1, :-1] != on[1:, :-1]) | (on[:-1, :-1] != on[:-1, 1:]) | (on[:-1, :-1] != on[1:, 1:]))
    for i, j in mixed:
        s = [on[i, j], on[i + 1, j], on[i + 1, j + 1], on[i, j + 1]]
        e = [(i, j, i + 1, j), (i + 1, j, i + 1, j + 1), (i, j + 1, i + 1, j + 1), (i, j, i, j + 1)]
        cut = [k for k in range(4) if s[k] != s[(k + 1) % 4]]
        q = [cross(*e[k]) for k in cut]
        if len(q) == 2:
            segs.append((q[0], q[1]))
        elif len(q) == 4:
            segs += [(q[0], q[3]), (q[1], q[2])] if s[0] else [(q[0], q[1]), (q[2], q[3])]
    return pts, segs


class Plate:
    """What came of a plate: where its edges are, for rust to hang from."""

    def __init__(self, edges, outward):
        self.edges, self.outward = edges, outward


def plate(f, u, v, origin, U, W, mat=STEEL, t=.022, h=.11, inner=.42, bend=None, seed=0, wrinkle=.02, back=True):
    """A plate in the plane of U and W (unit vectors), with its shape given by f(u, v) > 0.
    u, v: ranges. bend(u, v): how far it stands out of its plane. h: size of the steps along its edge. inner: of those within it."""
    us, vs = np.arange(u[0] - h, u[1] + 1.01 * h, h), np.arange(v[0] - h, v[1] + 1.01 * h, h)
    A, B = np.meshgrid(us, vs, indexing='ij')
    val = np.minimum(f(A, B), rect(A, B, *u, *v))
    pts, segs = _contour(val, us, vs)
    if not segs:
        return Plate(np.zeros((0, 2, 3)), np.zeros((0, 3)))
    rng = dice(seed + 11)
    gu, gv = np.arange(u[0] + inner / 2, u[1], inner), np.arange(v[0] + inner / 2, v[1], inner * .87)
    G = np.array([(a + (inner / 2 if j % 2 else 0), b) for j, b in enumerate(gv) for a in gu]) + rng.uniform(-.18, .18, (len(gu) * len(gv), 2)) * inner
    from_grid = lambda P: _sample(val, us, vs, P)
    G = G[from_grid(G) > inner * .35]
    P = [Vector(p) for p in pts] + [Vector(p) for p in G]
    co, _, faces, *_ = delaunay_2d_cdt(P, segs, [], 0, 1e-5)
    Q = np.array([tuple(p) for p in co])
    T = np.array([q for q in faces if len(q) == 3], int)
    mid = Q[T].mean(1)
    a, b = Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]
    area = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    T = T[(from_grid(mid) > 0) & (np.abs(area) > 1e-6)]
    area = area[(from_grid(mid) > 0) & (np.abs(area) > 1e-6)]
    T[area < 0] = T[area < 0][:, ::-1]
    U, W = np.asarray(U, float), np.asarray(W, float)
    N = np.cross(U, W)
    X = np.asarray(origin, float) + Q[:, :1] * U + Q[:, 1:] * W
    d = (np.zeros(len(Q)) if bend is None else np.asarray(bend(Q[:, 0], Q[:, 1]), float)) + wrinkle * noise(X, .9, seed + 3, 2)
    X = X + N * d[:, None]
    thick = t * (.75 + .5 * (noise(X, .25, seed + 5, 1) * .5 + .5))
    front, rear = X + N * thick[:, None] / 2, X - N * thick[:, None] / 2
    lay(front, T, mat, angle=60)
    if back:
        lay(rear, T[:, ::-1], mat, angle=60)
    # the rim, where triangles have no neighbour
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    seen = {}
    for x, y in E:
        seen[(x, y)] = True
    rim = np.array([(x, y) for x, y in seen if (y, x) not in seen], int)
    n = len(X)
    lay(np.vstack([front, rear]), [[x, x + n, y + n, y] for x, y in rim], RUST if mat == STEEL else mat, tip=np.full(2 * n, .35), angle=60)
    along = Q[rim[:, 1]] - Q[rim[:, 0]]
    out = along[:, 1:] * U - along[:, :1] * W                                             # steel lies to the left of each rim edge
    out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    return Plate(X[rim], out)


def _sample(val, us, vs, P):
    a = np.clip((P[:, 0] - us[0]) / (us[1] - us[0]), 0, len(us) - 1.001)
    b = np.clip((P[:, 1] - vs[0]) / (vs[1] - vs[0]), 0, len(vs) - 1.001)
    i, j = a.astype(int), b.astype(int)
    a, b = a - i, b - j
    return val[i, j] * (1 - a) * (1 - b) + val[i + 1, j] * a * (1 - b) + val[i, j + 1] * (1 - a) * b + val[i + 1, j + 1] * a * b


# ------------------------------------------------------------------ rusticles

DRIFT = np.array([.10, 0, .06])                       # they lean a little, all the same way, with the current
_bag = {'V': [], 'F': [], 'T': [], 'n': 0}


def drip(p, L, r, rng, sides=5, against=None):
    """One rusticle, like a twisted rope of rust. against: a wall's normal, for one that runs down it."""
    n = max(3, min(8, round(L / max(.085, r * 1.5))))
    s = np.linspace(0, 1, n + 1)
    turn, w = rng.uniform(0, 6.3), rng.uniform(1, 3) * np.sign(rng.uniform(-1, 1))
    g = rng.normal(0, 1, (4, 2))
    way = np.column_stack([np.sin(s * 5 + g[0, 0]) * g[1, 0] + np.sin(s * 11 + g[2, 0]) * g[3, 0] * .5, np.sin(s * 5 + g[0, 1]) * g[1, 1] + np.sin(s * 11 + g[2, 1]) * g[3, 1] * .5]) * .035 * L
    way = (way - way[0]) * 1.15
    C = np.asarray(p, float) + np.column_stack([way[:, 0], -L * s + .012, way[:, 1]]) + DRIFT * (s ** 1.6 * L)[:, None]
    if against is not None:
        C = np.asarray(p, float) + np.column_stack([way[:, 0], -L * s, way[:, 1]]) * .5 + np.array([0, -L * .5, 0]) * s[:, None] + np.asarray(against) * r * .3
    R = r * (.42 + .58 * (1 - s) ** .5) * (1 + .30 * rng.uniform(-1, 1, n + 1))          # knobbly, and nearly as thick at its foot
    R[0] *= 1.9
    a = turn + np.arange(sides) * 2 * math.pi / sides
    at = _bag['n']
    for k in range(n):
        th = a + s[k] * w
        q = R[k] * (1 + .16 * rng.uniform(-1, 1, sides))
        _bag['V'].append(np.column_stack([C[k, 0] + q * np.cos(th), np.full(sides, C[k, 1]) + rng.uniform(-.2, .2, sides) * r, C[k, 2] + q * np.sin(th)]))
        _bag['T'].append(np.full(sides, s[k]))
    _bag['V'].append(C[n:n + 1])
    _bag['T'].append(np.ones(1))
    for k in range(n - 1):
        for i in range(sides):
            j = (i + 1) % sides
            _bag['F'].append((at + k * sides + i, at + k * sides + j, at + (k + 1) * sides + j, at + (k + 1) * sides + i))
    for i in range(sides):
        _bag['F'].append((at + (n - 1) * sides + i, at + (n - 1) * sides + (i + 1) % sides, at + n * sides))
    _bag['n'] += n * sides + 1


def drips_done():
    """Lays down all the rusticles made since the last time, as one part."""
    if _bag['n']:
        lay(np.concatenate(_bag['V']), _bag['F'], RUST, np.concatenate(_bag['T']), angle=180)
    _bag.update(V=[], F=[], T=[], n=0)


def fringe(edges, a_metre=5.0, L=(.08, .5), r=(.012, .034), seed=0, where=None, sides=5):
    """Rusticles along edges (n, 2, 3): many short ones, a few long. where(p): keeps some and not others, 0 to 1."""
    rng = dice(seed)
    E = np.asarray(edges, float).reshape(-1, 2, 3)
    if not len(E):
        return
    long = np.linalg.norm(E[:, 1] - E[:, 0], axis=1)
    n = rng.poisson(long.sum() * a_metre)
    k = rng.choice(len(E), n, p=long / long.sum())
    P = E[k, 0] + (E[k, 1] - E[k, 0]) * rng.uniform(0, 1, (n, 1))
    # they grow in bunches
    lush = noise(P, .55, seed + 1, 2) * .5 + .5
    for p, q in zip(P, lush):
        if rng.uniform() > .25 + .95 * q or (where and rng.uniform() > where(p)):
            continue
        u = rng.uniform() ** 1.7 * (.35 + .9 * q)
        ln = L[0] + (L[1] - L[0]) * u
        drip(p, ln, (r[0] + (r[1] - r[0]) * min(1, u * .8 + rng.uniform(0, .4))), rng, sides)


def hang(pl, a_metre=5.0, **k):
    """Rust from the edges of a plate that have nothing under them."""
    if len(pl.edges):
        ok = pl.outward[:, 1] < -.25 if abs(pl.outward[:, 1]).max() > .3 else np.ones(len(pl.edges), bool)
        fringe(pl.edges[ok], a_metre, **k)


def run_down(points, normal, L=(.25, 1.1), r=(.014, .036), seed=0):
    """Rusticles that have run down the face of a wall."""
    rng = dice(seed)
    for p in np.asarray(points, float):
        drip(p, rng.uniform(*L) * rng.uniform(.4, 1), rng.uniform(*r), rng, 5, normal)


# ------------------------------------------------------------------ bars, cables, columns

def bar(path, w, h, mat=STEEL, up=(0, 1, 0), step=.32, eat=.012, seed=0, section=None):
    """A bar along a path, bent and eaten. section: outline in (across, up), or a plain rectangle w by h."""
    P = np.asarray(path, float)
    out = [P[0]]
    for a, b in zip(P, P[1:]):
        n = max(1, math.ceil(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    P = np.array(out)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    S = np.array(section if section is not None else [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], float)
    up = np.asarray(up, float)
    if abs(T[0] @ up) > .95:
        up = np.array([1.0, 0, 0])
    V, m = [], len(S)
    for p, t in zip(P, T):
        r = np.cross(t, up)
        r /= np.linalg.norm(r) + 1e-9
        u = np.cross(r, t)
        V.append(p + S[:, :1] * r + S[:, 1:] * u)
    V = rough(np.concatenate(V), eat, .16, seed)
    # Ends are eaten most.
    F = [[i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k] for i in range(len(P) - 1) for k in range(m)]
    F += [list(range(m))[::-1], [(len(P) - 1) * m + k for k in range(m)]]
    lay(V, F, mat, angle=40)
    return P


ANGLE = [(-.045, 0), (.045, 0), (.045, -.014), (.008, -.018), (.008, -.17), (-.008, -.17), (-.008, -.018), (-.045, -.014)]   # a deck beam: flange and web


def tube(path, r, mat=CABLE, seg=6, eat=0.0, seed=0, size=.12):
    """Round bar or cable. r: one radius, or one a point."""
    P = np.asarray(path, float)
    R = np.broadcast_to(np.asarray(r, float), len(P))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    u = np.cross(T[0], [0, 1, 0] if abs(T[0][1]) < .9 else [1, 0, 0])
    V = []
    for i in range(len(P)):
        u = u - T[i] * (u @ T[i])
        u /= np.linalg.norm(u) + 1e-9
        w = np.cross(T[i], u)
        q = np.arange(seg) * 2 * math.pi / seg
        V.append(P[i] + R[i] * (np.cos(q)[:, None] * u + np.sin(q)[:, None] * w))
    V = np.concatenate(V)
    if eat:
        V = rough(V, eat, size, seed)
    F = [[i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k] for i in range(len(P) - 1) for k in range(seg)]
    F += [list(range(seg))[::-1], [(len(P) - 1) * seg + k for k in range(seg)]]
    lay(V, F, mat, angle=70)


def wire(points, r=.007, mat=CABLE, n=6, seg=5, seed=0, clots=.35):
    """A cable through a few points, with clots of rust along it."""
    P = c.curve(points, n)
    rng = dice(seed)
    R = r * (1 + np.where(rng.uniform(size=len(P)) < clots, rng.uniform(.3, 1.6, len(P)), rng.uniform(-.1, .25, len(P))))
    tube(P, R, mat, seg)
    return P


def dangle(p, L, r=.007, seed=0, curl=.12, mat=CABLE):
    """A cable that hangs loose."""
    rng = dice(seed)
    g = rng.normal(0, 1, 4)
    s = np.linspace(0, 1, 6)
    return wire([np.asarray(p, float) + [curl * L * (g[0] * q ** 2 + .3 * g[1] * math.sin(q * 5)), -L * q, curl * L * (g[2] * q ** 2 + .3 * g[3] * math.sin(q * 4))] for q in s], r, mat, 3, seed=seed)


def pillar(x, z, y0, y1, r=.085, seed=0, lean=(0, 0), top=True):
    """An oak pillar of the halls: turned foot, plain shaft, block of a capital. Eaten, but still to be known for what it was."""
    H = y1 - y0
    prof = [(r * 1.5, 0), (r * 1.55, .03), (r * 1.25, .05), (r * 1.3, .075), (r * 1.04, .10)] + [(r * (1 - .1 * q ** 1.6), .10 + (H - .28) * q) for q in np.linspace(.03, 1, 9)]
    if top:
        prof += [(r * 1.02, H - .165), (r * .95, H - .15), (r * 1.25, H - .11), (r * 1.55, H - .06), (r * 1.6, H - .045)]
    seg = 12
    V = [(q * math.sin(k * math.tau / seg), h, q * math.cos(k * math.tau / seg)) for q, h in prof for k in range(seg)]
    V = rough(np.array(V), .014, .10, seed) + rough(np.array(V), .012, .5, seed + 1) - np.array(V)
    V[:, 0] += V[:, 1] * lean[0] + x
    V[:, 2] += V[:, 1] * lean[1] + z
    V[:, 1] += y0
    F = [[i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k] for i in range(len(prof) - 1) for k in range(seg)]
    F.append([(len(prof) - 1) * seg + k for k in range(seg)])
    lay(V, F, WOOD, angle=55)
    if top:
        q = r * 1.75
        a, b = lean[0] * H + x, lean[1] * H + z
        block((a - q, a + q), (y1 - .045, y1), (b - q, b + q), WOOD, seed=seed)


def block(x, y, z, mat, eat=.012, seed=0, step=.3):
    """A solid with worn edges."""
    lo, hi = np.array([min(q) for q in (x, y, z)], float), np.array([max(q) for q in (x, y, z)], float)
    size = hi - lo
    a = int(np.argmax(size))
    b, d = [k for k in range(3) if k != a]
    p0, p1 = (lo + hi) / 2, (lo + hi) / 2
    p0, p1 = p0.copy(), p1.copy()
    p0[a], p1[a] = lo[a], hi[a]
    up = np.zeros(3)
    up[d] = 1
    bar([p0, p1], size[b], size[d], mat, up, step, eat, seed)


def plank(a, b, w, t, mat=WOOD, up=(0, 1, 0), seed=0, eat=.012):
    """A timber from a to b, worn round, its ends rotted away."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    T = (b - a) / (L + 1e-9)
    up = np.asarray(up, float)
    if abs(T @ up) > .95:
        up = np.array([1.0, 0, 0])
    R = np.cross(T, up)
    R /= np.linalg.norm(R)
    U = np.cross(R, T)
    rng = dice(seed)
    n = max(3, round(L / .16))
    e = min(.02, t * .3, w * .3)
    S = np.array([(-w / 2 + e, -t / 2), (w / 2 - e, -t / 2), (w / 2, -t / 2 + e), (w / 2, t / 2 - e), (w / 2 - e, t / 2), (-w / 2 + e, t / 2), (-w / 2, t / 2 - e), (-w / 2, -t / 2 + e)])
    V, cut = [], (rng.uniform(0, .10, (2, 1)) + rng.uniform(0, .05, (2, 8))) * min(1, L)
    for i in range(n + 1):
        s = i / n
        thin = min(1, .55 + 1.6 * min(s, 1 - s) * L / .35)
        along = s * L + (cut[0] if i == 0 else -cut[1] if i == n else 0)
        V.append(a + np.multiply.outer(np.broadcast_to(along, 8), T) + S[:, :1] * R * (.6 + .4 * thin) + S[:, 1:] * U * thin)
    V = rough(np.concatenate(V), eat, .13, seed)
    F = [[i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k] for i in range(n) for k in range(8)]
    lay(V, F + [list(range(8))[::-1], [n * 8 + k for k in range(8)]], mat, angle=58)


# ------------------------------------------------------------------ walls

def wall(p0, p1, y0, y1, holes=(), eat=.8, seed=0, mat=STEEL, lean=0.0, crest=None, drips=4.6, size=1.3, rot=None):
    """A steel wall from p0 to p1 (x, z). holes: (from, to, low, high) along it. crest(s): height that is left. lean: its top leans to its left."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0)
    U = np.array([(p1 - p0)[0] / L, 0, (p1 - p0)[1] / L])
    left = np.array([-U[2], 0, U[0]])
    W = np.array([0, math.cos(lean), 0]) + left * math.sin(lean)

    def f(s, h):
        q = eat + 1.2 * noise(np.column_stack([s.ravel(), h.ravel(), np.full(s.size, seed * 3.1)]), size, seed, 3).reshape(s.shape)
        for a, b, lo, hi in holes:
            q = np.minimum(q, hole(s, h, a, b, lo - y0, hi - y0) + .05 * n2(s, h, .3, seed + 9))
        if rot is not None:                                                          # a great ragged hole: middle, height, half-width, half-height
            q = np.minimum(q, ring(s, h, *rot) + 1.0 * n2(s, h, 1.2, seed + 13) + .4 * n2(s, h, .42, seed + 14))
        if crest is not None:
            q = np.minimum(q, crest(s) - h + .25 * n2(s, h, .4, seed + 5))
        return q
    pl = plate(f, (0, L), (0, y1 - y0), (p0[0], y0, p0[1]), U, W, mat, h=.12 if y0 > 22 else .17, inner=.55 if y0 > 22 else .8, seed=seed, wrinkle=.045)
    hang(pl, drips, L=(.08, .75), r=(.015, .040), seed=seed + 1)
    for i, q in enumerate(np.arange(.4, L, .914)):                                    # its stiffeners, up and down
        z = np.arange(.05, y1 - y0, .15)
        on = f(np.full_like(z, q), z) > .02
        runs = np.flatnonzero(np.diff(np.r_[False, on, False]))
        for a, b in zip(runs[::2], runs[1::2]):
            if b - a > 3:
                A = np.array([p0[0], y0, p0[1]]) + U * q + np.cross(U, W) * .055
                bar([A + W * z[a], A + W * z[b - 1]], .075, .010, STEEL, up=U, step=.5, eat=.008, seed=seed + i)
    rng = dice(seed + 2)                                            # and rust that has run down both faces
    n = int(L * (y1 - y0) * .5)
    s, h = rng.uniform(0, L, n), rng.uniform(.4, y1 - y0, n)
    ok = f(s, h) > .25
    P = np.array([p0[0], y0, p0[1]]) + s[ok, None] * U + h[ok, None] * W
    side = np.where(rng.uniform(size=len(P)) < .5, 1, -1)
    N = np.cross(U, W)
    for sg in (1, -1):
        run_down(P[side == sg] + N * sg * .02, N * sg, seed=seed + sg + 5)
    return pl


# ------------------------------------------------------------------ silt

def ground(x, z, height, mat=SILT, h=.3, keep=None, seed=0, lumps=.03):
    """A bed of silt: height(x, z) over a grid. keep(x, z) > 0 where there is any."""
    xs, zs = np.arange(x[0], x[1] + h / 2, h), np.arange(z[0], z[1] + h / 2, h)
    A, B = np.meshgrid(xs, zs, indexing='ij')
    P = np.column_stack([A.ravel(), np.zeros(A.size), B.ravel()])
    rng = dice(seed)
    P[:, [0, 2]] += rng.uniform(-.3, .3, (len(P), 2)) * h
    P[:, 1] = height(P[:, 0], P[:, 2]) + lumps * noise(P, .6, seed, 3)
    n = len(zs)
    ok = np.ones(len(P), bool) if keep is None else np.asarray(keep(P[:, 0], P[:, 2])) > 0
    F = []
    for i in range(len(xs) - 1):
        for j in range(n - 1):
            q = [i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j]
            if all(ok[q]):
                F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if (i + j) % 2 else [[q[0], q[1], q[3]], [q[1], q[2], q[3]]]
    lay(P, F, mat, angle=80)
    return lambda px, pz: float(height(np.array([px]), np.array([pz]))[0])


# ------------------------------------------------------------------ wreckage

def _turn(rng, tilt=1.0):
    """A random set of axes, flat when tilt is small."""
    a, b, d = rng.uniform(0, math.tau), rng.normal(0, tilt), rng.normal(0, tilt)
    U = np.array([math.cos(a), math.sin(b), math.sin(a)])
    U /= np.linalg.norm(U)
    W = np.cross([math.sin(d) * math.cos(a), 1, math.sin(d) * math.sin(a)], U)
    W /= np.linalg.norm(W)
    return W, U


def scrap(p, size, seed, tilt=.35, mat=STEEL):
    """A torn piece of plate, bent."""
    rng = dice(seed)
    U, W = _turn(rng, tilt)
    a, b = size * rng.uniform(.6, 1.2), size * rng.uniform(.4, .9)
    k, q, tilt_ = rng.uniform(-.7, .7) / size, rng.uniform(0, 9), rng.uniform(-.3, .3)
    N = lambda u, v, s, k: noise(np.column_stack([u.ravel(), v.ravel(), np.full(u.size, q)]), size * s, seed + k, 3).reshape(u.shape)
    shape = lambda u, v: np.minimum((1 - np.sqrt((u / a) ** 2 + (v / b) ** 2)) * size * .55 + size * .34 * N(u, v, .7, 0), size * (.26 + .5 * N(u, v, .45, 2)) + .05)
    return plate(shape, (-a, a), (-b, b), p, U, W, mat, h=max(.045, size * .085), inner=max(.14, size * .36), bend=lambda u, v: k * u * u + tilt_ * v + size * .16 * N(u, v, 1.1, 5), seed=seed)


def bent(p, L, r, seed, mat=STEEL, up=.6, seg=6):
    """A twisted rod or pipe that sticks out of a heap."""
    rng = dice(seed)
    a = rng.uniform(0, math.tau)
    d = np.array([math.cos(a), rng.uniform(.1, up), math.sin(a)])
    P = [np.asarray(p, float)]
    for _ in range(4):
        d = d + rng.normal(0, .38, 3)
        d /= np.linalg.norm(d)
        P.append(P[-1] + d * L / 4)
    P = c.curve(P, 4)
    tube(P, r * (1 + .25 * rng.uniform(-1, 1, len(P))), mat, seg, eat=r * .35, seed=seed)
    return P


def flakes(n, x, z, height, seed=0, size=(.012, .040), mat=RUST):
    """Rust that has fallen and lies about."""
    rng = dice(seed)
    V, F, T = [], [], []
    for _ in range(n):
        px, pz = rng.uniform(*x), rng.uniform(*z)
        y = height(px, pz)
        if y is None:
            continue
        s = rng.uniform(*size)
        m = int(rng.integers(4, 7))
        a = np.sort(rng.uniform(0, math.tau, m))
        at = len(V)
        t = rng.normal(0, .35, 2)
        for q in a:
            u, w = s * math.cos(q) * rng.uniform(.6, 1), s * math.sin(q) * rng.uniform(.6, 1)
            V.append((px + u, y + .012 + t[0] * u + t[1] * w, pz + w))
        V.append((px, y + .012 + s * .22, pz))
        T += [.3 + .5 * rng.uniform()] * (m + 1)
        F += [[at + (k + 1) % m, at + k, at + m] for k in range(m)]
    lay(np.array(V), F, mat, T, angle=30)


def coral(p, size, seed=0, arms=5):
    """A small pale coral: a few thin, branching stalks with buds along them."""
    rng = dice(seed)
    p = np.asarray(p, float)
    for _ in range(arms):
        d = np.array([rng.normal(0, .8), rng.uniform(.15, .9), rng.normal(0, .8)])
        d /= np.linalg.norm(d)
        L = size * rng.uniform(.55, 1)
        q, way = [p], d
        for _ in range(4):
            way = way + rng.normal(0, .38, 3) + [0, .10, 0]
            way /= np.linalg.norm(way)
            q.append(q[-1] + way * L / 4)
        P = c.curve(q, 3)
        tube(P, np.linspace(.0062, .0030, len(P)) * (size / .4) ** .4, CORAL, 5, eat=.0012, seed=seed)
        for i in range(1, len(P)):
            if rng.uniform() < .62:
                e = P[i] - P[i - 1]
                side = e / np.linalg.norm(e) * .5 + rng.normal(0, .7, 3)
                side /= np.linalg.norm(side)
                l = size * rng.uniform(.05, .20)
                tube([P[i], P[i] + side * l * .6, P[i] + side * l + [0, l * .25, 0]], [.0034, .0028, .0040], CORAL, 4)


def beads(path, r, mat=GLASS, gap=2.1, seed=0):
    """Cut drops on a string."""
    P = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = np.arange(r, s[-1], r * gap)
    C = np.column_stack([np.interp(at, s, P[:, i]) for i in range(3)])
    rng = dice(seed)
    a = np.arange(5) * math.tau / 5
    V, F = [], []
    for i, q in enumerate(C):
        k, t = r * rng.uniform(.8, 1.15), rng.uniform(0, 6.3)
        V += [q + [0, k * 1.25, 0], q - [0, k * 1.25, 0]] + [q + k * np.array([math.cos(b + t), 0, math.sin(b + t)]) for b in a]
        n = i * 7
        F += [(n, n + 2 + (j + 1) % 5, n + 2 + j) for j in range(5)] + [(n + 1, n + 2 + j, n + 2 + (j + 1) % 5) for j in range(5)]
    lay(np.array(V), F, mat, angle=20)
