"""
RMS Titanic, exterior, 14 April 1912. Run headless:

  Blender --background --factory-startup --python tools/blender/build_ship.py -- [--out tools/blender/out]

Writes ship.raw.glb, ship.blend, ship-layout.json and ship.atlas (a fingerprint of the light-map packing) to --out.
tools/build-assets.sh compresses the GLB, runs the light bake and publishes the matching set.
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import bpy                                                                # noqa: E402
import numpy as np                                                        # noqa: E402

from ship import boats, funnels, gear, geo as g, hull, rig, upper, windows  # noqa: E402
from ship.dims import *                                                   # noqa: E402,F403

# Preview colours only (docs/research/ship-geometry.md, section 11). The browser swaps in its own shaders by name.
MATERIALS = {
    "hull_black": ("#14161A", .45, 0), "hull_red": ("#6E2A20", .7, 0), "hull_gold": ("#E3A72F", .5, 0), "white": ("#E9E6DC", .55, 0),
    "deck_wood": ("#C4A877", .75, 0), "deck_steel": ("#7E878B", .7, 0), "funnel_buff": ("#C9935A", .6, 0), "funnel_black": ("#17171A", .5, 0),
    "wood": ("#8A5A32", .55, 0), "metal_dark": ("#2A2C2F", .5, .6), "metal_grey": ("#8D9396", .5, .6), "brass": ("#B08D4A", .3, 1),
    "bronze": ("#8A6A35", .35, 1), "rope": ("#9A9D9E", .7, 0), "canvas": ("#CFC8B4", .85, 0), "glass": ("#FFD9A0", .3, 0),
}
LIGHT_NODES = {"hull", "superstructure", "funnel_1", "funnel_2", "funnel_3", "funnel_4", "fittings"}


def lin(h):
    c = [int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


def materials():
    out = {}
    for n, (h, rough, metal) in MATERIALS.items():
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*lin(h), 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        m.diffuse_color = (*lin(h), 1)
        out[n] = m
    return out


def lamps():
    """Lit lamps. None on the forecastle, in the forward well or before the bridge: that area was kept dark.
    Spacing is an estimate; no lamp plan is known to survive."""
    out = []
    add = lambda x, yy, z, kind: out.append({"x": round(float(x), 2), "y": round(float(yy), 2), "z": round(float(z), 2), "kind": kind})
    for s in (1, -1):
        for x in np.arange(-73.5, 61, 5.64):                               # A-deck promenade ceiling
            add(x, y("boat", x, -.36), s * (float(plate(x)) - 2.2), "promenade")
        for x in np.arange(-88, -70, 5.6):                                 # B-deck promenade aft
            add(x, y("A", x, -.3), s * (float(plate(x)) - 2.1), "promenade")
        for x, z in ((-91.8, 4.0),):                                       # over the after well
            add(x, y("B", x, -.34), s * z, "bulkhead")
        for x, z in ((57.0, 7.0), (47.2, 7.0), (37.6, 7.0), (30.0, 8.7), (-32.4, 6.9), (-70.8, 3.4)):    # boat-deck houses, dim
            add(x, y("boat", x, 2.35), s * (z + .16), "boat")
        for x, z in ((12.2, 8.7), (22.0, 8.7), (-18.4, 7.1)):
            add(x, y("boat", x, 2.35), (z if s > 0 else -3.1 if x > 0 else -6.0) + .16 * s, "boat")
        add(-50.0, y("boat", -50, 2.35), s * 3.26, "boat")
        add(-79.25, y("A", -79.2, 2.3), s * 5.4, "bulkhead")
        add(POOP + .16, y("C", POOP, 2.3), s * 5.8, "bulkhead")
        add(-117.4, y("B", -117.4, 2.0), s * 1.85, "poop")
        add(-126.6, y("B", -126.6, 2.5), s * 6.0, "poop")
    return out


def layout(lm):
    r3 = lambda v: round(float(v), 3)
    boats_ = []
    for num, bx in BOATS.items():
        for s in (1, -1):
            cut = num == 1
            idn = str(num if s > 0 else num + 1)
            boats_.append({"id": idn, "kind": "boat_cutter" if cut else "boat_30", "side": "starboard" if s > 0 else "port",
                           "x": bx, "y": r3(y("boat", bx, .35 if cut else BOAT_KEEL + .06)), "z": r3(s * (CUTTER_Z if cut else BOAT_Z)),
                           "swungOut": cut, "davits": gear.DAVITS[idn]})
    for idn, s, x, z, yy in (("A", 1, 53.9, 5.3, 3.34), ("B", -1, 53.9, 5.3, 3.34), ("C", 1, 59.4, 11.3, .3), ("D", -1, 59.4, 11.3, .3)):
        boats_.append({"id": idn, "kind": "boat_collapsible", "side": "starboard" if s > 0 else "port", "x": x, "y": r3(y("boat", x, yy)), "z": s * z,
                       "swungOut": False, "davits": gear.DAVITS["1" if s > 0 else "2"]})
    order = {str(k): k for k in range(1, 17)} | {"A": 17, "B": 18, "C": 19, "D": 20}
    boats_.sort(key=lambda b: order[b["id"]])
    fun = []
    for k in range(4):
        top = funnels.at(k, 0, 0, funnels.LEN)
        fun.append({"x": FUNNEL_X[k], "baseY": FUNNEL_BASE, "topY": r3(top[1]), "topX": r3(top[0]), "rakeDeg": r3(math.degrees(math.atan(RAKE))),
                    "length": FUNNEL_LEN, "width": FUNNEL_WID, "blackFromY": r3(funnels.at(k, 0, 0, funnels.LEN - FUNNEL_BLACK)[1])})
    pipes = []
    for k in range(3):
        for ang, off, top in ((0, .42, funnels.LEN - 2.6), (180, .4, funnels.LEN - 3.9)):
            p = funnels.at(k, *funnels.skin(ang, off), top)
            pipes.append({"x": r3(p[0]), "y": r3(p[1]), "z": 0, "funnel": k + 1})
    mast = lambda n, m: {"name": n, "x": m[0], "baseY": m[1], "topX": m[2], "topY": m[3], "rakeDeg": r3(math.degrees(math.atan((m[0] - m[2]) / (m[3] - m[1]))))}
    xw = (WELL_F[0] + WELL_F[1]) / 2
    return {
        "bridgeEye": {"x": 71.0, "y": 31.1, "z": 0},
        "crowsNest": {"x": NEST[0], "y": NEST[1], "eyeY": 38.0},
        "funnels": fun, "steamPipes": pipes, "masts": [mast("fore", FORE), mast("main", MAIN)], "aerial": rig.AERIAL,
        "boats": boats_, "deckLamps": lm,
        "navLights": [{"name": "port", "x": 69.3, "y": r3(y("boat", 69, .75)), "z": -14.72, "color": "red", "arcDeg": 112.5},
                      {"name": "starboard", "x": 69.3, "y": r3(y("boat", 69, .75)), "z": 14.72, "color": "green", "arcDeg": 112.5},
                      {"name": "masthead", "x": 89.55, "y": 55.0, "z": 0, "color": "white", "arcDeg": 225},
                      {"name": "stern", "x": -138.15, "y": r3(y("B", -138, 1.2)), "z": 0, "color": "white", "arcDeg": 135}],
        "rocket": {"x": 66.2, "y": r3(y("boat", 66.2, 1.5)), "z": 13.2},
        "wellDeck": {"x0": WELL_F[0], "x1": WELL_F[1], "y": r3(y("C", xw)), "halfWidth": r3(hb(xw, y("C", xw)))},
        "aftWell": {"x0": WELL_A[0], "x1": AFT_END, "y": r3(y("C", -100)), "halfWidth": r3(hb(-100, y("C", -100)))},
        "hatches": [{"name": k, "x0": v[0], "x1": v[1], "halfWidth": v[2], "y": r3(y(v[3], (v[0] + v[1]) / 2))} for k, v in HATCHES.items()],
        "decks": [{"name": k, "y": v} for k, v in BASE.items()],
        "redTop": RED, "expansionJoints": list(JOINTS),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "out"))
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials()
    lm = lamps()
    for f in (hull.build, upper.build, funnels.build, lambda: gear.build(lm), boats.build, windows.build, rig.build):
        f()
    packing = g.pack()
    objs = g.build(mats, packing, LIGHT_NODES)
    (out / "ship.atlas").write_text(hashlib.sha256(b"".join(np.ascontiguousarray(p).tobytes() for p in packing)).hexdigest() + "\n")
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs.values())
    prims = sum(len(o.data.materials) for o in objs.values())
    print(f"[ship] {tris} triangles, {prims} primitives, {time.time() - t0:.1f} s")
    (out / "ship-layout.json").write_text(json.dumps(layout(lm), indent=1) + "\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "ship.blend"), compress=False)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(out / "ship.raw.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True,
                              export_tangents=False, export_texcoords=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_materials="EXPORT", export_animations=False, export_cameras=False, export_lights=False, export_extras=False,
                              export_morph=False, export_skins=False)
    print(f"[ship] done in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
