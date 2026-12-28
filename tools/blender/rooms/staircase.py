"""The forward first-class staircase, from the boat-deck gallery under the dome down to C deck.

    tools/build-assets.sh room staircase                                       model, bake, compress, publish
    blender ... --python staircase.py -- --look OUT all|name,name [WIDTH]      pictures of the shape, no bake
    blender ... --python staircase.py -- --draft WORK [names]                  quick bake into WORK, with pictures

docs/research/room-staircase.md has the sources. The parts are in the staircase_*.py files beside this one.
Heights are modelled on level decks, A deck at 0, and bent to the ship's sheer at the end.
"""
import collections
import hashlib
import json
import math
import random
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402
from mathutils import Vector                                                             # noqa: E402
from mathutils.geometry import tessellate_polygon                                        # noqa: E402
from mathutils.bvhtree import BVHTree                                                    # noqa: E402
from mathutils.kdtree import KDTree                                                      # noqa: E402

from rooms import common as c                                                           # noqa: E402
from rooms import staircase_flight as fl                                                # noqa: E402
from rooms import staircase_halls as h                                                  # noqa: E402
from rooms import staircase_parts as p                                                  # noqa: E402
from rooms.staircase_flight import OUT, WALL                                            # noqa: E402
from rooms.staircase_parts import OAK                                                   # noqa: E402

HERE = Path(__file__).parent
A = c.DECK['A']
Y = {k: c.DECK[k] - A for k in ('boat', 'A', 'B', 'C')}                                 # 2.90, 0, -2.72, -5.58
SIDE = {'boat': 8.45, 'A': 8.50, 'B': 8.30, 'C': 6.30}
UP = fl.Flight(Y['A'], Y['boat'])
MID = fl.Flight(Y['B'], Y['A'])
LOW = fl.Flight(Y['C'], Y['B'])
VX, VZ = 27.22, 6.30                                                                    # the vestibules in the after corners


_ends = [float(c.hl.sheer(q)) for q in (h.X0, WALL)]


def sheer(x):
    """The ship's sheer, straight from the after wall to the forward one: a long floor board and a star on it stay together."""
    return _ends[0] + (np.asarray(x) - h.X0) / (WALL - h.X0) * (_ends[1] - _ends[0])


def high(x, y):
    """Level height to height in the ship."""
    return y + A + float(sheer(x))


# ------------------------------------------------------------------ workarounds for the shared kit (see the report on this room)
#
# 1. Folds are judged by the limit of the part they belong to, not by the most tolerant part in the room.
# 2. A framed panel (angle p.FLAT) takes one flat rectangle of the light map instead of one island for every moulding.
# 3. Texture coordinates run past 1, so the compressor leaves them as floats: here every board gets its own place in the grain
#    between -1 and 1, stored in 16 bits, and nothing where no material reads them. Light is kept in steps the eye cannot
#    tell, which packs far better.
# 4. What no visitor can see is not built (see cull), and what lies under a joint borrows light from beside it (see _bake).

GRAINED = ('wood', 'cloth')                                                             # the kinds whose shader reads metres
NOTCH = 256 / 32767                                                                     # a step of 1/128 m


def _boards(mat, T, F):
    """Surface metres moved into -1 to 1, a part at a time, or a face at a time where the part is longer."""
    if mat.startswith('dial'):
        return T
    if not mat.startswith(GRAINED):
        return np.zeros_like(T)
    T = np.array(T, float)
    snap = .128 if mat.startswith('cloth') else NOTCH                                   # whole threads of the weave
    n = np.array([len(f) for f in F])
    first = np.concatenate([[0], np.cumsum(n)[:-1]])
    for k in (0, 1):
        t = T[:, k]
        lo, hi = t.min(), t.max()
        if hi - lo < 1.8:
            t -= np.round((lo + hi) / 2 / snap) * snap
            continue
        lo, hi = np.minimum.reduceat(t, first), np.maximum.reduceat(t, first)
        mid = np.where(hi - lo <= .95, np.round((lo + hi) / 2), np.round((lo + hi) / 2 / snap) * snap)
        T[:, k] = (t - np.repeat(mid, n)) * np.repeat(np.minimum(1, 1.98 / np.maximum(hi - lo, 1e-6)), n)
    return np.clip(T, -1, 1)


def _object(name, parts, mats, world):
    V, loops, sizes, uv, mi, limit, plan, at, last = [], [], [], [], [], [], [], 0, None
    for mat, P, F, T, _, _, angle in parts:
        flat = angle == p.FLAT
        if flat and last is not None and len(last) == len(P) and np.array_equal(last, P):
            base = at - len(P)                                                  # the quirks of the same panel share its corners
        else:
            base = at
            V.append(P @ world[:3, :3].T + world[:3, 3])
            at += len(P)
        last = P if flat else None
        uv.append(_boards(mat, c._metres(P, F) if T is None else np.asarray(T, float), F))
        if flat:                                                                # laid flat along its own outline
            n = np.cross(P[1] - P[0], P[2] - P[1])
            n /= np.linalg.norm(n) + 1e-12
            u = np.array([0, 1.0, 0]) if abs(n[1]) < .9 else np.array([1.0, 0, 0])
            u = u - n * (u @ n)
            u /= np.linalg.norm(u)
            w = np.cross(n, u)
        spread = flat and T is not None and not mat.startswith(GRAINED)                 # a deep coffer comes with its sides folded out
        k = 0
        for f in F:
            loops.extend(i + base for i in f)
            sizes.append(len(f))
            plan.append(T[k:k + len(f)] if spread else np.column_stack([P[f] @ u, P[f] @ w]) if flat else np.full((len(f), 2), np.nan))
            k += len(f)
        mi += [mats.index(mat)] * len(F)
        limit += [30.0 if flat else angle] * len(F)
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
    me.uv_layers.new(name='plan').data.foreach_set('uv', np.nan_to_num(np.concatenate(plan), nan=-999).astype(np.float32).ravel())
    me.attributes.new('limit', 'FLOAT', 'FACE').data.foreach_set('value', np.array(limit, np.float32))
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    n, ne = len(me.polygons), len(me.edges)
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    lim, nor, tot = np.zeros(n, np.float32), np.zeros(n * 3, np.float32), np.zeros(n, np.int32)
    me.attributes['limit'].data.foreach_get('value', lim)
    me.polygons.foreach_get('normal', nor)
    me.polygons.foreach_get('loop_total', tot)
    ei = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get('edge_index', ei)
    face = np.repeat(np.arange(n), tot)
    order = np.argsort(ei, kind='stable')
    e, f = ei[order], face[order]
    pair = np.nonzero(e[1:] == e[:-1])[0]
    nor = nor.reshape(-1, 3)
    a, b = f[pair], f[pair + 1]
    fold = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', nor[a], nor[b]), -1, 1)))
    sharp = np.zeros(ne, bool)
    sharp[e[pair[fold > np.minimum(lim[a], lim[b])]]] = True
    me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE').data.foreach_set('value', sharp)
    me.attributes.remove(me.attributes['limit'])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    w = ob.modifiers.new('w', 'WEIGHTED_NORMAL')
    w.keep_sharp, w.weight, w.mode = True, 90, 'FACE_AREA'
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier='w')
    return ob


