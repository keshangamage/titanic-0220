"""Joinery and small solids for the bridge, on top of rooms/common.py.

Everything is drawn in the local frame of common.py. For a wall that is: x to the viewer's right, y up, z out of the
wall. Three things here change how common.py works, for this room only:

  weld()    lets flat pieces of different materials share their corners (planks and the pitch between them), so that
            the light map lays a whole floor or wall out as one piece instead of hundreds of strips
  soften()  keeps the colour of light that is too strong to store. A lamp a hand's breadth from a compass card is
            fifty times brighter than the room it stands in; cut off channel by channel it would turn white, then blue
  settle()  gives the finished room the sheer and camber of the deck. The room is drawn on a level floor first
"""
import contextlib
import math

import numpy as np

from rooms import common as c

FLAT = 47.5                                            # parts with this fold angle are welded
_plumb = []                                            # (first part, last part, first lamp, last lamp, nodes, x, z)


# ------------------------------------------------------------------ the three changes

def weld():
    plain = c._object

    def welded(name, parts, mats, world):
        flat = [p for p in parts if p[6] == FLAT]
        if not name.startswith('static|map') or not flat:
            return plain(name, parts, mats, world)
        # One pool of corners for the flat pieces. Each piece keeps its own faces and material.
        pool, out, at = {}, [], []
        for p in flat:
            to = []
            for q in np.round(p[1], 5):
                k = tuple(q)
                if k not in pool:
                    pool[k] = len(pool)
                    at.append(q)
                to.append(pool[k])
            out.append((p, to))
        at = np.array(at)
        rest = [p for p in parts if p[6] != FLAT]
        # The first flat piece carries the whole pool; the others add faces that point into it.
        first = True
        merged, offset = [], 0
        for p, to in out:
            F = [[to[i] + offset for i in f] for f in p[2]]
            merged.append((p[0], at if first else np.zeros((0, 3)), F, p[3], p[4], p[5], p[6]))
            first = False
        return _object(name, merged, rest, mats, world, len(at))
    c._object = welded


def _object(name, flat, rest, mats, world, pool):
    """As common._object, except that the flat parts index one shared pool of corners."""
    import bpy
    V, loops, sizes, uv, mi = [], [], [], [], []
    for mat, P, F, T, *_ in flat:
        V.append(P @ world[:3, :3].T + world[:3, 3])
        uv.append(T)
        for f in F:
            loops.extend(f)
            sizes.append(len(f))
        mi += [mats.index(mat)] * len(F)
    at = pool
    for mat, P, F, T, *_ in rest:
        V.append(P @ world[:3, :3].T + world[:3, 3])
        uv.append(c._metres(P, F) if T is None else T)
        for f in F:
            loops.extend(i + at for i in f)
            sizes.append(len(f))
        mi += [mats.index(mat)] * len(F)
        at += len(P)
    V = np.concatenate(V) @ c.BL.T
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', np.array(loops, np.int32))
    me.polygons.add(len(sizes))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    me.polygons.foreach_set('loop_total', np.array(sizes, np.int32))
    me.polygons.foreach_set('material_index', np.array(mi, np.int32))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(uv).astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.set_sharp_from_angle(angle=math.radians(40))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    w = ob.modifiers.new('w', 'WEIGHTED_NORMAL')
    w.keep_sharp, w.weight, w.mode = True, 90, 'FACE_AREA'
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier='w')
    return ob


def soften(lift=1.25):
    """Holds the main light, all three colours alike, at the level where common.finish() would cut each one off.
    lift: how much brighter everything below that level is stored."""
    plain = c._bake

    def bake(*a, **kw):
        got, points = plain(*a, **kw)
        maps, verts = got['main']
        both = np.concatenate([q.max(-1).ravel() for q in (maps, verts) if q is not None and len(q)])
        full = max(float(np.percentile(both[both > 1e-4], 99.5)), 1e-4)

        def hold(m):
            if m is None or not len(m):
                return m
            x = m.max(-1, keepdims=True) / full
            return m * (np.minimum(x * lift, 1) / np.maximum(x, 1e-9))
        got['main'] = hold(maps), hold(verts)
        return got, points
    c._bake = bake


@contextlib.contextmanager
def plumb(x, z):
    """What is made inside stands upright on the deck at (x, z) and is not bent to its slope."""
    p, l, n = len(c.PARTS), len(c.LAMPS), set(c._nodes)
    yield
    _plumb.append((p, len(c.PARTS), l, len(c.LAMPS), set(c._nodes) - n, x, z))


