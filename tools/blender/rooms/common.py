"""Shared modelling kit for the walkable rooms (docs/ROOMS-CONTRACT.md).

Everything is in the ship frame: metres, +x bow, +y up from the keel, +z starboard. A room script looks like this:

    import sys; from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from rooms import common as c

    c.reset()
    oak = c.material('wood_oak', '#8a5a32', rough=.42)
    c.box((24, 24.1), (28.3, 31), (-3, 3), oak)                    # x, y and z ranges
    with c.frame((30, 29, 0), right=(0, 0, 1), up=(0, 1, 0)):      # local axes: +x right, +y up, +z towards the viewer
        c.lathe([(0, 0), (.1, 0), (.08, .2), (0, .22)], oak)       # radius, height along local +y
    with c.moving('clock_1_hour', (30, 30, 0), right=(0, 0, 1), up=(0, 1, 0)):
        c.box((-.005, .005), (0, .1), (0, .004), black)
    c.lamp((30, 31, 0), power=40)
    c.finish('staircase', data)                                    # unwrap, bake, export, compress, publish
    c.preview('staircase', {'hall': ((28, 30, 2), (34, 29, 0), 60)}, outdir)

Light on a surface is stored in one of two ways, chosen for each part (`light=`):
    'map'   its own area in the light map: walls, floors, panels, anything with long edges
    'fine'  at its vertices: balusters, ironwork, instruments, ornaments. Costs no texels
    'auto'  'fine' when no edge is longer than 0.45 m, otherwise 'map'. Moving parts are always 'fine'
"""
import contextlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/blender'))
import hull_lines as hl                                                                 # noqa: E402

DECK = {'C': hl.C_DECK, 'B': hl.B_DECK, 'A': 25.32, 'boat': 28.22}
LONG = .45                                    # an edge longer than this needs the light map
SMOOTH = 48                                   # degrees: sharper folds than this stay sharp
CLEAR = ('glass_', 'glow_', 'glowb_')         # let light through, cast no shadow


def deck(name, x):
    """Height of a deck at x, with its sheer."""
    return float(DECK[name] + hl.sheer(x))


# ------------------------------------------------------------------ state

class _Material:
    def __init__(self, name, color, rough, metal, image, emit, strength):
        self.name, self.color, self.rough, self.metal = name, color, rough, metal
        self.image, self.emit, self.strength = image, emit, strength


def reset():
    global MATS, PARTS, LAMPS, _nodes, _node, _stack
    MATS, PARTS, LAMPS = {}, [], []
    _nodes, _node, _stack = {'static': np.eye(4)}, 'static', [np.eye(4)]


