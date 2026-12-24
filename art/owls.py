"""The 16 collectible owls: tall egg body, round face discs, ear tufts, hooked beak, folded wings, flecked chest. Real strands, coloured by where they grow.
   python art/owls.py OUT [ids] [poses] [size]     poses: 0 idle, 1 eyes closed, 2 cheering"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *

# b down, d darker back and wings, l light tips, f face and belly, i iris
OWLS = [
 dict(id=1, b='#a06a40', d='#6f4426', l='#cf9f70', f='#fff0d8', i='#f5a02c', x=''),
 dict(id=2, b='#d9a468', d='#ad7740', l='#f3cf9c', f='#fffaf0', i='#6b4426', x='heart'),
 dict(id=3, b='#f1f3f5', d='#c9d3de', l='#ffffff', f='#ffffff', i='#f7be2a', x='spots'),
 dict(id=4, b='#8b929c', d='#606873', l='#b9c0c8', f='#f4f1ea', i='#f5a733', x=''),
 dict(id=5, b='#e0bd86', d='#b99258', l='#f6e1b5', f='#fff7e6', i='#eaa91f', x=''),
 dict(id=6, b='#6d452c', d='#472a18', l='#9b704c', f='#f3dfbf', i='#f07f2a', x='tall'),
 dict(id=7, b='#cf6e3f', d='#9d4822', l='#eea277', f='#ffeddb', i='#f7b52a', x=''),
 dict(id=8, b='#d8b556', d='#ab8630', l='#f3dc93', f='#fffae6', i='#ea7f30', x=''),
 dict(id=9, b='#41a89f', d='#237a74', l='#82d3ca', f='#eefaf5', i='#f7ab2e', x=''),
 dict(id=10, b='#a088dc', d='#7760b8', l='#cbb8f5', f='#faf6ff', i='#f7bd35', x=''),
 dict(id=11, b='#e98bb0', d='#c3608a', l='#f9bcd3', f='#fff5f9', i='#a05ccb', x=''),
 dict(id=12, b='#74afe8', d='#4685c6', l='#aed3f8', f='#f6fbff', i='#f79a3a', x=''),
 dict(id=13, b='#3b5a9c', d='#22386c', l='#6687c8', f='#dfe8fb', i='#45d6ec', x='stars'),
 dict(id=14, b='#e8603c', d='#b0341a', l='#ffc04d', f='#fff0c4', i='#ffc52e', x='flame'),
 dict(id=15, b='#efbc3a', d='#bd851a', l='#ffe48d', f='#fffae0', i='#c9601f', x='shine'),
 dict(id=16, b='#f4f0ff', d='#cdc2f0', l='#ffffff', f='#ffffff', i='#8a55e6', x='crown'),
]
C = np.array
def lin(h): return C(rgb(h)[:3])
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

EX, EZ, ER = .30, 1.42, .225          # eyes
DX, DR = .325, .375                  # face discs
HZ = [0, .06, .25, .5, .8, 1.1, 1.4, 1.65, 1.85, 1.97, 2.04]
HW = [.30, .46, .62, .72, .755, .745, .74, .70, .56, .36, 0]
def ell(c, r, n, rng):
    v = rng.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
    return v * r + c, (v / r) / np.linalg.norm(v / r, axis=1)[:, None]
_z = np.linspace(0, 2.04, 400); _w = np.interp(_z, HZ, HW); _k = np.hanning(41); _k /= _k.sum(); _w = np.convolve(np.pad(_w, 20, mode='edge'), _k, 'valid'); _w[-1] = 0
def width(z): return np.interp(z, _z, _w)
def bodyform(p):
    z = (p[:, 2] + 1) * 1.02; r = np.maximum(1e-6, np.hypot(p[:, 0], p[:, 1])); w = width(z)
    return np.c_[p[:, 0] / r * w, p[:, 1] / r * w * .86, z]
def front_y(x, z):
    w = max(1e-3, float(width(z))); return -.86 * w * max(0, 1 - (x / w) ** 2) ** .5

def chevrons(x, z, z0, dz, dx, w, h):
    """rows of small v marks, every second row shifted"""
    r = np.round((z - z0) / dz); sx = x / dx + .5 * (r % 2); u = (sx - np.round(sx)) * dx
    t = z - z0 - r * dz - np.abs(u) * .75 + w * .35
    return ss(h, h * .45, np.abs(t)) * ss(w, w * .75, np.abs(u))

def colour(o, p, rng, part):
    n = len(p); b, d, l, f = (lin(o[k]) for k in 'bdlf')
    x, y, z = p.T; front = ss(.02, -.25, y); ax = np.abs(x)
    col = b + (l - b) * ss(1.5, 1.95, z)[:, None] * .35 + (d - b) * (ss(.7, .05, z) * .35)[:, None]
    if part == 'body':
        e = np.hypot(ax - DX, z - EZ) / DR
        chest = ss(1.04, .92, np.hypot(x / .56, (z - .52) / .60)) * front * ss(1.12, 1.02, z)
        col += (f - col) * chest[:, None]
        fl = chevrons(x, z, .10, .17, .25, .085, .034) * chest * ss(1.0, .9, z)
        col += ((d * .45 + b * .55) - col) * (fl * .85)[:, None]
        if o['x'] == 'spots': col += (lin('#7b8796') - col) * (chevrons(x, z, 1.62, .12, .2, .05, .03) * ss(1.2, 1.3, e) * front * .9)[:, None]
        if o['x'] == 'flame': col += (lin('#ffc83d') - col) * (ss(1.7, 1.98, z) * .8)[:, None]
        rim = ss(1.17, 1.10, e) * front; col += (d * .8 - col) * rim[:, None]
        disc = ss(1.02, .96, e) * front; ring_ = .16 * np.clip(np.cos((e - .62) * 22), 0, 1) * ss(.6, .7, e)
        col += (f + (l - f) * ring_[:, None] * 2 - col) * disc[:, None]
        # pale brows rising from the beak into the tufts: the mark of an owl, open and friendly
        bz = 1.36 + ax * 1.02; brow = ss(.062, .038, np.abs(z - bz) * .7) * ss(.05, .10, ax) * ss(.60, .50, ax) * front * ss(1.46, 1.52, z)
        col += (f - col) * (brow * 0)[:, None]
    elif part == 'wing':
        r = np.round((z - .1) / .21); v = (y + .3) / .22 + .5 * (r % 2); u = v - np.round(v); h = (z - .1) / .21 - r
        edge = ss(.10, .03, np.abs(h + .28 - u * u * 1.6))
        col = d + (b - d) * ss(.3, 1.2, z)[:, None] * .8; col += (l - col) * (edge * .75)[:, None]
    elif part == 'tuft':
        col = b + ((lin('#ffd95a') if o['x'] == 'flame' else d) - b) * ss(1.85, 2.2, z)[:, None]
        inner = front * ss(.12, .05, np.abs(ax - (.52 + (z - 1.8) * .35))); col += (l - col) * (inner * .6)[:, None]
    return np.clip(col * (1 + rng.normal(0, .06, n))[:, None], 0, 1)

def hairmat():
    m = bpy.data.materials.new('down'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'
    d = nt.nodes.new('ShaderNodeBsdfDiffuse'); t = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .5
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    for s in (d, t): L.new(a.outputs['Color'], s.inputs['Color'])
    em = nt.nodes.new('ShaderNodeEmission'); L.new(a.outputs['Color'], em.inputs[0]); em.inputs[1].default_value = .12; ad = nt.nodes.new('ShaderNodeAddShader')
    L.new(d.outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], o.inputs[0]); return m

def strands(p, nrm, col, length, rng, down=.5, rad=.0085, clump=.0, seg=5, m=None, extra=None):
    n = len(p); g = C([0, 0, -1.0]); d = nrm + g * down + (extra if extra is not None else 0) + rng.normal(0, .11, (n, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]; L_ = length * (1 + rng.normal(0, .17, n)); pts = np.zeros((n, seg, 3))
    for k in range(seg):
        t = k / (seg - 1); pts[:, k] = p + (nrm * (t * .55) + d * (t * .45 + t * t * .25)) * L_[:, None]
    hc = bpy.data.hair_curves.new('h'); hc.add_curves([seg] * n)
    hc.attributes['position'].data.foreach_set('vector', pts.reshape(-1).astype('f'))
    r = np.tile(np.linspace(1, .22, seg), n) * rad
    (hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', r.astype('f'))
    a = hc.attributes.new('col', 'FLOAT_COLOR', 'CURVE'); a.data.foreach_set('color', np.c_[col, np.ones(n)].reshape(-1).astype('f'))
    ob = bpy.data.objects.new('h', hc); bpy.context.collection.objects.link(ob); hc.materials.append(m); return ob

def skin(verts_fn, o, part, rng):
    """the solid body under the down, painted with the same colours"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64); ob = smooth(bpy.context.object); me = ob.data
    v = np.array([x.co[:] for x in me.vertices]); q = verts_fn(v)
    me.vertices.foreach_set('co', q.reshape(-1)); me.update()
    c = colour(o, q, np.random.default_rng(1), part) * .8
    a = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[c, np.ones(len(c))].reshape(-1).astype('f'))
    return ob