def _unwrap(ob, size, margin):
    me = ob.data
    L = len(me.loops)
    plan = np.empty(L * 2, np.float32)
    me.uv_layers['plan'].data.foreach_get('uv', plan)
    plan = plan.reshape(-1, 2)
    flat = plan[:, 0] > -900
    tot = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get('loop_total', tot)
    first = np.concatenate([[0], np.cumsum(tot)[:-1]])
    me.uv_layers.active = me.uv_layers.new(name='light')
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    me.polygons.foreach_set('select', ~flat[first])
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(L * 2, np.float32)
    me.uv_layers['light'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    uv[flat] = plan[flat] * .02
    me.uv_layers['light'].data.foreach_set('uv', uv.ravel())
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin / size, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.remove(me.uv_layers['plan'])
    me.uv_layers['light'].data.foreach_get('uv', uv_ := np.empty(L * 2, np.float32))
    uv = uv_.reshape(-1, 2)
    co, vi = np.empty(len(me.vertices) * 3, np.float32), np.empty(L, np.int32)
    me.vertices.foreach_get('co', co)
    me.loops.foreach_get('vertex_index', vi)
    co = co.reshape(-1, 3)[vi]
    d3, d2 = np.linalg.norm(co[1:] - co[:-1], axis=1), np.linalg.norm(uv[1:] - uv[:-1], axis=1)
    ok = (d3 > .2) & (d2 > 0)
    return float(np.median(d2[ok] / d3[ok]) * size)


def _primitives(ob, light, plain=c._primitives):
    for mat, A, I in plain(ob, light):
        kind = mat.split('_')[0]
        if kind != 'dial':
            A['TEXCOORD_0'] = np.round(A['TEXCOORD_0'] / NOTCH) * NOTCH
        else:                                                                           # hands and bezel must not leave their shadow on the clock
            for q in ('COLOR_0', 'COLOR_1'):
                if q in A:
                    A[q] = np.maximum(A[q], np.percentile(A[q], 60, axis=0))
        if 'COLOR_0' in A:
            A['COLOR_0'] = np.column_stack([np.round(A['COLOR_0'][:, :3] / 2) * 2, np.round(A['COLOR_0'][:, 3] / 8) * 8])
            A['COLOR_1'] = np.column_stack([np.round(A['COLOR_1'][:, :2] / 32) * 32, A['COLOR_1'][:, 2:]])
        key = np.column_stack([np.round(A[q] * k) for q, k in (('POSITION', 1e4), ('NORMAL', 60), ('TEXCOORD_0', 1 / NOTCH))]
                              + [np.round(A[q] * k) for q, k in (('TEXCOORD_1', 3e4), ('COLOR_0', .25), ('COLOR_1', .03125)) if q in A]).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        yield mat, {q: v[first] for q, v in A.items()}, inv.reshape(-1)[I].astype('<u4')


def _short(path):
    """Rewrites the surface metres of a plain .glb as signed 16-bit fractions."""
    b = Path(path).read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    g, blob = json.loads(b[20:20 + n]), b[28 + n:]
    small = {p['attributes']['TEXCOORD_0'] for m in g['meshes'] for p in m['primitives']}
    where = {g['accessors'][i]['bufferView']: i for i in small}
    out = bytearray()
    for k, v in enumerate(g['bufferViews']):
        q = blob[v['byteOffset']:v['byteOffset'] + v['byteLength']]
        if k in where:
            a = np.frombuffer(q, '<f4')
            if np.abs(a).max(initial=0) <= 1:
                q = np.round(a * 32767).astype('<i2').tobytes()
                g['accessors'][where[k]].update(componentType=5122, normalized=True)
                g['accessors'][where[k]].pop('min', None)
                g['accessors'][where[k]].pop('max', None)
        while len(out) % 4:
            out.append(0)
        v.update(byteOffset=len(out), byteLength=len(q))
        out += q
    while len(out) % 4:
        out.append(0)
    g['buffers'][0]['byteLength'] = len(out)
    g['extensionsUsed'] = sorted({*g.get('extensionsUsed', []), 'KHR_mesh_quantization'})
    g['extensionsRequired'] = sorted({*g.get('extensionsRequired', []), 'KHR_mesh_quantization'})
    js = json.dumps(g, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))


class _Shell:
    """Asks the compressor for eight-bit directions, which it can then store by its better method."""

    @staticmethod
    def run(args, **k):
        if 'webp' in args:
            _short(args[args.index('webp') + 1])
        if 'meshopt' in args:
            args = ['high' if a == 'medium' else a for a in args]
            args[args.index('--quantize-normal') + 1] = '8'
        return subprocess.run(args, **k)


def _bake(objs, size, samples, second_on, plain=c._bake):
    """Points and texels that lie buried under another part store no light, yet the visible surface beside them is drawn by
    blending towards them: a black hem along every joint. They take the light of their nearest open neighbours, a little less."""
    out, points = plain(objs, size, samples, second_on)
    names = list(out)
    # the picture
    shut = out['open'][0].mean(-1) < .05
    good = ~shut
    maps = np.dstack([out[k][0] for k in names]).astype(np.float32)
    for _ in range(10):
        if good.all():
            break
        s, w = np.zeros_like(maps), np.zeros(good.shape, np.float32)
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            g = np.roll(good, d, ax)
            s += np.roll(maps, d, ax) * g[..., None]
            w += g
        new = ~good & (w > 0)
        maps[new] = s[new] / w[new][:, None] * .97
        good |= new
    # the points
    verts = np.column_stack([out[k][1] for k in names]) if len(points) else None
    at = 0
    for key, (P, _, inv) in points.items():
        me = objs[key].data
        n = len(P)
        v = verts[at:at + n]
        ok = v[:, 3 * names.index('open')] > .10
        tot = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('loop_total', tot)
        face = np.repeat(np.arange(len(tot)), tot)
        spot = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].reshape(-1)
        for turn in range(8):                                                           # along the faces, then round the corners
            on, to, m = (inv, face, len(tot)) if turn % 2 == 0 else (np.arange(n), spot, int(spot.max()) + 1)
            s, w = np.zeros((m, v.shape[1])), np.zeros(m)
            np.add.at(s, to, v[on] * ok[on][:, None])
            np.add.at(w, to, ok[on])
            s2, w2 = np.zeros((n, v.shape[1])), np.zeros(n)
            np.add.at(s2, on, s[to])
            np.add.at(w2, on, w[to])
            new = ~ok & (w2 > 0)
            v[new] = s2[new] / w2[new][:, None] * .85
            ok |= new
        print(f'[staircase] {key}: {int((~ok).sum())} of {n} points stay dark', flush=True)
        at += n
    k = 0
    for q in names:
        out[q] = maps[..., k:k + 3], (verts[:, k:k + 3] if verts is not None else out[q][1])
        k += 3
    return out, points


c._object, c._unwrap, c._primitives, c._bake, c.subprocess = _object, _unwrap, _primitives, _bake, _Shell


# ------------------------------------------------------------------ materials