GRAINED = ('wood_', 'grating_', 'lino_', 'cloth_', 'dial_')


def plain_uv():
    """Small painted and metal parts need no surface coordinates: their grain is finer than the eye. One value for all
    of them lets corners be shared and halves the size of the file."""
    for n, (mat, V, F, uv, light, node, angle) in enumerate(c.PARTS):
        if light == 'auto' and len(V) > 60:               # turned work: rings enough of its own to be lit at the corners
            light = 'fine'
        if mat.startswith(GRAINED) or light == 'map' or (light == 'auto' and node == 'static' and c._is_long(V, F)):
            if uv is None:
                uv = c._metres(V, F)
            if mat.startswith('dial_'):
                c.PARTS[n] = (mat, V, F, uv, light, node, angle)
            else:                                         # round numbers pack better
                g = 1024 if light == 'map' else 256
                c.PARTS[n] = (mat, V, F, np.round(np.asarray(uv) * g) / g, light, node, angle)
            continue
        c.PARTS[n] = (mat, V, F, np.zeros((sum(len(f) for f in F), 2)), light, node, angle)


def settle(rise):
    """rise(x, z): how far the deck lies above or below the level it was drawn on."""
    f = np.vectorize(rise)
    fixed, lamps, nodes = {}, {}, {}
    for p0, p1, l0, l1, names, x, z in _plumb:
        d = float(rise(x, z))
        fixed.update({k: d for k in range(p0, p1)})
        lamps.update({k: d for k in range(l0, l1)})
        nodes.update({k: d for k in names})
    for k, (mat, V, F, uv, light, node, angle) in enumerate(c.PARTS):
        if node != 'static':
            continue
        V = V.copy()
        V[:, 1] += fixed[k] if k in fixed else f(V[:, 0], V[:, 2])
        c.PARTS[k] = (mat, V, F, uv, light, node, angle)
    for k, l in enumerate(c.LAMPS):
        l['at'] = l['at'] + [0, lamps[k] if k in lamps else float(rise(l['at'][0], l['at'][2])), 0]
    for n in [n for n in c._nodes if n != 'static']:
        c._nodes[n] = c._nodes[n].copy()
        c._nodes[n][1, 3] += nodes[n] if n in nodes else float(rise(c._nodes[n][0, 3], c._nodes[n][2, 3]))


# ------------------------------------------------------------------ flat work

