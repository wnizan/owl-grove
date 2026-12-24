"""Turn the rendered PNGs into the small WebP files the game loads: python art/pack.py RENDERS assets"""
import sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageColor

src, out = map(pathlib.Path, sys.argv[1:3])


def ground_shadow(im):
    """A shadow catcher leaves a faint grey square around a sprite. Keep only the real shadow, and let it fade in a circle."""
    a = np.asarray(im).astype(float); h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]; dark = a[..., :3].max(-1) < 26; al = a[..., 3] / 255
    d = np.hypot((x - w * .5) / (w * .5), (y - h * .62) / (h * .40)); fade = np.clip((1 - d) / .45, 0, 1); fade = fade * fade * (3 - 2 * fade)
    sh = np.clip((al - .22) / .6, 0, 1) * .55 * fade; soft = np.minimum(sh, al); al = np.where(dark & (al < .985), soft, al)
    a[..., 3] = al * 255; m = dark & (al < .6); a[m, :3] = (24, 58, 30); return Image.fromarray(a.round().astype('uint8'), 'RGBA')


def save(im, path, q=86):
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path, 'WEBP', quality=q, method=6, alpha_quality=90)



def day(im, gain=1.0, gamma=.70, sat=1.34):
    """the map models were lit for night; lift them to the morning palette"""
    a = np.asarray(im).astype(float); c = (a[..., :3] / 255) ** gamma * gain; g = c.mean(-1, keepdims=True); a[..., :3] = np.clip(g + (c - g) * sat, 0, 1) * 255
    # foliage leans to a warm leaf green, away from the bluish night green
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; leaf = np.clip((g - np.maximum(r, b * .96)) / 46, 0, 1); lum = g / 255
    for k, (lo, hi) in enumerate(((20, 178), (92, 226), (30, 92))): t = lo + (hi - lo) * np.clip((lum - .22) / .66, 0, 1); a[..., k] += (t - a[..., k]) * leaf * .72
    return Image.fromarray(a.round().astype('uint8'), 'RGBA')


def tint(im, lo, hi):
    """one colour family by lightness: honey feather, pale empty stars and hearts"""
    a = np.asarray(im).astype(float); m = a[..., 3] > 40; l = a[..., :3].mean(-1); q = np.clip((l - np.percentile(l[m], 3)) / (np.ptp(np.percentile(l[m], [3, 97])) + 1), 0, 1)[..., None]
    a[..., :3] = np.array(ImageColor.getrgb(lo)) * (1 - q) + np.array(ImageColor.getrgb(hi)) * q; return Image.fromarray(a.round().astype('uint8'), 'RGBA')


TINT = {'fe': ('#d9701f', '#ffc874'), 'star_off': ('#b9cfc3', '#d9e8df'), 'heart_off': ('#b9cfc3', '#d9e8df')}
for f in sorted((src / 'owls').glob('*-[0-4].png')): save(Image.open(f).convert('RGBA').resize((384, 384), Image.LANCZOS), out / 'owls' / f'{f.stem}.webp')
for f in sorted((src / 'icons').glob('*.png')):
    if f.stem not in ('sheet', 'hint', 'lock'): im = Image.open(f).convert('RGBA'); save(tint(im, *TINT[f.stem]) if f.stem in TINT else im, out / 'icons' / f'{f.stem}.webp')
for f in sorted((src / 'world').glob('*.png')):
    if f.stem not in ('sheet', 'home', 'home-wide', 'perch'): save(day(ground_shadow(Image.open(f).convert('RGBA'))), out / 'map' / f'{f.stem}.webp')
if (src / 'world/perch.png').exists(): save(Image.open(src / 'world/perch.png').convert('RGBA'), out / 'perch.webp', 88)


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