def eye(sx, o, z=EZ):
    # only the iris: the game draws the pupil and its glints, so an owl can look around
    m = bpy.data.materials.new('eye'); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    g = nt.nodes.new('ShaderNodeTexCoord'); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'LENGTH'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 0)
    L.new(g.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], vm.inputs[0]); r = nt.nodes.new('ShaderNodeValToRGB'); L.new(vm.outputs['Value'], r.inputs[0])
    c = lin(o['i']); e = r.color_ramp.elements; e[0].position = .0; e[0].color = (*(c * .7), 1); e[1].position = .70; e[1].color = (*(c * .8), 1)
    for p, k in ((.84, c), (.90, c), (.945, lin('#2a170d')), (1, lin('#2a170d'))): n = e.new(p); n.color = (*k, 1)
    L.new(r.outputs[0], b.inputs['Base Color']); L.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .22
    b.inputs['Roughness'].default_value = .5; b.inputs['Specular IOR Level'].default_value = .15
    ob = ball((sx * EX, front_y(EX, z) - .035, z), (ER, ER, .15), m, rot=(math.pi / 2 - .04, 0, sx * .20), seg=64)
    return ob

def pupils():
    """for scenes that are one picture, such as a landmark on the map"""
    k, w = mat('#160c07', bump=0, sheen=0), mat('#ffffff', emit=1.2, bump=0, sheen=0)
    for sx in (-1, 1):
        y = front_y(EX, EZ) - .185; ball((sx * EX, y + .02, EZ), (.155, .035, .155), k, seg=32); ball((sx * EX - .05, y - .02, EZ + .06), (.055, .02, .055), w, seg=16)