def _cells(A, B, lane, seam, holes, first=0.0):
    """Cuts a rectangle into lanes, seams and what is left round the holes. Yields (is seam, a0, a1, b0, b1, lane number)."""
    cuts = {0.0, A}
    if lane:
        k = first
        while k < A:
            for q in (k, k + seam):
                if 0 < q < A:
                    cuts.add(q)
            k += lane
    for a0, a1, b0, b1 in holes:
        cuts |= {min(max(a0, 0), A), min(max(a1, 0), A)}
    a = sorted(cuts)
    a = [q for i, q in enumerate(a) if i == 0 or q - a[i - 1] > 1e-4]
    b = sorted({0.0, B} | {min(max(q, 0), B) for h in holes for q in h[2:]})
    for i in range(len(a) - 1):
        m = (a[i] + a[i + 1]) / 2
        dark = bool(lane) and m >= first and (m - first) % lane < seam
        for j in range(len(b) - 1):
            n = (b[j] + b[j + 1]) / 2
            if any(h[0] < m < h[1] and h[2] < n < h[3] for h in holes):
                continue
            yield dark, a[i], a[i + 1], b[j], b[j + 1], int((m - first) // lane) if lane else 0


def boards(W, H, holes=(), lane=.126, seam=.005, along='y', mat='paint_white', dark='paint_seam', at=(0, 0, 0), first=.02):
    """Matched boarding on [0, W] x [0, H], facing +z. holes: (x0, x1, y0, y1). lane=None for a plain painted sheet."""
    turn = along == 'x'
    A, B = (H, W) if turn else (W, H)
    hs = [(h[2], h[3], h[0], h[1]) if turn else h for h in holes]
    got = {}
    for is_dark, a0, a1, b0, b1, k in _cells(A, B, lane, seam, hs, first):
        V, F, uv = got.setdefault(dark if is_dark else mat, ([], [], []))
        n = len(V)
        q = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        if turn:
            q = [(b, a) for a, b in q][::-1]
        V += [(x + at[0], y + at[1], at[2]) for x, y in q]
        F.append([n, n + 1, n + 2, n + 3])
        off = (k * 7.31) % 5
        uv += [((x if turn else y) + off, (y if turn else x) + k * .37) for x, y in q]
    for m, (V, F, uv) in got.items():
        c.mesh(V, F, m, uv=uv, light='map', angle=FLAT)


def sheet(W, H, holes=(), mat='paint_white', at=(0, 0, 0)):
    boards(W, H, holes, None, mat=mat, at=at)


def deck(lanes, mats, dark, y, seam=.005, length=6.1, seed=3):
    """Planks fore and aft. lanes: (z0, z1, aft end at z0, aft end at z1, fore end at z0, fore end at z1), side by side.
    Seams of pitch run between the planks and across their butts."""
    rng = np.random.default_rng(seed)
    out = {m: ([], [], []) for m in (*mats, dark)}

    def face(m, P, u, v):
        V, F, uv = out[m]
        F.append(list(range(len(V), len(V) + len(P))))
        V.extend((x, y, z) for x, z in P)
        uv.extend((x + u, z + v) for x, z in P)
    prev = None
    for k, (z0, z1, a0, a1, f0, f1) in enumerate(lanes):
        z1 -= seam
        lo, hi = min(a0, a1), max(f0, f1)
        joints = []
        q = lo + length * ((k * 2 % 5) / 5 + .08) + rng.uniform(-.2, .2)
        while q < min(f0, f1) - .6:
            if q > max(a0, a1) + .6:
                joints.append(q)
            q += length
        ends = [(None, joints[0] if joints else None)]
        ends += [(joints[i], joints[i + 1] if i + 1 < len(joints) else None) for i in range(len(joints))]
        near, far = [], []
        for x0, x1 in ends:
            p0, p1 = (a0, a1) if x0 is None else (x0 + seam, x0 + seam)
            r0, r1 = (f0, f1) if x1 is None else (x1, x1)
            m = mats[0] if rng.random() < .62 else mats[1 % len(mats)]
            face(m, [(p0, z0), (p1, z1), (r1, z1), (r0, z0)], rng.uniform(0, 9), rng.uniform(0, 9))
            near += [p0, r0]
            far += [p1, r1]
            if x1 is not None:
                face(dark, [(x1, z0), (x1, z1), (x1 + seam, z1), (x1 + seam, z0)], 0, 0)
        if prev and abs(prev[1] + seam - z0) < 1e-6:
            xs, zs = prev
            a = [(x, zs) for x in xs]
            b = [(x, z0) for x in near]
            face(dark, a[:1] + b + a[1:][::-1], 0, 0)
        prev = (far, z1)
    for m, (V, F, uv) in out.items():
        if F:
            c.mesh(V, F, m, uv=uv, light='map', angle=FLAT)


def slab(P, d0, d1, mat, bevel=.004, back=False, light='auto', grain=None):
    """A plate cut to an outline of (x, y) points in the plane of the wall, from depth d0 out to d1."""
    P = np.asarray(P, float)
    if ((P[:, 0] * np.roll(P[:, 1], -1)) - (np.roll(P[:, 0], -1) * P[:, 1])).sum() < 0:
        P = P[::-1]
    n = len(P)
    Q = c._inset(P, bevel) if bevel else P
    V = [(x, y, d0) for x, y in P]
    if bevel:
        V += [(x, y, d1 - bevel) for x, y in P]
    V += [(x, y, d1) for x, y in Q]
    F = []
    for k in range(2 if bevel else 1):
        for i in range(n):
            j = (i + 1) % n
            F.append([k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i])
    F.append([len(V) - n + i for i in range(n)])
    if back:
        F.append(list(range(n))[::-1])
    c.mesh(V, F, mat, uv=c._metres(V, F, None if grain is None else np.asarray(grain, float)), light=light)


def bar(a, b, w, h, mat, up=(0, 1, 0), bevel=.004, step=.6, round_=False):
    """A stick from a to b, w wide and h deep along `up`, with its edges taken off. Lit at its corners, so it takes no map."""
    e = min(bevel, w * .45, h * .45)
    x, y = w / 2, h / 2
    if round_:
        P = [(x * math.cos(t), y * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
    else:
        P = [(-x + e, -y), (x - e, -y), (x, -y + e), (x, y - e), (x - e, y), (-x + e, y), (-x, y - e), (-x, -y + e)]
    c.sweep(P, [a, b], mat, up=up, step=step, light='fine')


def loop(x0, x1, y0, y1, r=0.0, n=5):
    """Corners of an opening, anticlockwise, rounded by r."""
    if not r:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    out = []
    for cx, cy, q in ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90)):
        out += [(cx + r * math.cos(math.radians(q + 90 * k / n)), cy + r * math.sin(math.radians(q + 90 * k / n))) for k in range(n + 1)]
    return out


def frame_run(profile, P, z, mat, step=.8):
    """A moulding round an opening. profile: (outwards, towards the viewer)."""
    c.sweep(profile, [(x, y, z) for x, y in P], mat, up=(0, 0, 1), closed=True, step=step, light='fine')


def corners(x0, x1, y0, y1, r, z, mat, depth=0.0, n=5):
    """Four small webs that round the corners of a square opening in sheet metal."""
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)):
        arc = [(cx + sx * (r - r * math.sin(t)), cy + sy * (r - r * math.cos(t))) for t in np.linspace(0, math.pi / 2, n + 1)]
        P = [(cx, cy)] + arc
        V = [(x, y, z) for x, y in P]
        F = list(range(len(P)))
        area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
        c.mesh(V, [F if area > 0 else F[::-1]], mat, light='fine')