def materials():
    m = c.material
    m('wood_oak', '#b88a54', rough=.42)
    m('wood_shade', '#7d5631', rough=.55)
    m('wood_mahogany', '#5e2f1b', rough=.30)
    m('paint_white', '#f6f2e8', rough=.55)
    m('paint_ivory', '#efe7d4', rough=.35)
    m('metal_iron', '#26231f', rough=.52, metal=.55)
    m('metal_gilt', '#dcae52', rough=.30, metal=1)
    m('metal_brass', '#caa04c', rough=.28, metal=1)
    m('metal_bronze', '#a06d3b', rough=.34, metal=.62)                                     # not all metal, so that lamplight models the boy
    m('lino_cream', '#d9d2c0', rough=.38)
    m('lino_black', '#2c2a29', rough=.36)
    m('cloth_blue', '#3d5578', rough=.95)
    m('cloth_baize', '#2f4d38', rough=.95)
    m('pane_night', '#0d1116', rough=.05)
    m('glow_bead', '#fff3dc', emit='#ffd9a0', strength=3.0)
    m('glow_dome', '#fbf6ea', emit='#ffe2b4', strength=.45)
    m('glow_flame', '#fff3dc', emit='#ffd9a0', strength=2.2)
    m('dial_clock', '#ffffff', rough=.35, image=HERE / 'staircase_dial.png')
    m('dial_painting', '#ffffff', rough=.4, image=HERE / 'staircase_painting.png')
    m('dial_chart', '#ffffff', rough=.4, image=HERE / 'staircase_chart.png')


# ------------------------------------------------------------------ the decks

FWD, AFT_, PORT, STAR = (0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0)                   # which way is right, facing each wall


def boat():
    y, by = Y['boat'], 5.34
    B = SIDE['boat']
    # side walls, forward of the vestibules
    win = ('win', 1.06)
    gap = lambda w: [('pil', .20), ('pan', w - .40), ('pil', .20)]
    segs = [('pan', .55), win, *gap(.74), win, *gap(.79), win, *gap(.74), win, ('pan', .82)]
    h.wall((VX, 0, -B), PORT, WALL - VX, y, by + .045, segs)
    h.wall((WALL, 0, B), STAR, WALL - VX, y, by + .045, segs[::-1])
    # after wall: two windows on the port side
    pil = ('pil', .24)
    aft_star = [('pan', 1.02), pil, ('pan', 1.02), pil, ('pan', .73)]                   # from 6.3 to 3.05
    mid = [pil, ('pan', 1.30), pil, ('pan', 2.54), pil, ('pan', 1.30), pil]
    aft_port = [('pan', .42), win, ('pil', .24), ('pan', .47), win]
    h.wall((h.X0, 0, VZ), AFT_, 2 * VZ, y, by + .045, aft_star + mid + aft_port)
    # vestibules: glazed doors into them
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            h.wall((VX, 0, B), AFT_, B - VZ, y, by + .045, [('pan', .32), ('door', 1.51, 1.18, 2.10, 'glazed', 2), ('pan', .32)])
            h.wall((VX, 0, VZ), STAR, VX - h.X0, y, by + .045, [pil, ('pan', 1.38), pil])
            # forward: the passage door beside the lifts, then panels
            h.wall((WALL, 0, OUT), FWD, B - OUT, y, by + .045, [('door', 1.12, .90, 2.10, 'glazed', 1), pil, ('pan', 1.15), pil, ('pan', 1.15), pil, ('pan', 1.26)])
    # floor
    a = np.linspace(-1, 1, 25) * math.asin(2.40 / h.ARC[1])
    arc = [(h.ARC[0] - h.ARC[1] * math.cos(q), h.ARC[1] * math.sin(q)) for q in a]
    h.strip([[(h.X0, y, z) for _, z in arc], [(x, y, z) for x, z in arc]], 'lino_cream', (0, 1, 0), 'map')
    for s in (1, -1):
        h.lay_floor([[(h.X0, s * 2.40), (28.75, s * 2.40), (28.75, s * OUT), (h.X0, s * OUT)], [(h.X0, s * OUT), (WALL, s * OUT), (WALL, s * VZ), (h.X0, s * VZ)], [(VX, s * VZ), (WALL, s * VZ), (WALL, s * B), (VX, s * B)]], y)
    pattern('boat', y)
    # ceiling
    top = 5.68
    ceiling(y, by, top, B, 8, True)
    n = 96
    E = h.ellipse(h.RX + .02, h.RZ + .02, n)
    ring_ceiling(E, by)
    h.dome(by)
    for s in (1, -1):
        h.beam((h.X0, s * OUT), (WALL, s * OUT), by - .02, top)
        h.beam((h.X0, s * VZ), (WALL, s * VZ), by - .02, top)
        h.beam((26.93, s * B), (26.93, s * OUT), by - .02, top)
        for x, z in ((28.75, VZ), (31.47, VZ), (26.93, OUT - .04)):
            p.pedestal(x, s * z, y, y + .93, w=.27, seed=int(x), near='d' if s > 0 else 'b')
            p.column(x, s * z, y + .93, by - .02, r=.082, head='leaf')
    h.beam((26.93, -OUT), (26.93, OUT), by - .02, top)
    h.gallery(y, by - .02)
    furnish_boat(y)


def ring_ceiling(E, y):
    """The white field between the oak beams and the oval of the dome."""
    x0, x1, z = 26.93, WALL, OUT
    n = len(E)
    out = []
    for x, q in E:                                                                      # the rectangle, seen from the middle
        dx, dz = x - h.DX, q
        k = min((x1 - h.DX) / dx if dx > 1e-6 else (x0 - h.DX) / dx if dx < -1e-6 else 9e9, z / abs(dz) if abs(dz) > 1e-6 else 9e9)
        out.append((h.DX + dx * k, dz * k))
    E = np.vstack([E, E[:1]])
    out = np.array(out + out[:1])
    # corners would be cut off: move the nearest points into them
    for cx in (x0, x1):
        for cz in (-z, z):
            i = int(np.argmin(np.hypot(out[:-1, 0] - cx, out[:-1, 1] - cz)))
            out[i] = (cx, cz)
    out[-1] = out[0]
    h.strip([[(a, y, b) for a, b in E], [(a, y, b) for a, b in out]], 'paint_white', (0, -1, 0), 'map')


def ceiling(y, by, top, B, n, lamps, fine=True, power=34, corners=False):
    """White coffers between the oak beams, a lamp in every other one."""
    b = .15
    deep = top - by - .04
    X = np.linspace(26.93 + b, WALL, n + 1)
    for s in (1, -1):
        for z0, z1 in ((OUT + b, VZ - b), (VZ + b, B)):
            if z1 - z0 < .3:
                continue
            for i in range(n):
                h.coffer(X[i], X[i + 1], *sorted((s * z0, s * z1)), by + .04, deep)
                if lamps and i % 2 == 1:
                    p.bowl((X[i] + X[i + 1]) / 2, top, s * (z0 + z1) / 2, fine=fine and z0 < 5, power=power)
        zs = [(OUT + b, VZ - b)] + ([(VZ + b, B)] if corners else [])               # B deck has no vestibules in the after corners
        for z0, z1 in zs:
            h.coffer(h.X0, 26.93 - b, *sorted((s * z0, s * z1)), by + .04, deep)
            if lamps:
                p.bowl((h.X0 + 26.93) / 2, top, s * (z0 + z1) / 2, fine=fine, power=power)
    for z0, z1 in ((-OUT + b, -1.02), (-1.02, 1.02), (1.02, OUT - b)):
        h.coffer(h.X0, 26.93 - b, z0, z1, by + .04, deep)
    if lamps:
        p.bowl((h.X0 + 26.93) / 2, top, 0, fine=fine, power=power)