def owlet(o, pose=0):
    rng = np.random.default_rng(7); hm = hairmat()
    skin(bodyform, o, 'body', rng).data.materials.append(hm)
    p, _ = ell(0, 1, 110000, rng); q = bodyform(p); w = width(q[:, 2]); dw = (width(q[:, 2] + .01) - width(q[:, 2] - .01)) / .02
    nn = np.c_[p[:, 0], p[:, 1] / .86, -dw * np.hypot(p[:, 0], p[:, 1])]; nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9
    x, y, z = q.T; fr = y < -.12; ax = np.abs(x); ed = np.hypot(ax - EX, z - EZ)
    keep = ~(fr & (ed < ER * .96)); q, nn, ed, fr, x, z = q[keep], nn[keep], ed[keep], fr[keep], x[keep], z[keep]
    face = ss(1.12, .98, np.hypot(np.abs(x) - DX, z - EZ) / DR) * fr; s = np.sign(x)
    away = np.c_[x - s * EX, 0 * x, z - EZ]; away /= np.linalg.norm(away, axis=1)[:, None] + 1e-6
    strands(q, nn, colour(o, q, rng, 'body'), .072 * (1 - face * .25), rng, down=.9 * (1 - face)[:, None], rad=.0066, m=hm, extra=away * face[:, None] * 1.5)
    for sx in (-1, 1):                                  # ear tufts grow out of the corners of the head
        k = 9000; u = rng.random(k) ** 1.1; a = rng.random(k) * 2 * math.pi; H = .52 if o['x'] == 'tall' else .47
        w = .185 * (1 - u) ** .75 + .004; c = np.c_[sx * (.44 + .17 * u + .06 * u * u), .03 + 0 * u, 1.72 + H * u]
        n = np.c_[np.cos(a), np.sin(a) * .8, 0 * u]; P_ = c + n * w[:, None]
        strands(P_, n * (.6 * (1 - u))[:, None] + C([sx * .3, 0, .6]) * u[:, None], colour(o, P_, rng, 'tuft'), .075, rng, down=0, rad=.0066, m=hm, extra=np.tile([sx * .35, 0, 1.6], (k, 1)))
    for sx in (-1, 1):
        if pose == 2: parts = [(C([sx * (.98 - .0 * k), -.05 - .03 * k, 1.12 - .15 * k]), C([.40 - .05 * k, .09, .12]), sx * (-.75 + .28 * k)) for k in range(3)]
        else: parts = [(C([sx * .70, -.22, .80]), C([.125, .36, .52]), sx * .10)]
        for c, r, rot in parts:
            cs, sn = math.cos(rot), math.sin(rot); R = C([[cs, 0, sn], [0, 1, 0], [-sn, 0, cs]])
            def fn(v, c=c, r=r, R=R):
                v = v.copy()
                if pose != 2: v[:, 1] *= np.where(v[:, 2] < 0, 1 + v[:, 2] * .45, 1)      # the wing narrows to its tip
                return (v * r) @ R.T + c
            skin(fn, o, 'wing', rng).data.materials.append(hm)
            v, _ = ell(0, 1, 30000 // len(parts), rng); n = (v / r) @ R.T; n /= np.linalg.norm(n, axis=1)[:, None]; P_ = fn(v)
            tip = C([sx * .8, 0, .7]) if pose == 2 else C([sx * .02, .15, -1.2])
            strands(P_, n * .7, colour(o, P_, rng, 'wing'), .066, rng, down=0, rad=.0066, m=hm, extra=np.tile(tip * 1.3, (len(P_), 1)))
    if pose == 0: o['_eyes'] = [eye(sx, o) for sx in (-1, 1)]
    else: lids(o, pose)
    rest(o)

def lids(o, pose):
    lash = mat('#3a2114', bump=0, rough=.5, sheen=0); up = 1 if pose == 2 else -1; m = mat(o['l'], bump=.12, mix=o['b'])
    for sx in (-1, 1):
        y0 = front_y(EX, EZ); ball((sx * EX, y0 + .02, EZ), (ER * 1.03, .10, ER * 1.03), m, rot=(0, 0, sx * .2))
        tube([(sx * EX + .165 * math.cos(a), y0 - .105 + .05 * abs(math.cos(a)), EZ - .05 * up + up * .11 * math.sin(a)) for a in [math.pi * k / 8 for k in range(9)]], .028, lash, [.6] + [1] * 7 + [.6])

def rest(o):
    if o['x'] == 'stars':
        g = mat('#ffeaa0', emit=1.1, bump=0)
        for px, pz, r in ((-.12, 1.86, .05), (.16, 1.80, .04), (-.30, .72, .045), (.26, .50, .055), (.02, .92, .035), (-.12, .30, .04)):
            shape([((r if k % 2 == 0 else r * .45) * math.sin(k * math.pi / 5), (r if k % 2 == 0 else r * .45) * math.cos(k * math.pi / 5)) for k in range(10)], .02, g, loc=(px, front_y(px, pz) - .09, pz), bevel=.012)
    if o['x'] == 'crown':
        g = mat('#ffc83a', metal=.55, rough=.3, sheen=0, bump=0); z0 = 2.02
        cyl((0, -.03, z0), .25, .10, g, r2=.27, bevel=.03)
        for k in range(5):
            a = k * 2 * math.pi / 5 - math.pi / 2; px, py = .25 * math.cos(a), .25 * math.sin(a) - .03
            cyl((px, py, z0 + .10), .10, .14, g, r2=.02, bevel=.01, seg=16); ball((px, py, z0 + .19), .038, g, seg=16)
        ball((0, -.30, z0), (.045, .03, .045), mat('#ff5d78', rough=.2, sheen=0, bump=0))
    beak = mat('#f3a13f', rough=.35, sheen=0, bump=0, coat=.5); y0 = front_y(0, 1.25)
    tube([(0, y0 + .02, 1.36), (0, y0 - .13, 1.27), (0, y0 - .15, 1.15), (0, y0 - .06, 1.03)], .088, beak, [.55, 1, .85, .10])
    for sx in (-1, 1):
        for k in (-1, 0, 1): tube([(sx * .25 + k * .085, -.42, .07), (sx * .25 + k * .10, -.60, .07), (sx * .25 + k * .105, -.68, -.04)], .052, beak, [1, 1.1, .35])

def light():
    world('#e9eef2', .8)
    area((-3.0, -4.6, 5.4), (0, 0, .9), 3.4, 350, '#fff1dc'); area((3.4, 3.2, 4.2), (0, 0, .9), 2.4, 380, '#cfe6ff'); area((3.6, -4.6, 1.2), (0, 0, .8), 4.5, 120, '#ffe2d2', 0)

def main():
    out = sys.argv[1]; ids = [int(i) for i in sys.argv[2].split(',')] if len(sys.argv) > 2 else [o['id'] for o in OWLS]
    poses = [int(i) for i in sys.argv[3].split(',')] if len(sys.argv) > 3 else (0, 1, 2); size = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    os.makedirs(out, exist_ok=True)
    for o in OWLS:
        if o['id'] not in ids: continue
        for p in poses:
            if p == 1 and '_eyes' in o:
                for e in o.pop('_eyes'): bpy.data.objects.remove(e)
                lids(o, 1)
            else:
                reset(size, size, 24); light(); owlet(o, p); camera((0, -9, 1.6), (0, 0, 1.08), ortho=2.5 if p < 2 else 2.95)
            render(f'{out}/{o["id"]}-{p}.png')
if __name__ == '__main__': main()
