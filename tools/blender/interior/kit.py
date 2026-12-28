"""
Small geometry kit for the interior: numpy only, so geometry can be built and
checked without Blender.

Everything is in the ship frame (x forward, y up from the keel, z to starboard)
and is stored as triangle soup with explicit corner normals:
    Geo = (P, N), both float arrays of shape (triangles, 3 corners, 3)
Triangles wind anticlockwise seen from the side their normal points to.
"""
import math

import numpy as np

TAU = math.tau


# ------------------------------------------------------------------ basics

def empty():
    return np.zeros((0, 3, 3)), np.zeros((0, 3, 3))


def join(*geos):
    geos = [g for g in geos if g is not None and len(g[0])]
    if not geos:
        return empty()
    return np.concatenate([g[0] for g in geos]), np.concatenate([g[1] for g in geos])


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def flat(P):
    """Facet normals for triangles, dropping degenerate ones."""
    P = np.asarray(P, float).reshape(-1, 3, 3)
    c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    a = np.linalg.norm(c, axis=1)
    keep = a > 1e-7
    P, c = P[keep], c[keep] / a[keep, None]
    return P, np.repeat(c[:, None, :], 3, axis=1)


def quads(a, b, c, d):
    """Flat quads from four (n, 3) corner arrays, anticlockwise."""
    a, b, c, d = (np.atleast_2d(np.asarray(v, float)) for v in (a, b, c, d))
    return flat(np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]))


def flip(g):
    return g[0][:, ::-1].copy(), -g[1][:, ::-1]


def both(g):
    """Two-sided version of a thin sheet."""
    return join(g, flip(g))


def xf(g, at=(0, 0, 0), ry=0.0, rx=0.0, rz=0.0, s=(1, 1, 1)):
    """Scale, then rotate about z, x and y (radians), then move."""
    if np.isscalar(s):
        s = (s, s, s)
    M = np.eye(3)
    if rz:
        c, k = math.cos(rz), math.sin(rz)
        M = np.array([[c, -k, 0], [k, c, 0], [0, 0, 1]]) @ M
    if rx:
        c, k = math.cos(rx), math.sin(rx)
        M = np.array([[1, 0, 0], [0, c, -k], [0, k, c]]) @ M
    if ry:
        c, k = math.cos(ry), math.sin(ry)
        M = np.array([[c, 0, k], [0, 1, 0], [-k, 0, c]]) @ M
    S = np.asarray(s, float)
    P = (g[0] * S) @ M.T + np.asarray(at, float)
    N = _unit((g[1] / S) @ M.T)
    if np.prod(S) < 0:
        P, N = P[:, ::-1], N[:, ::-1]
    return P, N


# ------------------------------------------------------------------ surfaces

def _steps(a, b, cell):
    n = 1 if not cell else max(1, int(math.ceil(abs(b - a) / cell - 1e-6)))
    return np.linspace(a, b, n + 1)


def sheet(G, smooth=True, close_u=False):
    """Surface through a (nu, nv, 3) grid. Its front is du x dv."""
    G = np.asarray(G, float)
    a, b, c, d = G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]
    if not smooth:
        return quads(*(v.reshape(-1, 3) for v in (a, b, c, d)))
    fn = np.cross(c - a, d - b)
    acc = np.zeros_like(G)
    for v, (i, j) in ((a, (0, 0)), (b, (1, 0)), (c, (1, 1)), (d, (0, 1))):
        acc[i:G.shape[0] - 1 + i, j:G.shape[1] - 1 + j] += fn
    if close_u:
        acc[0] += acc[-1]
        acc[-1] = acc[0]
    n = _unit(acc)
    na, nb, nc, nd = n[:-1, :-1], n[1:, :-1], n[1:, 1:], n[:-1, 1:]
    R = lambda *v: np.stack([w.reshape(-1, 3) for w in v], 1)
    P = np.concatenate([R(a, b, c), R(a, c, d)])
    N = np.concatenate([R(na, nb, nc), R(na, nc, nd)])
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    keep = area > 1e-7
    return P[keep], N[keep]


def rect(axis, at, u0, u1, v0, v1, face=1, cell=None):
    """Axis-aligned rectangle. axis 'x','y','z' is the normal; face is +1 or -1.
    (u, v) are (z, y) for x, (x, z) for y, (x, y) for z."""
    us, vs = _steps(u0, u1, cell), _steps(v0, v1, cell)
    U, V = np.meshgrid(us, vs, indexing='ij')
    W = np.full_like(U, at)
    if axis == 'x':
        G = np.stack([W, V, U], -1)
        up = -1            # dz x dy = -x
    elif axis == 'y':
        G = np.stack([U, W, V], -1)
        up = -1            # dx x dz = -y
    else:
        G = np.stack([U, V, W], -1)
        up = 1
    g = sheet(G, smooth=False)
    return g if up * face > 0 else flip(g)


