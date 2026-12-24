"""The soft forest behind the home screen, painted out of focus from the map's own trees: python art/backdrop.py RENDERS assets"""
import sys, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

src, out = map(pathlib.Path, sys.argv[1:3]); W, H = 1500, 1500; rnd = random.Random(4)
hexa = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
def ramp(stops, h=H):
    y = np.linspace(0, 1, h); p = [s[0] for s in stops]; c = np.array([hexa(s[1]) for s in stops]); return np.stack([np.interp(y, p, c[:, i]) for i in range(3)], -1)
sky = np.repeat(ramp([(0, '#6cc3f0'), (.42, '#c4ebf5'), (.60, '#fdf3d0'), (1, '#fdf3d0')])[:, None], W, 1)
y, x = np.mgrid[:H, :W]; g = np.exp(-(((x - W * .5) / 430) ** 2 + ((y - H * .40) / 430) ** 2))[..., None]; sky = sky + (hexa('#fff6d2') - sky) * g * .9
im = Image.fromarray(sky.clip(0, 255).astype('uint8')).convert('RGBA')
trees = [Image.open(src / 'world' / f'{n}.png').convert('RGBA') for n in ('tree0', 'pine0', 'tree0', 'birch0')]
def solid(t): a = np.asarray(t).copy(); a[(a[..., :3].max(-1) < 26) & (a[..., 3] < 250), 3] = 0; return Image.fromarray(a, 'RGBA')
trees = [solid(t) for t in trees]
def row(base, size, step, haze, tint, blur, skip=0):
    lay = Image.new('RGBA', (W, H))
    for cx in range(-60, W + 80, step):
        if skip and abs(cx - W / 2) < skip: continue
        k = int(size * rnd.uniform(.8, 1.2)); t = rnd.choice(trees).resize((k, k), Image.LANCZOS); lay.alpha_composite(t, (max(0, min(W - k, cx - k // 2 + rnd.randint(-20, 20))), int(base - k * .86 + rnd.randint(-10, 10))))
    a = np.asarray(lay).astype(float); c = (a[..., :3] / 255) ** .62 * 255; a[..., :3] = c + (hexa(tint) - c) * haze
    # blur with premultiplied colour, so the edges stay clean
    al = a[..., 3:] / 255; pm = Image.fromarray(np.concatenate([a[..., :3].clip(0, 255) * al, a[..., 3:]], -1).astype('uint8'), 'RGBA').filter(ImageFilter.GaussianBlur(blur)); q = np.asarray(pm).astype(float); base_ = np.asarray(im).astype(float); base_[..., :3] = q[..., :3] + base_[..., :3] * (1 - q[..., 3:] / 255)
    im.paste(Image.fromarray(base_.clip(0, 255).astype('uint8'), 'RGBA'))
def meadow(top, a, b, amp, ph, blur):
    m = Image.new('L', (W, H)); ImageDraw.Draw(m).polygon([(px, top + amp * np.sin(px / 260 + ph)) for px in range(0, W + 10, 10)] + [(W, H), (0, H)], fill=255)
    f = Image.fromarray(np.repeat(ramp([(0, a), (top / H, a), (min(1, top / H + .28), b), (1, b)])[:, None], W, 1).astype('uint8')).convert('RGBA'); im.paste(f, (0, 0), m.filter(ImageFilter.GaussianBlur(blur)))
row(850, 250, 95, .62, '#bfe6cf', 9); meadow(835, '#c9ec9a', '#a5db74', 16, .6, 6)
row(945, 340, 135, .30, '#a9e08a', 7, 200); meadow(930, '#aee07a', '#7fca5a', 24, 2.2, 5)
row(1100, 520, 230, .12, '#8fd66a', 9, 400); meadow(1085, '#8fd364', '#5fb84c', 26, 4.0, 4)
im.convert('RGB').resize((1100, 1100), Image.LANCZOS).save(out / 'meadow.webp', 'WEBP', quality=80, method=6); print((out / 'meadow.webp').stat().st_size // 1024, 'KB')