def a_deck():
    y, by, top = 0.0, 2.48, 2.66
    B = SIDE['A']
    win = ('win', 1.06)
    gap = lambda w: [('pil', .20), ('pan', w - .40), ('pil', .20)]
    segs = [('pan', .56), win, *gap(.68), ('door', 1.16, .92, 2.10, 'oak', 1), *gap(.76), win, *gap(.78), win, ('pan', .76)]
    h.wall((VX, 0, -B), PORT, WALL - VX, y, by + .045, segs, frieze=False, fluted=False)
    h.wall((WALL, 0, B), STAR, WALL - VX, y, by + .045, segs[::-1], frieze=False, fluted=False)
    pil = ('pil', .24)
    star = [('pan', .72), ('door', 1.86, 1.50, 2.10, 'glazed', 2), ('pan', .67)]
    mid = [pil, ('pan', 1.30), pil, ('pan', 2.54), pil, ('pan', 1.30), pil]
    port = [('pan', .42), win, pil, ('pan', .43), win, ('pan', .04)]
    h.wall((h.X0, 0, VZ), AFT_, 2 * VZ, y, by + .045, star + mid + port, frieze=False, fluted=False)
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            h.wall((VX, 0, B), AFT_, B - VZ, y, by + .045, [('pan', .345), ('door', 1.51, 1.18, 2.10, 'glazed', 2), ('pan', .345)], frieze=False, fluted=False)
            h.wall((VX, 0, VZ), STAR, VX - h.X0, y, by + .045, [pil, ('pan', 1.38), pil], frieze=False, fluted=False)
            h.wall((WALL, 0, OUT), FWD, B - OUT, y, by + .045, [pil, ('pan', .30), ('door', 1.86, 1.50, 2.10, 'glazed', 2), pil, ('pan', 1.20), pil, ('pan', 1.37)], frieze=False, fluted=False)
    holed_floor(y, B, True)
    pattern('A', y)
    ceiling(y, by, top, B, 8, True, fine=False, power=26)
    # between the after beam and the curve of the gallery
    a = np.linspace(-1, 1, 25) * math.asin(2.40 / h.ARC[1])
    R = h.ARC[1] + .17
    curve = [(min(max(h.ARC[0] - R * math.cos(q), 26.93), 28.75), h.ARC[1] * math.sin(q)) for q in a]
    h.strip([[(26.93, top, z) for _, z in curve], [(x, top, z) for x, z in curve]], 'paint_white', (0, -1, 0), 'map')
    for s in (1, -1):
        c.mesh([(26.93, top, s * 2.40), (28.60, top, s * 2.40), (28.60, top, s * (OUT + .15)), (26.93, top, s * (OUT + .15))], [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], 'paint_white', light='map')
        h.beam((h.X0, s * VZ), (WALL, s * VZ), by, top)
        h.beam((26.93, s * B), (26.93, s * OUT), by, top)
        h.beam((h.X0, s * OUT), (28.75, s * OUT), by, top)
        h.beam((33.33, s * OUT), (WALL, s * OUT), by, top)
        for x, z in ((26.93, OUT), (28.75, OUT), (28.75, VZ), (31.47, VZ), (27.34, 1.10)):
            p.pedestal(x, s * z, y, y + .93, w=.27, seed=int(x + z), near='d' if s > 0 else 'b')
            p.column(x, s * z, y + .93, by if x != 28.75 or z != OUT else 2.505, r=.082, head='scroll')
    h.beam((26.93, -OUT), (26.93, OUT), by, top)
    h.well(y, 2.505, True)
    furnish_a(y)


def b_deck():
    y, by, top = Y['B'], -.42, -.24
    B = SIDE['B']
    pil = ('pil', .24)
    door = ('door', 1.66, 1.30, 2.05, 'oak', 2)
    segs = [('pan', 1.07), pil, door, pil, ('pan', 1.50), ('pan', 1.50), pil, door, pil, ('pan', 1.39)]
    L = WALL - h.X0
    h.wall((h.X0, 0, -B), PORT, L, y, by + .045, segs, frieze=False, fluted=False)
    h.wall((WALL, 0, B), STAR, L, y, by + .045, segs[::-1], frieze=False, fluted=False)
    end = [('pan', 1.20), pil, ('pan', 1.05), pil, ('pan', .52), ('door', 1.76, 1.40, 2.05, 'baize', 2), ('pan', .24)]
    mid = [pil, ('pan', 1.30), pil, ('pan', 2.54), pil, ('pan', 1.30), pil]
    h.wall((h.X0, 0, B), AFT_, 2 * B, y, by + .045, end + mid + end[::-1], frieze=False, fluted=False)
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            h.wall((WALL, 0, OUT), FWD, B - OUT, y, by + .045, [pil, ('door', 1.76, 1.40, 2.05, 'glazed', 2), pil, ('pan', 1.35), pil, ('pan', 1.42)], frieze=False, fluted=False)
    holed_floor(y, B, False)
    pattern('B', y)
    ceiling(y, by, top, B, 5, True, fine=False, power=26, corners=True)
    c.quad((26.93, top, -OUT - .1), (31.05, top, -OUT - .1), (31.05, top, OUT + .1), (26.93, top, OUT + .1), 'paint_white', light='map')
    for s in (1, -1):
        h.beam((h.X0, s * VZ), (WALL, s * VZ), by, top)
        h.beam((26.93, s * B), (26.93, s * OUT), by, top)
        h.beam((h.X0, s * OUT), (31.1, s * OUT), by, top)
        h.beam((33.33, s * OUT), (WALL, s * OUT), by, top)
        for x in (26.93, 28.75):
            p.pedestal(x, s * OUT, y, y + .93, w=.27, seed=int(x), drops=('drop_far',))
            p.column(x, s * OUT, y + .93, by, r=.082, head='scroll', fine=False)
        p.bowl(29.0, top, s * 1.5, fine=False, power=22)
    h.beam((26.93, -OUT), (26.93, OUT), by, top)
    edge_beam(top)
    h.well(y, -.395, False)
    furnish_b(y)


def edge_beam(top):
    """The oak edge of the deck where the lower flight passes up through it, hidden from above by the steps."""
    c.box((30.98, 31.12), (top - .16, top + .236), (-OUT, OUT), OAK, bevel=.006, drop='z- z+')


