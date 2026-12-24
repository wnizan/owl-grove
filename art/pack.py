"""Turn the rendered PNGs into the small WebP files the game loads: python art/pack.py RENDERS assets"""
import sys, pathlib
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

src, out = map(pathlib.Path, sys.argv[1:3])


def soft_edge(im, k=.07):
    """Shadows that reach the border of a sprite fade out instead of being cut off."""
    a = np.asarray(im).astype(float); h, w = a.shape[:2]
    rx = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * k), 0, 1); ry = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * k), 0, 1)
    a[..., 3] *= np.minimum.outer(ry, rx); return Image.fromarray(a.round().astype('uint8'), 'RGBA')


def save(im, path, q=86):
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path, 'WEBP', quality=q, method=6, alpha_quality=90)


for f in sorted((src / 'owls').glob('*-[012].png')): save(Image.open(f).convert('RGBA').resize((320, 320), Image.LANCZOS), out / 'owls' / f'{f.stem}.webp')
for f in sorted((src / 'icons').glob('*.png')):
    if f.stem not in ('sheet', 'hint', 'lock'): save(Image.open(f).convert('RGBA'), out / 'icons' / f'{f.stem}.webp')
for f in sorted((src / 'world').glob('*.png')):
    if f.stem not in ('sheet', 'home', 'home-wide'): save(soft_edge(Image.open(f).convert('RGBA')), out / 'map' / f'{f.stem}.webp')
for n in ('home', 'home-wide'):
    f = src / 'fin' / f'{n}.png'
    if f.exists():
        im = Image.open(f).convert('RGB'); save(im, out / f'{n}.webp', 82)
        # the calm backdrop behind the board and the other screens is the same forest, far out of focus
        b = im.resize((im.width // 8, im.height // 8), Image.LANCZOS).filter(ImageFilter.GaussianBlur(9)); save(ImageEnhance.Brightness(b).enhance(.72), out / f'{n}-blur.webp', 70)
print(sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) // 1024, 'KB')
