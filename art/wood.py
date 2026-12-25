"""The wooden buttons: the sign on two ropes and planks. python art/wood.py OUT [names]"""
import sys, math
from kit import *

out = sys.argv[1]
DARK, LIGHT, HONEY = ('#b8793f', '#8c5427'), ('#d9b98a', '#c39d68'), ('#dfa863', '#c78a45')


def light():
    world('#eef3f6', .55); area((-3, -6.5, 5), (0, 0, 0), 2.6, 520, '#fff0d8'); area((3.4, 3, 3.6), (0, 0, 0), 2.2, 420, '#dcebff')


def plank(name, w, h, seed, px, tone, ropes=False, wild=1):
    """a hand-cut board: grain along its length, edges a little uneven, corners worn"""
    W, H = w + .2, h + (.9 if ropes else .16); reset(int(px * W), int(px * H), 64); light()
    b = box((0, 0, 0), (w, .34, h), mat(tone[0], mix=tone[1], bump=.75, scale=15, stretch=(.22, 2.4, 2.4), sheen=.15, rough=.7), bevel=0)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=40); bpy.ops.object.mode_set(mode='OBJECT')
    for v in b.data.vertices:
        x, y, z = v.co
        if abs(z) > h / 2 - .01: v.co.z += .07 * wild * noise.noise(Vector((x * 1.1 + seed * 5, z * .7, seed)))
        if abs(x) > w / 2 - .01: v.co.x += .10 * wild * noise.noise(Vector((z * 2.2, seed * 3, x)))
    d = b.modifiers.new('r', 'REMESH'); d.mode = 'VOXEL'; d.voxel_size = .03; d.use_smooth_shade = True
    q = b.modifiers.new('s', 'SMOOTH'); q.iterations = 9; q.factor = .6
    if ropes:
        r = mat('#d9bf8f', mix='#b3925c', bump=1, scale=40, stretch=(1, 1, 3))
        for x in (-w * .36, w * .36): tube([(x, -.2, h / 2 - .16), (x, -.05, h / 2 + .2), (x, .02, h / 2 + .8)], .05, r); ball((x, -.19, h / 2 - .17), (.10, .06, .10), r)
    camera((0, -9, 0), (0, 0, (H - h) / 2 - .08 if ropes else 0), ortho=max(W, H)); render(f'{out}/{name}.png')


def slab(name, seed, tone, bark):
    """a slice of a trunk, seen from the front: rings, a crack and a rim of bark; the levels on the map"""
    reset(230, 230, 64); light(); n_ = 72
    edge = lambda r: [(r * (1 + .045 * noise.noise(Vector((math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, 0)))) * math.cos(a), r * (1 + .045 * noise.noise(Vector((math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, 0)))) * math.sin(a)) for a in (i / n_ * math.tau for i in range(n_))]
    shape(edge(.94), .16, mat(bark, bump=.9, scale=14, sheen=.1, rough=.9), bevel=.06, res=5)
    f = shape(edge(.84), .16, mat(tone[0], bump=.25, scale=20, sheen=.1, rough=.75), loc=(0, -.08, 0), bevel=.03, res=5)
    r = mat(tone[1], sheen=.05, rough=.8)
    for i, q in enumerate((.70, .55, .41, .28, .16)):
        e = edge(q); tube([(x + .05 * (1 - q), -.262, z - .03 * (1 - q)) for x, z in e + e[:1]], .010 + .004 * (i % 2), r)
    camera((0, -9, 0), (0, 0, 0), ortho=2.02); render(f'{out}/{name}.png')


SLABS = {'slab': (1, ('#e9cb98', '#cda468'), '#7d4e2a'), 'slab-x': (2, ('#d9694f', '#b84a36'), '#6f3322'), 'slab-l': (3, ('#cfd4ae', '#b3bb8c'), '#8b9468'), 'slab-lx': (2, ('#d9b3a0', '#c0937f'), '#94705e')}
JOBS = {'sign': (3.6, 1.02, 1, 290, DARK, True), 'plank': (3.4, .62, 4, 260, DARK), 'side1': (1.72, .58, 2, 300, LIGHT), 'side2': (1.72, .58, 3, 300, LIGHT), 'plank-l': (3.4, .62, 7, 260, LIGHT), 'help1': (2.0, .92, 11, 260, HONEY, False, .5), 'help2': (2.0, .92, 14, 260, HONEY, False, .5)}
for n in (sys.argv[2].split(',') if len(sys.argv) > 2 else [*JOBS, *SLABS]): plank(n, *JOBS[n]) if n in JOBS else slab(n, *SLABS[n])