def c_deck():
    y, by, top = Y['C'], -3.14, -2.96
    B = SIDE['C']
    pil = ('pil', .24)
    x0 = h.X0
    L = WALL - x0
    segs = [('pan', 1.45), pil, ('pan', 1.45), pil, ('door', 1.80, 1.40, 2.05, 'oak', 2), pil, ('pan', 1.45), pil, ('pan', 1.45), pil, ('pan', .94)]
    h.wall((x0, 0, -B), PORT, L, y, top + .005, segs, frieze=False, fluted=False)
    h.wall((WALL, 0, B), STAR, L, y, top + .005, segs[::-1], frieze=False, fluted=False)
    h.wall((x0, 0, B), AFT_, 2 * B, y, top + .005, [('pan', .52), ('door', 1.76, 1.40, 2.05, 'baize', 2), ('pan', .73), pil, ('pan', 1.30), pil, ('pan', 3.02), pil, ('pan', 1.30), pil, ('pan', .73), ('door', 1.76, 1.40, 2.05, 'baize', 2), ('pan', .52)], frieze=False, fluted=False)
    for s in (1, -1):
        with c.frame((0, 0, 0), scale=(1, 1, s)):
            h.wall((WALL, 0, 0), FWD, B, y, top + .005, [('pan', 1.55), pil, ('pan', 1.27), pil, ('door', 1.76, 1.40, 2.05, 'glazed', 2), pil, ('pan', 1.0)], frieze=False, fluted=False)
            c.quad((26.93, top, OUT), (WALL, top, OUT), (WALL, top, B), (26.93, top, B), 'paint_white', light='map')
            h.beam((26.93, OUT), (31.1, OUT), by, top)
            for x in (26.93, 28.75):
                p.pedestal(x, OUT, y, y + .93, w=.27, seed=int(x), drops=('drop_far',))
                p.column(x, OUT, y + .93, by, r=.082, head='scroll', fine=False)
            for x in (28.4, 32.4):
                p.bowl(x, top, 4.7, fine=False, power=24)
    c.quad((26.93, top, -OUT), (31.05, top, -OUT), (31.05, top, OUT), (26.93, top, OUT), 'paint_white', light='map')
    c.quad((x0, top, -B), (26.93, top, -B), (26.93, top, B), (x0, top, B), 'paint_white', light='map')
    h.beam((26.93, -B), (26.93, B), by, top)
    p.bowl(26.1, top, 0, fine=False, power=24)
    c.box((30.98, 31.12), (top - .16, top + .236), (-OUT, OUT), OAK, bevel=.006, drop='z- z+')
    h.lay_floor([[(x0, -B), (WALL, -B), (WALL, B), (x0, B)]], y)
    pattern('C', y)


def holed_floor(y, B, vestibules):
    for s in (1, -1):
        h.lay_floor([[(h.X0, s * OUT), (WALL, s * OUT), (WALL, s * VZ), (h.X0, s * VZ)], [(VX if vestibules else h.X0, s * VZ), (WALL, s * VZ), (WALL, s * B), (VX if vestibules else h.X0, s * B)]], y)
    h.lay_floor([[(h.X0, -OUT), (31.08, -OUT), (31.08, OUT), (h.X0, OUT)]], y)


def pattern(deck, y):
    """Dark border lines and stars let into the linoleum."""
    e = y + .0016
    B = SIDE[deck]
    x1, x2 = h.X0 + .42, WALL - .42
    V = VX + .42 if deck in ('boat', 'A') else x1
    corner = VZ - .42 if deck in ('boat', 'A') else B - .42
    b = B - .42
    seg = lambda a, q: np.linspace(a, q, max(2, round(math.dist(a, q) / .40) + 1))
    loop = [(x1, -corner), (x1, corner), (V, corner), (V, b), (x2, b), (x2, OUT + .42)]
    if deck == 'boat':
        inner = [(28.75 - .30, OUT + .42)]
        for s in (1, -1):
            P = [(x2, s * (OUT + .42)), (x2, s * b), (V, s * b)] + ([(V, s * corner)] if V != x1 else []) + [(x1, s * corner), (x1, 0)]
            for a, q in zip(P[:-1], P[1:]):
                h.ribbon(seg(a, q), .05, e)
            a = np.linspace(0, math.asin(2.40 / h.ARC[1]), 9)
            R = h.ARC[1] + .34
            curve = [(h.ARC[0] - R * math.cos(q), s * R * math.sin(q)) for q in a]
            curve = curve[:-1] + [(28.36, s * (2.40 + .35)), (28.36, s * (OUT + .42))] + [(x, s * (OUT + .42)) for x in np.arange(28.8, x2 + .01, .4)] + [(x2, s * (OUT + .42))]
            h.ribbon(curve, .05, e)
    else:
        for s in (1, -1):
            foot = [(fl.front(0, z) - .26, s * z) for z in np.linspace(0, 2.3, 7)] + [(30.55, s * 2.74), (30.72, s * 3.06), (30.86, s * (OUT + .42))]
            foot = list(c.curve([(a, b_, 0) for a, b_ in foot], 2)[:, :2]) + [(x, s * (OUT + .42)) for x in np.arange(31.2, x2, .4)] + [(x2, s * (OUT + .42))]
            h.ribbon(foot, .05, e)
            P = [(x2, s * (OUT + .42)), (x2, s * b), (V, s * b)] + ([(V, s * corner)] if V != x1 else []) + [(x1, s * corner), (x1, 0)]
            for a, q in zip(P[:-1], P[1:]):
                h.ribbon(seg(a, q), .05, e)
    # stars on every other tile of a grid laid from the middle of the hall
    t = .96
    for i in range(12):
        for j in range(-9, 10):
            if (i + j) % 2:
                continue
            x, z = x1 + .52 + i * t, j * t
            if x > x2 - .3 or abs(z) > b - .3:
                continue
            if V != x1 and x < V + .3 and abs(z) > corner - .3:
                continue
            if deck == 'boat':
                if abs(z) < OUT + .42 + .3 and x > 28.0 or (abs(z) < 2.9 and math.hypot(x - h.ARC[0], z) < h.ARC[1] + .34 + .3):
                    continue
            elif abs(z) < OUT + .42 + .3 and x > (fl.front(0, min(abs(z), 2.4)) - .26 - .3 if abs(z) < 2.7 else 30.4):
                continue
            if deck == 'C' and abs(z) > 4.5:
                continue
            h.star(x, z, e)


# ------------------------------------------------------------------ furniture

BLOCKS = []


def put(make, x, z, y, facing, w, d, tall):
    """Stands a piece of furniture made with its back at z = 0 and facing +z. facing: degrees, 0 = towards the bow, 90 = to port."""
    a = math.radians(facing)
    f = np.array([math.cos(a), 0, -math.sin(a)])
    r = np.cross((0, 1, 0), f)
    with c.frame((x, y, z), right=r):
        make()
    q = [np.array([x, 0, z]) + r * u + f * v for u, v in ((-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2, d))]
    BLOCKS.append(([(v[0], v[2]) for v in q], y, y + tall))


def stool():
    p.cushion((-.42, .42), (.44, .54), (.02, .40), 'cloth_blue', .012, 3)
    c.box((-.42, .42), (.39, .445), (.02, .40), 'wood_mahogany', bevel=.006, light='fine')
    for x in (-.36, .36):
        for z in (.07, .35):
            p.leg(x, z, .39)


def furnish_boat(y):
    B = SIDE['boat']
    put(p.piano, 34.05, -7.38, y, 225, 1.5, .70, 1.3)
    put(stool, 33.42, -6.78, y, 225, .84, .42, .55)
    put(p.sofa, 31.03, -B + .05, y, -90, 1.75, .8, .9)
    put(p.armchair, 29.2, -B + .05, y, -90, .8, .8, .9)
    put(p.sofa, 31.03, B - .05, y, 90, 1.75, .8, .9)
    put(p.armchair, 29.2, B - .05, y, 90, .8, .8, .9)
    put(p.heater, h.X0 + .03, -4.85, y, 0, .62, .15, .7)
    put(p.sofa, h.X0 + .05, 0, y, 0, 1.75, .8, .9)
    put(p.heater, 28.31, -B + .03, y, -90, .62, .15, .7)
    put(p.heater, 28.31, B - .03, y, 90, .62, .15, .7)


