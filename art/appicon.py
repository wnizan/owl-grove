"""App icons from the rendered owl: python art/appicon.py RENDERS icons"""
import sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
src, out = map(pathlib.Path, sys.argv[1:3])
EYES = (.379, .62)


def owl_face():
    """the first owl with its pupils, as the game draws it"""
    S = 1200; o = Image.open(src / 'owls' / '1-0.png').convert('RGBA').resize((S, S), Image.LANCZOS); dr = ImageDraw.Draw(o)
    for x in EYES:
        for cx, cy, r, c in ((x, .378, .061, '#160c07'), (x - .021, .354, .022, '#ffffff'), (x + .022, .40, .010, '#ffffff')): dr.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=c)
    return o



def icon(size, k):
    """k: how much of the icon the moon fills; maskable icons keep the owl inside the safe zone."""
    n = 1024; y, x = np.mgrid[0:n, 0:n] / n; d = np.clip(np.hypot(x - .5, y - .46) / .75, 0, 1)[..., None]
    im = Image.fromarray((np.array([170, 222, 240]) * (1 - d) + np.array([122, 196, 226]) * d).astype('uint8')).convert('RGBA')
    r = int(n * k / 2); c = (n // 2, int(n * .47)); box = (c[0] - r, c[1] - r, c[0] + r, c[1] + r)
    m = Image.new('RGBA', (n, n)); ImageDraw.Draw(m).ellipse(box, fill=(255, 243, 201, 255)); im.alpha_composite(m)
    w = int(n * k * .95); owl = owl_face().resize((w, w), Image.LANCZOS)
    sh = Image.new('RGBA', (n, n)); at = ((n - w) // 2, int(n * .55 - w * .5)); sh.paste((30, 14, 6, 120), (at[0], at[1] + 22), owl.getchannel('A')); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    im.alpha_composite(owl, at); return im.convert('RGB').resize((size, size), Image.LANCZOS)


for name, size, k in (('icon-192', 192, .84), ('icon-512', 512, .84), ('apple-touch-icon', 180, .84), ('icon-maskable-512', 512, .64)): icon(size, k).save(out / f'{name}.png', optimize=True)