_FACES = {'l': ('x', 0, -1), 'r': ('x', 1, 1), 'b': ('y', 0, -1), 't': ('y', 1, 1), 'k': ('z', 0, -1), 'f': ('z', 1, 1)}


def box(x0, x1, y0, y1, z0, z1, skip='', cell=None):
    """Box with optional faces left out: l r (−x +x), b t (−y +y), k f (−z +z)."""
    lo, hi = (min(x0, x1), min(y0, y1), min(z0, z1)), (max(x0, x1), max(y0, y1), max(z0, z1))
    out = []
    for k, (ax, side, f) in _FACES.items():
        if k in skip:
            continue
        i = 'xyz'.index(ax)
        at = (hi if side else lo)[i]
        u, v = {'x': (2, 1), 'y': (0, 2), 'z': (0, 1)}[ax]
        out.append(rect(ax, at, lo[u], hi[u], lo[v], hi[v], f, cell))
    return join(*out)


def cbox(cx, y0, cz, sx, sy, sz, skip='', cell=None):
    """Box standing on y0, centred on (cx, cz)."""
    return box(cx - sx / 2, cx + sx / 2, y0, y0 + sy, cz - sz / 2, cz + sz / 2, skip, cell)


def beam(p0, p1, w, h=None, up=(0, 1, 0), caps=False):
    """Rectangular bar between two points: w across, h along `up`."""
    h = w if h is None else h
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = _unit(p1 - p0)
    up = np.asarray(up, float)
    if abs(d @ up) > 0.98:
        up = np.array([1.0, 0, 0])
    s = _unit(np.cross(d, up))
    t = np.cross(s, d)
    c = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    a = np.array([p0 + s * u + t * v for u, v in c])
    b = np.array([p1 + s * u + t * v for u, v in c])
    i, j = np.arange(4), (np.arange(4) + 1) % 4
    g = quads(a[i], b[i], b[j], a[j])
    if (np.einsum('ij,ij->i', g[1][:, 0], g[0].mean(1) - (p0 + p1) / 2)).sum() < 0:
        g = flip(g)
    if caps:
        g = join(g, _face(a[::-1], -d), _face(b, d))
    return g


def _face(poly, n):
    poly = np.asarray(poly, float)
    P = np.array([[poly[0], poly[i], poly[i + 1]] for i in range(1, len(poly) - 1)])
    g = flat(P)
    if len(g[0]) and (g[1][:, 0] @ np.asarray(n, float)).sum() < 0:
        g = flip(g)
    return g


def _frame(d):
    d = _unit(np.asarray(d, float))
    a = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
    u = _unit(np.cross(a, d))
    return u, np.cross(d, u), d


def lathe(p0, axis, profile, n=16, a0=0.0, a1=TAU, crease=True):
    """Revolve [(radius, distance along axis), ...] about a line from p0.
    Angle 0 points along the first frame vector; for an x axis angles run
    from −z... see `half_x` for the port half."""
    u, v, d = _frame(axis)
    p0 = np.asarray(p0, float)
    th = np.linspace(a0, a1, n + 1)
    ring = np.cos(th)[:, None] * u + np.sin(th)[:, None] * v
    full = abs(a1 - a0 - TAU) < 1e-6
    prof = np.asarray(profile, float)
    grid = p0 + ring[:, None, :] * prof[None, :, 0:1] + d * prof[None, :, 1:2]
    if not crease:
        return sheet(grid, close_u=full)
    return join(*[sheet(grid[:, i:i + 2], close_u=full) for i in range(len(prof) - 1)
                  if np.abs(prof[i] - prof[i + 1]).sum() > 1e-6])


def cyl(p0, p1, r, r1=None, n=12, caps='', rings=1):
    """Cylinder or cone between two points. caps: any of '0', '1'."""
    r1 = r if r1 is None else r1
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    t = np.linspace(0, 1, rings + 1)
    prof = [(r + (r1 - r) * k, L * k) for k in t]
    g = [lathe(p0, p1 - p0, prof, n, crease=False)]
    if '0' in caps:
        g.append(lathe(p0, p1 - p0, [(0, 0), (r, 0)], n))
    if '1' in caps:
        g.append(lathe(p0, p1 - p0, [(r1, L), (0, L)], n))
    return join(*g)


