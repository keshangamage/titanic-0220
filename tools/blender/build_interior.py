"""
Build public/assets/interior.glb and src/data/interior-layout.json.

    Blender --background --factory-startup --python tools/blender/build_interior.py -- [options]
      --samples N    bake quality (default 96)
      --no-lamps     skip the lamp bake (quick geometry checks)
      --work DIR     keep intermediate files here (default: a temporary folder)
      --only-work    stop before touching the project's files

Everything is generated here: no downloaded models or textures. Geometry lives in
tools/blender/interior/, positions in interior/plan.py.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from interior import cargo, glb, kit, machinery, plan, rooms, shell, stairs  # noqa: E402

try:
    from interior import torn
except ImportError:
    torn = None

NODES = ('section', 'structure', 'machinery', 'cargo', 'rooms', 'break_core')
BASE = {'cut': (.82, .66, .42), 'bulkhead': (.62, .17, .09), 'int_deck': (.13, .09, .06), 'int_wall': (.10, .12, .13), 'int_white': (.62, .58, .49),
        'int_wood': (.16, .06, .025), 'boiler': (.035, .035, .04), 'engine': (.06, .09, .085), 'pipe': (.24, .21, .18), 'cargo': (.24, .13, .05),
        'coal': (.006, .006, .007), 'brass': (.62, .33, .07), 'torn': (.11, .045, .022)}

# Wood takes less of the orange lamplight, so rooms never outshine the water.
CALM = {'int_wood': .66}


def geometry():
    M = kit.Model()
    M.lamps = []
    for mod in (shell, machinery, cargo, rooms, stairs, torn):
        if mod:
            t = time.time()
            mod.build(M)
            print(f'  {mod.__name__:22s}{sum(M.count().values()):8d} triangles so far, {time.time() - t:.1f} s', flush=True)
    return M


def finish(M):
    """Trim to the port side and to the plating, then share vertices."""
    H = plan.hull
    out = {}
    for (node, mat), (P, N, V) in sorted(M.merged().items(), key=lambda q: (NODES.index(q[0][0]), q[0][1])):
        if node != 'break_core' and P[..., 2].max() > 1e-6:
            over = (P[..., 2] > 1e-6).any(1)
            print(f'  trimmed {over.sum()} triangles at the centreline in {node}/{mat}')
            keep = kit.clip_plane((P[over], N[over]), (0, 0, 1), 0.0)
            P = np.concatenate([P[~over], keep[0]])
            N = np.concatenate([N[~over], keep[1]])
            V = np.concatenate([V[~over], np.full((len(keep[0]), 3), float(V[over].mean()))])
        y = np.clip(P[..., 1], 0, H.TOP)
        x = np.clip(P[..., 0], H.stern_x(y) + .12, H.stem_x(y) - .12)
        moved = np.abs(x - P[..., 0]).max(1) > .02
        hb = H.half_breadth(x, y) - .01
        z = np.clip(P[..., 2], -hb, hb)
        out_ = (np.abs(z - P[..., 2]).max(1) > .02) | moved
        if out_.sum():
            q = P[out_].reshape(-1, 3)
            print(f'  pulled in {out_.sum()} triangles in {node}/{mat}: x {q[:, 0].min():.0f}..{q[:, 0].max():.0f}, y {q[:, 1].min():.1f}..{q[:, 1].max():.1f}, worst {np.abs(z - P[..., 2]).max():.2f} m')
        P = np.stack([x, P[..., 1], z], -1)
        area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
        ok = area > 1e-7
        out[(node, mat)] = kit.weld(P[ok], N[ok], V[ok])
    return out


def layout(M):
    f = lambda v: round(float(v), 2)
    deck = {k: v for k, v in plan.Y.items()}
    bulk = []
    for b in plan.BULKHEADS:
        s = plan.bulkhead_spans(b)
        bulk.append({'id': b[0], 'x': f(b[1]), 'topY': f(s[-1][1]), 'topX': f(s[-1][2]), 'deck': b[2]})
    boilers = [{'room': r, 'x': f(x), 'y': f(plan.BOILER_Y), 'z': f(z), 'length': plan.BOILER_L1 if single else plan.BOILER_L, 'doubleEnded': not single}
               for r, x, zs, single in plan.BOILER_ROOMS for z in sorted({q for v in zs for q in (v, -v)})]
    fires = []
    for r, x, zs, single in plan.BOILER_ROOMS:
        L = plan.BOILER_L1 if single else plan.BOILER_L
        for z in zs:
            for e in ((1,) if single else (-1, 1)):
                for dz, dyy in machinery.FURNACES:
                    if z + dz <= 0:
                        fires.append({'x': f(x + e * (L / 2 + .2)), 'y': f(plan.BOILER_Y + dyy), 'z': f(z + dz), 'room': f'br{r}'})
    return {
        'note': 'Written by tools/blender/build_interior.py. Ship frame, metres. Bulkheads are sourced; rooms and lamps are approximate.',
        'breakX': plan.BREAK_X, 'torn': list(plan.TORN),
        'decks': [{'id': k, 'y': f(v)} for k, v in deck.items()],
        'bulkheads': bulk,
        'compartments': [{'id': c[0], 'x0': f(c[1]), 'x1': f(c[2]), 'name': f'compartment.{c[0]}'} for c in plan.COMPARTMENTS],
        'boilers': boilers, 'furnaces': fires,
        'lamps': [{'x': f(a), 'y': f(b), 'z': f(c), 'room': n} for a, b, c, n, _ in M.lamps if n],
        'rooms': [{'deck': r[0], 'x0': f(r[1]), 'x1': f(r[2]), 'kind': r[5]} for r in plan.ROOMS],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--samples', type=int, default=96)
    ap.add_argument('--no-lamps', action='store_true')
    ap.add_argument('--work')
    ap.add_argument('--only-work', action='store_true')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    work = Path(a.work or tempfile.mkdtemp(prefix='interior-'))
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    M = geometry()
    W = finish(M)
    # break_core only exists after the breakup, so it must not shade the rest.
    keys = list(W)
    from interior import bake
    ao, lamp = {}, {}
    for group in ([q for q in keys if q[0] != 'break_core'], [q for q in keys if q[0] == 'break_core']):
        if not group:
            continue
        P = np.concatenate([W[q][0] for q in group])
        off = np.cumsum([0] + [len(W[q][0]) for q in group])
        I = np.concatenate([W[q][3] + o for q, o in zip(group, off)])
        S, N = (np.concatenate([W[q][j] for q in group]) for j in (4, 1))
        t = time.time()
        lamps = [] if a.no_lamps or group[0][0] == 'break_core' else M.lamps
        if group[0][0] == 'break_core':
            # Each half is seen on its own, so shade it as if the other had gone.
            off_, mid = P[:, 0] - torn.edge(P[:, 1]), P[I].mean(1)
            o_, l_ = np.ones(len(P)), np.zeros(len(P))
            for s in (-1, 1):
                mine, near = s * off_ >= 0, s * (mid[:, 0] - torn.edge(mid[:, 1])) > -.4
                o_[mine] = bake.bake((P, I[near]), S[mine], N[mine], [], a.samples)[0]
        else:
            o_, l_ = bake.bake((P, I), S, N, lamps, a.samples)
        print(f'  baked {len(P)} vertices, {len(I)} triangles, {len(lamps)} lamps in {time.time() - t:.1f} s', flush=True)
        for q, i, j in zip(group, off[:-1], off[1:]):
            ao[q], lamp[q] = o_[i:j], l_[i:j]
    # Lamplight ranges over a thousandfold; squeeze it so that no room burns out.
    ref = np.median(np.concatenate([lamp[q][lamp[q] > 1e-6] for q in keys if q[0] == 'rooms'])) * .85 if M.lamps and not a.no_lamps else 1
    nodes, save = {}, {'keys': np.array(['|'.join(q) for q in keys])}
    for q in keys:
        P, N, V, I, _ = W[q]
        v = np.clip(np.clip(ao[q], 0, 1) ** .85 * V, 0, 1)
        l = np.sqrt(lamp[q] / (lamp[q] + ref))
        if q[0] == 'rooms' and q[1] in CALM:
            l = l * CALM[q[1]]
        v, l = np.where(V > 1.9, 1, v), np.where(V > 1.9, 1, l)       # lamp globes themselves
        v, l = np.round(v * 85) / 85, np.round(l * 85) / 85           # a few levels fewer packs a good deal smaller
        # Red carries occlusion, alpha the square root of lamplight. Green and blue stay at
        # one: three equal channels would cost half a megabyte. break_core is plain grey.
        one = v if q[0] == 'break_core' else np.ones_like(v)
        C = np.round(np.column_stack([v, one, one, l if q[0] != 'break_core' else np.ones_like(v)]) * 255).astype(np.uint8)
        nodes.setdefault(q[0], []).append((q[1], P, N, C, I))
        for n, arr in zip('PNCI', (P, N, C, I)):
            save[f'{"|".join(q)}|{n}'] = arr
    np.savez(work / 'baked.npz', **save)
    raw = work / 'raw.glb'
    used = {q[1] for q in keys}
    glb.write(raw, {n: nodes[n] for n in NODES if n in nodes}, {k: BASE[k] for k in BASE if k in used})
    small = work / 'interior.glb'
    subprocess.run(['npx', 'gltf-transform', 'meshopt', str(raw), str(small), '--level', 'high', '--quantize-position', '16',
                    '--quantize-normal', '8', '--quantize-color', '8'], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    (work / 'interior-layout.json').write_text(json.dumps(layout(M), indent=1) + '\n')
    tris = sum(len(W[q][3]) for q in keys)
    for n in NODES:
        print(f'  {n:12s}' + ', '.join(f'{q[1]} {len(W[q][3])}' for q in keys if q[0] == n))
    print(f'{tris} triangles, {len(keys)} primitives, raw {raw.stat().st_size / 1e6:.2f} MB, packed {small.stat().st_size / 1e6:.2f} MB, {time.time() - t0:.0f} s')
    if not a.only_work:
        (ROOT / 'public/assets/interior.glb').write_bytes(small.read_bytes())
        (ROOT / 'src/data/interior-layout.json').write_text((work / 'interior-layout.json').read_text())
        print('published')


main()
