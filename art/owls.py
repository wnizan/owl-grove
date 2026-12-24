"""The 16 collectible owls in three poses: 0 idle, 1 eyes closed, 2 cheering.  python art/owls.py OUT [ids] [poses] [size]"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
from kit import *

OWLS = [
 dict(id=1,b='#93592f',s='#6b3a1c',e='#c98f58',y='#f3d9ac',v='#c08a52',f='#fbe9c9',i='#ff9420'),
 dict(id=2,b='#cf9250',s='#a86c33',e='#ebbd84',y='#fff4e0',v='#e2bd8a',f='#fffaf0',i='#3a2114',x='heart'),
 dict(id=3,b='#eef0f0',s='#c9d2dc',e='#ffffff',y='#ffffff',v='#b9c3cf',f='#ffffff',i='#ffca1c',x='spots'),
 dict(id=4,b='#767d88',s='#525a66',e='#a9b0ba',y='#e4e2dc',v='#a19f9b',f='#f2f0ea',i='#ffae2b'),
 dict(id=5,b='#d8b077',s='#b08a50',e='#f2d9a9',y='#fdf2dc',v='#d6b684',f='#fff6e4',i='#f5b81c'),
 dict(id=6,b='#57341f',s='#3a2012',e='#8d6340',y='#d9b88a',v='#96714a',f='#ead2ab',i='#ff6d10',t=1.45),
 dict(id=7,b='#bd5227',s='#8f3615',e='#e58d59',y='#f8d8b5',v='#cf8d60',f='#fdebd6',i='#ffb81f'),
 dict(id=8,b='#c7a03e',s='#977422',e='#ebcf7c',y='#fdf2cf',v='#d3b769',f='#fffae6',i='#f27a24'),
 dict(id=9,b='#1f8f8b',s='#12625f',e='#5fc9c0',y='#d8f5ef',v='#79c4ba',f='#f0fdf9',i='#ffab1c'),
 dict(id=10,b='#8a68cf',s='#6345a3',e='#bba2f0',y='#efe6ff',v='#b7a0e4',f='#faf6ff',i='#ffc62a'),
 dict(id=11,b='#dc6295',s='#b03f70',e='#f7a3c5',y='#ffe8f1',v='#eda2c2',f='#fff5f9',i='#6a2fa0'),
 dict(id=12,b='#5597e0',s='#3470b8',e='#95c6f7',y='#e8f3ff',v='#98c0ea',f='#f6fbff',i='#ff9130'),
 dict(id=13,b='#22407a',s='#142650',e='#4d72bb',y='#3a5a98',v='#7ba0de',f='#cddcfa',i='#3deaff',x='stars'),
 dict(id=14,b='#d63c22',s='#9c2411',e='#f57d4d',y='#ffcf5c',v='#ec8f28',f='#ffe9a8',i='#ffe23d',x='flame'),
 dict(id=15,b='#e0a21c',s='#b0760c',e='#ffdf7a',y='#ffeeb0',v='#e2b23f',f='#fff6cf',i='#b8360a',x='shine'),
 dict(id=16,b='#efeaff',s='#c9bdf0',e='#ffffff',y='#ffffff',v='#cbbdf0',f='#ffffff',i='#6f2fe0',x='crown'),
]

def body_r(z):
    """Half-width of the body at height z (0..2): a pear with a broad head."""
    pts = [(0, .34), (.1, .62), (.3, .83), (.55, .935), (.8, .95), (1.05, .90), (1.25, .865), (1.45, .855), (1.65, .77), (1.82, .60), (1.94, .36), (2.0, 0)]
    if z <= 0: return pts[0][1]
    for i, ((a, ra), (b, rb)) in enumerate(zip(pts, pts[1:])):
        if z <= b:
            t = (z - a) / (b - a); r0 = pts[max(0, i - 1)][1]; r3 = pts[min(len(pts) - 1, i + 2)][1]
            return max(0, .5 * (2 * ra + (rb - r0) * t + (2 * r0 - 5 * ra + 4 * rb - r3) * t * t + (3 * ra - r0 - 3 * rb + r3) * t ** 3))
    return 0

def surf(x, z, lift=0.0):
    """Point on the front of the body."""
    r = body_r(z); d = max(0, 1 - (x / max(r, .01)) ** 2) ** .5
    return (x, -(r * .86 * d) - lift, z)

def eye_mat(iris):
    m = bpy.data.materials.new('eye'); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    g = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Object'], sx.inputs[0])
    r = nt.nodes.new('ShaderNodeValToRGB'); L.new(sx.outputs[2], r.inputs[0])   # local z looks at the viewer
    e = r.color_ramp.elements; c = rgb(iris)
    e[0].position = .30; e[0].color = rgb('#20120a')
    e[1].position = .36; e[1].color = tuple(x * .55 for x in c[:3]) + (1,)
    for p, col in ((.62, c), (.80, tuple(min(1, x * 1.25 + .05) for x in c[:3]) + (1,)), (.815, rgb('#120a06')), (1, rgb('#120a06'))):
        n = e.new(p); n.color = col
    L.new(r.outputs[0], b.inputs['Base Color']); L.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .18
    b.inputs['Roughness'].default_value = .12; b.inputs['Coat Weight'].default_value = 1
    return m

def feather(loc, w, h, m, tilt=0, lean=-.25, yaw=0):
    return ball(loc, (w, .045, h), m, rot=(lean, tilt, yaw), seg=20)

def owl(o, pose=0):
    met = o.get('x') == 'shine'
    F = dict(bump=.32, sheen=.55)
    K = dict(metal=.55, rough=.34, sheen=0, bump=.1) if met else F
    B, S, E, Y, V, FC = (mat(o[k], **(K if k in 'bsev' else F)) for k in ('b', 's', 'e', 'y', 'v', 'f'))
    beak = mat('#f08a24', rough=.32, sheen=0, bump=.05, coat=.5)
    t = o.get('t', 1); stretch = 1.05 if pose == 2 else 1
    # body with ear tufts fused in
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48); bd = bpy.context.object
    for v in bd.data.vertices:
        z = v.co.z + 1; r = max(1e-6, (1 - v.co.z ** 2) ** .5); R = body_r(z)
        v.co.x *= R / r if r > 1e-5 else 0; v.co.y *= .86 * R / r if r > 1e-5 else 0; v.co.z = z
    tufts = []
    for sx in (-1, 1):
        n = 7
        for i in range(n):
            u = i / (n - 1); h = .5 * t
            tufts.append(ball((sx * (.46 + .27 * u), .02 + .05 * u, 1.64 + h * u), (.25 * (1 - u) + .035, .2 * (1 - u) + .035, .17), B, seg=16))
    blob([bd] + tufts, B, .032, 9)
    if o.get('x') == 'flame':
        fl = mat('#ffb52e', emit=.5, bump=.1); fy = mat('#fff07a', emit=.9, bump=.05)
        for sx in (-1, 1):
            for dx, hh, mm, dy in ((0, .62, fl, 0), (-.13, .42, fl, -.03), (.12, .46, fl, -.02), (.01, .34, fy, -.12)):
                tube([(sx * (.64 + dx), dy, 1.86), (sx * (.74 + dx), dy, 1.92 + hh * .28), (sx * (.64 + dx), dy, 1.94 + hh * .5), (sx * (.74 + dx), dy, 1.96 + hh * .72)], .095, mm, [1, 1.15, .7, .05])
    # belly and its feather rows
    ball((0, -.44, .70), (.62, .46, .62), Y)
    for row, (z, xs) in enumerate(((.26, (-.13, .13)), (.42, (-.27, 0, .27)), (.58, (-.4, -.135, .135, .4)), (.74, (-.27, 0, .27)), (.90, (-.4, -.135, .135, .4)))):
        for x in xs:
            q = 1 - (x / .62) ** 2 - ((z - .70) / .62) ** 2
            if q < .06: continue
            yy = -.44 - .46 * q ** .5
            col = V if row % 2 else Y
            ball((x, yy + .03, z), (.135, .055, .125), col, rot=(-.55 + (z - .7) * .5, 0, x * .9), seg=20)
    # wings: a shoulder with overlapping feather rows
    for sx in (-1, 1):
        up = pose == 2
        parts = []
        if up:
            root = Vector((sx * .78, -.02, 1.08))
            for k in range(6):
                a = math.radians(4 + k * 19); L_ = .82 - .05 * k
                d = Vector((sx * math.cos(a - .75), 0, -math.sin(a - .75)))
                c = root + d * L_ * .5
                ball(tuple(c + Vector((0, .02 * k, 0))), (L_ * .56, .07, .15), (S if k % 2 else B), rot=(0, math.atan2(-d.z, d.x), 0), seg=24)
            ball(tuple(root + Vector((sx * .12, -.06, 0))), (.3, .16, .27), E, seg=24)
        else:
            ball((sx * .86, -.16, .82), (.17, .46, .56), S, rot=(.12, sx * .14, sx * .42), seg=40)
            for r, (z, n, w) in enumerate(((.40, 1, .15), (.58, 2, .15), (.78, 3, .155), (1.0, 3, .15), (1.17, 2, .15))):
                for k in range(n):
                    u = (k - (n - 1) / 2) * .2
                    x = sx * (1.0 + u * .42); yy = -.27 + u + (r - 2) * .015
                    ball((x, yy, z), (.06, .125, .165), (E if r == 4 else B if r % 2 == 0 else E), rot=(.1, sx * (.10 + .04 * r), sx * .42), seg=20)
    # face
    ez, ex, er = 1.36, .345, .30
    if o.get('x') == 'heart':
        d = [ball((sx * .28, -.60, 1.45), (.43, .17, .42), FC, rot=(0, 0, sx * .28)) for sx in (-1, 1)] + [ball((0, -.68, 1.16), (.27, .13, .27), FC)]
        blob(d, FC, .03, 6); ex, er = .30, .225
        rim = [ball((sx * .28, -.56, 1.45), (.49, .16, .48), S, rot=(0, 0, sx * .28)) for sx in (-1, 1)] + [ball((0, -.62, 1.14), (.33, .13, .32), S)]
        blob(rim, S, .03, 5)
    else:
        for col, k, dy in ((S, 1.12, .05), (FC, 1.0, 0)):
            blob([ball((sx * ex, -.60 + dy, ez - .01), (.44 * k, .17, .43 * k), col, rot=(0, 0, sx * .3)) for sx in (-1, 1)], col, .03, 4)
    em = eye_mat(o['i']); hi = mat('#ffffff', emit=1.2, bump=0, sheen=0)
    lash = mat('#2a170c', bump=0, rough=.5, sheen=0)
    for sx in (-1, 1):
        cx, cy = sx * ex, -.735
        yaw = sx * .16
        if pose == 0:
            ball((cx, cy + .02, ez), (er, er, er * .62), em, rot=(math.pi / 2, 0, yaw), seg=48)
            ball((cx - .095, cy - .175, ez + .11), .062, hi, seg=16); ball((cx + .085, cy - .17, ez - .10), .03, hi, seg=12)
        else:
            ball((cx, cy + .06, ez), (er * 1.0, .1, er * .95), FC, rot=(0, 0, yaw))
            c = 1 if pose == 2 else -1
            pts = [(cx + er * .82 * math.cos(a), cy - .085 + .06 * abs(math.cos(a)), ez - .03 * c + c * er * .5 * math.sin(a) - c * .06) for a in [math.pi * k / 8 for k in range(9)]]
            tube(pts, .03, lash, [.5] + [1] * 7 + [.5])
        # brow, sweeping up into the tuft
        if o.get('x') != 'heart':
            tube([(sx * .045, -.80, ez + .17), (sx * .17, -.80, ez + .40), (sx * .42, -.66, ez + .485), (sx * .66, -.40, ez + .50), (sx * .80, -.12, ez + .62)], .075, B, [.5, 1.15, 1.2, .9, .3])
    tube([(0, -.86, ez + .0), (0, -.99, ez - .1), (0, -.90, ez - .245)], .088, beak, [.75, 1, .12])
    # feet
    for sx in (-1, 1):
        for k in (-1, 0, 1):
            ball((sx * .3 + k * .105, -.60 - (.05 if k == 0 else 0), .055), (.062, .15, .07), beak, rot=(0, 0, k * .3), seg=16)
    x = o.get('x')
    if x == 'spots':
        d = mat('#59616e', bump=.1)
        for px, pz in ((-.52, .98), (.52, 1.0), (-.64, .62), (.62, .66), (-.42, .3), (.44, .32), (-.2, 1.86), (.2, 1.87), (0, 1.79)):
            p = surf(px, pz, -.01); ball(p, (.055, .03, .04), d, rot=(0, 0, px), seg=12)
    if x == 'stars':
        d = mat('#ffeaa0', emit=1.4, bump=0)
        def star(p, r, rz): 
            pts = [((r if k % 2 == 0 else r * .42) * math.sin(k * math.pi / 5), (r if k % 2 == 0 else r * .42) * math.cos(k * math.pi / 5)) for k in range(10)]
            shape(pts, .02, d, loc=p, rot=(0, 0, rz), bevel=.012)
        for px, pz, r in ((-.6, 1.02, .085), (.62, .92, .07), (-.52, .4, .06), (.5, .44, .085), (0, 1.84, .075)):
            star(surf(px, pz, .05), r, px * .9)
    if x == 'crown':
        g = mat('#ffc22e', metal=.9, rough=.22, sheen=0, bump=0); 
        cyl((0, -.02, 1.97), .40, .16, g, r2=.43, bevel=.03)
        for k in range(7):
            a = k * 2 * math.pi / 7 - math.pi / 2; px, py = .42 * math.cos(a), .42 * math.sin(a) - .02
            cyl((px, py, 2.13), .16, .24, g, r2=.02, bevel=.01, seg=4); ball((px, py, 2.27), .05, g, seg=16)
        ball((0, -.45, 1.97), (.07, .05, .07), mat('#ff3f63', rough=.08, coat=1, sheen=0, bump=0))
        for sx in (-1, 1): ball((sx * .25, -.38, 1.97), (.045, .04, .045), mat('#2fc7b4', rough=.08, coat=1, sheen=0, bump=0))
    if x == 'shine':
        area((-1.5, -3, 3), (0, 0, 1), .6, 60, '#fff7dc')

def main():
    out = sys.argv[1]; ids = [int(i) for i in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(1, 17)
    poses = [int(i) for i in sys.argv[3].split(',')] if len(sys.argv) > 3 else (0, 1, 2)
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    os.makedirs(out, exist_ok=True)
    for i in ids:
        for p in poses:
            reset(size, size, 40); rig(1, (0, 0, 1.1)); owl(OWLS[i - 1], p)
            camera((0, -9, 2.35), (0, 0, 1.2), ortho=2.62 if p < 2 else 3.2)
            render(f'{out}/{i}-{p}.png')
if __name__ == '__main__': main()