def rivets(points, r=.009, mat='paint_white', n=6):
    """Snap heads on a plate: (x, y) in the plane of the wall, or (x, y, z). Low cones, which smooth shading rounds off."""
    V, F = [], []
    for p in points:
        x, y, z = (*p, 0)[:3]
        k = len(V)
        V += [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)] + [(x, y, z + r * .6)]
        F += [[k + i, k + (i + 1) % n, k + n] for i in range(n)]
    if F:
        c.mesh(V, F, mat, uv=c._metres(V, F), light='fine', angle=80)


def disc(r, z, mat, tile=None, seg=48, r0=0.0, turn=0.0, at=(0, 0), light='fine'):
    """A flat round face towards the viewer. tile: (x0, y0, x1, y1) in the picture, from its top left.
    light='map' for a large fixed one: shadows of hands and rims are too fine for light at the corners."""
    q = np.linspace(0, 2 * math.pi, seg + 1)[:-1]
    V = [(at[0] + r * math.cos(t), at[1] + r * math.sin(t), z) for t in q]
    P = [(math.cos(t - turn), math.sin(t - turn)) for t in q]
    if r0:
        V += [(at[0] + r0 * math.cos(t), at[1] + r0 * math.sin(t), z) for t in q]
        F = [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]
        P += [(math.cos(t - turn) * r0 / r, math.sin(t - turn) * r0 / r) for t in q]
    elif light == 'map':
        F = [list(range(seg))]
    else:
        # A few triangles more, so that vertex light can change across the face.
        V += [(at[0] + r * .5 * math.cos(t), at[1] + r * .5 * math.sin(t), z) for t in q] + [(at[0], at[1], z)]
        P += [(.5 * math.cos(t - turn), .5 * math.sin(t - turn)) for t in q] + [(0, 0)]
        F = [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)] + [[seg + i, seg + (i + 1) % seg, 2 * seg] for i in range(seg)]
    uv = None
    if tile:
        x0, y0, x1, y1 = tile
        T = [(x0 + (x1 - x0) * (.5 + .5 * a), 1 - (y0 + (y1 - y0) * (.5 - .5 * b))) for a, b in P]
        uv = [T[i] for f in F for i in f]
    c.mesh(V, F, mat, uv=uv, light=light)


def card(x0, x1, y0, y1, z, mat, tile, n=(1, 1)):
    """A flat picture. n: how many pieces across and up, for light at the corners."""
    V, F, uv = [], [], []
    a0, b0, a1, b1 = tile
    for j in range(n[1] + 1):
        for i in range(n[0] + 1):
            V.append((x0 + (x1 - x0) * i / n[0], y0 + (y1 - y0) * j / n[1], z))
    at = lambda i, j: j * (n[0] + 1) + i
    t = lambda i, j: (a0 + (a1 - a0) * i / n[0], 1 - (b1 + (b0 - b1) * j / n[1]))
    for j in range(n[1]):
        for i in range(n[0]):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            F.append([at(*k) for k in q])
            uv += [t(*k) for k in q]
    c.mesh(V, F, mat, uv=uv, light='fine')


