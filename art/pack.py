"""Turn the rendered PNGs into the small WebP files the game loads: python art/pack.py RENDERS assets"""
import sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageColor
from scipy import ndimage

src, out = map(pathlib.Path, sys.argv[1:3])


def ground_shadow(im):
    """Split a render into the model and the shadow under it. The shadow is black, so on an edge pixel the light that is left
    tells how much of it the model covers: the model gets a clean edge, and the shadow a green tone that fades in a circle."""
    a = np.asarray(im).astype(float); h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]; al = a[..., 3] / 255; lin = (a[..., :3] / 255) ** 2.2
    lit = (a[..., :3].max(-1) >= 26) & (al > .97); core = ndimage.binary_erosion(lit, iterations=1); open_ = al < .97
    dark = (a[..., :3].max(-1) < 26) & ~ndimage.binary_erosion(al > .985, iterations=2); edge = ~core & (dark | ndimage.binary_dilation(open_ | dark, iterations=2))
    near = ndimage.distance_transform_edt(~core, return_distances=False, return_indices=True); obj = lin[near[0], near[1]] if core.any() else lin
    far = ndimage.distance_transform_edt(~lit) if lit.any() else np.full((h, w), 99.)
    cov = np.clip((lin * al[..., None] * obj).sum(-1) / ((obj * obj).sum(-1) + 1e-6), 0, 1); cov = np.where(edge, np.where(far < 3, cov, np.where(dark, 0, al)), al)
    sh = np.where(edge, np.clip((al - cov) / (1 - cov + 1e-6), 0, 1), 0)
    d = np.hypot((x - w * .5) / (w * .5), (y - h * .62) / (h * .40)); fade = np.clip((1 - d) / .45, 0, 1); fade = fade * fade * (3 - 2 * fade); sh = np.clip((sh - .22) / .6, 0, 1) * .55 * fade
    col = np.where((edge & (far < 3))[..., None], obj ** (1 / 2.2) * 255, a[..., :3]); out = cov + (1 - cov) * sh
    rgb = (col * cov[..., None] + np.array([24, 58, 30.]) * ((1 - cov) * sh)[..., None]) / (out[..., None] + 1e-6)
    return Image.fromarray(np.concatenate([rgb.clip(0, 255), out[..., None] * 255], -1).round().astype('uint8'), 'RGBA')


def save(im, path, q=86):
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path, 'WEBP', quality=q, method=6, alpha_quality=90)



def day(im, sat=1.10):
    """a little more colour for the small map models"""
    a = np.asarray(im).astype(float); g = a[..., :3].mean(-1, keepdims=True); a[..., :3] = np.clip(g + (a[..., :3] - g) * sat, 0, 255); return Image.fromarray(a.round().astype('uint8'), 'RGBA')


def tint(im, lo, hi):
    """one colour family by lightness: honey feather, pale empty stars and hearts"""
    a = np.asarray(im).astype(float); m = a[..., 3] > 40; l = a[..., :3].mean(-1); q = np.clip((l - np.percentile(l[m], 3)) / (np.ptp(np.percentile(l[m], [3, 97])) + 1), 0, 1)[..., None]
    a[..., :3] = np.array(ImageColor.getrgb(lo)) * (1 - q) + np.array(ImageColor.getrgb(hi)) * q; return Image.fromarray(a.round().astype('uint8'), 'RGBA')


TINT = {'fe': ('#d9701f', '#ffc874'), 'star_off': ('#cdbfa9', '#e9dfcf'), 'heart_off': ('#cdbfa9', '#e9dfcf')}
for f in sorted((src / 'owls').glob('*-[0-4].png')): save(Image.open(f).convert('RGBA').resize((384, 384), Image.LANCZOS), out / 'owls' / f'{f.stem}.webp')
for f in sorted((src / 'icons').glob('*.png')):
    if f.stem not in ('sheet', 'hint', 'lock'): im = Image.open(f).convert('RGBA'); save(tint(im, *TINT[f.stem]) if f.stem in TINT else im, out / 'icons' / f'{f.stem}.webp')
for f in sorted((src / 'world').glob('*.png')):
    if f.stem not in ('sheet', 'home', 'home-wide', 'perch', 'cloud', 'leaf'): save(day(ground_shadow(Image.open(f).convert('RGBA'))), out / 'map' / f'{f.stem}.webp')
for n in ('perch', 'cloud', 'leaf'):
    if (src / f'world/{n}.png').exists(): save(Image.open(src / f'world/{n}.png').convert('RGBA'), out / f'{n}.webp', 88)
for f in sorted((src / 'wood').glob('*.png')): im = Image.open(f).convert('RGBA'); save(im.crop(im.getbbox()), out / 'wood' / f'{f.stem}.webp', 84)


def owl_face():
    """the head of the first owl with its pupils, as the game draws it (EYES in index.html)"""
    S = 1200; o = Image.open(src / 'owls' / '1-3.png').convert('RGBA').resize((S, S), Image.LANCZOS); dr = ImageDraw.Draw(o); q = .079
    for x in (.335, .665):
        for cx, cy, r, c in ((x, .568, q, '#170b05'), (x - q * .36, .568 - q * .4, q * .38, '#ffffff'), (x + q * .4, .568 + q * .42, q * .17, '#ffffff')): dr.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=c)
    return o


def medallion(name, cx, cy, r, bg, k):
    """the owl's face inside the magnifier and on the pack"""
    f = src / 'icons' / f'{name}.png'
    if not f.exists(): return
    im = Image.open(f).convert('RGBA'); n = im.width; K = 4; R, X, Y = r * n * K, cx * n * K, cy * n * K
    m = Image.new('L', (n * K, n * K), 0); ImageDraw.Draw(m).ellipse([X - R, Y - R, X + R, Y + R], fill=255)
    w = int(R * k); face = Image.new('RGBA', m.size, bg); face.alpha_composite(owl_face().resize((w, w), Image.LANCZOS), (int(X - w * .5), int(Y - w * .53)))
    lay = Image.new('RGBA', m.size); lay.paste(face, (0, 0), m); im.alpha_composite(lay.resize((n, n), Image.LANCZOS)); save(im, out / 'icons' / f'{name}.webp', 88)


medallion('find', .457, .397, .205, '#cfeaf7', 2.05)
medallion('pack', .509, .555, .20, '#fff0c9', 2.0)
print(sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) // 1024, 'KB')
