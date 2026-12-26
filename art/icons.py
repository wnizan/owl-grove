"""Menu, reward and hint icons as small 3D objects.  python art/icons.py OUT [names] [size]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from kit import *

P = dict(bump=.05, sheen=.15, rough=.38, coat=.35)      # enamelled clay
G = dict(metal=.85, rough=.24, sheen=0, bump=.03)        # brass
W = dict(bump=.35, sheen=.1, rough=.6, scale=24, stretch=(1, 1, 7))
gold = lambda: mat('#ffc436', mix='#f2a41e', **G)
wood = lambda c='#a5683a': mat(c, mix='#6e3f20', **W)

def star_pts(R, r, n=5): return [((R if k % 2 == 0 else r) * math.sin(k * math.pi / n), (R if k % 2 == 0 else r) * math.cos(k * math.pi / n)) for k in range(2 * n)]

def star(on=True):
    m = mat('#ffc21f', **P) if on else mat('#24493d', rough=.8, sheen=.2, bump=.1)
    shape(star_pts(.86, .50), .10, m, bevel=.16, res=8, rot=(0, 0, .12 if on else 0))
def star_off(): star(False)
def heart(on=True):
    m = mat('#ff4f63', **P) if on else mat('#2b5145', rough=.8, sheen=.2, bump=.1)
    o = ball((0, 0, -.02), 1, m, seg=96)
    for v in o.data.vertices:                      # a sphere inflated from the heart curve
        a = math.atan2(v.co.x, v.co.z); r = (v.co.x ** 2 + v.co.z ** 2) ** .5
        best = min((abs((math.atan2(16 * math.sin(t) ** 3, 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t) + 1.5) - a + math.pi) % (2 * math.pi) - math.pi), t) for t in HT)[1]
        R = math.hypot(16 * math.sin(best) ** 3, 13 * math.cos(best) - 5 * math.cos(2 * best) - 2 * math.cos(3 * best) - math.cos(4 * best) + 1.5) * .054
        v.co.x, v.co.z, v.co.y = R * r * math.sin(a), R * r * math.cos(a), v.co.y * .42
    s_ = o.modifiers.new('s', 'SMOOTH'); s_.iterations = 4
HT = [k * 2 * math.pi / 720 for k in range(720)]
def heart_off(): heart(False)
def feather():
    m = mat('#fff4dc', mix='#ecd2a0', **P); q = mat('#c98a3c', **P); d = mat('#ffffff', **P)
    axis = [(-.78, -.86), (-.4, -.42), (.05, .1), (.42, .55), (.62, .95)]
    tube([(x, 0, z) for x, z in axis], .055, q, [1.1, 1, .9, .7, .3])
    for k in range(9):
        u = k / 8; x = -.36 + u * .86; z = -.38 + u * 1.12; L_ = .44 * math.sin(math.pi * (.2 + .72 * u)) + .12
        for sx in (-1, 1):
            a = .85 + (.75 if sx < 0 else -.75)
            dx, dz = math.cos(a), math.sin(a)
            ball((x + dx * L_ * .5, .01 * sx, z + dz * L_ * .5), (L_ * .72, .06, .13), m if (k + (sx > 0)) % 2 else d, rot=(0, -a, 0), seg=20)
def hint():
    g = mat('#ffd95a', emit=.45, rough=.15, sheen=0, bump=0, coat=1); b = gold()
    blob([ball((0, 0, .28), .62, g), ball((0, 0, -.28), (.34, .34, .34), g)], g, .03, 8)
    for k, z in enumerate((-.58, -.72, -.86)): ring((0, 0, z), .27 - .03 * k, .075, b)
    ball((0, 0, -.98), (.15, .15, .1), b); ball((-.26, -.5, .52), (.12, .05, .17), mat('#ffffff', emit=2, bump=0), rot=(0, .5, 0))
def chest(open_=False):
    w = wood(); g = gold(); d = wood('#7c4824')
    box((0, 0, -.35), (1.5, 1.0, .75), w, bevel=.06)
    c = cyl((0, 0, .06), .5, 1.5, w, rot=(0, math.pi / 2, 0), bevel=0); c.scale = (1, 1, 1); ball((.74, 0, .06), (.03, .47, .47), d)
    for x in (-.55, .55):
        box((x, 0, -.35), (.16, 1.06, .8), g, bevel=.03); cyl((x, 0, .06), .53, .16, g, rot=(0, math.pi / 2, 0), bevel=.03)
    box((0, 0, .04), (1.56, 1.06, .1), g, bevel=.03); box((0, -.52, -.03), (.34, .12, .38), g, bevel=.05); ball((0, -.6, -.03), (.06, .04, .08), d)
def gift():
    r = mat('#e5435c', **P); g = mat('#ffc93f', **P)
    box((0, 0, -.3), (1.3, 1.2, 1.05), r, bevel=.08); box((0, 0, .32), (1.48, 1.38, .3), mat('#f4667b', **P), bevel=.08)
    box((0, 0, -.12), (.26, 1.42, 1.24), g, bevel=.05); box((0, 0, -.3), (1.34, .26, 1.06), g, bevel=.05)
    for sx in (-1, 1): tube([(0, -.1, .5), (sx * .3, -.1, .95), (sx * .72, -.1, .95), (sx * .62, -.1, .58), (0, -.1, .5)], .1, g, [.8, 1.1, 1.2, 1.1, .8])
    ball((0, -.14, .54), .14, g)
def map_():
    p = mat('#f2dfb3', mix='#e2c78e', bump=.2, sheen=.1); g = mat('#6fae5a', bump=.2); b = mat('#4c9ad6', **P); r = mat('#e5435c', **P)
    for k, x in enumerate((-.52, 0, .52)): box((x, 0, 0), (.56, .07, 1.35), p, rot=(0, 0, .38 * (1 if k % 2 else -1)), bevel=.03)
    for x, z, s_ in ((-.5, .35, .2), (.48, -.35, .22), (-.42, -.42, .14)): ball((x, -.1, z), (s_, .1, s_ * .8), g, seg=20)
    tube([(-.62, -.13, -.1), (-.2, -.16, .12), (.1, -.16, -.2), (.42, -.14, .25)], .045, b)
    ball((.42, -.22, .58), .19, r, seg=24); cyl((.42, -.2, .34), .03, .36, r, r2=.13); ball((.42, -.4, .6), .07, mat('#ffffff', bump=0))
def album():
    for x, rz, c in ((.26, .22, '#5b9fe6'), (.02, .04, '#e5657f')): box((x, .14 + x * .3, 0), (.92, .06, 1.3), mat(c, **P), rot=(0, rz, 0), bevel=.05)
    box((-.2, -.05, -.02), (.96, .07, 1.36), mat('#ffc93f', **P), rot=(0, -.14, 0), bevel=.05); box((-.2, -.09, -.02), (.78, .05, 1.16), mat('#fff6e0', **P), rot=(0, -.14, 0), bevel=.05)
    b = mat('#93592f'); f = mat('#fbe9c9'); e = mat('#1a0f08', rough=.1, bump=0, coat=1); i = mat('#ff9420', **P)
    ball((-.2, -.2, .0), (.29, .13, .33), b)
    for sx in (-1, 1):
        ball((-.2 + sx * .19, -.17, .29), (.07, .06, .15), b, rot=(0, sx * .4, 0)); ball((-.2 + sx * .11, -.29, .08), (.13, .05, .13), f)
        ball((-.2 + sx * .11, -.33, .08), (.085, .03, .085), i); ball((-.2 + sx * .11, -.355, .08), (.05, .02, .05), e)
    ball((-.2, -.36, -.03), (.03, .04, .055), i)
def help_():
    m = mat('#35b8a0', **P); w = mat('#fff8e8', **P)
    cyl((0, 0, 0), .86, .3, m, rot=(math.pi / 2, 0, 0), bevel=.1)
    tube([(-.3, -.2, .22), (-.28, -.2, .5), (0, -.2, .56), (.32, -.2, .42), (.24, -.2, .12), (0, -.2, .04), (0, -.2, -.18)], .095, w)
    ball((0, -.22, -.44), .12, w)
def trophy():
    g = gold(); w = wood('#7c4824')
    o = ball((0, 0, .3), (.55, .55, .7), g); cyl((0, 0, .72), .62, .1, g, bevel=.04); cyl((0, 0, -.42), .1, .35, g, r2=.16); cyl((0, 0, -.62), .34, .1, g, bevel=.04)
    box((0, 0, -.8), (.9, .7, .3), w, bevel=.06)
    for sx in (-1, 1): tube([(sx * .5, 0, .62), (sx * .98, 0, .6), (sx * .86, 0, .1), (sx * .36, 0, -.06)], .07, g)
    shape(star_pts(.24, .12), .03, mat('#fff2c4', **P), loc=(0, -.56, .32), bevel=.04)
def freeze():
    s = [(0, .95), (.72, .68), (.72, .05), (.5, -.52), (0, -.95), (-.5, -.52), (-.72, .05), (-.72, .68)]
    shape(s, .1, mat('#d9f1ff', **P), loc=(0, .06, 0), bevel=.14); shape([(x * .8, z * .8) for x, z in s], .1, mat('#3d9ee0', **P), loc=(0, -.12, 0), bevel=.08)
    w = mat('#ffffff', emit=.2, **P)
    for k in range(3): cyl((0, -.28, 0), .055, .95, w, rot=(0, k * math.pi / 3, 0), bevel=.02)
    ball((0, -.32, 0), .12, w)
def card():
    box((.12, .12, 0), (1.0, .07, 1.42), mat('#5b9fe6', **P), rot=(0, .16, 0), bevel=.06)
    box((-.08, -.04, 0), (1.0, .08, 1.42), mat('#ffc93f', **P), rot=(0, -.08, 0), bevel=.06); box((-.08, -.09, 0), (.8, .05, 1.2), mat('#1f5a4a', **P), rot=(0, -.08, 0), bevel=.05)
    shape(star_pts(.34, .16), .04, mat('#ffe08a', emit=.3, **P), loc=(-.08, -.17, 0), bevel=.05)
def cal():
    w = mat('#fff6e2', **P); r = mat('#e5435c', **P); g = gold()
    box((0, 0, -.1), (1.4, .22, 1.35), w, bevel=.1); box((0, -.02, .5), (1.44, .26, .42), r, bevel=.1)
    for x in (-.4, .4): cyl((x, -.02, .74), .07, .34, g)
    shape(star_pts(.36, .19), .04, mat('#ffb52b', **P), loc=(0, -.17, -.2), bevel=.05)
def clock():
    r = mat('#e5435c', **P); g = gold(); cyl((0, 0, -.08), .66, .3, r, rot=(math.pi / 2, 0, 0), bevel=.07, seg=64); cyl((0, -.14, -.08), .52, .08, mat('#fff6e2', **P), rot=(math.pi / 2, 0, 0), bevel=.02, seg=64)
    cyl((0, 0, .66), .10, .2, g); cyl((0, 0, .80), .19, .12, g, bevel=.04); cyl((.50, 0, .50), .08, .22, g, rot=(0, .78, 0))
    d = mat('#1f5a4a', **P); tube([(0, -.21, -.08), (0, -.21, .26)], .045, d); tube([(0, -.21, -.08), (.22, -.21, .04)], .045, d); ball((0, -.22, -.08), .08, mat('#ffb52b', **P), seg=20)
def dice():
    box((0, 0, 0), (1.12, 1.12, 1.12), mat('#fff6e2', **P), rot=(0, 0, .5), bevel=.16)
    d = mat('#1f5a4a', **P); c, s = math.cos(.5), math.sin(.5)
    def pip(x, y, z): ball((x * c - y * s, x * s + y * c, z), .1, d, seg=20)
    for a, b in ((-.27, -.27), (.27, .27), (0, 0), (-.27, .27), (.27, -.27)): pip(a, -.57, b)
    for a, b in ((-.25, -.25), (.25, .25)): pip(-.57, a, b)
    pip(0, 0, .57)
def find():
    g = gold(); w = wood('#8a5230')
    ring((-.14, 0, .2), .58, .1, g, rot=(math.pi / 2, 0, 0))
    cyl((-.14, .04, .2), .56, .05, mat('#e9f6ee', rough=.2, bump=0, sheen=0, coat=1), rot=(math.pi / 2, 0, 0))
    cyl((.56, 0, -.52), .11, .72, w, rot=(0, -math.pi / 4, 0), bevel=.05); cyl((.36, 0, -.32), .09, .16, g, rot=(0, -math.pi / 4, 0))
    f = mat('#ff9420', **P); e = mat('#1a0f08', rough=.1, bump=0, coat=1); hi = mat('#ffffff', emit=1.5, bump=0)
    for sx in (-1, 1):
        ball((-.14 + sx * .24, -.05, .26), (.225, .08, .225), f); ball((-.14 + sx * .24, -.1, .26), (.14, .07, .14), e); ball((-.19 + sx * .24, -.18, .33), .04, hi, seg=12)
        tube([(-.14 + sx * .05, -.1, .44), (-.14 + sx * .24, -.1, .55), (-.14 + sx * .46, -.08, .56)], .05, mat('#6b3a1c'), [.7, 1.1, .3])
    ball((-.14, -.12, .06), (.065, .07, .12), mat('#f08a24', **P))
def xhint():
    box((-.16, 0, .1), (1.18, .26, 1.18), mat('#35b8a0', **P), bevel=.14)
    w = mat('#fffaf0', **P)
    for a in (1, -1): cyl((-.16, -.18, .1), .095, .84, w, rot=(0, a * math.pi / 4, 0), bevel=.06)
    a = -math.pi / 4; d = (math.sin(a), math.cos(a))
    def at(t): return (.42 + d[0] * -t, -.42, -.42 + d[1] * t)
    r = (0, math.pi / 4, 0)
    cyl(at(.32), .13, .75, mat('#ffc02e', **P), rot=r, seg=6); cyl(at(.76), .135, .13, mat('#d9dee2', metal=.8, rough=.3, sheen=0), rot=r); cyl(at(.9), .13, .17, mat('#f27c92', **P), rot=r, bevel=.05)
    cyl(at(-.16), .012, .24, mat('#f3dcb0'), rot=r, r2=.13, bevel=0); 
def pack():
    """The owl pack: a stitched pouch with a brass moon clasp."""
    m = mat('#1d6a57', mix='#134a3d', bump=.4, scale=60); g = gold(); t = mat('#ffd27a', bump=.1)
    b = box((0, 0, -.1), (1.45, .42, 1.95), m, bevel=.2)
    box((0, -.02, .74), (1.5, .5, .5), mat('#ffb52b', mix='#ef8f1c', bump=.3, scale=60), bevel=.16)
    for k in range(11): cyl((-.6 + k * .12, -.285, .53), .016, .07, t, rot=(0, math.pi / 2, 0), bevel=0, seg=8)
    cyl((0, -.24, -.2), .46, .1, g, rot=(math.pi / 2, 0, 0), bevel=.04); cyl((0, -.27, -.2), .38, .1, mat('#12352c', **P), rot=(math.pi / 2, 0, 0), bevel=.03)
    f = mat('#ffd27a', emit=.25, **P)
    for sx in (-1, 1):
        ring((sx * .15, -.33, -.18), .12, .035, f, rot=(math.pi / 2, 0, 0)); ball((sx * .15, -.34, -.18), .05, f, seg=16)
        tube([(sx * .02, -.34, -.06), (sx * .18, -.34, .02), (sx * .32, -.33, .06)], .03, f, [.6, 1, .3])
    ball((0, -.34, -.31), (.04, .04, .07), f, seg=16)
def lock():
    g = gold(); box((0, 0, -.25), (1.1, .5, .9), g, bevel=.14); tube([(-.34, 0, .1), (-.34, 0, .75), (0, 0, .98), (.34, 0, .75), (.34, 0, .1)], .1, mat('#d9dee2', metal=.8, rough=.3, sheen=0))
    ball((0, -.27, -.2), .11, mat('#3a2310')); box((0, -.27, -.4), (.09, .06, .28), mat('#3a2310'), bevel=.02)

ALL = dict(star=star, star_off=star_off, heart=heart, heart_off=heart_off, fe=feather, hint=hint, chest=chest, gift=gift, map=map_, album=album, help=help_, trophy=trophy, freeze=freeze, card=card, cal=cal, clock=clock, dice=dice, find=find, xhint=xhint, pack=pack, lock=lock)
if __name__ == '__main__':
    out = sys.argv[1]; names = sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else ALL
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 160
    os.makedirs(out, exist_ok=True)
    for n in names:
        flat = n in ('star', 'star_off', 'heart', 'heart_off')
        big = 3 if n == 'pack' else 1
        reset(size * big, size * big, 48); rig(1, (0, 0, 0)); world('#dfe9e6', .75); ALL[n]()
        camera((0, -9, 0) if flat else (1.6, -9, 1.2) if n == 'pack' else (2.6, -8, 3.4), (0, 0, 0), ortho=2.3 if flat else 2.45)
        render(f'{out}/{n}.png')