def linear(h):
    """'#rrggbb' to linear light."""
    v = [int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    return tuple(a / 12.92 if a <= .04045 else ((a + .055) / 1.055) ** 2.4 for a in v)


def material(name, color, rough=.5, metal=0.0, image=None, emit=None, strength=1.0):
    """name: '<kind>_<name>' as in the contract. color, emit: '#rrggbb'. image: a file of ours, for dial_ materials.
    strength: how bright a glow_ material looks. Returns the name, which the solids take."""
    MATS[name] = _Material(name, linear(color), rough, metal, str(image) if image else None, linear(emit) if emit else None, strength)
    return name


# ------------------------------------------------------------------ frames

def _axes(origin, right, up):
    """Local axes +x right, +y up, +z towards the viewer. Right-handed, made square."""
    r, u = np.asarray(right, float), np.asarray(up, float)
    r = r / np.linalg.norm(r)
    f = np.cross(r, u)
    f /= np.linalg.norm(f)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, np.cross(f, r), f, origin
    return m


@contextlib.contextmanager
def frame(origin, right=(1, 0, 0), up=(0, 1, 0), scale=1.0):
    """Work in local axes. Frames nest. scale: a number or (sx, sy, sz); a negative one mirrors."""
    s = np.diag([*np.broadcast_to(scale, 3), 1.0])
    _stack.append(_stack[-1] @ _axes(origin, right, up) @ s)
    try:
        yield
    finally:
        _stack.pop()


@contextlib.contextmanager
def moving(node, origin, right=(1, 0, 0), up=(0, 1, 0)):
    """Everything made inside becomes its own node, pivoting at `origin` about the local axes."""
    global _node
    m = _stack[-1] @ _axes(origin, right, up)
    _nodes[node] = m
    was, _node = _node, node
    _stack.append(np.eye(4))
    try:
        yield
    finally:
        _stack.pop()
        _node = was


def record(build):
    """Runs build() and returns what it made as a part to stamp, without adding it to the room."""
    at = len(PARTS)
    _stack.append(np.eye(4))
    try:
        build()
    finally:
        _stack.pop()
    out = PARTS[at:]
    del PARTS[at:]
    return out


def stamp(part, origin=(0, 0, 0), right=(1, 0, 0), up=(0, 1, 0), scale=1.0):
    """Adds a copy of a recorded part."""
    with frame(origin, right, up, scale):
        for mat, V, F, uv, light, _, angle in part:
            mesh(V, F, mat, uv=uv, light=light, angle=angle)


# ------------------------------------------------------------------ solids

def mesh(V, F, mat, uv=None, light='auto', angle=SMOOTH):
    """V: vertices, shared between faces for smooth shading. F: lists of indices, any size, anticlockwise from outside.
    uv: one (u, v) per face corner, in face order; None lays metres along the longest side."""
    V = np.asarray(V, float).reshape(-1, 3)
    m = _stack[-1]
    W = V @ m[:3, :3].T + m[:3, 3]
    F = [list(f) for f in F]
    if np.linalg.det(m[:3, :3]) < 0:
        F = [f[::-1] for f in F]
        if uv is not None:
            uv, at, out = np.asarray(uv, float), 0, []
            for f in F:
                out.append(uv[at:at + len(f)][::-1])
                at += len(f)
            uv = np.concatenate(out)
    if mat not in MATS:
        raise KeyError(f'material {mat} is not defined')
    PARTS.append((mat, W, F, None if uv is None else np.asarray(uv, float), light, _node, angle))


def box(x, y, z, mat, bevel=.004, drop='', light='auto', grain=None):
    """Ranges on each axis. bevel: width of the chamfer that catches light, 0 for none.
    drop: faces to leave out, such as 'y-' or 'x+ y-'. grain: axis of the grain, 'x', 'y' or 'z' (default: longest)."""
    lo, hi = np.array([min(q) for q in (x, y, z)], float), np.array([max(q) for q in (x, y, z)], float)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    b = min(bevel, h.min() * .8)
    drop = set(drop.split())
    name = lambda a, s: 'xyz'[a] + ('+' if s > 0 else '-')
    V, F, idx = [], [], {}
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3
        for s in (1, -1):
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3)
                p[a] = s * h[a]
                # a dropped neighbour takes its chamfer with it
                p[u] = su * (h[u] - (0 if name(u, su) in drop else b))
                p[v] = sv * (h[v] - (0 if name(v, sv) in drop else b))
                idx[a, s, su, sv] = len(V)
                V.append(p + c)
            if name(a, s) not in drop:
                q = [idx[a, s, *k] for k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                F.append(q if s > 0 else q[::-1])
    if b > 0:
        for a in range(3):
            u, v = (a + 1) % 3, (a + 2) % 3
            for su in (1, -1):
                for sv in (1, -1):
                    if name(u, su) in drop or name(v, sv) in drop:
                        continue
                    # edge along a, between face u and face v
                    q = [idx[u, su, sv, -1], idx[u, su, sv, 1], idx[v, sv, 1, su], idx[v, sv, -1, su]]
                    F.append(q if su * sv < 0 else q[::-1])
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    if {name(0, sx), name(1, sy), name(2, sz)} & drop:
                        continue
                    t = [idx[0, sx, sy, sz], idx[1, sy, sz, sx], idx[2, sz, sx, sy]]
                    F.append(t if sx * sy * sz > 0 else t[::-1])
    V = np.array(V)
    used = sorted({i for f in F for i in f})
    to = {k: n for n, k in enumerate(used)}
    F = [[to[i] for i in f] for f in F]
    g = 'xyz'.index(grain) if grain else int(np.argmax(h))
    mesh(V[used], F, mat, uv=_metres(V[used], F, np.eye(3)[g]), light=light)


def _metres(V, F, grain=None):
    """u along the grain, v across it, face by face."""
    V = np.asarray(V, float)
    if grain is None:
        grain = np.eye(3)[int(np.argmax(np.ptp(V, axis=0)))]
    out = []
    for f in F:
        P = V[f]
        n = np.zeros(3)
        for i in range(len(f)):
            n += np.cross(P[i], P[(i + 1) % len(f)])
        n /= np.linalg.norm(n) + 1e-12
        u = grain - n * (grain @ n)
        if np.linalg.norm(u) < .3:
            u = np.eye(3)[int(np.argmin(np.abs(n)))]
            u = u - n * (u @ n)
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        out.append(np.column_stack([P @ u, P @ w]))
    return np.concatenate(out)


def quad(a, b, c_, d, mat, uv=None, light='auto'):
    """One flat face, anticlockwise from the side that is seen. uv='image' spreads a picture over it: a is bottom left."""
    if isinstance(uv, str):
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    mesh([a, b, c_, d], [[0, 1, 2, 3]], mat, uv=uv, light=light)


def _inset(P, d):
    """Moves an outline inwards by d, corners mitred. Anticlockwise outlines shrink."""
    P = np.asarray(P, float)
    a, b = np.roll(P, 1, 0), np.roll(P, -1, 0)
    e0, e1 = P - a, b - P
    e0 /= np.linalg.norm(e0, axis=1, keepdims=True)
    e1 /= np.linalg.norm(e1, axis=1, keepdims=True)
    n0, n1 = np.column_stack([-e0[:, 1], e0[:, 0]]), np.column_stack([-e1[:, 1], e1[:, 0]])
    m = n0 + n1
    m /= np.maximum(np.einsum('ij,ij->i', m, n0), .2)[:, None]
    return P + m * d


def prism(outline, y0, y1, mat, bevel=.004, bottom=False, top=True, light='auto', grain=None):
    """Upright solid over an outline of (x, z) points. y0, y1: numbers, or functions of x (for the sheer)."""
    P = np.asarray(outline, float)
    if ((P[:, 0] * np.roll(P[:, 1], -1)) - (np.roll(P[:, 0], -1) * P[:, 1])).sum() < 0:
        P = P[::-1]
    f = lambda y: y if callable(y) else (lambda x: float(y))
    n = len(P)
    Q = _inset(P, bevel) if bevel and top else P
    ring = lambda R, y, d=0: [(x, f(y)(x) + d, z) for x, z in R]
    V = ring(P, y0) + (ring(P, y1, -bevel) + ring(Q, y1) if bevel and top else ring(P, y1))
    F = []
    for k in range(2 if bevel and top else 1):
        for i in range(n):
            j = (i + 1) % n
            F.append([k * n + j, k * n + i, (k + 1) * n + i, (k + 1) * n + j])
    if top:
        F.append([len(V) - n + i for i in range(n)][::-1])
    if bottom:
        F.append(list(range(n)))
    mesh(V, F, mat, uv=_metres(V, F, None if grain is None else np.asarray(grain, float)), light=light)


def lathe(profile, mat, seg=32, arc=360, light='auto', angle=SMOOTH):
    """Turns a profile of (radius, height) points about local +y. Radius 0 closes an end. Give it from the bottom up."""
    P = [(float(r), float(h)) for r, h in profile]
    full = arc >= 360
    cols = seg if full else seg + 1
    V, rows = [], []
    for r, h in P:
        if r < 1e-6:
            rows.append([len(V)] * cols)
            V.append((0, h, 0))
        else:
            rows.append(list(range(len(V), len(V) + cols)))
            for k in range(cols):
                q = math.radians(arc) * k / seg
                V.append((r * math.sin(q), h, r * math.cos(q)))
    F, uv = [], []
    run = np.concatenate([[0], np.cumsum([math.dist(P[i], P[i + 1]) for i in range(len(P) - 1)])])
    big = max(r for r, _ in P)
    for i in range(len(P) - 1):
        for k in range(seg):
            j = (k + 1) % cols
            f = [rows[i][k], rows[i][j], rows[i + 1][j], rows[i + 1][k]]
            t = [(run[i], k), (run[i], k + 1), (run[i + 1], k + 1), (run[i + 1], k)]
            keep = [q for q in range(4) if f[q] not in f[:q]]
            if len(keep) < 3:
                continue
            F.append([f[q] for q in keep])
            uv += [(t[q][0], t[q][1] * 2 * math.pi * big / seg) for q in keep]
    mesh(V, F, mat, uv=uv, light=light, angle=angle)


def _smooth(P, n, closed):
    """Catmull-Rom through the points, n steps a span."""
    P = np.asarray(P, float)
    m = len(P)
    get = (lambda i: P[i % m]) if closed else (lambda i: P[min(max(i, 0), m - 1)])
    out = []
    for i in range(m if closed else m - 1):
        a, b, c_, d = get(i - 1), get(i), get(i + 1), get(i + 2)
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c_ - a) * t + (2 * a - 5 * b + 4 * c_ - d) * t * t + (3 * b - a - 3 * c_ + d) * t ** 3))
    if not closed:
        out.append(P[-1])
    return np.array(out)


