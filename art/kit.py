"""Shared Blender kit for the game's art: one light rig, one material family, one camera language.

Run any art script with a Python that has Blender as a module:  uv venv -p 3.13 .venv && uv pip install bpy pillow
"""
import math, random, sys
import bpy, bmesh
from mathutils import Vector, noise

def rgb(h, a=1.0):
    h = h.lstrip('#')
    def lin(c):
        c /= 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(lin(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (a,)

def reset(w=512, h=512, samples=48, transparent=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .03
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 5
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.film_transparent = transparent
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    s.view_settings.view_transform = 'Standard'
    w_ = bpy.data.worlds.new('w'); s.world = w_
    w_.use_nodes = True
    bg = w_.node_tree.nodes.get('Background') or w_.node_tree.nodes.new('ShaderNodeBackground')
    out = w_.node_tree.nodes.get('World Output') or w_.node_tree.nodes.new('ShaderNodeOutputWorld')
    w_.node_tree.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = rgb('#b9d3d6'); bg.inputs[1].default_value = .42
    return s

def world(color, strength):
    bg = bpy.context.scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = rgb(color); bg.inputs[1].default_value = strength

def area(loc, target, size, power, color, spec=1.0):
    d = bpy.data.lights.new('a', 'AREA'); d.size = size; d.energy = power; d.color = rgb(color)[:3]
    d.shape = 'DISK'
    o = bpy.data.objects.new('a', d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_glossy = bool(spec)
    return o

def rig(s=1.0, t=(0, 0, 1), shadow_rim=True):
    """Warm lantern light from the upper left, cool moonlight rim from behind on the right."""
    area((-3.2 * s, -4.2 * s, 5.2 * s), t, 2.6 * s, 330 * s * s, '#ffe3bd')
    rim = area((3.6 * s, 3.0 * s, 4.4 * s), t, 2.2 * s, 420 * s * s, '#a9d8ff'); rim.data.use_shadow = shadow_rim
    area((3.6 * s, -4.4 * s, 1.6 * s), t, 4.0 * s, 95 * s * s, '#ffd9c2', 0)

def camera(loc, target, ortho=None, lens=85):
    d = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ortho: d.type = 'ORTHO'; d.ortho_scale = ortho
    else: d.lens = lens
    bpy.context.scene.camera = o
    return o

_m = {}
def mat(color, rough=.8, sheen=.5, bump=.25, scale=38, metal=0, coat=0, mix=None, emit=0, trans=0, stretch=(1, 1, 1)):
    """Felted-wool / matte-clay material: soft sheen plus a fine fibre bump, with slight tone variation."""
    m = bpy.data.materials.new('m'); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    c = rgb(color)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = .45
    b.inputs['Transmission Weight'].default_value = trans
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    L.new(tc.outputs['Object'], mp.inputs[0])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale * .12; n.inputs['Detail'].default_value = 3
    L.new(mp.outputs[0], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); d = rgb(mix) if mix else tuple(x * (.92 if coat or metal else .74) for x in c[:3]) + (1,)
    r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .68
    r.color_ramp.elements[0].color = d; r.color_ramp.elements[1].color = c
    L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs['Base Color'])
    if bump:
        f = nt.nodes.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = scale; f.inputs['Detail'].default_value = 5
        L.new(mp.outputs[0], f.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .03
        L.new(f.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    return m

def put(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o

def ball(loc, scale, m, rot=(0, 0, 0), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3
    return put(smooth(o), m)

def box(loc, size, m, rot=(0, 0, 0), bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4; b.limit_method = 'NONE'
    return put(smooth(o), m)

def cyl(loc, r, h, m, rot=(0, 0, 0), r2=None, bevel=.02, seg=40):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; b.angle_limit = .6
    return put(smooth(o), m)

def ring(loc, R, r, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=64, minor_segments=20, location=loc, rotation=rot)
    return put(smooth(bpy.context.object), m)

def tube(pts, r, m, radii=None):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = min(4, len(pts))
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1); sp.points[i].radius = radii[i] if radii else 1
    o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    return o

def shape(pts, depth, m, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.05, res=5):
    """Extruded, bevelled flat outline in the XZ plane, facing the camera (-Y)."""
    cu = bpy.data.curves.new('s', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = depth / 2; cu.bevel_depth = bevel; cu.bevel_resolution = res
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = True
    for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], 0, 1)
    o = bpy.data.objects.new('s', cu); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (math.pi / 2 + rot[0], rot[1], rot[2]); o.data.materials.append(m)
    return o

def blob(parts, m, voxel=.035, it=6):
    """Fuse overlapping solids into one soft body."""
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True
    s = o.modifiers.new('s', 'SMOOTH'); s.iterations = it; s.factor = .6
    return put(o, m)

def lump(o, amt=.06, sc=1.6, seed=0):
    """Hand-made irregularity."""
    for v in o.data.vertices:
        n = noise.noise(Vector(v.co) * sc + Vector((seed * 7.1, seed * 3.3, seed)))
        v.co += v.normal * n * amt
    return o

def catcher(z=0):
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, z)); o = bpy.context.object; o.is_shadow_catcher = True
    return o

def render(path):
    bpy.context.scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)
