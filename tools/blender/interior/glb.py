"""Minimal GLB writer: one node per group, one primitive per material."""
import json
import struct

import numpy as np


def write(path, nodes, materials):
    """nodes: {name: [(material, P, N, rgba8, index), ...]}; materials: {name: base colour}."""
    blob, views, acc = bytearray(), [], []
    names = list(materials)

    def add(a, target, kind, ctype, **kw):
        nonlocal blob
        while len(blob) % 4:
            blob += b'\0'
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target})
        acc.append({'bufferView': len(views) - 1, 'componentType': ctype, 'count': len(a), 'type': kind, **kw})
        blob += a.tobytes()
        return len(acc) - 1

    meshes, out = [], []
    for name, prims in nodes.items():
        pr = []
        for mat, P, N, C, I in prims:
            P, N = P.astype('<f4'), N.astype('<f4')
            at = {'POSITION': add(P, 34962, 'VEC3', 5126, min=P.min(0).tolist(), max=P.max(0).tolist()),
                  'NORMAL': add(N, 34962, 'VEC3', 5126),
                  'COLOR_0': add(C.astype('u1'), 34962, 'VEC4', 5121, normalized=True)}
            pr.append({'attributes': at, 'indices': add(I.reshape(-1).astype('<u4'), 34963, 'SCALAR', 5125), 'material': names.index(mat)})
        meshes.append({'name': name, 'primitives': pr})
        out.append({'name': name, 'mesh': len(meshes) - 1})
    while len(blob) % 4:
        blob += b'\0'
    doc = {'asset': {'version': '2.0', 'generator': 'titanic-0220 build_interior.py'}, 'scene': 0,
           'scenes': [{'nodes': list(range(len(out)))}], 'nodes': out, 'meshes': meshes, 'accessors': acc, 'bufferViews': views,
           'buffers': [{'byteLength': len(blob)}],
           'materials': [{'name': n, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [*materials[n], 1], 'metallicFactor': 0, 'roughnessFactor': .8}} for n in names]}
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)))
        f.write(struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