def curve(points, n=8, closed=False):
    """A smooth path through a few points, for tube() and sweep()."""
    return _smooth(points, n, closed)


def tube(points, r, mat, seg=10, closed=False, caps=True, flat=1.0, light='auto'):
    """Round bar along a path. r: one radius, or one a point. flat < 1 squashes it into an oval."""
    P = np.asarray(points, float)
    R = np.broadcast_to(np.asarray(r, float), len(P))
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    u = np.cross(T[0], [0, 1, 0] if abs(T[0][1]) < .9 else [1, 0, 0])
    V = []
    for i in range(len(P)):
        u = u - T[i] * (u @ T[i])
        u /= np.linalg.norm(u) + 1e-12
        w = np.cross(T[i], u)
        for k in range(seg):
            q = 2 * math.pi * k / seg
            V.append(P[i] + R[i] * (math.cos(q) * u + math.sin(q) * w * flat))
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    F, uv, m = [], [], len(P)
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        a0, a1 = run[i], run[i + 1] if i + 1 < m else run[-1] + float(np.linalg.norm(P[0] - P[-1]))
        for k in range(seg):
            q = (k + 1) % seg
            F.append([i * seg + k, i * seg + q, j * seg + q, j * seg + k])
            s = 2 * math.pi * float(R[i]) / seg
            uv += [(a0, k * s), (a0, (k + 1) * s), (a1, (k + 1) * s), (a1, k * s)]
    if caps and not closed:
        F += [list(range(seg))[::-1], [(m - 1) * seg + k for k in range(seg)]]
        uv += [(0, 0)] * (2 * seg)
    mesh(V, F, mat, uv=uv, light=light)


def sweep(profile, path, mat, up=(0, 1, 0), closed=False, shut=True, caps=True, step=None, light='auto'):
    """Runs a moulding along a path, corners mitred. profile: (a, b) points, a to the right of travel, b along `up`,
    anticlockwise as seen looking back along the path. shut: the profile is a closed outline.
    step: cut straight runs into pieces no longer than this."""
    P = np.asarray(path, float)
    if step:
        out = [P[0]]
        for a, b in zip(P, np.vstack([P[1:], P[:1]]) if closed else P[1:]):
            n = max(1, math.ceil(np.linalg.norm(b - a) / step))
            out += [a + (b - a) * k / n for k in range(1, n + 1)]
        P = np.array(out[:-1] if closed else out)
    C, up = np.asarray(profile, float), np.asarray(up, float)
    m, n = len(P), len(C)
    unit = lambda v: v / (np.linalg.norm(v) + 1e-12)
    V = []
    for i in range(m):
        a = P[i] - P[i - 1] if i or closed else P[1] - P[0]
        b = P[(i + 1) % m] - P[i] if i < m - 1 or closed else a
        a, b = unit(a), unit(b)
        r0, r1 = unit(np.cross(a, up)), unit(np.cross(b, up))
        r = unit(r0 + r1)
        r /= max(float(r @ r0), .3)
        u = unit(np.cross(unit(r), unit(a + b)))
        # keep the moulding upright on a slope
        u = u / max(float(u @ up), .3) if abs(unit(a + b) @ up) > .02 else up
        V += [P[i] + r * q[0] + u * q[1] for q in C]
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    wide = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([C, C[:1]]), axis=0), axis=1))])
    F, uv = [], []
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        a0, a1 = run[i], run[i + 1] if i + 1 < m else run[-1] + float(np.linalg.norm(P[0] - P[-1]))
        for k in range(n if shut else n - 1):
            q = (k + 1) % n
            F.append([i * n + q, i * n + k, j * n + k, j * n + q])
            uv += [(a0, wide[k + 1]), (a0, wide[k]), (a1, wide[k]), (a1, wide[k + 1])]
    if caps and shut and not closed:
        F += [list(range(n)), [(m - 1) * n + k for k in range(n)][::-1]]
        uv += [tuple(q) for q in C] * 2
    mesh(V, F, mat, uv=uv, light=light, angle=34)