def tube(path, r, n=8, caps=False):
    """Round pipe through a list of points with mitred bends."""
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0) if len(P) > 2 else np.repeat((P[1] - P[0])[None], 2, 0)
    seg = _unit(np.diff(P, axis=0))
    T = np.vstack([seg[:1], _unit(seg[:-1] + seg[1:]) if len(seg) > 1 else np.zeros((0, 3)), seg[-1:]])
    u, v, _ = _frame(T[0])
    rows = []
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    th = np.linspace(0, TAU, n + 1)
    for i in range(len(P)):
        u = _unit(u - T[i] * (u @ T[i]))
        v = np.cross(T[i], u)
        k = 1.0
        if 0 < i < len(P) - 1:
            k = 1 / max(0.5, float(seg[i - 1] @ T[i]))
        rows.append(P[i] + (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v) * r[i] * (1 + (k - 1) * 0.5))
    G = np.stack(rows, 1)
    g = sheet(G, close_u=True)
    if caps:
        g = join(g, _face(G[:-1, 0][::-1], -T[0]), _face(G[:-1, -1], T[-1]))
    return g


def bend(points, radius, k=4):
    """Round the corners of a polyline for `tube`."""
    P = [np.asarray(p, float) for p in points]
    out = [P[0]]
    for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
        r = min(radius, np.linalg.norm(a - b) * 0.49, np.linalg.norm(c - b) * 0.49)
        s, e = b + _unit(a - b) * r, b + _unit(c - b) * r
        for t in np.linspace(0, 1, k + 1):
            out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e)
    out.append(P[-1])
    return np.array(out)


def triangulate(poly):
    """Ear clipping for a simple polygon of (x, y) points, any winding.
    Returns the anticlockwise polygon and index triples."""
    P = np.asarray(poly, float)
    x, y = P[:, 0], P[:, 1]
    if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0:
        P = P[::-1]
    idx = list(range(len(P)))
    tris = []
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3 and guard < 4000:
        guard += 1
        best = None
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = P[i], P[j], P[l]
            if cr(a, b, c) <= 1e-9:
                continue
            others = [P[m] for m in idx if m not in (i, j, l)]
            if any(cr(a, b, q) > 1e-9 and cr(b, c, q) > 1e-9 and cr(c, a, q) > 1e-9 for q in others):
                continue
            q = min(np.linalg.norm(a - b), np.linalg.norm(b - c)) / max(np.linalg.norm(a - c), 1e-9)
            if best is None or q > best[0]:
                best = (q, k, (i, j, l))
        if best is None:
            idx.pop(0)
            continue
        tris.append(best[2])
        idx.pop(best[1])
    if len(idx) == 3:
        tris.append(tuple(idx))
    return P, tris


def plate(poly, z0, z1, axis='z', skip=''):
    """Extrude an outline. axis 'z': outline is (x, y), from z0 to z1.
    axis 'x': outline is (z, y). skip: 'k' far cap, 'f' near cap, 's' sides."""
    P, tris = triangulate(poly)
    lo, hi = min(z0, z1), max(z0, z1)
    A = np.column_stack([P, np.full(len(P), lo)])
    B = np.column_stack([P, np.full(len(P), hi)])
    t = np.array(tris, int).reshape(-1, 3)
    out = []
    if 'f' not in skip:
        out.append(flat(B[t]))
    if 'k' not in skip:
        out.append(flat(A[t][:, ::-1]))
    if 's' not in skip:
        i = np.arange(len(P))
        j = (i + 1) % len(P)
        out.append(quads(A[i], A[j], B[j], B[i]))
    g = join(*out)
    if axis == 'x':          # (u, v, w) -> (w, v, u): an odd permutation
        g = g[0][:, ::-1][:, :, ::-1].copy(), g[1][:, ::-1][:, :, ::-1].copy()
    return g


def ring_wall(outer, inner, z, face=1):
    """Flat band between two matching outlines at one z (for cut edges)."""
    o, i = np.asarray(outer, float), np.asarray(inner, float)
    n = len(o)
    a = np.column_stack([o, np.full(n, z)])
    b = np.column_stack([i, np.full(n, z)])
    k = np.arange(n - 1)
    g = quads(a[k], a[k + 1], b[k + 1], b[k])
    if len(g[0]):
        want = np.array([0, 0, face])
        wrong = (g[1][:, 0] @ want) < 0
        g[0][wrong] = g[0][wrong][:, ::-1]
        g[1][wrong] = -g[1][wrong]
    return g


def ribbon(points, width, z=0.0):
    """Cut edge of a thin plate: constant-width band along an (x, y) polyline
    in the plane z, facing starboard. The band is centred on the line."""
    P = np.asarray(points, float)
    s = _unit(np.diff(P, axis=0))
    T = np.vstack([s[:1], _unit(s[:-1] + s[1:]) if len(s) > 1 else np.zeros((0, 2)), s[-1:]])
    n = np.column_stack([-T[:, 1], T[:, 0]])
    k = np.ones(len(P))
    if len(s) > 1:
        k[1:-1] = 1 / np.maximum(0.45, (s[:-1] * T[1:-1]).sum(1))
    w = n * (width / 2 * k)[:, None]
    return ring_wall(P + w, P - w, z)


