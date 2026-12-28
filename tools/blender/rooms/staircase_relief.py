"""Carving in relief for the staircase: ornament modelled as height over a plane, then turned into a light mesh.

A Relief is a grid of heights. Strokes, leaves, fruit and folds are laid on it; where two overlap the higher one shows,
as in carving. `mesh()` keeps only what stands proud of the ground and thins it to the number of triangles asked for.
Nothing here needs Blender except the thinning, so a pattern can be judged as a picture in a second (`shade()`).
"""
import math

import numpy as np


def smooth_path(P, n=8, closed=False):
    P = np.asarray(P, float)
    m = len(P)
    if m < 3 or n < 2:
        return P
    get = (lambda i: P[i % m]) if closed else (lambda i: P[min(max(i, 0), m - 1)])
    out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = get(i - 1), get(i), get(i + 1), get(i + 2)
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[0] if closed else P[-1])
    return np.array(out)


def spiral(cx, cy, r0, r1, a0, turns, n=40):
    """From radius r0 at angle a0 (degrees) winding to r1. Positive turns run anticlockwise."""
    t = np.linspace(0, 1, n)
    a = math.radians(a0) + 2 * math.pi * turns * t
    r = r0 + (r1 - r0) * t ** .85
    return np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])


class Relief:
    def __init__(self, x, y, res):
        self.res = res
        self.x = np.arange(x[0], x[1] + res * .5, res)
        self.y = np.arange(y[0], y[1] + res * .5, res)
        self.z = np.zeros((len(self.y), len(self.x)))
        self.off = 0.0

    # ---- laying things on
    def _win(self, lo, hi):
        i0, i1 = np.searchsorted(self.x, lo[0]), np.searchsorted(self.x, hi[0])
        j0, j1 = np.searchsorted(self.y, lo[1]), np.searchsorted(self.y, hi[1])
        if i1 <= i0 or j1 <= j0:
            return None
        s = np.s_[j0:j1, i0:i1]
        X, Y = np.meshgrid(self.x[i0:i1], self.y[j0:j1])
        return s, X, Y

    def lay(self, s, Z, inside, k=0.0, mode='max'):
        old = self.z[s]
        Z = np.where(inside, Z + self.off, -1e3)
        if mode == 'add':
            new = np.where(inside, old + Z, old)
        elif mode == 'set':
            new = np.where(inside, Z, old)
        elif k > 0:
            h = np.clip(.5 + .5 * (Z - old) / k, 0, 1)
            new = np.where(inside, old * (1 - h) + Z * h + k * h * (1 - h), old)
            new = np.maximum(new, old)
        else:
            new = np.maximum(old, Z)
        self.z[s] = new

    def nearest(self, P, pad):
        """Window round a path; for each cell: signed distance (left positive), place along it 0-1."""
        P = np.asarray(P, float)
        w = self._win(P.min(0) - pad, P.max(0) + pad)
        if w is None:
            return None
        s, X, Y = w
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        best, sign, at = np.full(X.shape, 1e9), np.zeros(X.shape), np.zeros(X.shape)
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]
            L2 = d @ d
            if L2 < 1e-16:
                continue
            t = np.clip(((X - P[i, 0]) * d[0] + (Y - P[i, 1]) * d[1]) / L2, 0, 1)
            ex, ey = X - P[i, 0] - t * d[0], Y - P[i, 1] - t * d[1]
            q = np.hypot(ex, ey)
            m = q < best
            best = np.where(m, q, best)
            sign = np.where(m, np.sign(d[0] * ey - d[1] * ex), sign)
            at = np.where(m, (run[i] + t * math.sqrt(L2)) / run[-1], at)
        return s, best * np.where(sign == 0, 1, sign), at

    def stroke(self, P, r, h, z=0.0, n=8, k=0.0, form='round', closed=False, fn=None, mode='max'):
        """A bar along a path. r, h, z: a number or values spread evenly along it. form: round, flat, ridge, hollow, or give
        fn(t, q) with q from -1 to 1 across it, returning a share of h."""
        P = smooth_path(P, n, closed)
        run = lambda v, t: np.interp(t, np.linspace(0, 1, len(v)), v) if np.ndim(v) else v
        near = self.nearest(P, float(np.max(r)) + self.res * 2)
        if near is None:
            return
        s, d, t = near
        R = np.maximum(run(r, t), 1e-9)
        q = d / R
        inside = np.abs(q) < 1
        u = np.clip(1 - q * q, 0, 1)
        if fn is not None:
            f = fn(t, q)
        elif form == 'round':
            f = np.sqrt(u)
        elif form == 'flat':
            f = np.clip((1 - np.abs(q)) * 3, 0, 1) ** .5
        elif form == 'ridge':
            f = 1 - np.abs(q)
        elif form == 'hollow':
            f = .35 + .65 * np.abs(q) ** 2 * np.clip((1 - np.abs(q)) * 6, 0, 1) ** .5
        else:
            f = u
        self.lay(s, run(z, t) + run(h, t) * f, inside, k, mode)

    def groove(self, P, r, depth, n=8, closed=False):
        """Cuts along a path. Never below the ground."""
        P = smooth_path(P, n, closed)
        near = self.nearest(P, float(np.max(r)) + self.res * 2)
        if near is None:
            return
        s, d, t = near
        run = lambda v: np.interp(t, np.linspace(0, 1, len(v)), v) if np.ndim(v) else v
        q = d / np.maximum(run(r), 1e-9)
        cut = run(depth) * np.clip(1 - q * q, 0, 1) ** .8
        old = self.z[s]
        self.z[s] = np.where((np.abs(q) < 1) & (old > 1e-9), np.maximum(old - cut, old * .12), old)

    def dome(self, cx, cy, rx, ry, h, ang=0.0, z=0.0, p=.5, k=0.0):
        """Part of an egg."""
        R = max(rx, ry) + self.res * 2
        w = self._win((cx - R, cy - R), (cx + R, cy + R))
        if w is None:
            return
        s, X, Y = w
        a = math.radians(ang)
        u, v = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a), -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
        q = 1 - (u / rx) ** 2 - (v / ry) ** 2
        self.lay(s, z + h * np.clip(q, 0, 1) ** p, q > 0, k)

    def area(self, P, h, edge, z=0.0, n=1, k=0.0, fn=None):
        """A filled outline with a rounded edge. fn(X, Y) adds to the height."""
        P = smooth_path(P, n, True) if n > 1 else np.vstack([P, P[:1]]).astype(float)
        near = self.nearest(P, self.res * 2)
        if near is None:
            return
        s, d, _ = near
        X, Y = np.meshgrid(self.x[s[1]], self.y[s[0]])
        ins = np.zeros(X.shape, bool)
        for (ax, ay), (bx, by) in zip(P[:-1], P[1:]):
            if ay == by:
                continue
            c = (ay > Y) != (by > Y)
            ins ^= c & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
        e = np.clip(np.abs(d) / edge, 0, 1)
        Z = z + h * np.sqrt(1 - (1 - e) ** 2)
        if fn is not None:
            Z = Z + fn(X, Y) * e
        self.lay(s, Z, ins, k)

    # ---- ornament
    def leaf(self, P, w, h, z=0.0, n=8, veins=5, lobes=0, cup=.35, lift=0.0, tip=.75):
        """A leaf along its spine. lobes > 0 scallops the edge like acanthus. lift raises the tip."""
        P = smooth_path(P, n)
        near = self.nearest(P, w * 1.1)
        if near is None:
            return
        s, d, t = near
        W = w * np.sin(np.pi * np.clip(t, 0, 1) ** tip) ** .75
        W = np.maximum(W, w * .16 * (1 - t))
        if lobes:
            W = W * (.74 + .26 * np.abs(np.sin(np.pi * lobes * (t + .06 * np.abs(d) / w))))
        W = np.maximum(W, 1e-9)
        q = np.abs(d) / W
        inside = q < 1
        body = np.clip(1 - q ** 2.4, 0, 1) ** .5 * (1 - cup) + cup * np.clip(1 - np.abs(q - .55) / .55, 0, 1)
        mid = np.exp(-(q / .13) ** 2)
        body = body * (1 - .45 * np.exp(-(q / .22) ** 2)) + .4 * mid * (1 - t)
        if veins:
            body = body - .1 * (.5 + .5 * np.cos(2 * np.pi * (veins * t + q * .8))) * np.clip(q * 3, 0, 1)
        self.lay(s, z + lift * t + h * body * (.55 + .45 * np.sin(np.pi * np.clip(t * .8 + .15, 0, 1))), inside)

    def flower(self, cx, cy, r, h, petals=5, z=0.0, turn=0.0, layers=2):
        for q in range(layers):
            rr, off = r * (1 - .42 * q), turn + q * 180 / petals
            for i in range(petals):
                a = math.radians(off + 360 * i / petals)
                self.dome(cx + rr * .58 * math.cos(a), cy + rr * .58 * math.sin(a), rr * .44, rr * .38, h * (.62 + .22 * q), math.degrees(a), z)
        self.dome(cx, cy, r * .2, r * .2, h * 1.05, z=z)

    def garland(self, P, r, h, rng, z=0.0, n=10, step=.95, leaves=True):
        """Fruit, flowers and leaves bound along a path. r may swell along it."""
        P = smooth_path(P, n)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        R = lambda t: float(np.interp(t, np.linspace(0, 1, len(r)), r)) if np.ndim(r) else r
        at = lambda d: np.array([np.interp(d, run, P[:, 0]), np.interp(d, run, P[:, 1])])
        if leaves:
            d = 0.0
            while d < run[-1]:
                t = d / run[-1]
                p, q = at(d), at(min(d + .01 * run[-1] + 1e-6, run[-1]))
                a = math.atan2(*(q - p)[::-1]) if np.linalg.norm(q - p) > 0 else 0
                for sd in (1, -1):
                    b = a + sd * rng.uniform(.6, 1.15)
                    L = R(t) * rng.uniform(1.25, 1.75)
                    e = p + L * np.array([math.cos(b), math.sin(b)])
                    m = (p + e) / 2 + .16 * L * np.array([-math.sin(b), math.cos(b)]) * sd
                    self.leaf([p, m, e], R(t) * .42, h * .6, z, n=5, veins=3)
                d += R(t) * .8
        d = R(0) * .4
        while d < run[-1]:
            t = d / run[-1]
            p, rr = at(d), R(t)
            kind = rng.integers(0, 5)
            o = rng.uniform(-.25, .25, 2) * rr
            if kind == 0:
                self.dome(*(p + o), rr * .7, rr * .7, h, z=z)
                self.dome(*(p + o + rr * .28), rr * .12, rr * .12, h * 1.05, z=z)
            elif kind == 1:
                for _ in range(9):
                    b = p + rng.uniform(-.55, .55, 2) * rr
                    self.dome(*b, rr * .27, rr * .27, h * .55, z=z + h * .35)
            elif kind == 2:
                self.flower(*(p + o), rr * .85, h, 5, z, rng.uniform(0, 70))
            elif kind == 3:
                self.dome(*(p + o), rr * .85, rr * .55, h * .95, rng.uniform(0, 180), z)
            else:
                self.dome(*(p + o * 1.4 + rr * .3), rr * .46, rr * .46, h * .9, z=z)
                self.dome(*(p + o * 1.4 - rr * .3), rr * .46, rr * .46, h * .85, z=z)
            d += rr * step

    # ---- results
    def mirrored(self):
        """Left half copied over the right (x = 0 is the axis)."""
        self.z = np.maximum(self.z, self.z[:, ::-1])
        return self

    def shade(self, scale=1.0, sun=(-.45, .6, .65)):
        gy, gx = np.gradient(self.z * scale, self.res)
        n = np.dstack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        s = np.array(sun) / np.linalg.norm(sun)
        v = np.clip(n @ s, 0, 1) * .85 + .15 * n[..., 2]
        return np.clip(v[::-1], 0, 1)

    def solid(self, eps):
        """Vertices and triangles of all that stands higher than eps, foot of the edge brought down to the ground."""
        ny, nx = self.z.shape
        on = self.z > eps
        cell = on[:-1, :-1] | on[1:, :-1] | on[:-1, 1:] | on[1:, 1:]
        j, i = np.nonzero(cell)
        a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i
        flip = np.abs(self.z[j, i] - self.z[j + 1, i + 1]) > np.abs(self.z[j, i + 1] - self.z[j + 1, i])
        T = np.concatenate([np.where(flip[:, None], np.column_stack([a, b, d]), np.column_stack([a, b, c])),
                            np.where(flip[:, None], np.column_stack([b, c, d]), np.column_stack([a, c, d]))])
        used, inv = np.unique(T, return_inverse=True)
        X, Y = np.meshgrid(self.x, self.y)
        V = np.column_stack([X.ravel(), Y.ravel(), np.where(on, self.z, 0).ravel()])[used]
        return V, inv.reshape(-1, 3)

    def mesh(self, tris, eps=None, scale=1.0, depth=1.0):
        """(V, F) in metres, thinned to about `tris` triangles."""
        V, F = self.solid(eps if eps is not None else self.z.max() * .03)
        V = V * [scale, scale, scale * depth]
        return thin(V, F, tris)


def thin(V, F, tris, sym=False):
    """Blender's collapse, on arrays."""
    import bpy
    if len(F) <= tris:
        return V, F
    me = bpy.data.meshes.new('thin')
    size = float(np.ptp(V, axis=0).max())
    me.from_pydata((V / size).tolist(), [], F.tolist())
    ob = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = tris / len(F)
    m.use_collapse_triangulate = True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = ev.to_mesh()
    out.calc_loop_triangles()
    v = np.empty(len(out.vertices) * 3, np.float32)
    out.vertices.foreach_get('co', v)
    f = np.empty(len(out.loop_triangles) * 3, np.int32)
    out.loop_triangles.foreach_get('vertices', f)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return v.reshape(-1, 3).astype(float) * size, f.reshape(-1, 3)
