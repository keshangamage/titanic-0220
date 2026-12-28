"""
Mesh accumulator for the exterior model.

Everything is generated in the ship frame (x forward, y up, z starboard, metres) with numpy
and collected per (node, material). Surfaces that receive baked light also carry a chart:
a rectangle, in metres, that is packed into the 4096 px light map at the end.
"""
import math

import numpy as np

BUCKETS = {}
CHARTS = []          # (width m, height m, density)
ORIGINS = {}         # node -> pivot
AUTO = {"fittings": .34}     # nodes whose parts get a small chart each without asking; density
MIN_R = .035         # thinner bars than this read the neutral strip instead
MAX_STRIP = 1900     # px, longest light-map strip before it is cut


class Bucket:
    def __init__(self):
        self.v, self.f, self.uv, self.ch, self.soft, self.col, self.base = [], [], [], [], [], [], []
        self.n = 0


def bucket(node, mat):
    return BUCKETS.setdefault(node, {}).setdefault(mat, Bucket())


def raw(node, mat, V, F, uv=None, ch=None, soft=False, col=None):
    """V (n,3), F (m,3|4), uv (m,k,2) metres in chart, ch (m,) chart index or -1."""
    V = np.asarray(V, float).reshape(-1, 3)
    F = np.asarray(F, int)
    if not len(F):
        return
    if not np.isfinite(V).all():
        raise ValueError(f"non-finite vertex in {node}/{mat}")
    b = bucket(node, mat)
    m, k = F.shape
    b.v.append(V)
    b.base.append(b.n)
    b.f.append(F + b.n)
    b.uv.append(np.zeros((m, k, 2)) if uv is None else np.asarray(uv, float))
    b.ch.append(np.full(m, -1) if ch is None else np.broadcast_to(np.asarray(ch, int), (m,)).copy())
    b.soft.append(np.full(m, bool(soft)))
    b.col.append(np.ones((m, k, 4)) if col is None else np.asarray(col, float))
    b.n += len(V)


def chart(w, h, density):
    CHARTS.append((max(float(w), 1e-3), max(float(h), 1e-3), float(density)))
    return len(CHARTS) - 1


def normals(V, F):
    a = V[F[:, 1]] - V[F[:, 0]]
    b = V[F[:, -1]] - V[F[:, 0]]
    if F.shape[1] == 4:                      # diagonals: robust when one edge collapses
        a, b = V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]
    return np.cross(a, b)


def strip(sizes, density):
    """One chart holding several faces side by side. sizes [(w, h)] -> chart, left edge of each."""
    gap = 2.5 / (density * 20)
    x = np.concatenate([[0], np.cumsum([w + gap for w, _ in sizes])])
    return chart(x[-1] - gap, max(h for _, h in sizes), density), x[:-1]