def text(string, size, mat, at=(0, 0, 0), align='CENTER', depth=.0004, font=None, light='fine'):
    """Lettering in the local x-y plane, facing +z, raised by `depth`. font: a path to a font file of the project."""
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y = string, size, align, 'CENTER'
    cu.resolution_u = 3
    if font:
        cu.font = bpy.data.fonts.load(str(font), check_existing=True)
    ob = bpy.data.objects.new('t', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = [(v.co.x + at[0], v.co.y + at[1], v.co.z + at[2] + depth) for v in me.vertices]
    F = [list(p.vertices) for p in me.polygons]
    flip = len(me.polygons) and me.polygons[0].normal.z < 0
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    if F:
        mesh(V, [f[::-1] for f in F] if flip else F, mat, light=light)


def lamp(at, power, color='#ffc27a', radius=.05, second=False, show=True, spot=None):
    """An electric light for the bake, in watts of Blender point light. show: list it for the glow in the app.
    spot: (direction, full angle in degrees, softness 0-1). A glow_ mesh round it lets the light through."""
    m = _stack[-1]
    p = m[:3, :3] @ np.asarray(at, float) + m[:3, 3]
    d = None if spot is None else (m[:3, :3] @ np.asarray(spot[0], float), spot[1], spot[2])
    LAMPS.append({'at': p, 'power': power, 'color': linear(color), 'radius': radius, 'second': second, 'show': show, 'spot': d})


# ------------------------------------------------------------------ to Blender

BL = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)          # ship frame to Blender's


def _object(name, parts, mats, world):
    """One Blender object from parts, with corner normals weighted by face size."""
    V, loops, sizes, uv, mi, sharp = [], [], [], [], [], []
    at = 0
    for mat, P, F, T, _, _, angle in parts:
        V.append(P @ world[:3, :3].T + world[:3, 3])
        if T is None:
            T = _metres(P, F)
        uv.append(T)
        for f in F:
            loops.extend(i + at for i in f)
            sizes.append(len(f))
        mi += [mats.index(mat)] * len(F)
        sharp += [angle] * len(F)
        at += len(P)
    V = np.concatenate(V) @ BL.T
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', np.array(loops, np.int32))
    me.polygons.add(len(sizes))
    st = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    me.polygons.foreach_set('loop_start', st)
    me.polygons.foreach_set('loop_total', np.array(sizes, np.int32))
    me.polygons.foreach_set('material_index', np.array(mi, np.int32))
    layer = me.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv', np.concatenate(uv).astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    # sharp edges, with each part's own limit
    limit = np.zeros(len(me.polygons))
    limit[:len(sharp)] = sharp[:len(me.polygons)]
    for a in sorted(set(sharp)):
        if a == max(set(sharp)):
            me.set_sharp_from_angle(angle=math.radians(a))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    w = ob.modifiers.new('w', 'WEIGHTED_NORMAL')
    w.keep_sharp, w.weight, w.mode = True, 90, 'FACE_AREA'
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier='w')
    return ob


def _blender_materials():
    for m in MATS.values():
        b = bpy.data.materials.new(m.name)
        b.use_nodes = True
        p = b.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*m.color, 1)
        p.inputs['Roughness'].default_value = m.rough
        p.inputs['Metallic'].default_value = m.metal
        if m.emit:
            p.inputs['Emission Color'].default_value = (*m.emit, 1)
            p.inputs['Emission Strength'].default_value = m.strength
        if m.name.startswith('glass_'):
            p.inputs['Alpha'].default_value = .12
        if m.image:
            t = b.node_tree.nodes.new('ShaderNodeTexImage')
            t.image = bpy.data.images.load(m.image, check_existing=True)
            t.name = 'picture'
            b.node_tree.links.new(t.outputs[0], p.inputs['Base Color'])


def _is_long(P, F):
    for f in F:
        q = P[f]
        if (np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > LONG).any():
            return True
    return False


