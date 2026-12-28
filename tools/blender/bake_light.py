"""
Bakes the night light on the ship into one map on TEXCOORD_1.

  Blender --background --factory-startup --python tools/blender/bake_light.py -- --blend tools/blender/out/ship.blend \
      --out tools/blender/out --webp public/assets/ship-light.webp [--size 4096] [--samples 128] [--sky-samples 64]

R = sqrt(warm light / WHITE), G = sky visibility (ambient occlusion from the open sky), B = 0.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
LIT = ["hull", "superstructure", "funnel_1", "funnel_2", "funnel_3", "funnel_4", "fittings"]
# How strongly each lamp family shines, in watts. The boat deck was dim; nothing lights the bridge or forecastle.
LAMP_W = {"promenade": 46, "bulkhead": 26, "boat": 15, "poop": 15}
SPILL_W = 17                      # soft stray light round each funnel casing
STRIP = (.10, .72)                # R, G of the reserved rows, read by parts that have no chart of their own
WINDOW = 1.0                      # emission of a fully lit pane


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True); ap.add_argument("--out", required=True); ap.add_argument("--webp", required=True)
    ap.add_argument("--size", type=int, default=4096); ap.add_argument("--samples", type=int, default=128)
    ap.add_argument("--sky-samples", type=int, default=64); ap.add_argument("--quality", type=int, default=82)
    ap.add_argument("--white", type=float, default=0.0, help="linear value mapped to 1; 0 = 99th percentile of lit texels")
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1:])


def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"; p.get_devices()
    for d in p.devices:
        d.use = d.type == "METAL"
    if not any(d.use for d in p.devices):
        print("[bake] no Metal GPU, using the processor"); return "CPU"
    return "GPU"


def window_material():
    """Panes glow by kind: skylights and the dark bridge are held down; portholes vary a little."""
    m = bpy.data.materials["glass"]; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = bpy.data.objects["windows_mesh"].data.color_attributes[0].name
    sep = nt.nodes.new("ShaderNodeSeparateColor"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    L = nt.links.new
    L(at.outputs["Color"], sep.inputs[0]); L(sep.outputs[1], ramp.inputs[0])
    r = ramp.color_ramp; r.interpolation = "CONSTANT"
    stops = [(0, .5), (.55, .8), (.65, 1.0), (.75, .55), (.85, 0.0), (.95, .55)]
    r.elements[0].position = 0; r.elements[0].color = (stops[0][1],) * 3 + (1,)
    r.elements[1].position = stops[1][0]; r.elements[1].color = (stops[1][1],) * 3 + (1,)
    for pos, v in stops[2:]:
        e = r.elements.new(pos); e.color = (v, v, v, 1)
    k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = WINDOW * 3.2
    front = nt.nodes.new("ShaderNodeNewGeometry"); f = nt.nodes.new("ShaderNodeMath"); f.operation = "MULTIPLY_ADD"   # shine outwards only
    f.inputs[1].default_value = -1; f.inputs[2].default_value = 1; L(front.outputs["Backfacing"], f.inputs[0])
    kf = nt.nodes.new("ShaderNodeMath"); kf.operation = "MULTIPLY"; L(k.outputs[0], kf.inputs[0]); L(f.outputs[0], kf.inputs[1])
    L(ramp.outputs[0], k.inputs[0]); L(kf.outputs[0], em.inputs[1]); L(em.outputs[0], out.inputs[0])


def main():
    a = args(); t0 = time.time()
    atlas = (Path(a.blend).parent / "ship.atlas").read_text()          # read now: the model may be rebuilt while this runs
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = gpu()
    sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 4
    sc.cycles.sample_clamp_indirect = 4; sc.cycles.use_denoising = False
    for n in ("boat_30", "boat_cutter", "boat_collapsible"):
        bpy.data.objects[n + "_mesh"].hide_render = True
    for n in ("rigging", "stays_1", "stays_2", "stays_3", "stays_4"):
        bpy.data.objects[n + "_mesh"].hide_render = True
    # neutral greys: the map must hold light, not paint
    for m in bpy.data.materials:
        b = m.node_tree and m.node_tree.nodes.get("Principled BSDF")
        if b:
            b.inputs["Metallic"].default_value = 0; b.inputs["Roughness"].default_value = 1
            b.inputs["Specular IOR Level"].default_value = 0
            c = b.inputs["Base Color"].default_value; v = min(.72, .3 * c[0] + .6 * c[1] + .1 * c[2])
            b.inputs["Base Color"].default_value = (v, v, v, 1)
    window_material()
    lay = json.loads((Path(a.blend).parent / "ship-layout.json").read_text())
    for k, l in enumerate(lay["deckLamps"]):
        d = bpy.data.lights.new(f"lamp{k}", "POINT"); d.energy = LAMP_W[l["kind"]]; d.shadow_soft_size = .09
        o = bpy.data.objects.new(d.name, d); o.location = (l["x"], -l["z"], l["y"] - .12); sc.collection.objects.link(o)
    # A little stray light round the funnel casings, so the buff can just be made out. An artistic choice, not a record.
    for k, f in enumerate(lay["funnels"]):
        for x, z in ((4.6, 5.2), (4.6, -5.2), (-4.4, 5.4), (-4.4, -5.4)):
            d = bpy.data.lights.new(f"spill{k}{x}{z}", "POINT"); d.energy = SPILL_W; d.shadow_soft_size = .5
            o = bpy.data.objects.new(d.name, d); o.location = (f["x"] + x, -z, f["baseY"] + 1.0); sc.collection.objects.link(o)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
    img = bpy.data.images.new("bake", a.size, a.size, float_buffer=True, alpha=False); img.colorspace_settings.name = "Non-Color"
    objs = [bpy.data.objects[n + "_mesh"] for n in LIT]
    for m in {s.material for o in objs for s in o.material_slots}:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.nodes.active = t
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True); o.data.uv_layers.active = o.data.uv_layers["light"]
    bpy.context.view_layer.objects.active = objs[0]
    bk = sc.render.bake; bk.margin = 6; bk.use_clear = True; bk.margin_type = "EXTEND"

    def grab():
        v = np.empty(a.size * a.size * 4, np.float32); img.pixels.foreach_get(v)
        return v.reshape(a.size, a.size, 4)[..., :3].mean(-1)

    maps = {}
    # warm light, direct and bounced
    bg.inputs[1].default_value = 0
    sc.cycles.samples = a.samples
    bk.use_pass_direct = bk.use_pass_indirect = True; bk.use_pass_color = False
    bpy.ops.object.bake(type="DIFFUSE"); maps["warm"] = grab(); print(f"[bake] warm light {time.time() - t0:.0f} s", flush=True)
    # the open sky, nothing else; the black sea below reflects none
    for l in bpy.data.lights: l.energy = 0
    nt = bpy.data.materials["glass"].node_tree
    nt.nodes["Emission"].inputs[1].default_value = 0
    for k in list(nt.nodes["Emission"].inputs[1].links): nt.links.remove(k)
    g = w.node_tree; geo = g.nodes.new("ShaderNodeNewGeometry"); xyz = g.nodes.new("ShaderNodeSeparateXYZ"); st = g.nodes.new("ShaderNodeMath")
    st.operation = "LESS_THAN"; st.inputs[1].default_value = 0.0            # Incoming points back at the viewer: down for sky rays
    g.links.new(geo.outputs["Incoming"], xyz.inputs[0]); g.links.new(xyz.outputs[2], st.inputs[0]); g.links.new(st.outputs[0], bg.inputs[1])
    bg.inputs[0].default_value = (1, 1, 1, 1)
    sc.cycles.samples = a.sky_samples; sc.cycles.diffuse_bounces = 1
    bpy.ops.object.bake(type="DIFFUSE"); maps["sky"] = grab(); print(f"[bake] sky {time.time() - t0:.0f} s", flush=True)
    np.savez(Path(a.out) / "light_raw.npz", **maps)
    encode(a, maps)
    (Path(a.out) / "light.atlas").write_text(atlas)
    print(f"[bake] done in {time.time() - t0:.0f} s")


def denoise(rgb):
    """Intel Open Image Denoise through the compositor."""
    n = rgb.shape[0]
    im = bpy.data.images.new("dn_in", n, n, float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.dstack([rgb, np.ones((n, n), np.float32)]).astype(np.float32).ravel()); im.update()
    src = Path(bpy.app.tempdir) / "dn_in.exr"; im.filepath_raw = str(src); im.file_format = "OPEN_EXR"; im.save()
    dst = Path(bpy.app.tempdir) / "dn_out.exr"
    sc = bpy.data.scenes.new("dn"); sc.render.resolution_x = sc.render.resolution_y = n; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Raw"
    ng = bpy.data.node_groups.new("dn", "CompositorNodeTree"); sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    i = ng.nodes.new("CompositorNodeImage"); i.image = bpy.data.images.load(str(src)); i.image.colorspace_settings.name = "Non-Color"
    d = ng.nodes.new("CompositorNodeDenoise"); o = ng.nodes.new("NodeGroupOutput")
    ng.links.new(i.outputs[0], d.inputs[0]); ng.links.new(d.outputs[0], o.inputs[0])
    sc.render.use_compositing = True
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"; sc.render.filepath = str(dst)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(str(dst)); r.colorspace_settings.name = "Non-Color"
    v = np.empty(n * n * 4, np.float32); r.pixels.foreach_get(v)
    return v.reshape(n, n, 4)[..., :3]


def encode(a, maps):
    warm, sky = np.maximum(maps["warm"], 0), np.clip(maps["sky"], 0, 1)
    dn = denoise(np.dstack([np.sqrt(np.minimum(warm, 40)), sky, sky]))
    print(f"[bake] denoise changed the mean by {abs(float((dn[..., 0] ** 2).mean()) - float(warm.mean())):.4f} of {float(warm.mean()):.4f}")
    w = np.maximum(dn[..., 0], 0) ** 2
    lit = w[w > .002]
    white = a.white or float(np.percentile(lit, 99.0))
    R = np.sqrt(np.clip(w / white, 0, 1)); G = np.clip(dn[..., 1], 0, 1)
    G = np.clip(G / max(float(np.percentile(G[G > .01], 99.5)), .01), 0, 1)
    for rows in (slice(0, 8), slice(a.size - 4, None)):
        R[rows], G[rows] = STRIP
    out = np.dstack([R, G, 0 * R, np.ones_like(R)]).astype(np.float32)
    im = bpy.data.images.new("out", a.size, a.size, alpha=False); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(out.ravel()); im.update()
    sc = bpy.data.scenes[0]; sc.view_settings.view_transform = "Raw"
    im.filepath_raw = a.webp; im.file_format = "WEBP"; im.save(quality=a.quality)
    im.filepath_raw = str(Path(a.out) / "ship-light.png"); im.file_format = "PNG"; im.save()
    print(f"[bake] white point {white:.3f}; R mean {R.mean():.3f}, G mean {G.mean():.3f}; {Path(a.webp).stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc(); sys.exit(1)