def turned(points, n=4):
    """A smooth outline for lathe() through a few (radius, height) points, without the points a straight line can spare."""
    P = [tuple(p) for p in c.curve([(a, b) for a, b in points], n)]
    out = [P[0]]
    for q, r in zip(P[1:-1], P[2:]):
        a, b = np.subtract(q, out[-1]), np.subtract(r, q)
        bend = abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)))
        if bend > 9:
            out.append(q)
    return out + [P[-1]]


@contextlib.contextmanager
def lying(origin, axis, right=None):
    """A frame whose own y runs along `axis`, for turning something on its side."""
    a = np.asarray(axis, float)
    if right is None:
        right = np.cross(a, [0, 1, 0]) if abs(a[1]) < .9 else np.array([1.0, 0, 0])
    with c.frame(origin, right=right, up=axis):
        yield


# ------------------------------------------------------------------ joinery

def window(x0, x1, y0, y1, depth, wood='wood_teak', glass=True, casing=True, back=True, sash=.05, brass=True):
    """A sash window in a wall of the given depth: moulded casing, lining, sash with a lift and catches, glass."""
    P = loop(x0, x1, y0, y1)
    case = [(-.014, -.002), (.052, -.002), (.052, .010), (.044, .019), (.026, .019), (.018, .026), (-.006, .026), (-.014, .018)]
    if casing:
        frame_run(case, P, 0, wood)
    if back:                                              # the same on the far side of the wall
        with c.frame((x0 + x1, 0, -depth), right=(-1, 0, 0)):
            frame_run(case, P, 0, wood)
    frame_run([(-.014, -depth), (.002, -depth), (.002, 0), (-.014, 0)], P, 0, wood)
    m = -depth * .5
    s = sash
    frame_run([(-.014 - s, m - .017), (-.012, m - .017), (-.012, m + .017), (-.014 - s + .010, m + .017), (-.014 - s, m + .008)], P, 0, wood)
    frame_run([(-.030, m + .017), (-.012, m + .017), (-.012, m + .030), (-.030, m + .030)], P, 0, wood)            # the bead that holds it
    if glass:
        i = .012 + s
        c.quad((x0 + i, y0 + i, m), (x1 - i, y0 + i, m), (x1 - i, y1 - i, m), (x0 + i, y1 - i, m), 'glass_clear', light='fine')
    if brass:
        for q in (.28, .72):                              # lifts on the bottom rail
            x = x0 + (x1 - x0) * q
            with c.frame((x, y0 + .040, m + .017)):
                slab(loop(-.028, .028, -.011, .011, .008, 3), 0, .003, 'metal_brass', .001)
                c.tube(c.curve([(-.018, 0, .002), (-.016, -.004, .016), (0, -.006, .021), (.016, -.004, .016), (.018, 0, .002)], 2), .0036, 'metal_brass', seg=5)
        for x, k in ((x0 + .021, 1), (x1 - .021, -1)):    # turn-catches at the sides
            with c.frame((x, (y0 + y1) / 2, m + .030)):
                slab(loop(-.009, .009, -.024, .024, .006, 3), 0, .003, 'metal_brass', .001)
                bar((0, .002, .010), (k * .034, .012, .010), .009, .005, 'metal_brass', up=(0, 0, 1), bevel=.0015)
                with lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
                    c.lathe([(.006, .002), (.006, .013), (.003, .015), (0, .015)], 'metal_brass', seg=10)


