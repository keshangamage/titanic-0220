"""Baked light, in Cycles, at the vertices.

Every welded vertex becomes a tiny probe triangle held just off the surface, so
corners buried in a neighbouring part do not turn black. Two bakes:
    occlusion   how open the point is (vertex colour r, g, b)
    lamps       light from the electric lamps in the layout, with one bounce (alpha)
"""
import math

import bpy
import numpy as np


def to_blender(P):
    return np.column_stack([P[:, 0], -P[:, 2], P[:, 1]])


def mesh(name, P, I, mat):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', to_blender(P).astype(np.float32).ravel())
    n = len(I)
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', I.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('loop_total', np.full(n, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _mat(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    o = t.nodes.new('ShaderNodeOutputMaterial')
    build(t, o)
    return m


def _probes(S, N):
    """One small triangle per vertex, facing its normal."""
    a = np.where(np.abs(N[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]])
    u = np.cross(a, N)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(N, u)
    c = S + N * .075                      # clear of panelling and trim fixed to the surface
    e = .004
    P = np.stack([c + u * e, c - u * e * .5 + v * e * .87, c - u * e * .5 - v * e * .87], 1).reshape(-1, 3)
    return P, np.arange(len(P)).reshape(-1, 3)


def bake(solid, S, N, lamps, samples=48, albedo=.55, device='GPU'):
    """solid: (P, I) of everything. Returns occlusion and lamp light per vertex."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'METAL'
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'METAL'
    sc.cycles.device = device
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 2
    sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.0

    def diff(t, o):
        b = t.nodes.new('ShaderNodeBsdfDiffuse')
        b.inputs['Color'].default_value = (albedo, albedo, albedo, 1)
        t.links.new(b.outputs[0], o.inputs[0])

    def occ(t, o):
        e = t.nodes.new('ShaderNodeEmission')
        near, far = t.nodes.new('ShaderNodeAmbientOcclusion'), t.nodes.new('ShaderNodeAmbientOcclusion')
        for n, dist in ((near, 1.1), (far, 9.0)):
            n.samples = 16
            n.inputs['Distance'].default_value = dist
        mix = t.nodes.new('ShaderNodeMath')
        mix.operation = 'MULTIPLY'
        pw = t.nodes.new('ShaderNodeMath')
        pw.operation = 'POWER'
        pw.inputs[1].default_value = .6
        t.links.new(near.outputs['AO'], pw.inputs[0])
        t.links.new(pw.outputs[0], mix.inputs[0])
        t.links.new(far.outputs['AO'], mix.inputs[1])
        t.links.new(mix.outputs[0], e.inputs['Color'])
        t.links.new(e.outputs[0], o.inputs[0])

    mesh('solid', *solid, _mat('solid', diff))
    P, I = _probes(S, N)
    pm = _mat('probe', occ)
    ob = mesh('probe', P, I, pm)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    at = ob.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    ob.data.color_attributes.active_color = at
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    buf = np.zeros(len(P) * 4, np.float32)

    def read():
        at_ = ob.data.color_attributes['Col']
        at_.data.foreach_get('color', buf)
        return buf.reshape(-1, 3, 4)[..., :3].mean((1, 2)).copy()

    sc.cycles.samples = max(4, samples // 12)
    bpy.ops.object.bake(type='EMIT', target='VERTEX_COLORS')
    ao = read()
    if not lamps:
        return ao, np.zeros_like(ao)
    ob.data.materials[0] = _mat('white', lambda t, o: (lambda b: (b.inputs['Color'].default_value.__setitem__(slice(0, 3), (1, 1, 1)), t.links.new(b.outputs[0], o.inputs[0])))(t.nodes.new('ShaderNodeBsdfDiffuse')))
    for i, (x, y, z, room, power) in enumerate(lamps):
        L = bpy.data.lights.new(f'l{i}', 'POINT')
        L.energy = 60 * power
        L.shadow_soft_size = .12
        lo = bpy.data.objects.new(f'l{i}', L)
        lo.location = (x, -z, y)
        sc.collection.objects.link(lo)
    sc.cycles.samples = samples * 2
    b = sc.render.bake
    b.use_pass_direct = b.use_pass_indirect = True
    b.use_pass_color = False
    bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS', pass_filter={'DIRECT', 'INDIRECT'})
    return ao, read()
