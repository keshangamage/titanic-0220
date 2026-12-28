"""Quick look at the baked model. Run by build_interior.py or on its own:
    Blender -b --factory-startup --python preview.py -- baked.npz outdir view [view ...]
Colours only imitate the browser's; the shading there is its own.
"""
import math
import sys

import bpy
import numpy as np

HEX = {'cut': 0xd9cdb4, 'bulkhead': 0xf1e2bd, 'int_deck': 0x7c6a52, 'int_wall': 0x8d8272, 'int_white': 0xcfc6b4, 'int_wood': 0x7a4f2f, 'boiler': 0x5e5a55,
       'engine': 0x7f847f, 'pipe': 0x866d51, 'cargo': 0x7a6040, 'coal': 0x2a2b2f, 'brass': 0xc9a96f, 'torn': 0x3b3a39}
GAIN = {'boiler': 1.5, 'engine': 1.5, 'pipe': 1.3, 'cargo': .9, 'brass': 1.3, 'torn': .8}
COL = {m: tuple(((q / 255 + .055) / 1.055) ** 2.4 for q in (h >> 16, h >> 8 & 255, h & 255)) for m, h in HEX.items()}

# name: (centre x, centre y, width in metres, kind, extra)
VIEWS = {
    'full': (-4, 17, 285, 'ortho'), 'bow': (102, 14, 62, 'ortho'), 'fwdboil': (52, 14, 56, 'ortho'), 'midboil': (8, 14, 56, 'ortho'),
    'engines': (-40, 14, 56, 'ortho'), 'aft': (-86, 14, 62, 'ortho'), 'stern': (-117, 16, 50, 'ortho'),
    'stair': (32, 23, 22, 'persp'), 'boiler': (45, 7, 22, 'persp'), 'engine': (-38, 8, 26, 'persp'), 'turbine': (-60, 7, 24, 'persp'),
    'torn': (-23, 14, 40, 'side'), 'tornbow': (-23, 14, 40, 'side'),
    'hold': (93, 8, 26, 'persp'), 'dining': (0, 20, 30, 'persp'), 'crew': (108, 16, 26, 'persp'), 'break': (-23, 14, 34, 'persp'),
}


def lit(rgb, P, N, ao, lamp, mat):
    """The browser's shading (src/scene/interiorMaterials.ts), lamps on and no water."""
    if mat in ('cut', 'bulkhead'):
        c = rgb * np.array([[.36, .30, .22]]) * np.ones((len(P), 1))
    else:
        n = N * np.where(N[:, 2:] < 0, [[1, 1, -.4]], 1)
        q = np.array([.35, .75, .55]) / math.sqrt(.35 ** 2 + .75 ** 2 + .55 ** 2)
        key, fill = np.maximum(n @ q, 0), .5 + .5 * n[:, 2]
        g = GAIN.get(mat, 1.0)
        c = rgb * g * np.array([1, .70, .40]) * (lamp[:, None] ** 2) * .30
        c = c + rgb * g * np.array([1, .82, .62]) * ((.050 + .125 * key + .055 * fill) * ao * np.exp(P[:, 2] * .055))[:, None]
    c = np.clip(c, 0, None) * 1.9 / .6                            # exposure, then the ACES curve
    m1 = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]])
    m2 = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
    v = c @ m1.T
    v = (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .4329510) + .238081)
    return np.clip(v @ m2.T, 0, 1)


def scene(npz, out, views, res=1900, mode='lit'):
    sys.path.insert(0, __file__.rsplit('/', 2)[0])
    from interior.bake import mesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = np.load(npz, allow_pickle=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = 16
    sc.view_settings.view_transform = 'Standard'
    sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.012, .018, .028, 1)
    m = bpy.data.materials.new('v')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    o, e, a = (t.nodes.new(n) for n in ('ShaderNodeOutputMaterial', 'ShaderNodeEmission', 'ShaderNodeVertexColor'))
    a.layer_name = 'Col'
    t.links.new(a.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0])
    torn = any(v.startswith('torn') for v in views)
    for key in d['keys']:
        node, mat = key.split('|')
        P, N, C, I = (d[f'{key}|{q}'] for q in 'PNCI')
        if torn and node != 'break_core':
            continue
        if torn:                                                  # keep one half, roughly as shipMaterials.ts clips it
            c3 = P[I].mean(1)
            j = 4.5 * np.sin(c3[:, 1] * .55 + c3[:, 2] * .35) * np.cos(c3[:, 1] * .21 - c3[:, 2] * .4 + 1)
            I = I[(c3[:, 0] - (-22.9 - .22 * (c3[:, 1] - 12) + j)) * (1 if 'tornbow' in views else -1) > 0]
            if not len(I):
                continue
        ob = mesh(key, P, I, m)
        c = C.astype(float) / 255
        rgb = np.array(COL[mat])[None] * (1 if mode == 'lit' else 0) + (0 if mode == 'lit' else .8)
        L = lit(rgb, P, N, c[:, 0], c[:, 3], mat)
        if torn:                                                  # night sky and a little haze
            L = rgb * ((.35 + .4 * np.maximum(N @ np.array([.5 if 'torn' in views else -.5, .6, .4]), 0) + .2 * np.abs(N[:, 1])) * c[:, 0])[:, None] * 2.2
        at = ob.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        at.data.foreach_set('color', np.column_stack([L, np.ones(len(L))]).astype(np.float32).ravel())
        if node == 'break_core' and not torn:
            ob.hide_render = True
    for v in views:
        cx, cy, w, kind = VIEWS[v]
        cam = bpy.data.cameras.new(v)
        co = bpy.data.objects.new(v, cam)
        sc.collection.objects.link(co)
        cam.clip_end = 2000
        sc.render.resolution_x = res
        sc.render.resolution_y = int(res * (.23 if v == 'full' else .62))
        if kind == 'ortho':
            cam.type, cam.ortho_scale = 'ORTHO', w
            co.location, co.rotation_euler = (cx, -300, cy), (math.pi / 2, 0, 0)
        elif kind == 'side':                                      # looking into the open end
            import mathutils
            cam.angle = math.radians(38)
            co.location = (cx - (52 if v == 'tornbow' else -52), -34, cy + 9)
            co.rotation_euler = (mathutils.Vector((cx, 0, cy)) - co.location).to_track_quat('-Z', 'Y').to_euler()
        else:
            dist = w * 1.35
            cam.angle = 2 * math.atan(.5 / 1.35)
            yaw, pitch = math.radians(14), math.radians(7)
            co.location = (cx + dist * math.sin(yaw), -dist * math.cos(yaw) * math.cos(pitch), cy + dist * math.sin(pitch))
            co.rotation_euler = (math.pi / 2 - pitch, 0, yaw)
        sc.camera = co
        sc.render.filepath = f'{out}/{v}.png'
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    scene(a[0], a[1], a[2:])