def _assemble():
    """Builds Blender objects: {(node, 'map' or 'fine', clear): object}."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _blender_materials()
    groups = {}
    for p in PARTS:
        mat, P, F, _, light, node, _ = p
        how = 'fine' if node != 'static' or mat.startswith(CLEAR) else light
        if how == 'auto':
            how = 'map' if _is_long(P, F) else 'fine'
        groups.setdefault((node, how, mat.startswith(CLEAR)), []).append(p)
    out = {}
    for (node, how, clear), parts in groups.items():
        mats = sorted({p[0] for p in parts})
        ob = _object(f'{node}|{how}|{int(clear)}', parts, mats, _nodes[node])
        if clear:
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        out[node, how, clear] = ob
    return out


# ------------------------------------------------------------------ light

def _gpu():
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    return 'GPU' if any(d.use for d in p.devices) else 'CPU'


def _unwrap(ob, size, margin):
    """A second set of coordinates with every face in its own place."""
    me = ob.data
    lm = me.uv_layers.new(name='light')
    me.uv_layers.active = lm
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin / size, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers['light'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    # texels to the metre, for the report
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', vi)
    a, b = np.arange(len(vi) - 1), np.arange(1, len(vi))
    d3, d2 = np.linalg.norm(co[vi[a]] - co[vi[b]], axis=1), np.linalg.norm(uv[a] - uv[b], axis=1)
    ok = (d3 > .2) & (d2 > 0)
    return float(np.median(d2[ok] / d3[ok]) * size) if ok.any() else 0.0


def _corners(ob):
    """Unique (position, normal) pairs of an object in Blender's frame, and which of them each corner uses."""
    me = ob.data
    n = len(me.loops)
    vi, no, co = np.empty(n, np.int32), np.empty(n * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
    me.loops.foreach_get('vertex_index', vi)
    me.corner_normals.foreach_get('vector', no)
    me.vertices.foreach_get('co', co)
    no, co = no.reshape(-1, 3), co.reshape(-1, 3)
    key = np.column_stack([vi, np.round(no * 20).astype(np.int32)])
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return co[vi[first]], no[first], inv.reshape(-1)


def _probe(P, N, clear):
    """One small triangle for each point, held just off the surface and facing its normal."""
    a = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    u = np.cross(a, N)
    u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
    v = np.cross(N, u)
    c_, e = P + N * clear, .0012
    T = np.stack([c_ + u * e, c_ - u * e * .5 + v * e * .87, c_ - u * e * .5 - v * e * .87], 1).reshape(-1, 3)
    me = bpy.data.meshes.new('probe')
    me.vertices.add(len(T))
    me.vertices.foreach_set('co', T.astype(np.float32).ravel())
    me.loops.add(len(T))
    me.loops.foreach_set('vertex_index', np.arange(len(T), dtype=np.int32))
    me.polygons.add(len(P))
    me.polygons.foreach_set('loop_start', np.arange(0, len(T), 3, dtype=np.int32))
    me.polygons.foreach_set('loop_total', np.full(len(P), 3, dtype=np.int32))
    me.update(calc_edges=True)
    m = bpy.data.materials.new('probe')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
    me.materials.append(m)
    ob = bpy.data.objects.new('probe', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
    at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    me.color_attributes.active_color = at
    return ob


def _bake(objs, size, samples, second_on):
    """Returns maps {name: size x size x 3} and vertex light {name: n x 3} for main, second, open and sky."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = _gpu()
    sc.cycles.use_adaptive_sampling = sc.cycles.use_denoising = False
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 7, 6
    sc.cycles.glossy_bounces = sc.cycles.transmission_bounces = 0
    sc.cycles.sample_clamp_indirect = 6
    for m in MATS.values():
        b = bpy.data.materials[m.name].node_tree.nodes['Principled BSDF']
        b.inputs['Metallic'].default_value = 0
        b.inputs['Roughness'].default_value = 1
        b.inputs['Specular IOR Level'].default_value = 0
        b.inputs['Emission Strength'].default_value = 0
    lights = {False: [], True: []}
    for k, l in enumerate(LAMPS):
        d = bpy.data.lights.new(f'lamp{k}', 'SPOT' if l['spot'] else 'POINT')
        d.energy, d.color, d.shadow_soft_size = l['power'], l['color'], l['radius']
        o = bpy.data.objects.new(d.name, d)
        o.location = BL @ l['at']
        if l['spot']:
            v, ang, soft = l['spot']
            d.spot_size, d.spot_blend = math.radians(ang), soft
            o.rotation_euler = Vector(BL @ v).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)
        lights[l['second']].append(o)
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 0
    # only the upper half of the sky shines
    geo, xyz, st = (nt.nodes.new(t) for t in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeMath'))
    st.operation, st.inputs[1].default_value = 'LESS_THAN', 0
    nt.links.new(geo.outputs['Incoming'], xyz.inputs[0])
    nt.links.new(xyz.outputs[2], st.inputs[0])

    big = [o for (_, how, _), o in objs.items() if how == 'map']
    img = bpy.data.images.new('bake', size, size, float_buffer=True, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    for m in MATS.values():
        t = bpy.data.materials[m.name].node_tree
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = img
        t.nodes.active = n
    fine = {k: o for k, o in objs.items() if k[1] == 'fine'}
    points = {k: _corners(o) for k, o in fine.items()}
    probe = None
    if points:
        probe = _probe(np.concatenate([p[0] for p in points.values()]), np.concatenate([p[1] for p in points.values()]), .006)
    bk = sc.render.bake
    bk.margin, bk.margin_type, bk.use_clear = 8, 'EXTEND', True

    def run(kind):
        maps, verts = np.zeros((size, size, 3), np.float32), np.zeros((0, 3), np.float32)
        opts = {'type': kind}
        if kind == 'DIFFUSE':
            opts['pass_filter'] = {'DIRECT', 'INDIRECT'}
        if big:
            bpy.ops.object.select_all(action='DESELECT')
            for o in big:
                o.select_set(True)
                o.data.uv_layers.active = o.data.uv_layers['light']
                o.data.uv_layers['light'].active_render = False
            bpy.context.view_layer.objects.active = big[0]
            bpy.ops.object.bake(**opts, target='IMAGE_TEXTURES', use_clear=True, margin=8)
            v = np.empty(size * size * 4, np.float32)
            img.pixels.foreach_get(v)
            maps = v.reshape(size, size, 4)[..., :3].copy()
        if probe:
            bpy.ops.object.select_all(action='DESELECT')
            probe.select_set(True)
            bpy.context.view_layer.objects.active = probe
            bpy.ops.object.bake(**opts, target='VERTEX_COLORS')
            v = np.empty(len(probe.data.loops) * 4, np.float32)
            probe.data.color_attributes['Col'].data.foreach_get('color', v)
            verts = v.reshape(-1, 3, 4)[..., :3].mean(1)
        return maps, verts

    def only(which):
        for k, ls in lights.items():
            for o in ls:
                o.hide_render = k is not which
    out, t0 = {}, time.time()
    sc.cycles.samples = samples
    only(False)
    out['main'] = run('DIFFUSE') if lights[False] else run_zero(size, probe)
    print(f'[room] main light {time.time() - t0:.0f} s', flush=True)
    only(True)
    out['second'] = run('DIFFUSE') if lights[True] and second_on else run_zero(size, probe)
    only(None)
    sc.cycles.samples = max(32, samples // 2)
    w.light_settings.distance = 1.6
    out['open'] = run('AO')
    nt.links.new(st.outputs[0], bg.inputs[1])
    sc.cycles.diffuse_bounces = 2
    out['sky'] = run('DIFFUSE')
    print(f'[room] all light {time.time() - t0:.0f} s', flush=True)
    return out, points


def run_zero(size, probe):
    n = len(probe.data.polygons) if probe else 0
    return np.zeros((size, size, 3), np.float32), np.zeros((n, 3), np.float32)


def _denoise(rgb):
    """Intel Open Image Denoise through the compositor."""
    n = rgb.shape[0]
    tmp = Path(bpy.app.tempdir)
    im = bpy.data.images.new('dn_in', n, n, float_buffer=True, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([rgb, np.ones((n, n), np.float32)]).astype(np.float32).ravel())
    im.update()
    src, dst = tmp / f'dn_{time.time_ns()}.exr', tmp / f'dn_{time.time_ns()}_out.exr'
    im.filepath_raw, im.file_format = str(src), 'OPEN_EXR'
    im.save()
    sc = bpy.data.scenes.new('dn')
    sc.render.resolution_x = sc.render.resolution_y = n
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Raw'
    ng = bpy.data.node_groups.new('dn', 'CompositorNodeTree')
    sc.compositing_node_group = ng
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    i, d, o = ng.nodes.new('CompositorNodeImage'), ng.nodes.new('CompositorNodeDenoise'), ng.nodes.new('NodeGroupOutput')
    i.image = bpy.data.images.load(str(src))
    i.image.colorspace_settings.name = 'Non-Color'
    ng.links.new(i.outputs[0], d.inputs[0])
    ng.links.new(d.outputs[0], o.inputs[0])
    sc.render.use_compositing = True
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.image_settings.file_format, sc.render.image_settings.color_depth = 'OPEN_EXR', '32'
    sc.render.filepath = str(dst)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(str(dst))
    r.colorspace_settings.name = 'Non-Color'
    v = np.empty(n * n * 4, np.float32)
    r.pixels.foreach_get(v)
    bpy.data.scenes.remove(sc)
    src.unlink(missing_ok=True)
    dst.unlink(missing_ok=True)
    return v.reshape(n, n, 4)[..., :3]


def _webp(path, rgb):
    """Writes <path>.webp without loss, and <path>-half.webp for phones."""
    n = rgb.shape[0]
    im = bpy.data.images.new('out', n, n, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([rgb, np.ones((n, n))]).astype(np.float32).ravel())
    im.update()
    bpy.context.scene.view_settings.view_transform = 'Raw'
    png = path.with_suffix('.png')
    im.filepath_raw, im.file_format = str(png), 'PNG'
    im.save()
    subprocess.run(['node', 'tools/encode-light.mjs', str(png), str(path), str(path.with_name(path.stem + '-half.webp'))], cwd=ROOT, check=True, capture_output=True)
    png.unlink()


# ------------------------------------------------------------------ export

def _primitives(ob, light):
    """Yields (material, attributes, indices) in the ship frame. light: ('map',) or ('fine', inverse, main, extra)."""
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    tri, tm = np.empty(n * 3, np.int32), np.empty(n, np.int32)
    me.loop_triangles.foreach_get('loops', tri)
    me.loop_triangles.foreach_get('material_index', tm)
    L = len(me.loops)
    vi, no, co = np.empty(L, np.int32), np.empty(L * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
    me.loops.foreach_get('vertex_index', vi)
    me.corner_normals.foreach_get('vector', no)
    me.vertices.foreach_get('co', co)
    P, N = co.reshape(-1, 3)[vi] @ BL, no.reshape(-1, 3) @ BL
    uv = np.empty(L * 2, np.float32)
    me.uv_layers['UVMap'].data.foreach_get('uv', uv)
    cols = {'POSITION': P, 'NORMAL': N, 'TEXCOORD_0': uv.reshape(-1, 2)}
    if light[0] == 'map':
        lm = np.empty(L * 2, np.float32)
        me.uv_layers['light'].data.foreach_get('uv', lm)
        cols['TEXCOORD_1'] = lm.reshape(-1, 2) * [1, -1] + [0, 1]      # glTF counts v from the top of the picture
    else:
        cols['COLOR_0'], cols['COLOR_1'] = light[2][light[1]], light[3][light[1]]
    for k, mat in enumerate(me.materials):
        c3 = tri.reshape(-1, 3)[tm == k].reshape(-1)
        if not len(c3):
            continue
        A = {q: v[c3] for q, v in cols.items()}
        if MATS[mat.name].image:
            A['TEXCOORD_0'] = A['TEXCOORD_0'] * [1, -1] + [0, 1]
        key = np.column_stack([np.round(A['POSITION'] * 2e4), np.round(A['NORMAL'] * 200),
                               *[np.round(A[q] * (3e4 if q == 'TEXCOORD_1' else 4e3 if q == 'TEXCOORD_0' else 1)) for q in A if q[0] in 'TC']]).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        yield mat.name, {q: v[first] for q, v in A.items()}, inv.reshape(-1).astype('<u4')


def _write_glb(path, nodes):
    import struct
    blob, views, acc = bytearray(), [], []

    def add(a, kind, ctype, target=34962, **kw):
        while len(blob) % 4:
            blob.append(0)
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, **({'target': target} if target else {})})
        if kind:
            acc.append({'bufferView': len(views) - 1, 'componentType': ctype, 'count': len(a), 'type': kind, **kw})
        blob.extend(a.tobytes())
        return len(acc) - 1 if kind else len(views) - 1
    names = sorted({p[0] for prims, _ in nodes.values() for p in prims})
    images, textures, mats, strong = [], [], [], False
    for n in names:
        m = MATS[n]
        pbr = {'baseColorFactor': [*([1, 1, 1] if m.image else m.color), 1], 'metallicFactor': m.metal, 'roughnessFactor': m.rough}
        if m.image:
            images.append({'bufferView': add(np.frombuffer(Path(m.image).read_bytes(), np.uint8), None, 0, None), 'mimeType': 'image/png', 'name': n})
            textures.append({'source': len(images) - 1, 'sampler': 0})
            pbr['baseColorTexture'] = {'index': len(textures) - 1}
        d = {'name': n, 'pbrMetallicRoughness': pbr}
        if m.emit:
            d['emissiveFactor'] = list(m.emit)
            d['extensions'] = {'KHR_materials_emissive_strength': {'emissiveStrength': m.strength}}
            strong = True
        mats.append(d)
    meshes, out, roots, tris, prims_n = [], [], [], 0, 0
    for name, (prims, matrix) in nodes.items():
        pr = []
        for mat, A, I in prims:
            at = {}
            for q, v in A.items():
                if q[0] == 'C':
                    at[q] = add(np.clip(np.round(v), 0, 255).astype('u1'), 'VEC4', 5121, normalized=True)
                else:
                    v = v.astype('<f4')
                    kw = {'min': v.min(0).tolist(), 'max': v.max(0).tolist()} if q == 'POSITION' else {}
                    at[q] = add(v, f'VEC{v.shape[1]}', 5126, **kw)
            pr.append({'attributes': at, 'indices': add(I, 'SCALAR', 5125, 34963), 'material': names.index(mat)})
            tris += len(I) // 3
        prims_n += len(pr)
        meshes.append({'name': name, 'primitives': pr})
        node = {'name': name, 'mesh': len(meshes) - 1}
        if not np.allclose(matrix, np.eye(4)):
            t, r, s = Matrix(matrix.tolist()).decompose()
            node.update(translation=list(t), rotation=[r.x, r.y, r.z, r.w], scale=list(s))
        out.append(node)
        roots.append(len(out) - 1)
        if name != 'static':
            # With a child of its own, a node keeps its pivot when the compressor moves the mesh's origin.
            out.append({'name': f'{name}_pivot'})
            node['children'] = [len(out) - 1]
    while len(blob) % 4:
        blob.append(0)
    doc = {'asset': {'version': '2.0', 'generator': 'titanic-0220 rooms'}, 'scene': 0, 'scenes': [{'nodes': roots}],
           'nodes': out, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}], 'materials': mats}
    if images:
        doc.update(images=images, textures=textures, samplers=[{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}])
    if strong:
        doc['extensionsUsed'] = ['KHR_materials_emissive_strength']
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)))
        f.write(struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + bytes(blob))
    return tris, prims_n


def finish(room, data, size=2048, samples=256, work=None, publish=True, margin=3):
    """Bakes the light and writes <room>.glb, -light.webp, -mask.webp and .json.

    data: the contract's JSON without `light` and `lamps`, which are filled in here (lamps with show=True).
    size, samples: use 512 and 32 while trying things out. work: folder for the files in between.
    publish=False leaves everything in `work`, for a draft. Returns the numbers worth reporting."""
    t0 = time.time()
    work = Path(work or ROOT / 'tools/blender/out/rooms')
    work.mkdir(parents=True, exist_ok=True)
    objs = _assemble()
    big = [o for (_, how, _), o in objs.items() if how == 'map']
    density = 0.0
    if big:
        assert len(big) == 1, 'only fixed, solid parts use the light map'
        density = _unwrap(big[0], size, margin)
    print(f'[room] unwrapped in {time.time() - t0:.0f} s, {density:.0f} texels to the metre', flush=True)
    got, points = _bake(objs, size, samples, any(l['second'] for l in LAMPS))
    lum = np.array([.2126, .7152, .0722], np.float32)
    m_main, m_rest = got['main'][0], np.dstack([got['second'][0] @ lum, got['open'][0].mean(-1), got['sky'][0] @ lum])
    if big:
        m_main = _denoise(np.sqrt(np.clip(m_main, 0, 60))) ** 2
        m_rest = _denoise(np.sqrt(np.clip(m_rest, 0, 60))) ** 2
    v_main, v_rest = got['main'][1], np.column_stack([got['second'][1] @ lum, got['open'][1].mean(-1), got['sky'][1] @ lum])
    top = lambda a, b: max(float(np.percentile(np.concatenate([a[a > 1e-4].ravel(), b[b > 1e-4].ravel(), [1e-4]]), 99.5)), 1e-4)
    k_main, k_second = top(m_main.max(-1), v_main.max(-1) if len(v_main) else v_main), top(m_rest[..., 0], v_rest[:, 0])
    root = lambda a: np.sqrt(np.clip(a, 0, 1))
    maps = {'light': root(m_main / k_main), 'mask': np.dstack([root(m_rest[..., 1]), root(m_rest[..., 0] / k_second), root(m_rest[..., 2])])}
    for k, v in maps.items():
        _webp(work / f'{room}-{k}.webp', v)
    # vertices carry the same thing: COLOR_0 = light + openness, COLOR_1 = second, sky
    c0 = np.column_stack([root(v_main / k_main), root(v_rest[:, 1])]) * 255
    c1 = np.column_stack([root(v_rest[:, 0] / k_second), root(v_rest[:, 2]), np.zeros(len(v_rest)), np.ones(len(v_rest))]) * 255
    nodes, at = {}, 0
    share = {}
    for key, (P, _, inv) in points.items():
        share[key] = (inv, c0[at:at + len(P)], c1[at:at + len(P)])
        at += len(P)
    for (node, how, clear), ob in objs.items():
        light = ('map',) if how == 'map' else ('fine', *share[node, how, clear])
        nodes.setdefault(node, ([], _nodes[node]))[0].extend(_primitives(ob, light))
        if how == 'fine':                                            # kept in the .blend for preview(mode='baked')
            keep = ob.data.color_attributes.new('baked', 'FLOAT_COLOR', 'CORNER')
            keep.data.foreach_set('color', (np.clip(light[2][light[1]], 0, 255) / 255).astype(np.float32).ravel())
    # moving parts were placed in the room for the bake; put them back in their own axes
    for node, (prims, matrix) in nodes.items():
        if node == 'static':
            continue
        inv = np.linalg.inv(matrix)
        for _, A, _ in prims:
            A['POSITION'] = A['POSITION'] @ inv[:3, :3].T + inv[:3, 3]
            A['NORMAL'] = A['NORMAL'] @ inv[:3, :3].T
    tris, prims_n = _write_glb(work / f'{room}.raw.glb', nodes)
    data = {'id': room, **data, 'light': {'scale': round(k_main, 4), 'second': round(k_second, 4)},
            'lamps': [{'at': [round(float(q), 3) for q in l['at']], 'r': l['radius'], 'power': round(l['power'], 2), **({'second': True} if l['second'] else {})}
                      for l in LAMPS if l['show']]}
    (work / f'{room}.json').write_text(json.dumps(data, indent=1))
    bpy.ops.wm.save_as_mainfile(filepath=str(work / f'{room}.blend'), compress=True)
    cli = ['npx', '--no-install', 'gltf-transform']
    src = work / f'{room}.raw.glb'
    if any(MATS[p[0]].image for prims, _ in nodes.values() for p in prims):
        subprocess.run([*cli, 'webp', str(src), str(work / f'{room}.pic.glb'), '--quality', '88'], cwd=ROOT, check=True, capture_output=True)
        src = work / f'{room}.pic.glb'
    subprocess.run([*cli, 'meshopt', str(src), str(work / f'{room}.glb'), '--level', 'medium', '--quantize-position', '16',
                    '--quantize-texcoord', '16', '--quantize-normal', '10', '--quantize-color', '8'], cwd=ROOT, check=True, capture_output=True)
    if publish:
        out = ROOT / 'public/assets/rooms'
        out.mkdir(parents=True, exist_ok=True)
        for f in (f'{room}.glb', *(f'{room}-{k}{h}.webp' for k in ('light', 'mask') for h in ('', '-half'))):
            (out / f).write_bytes((work / f).read_bytes())
        (ROOT / 'src/data/rooms').mkdir(parents=True, exist_ok=True)
        (ROOT / f'src/data/rooms/{room}.json').write_text(json.dumps(data, separators=(',', ':')))
    report = {'triangles': tris, 'primitives': prims_n, 'glb_mb': round((work / f'{room}.glb').stat().st_size / 1e6, 2),
              'light_mb': round((work / f'{room}-light.webp').stat().st_size / 1e6, 2), 'mask_mb': round((work / f'{room}-mask.webp').stat().st_size / 1e6, 2),
              'texels_per_m': round(density), 'fine_points': int(sum(len(p[0]) for p in points.values())), 'scale': data['light'], 'seconds': round(time.time() - t0)}
    print('[room]', json.dumps(report), flush=True)
    return report


# ------------------------------------------------------------------ looking at it

def _as_baked(m, mapped, pic, scale):
    """The material showing its stored light and nothing else."""
    name = f'{m.name}|{int(mapped)}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    d = MATS.get(m.name)
    old = m.node_tree.nodes['Principled BSDF']
    base = tuple(old.inputs['Base Color'].default_value)[:3]
    out = bpy.data.materials.new(name)
    out.use_nodes = True
    t = out.node_tree
    t.nodes.clear()
    end = t.nodes.new('ShaderNodeOutputMaterial')
    if m.name.startswith('glass_'):
        t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0], end.inputs[0])
        return out
    e = t.nodes.new('ShaderNodeEmission')
    t.links.new(e.outputs[0], end.inputs[0])
    if m.name.startswith(('glow_', 'glowb_')):
        e.inputs[0].default_value = tuple(old.inputs['Emission Color'].default_value)
        e.inputs[1].default_value = d.strength if d else 1
        return out
    if mapped:
        uv, src = t.nodes.new('ShaderNodeUVMap'), t.nodes.new('ShaderNodeTexImage')
        uv.uv_map, src.image = 'light', pic
        t.links.new(uv.outputs[0], src.inputs[0])
    else:
        src = t.nodes.new('ShaderNodeVertexColor')
        src.layer_name = 'baked'
    sq, mul = t.nodes.new('ShaderNodeVectorMath'), t.nodes.new('ShaderNodeVectorMath')
    sq.operation = mul.operation = 'MULTIPLY'
    t.links.new(src.outputs[0], sq.inputs[0])
    t.links.new(src.outputs[0], sq.inputs[1])
    t.links.new(sq.outputs[0], mul.inputs[0])
    mul.inputs[1].default_value = base
    if d and d.image:
        im, uv0 = t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeUVMap')
        im.image, uv0.uv_map = bpy.data.images.load(d.image, check_existing=True), 'UVMap'
        t.links.new(uv0.outputs[0], im.inputs[0])
        t.links.new(im.outputs[0], mul.inputs[1])
    t.links.new(mul.outputs[0], e.inputs[0])
    e.inputs[1].default_value = scale
    return out


def preview(room, views, out, mode='shape', width=1280, aspect=1.6, samples=24, work=None, exposure=0.0):
    """Pictures at eye level. views: {name: (eye, target, vertical field of view)} in the ship frame.

    mode 'shape'  real colours under soft, even daylight. Works before finish(): the model as built so far
         'baked'  the light exactly as stored by the last finish() in `work`, without reflections. Give the same
                  script the chance to define its materials first, so pictures and glow strengths are known
    The app adds grain, reflections and glow, so judge those there."""
    if mode == 'baked':
        w = Path(work or ROOT / 'tools/blender/out/rooms')
        bpy.ops.wm.open_mainfile(filepath=str(w / f'{room}.blend'))
        scale = json.loads((w / f'{room}.json').read_text())['light']['scale']
        pic = bpy.data.images.load(str(w / f'{room}-light.webp'))
        pic.colorspace_settings.name = 'Non-Color'
        for o in [o for o in bpy.data.objects if o.type != 'MESH' or o.name.startswith('probe')]:
            bpy.data.objects.remove(o)
        bpy.context.scene.world = bpy.data.worlds.new('dark')
        bpy.context.scene.world.color = (0, 0, 0)
        for o in bpy.data.objects:
            for slot in o.material_slots:
                slot.material = _as_baked(slot.material, '|map|' in o.name, pic, scale)
    else:
        _assemble()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = _gpu()
    sc.cycles.samples = samples if mode == 'shape' else 8
    sc.cycles.use_denoising = mode == 'shape'
    sc.cycles.max_bounces = 5
    if mode == 'shape':
        sc.world = bpy.data.worlds.new('day')
        sc.world.use_nodes = True
        sc.world.node_tree.nodes['Background'].inputs[1].default_value = .9
    sc.view_settings.view_transform = 'AgX' if mode == 'baked' else 'Standard'
    sc.view_settings.exposure = exposure
    sc.render.resolution_x, sc.render.resolution_y = width, round(width / aspect)
    sc.render.resolution_percentage = 100
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_start = .02
    cam.data.sensor_fit = 'VERTICAL'
    head = None
    if mode == 'shape':
        d = bpy.data.lights.new('head', 'AREA')
        d.size = 1.2
        head = bpy.data.objects.new('head', d)
        sc.collection.objects.link(head)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, (eye, target, fov) in views.items():
        e, t = Vector(BL @ np.asarray(eye, float)), Vector(BL @ np.asarray(target, float))
        cam.location, cam.rotation_euler = e, (t - e).to_track_quat('-Z', 'Y').to_euler()
        cam.data.angle = math.radians(fov)
        if head:
            head.data.energy = 30 + 14 * (t - e).length_squared
            head.location = e + Vector((0, 0, .5))
            head.rotation_euler = cam.rotation_euler
        sc.render.filepath = str(out / f'{name}.png')
        bpy.ops.render.render(write_still=True)
    print(f'[room] {len(views)} previews in {out}', flush=True)