def grid(node, mat, P, out=None, light=None, close=False, soft=False, uvw=None):
    """
    Quad patch from P (nu, nv, 3). `out`: direction, or function(points)->directions, that the
    faces should look towards. `light`: light-map density (relative) or None.
    """
    P = np.asarray(P, float)
    if light is None and node in AUTO and np.ptp(P.reshape(-1, 3), axis=0).max() > .12:
        light = AUTO[node]
    if close:
        P = np.concatenate([P, P[:1]], 0)
    nu, nv = P.shape[:2]
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    idx = lambda a, b: a * nv + b
    F = np.stack([idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)], 1)
    V = P.reshape(-1, 3)
    uv = ch = None
    if light:
        if uvw is None:
            du = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1)
            dv = np.linalg.norm(np.diff(P, axis=1), axis=2).max(0)
            u = np.concatenate([[0], np.cumsum(du)])
            v = np.concatenate([[0], np.cumsum(dv)])
        else:
            u, v = (np.asarray(q, float) for q in uvw)
        parts = max(1, math.ceil(u[-1] * light * 16 / MAX_STRIP))      # cut long strips to fit the atlas
        cuts = np.searchsorted(u, np.linspace(0, u[-1], parts + 1)[1:-1])
        which = np.searchsorted(cuts, np.arange(nu - 1), side="right")
        ids, starts = [], []
        for p in range(parts):
            cols = np.where(which == p)[0]
            if not len(cols):
                ids.append(-1); starts.append(0); continue
            starts.append(u[cols[0]])
            ids.append(chart(u[cols[-1] + 1] - u[cols[0]], v[-1], light))
        w = which[i]
        s = np.asarray(starts)[w]
        uv = np.stack([np.stack([u[i + a] - s, v[j + b]], 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1)
        ch = np.asarray(ids)[w]
    if close:                                 # weld the seam (UVs stay split)
        F = F % ((nu - 1) * nv)
        V = V[: (nu - 1) * nv]
    n = normals(V, F)
    ok = np.linalg.norm(n, axis=1) > 1e-9
    if out is not None and ok.any():
        c = V[F].mean(1)
        d = out(c) if callable(out) else np.asarray(out, float)
        s = (n * d).sum(1)
        if s[ok].sum() < 0:
            F = F[:, ::-1]
            if uv is not None:
                uv = uv[:, ::-1]
    raw(node, mat, V, F[ok], None if uv is None else uv[ok], None if ch is None else ch[ok], soft)


def area(poly):
    p = np.asarray(poly, float)
    q = np.roll(p, -1, 0)
    return 0.5 * float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum())


def height(y, x, z):
    """y is a number or a function of (x, z)."""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
    return np.broadcast_to(np.asarray(y(x, z) if callable(y) else y, float), x.shape)


def subdivide(outline, step, closed=True):
    """Insert points so that no edge of a plan outline is longer than `step`."""
    out = []
    n = len(outline)
    for a in range(n if closed else n - 1):
        p, q = np.asarray(outline[a], float), np.asarray(outline[(a + 1) % n], float)
        k = max(1, math.ceil(np.linalg.norm(q - p) / step))
        out += [tuple(p + (q - p) * t / k) for t in range(k)]
    return out if closed else out + [tuple(outline[-1])]


def poly(node, mat, outline, y, up=True, light=None, holes=()):
    """Polygon in plan (x, z), flat or following y(x, z)."""
    from mathutils.geometry import tessellate_polygon
    loops = [list(outline)] + [list(h) for h in holes]
    pts = np.asarray([p for l in loops for p in l], float)
    T = np.asarray(tessellate_polygon([[(p[0], p[1], 0.0) for p in l] for l in loops]), int)
    if not len(T):
        raise ValueError("empty tessellation")
    V = np.stack([pts[:, 0], height(y, pts[:, 0], pts[:, 1]), pts[:, 1]], 1)
    n = normals(V, T)
    flip = (n[:, 1] < 0) if up else (n[:, 1] > 0)
    T[flip] = T[flip][:, ::-1]
    T = T[np.abs(n[:, 1]) > 1e-9]
    uv = ch = None
    if light:
        lo = pts.min(0)
        uv = (pts - lo)[T]
        ch = chart(*(pts.max(0) - lo), light)
    raw(node, mat, V, T, uv, ch)


def wall(node, mat, outline, y0, y1, light=None, closed=True, out=1, step=9.0):
    """Vertical strip along a plan outline. out=1 looks away from the enclosed area."""
    p = np.asarray(subdivide(outline, step, closed), float)
    P = np.stack([np.stack([p[:, 0], height(y, p[:, 0], p[:, 1]), p[:, 1]], 1) for y in (y0, y1)], 1)
    if closed:
        P = np.concatenate([P, P[:1]], 0)
    n = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])      # winding from the outline itself, so concave plans work
    e = p[1] - p[0]
    outward = np.array([e[1], 0, -e[0]]) * (1 if area(outline) > 0 else -1) * out
    if n @ outward < 0:
        P = P[:, ::-1]
    grid(node, mat, P, None, light)


def offset(outline, d):
    """Grow a plan outline by d (mitred)."""
    p = np.asarray(outline, float)
    s = 1 if area(outline) > 0 else -1
    a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
    na = np.stack([a[:, 1], -a[:, 0]], 1) / np.linalg.norm(a, axis=1)[:, None] * s
    nb = np.stack([b[:, 1], -b[:, 0]], 1) / np.linalg.norm(b, axis=1)[:, None] * s
    m = na + nb
    m = m / np.maximum((m * m).sum(1), 0.5)[:, None] * 2
    return [tuple(q) for q in p + m * d]


def above(y, d):
    return (lambda x, z: height(y, x, z) + d) if callable(y) else y + d


def prism(node, mat, outline, y0, y1, top=True, bottom=False, light=None, roof=None, over=0.0, thick=0.12, roof_light=None):
    """House: walls plus roof. A `roof` material with an overhang gives a visible roof edge."""
    wall(node, mat, outline, y0, y1, light)
    if roof:
        o = offset(outline, over) if over else outline
        t = above(y1, thick)
        wall(node, mat, o, y1, t, None)
        poly(node, roof, subdivide(o, 9.0), t, True, roof_light or light)
        if over:
            poly(node, mat, o, y1, False, None)
    elif top:
        poly(node, mat, subdivide(outline, 9.0), y1, True, roof_light or light)
    if bottom:
        poly(node, mat, outline, y0, False, light)


def rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def sym(half):
    """Close a starboard half outline (z >= 0) across the centreline."""
    return list(half) + [(x, -z) for x, z in reversed(half) if z > 1e-6]


def frame(d, up=(0, 1, 0)):
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    u = np.asarray(up, float)
    if abs(d @ u) > 0.98 * np.linalg.norm(u):
        u = np.array([1.0, 0, 0])
    a = np.cross(d, u); a /= np.linalg.norm(a)
    return a, np.cross(a, d), d


def _fan(node, mat, ring, d):
    tri = np.array([[0, q, q + 1] for q in range(1, len(ring) - 1)])
    if normals(ring, tri).sum(0) @ d < 0:
        tri = tri[:, ::-1]
    uv = ch = None
    r = np.linalg.norm(ring - ring.mean(0), axis=1).max()
    if node in AUTO and r > .1:
        a, b, _ = frame(d)
        q = np.stack([ring @ a, ring @ b], 1); q -= q.min(0)
        uv, ch = q[tri], chart(*q.max(0), AUTO[node])
    raw(node, mat, ring, tri, uv, ch)


def tube(node, mat, pts, r, sides=6, caps=True, soft=None):
    """Round bar along a polyline; r is a number or one per point."""
    p = np.asarray(pts, float)
    n = len(p)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    t = np.zeros_like(p)
    t[1:-1] = p[2:] - p[:-2]
    t[0], t[-1] = p[1] - p[0], p[-1] - p[-2]
    ang = np.arange(sides) * 2 * np.pi / sides + np.pi / sides
    rings, a0 = [], None
    for k in range(n):                        # parallel transport, so bends do not twist
        d = t[k] / np.linalg.norm(t[k])
        if a0 is None:
            a, b, _ = frame(d)
        else:
            a = a0 - d * (a0 @ d); a /= np.linalg.norm(a)
            b = np.cross(a, d)
        a0 = a
        rings.append(p[k] + r[k] * (np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b))
    V = np.concatenate(rings)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij")
    i, j = i.ravel(), j.ravel()
    k = (j + 1) % sides
    F = np.stack([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j], 1)
    uv = ch = None
    if node in AUTO and r.max() > MIN_R:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        w = 2 * np.pi * r.max() / sides
        uv = np.stack([np.stack([s[i + a], (j + b) * w], 1) for a, b in ((0, 0), (0, 1), (1, 1), (1, 0))], 1)
        ch = chart(s[-1], sides * w, AUTO[node])
    c = V[F].mean(1) - (p[i] + p[i + 1]) / 2
    if (normals(V, F) * c).sum() < 0:
        F = F[:, ::-1]
        uv = None if uv is None else uv[:, ::-1]
    raw(node, mat, V, F, uv, ch, soft=(sides <= 8) if soft is None else soft)
    if caps:
        for e, d in ((0, -t[0]), (n - 1, t[-1])):
            if r[e] >= 0.004:
                _fan(node, mat, V[e * sides:(e + 1) * sides], d)


def lathe(node, mat, origin, profile, axis=(0, 1, 0), sides=16, scale=(1, 1), cap0=False, cap1=True, soft=False, light=None, phase=0.0):
    """Turned shape: profile [(radius, distance along axis)]. With a vertical axis scale = (x, z)."""
    d = np.asarray(axis, float); d = d / np.linalg.norm(d)
    if abs(d[1]) > 0.7:
        a = np.array([1.0, 0, 0]) - d * d[0]; a /= np.linalg.norm(a)
    else:
        a = np.cross(d, [0, 1.0, 0]); a /= np.linalg.norm(a)
    b = np.cross(a, d)
    ang = np.arange(sides) * 2 * np.pi / sides + phase
    o = np.asarray(origin, float)
    P = np.stack([[o + r * (np.cos(t) * scale[0] * a + np.sin(t) * scale[1] * b) + h * d for r, h in profile] for t in ang])
    h0 = np.mean([h for _, h in profile])
    grid(node, mat, P, lambda c: c - o - h0 * d, light, close=True, soft=soft)
    for flag, k, s in ((cap0, 0, -1), (cap1, -1, 1)):
        if flag and profile[k][0] > 1e-4:
            _fan(node, mat, P[:, k], d * s)


