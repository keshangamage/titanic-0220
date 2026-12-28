"""The outline of a room as it was in 1912: its edges, followed over its own model and drawn as lines.

Needs numpy only. The lines are what a draughtsman would draw first: long edges
before short ones, and one line where a moulding has five side by side.
"""
import json
import struct

import numpy as np

SKIP = ('glass_', 'glow', 'dial_', 'cloth_', 'paint_seam')
FOLD = .234            # 1 - cos of the smallest fold that is drawn, 40 degrees
TURN = np.cos(np.radians(50))
SHORT = .16            # m; anything shorter says nothing
BEND = .006            # m; how far a line may stray from the edge it follows
CLOSE = .035           # m; how near a second line may run beside a first
MOST = 34000           # segments


def _turned(q, scale, move):
    x, y, z, w = q
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return r * np.asarray(scale, float), np.asarray(move, float)


def _parts(path):
    """Corners and triangles of every part of a plain .glb, in the frame of the ship."""
    b = path.read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    d, body = json.loads(b[20:20 + n]), b[28 + n:]

    def get(i):
        a = d['accessors'][i]
        v = d['bufferViews'][a['bufferView']]
        kind = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
        w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(body, kind, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    for node in d['nodes']:
        if 'mesh' not in node:
            continue
        m, at = _turned(node.get('rotation', (0, 0, 0, 1)), node.get('scale', (1, 1, 1)), node.get('translation', (0, 0, 0)))
        for p in d['meshes'][node['mesh']]['primitives']:
            if not d['materials'][p['material']]['name'].startswith(SKIP):
                yield get(p['attributes']['POSITION']) @ m.T + at, get(p['indices']).reshape(-1, 3).astype(np.int64)


def _edges(V, T):
    """Pairs of corners along folds and open edges."""
    _, first, to = np.unique(np.round(V * 2000).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    V, T = V[first], to.reshape(-1)[T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    if not len(T):
        return V, np.zeros((0, 2), np.int64)
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    key = E[:, 0] * len(V) + E[:, 1]
    order = np.argsort(key, kind='stable')
    key, owner = key[order], np.tile(np.arange(len(T)), 3)[order]
    start = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    two = np.diff(np.r_[start, len(key)]) >= 2
    fold = np.ones(len(start))
    fold[two] = 1 - np.einsum('ij,ij->i', N[owner[start[two]]], N[owner[start[two] + 1]])
    k = key[start[fold > FOLD]]
    return V, np.column_stack([k // len(V), k % len(V)])


def _chains(V, E):
    """Edges joined end to end wherever the line goes on without a corner."""
    D = V[E[:, 1]] - V[E[:, 0]]
    L = np.linalg.norm(D, axis=1)
    D = (D / np.maximum(L, 1e-9)[:, None]).tolist()
    at = {}
    ends = E.tolist()
    for i, (a, b) in enumerate(ends):
        at.setdefault(a, []).append(i)
        at.setdefault(b, []).append(i)
    used = bytearray(len(ends))
    for i in np.argsort(-L).tolist():
        if used[i]:
            continue
        used[i] = 1
        line = list(ends[i])
        for _ in range(2):
            d = D[i] if line[-1] == ends[i][1] else [-x for x in D[i]]
            while True:
                here, best, turn = line[-1], None, TURN
                for j in at[here]:
                    if not used[j]:
                        s = 1 if ends[j][0] == here else -1
                        c = s * (D[j][0] * d[0] + D[j][1] * d[1] + D[j][2] * d[2])
                        if c > turn:
                            best, turn, way = j, c, s
                if best is None:
                    break
                used[best] = 1
                d = [way * x for x in D[best]]
                line.append(ends[best][1] if way > 0 else ends[best][0])
            line.reverse()
        yield V[line]


def _simple(P):
    """The same line with as few corners as it can do with."""
    keep = np.zeros(len(P), bool)
    keep[[0, -1]] = True
    todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d, q = P[b] - P[a], P[a + 1:b] - P[a]
        t = np.clip(q @ d / max(float(d @ d), 1e-12), 0, 1)
        far = np.linalg.norm(q - t[:, None] * d, axis=1)
        i = int(far.argmax())
        if far[i] > BEND:
            keep[a + 1 + i] = True
            todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return P[keep]


def outline(path, most=MOST):
    """Segments (n, 2, 3) and how much each says (n), the longest lines first."""
    lines = []
    for V, T in _parts(path):
        for P in _chains(*_edges(V, T)):
            n = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
            if n > SHORT:
                lines.append((n, _simple(P)))
    lines.sort(key=lambda x: -x[0])
    taken, S, W = set(), [], []
    for n, P in lines:
        d = np.diff(P, axis=0)
        m = np.maximum(1, np.ceil(np.linalg.norm(d, axis=1) / (CLOSE * .5))).astype(int)
        i = np.repeat(np.arange(len(d)), m)
        t = (np.concatenate([np.arange(q) for q in m]) + .5) / m[i]
        Q = (P[i] + d[i] * t[:, None]) / CLOSE
        cells = set(map(tuple, np.floor(Q).astype(int).tolist()))
        if len(cells & taken) > .5 * len(cells):
            continue
        near = np.floor(Q[:, None] + np.array([[0, 0, 0], [.5, 0, 0], [-.5, 0, 0], [0, .5, 0], [0, -.5, 0], [0, 0, .5], [0, 0, -.5]])[None]).astype(int).reshape(-1, 3)
        taken |= set(map(tuple, near.tolist()))
        S.append(np.stack([P[:-1], P[1:]], 1))
        W.append(np.full(len(d), min(1, n / 1.2)))
        most -= len(d)
        if most <= 0:
            break
    return np.concatenate(S), np.concatenate(W)


def packed(S, W):
    """Corners as fractions of the box round them all, and the box."""
    a, b = S.reshape(-1, 3).min(0), S.reshape(-1, 3).max(0)
    q = np.round((S - a) / (b - a) * 65535)
    return np.concatenate([q, np.repeat(np.round(W * 65535)[:, None, None], 2, 1)], 2).astype('<u2'), a, b
