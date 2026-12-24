"""The forest: map props, chapter landmarks, bridges.
python art/world.py OUT [names]     (props are seen from the map's high three-quarter camera)"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
from kit import *
import owls

SEASON = [dict(l=('#4f9e63', '#2f7a50'), p=('#2f7f5a', '#1d5c43'), b='#a8cf6a'), dict(l=('#e58a35', '#c4562a'), p=('#7e8a3c', '#5b6a2e'), b='#f2c13a'),
          dict(l=('#dbe9ee', '#b4cdd8'), p=('#7fb0a8', '#4f867f'), b='#f4fafc'), dict(l=('#f3a6c6', '#dd7fa8'), p=('#4fa56c', '#2f7f52'), b='#fbd3e2')]
S = 0
def M(c, **k): return mat(c, **{**dict(bump=.5, sheen=.4, scale=20), **k})
def bark(c='#7d5232'): return mat(c, mix='#4a2c18', bump=.5, sheen=.1, scale=26, stretch=(1, 1, .3))
def stone(c='#a9b2ad'): return mat(c, mix='#76827d', bump=.45, sheen=.1, scale=14)
def snow(): return M('#f7fbfd')

def pine(x=0, y=0, k=1.0, seed=0):
    a, b = SEASON[S]['p']; m = M(a, mix=b); cyl((x, y, .2 * k), .13 * k, .5 * k, bark())
    for i, (z, r, h) in enumerate(((.62, .72, .8), (1.08, .58, .74), (1.5, .42, .7))):
        c = cyl((x, y, z * k), r * k, h * k, m, r2=.02, bevel=.05 * k, seg=36); bpy.ops.object.modifier_apply(modifier='b')
        for v in c.data.vertices:
            an = math.atan2(v.co.y, v.co.x); low = max(0, .5 - v.co.z / (h * k))
            q = 1 + .10 * low * math.sin(an * 9 + i + seed); v.co.x *= q; v.co.y *= q
        if S == 2: cyl((x, y, (z + .17) * k), r * .62 * k, h * .62 * k, snow(), r2=.02, bevel=.04 * k)
def tree(x=0, y=0, k=1.0, seed=0):
    a, b = SEASON[S]['l']; m = M(a, mix=b); tube([(x, y, 0), (x + .02, y, .4 * k), (x, y, .85 * k)], .13 * k, bark(), [1.35, .9, .8])
    r = random.Random(seed)
    P_ = [(0, 0, 1.35, .56), (-.42, .05, 1.08, .42), (.44, -.02, 1.12, .43), (.05, -.36, 1.08, .42), (-.1, .32, 1.15, .4), (.16, .05, 1.68, .36)]
    o = blob([ball((x + px * k, y + py * k, pz * k), pr * k * (.95 + r.random() * .15), m, seg=24) for px, py, pz, pr in P_], m, .05 * k, 3)
    tex = bpy.data.textures.new('c', 'CLOUDS'); tex.noise_scale = .16 * k; d = o.modifiers.new('d', 'DISPLACE'); d.texture = tex; d.strength = .13 * k; d.mid_level = .5
    if S == 2: ball((x, y, 1.72 * k), (.42 * k, .42 * k, .22 * k), snow())
def birch(x=0, y=0, k=1.0):
    w = mat('#f3efe4', bump=.2); tube([(x, y, 0), (x + .04 * k, y, .6 * k), (x, y, 1.2 * k)], .08 * k, w, [1.2, .9, .7]); d = mat('#3a332c')
    for z, a in ((.2, 0), (.42, .4), (.66, -.3)): ball((x + a * .1 * k + .02, y - .075 * k, z * k), (.045 * k, .02 * k, .014 * k), d, seg=10)
    c = SEASON[S]['b']; m = M(c); blob([ball((x + a * k, y + b * k, z * k), r * k, m, seg=20) for a, b, z, r in ((0, 0, 1.5, .4), (-.24, 0, 1.18, .29), (.26, -.05, 1.22, .3), (0, -.2, 1.15, .28))], m, .05 * k, 3)
def bush(x=0, y=0, k=1.0):
    a, b = SEASON[S]['l']; m = M(a, mix=b); blob([ball((x + a_ * k, y + b_ * k, z * k), r * k, m, seg=20) for a_, b_, z, r in ((0, 0, .3, .36), (-.34, 0, .2, .26), (.34, -.03, .22, .28))], m, .045 * k, 3)
    r = mat('#f0506a', coat=.6, rough=.3, bump=0)
    for a_, b_, z in ((-.1, -.33, .38), (.2, -.32, .24), (-.36, -.22, .24), (.1, -.2, .56), (.42, -.22, .36)): ball((x + a_ * k, y + b_ * k, z * k), .05 * k, r, seg=12)
def rock(x=0, y=0, k=1.0, seed=0, moss=True):
    o = lump(ball((x, y, .2 * k), 1, stone(), seg=32), .28, 1.1, seed); o.scale = (.5 * k, .4 * k, .34 * k)
    if moss: q = lump(ball((x - .04 * k, y + .02 * k, .33 * k), 1, snow() if S == 2 else M('#7cae4c', mix='#548237'), seg=28), .25, 1.4, seed + 1); q.scale = (.36 * k, .28 * k, .22 * k)
    lump(ball((x + .5 * k, y - .2 * k, .08 * k), (.17 * k, .15 * k, .12 * k), stone(), seg=16), .1, 2, seed)
def mush(x=0, y=0, k=1.0):
    for dx, dy, q in ((0, 0, 1), (.32, -.1, .62)):
        X, Y, K = x + dx * k, y + dy * k, k * q; tube([(X, Y, 0), (X, Y, .2 * K), (X, Y, .38 * K)], .09 * K, mat('#fbf0dc'), [1.3, .9, .9])
        blob([ball((X, Y, .38 * K), (.30 * K, .30 * K, .22 * K), M('#e64a45'))], mat('#e64a45', bump=.1, coat=.3), .03 * K, 2)
        for a, b, z in ((-.12, -.2, .5), (.12, -.17, .52), (0, -.03, .6), (-.02, -.27, .42), (.22, -.06, .46)): ball((X + a * K, Y + b * K, z * K), .035 * K, mat('#fff8ec'), seg=10)
def flowers(x=0, y=0, k=1.0, cs=('#ffcf3f', '#f48bb4', '#fff4e4', '#a184f0')):
    g = M('#4b9a55')
    for i, (dx, dy) in enumerate(((0, 0), (.3, -.1), (-.28, -.12), (.08, -.32))):
        X, Y = x + dx * k, y + dy * k; tube([(X, Y, 0), (X, Y, .26 * k)], .02 * k, g); c = mat(cs[i % len(cs)], bump=.1)
        for j in range(5): a = j * 2 * math.pi / 5; ball((X + .085 * k * math.cos(a), Y - .03 * k + .05 * k * math.sin(a), (.28 + .06 * math.sin(a)) * k), .06 * k, c, seg=12)
        ball((X, Y - .07 * k, .3 * k), .045 * k, mat('#ffb01f'), seg=12)
def fence(w, d):
    f = bark('#a5744a')
    for y in (-d / 2, d / 2):
        for i in range(5): cyl((-w / 2 + i * w / 4, y, .16), .045, .34, f, bevel=.01, seg=14)
        box((0, y, .22), (w, .04, .05), f, bevel=.015)
def field(kind):
    box((0, 0, .02), (2.3, 1.5, .16), M('#7a5230', mix='#54361f'), bevel=.07); fence(2.4, 1.6); r = random.Random(4)
    for i in range(6):
        y = .6 - i * .24
        if kind == 'wheat':
            for j in range(15): ball((-1.03 + j * .147, y, .25 + r.random() * .04), (.06, .06, .16), mat(('#f0c85a', '#e0ad35')[j % 2], bump=.4), seg=10)
        elif kind == 'crop':
            for j in range(9): ball((-1.0 + j * .25, y, .16), (.11, .1, .1), M(('#8ccc58', '#6cb045')[(i + j) % 2]), seg=12)
        elif kind == 'lav':
            for j in range(15): ball((-1.03 + j * .147, y, .22 + r.random() * .05), (.05, .05, .13), mat(('#9a78e6', '#b79bf5')[j % 2], bump=.4), seg=10)
        else:
            for j in range(8): X = -.98 + j * .28 + (i % 2) * .1; ball((X, y, .1), (.12, .11, .06), M('#4d9a50'), seg=10); ball((X, y, .22), (.075, .075, .05), mat('#f0504c'), seg=12); ball((X, y - .02, .265), .022, mat('#2a1a18'), seg=8)
def water(rx, ry, bank=True):
    if bank: lump(ball((0, 0, 0), (rx * 1.16, ry * 1.2, .10), M('#cbb581', mix='#a88f5c')), .0)
    cyl((0, 0, .07), 1, .06, mat('#3f94c9', mix='#2f79ad', rough=.08, coat=1, sheen=0, bump=.15, scale=5), bevel=0, seg=64).scale = (rx, ry, 1)
def reeds(x, y, n=4):
    for i in range(n): X = x + i * .11; h = .55 + .13 * ((i * 7) % 3); tube([(X, y, 0), (X + .02, y, h)], .018, M('#7fa04a')); ball((X + .02, y, h), (.04, .04, .11), M('#8a5a33'), seg=12)
def lily(x, y, r): ball((x, y, .11), (r, r * .85, .02), M('#6fbb52'), seg=24)
def mini_owl(x, y, z, k, i=1):
    before = set(bpy.data.objects); owls.owlet(owls.OWLS[i - 1]); owls.pupils(); new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new('e', None); bpy.context.collection.objects.link(e)
    for o in new: o.parent = e
    e.location = (x, y, z); e.scale = (k,) * 3
glow = lambda c='#ffd97a', e=3: mat(c, emit=e, bump=0)

def house(x, y, k, cap='#e2483f'):
    tube([(x, y, 0), (x, y, .35 * k), (x, y, .75 * k)], .34 * k, mat('#fbeed6'), [1.15, .95, .85])
    ball((x, y - .30 * k, .24 * k), (.13 * k, .08 * k, .22 * k), bark()); ball((x + .2 * k, y - .27 * k, .5 * k), (.07 * k, .05 * k, .07 * k), glow())
    o = ball((x, y, .74 * k), (.74 * k, .74 * k, .54 * k), mat(cap, bump=.1, coat=.3))
    for v in o.data.vertices:
        if v.co.z < 0: v.co.z *= .15
    for a, b in ((-.4, -.45), (.3, -.55), (.05, -.2), (-.05, -.66), (.52, -.12), (-.6, -.05)): h = max(0, 1 - a * a / .55 - b * b / .55) ** .5; ball((x + a * k, y + b * k, (.74 + .54 * h) * k), (.085 * k, .085 * k, .045 * k), mat('#fff8ec'), seg=14)
def crystal(x, y, h, c='#8ed2ff', t=0): cyl((x, y, h / 2), h * .2, h, mat(c, emit=.55, rough=.1, coat=1, bump=0), rot=(0, t, 0), r2=h * .13, seg=6, bevel=.01); cyl((x + math.sin(t) * h * .62, y, h / 2 + math.cos(t) * h * .62), h * .13, h * .25, mat('#d3efff', emit=.7, rough=.1, coat=1, bump=0), rot=(0, t, 0), r2=.005, seg=6, bevel=0)

def lm0(): pine(-.75, .1, .95); pine(.1, .3, 1.25, 2); pine(.85, -.05, .8, 4); mush(-.1, -.7, .8)
def lm1(): water(1.15, .75); reeds(-1.1, .2); reeds(.75, .3, 3); lily(.2, -.2, .2); lily(-.35, .1, .15); rock(1.05, -.4, .6, 3)
def lm2(): tree(0, 0, 1.45, 5); mush(.8, -.45, .6)
def lm3():
    o = lump(ball((0, .1, 0), 1, M('#4f9a5a', mix='#33774a'), seg=48), .1, 1.2, 2); o.scale = (1.5, 1.0, .75); pine(-.45, .1, .7); pine(.3, .2, .95, 3); pine(.85, -.05, .55, 5)
def lm4(): field('poppy')
def lm5(): water(1.2, .85); ball((.1, .75, 1.35), .42, glow('#ffe9b0', .45)); reeds(-1.15, .2); lily(-.3, -.2, .17); tube([(.1 - .25, -.05, .11), (.35, -.05, .11)], .04, glow('#ffe9b0', .4))
def lm6():
    pine(-.7, .2, 1.05); pine(.5, .3, 1.3, 2); pine(0, -.3, .75, 4); m = mat('#eef5f3', trans=.6, rough=1, bump=0)
    for x, y, s in ((-.7, -.6, .3), (-.3, -.7, .36), (.2, -.65, .3), (.65, -.55, .34), (1, -.4, .24)): ball((x, y, .16), (s, s * .7, s * .55), m)
def lm7(): tree(0, .2, 1.75, 8); mini_owl(.45, -.75, .04, .34)
def lm8():
    s = stone('#9aa7a3')
    for x, z, a in ((-.62, .55, .55), (.62, .5, .55), (0, .62, .5)): o = lump(ball((x, .45, z), 1, s), .2, 1.3, int(x * 9)); o.scale = (a, .45, .95)
    w = mat('#cfeafc', emit=.25, rough=.2, bump=.6, scale=14, stretch=(3, 1, .3)); box((0, -.05, .72), (.42, .16, 1.35), w, bevel=.07); water(.95, .6); q = mat('#ffffff', emit=.2)
    for x in (-.24, -.08, .08, .24): ball((x, -.15, .14), .1, q, seg=14)
    ball((-.62, .2, 1.4), (.45, .35, .16), M('#7cae4c')); ball((.62, .2, 1.32), (.45, .35, .16), M('#7cae4c'))
def lm9():
    m = stone('#8497a6'); 
    for x, y, r, h in ((-.1, .2, 1.15, 1.9), (.75, 0, .75, 1.1), (-.85, -.05, .65, .95)): cyl((x, y, h / 2), r, h, m, r2=.04, seg=7, bevel=.05); cyl((x, y, h * .82), r * .40, h * .4, snow(), r2=.03, seg=7, bevel=.04)
    for x, z in ((-1.0, 1.7), (.8, 1.75), (.45, 2.2)): ball((x, -.2, z), .06, glow('#ffe9a0', 4))
def lm10():
    bush(-.55, .1, 1.1); bush(.55, .15, .95); bush(0, -.4, .75)
    for x, y, z in ((-.9, -.3, .8), (-.35, -.4, 1.1), (.25, -.3, .85), (.8, -.4, 1.05), (.1, -.9, .6), (-.6, -.7, .45), (.65, -.8, .5)): ball((x, y, z), .06, glow('#fff08a', 6), seg=16)
def lm11(): house(-.4, .1, 1.25); house(.72, -.15, .8, '#e8883a'); mush(1.15, -.6, .6)
def lm12():
    o = lump(ball((0, .25, 0), 1, stone('#8d9a9c'), seg=48), .16, 1.2, 4); o.scale = (1.35, .85, 1.25); ball((0, -.38, .35), (.5, .35, .55), mat('#0c1c1c', bump=0))
    for x, y, h, c, t in ((-.3, -.75, .5, '#8ed2ff', -.2), (.05, -.8, .72, '#a9a0ff', .05), (.38, -.72, .45, '#8ed2ff', .3), (-1.05, -.45, .5, '#a9a0ff', -.3), (1.1, -.4, .6, '#8ed2ff', .25)): crystal(x, y, h, c, t)
def lm13():
    for i, x in enumerate((-.95, -.5, -.05, .4, .85)):
        h = 1.0 + .22 * ((i * 3) % 4) / 2; y = -.15 if i % 2 else .15; tube([(x, y, 0), (x + .03, y, h * .5), (x, y, h)], .035, M('#5a9a48'))
        for sx in (-1, 1): ball((x + sx * .14, y, h * (.4 + .1 * sx)), (.14, .05, .07), M('#69ad52'), rot=(0, -sx * .4, 0), seg=14)
        for j in range(12): a = j * math.pi / 6; ball((x + .2 * math.cos(a), y - .08, h + .2 * math.sin(a)), (.1, .03, .05), mat('#ffc62e', bump=.1), rot=(0, -a, 0), seg=12)
        ball((x, y - .1, h), (.145, .07, .145), M('#7a4a22', scale=40))
def lm14():
    water(1.2, .8); lily(-.45, 0, .3); lily(.4, -.3, .2); lily(.65, .2, .16); g = mat('#7bc74a', coat=.5, bump=.1); ball((-.45, 0, .3), (.25, .22, .19), g)
    for sx in (-1, 1): ball((-.45 + sx * .11, -.08, .47), .085, g, seg=16); ball((-.45 + sx * .11, -.14, .49), .045, mat('#16110c', rough=.1, bump=0), seg=12); ball((-.45 + sx * .22, -.06, .18), (.12, .14, .07), g, seg=14)
    reeds(.95, .35, 3)
def lm15():
    s = stone('#cfc6b4')
    for r in range(6):
        for j in range(10):
            a = j * math.pi / 5 + (r % 2) * .31
            if r > 3 and 1 < j < 7 - (r - 4) * 1: 
                if r == 5 or j % 2: continue
            box((.5 * math.cos(a), .5 * math.sin(a), .14 + r * .27), (.2, .31, .25), s, rot=(0, 0, a), bevel=.03)
    ball((0, -.5, .28), (.17, .12, .32), mat('#1d1510', bump=0)); rock(.95, -.3, .7, 2); rock(-.95, -.2, .5, 5)
    for x, y, z in ((-.5, -.25, .5), (-.55, -.2, .8), (-.45, -.32, 1.05), (.52, -.2, .3)): ball((x, y, z), (.14, .1, .14), M('#549a4d'), seg=14)
def lm16():
    for x, y, k in ((-.5, .1, 1.15), (.55, -.05, .9)):
        for i, r in enumerate((.34, .38, .34, .25, .13)): ring((x, y, (.32 + i * .17) * k), r * k * .72, .115 * k, mat('#f0b64a', mix='#d1892a', bump=.4))
        cyl((x, y, .6 * k), .24 * k, .7 * k, mat('#e2a23a'), r2=.12 * k); ball((x, y - .33 * k, .48 * k), (.09 * k, .06 * k, .1 * k), mat('#3a2310')); cyl((x, y, .1 * k), .3 * k, .16 * k, bark())
    for x, y, z in ((0, -.4, 1.15), (.95, -.3, 1.0), (-.95, -.4, .95), (.1, -.7, .6)):
        ball((x, y, z), (.1, .07, .07), mat('#ffc62e'), seg=14); ball((x, y, z), (.03, .073, .073), mat('#2a1a10'), seg=12)
        for sx in (-1, 1): ball((x + sx * .03, y, z + .09), (.05, .02, .06), mat('#ffffff', trans=.4), rot=(0, sx * .5, 0), seg=12)
    flowers(0, -.8, .8)
def lm17():
    water(1.25, .8)
    for i, c in enumerate(('#f2605e', '#f7a04a', '#fbd24a', '#6cc870', '#55a6ea', '#9b7ce8')): ring((0, .1, .05), 1.12 - i * .085, .045, mat(c, bump=.1, emit=.15), rot=(math.pi / 2, 0, 0))
    m = M('#ffffff', emit=.1)
    for sx in (-1, 1):
        for a, b, r in ((0, 0, .26), (.24, -.05, .19), (-.22, -.05, .2)): ball((sx * .92 + a, -.05 + b, .16), r, m, seg=20)
def lm18():
    for x in (-.8, 0, .8):
        for sx in (-.32, .32): cyl((x + sx, 0, .4), .045, .85, bark('#a5744a'), bevel=.01, seg=14)
        box((x, 0, .66), (.72, .05, .05), bark('#a5744a'), bevel=.01); m = M('#5da64e'); blob([ball((x + a, 0, z), r, m, seg=16) for a, z, r in ((-.18, .72, .2), (.18, .74, .22), (0, .82, .2))], m, .04, 2)
        for a in (-.17, .17):
            for i, (dx, dz) in enumerate(((-.06, 0), (.06, 0), (0, -.1), (-.04, -.02), (.05, -.08), (0, -.19))): ball((x + a + dx, -.16 - (i % 2) * .04, .46 + dz), .062, mat('#8a55d6', coat=.6, rough=.25, bump=0), seg=12)
def lm19():
    tree(0, .3, 1.7, 3); n = bark('#a9763f')
    for i in range(5): ring((0, -.55, 1.42 + i * .05), .40 + .03 * i, .055, n)
    ball((0, -.55, 1.42), (.4, .4, .1), n); ball((-.05, -.6, 1.68), (.18, .18, .24), mat('#ffc42e', metal=.8, rough=.2, sheen=0, bump=0)); mini_owl(.45, -.75, .04, .34, 16)

def bridge(st):
    if st:
        m = [stone('#d3cbb9'), stone('#beb5a2')]
        for i in range(9):
            y = -1.0 + i * .25; z = .28 + .20 * math.cos(y * 1.5)
            for j in range(3): box((-.38 + j * .38 + (.0 if i % 2 else .0), y, z), (.36, .235, .16), m[(i + j) % 2], rot=(-.2 * y, 0, 0), bevel=.03)
            for sx in (-1, 1): box((sx * .66, y, z + .16), (.2, .24, .34), m[(i + 1) % 2], rot=(-.2 * y, 0, 0), bevel=.04)
    else:
        for i in range(11):
            y = -1.0 + i * .2; box((0, y, .26 + .2 * math.cos(y * 1.5)), (1.16, .175, .09), bark(('#c08a55', '#ad7844')[i % 2]), rot=(-.22 * y, 0, 0), bevel=.025)
        for sx in (-1, 1):
            tube([(sx * .6, -1.05, .62), (sx * .6, -.35, .92), (sx * .6, .35, .92), (sx * .6, 1.05, .62)], .055, bark('#8f5f38'))
            for y in (-1, 0, 1): cyl((sx * .6, y, .45 if y else .6), .075, .8 if y else .75, bark('#8f5f38'), bevel=.02); ball((sx * .6, y, .87 if y else .99), .1, bark('#c08a55'), seg=16)

PROPS = {'pine': pine, 'tree': tree, 'birch': birch, 'bush': bush}
def props():
    d = {}
    for s in range(4):
        for n, f in PROPS.items(): d[f'{n}{s}'] = (s, f)
        d[f'rock{s}'] = (s, rock) if s in (0, 2) else None
    d |= {'mush': (0, mush), 'flowers': (0, flowers), 'bridge0': (0, lambda: bridge(False)), 'bridge1': (0, lambda: bridge(True))}
    for k in ('wheat', 'crop', 'lav', 'poppy'): d[f'f-{k}'] = (0, lambda k=k: field(k))
    for i in range(20): d[f'lm{i}'] = (0, globals()[f'lm{i}'])
    return {k: v for k, v in d.items() if v}

def forest(names, out):
    global S
    for n in names:
        S, f = props()[n]; big = n.startswith('lm') or n.startswith('f-') or n.startswith('bridge')
        px = 300 if big else 170; reset(px, px, 32); world('#cfe0dc', .7); rig(1.1, (0, 0, .6), False); f(); catcher()
        o = 3.7 if big else 2.6 if n[:-1] in ('pine', 'tree', 'birch') else 1.7
        ang = math.radians(38); t = (0, 0, .85 if o > 2.5 else .3)
        if n in ('lm7', 'lm19'): o, t = 4.3, (0, 0, 1.2)  # the giants need more headroom
        camera((0, -12 * math.cos(ang), t[2] + 12 * math.sin(ang)), t, ortho=o); render(f'{out}/{n}.png')

def perch(out):
    """the branch on the home screen, seen from the front like the owls"""
    reset(900, 330, 40); world('#eef3f6', .55); area((-3, -4.8, 5), (0, 0, 0), 2.6, 420, '#fff0d8'); area((3.4, 3, 3.6), (0, 0, 0), 2.2, 420, '#dcebff')
    m = mat('#9a6238', mix='#6f4122', bump=1.0, scale=16, stretch=(.35, 2.2, 2.2), sheen=.2); w = mat('#e2b583', mix='#c98f58', bump=.3)
    log = blob([tube([(-2.35, 0, .02), (-1.2, .02, .06), (0, 0, 0), (1.2, 0, .05), (2.0, 0, .12)], .235, m, [1, 1.04, 1, .92, .74]), tube([(1.35, 0, .08), (1.75, -.05, .30), (2.02, -.08, .62)], .10, m, [1.1, .9, .5]), tube([(-1.5, -.05, .05), (-1.72, -.15, .28), (-1.80, -.2, .42)], .085, m, [1.1, .9, .7]), ball((.75, -.16, .02), (.12, .12, .10), m)], m, .022, 5); lump(log, .035, 2.4, 3)
    cyl((-2.36, -.02, .02), .205, .05, w, rot=(0, math.pi / 2, -.35), bevel=.02); ring((-2.395, -.035, .02), .10, .012, mat('#b87d47', bump=0), rot=(0, math.pi / 2, -.35))
    def leaf(x, y, z, a, k, c, mx):
        half = [(.24 * k * math.sin(math.pi * t ** .8) ** .85, .62 * k * t) for t in [i / 16 for i in range(17)]]; shape(half + [(-u, v) for u, v in half[-2:0:-1]], .015, mat(c, mix=mx, bump=.15, scale=30, sheen=.4), loc=(x, y, z), rot=(-.25, a, 0), bevel=.022)
    G, H = ('#7ccb45', '#4fa32f'), ('#a6df5a', '#76bf3b')
    for x, z, a, k, c in ((2.02, .60, .15, .9, G), (2.03, .56, 1.15, .85, H), (1.98, .52, -.75, .75, H), (1.78, .34, 1.7, .6, G), (-1.80, .42, -.55, .75, G), (-1.80, .40, .45, .6, H), (-1.70, .22, -1.5, .5, G)): leaf(x, -.14, z, a, k, *c)
    camera((0, -9, .5), (0, 0, .22), ortho=5.0); render(f'{out}/perch.png')

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); names = sys.argv[2].split(',') if len(sys.argv) > 2 else [*props(), 'perch']
    if 'perch' in names: names.remove('perch'); perch(out)
    forest(names, out)
