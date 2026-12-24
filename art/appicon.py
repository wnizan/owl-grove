"""App icons from the rendered owl: python art/appicon.py RENDERS icons"""
import sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
src, out = map(pathlib.Path, sys.argv[1:3])


def owl_face():
    """the head of the first owl with its pupils, as the game draws it (EYES in index.html)"""
    S = 1200; o = Image.open(src / 'owls' / '1-3.png').convert('RGBA').resize((S, S), Image.LANCZOS); dr = ImageDraw.Draw(o); q = .079
    for x in (.335, .665):
        for cx, cy, r, c in ((x, .568, q, '#170b05'), (x - q * .36, .568 - q * .4, q * .38, '#ffffff'), (x + q * .4, .568 + q * .42, q * .17, '#ffffff')): dr.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=c)
    return o


def icon(size, k):
    """the owl's head on sun rays; k is how much of the icon it fills (maskable icons keep it inside the safe zone)"""
    n = 1024; y, x = np.mgrid[0:n, 0:n] / n - .5; d = np.clip(np.hypot(x, y) / .7, 0, 1)[..., None]; ray = (np.sin(np.arctan2(y, x) * 12) > 0)[..., None] * np.clip(d * 1.6, 0, 1)
    c = np.array([255, 214, 92]) * (1 - d) + np.array([255, 150, 44]) * d; im = Image.fromarray((c + (np.array([255, 233, 150]) - c) * ray * .45).clip(0, 255).astype('uint8')).convert('RGBA')
    w = int(n * k); owl = owl_face().resize((w, w), Image.LANCZOS); at = ((n - w) // 2, int(n * .5 - w * .515)); a = owl.getchannel('A')
    for colour, blur, dy in (((120, 52, 6, 130), 22, 26), ((255, 255, 255, 255), 0, 0)):
        lay = Image.new('RGBA', (n, n)); m = Image.new('L', (n, n)); m.paste(a, (at[0], at[1] + dy)); m = m.filter(ImageFilter.GaussianBlur(blur)) if blur else m.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(3)).point(lambda v: min(255, int(v * 1.4)))
        lay.paste(colour, (0, 0), m); im.alpha_composite(lay)
    im.alpha_composite(owl, at); return im.convert('RGB').resize((size, size), Image.LANCZOS)


for name, size, k in (('icon-192', 192, .90), ('icon-512', 512, .90), ('apple-touch-icon', 180, .90), ('icon-maskable-512', 512, .68)): icon(size, k).save(out / f'{name}.png', optimize=True)