def furnish_a(y):
    B = SIDE['A']
    put(p.sofa, 32.9, -B + .05, y, -90, 1.75, .8, .9)
    put(p.sofa, 32.9, B - .05, y, 90, 1.75, .8, .9)
    put(p.sofa, h.X0 + .05, 0, y, 0, 1.75, .8, .9)
    put(p.armchair, h.X0 + .05, -2.1, y, 0, .8, .8, .9)
    put(p.heater, 28.31, -B + .03, y, -90, .62, .15, .7)
    put(p.heater, 28.31, B - .03, y, 90, .62, .15, .7)
    # the chart of the crossing, starboard side of the after wall
    with c.frame((h.X0 + .012, 1.62, 2.10), right=AFT_):
        w, q = .50, .35
        p.nest(p.rect(-w - .05, w + .05, -q - .05, q + .05), [(0, 0), (0, .022), (.006, .030), (.018, .032), (.032, .022), (.046, .016), (.050, .010)], 'wood_mahogany', light='fine', field=False)
        c.mesh([(-w, -q, .010), (w, -q, .010), (w, q, .010), (-w, q, .010)], [[0, 1, 2, 3]], 'dial_chart', uv=[(0, 0), (1, 0), (1, 1), (0, 1)], light='map')


def furnish_b(y):
    B = SIDE['B']
    put(p.sofa, 30.2, -B + .05, y, -90, 1.75, .8, .9)
    put(p.sofa, 30.2, B - .05, y, 90, 1.75, .8, .9)


# ------------------------------------------------------------------ all of it

def build():
    c.reset()
    BLOCKS.clear()
    materials()
    for f, fine, clock, above in ((UP, True, 'clock', 5.34), (MID, False, 'picture', UP), (LOW, None, 'picture2', MID)):
        p.GRADE[0] = {True: 2, False: 1, None: 0}[fine]
        fl.steps(f, fine)
        fl.rails(f, fine)
        fl.pedestal(f, fine, cherub=f is UP)
        h.clock_wall(f, above, clock)
    for g, deck in ((2, boat), (2, a_deck), (1, b_deck), (0, c_deck)):
        p.GRADE[0] = g
        deck()
    p.GRADE[0] = 2
    bend()


def bend():
    """Level decks to the ship's sheer."""
    lift = lambda x: A + sheer(x)
    for i, q in enumerate(c.PARTS):
        if q[5] == 'static':
            V = q[1].copy()
            V[:, 1] += lift(V[:, 0])
            c.PARTS[i] = (q[0], V, *q[2:])
    for n, m in c._nodes.items():
        if n != 'static':
            m[1, 3] += lift(m[0, 3])
    for l in c.LAMPS:
        l['at'] = l['at'] + [0, lift(l['at'][0]), 0]


# ------------------------------------------------------------------ what nobody can see

def eyes(d, step=.32):
    """Places a visitor's eyes can be, from the floors and what stands on them."""
    rng = np.random.default_rng(5)

    def inside(P, x, z, grow=0.0):
        P = np.asarray(P, float)
        Q = np.roll(P, -1, 0)
        a = (P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1]).sum()
        e = Q - P
        L = np.hypot(e[:, 0], e[:, 1])
        d_ = ((x[:, None] - P[:, 0]) * e[:, 1] - (z[:, None] - P[:, 1]) * e[:, 0]) / L * np.sign(a)           # outwards
        return (d_ <= grow).all(1)
    out = []
    for f in d['floors']:
        P = np.array(f['poly'])
        lo, hi = P.min(0), P.max(0)
        n = np.maximum(1, np.ceil((hi - lo) / step)).astype(int)
        x, z = [q.ravel() for q in np.meshgrid(*(lo[k] + (hi[k] - lo[k]) * (np.arange(n[k]) + .5) / n[k] for k in (0, 1)))]
        k, *_ = np.linalg.lstsq(np.column_stack([P, np.ones(len(P))]), np.array(f['y']), rcond=None)
        ok = inside(P, x, z)
        x, z = x[ok], z[ok]
        y = k[0] * x + k[1] * z + k[2]
        for b in d['blocks']:
            hit = inside(b['poly'], x, z, .16) & (b['y1'] > y + .3) & (b['y0'] < y + 1.7)
            x, z, y = x[~hit], z[~hit], y[~hit]
        out.append(np.column_stack([x, y + d['eye'] + rng.uniform(-.07, .07, len(x)), z]))
    out.append(np.array([[t['stand'][k] + (d['eye'] if k == 'y' else 0) for k in 'xyz'] for t in d['things']]))
    return np.concatenate(out)


def cull(d, near=110, far=170):
    """Leaves out every face that cannot be seen from anywhere one can stand. The answer is kept beside the carvings."""
    E = eyes(d)
    fixed = [i for i, q in enumerate(c.PARTS) if q[5] == 'static']
    h_ = hashlib.sha1(E.round(2).tobytes() + repr((near, far)).encode())
    for i in fixed:
        h_.update(np.round(c.PARTS[i][1], 4).astype(np.float32).tobytes())
        h_.update(np.array([v for f in c.PARTS[i][2] for v in f], np.int32).tobytes())
    store = p.CACHE / f'seen-{h_.hexdigest()[:12]}.npz'
    if store.exists():
        seen = np.load(store)['seen']
    else:
        V, F, owner = [], [], []
        at = 0
        for i in fixed:
            _, P, G, *_ = c.PARTS[i]
            V += [Vector(q) for q in P.tolist()]
            for f in G:
                F.append([k + at for k in f])
                owner.append(i)
            at += len(P)
        tree = BVHTree.FromPolygons(V, F, all_triangles=False)
        kd = KDTree(len(E))
        for i, q in enumerate(E):
            kd.insert(q, i)
        kd.balance()
        EV = [Vector(q) for q in E.tolist()]
        rng = random.Random(3)
        seen = np.zeros(len(F), np.int8)                                        # 1 from the front, 2 only from the back
        for k, f in enumerate(F):
            m = sum((V[i] for i in f), Vector()) / len(f)
            nor = Vector()
            for i in range(1, len(f) - 1):
                nor += (V[f[i]] - V[f[0]]).cross(V[f[i + 1]] - V[f[0]])
            tri = [(0, i, i + 1) for i in range(1, len(f) - 1)] if len(f) < 5 else tessellate_polygon([[V[i] for i in f]])
            if nor.length < 1e-12:
                continue
            nor.normalize()
            pick = [i for _, i, _ in kd.find_n(m, near)] + [rng.randrange(len(EV)) for _ in range(far)]
            rng.shuffle(pick)
            back = 0
            for i in pick:
                e = EV[i]
                side = nor.dot(e - m)
                if abs(side) < .004 or side < 0 and back:
                    continue
                a0, a1, a2 = rng.choice(tri)
                u, v = rng.random(), rng.random()
                if u + v > 1:
                    u, v = 1 - u, 1 - v
                q = V[f[a0]] * (1 - u - v) + V[f[a1]] * u + V[f[a2]] * v
                w = q - e
                L = w.length
                hit = tree.ray_cast(e, w / L, L - .0015)
                if hit[0] is None or hit[2] == k:
                    if side > 0:
                        seen[k] = 1
                        break
                    back = 1
            if not seen[k] and back:
                seen[k] = 2
        store.parent.mkdir(parents=True, exist_ok=True)
        for old in p.CACHE.glob('seen-*.npz'):
            old.unlink()
        np.savez_compressed(store, seen=seen)
    at, new, gone, wrong = 0, [], 0, collections.Counter()
    for i, q in enumerate(c.PARTS):
        if q[5] != 'static':
            new.append(q)
            continue
        mat, P, F, T, *rest = q
        s = seen[at:at + len(F)]
        at += len(F)
        for f, v in zip(F, s):
            if v == 2:
                wrong[mat, tuple(np.round(P[f[0]] - [0, A, 0], 1).tolist()), i] += len(f) - 2
        if s.all():
            new.append(q)
            continue
        gone += sum(len(f) - 2 for f, v in zip(F, s) if not v)
        if s.any():
            n = np.repeat(s > 0, [len(f) for f in F])
            new.append((mat, P, [f for f, v in zip(F, s) if v], None if T is None else np.asarray(T)[n], *rest))
    c.PARTS[:] = new
    print('[staircase]', len(E), 'places to stand;', gone, 'hidden triangles left out;', sum(wrong.values()), 'seen only from behind', flush=True)
    return wrong


