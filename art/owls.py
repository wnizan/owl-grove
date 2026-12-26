"""The 16 collectible owls: one character, the owl the game always had, sculpted with a big head, a joined face mask, wings that gesture and a small thing of its own.
   python art/owls.py OUT [ids] [poses] [size]
   poses: 0 standing, 1 the same with closed eyes, 2 cheering, 3 the head alone (the piece on the board), 4 the head with closed eyes
   Needs scikit-image next to bpy (the body is a distance field turned into a mesh)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from skimage.measure import marching_cubes
from kit import *

# b feathers, d darker back and wings, l lighter edge, f face and belly, i iris, x what it wears
OWLS = [
 dict(id=1, b='#94572c', d='#6d3b1b', l='#bd7f4c', f='#ffe9c6', i='#ff9a2b', x='scarf', c='#1f9d74'),
 dict(id=2, b='#d99b55', d='#b07335', l='#f0c288', f='#fff6e4', i='#7a4a20', x='bandana', c='#e0503f'),
 dict(id=3, b='#d3deea', d='#9fb4cc', l='#f2f7fc', f='#fbfdff', i='#ffb92e', x='scarf', c='#3f8fe0'),
 dict(id=4, b='#78828f', d='#545d69', l='#a3adb8', f='#f3eee4', i='#ffa22e', x='leaf', c='#6cbf3f'),
 dict(id=5, b='#dcb27a', d='#b58a50', l='#f3d6a6', f='#fff5e0', i='#f0a01a', x='bandana', c='#2a9db0'),
 dict(id=6, b='#64402a', d='#432917', l='#8d6245', f='#f1d9b4', i='#ff7f24', x='glasses', c='#e8b13a'),
 dict(id=7, b='#cc5a2c', d='#983c17', l='#e98a5b', f='#ffe7d0', i='#ffb42a', x='scarf', c='#f2c53a'),
 dict(id=8, b='#cda43e', d='#a07a21', l='#eccb70', f='#fff5d8', i='#e8742a', x='hat', c='#f3cf72'),
 dict(id=9, b='#25a294', d='#14766c', l='#62cabd', f='#eafbf5', i='#ffa82c', x='bow', c='#ff7a59'),
 dict(id=10, b='#8b6ddb', d='#6549b4', l='#b39cf0', f='#f8f2ff', i='#ffb92e', x='flower', c='#ffd35a'),
 dict(id=11, b='#ec76a5', d='#c44c7e', l='#f9a8c7', f='#fff2f7', i='#9a55cf', x='flower', c='#e23d5f'),
 dict(id=12, b='#5aa3ee', d='#3277c9', l='#97c8fb', f='#f5fbff', i='#ff9633', x='cloud', c='#ffffff'),
 dict(id=13, b='#2f4e9b', d='#1b3169', l='#5b7dc6', f='#dbe6fd', i='#3fd2ee', x='stars', c='#ffe07a'),
 dict(id=14, b='#ea5329', d='#b22d10', l='#ff8a4a', f='#ffedbd', i='#ffc22a', x='flame', c='#ffc62e'),
 dict(id=15, b='#f0b323', d='#c07f0d', l='#ffd866', f='#fff7d6', i='#c65a18', x='medal', c='#e0404f'),
 dict(id=16, b='#d9cdf6', d='#a893e0', l='#f3eeff', f='#fdfbff', i='#8a4fe8', x='crown', c='#ffc83a'),
]
C = np.array
def lin(h): return C(rgb(h)[:3])
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)

NECK = .98                            # the head turns around this height
EX, EZ, ER = .325, 1.41, .232         # eyes
def ell(p, c, r): q = p - C(c); r = C(r); a = np.linalg.norm(q / r, axis=-1); return a * (a - 1) / np.maximum(1e-6, np.linalg.norm(q / r ** 2, axis=-1))
def cone(p, a, b, r1, r2, flat=1.0):
    a, b = C(a), C(b); ba = b - a; q = p - a; h = np.clip(q @ ba / (ba @ ba), 0, 1); d = q - h[..., None] * ba; d = d * C([1, flat, 1]); return np.linalg.norm(d, axis=-1) - (r1 + (r2 - r1) * h)
def rot(t): c, s = math.cos(t), math.sin(t); return C([[c, 0, s], [0, 1, 0], [-s, 0, c]])

def head_f(p, o):
    d = ell(p, (0, 0, 1.42), (.86, .68, .58)); q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    k = 1.04 if o['x'] in ('glasses', 'flame') else 1
    d = smin(d, cone(q, (.50, .02, 1.72), (.80 * k ** .5, .02, 2.20 * k ** .7), .27, .035, 1.25), .13)
    e = np.minimum(1, mask_e(q[..., 0], p[..., 2])); return d - .035 * ss(1, .86, mask_e(q[..., 0], p[..., 2])) * (p[..., 1] < 0)
def body_f(p): return ell(p, (0, .02, .60), (.56, .46, .58))
def mask_e(ax, z): return smin(np.hypot((ax - .33) / 1.04, z - 1.385) / .41, np.hypot(ax, (z - 1.17) / .8) / .30, .25)

def wing_f(p, sx, pose):
    """an arm of three feathers; the feathers part at the tip"""
    q = p * C([sx, 1, 1])
    if pose == 2 and sx > 0:   # up in the air, waving
        s, e, tips, r = (.44, .0, .92), (.80, -.10, 1.02), ((1.08, -.14, 1.80), (1.31, -.17, 1.66), (1.43, -.18, 1.42), (1.38, -.16, 1.18)), .075
    elif pose == 2:            # on the hip
        s, e, tips, r = (.44, .0, .92), (.86, -.02, .72), ((.62, -.40, .52), (.56, -.42, .43), (.60, -.38, .33)), .08
    else: s, e, tips, r = (.45, .02, .94), (.63, -.06, .70), ((.60, -.26, .30), (.68, -.12, .27), (.72, .04, .33)), .085
    fl = 1.9 if pose == 2 and sx > 0 else 1.2; d = cone(q, s, e, .15, .19 if fl > 1.5 else .165, fl)
    f = None
    for t in tips: c = cone(q, e, t, .17 if fl > 1.5 else .135, r, fl); f = c if f is None else smin(f, c, .13 if fl > 1.5 else .035)
    return smin(d, f, .08)

def mesh(fn, lo, hi, n=150):
    lo, hi = C(lo, float), C(hi, float); st = (hi - lo).max() / n; ax = [np.arange(lo[i], hi[i] + st, st) for i in range(3)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1); v, f, nr, _ = marching_cubes(fn(g), 0, spacing=(st,) * 3); return v + lo, f[:, ::-1], fn
def normals(fn, v, h=.012):
    g = np.stack([fn(v + C(e) * h) - fn(v - C(e) * h) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1); return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9)

def colour(o, p, part, rng=None, pose=0):
    b, d, l, f = (lin(o[k]) for k in 'bdlf'); x, y, z = p.T; ax = np.abs(x); front = ss(.05, -.12, y); n = len(p)
    mix = lambda col, c, w: col + (c - col) * w[:, None]
    col = np.tile(b, (n, 1))
    if part == 'head':
        e = mask_e(ax, z); col = mix(col, l, ss(1.62, 1.98, z) * ss(.55, .2, ax) * .35); col = mix(col, d, ss(1.75, 2.15, z) * ss(.45, .62, ax) * .85); col = mix(col, d, ss(1.0, .82, z) * .35)
        if o['x'] == 'flame': col = mix(col, lin('#ffc62e'), ss(1.78, 2.12, z) * ss(.4, .6, ax))
        col = mix(col, d, ss(1.20, 1.06, e) * front * .55); col = mix(col, f, ss(1.035, .985, e) * front)
        col = mix(col, lin('#ff9a86'), ss(.17, .04, np.hypot(ax - .57, (z - 1.12) * 1.25)) * front * .55)
    elif part == 'body':
        e = np.hypot(x / .42, (z - .52) / .50); col = mix(col, d, ss(.25, 0, z) * .5); col = mix(col, f, ss(1.03, .97, e) * front)
        for r, (z0, xs) in enumerate(((.70, (-.13, .13)), (.53, (0, -.25, .25)), (.36, (-.13, .13)))):
            for x0 in xs: u = np.abs(x - x0); col = mix(col, d * .4 + b * .6, ss(.030, .018, np.abs(z - z0 - u * .62 + .03)) * ss(.095, .08, u) * front * .8)
    elif part == 'wing':
        t = np.hypot(ax - .80, z - 1.02) if pose == 2 and x.mean() > 0 else np.hypot(ax - .63, z - .74) + (z > .74) * -9
        col = mix(np.tile(d * .55 + b * .45, (n, 1)), d, ss(.12, .30, t) * .5); col = mix(col, l, ss(.42, .75, t) * .9 if pose == 2 and x.mean() > 0 else ss(.33, .43, t) * .55)
    return np.clip(col * (1 if rng is None else (1 + rng.normal(0, .05, n))[:, None]), 0, 1)

def velvet():
    m = bpy.data.materials.new('velvet'); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; L.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .75; b.inputs['Specular IOR Level'].default_value = .25; b.inputs['Sheen Weight'].default_value = .35; b.inputs['Sheen Roughness'].default_value = .4
    L.new(a.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .05; return m

def nap():
    m = bpy.data.materials.new('nap'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links; N = lambda k: nt.nodes.new('ShaderNode' + k)
    a, d, t, x, e, s, o = N('Attribute'), N('BsdfDiffuse'), N('BsdfTranslucent'), N('MixShader'), N('Emission'), N('AddShader'), N('OutputMaterial'); a.attribute_name = 'col'; x.inputs[0].default_value = .5; e.inputs[1].default_value = .07
    for q in (d, t, e): L.new(a.outputs['Color'], q.inputs[0])
    L.new(d.outputs[0], x.inputs[1]); L.new(t.outputs[0], x.inputs[2]); L.new(x.outputs[0], s.inputs[0]); L.new(e.outputs[0], s.inputs[1]); L.new(s.outputs[0], o.inputs[0]); return m

def solid(o, part, fn, lo, hi, m, rng, turn=None, pose=0, fuzz=.020, n=150, count=60000):
    v, f, _ = mesh(fn, lo, hi, n); nr = normals(fn, v); w = v if turn is None else turn(v)
    me = bpy.data.meshes.new(part); me.from_pydata(w.tolist(), [], f.tolist()); me.update(); ob = bpy.data.objects.new(part, me); bpy.context.collection.objects.link(ob); smooth(ob)
    c = colour(o, v, part, None, pose); a = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[c, np.ones(len(c))].reshape(-1).astype('f')); me.materials.append(m)
    # a very short nap: it softens the outline and catches the rim light, and is not seen as hair
    k = rng.integers(0, len(f), count); u = rng.random((count, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]; t = v[f[k]]
    p = t[:, 0] + (t[:, 1] - t[:, 0]) * u[:, :1] + (t[:, 2] - t[:, 0]) * u[:, 1:]; q = normals(fn, p); keep = np.ones(count, bool)
    if part == 'head': keep = ~((p[:, 1] < 0) & (np.hypot(np.abs(p[:, 0]) - EX, p[:, 2] - EZ) < ER * .97))
    p, q = p[keep], q[keep]; n_ = len(p); d = q + C([0, 0, -.55]) + rng.normal(0, .16, (n_, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; L_ = fuzz * (1 + rng.normal(0, .2, n_))[:, None]
    pts = np.stack([p, p + (q * .5 + d * .3) * L_, p + (q * .7 + d * .75) * L_], 1); col = colour(o, p, part, rng, pose)
    if turn is not None: pts = turn(pts.reshape(-1, 3)).reshape(-1, 3, 3)
    hc = bpy.data.hair_curves.new('h'); hc.add_curves([3] * n_); hc.attributes['position'].data.foreach_set('vector', pts.reshape(-1).astype('f'))
    (hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', (np.tile([1, .75, .25], n_) * .0052).astype('f'))
    a = hc.attributes.new('col', 'FLOAT_COLOR', 'CURVE'); a.data.foreach_set('color', np.c_[col, np.ones(n_)].reshape(-1).astype('f')); hob = bpy.data.objects.new('h', hc); bpy.context.collection.objects.link(hob); hc.materials.append(bpy.data.materials.get('nap') or nap()); hob.visible_shadow = False
    return ob

def surf(fn, x, z):
    """y of the front of a shape at x, z"""
    y = np.linspace(-1.2, .2, 500); d = fn(np.stack([np.full(500, x), y, np.full(500, z)], -1)); return float(y[np.argmax(d < 0)])

def eye(sx, o, hf):
    m = bpy.data.materials.new('eye'); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    g = nt.nodes.new('ShaderNodeTexCoord'); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'LENGTH'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 0)
    L.new(g.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], vm.inputs[0]); r = nt.nodes.new('ShaderNodeValToRGB'); L.new(vm.outputs['Value'], r.inputs[0]); c = lin(o['i']); e = r.color_ramp.elements
    e[0].position = 0; e[0].color = (*(c * .62), 1); e[1].position = .60; e[1].color = (*(c * .7), 1)
    for p, k in ((.86, c), (.90, c), (.94, lin('#3a1d0c')), (1, lin('#3a1d0c'))): n = e.new(p); n.color = (*k, 1)
    L.new(r.outputs[0], b.inputs['Base Color']); L.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .25; b.inputs['Roughness'].default_value = .35; b.inputs['Specular IOR Level'].default_value = .2
    return ball((sx * EX, surf(hf, EX, EZ) + .03, EZ), (ER, ER, .12), m, rot=(math.pi / 2, 0, sx * .16), seg=64)

def pupils(look=(0, 0)):
    k, w = mat('#170b05', bump=0, sheen=0, rough=.3), mat('#ffffff', emit=1.3, bump=0, sheen=0); r = []
    for sx in (-1, 1):
        y = -.80; x, z = sx * EX + look[0], EZ + look[1]; r += [ball((x, y, z), (.150, .02, .154), k, seg=48), ball((x - .055, y - .03, z + .065), (.058, .01, .058), w, seg=24), ball((x + .06, y - .03, z - .07), (.026, .01, .026), w, seg=16)]
    return r

def lids(o, happy, hf):
    lash = mat('#3a1d0c', bump=0, rough=.5, sheen=0); up = 1 if happy else -1; h = lambda c: C([int(c[i:i + 2], 16) for i in (1, 3, 5)]); v = '#%02x%02x%02x' % tuple(int(q) for q in h(o['f']) * .62 + h(o['l']) * .38); m = mat(v, bump=0, mix=v, rough=.8); r = []
    for sx in (-1, 1):
        y0 = surf(hf, EX, EZ); r.append(ball((sx * EX, y0 + .03, EZ), (ER, .115, ER), m, rot=(0, 0, sx * .16), seg=48))
        r.append(tube([(sx * EX + .165 * math.cos(a), y0 - .115 + .05 * abs(math.cos(a)), EZ - .05 * up + up * .10 * math.sin(a)) for a in [math.pi * k / 8 for k in range(9)]], .026, lash, [.6] + [1] * 7 + [.6]))
    return r

def beak(o, hf, smile):
    m = mat('#ff8a1f', rough=.35, sheen=0, bump=0, coat=.4, mix='#f27a12'); y0 = surf(hf, 0, 1.22); r = []
    if smile:
        r += [ball((0, y0 - .02, 1.115), (.115, .10, .105), mat('#8a2f22', bump=0, rough=.6, sheen=0)), ball((0, y0 - .075, 1.065), (.07, .06, .045), mat('#ff7f7a', bump=0, sheen=0))]
        r.append(tube([(-.10, y0 - .07, 1.10), (-.06, y0 - .10, 1.03), (0, y0 - .11, 1.01), (.06, y0 - .10, 1.03), (.10, y0 - .07, 1.10)], .028, m))
    r.append(blob([ball((0, y0 - .04, 1.25), (.125, .11, .085), m), ball((0, y0 - .10, 1.19), (.085, .085, .075), m), ball((0, y0 - .125, 1.13 if not smile else 1.15), (.04, .045, .05), m)], m, .012, 8)); return r

def torus_y(o, m, z, R, r, tilt=.12): x = ring((0, .0, z), R, r, m, rot=(tilt, 0, 0)); x.scale = (1, .86, 1.15); return x

def wear(o, hf, alone):
    """returns what belongs to the head; the rest stays on the body"""
    k, c = o['x'], o.get('c'); H = []
    cloth = lambda c: mat(c, bump=.55, scale=70, sheen=.6)
    if not alone:
        if k in ('scarf', 'cloud'):
            m = cloth(c)
            if k == 'cloud': [ball((.50 * math.cos(a), .42 * math.sin(a), .97 - .05 * math.sin(a)), (.15, .15, .13), m) for a in [i * math.pi / 7 for i in range(14)]]
            else:
                torus_y(o, m, .955, .455, .125); blob([ball((.20, -.52, .87), (.105, .09, .10), m), box((.25, -.555, .66), (.19, .07, .36), m, rot=(-.12, -.16, .1), bevel=.03)], m, .015, 4)
                for i in range(4): cyl((.225 + i * .048, -.585, .455), .016, .08, m, rot=(0, -.16, 0), bevel=0, seg=10)
        if k == 'bandana':
            m = cloth(c); torus_y(o, m, .97, .43, .075); shape([(-.36, .10), (.36, .10), (.05, -.30), (0, -.33), (-.05, -.30)], .03, m, loc=(0, -.50, .90), rot=(-.16, 0, 0), bevel=.03); w = mat('#ffffff', bump=0)
            for x, z in ((-.17, .88), (0, .88), (.17, .88), (-.08, .77), (.08, .77), (0, .67)): ball((x, -.555 + (z - .77) * .16, z), (.022, .012, .022), w, seg=12)
        if k == 'bow':
            m = cloth(c)
            for sx in (-1, 1): blob([ball((sx * .10, -.52, .95), (.08, .06, .06), m), ball((sx * .20, -.51, .95), (.10, .06, .115), m)], m, .015, 5)
            ball((0, -.56, .95), (.055, .05, .06), m)
        if k == 'medal':
            torus_y(o, cloth(c), .97, .43, .045); g = mat('#ffce45', metal=.6, rough=.25, sheen=0, bump=0); cyl((0, -.56, .66), .13, .05, g, rot=(math.pi / 2 - .1, 0, 0), bevel=.015)
            shape([((.075 if i % 2 == 0 else .034) * math.sin(i * math.pi / 5), (.075 if i % 2 == 0 else .034) * math.cos(i * math.pi / 5)) for i in range(10)], .02, mat('#fff3c0', metal=.3, rough=.3, bump=0), loc=(0, -.60, .66), bevel=.008); cyl((-.09, -.52, .84), .025, .22, cloth(c), rot=(0, -.42, 0), bevel=0); cyl((.09, -.52, .84), .025, .22, cloth(c), rot=(0, .42, 0), bevel=0)
    if k == 'leaf':
        m = mat(c, bump=.2, mix='#4c9a2a'); H += [shape([(0, 0), (.13, .06), (.20, .19), (.17, .34), (.05, .46), (-.02, .30), (-.05, .14)], .02, m, loc=(-.02, -.18, 1.93), rot=(-.35, .35, 0), bevel=.018), shape([(0, 0), (-.11, .03), (-.21, .12), (-.27, .25), (-.13, .22), (-.03, .12)], .02, mat('#8fd653', bump=.2, mix='#6cbf3f'), loc=(.0, -.20, 1.93), rot=(-.35, .1, 0), bevel=.018)]
    if k == 'flower':
        m = mat(c, bump=.1, sheen=.7); X, Z = .50, 1.83
        for j in range(5): a = j * 2 * math.pi / 5 + .3; H.append(ball((X + .105 * math.cos(a), -.46, Z + .105 * math.sin(a)), (.088, .05, .088), m, seg=24))
        H += [ball((X, -.51, Z), (.055, .04, .055), mat('#fff3c4' if c != '#ffd35a' else '#e2612f', bump=.2), seg=20), shape([(0, 0), (.09, .02), (.19, .12), (.10, .13), (.02, .08)], .015, mat('#4fae5a', bump=0), loc=(X + .10, -.42, Z - .10), bevel=.012)]
    if k == 'hat':
        m = mat(c, bump=.7, scale=60, mix='#d9ab45'); b = cyl((0, -.06, 1.93), .62, .06, m, rot=(.16, 0, 0), bevel=.025, seg=64); t = cyl((0, -.03, 2.08), .37, .30, m, r2=.30, rot=(.16, 0, 0), bevel=.07, seg=64); r = cyl((0, -.045, 2.0), .378, .09, mat('#e0503f', bump=.3), r2=.366, rot=(.16, 0, 0), bevel=.01, seg=64); H += [b, t, r]
    if k == 'glasses':
        m = mat(c, metal=.7, rough=.25, sheen=0, bump=0); H += [ring((sx * EX, -.80, EZ), .275, .024, m, rot=(math.pi / 2, 0, 0)) for sx in (-1, 1)]; H.append(tube([(-.075, -.80, 1.47), (0, -.82, 1.50), (.075, -.80, 1.47)], .02, m))
    if k == 'stars':
        g = mat(c, emit=.9, bump=0); P = [(-.13, 1.86, .075, hf), (.14, 1.80, .05, hf), (.02, 1.95, .035, hf)]
        for px, pz, r, fn in P: H.append(shape([((r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5), (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5)) for i in range(10)], .02, g, loc=(px, surf(fn, px, pz) - .03, pz), rot=(-.5, 0, 0), bevel=.014))
        if not alone: torus_y(o, cloth('#ffd45a'), .955, .45, .10)
    if k == 'crown':
        g = mat(c, metal=.6, rough=.28, sheen=0, bump=0); z0 = 1.99; H.append(cyl((0, -.05, z0), .27, .13, g, r2=.29, bevel=.03, seg=64))
        for j in range(6):
            a = j * math.pi / 3 - math.pi / 2; px, py = .265 * math.cos(a), .265 * math.sin(a) - .05; H += [cyl((px, py, z0 + .13), .115, .19, g, r2=.02, bevel=.01, seg=16), ball((px, py, z0 + .24), .045, g, seg=16)]
        H += [ball((x, -.33 + abs(x) * .28, z0), (.045, .03, .045), mat(q, rough=.2, sheen=0, bump=0), seg=20) for x, q in ((0, '#ff4d6d'), (-.15, '#39c2f0'), (.15, '#39c2f0'))]
        if not alone: torus_y(o, cloth('#a77bf0'), .955, .45, .10)
    return H

def owlet(o, pose=0):
    rng = np.random.default_rng(7); m = velvet(); alone = pose > 2; hf = lambda p: head_f(p, o); before = set(bpy.data.objects); tilt = -.13 if pose == 2 else 0; R = rot(tilt)
    turn = (lambda v: (v - C([0, 0, NECK])) @ R.T + C([0, 0, NECK])) if tilt else None
    solid(o, 'head', hf, (-1.15, -.85, .72), (1.15, .85, 2.55), m, rng, turn, count=100000)
    if not alone:
        solid(o, 'body', body_f, (-.65, -.6, -.05), (.65, .6, 1.25), m, rng, n=110, count=45000)
        for sx in (-1, 1): solid(o, 'wing', lambda p, sx=sx: wing_f(p, sx, pose), (-1.65 if sx < 0 else .1, -.75, .1), (-.1 if sx < 0 else 1.65, .35, 1.85), m, rng, None, pose, n=110, count=26000)
        f = mat('#ff8a1f', rough=.45, sheen=0, bump=0, coat=.2, mix='#f27a12')
        for sx in (-1, 1): blob([ball((sx * .24, -.20, .02), (.12, .16, .08), f)] + [ball((sx * .24 + k * .10, -.36 - .03 * (k == 0), -.005), (.062, .13, .062), f, rot=(0, 0, k * .28)) for k in (-1, 0, 1)], f, .015, 4)
    b4 = set(bpy.data.objects); eyes = []; happy = pose == 2
    if pose in (0, 3): eyes = [eye(sx, o, hf) for sx in (-1, 1)]
    elif pose == 2: [eye(sx, o, hf) for sx in (-1, 1)]; pupils((.0, .012))
    else: lids(o, False, hf)
    beak(o, hf, happy); mine = set(wear(o, hf, alone)); body = set()
    if tilt:
        new = [x for x in bpy.data.objects if x not in b4]; e = bpy.data.objects.new('turn', None); bpy.context.collection.objects.link(e); e.location = (0, 0, NECK); e.rotation_euler = (0, tilt, 0); bpy.context.view_layer.update()
        kept = {x.name for x in mine}
        for x in new:
            if x.location.z > 1.0 and x.name != 'turn' or x.name in kept or x.type == 'CURVE': x.parent = e; x.matrix_parent_inverse = __import__('mathutils').Matrix.Translation((0, 0, -NECK))
    return eyes

def light():
    world('#eef0f4', .60)
    area((-3.0, -4.8, 5.4), (0, 0, 1), 2.4, 330, '#fff0da'); area((3.2, 3.0, 4.0), (0, 0, 1.2), 2.2, 520, '#dcebff'); area((-3.4, 2.6, 2.6), (0, 0, 1), 2.0, 200, '#ffe0b0'); area((3.6, -4.6, 1.0), (0, 0, .9), 4.5, 90, '#ffd9c4', 0)

FRAME = {0: ((0, 0, 1.10), 2.62), 1: ((0, 0, 1.10), 2.62), 2: ((.12, 0, 1.12), 3.05), 3: ((0, 0, 1.52), 1.98), 4: ((0, 0, 1.52), 1.98)}
def main():
    out = sys.argv[1]; ids = [int(i) for i in sys.argv[2].split(',')] if len(sys.argv) > 2 else [o['id'] for o in OWLS]
    poses = [int(i) for i in sys.argv[3].split(',')] if len(sys.argv) > 3 else (0, 1, 2, 3, 4); size = int(sys.argv[4]) if len(sys.argv) > 4 else 400; os.makedirs(out, exist_ok=True)
    for o in OWLS:
        if o['id'] not in ids: continue
        eyes = None
        for p in poses:
            if p in (1, 4) and eyes:
                for e in eyes: bpy.data.objects.remove(e)
                lids(o, False, lambda q: head_f(q, o)); eyes = None
            else: reset(size, size, 16); light(); eyes = owlet(o, p); t, w = FRAME[p]; camera((t[0], -9, t[2] + .35), t, ortho=w)
            render(f'{out}/{o["id"]}-{p}.png')
if __name__ == '__main__': main()
