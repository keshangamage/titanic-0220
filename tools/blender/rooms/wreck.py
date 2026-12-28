"""Builds a room as it lies in the wreck: tools/build-assets.sh wreck [ID].

    blender --background --factory-startup --python-exit-code 1 --python tools/blender/rooms/wreck.py -- staircase [draft]

Writes public/assets/rooms/<id>-wreck.glb   one mesh. COLOR_0 = open sky, light thrown back from below the hovering lamp, kind, tip
       public/assets/rooms/<id>-wreck.bin   how far every point of the water is from the nearest solid, and the outline of 1912
       src/data/rooms/<id>-wreck.json       where one starts, what there is to see, where the lamp above hangs
See docs/ROOMS-CONTRACT.md, "The wreck".
"""
import importlib
import json
import math
import struct
import subprocess
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rooms import common as c                                                          # noqa: E402
from rooms import wreck_outline as o                                                   # noqa: E402
from rooms import wreck_kit as k                                                       # noqa: E402

OUT = c.ROOT / 'tools/blender/out/rooms'
CELL = .2


def triangles(parts):
    """All of it as triangles: (V, T)."""
    V, T, at = [], [], 0
    for _, P, F, *_ in parts:
        V.append(P)
        for f in F:
            T += [(f[0] + at, f[i] + at, f[i + 1] + at) for i in range(1, len(f) - 1)]
        at += len(P)
    return np.concatenate(V), np.array(T, int)