def door(w, h, wood='wood_teak', port=True, knob=1, both=True, t=.042):
    """A panelled leaf, hinged at x = 0, lower left corner at the origin, its face at z = 0 and its back at z = -t.
    port: a round light in the upper part. knob: +1 for a handle on the free side. both: the back is seen too."""
    st, r = .11, .13
    sides = ((0, 1), (-t, -1)) if both else ((0, 1),)
    py = (h * .52, h - r) if port else (h * .50, h - r)
    for x0, x1, y0, y1 in ((0, st, 0, h), (w - st, w, 0, h), (st, w - st, 0, .20), (st, w - st, h * .52 - .13, h * .52), (st, w - st, h - r, h)):
        c.box((x0 - (.001 if x0 else 0), x1), (y0, y1), (-t, 0), wood, bevel=.003, grain='y' if y1 - y0 > .5 else 'x')
    for y0, y1 in ((.20, h * .52 - .13), py):
        P = loop(st, w - st, y0, y1)
        for z, k in sides:
            with (c.frame((0, 0, 0)) if k > 0 else c.frame((w, 0, -t), right=(-1, 0, 0))):
                frame_run([(-.022, -.012), (.001, -.012), (.001, .004), (-.006, .004), (-.012, -.002), (-.018, -.006), (-.022, -.008)], P, 0, wood)
        if port and y0 > h * .4:
            cx, cy, R = w / 2, (y0 + y1) / 2 + .02, min(.115, w / 2 - st - .035)
            q = np.linspace(0, 2 * math.pi, 33)[:-1]
            for z, k in ((-.012, 1), (-t + .012, -1)):     # panel with a round hole
                V = [(cx + R * math.cos(a), cy + R * math.sin(a), z) for a in q]
                E = []
                for a in q:
                    ca, sa = math.cos(a), math.sin(a)
                    s = min((w / 2 - st) / max(abs(ca), 1e-6), ((y1 - cy) if sa > 0 else (cy - y0)) / max(abs(sa), 1e-6))
                    E.append((cx + s * ca, cy + s * sa, z))
                V += E
                F = [[i, 32 + i, 32 + (i + 1) % 32, (i + 1) % 32] for i in range(32)]
                c.mesh(V, F if k > 0 else [f[::-1] for f in F], wood, light='fine')
            with lying((cx, cy, -t / 2), (0, 0, 1), right=(1, 0, 0)):
                c.lathe([(R - .012, -t / 2 - .004), (R + .020, -t / 2 - .004), (R + .022, -t / 2 + .010), (R - .001, -t / 2 + .011), (R - .001, t / 2 - .011), (R + .022, t / 2 - .010),
                         (R + .020, t / 2 + .001), (R + .008, t / 2 + .006), (R - .012, t / 2 + .003), (R - .016, 0), (R - .012, -t / 2 - .004)], 'metal_brass', seg=28)
            disc(R - .012, -t / 2, 'glass_clear', seg=32, at=(cx, cy))
        else:
            c.box((st - .01, w - st + .01), (y0 - .01, y1 + .01), (-t + .012, -.012), wood, bevel=0, grain='y')
            c.box((st + .035, w - st - .035), (y0 + .035, y1 - .035), (-t + .006, -.006), wood, bevel=.010, grain='y')
    x = w - st / 2 if knob > 0 else st / 2
    for z, k in sides:                                    # lock plate and knob
        with (c.frame((x, h * .49, 0)) if k > 0 else c.frame((x, h * .49, -t), right=(-1, 0, 0))):
            slab(loop(-.024, .024, -.085, .055, .012, 3), 0, .004, 'metal_brass', .0015)
            with lying((0, 0, 0), (0, 0, 1), right=(1, 0, 0)):
                c.lathe(turned([(.017, .004), (.017, .008), (.010, .014), (.009, .040), (.022, .046), (.030, .058), (.027, .070), (.013, .077), (0, .078)], 3), 'metal_brass', seg=20)
            disc(.004, .0045, 'paint_iron', seg=10, at=(0, -.055))
    for y in (.22, h / 2, h - .22):                       # butt hinges
        with lying((0, y - .045, .001), (0, 1, 0)):
            c.lathe([(0, 0), (.007, 0), (.007, .09), (.004, .096), (0, .098)], 'metal_brass', seg=10)


def ceiling_lamp(second=True, power=30):
    """A bulkhead lamp under a beam: iron spider, brass ring, glass bowl. The frame's -y hangs down, origin at the beam."""
    c.lathe([(0, -.012), (.060, -.012), (.062, -.004), (.062, 0)], 'paint_white', seg=24)
    c.lathe([(.105, -.050), (.118, -.052), (.124, -.044), (.120, -.032), (.108, -.028), (.060, -.010)], 'metal_brass', seg=24)
    c.lathe([(0, -.112), (.030, -.110), (.062, -.100), (.088, -.080), (.102, -.056), (.104, -.044)], 'glowb_lamp', seg=24)
    for k in range(3):
        a = math.radians(120 * k + 30)
        s, q = math.sin(a), math.cos(a)
        c.tube(c.curve([(.045 * s, -.006, .045 * q), (.128 * s, -.012, .128 * q), (.140 * s, -.042, .140 * q), (.118 * s, -.056, .118 * q)], 3), .0065, 'paint_iron', seg=6)
        with c.frame((.138 * s, -.050, .138 * q)):
            c.lathe([(0, -.014), (.009, -.012), (.011, 0), (.006, .010), (0, .012)], 'metal_brass', seg=8)
    c.lamp((0, -.075, 0), power, radius=.05, second=second)