VIEWS = {                                                                               # eye and target in level heights
    'foot': ((27.6, 1.65, .9), (33.5, 2.3, -.2), 62),
    'rau': None,
    'landing': ((34.6, 3.48, -.35), (28.5, 2.6, .6), 66),
    'clock': ((33.55, 3.48, .25), (35.1, 3.85, 0), 60),
    'gallery': ((29.2, 4.55, 4.3), (33.6, 3.7, -1.6), 66),
    'gallery_aft': ((26.4, 4.55, -2.2), (32.0, 4.4, .8), 68),
    'dome': ((29.5, 4.55, 3.8), (31.5, 6.2, -.8), 70),
    'port': ((29.0, 4.55, -4.6), (34.5, 4.1, -7.2), 66),
    'b_up': ((27.9, -1.07, 1.7), (33.2, .3, -.4), 66),
    'b_hall': ((33.0, -1.07, 5.4), (27.0, -1.3, 1.5), 66),
    'b_landing': ((33.7, .65, .3), (35.1, .6, 0), 62),
    'c_down': ((34.6, -2.12, .4), (29.0, -4.4, -.4), 66),
    'cherub': ((29.55, 1.65, .62), (30.46, 1.62, 0), 52),
    'rail': ((32.3, 4.4, 4.3), (31.9, 3.35, 3.05), 52),
    'a_side': ((29.5, 1.65, 4.6), (34.4, 1.5, 7.4), 66),
    'a_aft': ((30.0, 1.65, -4.7), (25.6, 1.4, -1.2), 66),
    'under': ((32.6, 1.65, 4.6), (33.6, .3, .8), 66),
}


def cameras():
    out = {}
    for n, v in VIEWS.items():
        if v:
            (e, t, f) = v
            out[n] = ((e[0], high(e[0], e[1]), e[2]), (t[0], high(t[0], t[1]), t[2]), f)
    return out


def data():
    """Where one can walk, what is in the way, and what there is to read about."""
    R = lambda v: round(float(v), 3)
    floors, blocks = [], []

    def floor(name, P, y):
        ys = y if isinstance(y, (list, tuple)) else [y] * len(P)
        floors.append({'id': name, 'poly': [[R(a), R(b)] for a, b in P], 'y': [R(high(a, q)) for (a, _), q in zip(P, ys)]})

    def block(P, y0, y1):
        x = sum(a for a, _ in P) / len(P)
        blocks.append({'poly': [[R(a), R(b)] for a, b in P], 'y0': R(high(x, y0)), 'y1': R(high(x, y1))})

    box = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    X0 = h.X0
    # the halls
    for deck in ('boat', 'A', 'B', 'C'):
        y, B = Y[deck], SIDE[deck]
        for s, n in ((1, 'starboard'), (-1, 'port')):
            floor(f'{deck}-{n}', box(X0, WALL, *sorted((s * OUT, s * VZ))), y)
            if B > VZ:
                floor(f'{deck}-{n}-side', box(VX if deck in ('boat', 'A') else X0, WALL, *sorted((s * (VZ - .15), s * B))), y)
        if deck == 'boat':
            arc = lambda z: h.ARC[0] - (h.ARC[1] + .09) * math.cos(math.asin(z / (h.ARC[1] + .09)))
            floor('boat-aft', box(X0, arc(0), -OUT - .15, OUT + .15), y)
            for s, n in ((1, 'starboard'), (-1, 'port')):
                zs = (.8, 1.5, 2.1, 2.45)
                for k in range(3):
                    a, b = zs[k], zs[k + 1]
                    floor(f'boat-curve-{n}-{k}', [(arc(0) - .2, s * a), (arc(a), s * a), (arc(b), s * b), (arc(0) - .2, s * b)], y)
                floor(f'boat-corner-{n}', box(arc(0) - .2, 28.66, *sorted((s * 2.40, s * (OUT + .15)))), y)
        else:
            floor(f'{deck}-aft', box(X0, 30.36, -OUT - .15, OUT + .15), y)
    # the flights
    for f, n in ((UP, 'A-boat'), (MID, 'B-A'), (LOW, 'C-B')):
        r = f.r
        floor(f'{n}-landing', box(33.28, WALL, -1.26, 1.26), f.land)
        for s, m in ((1, 'starboard'), (-1, 'port')):
            on = lambda x, z: f.low + r * ((x - fl.bow(max(0, (x - fl.AFT) / fl.GO), z) - fl.AFT) / fl.GO + .5)
            floor(f'{n}-{m}', [(30.27, s * .08), (30.27, s * 1.24), (33.36, s * 1.24), (33.36, s * .08)], [f.low + .5 * r, f.low + .5 * r, f.low + 11.5 * r, f.low + 11.5 * r])
            q = [(30.36, 1.20), (30.93, 2.40), (31.35, 1.90), (31.95, 1.56), (32.9, 1.34), (33.3, 1.20)]
            floor(f'{n}-{m}-sweep', [(a, s * b) for a, b in q], [on(a, b) for a, b in q])
            floor(f'{n}-{m}-side', box(33.42, WALL, *sorted((s * (fl.IN - .02), s * (OUT + .02)))), [f.land + r * (.5 if abs(z) < 2 else 6.5) for _, z in box(0, 1, *sorted((s * fl.IN, s * OUT)))])
            # balustrades: the sweep, the side flight, the newels
            L = fl.outer(f)
            for a, b in zip(np.linspace(0, L.L, 7)[:-1], np.linspace(0, L.L, 7)[1:]):
                P = [L.at(v, 0, d) for v, d in ((a, -.07), (b, -.07), (b, .07), (a, .07))]
                hs = [float(L.at(v)[1]) for v in (a, b)]
                block([(v[0], s * v[2]) for v in P], min(hs) - .15, max(hs) + .87)
            x, z = fl.NEWEL
            block(box(x - .16, x + .16, *sorted((s * (z - .16), s * (z + .16)))), f.low, f.low + 1.6)
            x, z = fl.TOP
            block(box(x - .12, x + .12, *sorted((s * (z - .12), s * (z + .12)))), f.land - .3, f.land + 1.45)
            block(box(33.25, 33.41, *sorted((s * 1.40, s * 2.2)))[:], f.side(1.4) + .0, f.side(2.2) + .87)
            block(box(33.25, 33.41, *sorted((s * 2.2, s * OUT)))[:], f.side(2.2) + .0, f.high + .95)
        for a, b in ((30.66, 31.5), (31.5, 32.4), (32.4, 33.36)):
            block(box(a, b, -.08, .08), f.mid(a) - .3, f.mid(b) + .87)
        block(box(30.20, 30.72, -.20, .20), f.low, f.low + (2.5 if f is UP else 1.06))
    # what stands round the openings
    for s in (1, -1):
        z = lambda a, b: sorted((s * a, s * b))
        y = Y['boat']
        block(box(28.64, 33.44, *z(2.94, 3.16)), y, y + .9)
        block(box(28.64, 28.86, *z(2.29, OUT)), y, y + 1.3)
        block(box(27.23, 27.46, *z(.98, 1.20)), y, y + 2.4)
        for x in (28.75, 31.33, 33.33):
            block(box(x - .12, x + .12, *z(OUT - .12, OUT + .12)), y, y + 2.4)
        for x, q in ((28.75, VZ), (31.47, VZ), (26.93, OUT - .04)):
            block(box(x - .17, x + .17, *z(q - .17, q + .17)), y, y + 2.4)
        for deck in ('A', 'B'):
            y = Y[deck]
            block(box(31.0, 31.60, *z(2.90, 3.21)), y, y + 2.4)
            block(box(31.02, 31.22, *z(2.65, 2.95)), y, y + .9)
            block(box(31.60, 33.44, *z(2.94, 3.16)), y, y + .9)
        for x, q in ((26.93, OUT), (28.75, OUT), (28.75, VZ), (31.47, VZ), (27.34, 1.10)):
            block(box(x - .17, x + .17, *z(q - .17, q + .17)), 0, 2.4)
        for y in (Y['B'], Y['C']):
            for x in (26.93, 28.75):
                block(box(x - .17, x + .17, *z(OUT - .17, OUT + .17)), y, y + 2.2)
    for P, y0, y1 in BLOCKS:
        block(P, y0, y1)

    def thing(name, at, r, stand, eye=1.65):
        x, y, z = stand
        dx, dy, dz = at[0] - x, at[1] - y - eye, at[2] - z
        return {'id': name, 'at': [R(at[0]), R(high(at[0], at[1])), R(at[2])], 'r': r,
                'stand': {'x': x, 'y': R(high(x, y)), 'z': z, 'yaw': round(math.degrees(math.atan2(-dz, dx))), 'pitch': round(math.degrees(math.atan2(dy, math.hypot(dx, dz))))}}

    b, a, w = Y['boat'], 0.0, MID.land
    things = [
        thing('clock', (34.98, 3.846, 0), .30, (33.95, UP.land, .42)),
        thing('cherub', (30.44, 1.75, 0), .35, (29.15, a, .55)),
        thing('balustrade', (30.04, b + .43, 3.05), .40, (30.04, b, 4.15)),
        thing('dome', (31.08, 6.45, 0), 1.0, (29.75, b, 4.35)),
        thing('piano', (34.05, b + .95, -7.38), .45, (32.75, b, -5.65)),
        thing('lifts', (35.08, 1.35, 4.37), .40, (33.75, a, 4.37)),
        thing('painting', (35.06, w + 1.02 + .46, 0), .40, (33.95, w, .42)),
        thing('chart', (h.X0 + .04, 1.62, 2.10), .35, (26.65, a, 2.10)),
        thing('linoleum', STAR_AT, .25, (STAR_AT[0] - .75, a, STAR_AT[2] + .45)),
        thing('deck_doors', (VX, b + 1.25, 7.38), .45, (28.75, b, 7.30)),
    ]
    exits = [{'id': 'officers', 'to': 'bridge', 'at': [R(WALL - .04), R(high(WALL, b + 1.2)), 3.61], 'r': .5},
             {'id': 'marconi', 'to': 'wireless', 'at': [R(WALL - .04), R(high(WALL, b + 1.2)), -3.61], 'r': .5}]
    lo = lambda q: R(high(30.2, q))
    bounds = [[[X0, WALL], [lo(p0), lo(p1)], [-B, B]] for p0, p1, B in ((a - .02, b - .02, 8.50), (b - .02, 7.05, 8.45), (Y['B'] - .02, a - .02, 8.30), (Y['C'] - .1, Y['B'] - .02, 6.30))]
    x, y, z = START[:3]
    return {'eye': 1.65, 'start': {'x': x, 'y': R(high(x, y)), 'z': z, 'yaw': START[3], 'pitch': START[4]}, 'bounds': bounds, 'floors': floors, 'blocks': blocks, 'things': things, 'exits': exits}


