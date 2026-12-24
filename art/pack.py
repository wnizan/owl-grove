"""Turn the rendered PNGs into the small WebP files the game loads: python art/pack.py RENDERS assets"""
import sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageColor

src, out = map(pathlib.Path, sys.argv[1:3])


def soft_edge(im, k=.07):
    """Shadows that reach the border of a sprite fade out instead of being cut off."""
    a = np.asarray(im).astype(float); h, w = a.shape[:2]
    rx = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * k), 0, 1); ry = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * k), 0, 1)
    a[..., 3] *= np.minimum.outer(ry, rx); return Image.fromarray(a.round().astype('uint8'), 'RGBA')


def save(im, path, q=86):
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path, 'WEBP', quality=q, method=6, alpha_quality=90)



def day(im, gain=1.0, gamma=.72, sat=1.06):
    """the map models were lit for night; lift them to the morning palette"""
    a = np.asarray(im).astype(float); c = (a[..., :3] / 255) ** gamma * gain; g = c.mean(-1, keepdims=True); a[..., :3] = np.clip(g + (c - g) * sat, 0, 1) * 255
    return Image.fromarray(a.round().astype('uint8'), 'RGBA')


def tint(im, lo, hi):
    """one colour family by lightness: honey feather, pale empty stars and hearts"""
    a = np.asarray(im).astype(float); m = a[..., 3] > 40; l = a[..., :3].mean(-1); q = np.clip((l - np.percentile(l[m], 3)) / (np.ptp(np.percentile(l[m], [3, 97])) + 1), 0, 1)[..., None]
    a[..., :3] = np.array(ImageColor.getrgb(lo)) * (1 - q) + np.array(ImageColor.getrgb(hi)) * q; return Image.fromarray(a.round().astype('uint8'), 'RGBA')


TINT = {'fe': ('#d9701f', '#ffc874'), 'star_off': ('#b9cfc3', '#d9e8df'), 'heart_off': ('#b9cfc3', '#d9e8df')}
for f in sorted((src / 'owls').glob('*-[012].png')): save(Image.open(f).convert('RGBA').resize((384, 384), Image.LANCZOS), out / 'owls' / f'{f.stem}.webp')
for f in sorted((src / 'icons').glob('*.png')):
    if f.stem not in ('sheet', 'hint', 'lock'): im = Image.open(f).convert('RGBA'); save(tint(im, *TINT[f.stem]) if f.stem in TINT else im, out / 'icons' / f'{f.stem}.webp')
for f in sorted((src / 'world').glob('*.png')):
    if f.stem not in ('sheet', 'home', 'home-wide'): save(day(soft_edge(Image.open(f).convert('RGBA'))), out / 'map' / f'{f.stem}.webp')


def owl_face():
    """the first owl with its pupils, as the game draws it (EYES in index.html)"""
    S = 1200; o = Image.open(src / 'owls' / '1-0.png').convert('RGBA').resize((S, S), Image.LANCZOS); dr = ImageDraw.Draw(o)
    for x in (.379, .62):
        for cx, cy, r, c in ((x, .378, .061, '#160c07'), (x - .021, .354, .022, '#ffffff'), (x + .022, .40, .010, '#ffffff')): dr.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=c)
    return o


def medallion(name, cx, cy, r, bg, k):
    """the owl's face inside the magnifier and on the pack"""
    f = src / 'icons' / f'{name}.png'
    if not f.exists(): return
    im = Image.open(f).convert('RGBA'); n = im.width; K = 4; R, X, Y = r * n * K, cx * n * K, cy * n * K
    m = Image.new('L', (n * K, n * K), 0); ImageDraw.Draw(m).ellipse([X - R, Y - R, X + R, Y + R], fill=255)
    w = int(R * k); face = Image.new('RGBA', m.size, bg); face.alpha_composite(owl_face().resize((w, w), Image.LANCZOS), (int(X - w * .5), int(Y - w * .42)))
    lay = Image.new('RGBA', m.size); lay.paste(face, (0, 0), m); im.alpha_composite(lay.resize((n, n), Image.LANCZOS)); save(im, out / 'icons' / f'{name}.webp', 88)


medallion('find', .457, .397, .205, '#cfe7ea', 3.0)
medallion('pack', .509, .555, .20, '#f8e9c3', 2.75)
print(sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) // 1024, 'KB')
