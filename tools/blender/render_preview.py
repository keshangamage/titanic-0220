"""
Quick looks at the built ship, for checking the model.

  Blender --background --factory-startup --python tools/blender/render_preview.py -- \
      --blend tools/blender/out/ship.blend --out DIR [--views stbd,bridge] [--mode day|night] [--light public/assets/ship-light.webp] [--width 1600]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
B = lambda p: Vector((p[0], -p[2], p[1]))

# name: (camera, target, vertical field of view or ("ortho", width), aspect)
VIEWS = {
    "stbd": ((0, 27, 400), (0, 27, 0), ("ortho", 282), 3.4), "port": ((0, 27, -400), (0, 27, 0), ("ortho", 282), 3.4),
    "top": ((0, 300, 0), (0, 0, 0), ("ortho", 282), 5.0),
    "bow": ((205, 16, 62), (70, 26, 0), 30, 1.78), "bowport": ((190, 40, -90), (60, 24, 0), 32, 1.78),
    "stern": ((-205, 22, 70), (-70, 24, 0), 30, 1.78), "sternlow": ((-172, 6, 26), (-125, 12, 0), 38, 1.6),
    "cobh": ((60, 14, 330), (0, 24, 0), 36, 2.6),
    "bridge": ((100, 37, 26), (66, 29, 0), 34, 1.6), "bridgetop": ((92, 52, -24), (52, 30, 0), 34, 1.6),
    "boatdeck": ((26, 38, 30), (48, 30, 6), 44, 1.7), "boatdeck2": ((-20, 42, 34), (-50, 30, 0), 44, 1.7), "mid": ((6, 46, 34), (-14, 30, 0), 44, 1.7),
    "deckwalk": ((34, 30.4, 10.4), (60, 30.4, 11.5), 50, 1.6), "prom": ((30, 24, 34), (14, 25, 14), 40, 1.7), "prom2": ((-52, 24, 36), (-40, 25, 14), 40, 1.7),
    "side": ((82, 22, 44), (74, 22, 10), 36, 1.6), "sideaft": ((-84, 24, 40), (-88, 23, 10), 40, 1.6),
    "fcsle": ((86, 40, 24), (110, 27, 0), 44, 1.6), "well": ((104, 37, 20), (82, 22, 0), 44, 1.6), "poop": ((-150, 38, 26), (-118, 26, 0), 42, 1.6),
    "aftwell": ((-122, 38, 24), (-94, 24, 0), 44, 1.6), "name": ((122, 26, 22), (116, 23.5, 3), 34, 1.6), "counter": ((-160, 20, 10), (-136, 20, 0), 30, 1.6),
    "screws": ((-150, 4, 24), (-124, 5, 0), 38, 1.6), "funnel": ((72, 42, 26), (53, 44, 0), 46, 1.2), "nest": ((103, 39, 9), (92.8, 37.4, 0), 34, 1.3),
    # matched to the Southampton photograph of 10 April 1912 (solved from the spacing of the funnels)
    "soton": ((275, 20, 151), (275 - 83.9, 20 + 6.4, 151 - 56.2), 18.1, 1.633),
    "eye": ((71, 31.1, 0), (90, 30.4, 0), 55, 1.78), "eyestbd": ((71, 31.1, 0), (74, 30.6, 9), 60, 1.78), "nesteye": ((92.6, 37.95, 0), (112, 33.5, 0), 55, 1.78),
    "sternname": ((-165, 13, 4), (-136, 21.5, 0), 26, 1.8), "bowname": ((150, 20, 34), (120, 22.5, 4), 22, 1.8), "fbase": ((66, 36, 15), (54, 33, 0), 50, 1.6),
    "water": ((40, 3, 70), (30, 24, 14), 46, 1.78), "davit": ((40, 33, 24), (34.5, 30, 14), 34, 1.6),
    "tele": ((67.9, 30.9, 1.9), (70.6, 29.8, 1.9), 60, 1.6), "hawse": ((142, 20, 22), (125, 20.6, 7), 24, 1.4),
    "boatside": ((34, 28.6, 22), (39, 29.6, 13), 40, 1.6),
    "boats": ((14, 8, 14), (0, 1, 0), 34, 1.8),
}


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=str(ROOT / "tools/blender/out/ship.blend"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--views", default="stbd,bow,stern")
    ap.add_argument("--mode", default="day")
    ap.add_argument("--light")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--no-boats", action="store_true")
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1:])


def place_boats(names):
    lay = json.loads((ROOT / "tools/blender/out/ship-layout.json").read_text())
    for b in lay["boats"]:
        me = bpy.data.objects[b["kind"] + "_mesh"].data
        o = bpy.data.objects.new("b" + b["id"], me)
        o.matrix_world = Matrix.Translation(B((b["x"], b["y"], b["z"])))
        bpy.context.collection.objects.link(o)
    for k, n in enumerate(("boat_30", "boat_cutter", "boat_collapsible")):
        bpy.data.objects[n + "_mesh"].hide_render = "boats" not in names
        bpy.data.objects[n].location = B((0, 0, (k - 1) * 4))


def night(light):
    """Window glow plus the baked map: close to what the browser shows."""
    img = bpy.data.images.load(light) if light else None
    if img:
        img.colorspace_settings.name = "Non-Color"
    for m in bpy.data.materials:
        nt = m.node_tree
        if not nt or "Principled BSDF" not in nt.nodes:
            continue
        b = nt.nodes["Principled BSDF"]
        if m.name == "glass":
            b.inputs["Emission Color"].default_value = (1, .6, .26, 1); b.inputs["Emission Strength"].default_value = 2.2
        elif img:
            uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "light"
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
            sep = nt.nodes.new("ShaderNodeSeparateColor"); sq = nt.nodes.new("ShaderNodeMath"); sq.operation = "MULTIPLY"
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1
            mix.inputs["A"].default_value = b.inputs["Base Color"].default_value; mix.inputs["B"].default_value = (1, .66, .34, 1)
            L = nt.links.new
            L(uv.outputs[0], t.inputs[0]); L(t.outputs[0], sep.inputs[0]); L(sep.outputs[0], sq.inputs[0]); L(sep.outputs[0], sq.inputs[1])
            L([s for s in mix.outputs if s.type == "RGBA"][0], b.inputs["Emission Color"])
            k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1.6
            L(sq.outputs[0], k.inputs[0]); L(k.outputs[0], b.inputs["Emission Strength"])


def panes():
    """Round portholes and framed windows, as the browser shades them."""
    m = bpy.data.materials["glass"]; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]; L = nt.links.new
    def math_(op, *v):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for k, q in enumerate(v):
            if isinstance(q, (int, float)): n.inputs[k].default_value = q
            else: L(q, n.inputs[k])
        return n.outputs[0]
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    s = nt.nodes.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], s.inputs[0])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Color"
    c = nt.nodes.new("ShaderNodeSeparateColor"); L(at.outputs["Color"], c.inputs[0])
    x, y = (math_("ABSOLUTE", math_("SUBTRACT", math_("MULTIPLY", s.outputs[k], 2.0), 1.0)) for k in (0, 1))
    rnd = math_("SQRT", math_("ADD", math_("MULTIPLY", x, x), math_("MULTIPLY", y, y)))
    k = math_("LESS_THAN", c.outputs[2], .25)
    shape = math_("ADD", math_("MULTIPLY", rnd, k), math_("MULTIPLY", math_("MAXIMUM", x, y), math_("SUBTRACT", 1.0, k)))
    frame = nt.nodes.new("ShaderNodeBsdfDiffuse"); frame.inputs[0].default_value = (.05, .035, .025, 1)
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    m1, m2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    L(math_("LESS_THAN", shape, .8), m1.inputs[0]); L(frame.outputs[0], m1.inputs[1]); L(b.outputs[0], m1.inputs[2])
    L(math_("LESS_THAN", shape, 1.0), m2.inputs[0]); L(clear.outputs[0], m2.inputs[1]); L(m1.outputs[0], m2.inputs[2]); L(m2.outputs[0], out.inputs[0])


def main():
    a = args()
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    names = [v for v in (VIEWS if a.views == "all" else a.views.split(","))]
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = a.samples
    sc.view_settings.view_transform = "Standard" if a.mode == "day" else "AgX"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    dark = a.mode == "night"
    bg.inputs[0].default_value = (.012, .02, .04, 1) if dark else (.62, .72, .85, 1)
    bg.inputs[1].default_value = .8 if dark else .75
    if not dark:
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 3.0; sun.data.angle = .02
        sun.rotation_euler = B((-.35, -.75, -.62)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(sun)
    else:
        night(a.light)
    panes()
    if not a.no_boats:
        place_boats(names)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_end = 3000
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for n in names:
        t = time.time()
        p, q, f, asp = VIEWS[n]
        cam.location = B(p)
        d = B(q) - B(p)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        if n == "top":
            cam.rotation_euler = (0, 0, 0)
        if n in ("port", "bowport"):
            for o in bpy.data.objects:
                if o.type == "LIGHT":
                    o.rotation_euler = B((-.35, -.75, .62)).to_track_quat("-Z", "Y").to_euler()
        else:
            for o in bpy.data.objects:
                if o.type == "LIGHT":
                    o.rotation_euler = B((-.35, -.75, -.62)).to_track_quat("-Z", "Y").to_euler()
        if isinstance(f, tuple):
            cam.data.type = "ORTHO"; cam.data.ortho_scale = f[1]
        else:
            cam.data.type = "PERSP"; cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(f)
        sc.render.resolution_x = a.width; sc.render.resolution_y = int(a.width / asp)
        sc.render.filepath = f"{a.out}/{n}.png"
        bpy.ops.render.render(write_still=True)
        print(f"[view] {n} {time.time() - t:.1f} s")


main()