START = (26.95, 0.0, .50, 3, 14)
SIZE, SAMPLES, MARGIN = 2048, 900, 6                                                    # a margin of 3 makes the packing take minutes
STAR_AT = (h.X0 + .42 + .52 + 2 * .96, 0.0, 4 * .96)


def count():
    n = collections.Counter()
    for m, W, F, *_ in c.PARTS:
        n[m] += sum(len(f) - 2 for f in F)
    return n


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    build()
    d = data()
    wrong = cull(d)
    if a[:1] == ['--backs']:
        tot = collections.Counter()
        for (m, _, _), v in wrong.items():
            tot[m] += v
        print(dict(tot))
        for (m, at, _), v in sorted(wrong.items(), key=lambda q: -q[1]):
            if not m.startswith(('metal_iron', 'metal_gilt')):
                print(m, at, v)
        return
    n = count()
    print('[staircase]', sum(n.values()), 'triangles', dict(n.most_common()), flush=True)
    views = cameras()
    pick = lambda s: views if s == 'all' else {q: views[q] for q in s.split(',')}
    if a[:1] == ['--look']:
        c.preview('staircase', pick(a[2]), a[1], width=int(a[3]) if len(a) > 3 else 1280, samples=16)
    elif a[:1] == ['--faces']:                                                          # backs of faces in red
        for m in list(c.MATS.values()):
            m.image = m.emit = None
        keep = c._blender_materials

        def red():
            keep()
            for m in bpy.data.materials:
                t = m.node_tree
                end, bsdf = t.nodes['Material Output'], t.nodes['Principled BSDF']
                mix, geo, e = (t.nodes.new(k) for k in ('ShaderNodeMixShader', 'ShaderNodeNewGeometry', 'ShaderNodeEmission'))
                e.inputs[0].default_value = (1, 0, 0, 1)
                t.links.new(geo.outputs['Backfacing'], mix.inputs[0])
                t.links.new(bsdf.outputs[0], mix.inputs[1])
                t.links.new(e.outputs[0], mix.inputs[2])
                t.links.new(mix.outputs[0], end.inputs[0])
        c._blender_materials = red
        c.preview('staircase', pick(a[2]), a[1], width=int(a[3]) if len(a) > 3 else 1280, samples=8, exposure=-1.2)
    elif a[:1] == ['--draft']:
        c.finish('staircase', d, size=1024, samples=64, publish=False, work=a[1])
        if len(a) > 2:
            c.preview('staircase', pick(a[2]), a[1], mode='baked', work=a[1])
    elif a[:1] == ['--bake']:                                                           # the full bake into WORK, not published
        c.finish('staircase', d, size=int(a[2]), samples=int(a[3]), margin=MARGIN * int(a[2]) // SIZE, publish=False, work=a[1])
    elif not a:
        c.finish('staircase', d, size=SIZE, samples=SAMPLES, margin=MARGIN)


if __name__ == '__main__':
    main()