# ------------------------------------------------------------------ clipping

def clip_plane(g, normal, d, cap=False):
    """Keep the part of a Geo where normal·p <= d. With cap=True a convex solid
    is closed again; the cap comes back separately: (kept, cap)."""
    n = np.asarray(normal, float)
    P, N = g
    if not len(P):
        return (g, empty()) if cap else g
    s = P @ n - d
    keep = (s <= 1e-6).all(1)
    gone = (s >= -1e-6).all(1)
    outP, outN = [P[keep]], [N[keep]]
    edge = []
    for t in np.where(~keep & ~gone)[0]:
        p, m, q = P[t], N[t], s[t]
        vp, vn = [], []
        for i in range(3):
            j = (i + 1) % 3
            if q[i] <= 0:
                vp.append(p[i]); vn.append(m[i])
            if (q[i] < 0) != (q[j] < 0) and abs(q[i] - q[j]) > 1e-12:
                k = q[i] / (q[i] - q[j])
                e = p[i] + (p[j] - p[i]) * k
                vp.append(e); vn.append(_unit(m[i] + (m[j] - m[i]) * k)); edge.append(e)
        for i in range(1, len(vp) - 1):
            outP.append(np.array([[vp[0], vp[i], vp[i + 1]]]))
            outN.append(np.array([[vn[0], vn[i], vn[i + 1]]]))
    r = np.concatenate(outP), np.concatenate(outN)
    if not cap:
        return r
    if len(edge) < 3:
        return r, empty()
    E = np.array(edge)
    c = E.mean(0)
    u, v, _ = _frame(n)
    ang = np.arctan2((E - c) @ v, (E - c) @ u)
    E = E[np.argsort(ang)]
    keepers = [E[0]]
    for e in E[1:]:
        if np.linalg.norm(e - keepers[-1]) > 1e-3:
            keepers.append(e)
    if len(keepers) < 3:
        return r, empty()
    return r, _face(np.array(keepers), n)


def port(g, cap=True):
    """Port half of a solid, closed along the centreline."""
    if not len(g[0]) or g[0][..., 2].max() <= 1e-6:
        return g
    if not cap:
        return clip_plane(g, (0, 0, 1), 0.0)
    a, b = clip_plane(g, (0, 0, 1), 0.0, cap=True)
    return join(a, b)


# ------------------------------------------------------------------ model

class Model:
    """Triangles collected per (node, material)."""

    def __init__(self, seed=1912):
        self.parts = {}
        self.rng = np.random.default_rng(seed)

    def add(self, node, mat, g, val=1.0):
        if g is None or not len(g[0]):
            return
        v = np.broadcast_to(np.asarray(val, float), g[0].shape[:1])[:, None] * np.ones((1, 3))
        self.parts.setdefault((node, mat), []).append((g[0], g[1], v))

    def place(self, node, item, at=(0, 0, 0), ry=0.0, s=(1, 1, 1), val=1.0, rz=0.0, rx=0.0):
        """Put down a prototype: a list of (material, Geo) or (material, Geo, tone)."""
        for m in item:
            self.add(node, m[0], xf(m[1], at, ry, rx, rz, s), val * (m[2] if len(m) > 2 else 1.0))

    def tone(self, spread=0.12):
        """Small random change of brightness, so repeated things differ."""
        return 1.0 - self.rng.random() * spread

    def merged(self):
        return {k: tuple(np.concatenate([p[i] for p in v]) for i in range(3)) for k, v in self.parts.items()}

    def count(self):
        out = {}
        for (n, m), v in self.parts.items():
            out[(n, m)] = sum(len(p[0]) for p in v)
        return out


def weld(P, N, V):
    """Shared vertices from triangle soup. Returns vertex arrays, an index
    array and, per vertex, a sample point pulled a little inside its faces."""
    t = len(P)
    p, n, v = P.reshape(-1, 3), N.reshape(-1, 3), V.reshape(-1)
    key = np.column_stack([np.round(p * 500), np.round(n * 40), np.round(v * 60)]).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    c = np.repeat(P.mean(1), 3, axis=0)
    d = c - p
    L = np.linalg.norm(d, axis=1, keepdims=True)
    pulled = p + d / np.maximum(L, 1e-9) * np.minimum(L * 0.25, 0.09)
    area = np.repeat(np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1), 3) + 1e-9
    k = len(first)
    S = np.zeros((k, 3))
    W = np.zeros(k)
    np.add.at(S, inv, pulled * area[:, None])
    np.add.at(W, inv, area)
    return p[first], _unit(n[first]), v[first], inv.reshape(t, 3), S / W[:, None]