def bake(ob, lamp, samples):
    """How open each corner is, and how much light comes back to it from what the lamp above strikes."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = c._gpu()
    sc.cycles.use_adaptive_sampling = sc.cycles.use_denoising = False
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 5, 4
    sc.cycles.samples = samples
    P, N, inv = c._corners(ob)
    probe = c._probe(P, N, .010)
    at, to, angle = np.array(lamp['at'], float), np.array(lamp['to'], float), lamp['angle']
    d = bpy.data.lights.new('above', 'SPOT')
    d.energy, d.spot_size, d.spot_blend, d.shadow_soft_size = 30000, math.radians(angle), .5, .2
    o = bpy.data.objects.new('above', d)
    o.location = c.BL @ at
    o.rotation_euler = Vector(c.BL @ (to - at)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.light_settings.distance = 1.4
    bpy.context.view_layer.objects.active = probe
    bpy.ops.object.select_all(action='DESELECT')
    probe.select_set(True)

    def run(**opts):
        bpy.ops.object.bake(**opts, target='VERTEX_COLORS')
        v = np.empty(len(probe.data.loops) * 4, np.float32)
        probe.data.color_attributes['Col'].data.foreach_get('color', v)
        return v.reshape(-1, 3, 4)[..., :3].mean((1, 2))
    back = run(type='DIFFUSE', pass_filter={'INDIRECT'})
    ao = run(type='AO')
    bpy.data.objects.remove(probe)
    return ao, back, inv


def write(room, ob, ao, back, inv, slack):
    """One mesh, one material: what a point is made of travels with it."""
    top = max(float(np.percentile(back, 99)), 1e-6)
    cols = np.column_stack([np.sqrt(np.clip(ao, 0, 1)), np.sqrt(np.clip(back / top, 0, 1)), np.zeros(len(ao)), np.zeros(len(ao))]) * 255
    P, N, C, I, at = [], [], [], [], 0
    for mat, A, idx in c._primitives(ob, ('fine', inv, cols, cols)):
        q = A['COLOR_0'].copy()
        q[:, 2] = k.KINDS.index(mat) * 16 + 8
        q[:, 3] = np.clip(A['TEXCOORD_0'][:, 0], 0, 1) * 255
        P.append(A['POSITION'])
        N.append(A['NORMAL'])
        C.append(q)
        I.append(idx + at)
        at += len(q)
    prim = ('steel', {'POSITION': np.concatenate(P), 'NORMAL': np.concatenate(N), 'COLOR_0': np.concatenate(C)}, np.concatenate(I))
    raw = OUT / f'{room}-wreck.raw.glb'
    tris, _ = c._write_glb(raw, {'static': ([prim], np.eye(4))})
    # Corners that change nothing by more than this much are left out.
    less = OUT / f'{room}-wreck.less.glb'
    V = np.concatenate(P)
    subprocess.run(['npx', '--no-install', 'gltf-transform', 'simplify', str(raw), str(less), '--ratio', '0', '--error', f'{slack / float((V.max(0) - V.min(0)).max()):.6f}'],
                   cwd=c.ROOT, check=True, capture_output=True)
    glb = OUT / f'{room}-wreck.glb'
    subprocess.run(['npx', '--no-install', 'gltf-transform', 'meshopt', str(less), str(glb), '--level', 'medium', '--quantize-position', '16',
                    '--quantize-normal', '10', '--quantize-color', '8'], cwd=c.ROOT, check=True, capture_output=True)
    b = less.read_bytes()
    d = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    left = sum(d['accessors'][p['indices']]['count'] // 3 for m in d['meshes'] for p in m['primitives'])
    raw.unlink()
    less.unlink()
    print(f'[wreck] {tris} triangles, {left} after simplifying', flush=True)
    return left, glb


def field(V, T, box):
    """Distance to the nearest solid at every corner of a grid, in centimetres, 255 for anything further than 2.5 m."""
    tree = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(map(int, t)) for t in T])
    lo = np.array([min(b) for b in box], float)
    n = [int(math.ceil((max(b) - min(b)) / CELL)) + 1 for b in box]
    out = np.full(n, 255, np.uint8)
    for i in range(n[0]):
        for j in range(n[1]):
            for m in range(n[2]):
                hit = tree.find_nearest(Vector(lo + np.array([i, j, m]) * CELL), 2.55)
                if hit[3] is not None:
                    out[i, j, m] = min(254, round(hit[3] * 100))
    return lo, n, out, tree


def publish(room, lo, n, dist):
    """<id>-wreck.bin: length of a JSON header, the header, then the field and the lines."""
    src = OUT / f'{room}.raw.glb'
    if not src.exists():
        raise SystemExit(f'Build the room first: tools/build-assets.sh room {room}')
    lines, a, b = o.packed(*o.outline(src))
    head = json.dumps({'cell': CELL, 'min': [round(float(x), 3) for x in lo], 'size': n, 'lines': len(lines), 'from': [round(float(x), 4) for x in a], 'to': [round(float(x), 4) for x in b]}).encode()
    head += b' ' * (-(len(head) + 4) % 8)
    body = dist.tobytes()
    body += b'\0' * (-len(body) % 8)
    return struct.pack('<I', len(head)) + head + body + lines.tobytes(), len(lines)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    draft = 'draft' in args
    for room in [a for a in args if a != 'draft']:
        t0 = time.time()
        mod = importlib.import_module(f'rooms.wreck_{room}')
        c.reset()
        k.materials()
        data = mod.build()
        k.drips_done()
        parts = list(c.PARTS)
        V, T = triangles(parts)
        by = {}
        for p in parts:
            by[p[0]] = by.get(p[0], 0) + sum(len(f) - 2 for f in p[2])
        print(f'[wreck] {room}: {len(T)} triangles, {time.time() - t0:.0f} s', by, flush=True)
        objs = c._assemble()
        assert len(objs) == 1, list(objs)
        ob = next(iter(objs.values()))
        ao, back, inv = bake(ob, data['above'], 24 if draft else 128)
        print(f'[wreck] light {time.time() - t0:.0f} s', flush=True)
        tris, glb = write(room, ob, ao, back, inv, getattr(mod, 'SLACK', .005))
        lo, n, dist, tree = field(V, T, data['roam'])
        for x in [data['start'], *(t['stand'] for t in data['things'])]:              # nobody starts inside a wall
            hit = tree.find_nearest(Vector((x['x'], x['y'], x['z'])), 3)
            if hit[3] is not None and hit[3] < .34:
                print(f'[wreck] too near: {x} {hit[3]:.2f} m')
        for t in data['things']:
            hit = tree.find_nearest(Vector(t['at']), 3)
            if hit[3] is not None and hit[3] > t['r']:
                print(f'[wreck] nothing at {t["id"]}: nearest solid {hit[3]:.2f} m away')
        blob, lines = publish(room, lo, n, dist)
        out = c.ROOT / 'public/assets/rooms'
        (out / f'{room}-wreck.glb').write_bytes(glb.read_bytes())
        (out / f'{room}-wreck.bin').write_bytes(blob)
        (c.ROOT / f'src/data/rooms/{room}-wreck.json').write_text(json.dumps({'id': room, **data}, separators=(',', ':')))
        print('[wreck]', json.dumps({'room': room, 'triangles': tris, 'glb_mb': round(glb.stat().st_size / 1e6, 2), 'bin_mb': round(len(blob) / 1e6, 2),
                                     'lines': lines, 'field': n, 'seconds': round(time.time() - t0)}), flush=True)


main()