_BOX = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]) / 2
_BF = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 4, 7, 3]])


def box(node, mat, c, size, axes=None, drop=()):
    """Box centred at c. axes: rows give the directions of its sides. drop: faces to omit
    (0 -z, 1 +z, 2 -y, 3 +y, 4 +x, 5 -x)."""
    size = np.asarray(size, float)
    V = _BOX * size
    F = np.delete(_BF, list(drop), 0) if len(drop) else _BF
    uv = ch = None
    if node in AUTO and np.sort(size)[1] > .07:
        sides = [np.delete(size, k)[::1] for k in (2, 2, 1, 1, 0, 0)]
        faces = [k for k in range(6) if k not in drop]
        ch, x = strip([sides[k] for k in faces], AUTO[node])
        uv = np.stack([np.delete(V[_BF[k]], (2, 2, 1, 1, 0, 0)[k], 1) + sides[k] / 2 + [x[n], 0] for n, k in enumerate(faces)])
    if axes is not None:
        A = np.asarray(axes, float)
        V = V @ A
        if np.linalg.det(A) < 0:
            F = F[:, ::-1]
            uv = None if uv is None else uv[:, ::-1]
    raw(node, mat, V + np.asarray(c, float), F, uv, ch)


def beam(node, mat, p, q, w, h, up=(0, 1, 0), drop=()):
    """Rectangular bar from p to q, w across and h along `up`."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    a, b, d = frame(q - p, up)
    box(node, mat, (p + q) / 2, (np.linalg.norm(q - p), h, w), np.stack([d, b, a]), drop)


def quads(node, mat, C, U, W, w, h, col=None):
    """Many small quads. C centres, U right, W up (n,3); w, h sizes. UV0 0..1. They face U x W."""
    C, U, W = (np.asarray(q, float).reshape(-1, 3) for q in (C, U, W))
    n = len(C)
    w, h = (np.broadcast_to(np.asarray(q, float), (n,))[:, None] / 2 for q in (w, h))
    V = np.stack([C - U * w - W * h, C + U * w - W * h, C + U * w + W * h, C - U * w + W * h], 1).reshape(-1, 3)
    F = np.arange(4 * n).reshape(n, 4)
    uv = np.broadcast_to(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), (n, 4, 2))
    c = None if col is None else np.repeat(np.asarray(col, float).reshape(n, 1, 4), 4, 1)
    raw(node, mat, V, F, uv, None, False, c)


def mark():
    return {(n, m): len(b.v) for n, ms in BUCKETS.items() for m, b in ms.items()}


def copy_from(start, transform):
    """Duplicate everything added since mark() through transform(points)."""
    e = np.array([[1.0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0]])
    t = transform(e)
    flip = np.linalg.det(t[:3] - t[3]) < 0
    for node, mats in list(BUCKETS.items()):
        for mat, b in list(mats.items()):
            k = start.get((node, mat), 0)
            for V, F, uv, ch, so, co, base in list(zip(b.v, b.f, b.uv, b.ch, b.soft, b.col, b.base))[k:]:
                G = F - base
                c2 = ch.copy()
                for c in np.unique(ch):
                    if c >= 0:
                        c2[ch == c] = chart(*CHARTS[c])
                if flip:
                    G, uv, co = G[:, ::-1], uv[:, ::-1], co[:, ::-1]
                raw(node, mat, transform(V), G, uv, c2, bool(so[0]), co)


def mirror(start):
    """Port copy of everything added since `start`."""
    copy_from(start, lambda V: V * np.array([1.0, 1, -1]))


# ------------------------------------------------------------------ light-map atlas
def pack(size=4096, pad=3):
    """Pack every chart on shelves. Returns (offset px, rotated, px per metre) per chart."""
    n = len(CHARTS)
    W, H, D = (np.array([c[k] for c in CHARTS]) for k in range(3))

    def attempt(s):
        k = D * s
        w, h = np.ceil(W * k) + 1 + 2 * pad, np.ceil(H * k) + 1 + 2 * pad
        rot = h > w
        a, b = np.where(rot, h, w), np.where(rot, w, h)
        if a.max() > size:
            return None
        pos, y, smallest = np.zeros((n, 2)), 8, a.min()    # 8 px strip kept for unlit geometry
        open_ = []
        for q in np.lexsort((-a, -b)):
            for sh in open_:
                if sh[2] + a[q] <= size and b[q] <= sh[1]:
                    pos[q] = sh[2], sh[0]; sh[2] += a[q]
                    if size - sh[2] < smallest:
                        open_.remove(sh)
                    break
            else:
                if y + b[q] > size - 4:                    # and 4 px at the far edge
                    return None
                open_.append([y, b[q], a[q]])
                pos[q] = 0, y
                y += b[q]
        return pos + pad, rot, k

    lo, hi, best = 1.0, 60.0, None
    for _ in range(14):
        mid = (lo + hi) / 2
        r = attempt(mid)
        if r:
            best, lo = r, mid
        else:
            hi = mid
    if best is None:
        raise RuntimeError("light map does not fit")
    print(f"[atlas] {n} charts, {lo:.1f} px/m at density 1, {float((W * H * best[2] ** 2).sum() / size ** 2):.0%} filled")
    return best


def atlas_uv(uv, ch, packing, size=4096):
    """Chart-local metres -> atlas coordinates."""
    pos, rot, k = packing
    out = np.full_like(uv, 3.0 / size)        # unlit geometry points at the reserved strip
    ok = ch >= 0
    if ok.any():
        c = ch[ok]
        p = uv[ok] * k[c][:, None, None] + 0.5
        r = rot[c]
        p[r] = p[r][:, :, ::-1]
        out[ok] = (p + pos[c][:, None, :]) / size
    return out


# ------------------------------------------------------------------ Blender
def to_blender(V):
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)


def build(materials, packing, light_nodes, window_nodes=("windows",), angle=38.0):
    import bpy
    objs = {}
    for node, mats in BUCKETS.items():
        o = np.asarray(ORIGINS.get(node, (0, 0, 0)), float)
        V, loops, starts, totals, mi, uv, soft, col = [], [], [], [], [], [], [], []
        nv = nl = 0
        names = sorted(mats)
        for m_i, m in enumerate(names):
            b = mats[m]
            V.append(np.concatenate(b.v) - o)
            for F, U, C, S, K in zip(b.f, b.uv, b.ch, b.soft, b.col):
                k = F.shape[1]
                loops.append((F + nv).ravel())
                starts.append(nl + np.arange(len(F)) * k)
                totals.append(np.full(len(F), k))
                mi.append(np.full(len(F), m_i))
                uv.append((atlas_uv(U, C, packing) if node in light_nodes else U).reshape(-1, 2))
                soft.append(S)
                col.append(K.reshape(-1, 4))
                nl += F.size
            nv += b.n
        V = to_blender(np.concatenate(V))
        loops, starts, totals, mi = map(np.concatenate, (loops, starts, totals, mi))
        me = bpy.data.meshes.new(node)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype("f").ravel())
        me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype("i"))
        me.polygons.add(len(starts))
        me.polygons.foreach_set("loop_start", starts.astype("i"))
        me.polygons.foreach_set("material_index", mi.astype("i"))
        for m in names:
            me.materials.append(materials[m])
        if node in light_nodes:
            me.uv_layers.new(name="UVMap")       # empty first set, so the light map is TEXCOORD_1
            me.uv_layers["UVMap"].data.foreach_set("uv", np.zeros(len(loops) * 2, "f"))
            me.uv_layers.new(name="light").data.foreach_set("uv", np.concatenate(uv).astype("f").ravel())
        elif node in window_nodes:
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(uv).astype("f").ravel())
            a = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
            a.data.foreach_set("color", np.concatenate(col).astype("f").ravel())
        me.update(calc_edges=True)
        n0 = len(me.polygons)
        if me.validate(verbose=False):
            print(f"[mesh] {node}: validate() changed the mesh, {n0 - len(me.polygons)} faces dropped")
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.set_sharp_from_angle(angle=math.radians(angle))
        s = np.concatenate(soft)
        if s.any() and len(s) == len(me.polygons):
            e = np.empty(len(me.loops), "i"); me.loops.foreach_get("edge_index", e)
            sharp = np.zeros(len(me.edges), bool)
            at = me.attributes.get("sharp_edge")
            if at:
                at.data.foreach_get("value", sharp)
                sharp[np.unique(e[np.repeat(s, totals)])] = False
                at.data.foreach_set("value", sharp)
        ob = bpy.data.objects.new(node + "_mesh", me)
        parent = bpy.data.objects.new(node, None)     # keeps the pivot through quantisation
        parent.location = to_blender(o[None])[0]
        for q in (parent, ob):
            bpy.context.scene.collection.objects.link(q)
        ob.parent = parent
        objs[node] = ob
        print(f"[mesh] {node:14s} {len(names):2d} materials {len(V):7d} verts {int((totals - 2).sum()):7d} tris")
    return objs
