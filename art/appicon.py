"""App icons: the owl on the coloured regions of the board.
   python art/owls.py RENDERS/icon 1 0 1400 && python art/appicon.py RENDERS icons"""
import sys, pathlib, re, io, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
src, out = map(pathlib.Path, sys.argv[1:3])
N = 1024; M = 2 * N
EYES = (521, 547), (879, 547)         # in the 1400 px render
C = dict(y=('#ffd23c', '#f5bd22', '#c1911a'), r=('#fb7571', '#ec5753', '#b83f43'), p=('#a182ee', '#8562dc', '#6447ae'), g=('#46c4aa', '#2ba98f', '#1c8370'), b=('#5cb4fb', '#3a94ec', '#2a72c4'))
REGIONS = dict(y=(-200, -200, 372, 560), b=(400, -200, 1300, 262), p=(-200, 618, 560, 1300), r=(780, 320, 1300, 1300), g=(400, 320, 752, 1300))
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def tint(mask, colour, k=1):
    im = Image.new('RGBA', mask.size, colour); im.putalpha(mask.point(lambda v: int(v * k))); return im


def down(mask, k): o = Image.new('L', mask.size); o.paste(mask, (0, k)); return o


def disc(size, x, y, rx, ry=None, v=255, blur=0):
    m = Image.new('L', size); ImageDraw.Draw(m).ellipse([x - rx, y - (ry or rx), x + rx, y + (ry or rx)], fill=v); return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m


def owl():
    """the first owl with its pupils: a warm glow below, two highlights, and the lid's shadow on the iris"""
    o = Image.open(src / 'icon' / '1-0.png').convert('RGBA'); s = o.size; big = (s[0] * 2, s[1] * 2); top = Image.new('RGBA', big); q = 172
    for x, y in EYES:
        o.alpha_composite(tint(ImageChops.subtract(disc(s, x, y, 112), disc(s, x, y + 45, 122)).filter(ImageFilter.GaussianBlur(9)), (120, 40, 0), .58))
        x, y = x * 2, y * 2; top.alpha_composite(tint(disc(big, x, y, q), (26, 13, 6)))
        top.alpha_composite(tint(ImageChops.multiply(disc(big, x, y + q * .615, q * .8, q * .435, blur=q * .16), disc(big, x, y, q * .97)), (140, 66, 20), .53))
        top.alpha_composite(tint(disc(big, x - q * .34, y - q * .40, q * .35), (255, 255, 255))); top.alpha_composite(tint(disc(big, x + q * .40, y + q * .40, q * .15), (255, 243, 223)))
    o.alpha_composite(top.resize(s, Image.LANCZOS)); return o


def region(im, box, c, lip=60):
    """a raised region with the lip, the light edge and the shadow it has on the board"""
    a, b, l = C[c]; mask = Image.new('L', (M, M)); ImageDraw.Draw(mask).rounded_rectangle([v * 2 for v in box], 120, fill=255)
    y0, y1 = max(0, box[1] * 2), min(M, box[3] * 2); t = np.clip((np.arange(M) - y0) / (y1 - y0), 0, 1)[:, None, None]; low = mask
    for s in (8, 16, 32, lip): low = ImageChops.lighter(low, down(low, s))
    L = tint(down(low, 26).filter(ImageFilter.GaussianBlur(22)), (60, 40, 20), .24); L.paste(Image.new('RGBA', (M, M), l), (0, 0), low)
    L.paste(Image.fromarray(np.broadcast_to(rgb(a) * (1 - t) + rgb(b) * t, (M, M, 3)).astype('uint8')).convert('RGBA'), (0, 0), mask)
    L.alpha_composite(tint(ImageChops.multiply(ImageChops.subtract(mask, down(mask, 12)).filter(ImageFilter.GaussianBlur(2)), mask), (255, 255, 255), .47)); im.alpha_composite(L.resize((N, N), Image.LANCZOS))


def icon(o, k, at):
    """k is the scale of the owl; maskable icons keep its face inside the safe circle"""
    im = Image.new('RGBA', (N, N), '#fffaf2')
    for c, box in REGIONS.items(): region(im, box, c)
    w = o.resize((int(o.width * k), int(o.height * k)), Image.LANCZOS); a = Image.new('L', (N, N)); a.paste(w.getchannel('A'), at); L = Image.new('RGBA', (N, N)); L.paste(w, at)
    im.alpha_composite(tint(down(a, 26).filter(ImageFilter.GaussianBlur(30)), (40, 20, 5), .51)); im.alpha_composite(L); return im.convert('RGB')


if __name__ == '__main__':
    o = owl(); full, safe = icon(o, 1.02, (-203, 40)), icon(o, .74, (-6, 156))
    for name, size, im in (('icon-192', 192, full), ('icon-512', 512, full), ('apple-touch-icon', 180, full), ('icon-maskable-512', 512, safe)):
        # the name carries a fingerprint of the picture: phones only notice a new icon when its address changes
        for old in out.glob(f'{name}-*.png'): old.unlink()
        b = io.BytesIO(); im.resize((size, size), Image.LANCZOS).save(b, 'PNG', optimize=True); new = f'{name}-{hashlib.sha256(b.getvalue()).hexdigest()[:8]}.png'; (out / new).write_bytes(b.getvalue())
        for f in ('index.html', 'sw.js', 'manifest.webmanifest'): p = out.parent / f; p.write_text(re.sub(rf'icons/{name}-[0-9a-f]{{8}}\.png', f'icons/{new}', p.read_text()))
