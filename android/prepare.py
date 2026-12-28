#!/usr/bin/env python3
"""Stage the DEV build: the game with a DEV marker, and the launcher icon with a DEV label.

index.html itself is never changed, so what is developed here is exactly what gets released.
Usage: prepare.py <out-dir> <label>
"""
import pathlib
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

root = pathlib.Path(__file__).resolve().parent.parent
out = pathlib.Path(sys.argv[1])
label = sys.argv[2]

html = (root / "index.html").read_text(encoding="utf-8")


def swap(old, new):
    global html
    if html.count(old) != 1:
        sys.exit(f"prepare.py: expected exactly one {old!r} in index.html")
    html = html.replace(old, new)


# A separate save, so playing the DEV version never touches the progress in the live game.
swap("const KEY='owl-grove-v1'", "const KEY='owl-grove-dev-v1'")
swap('<link rel="manifest" href="manifest.webmanifest">\n', "")
swap("<title>", "<title>DEV · ")
# No service worker: the files are already inside the app.
swap("navigator.serviceWorker.register('sw.js').catch(()=>{});", "void 0;")
swap(
    "</head>",
    """<style>#devtag{position:fixed;left:6px;bottom:calc(4px + env(safe-area-inset-bottom,0px));z-index:9999;
pointer-events:none;background:#ff3d71;color:#fff;font:700 10px/1 Arial,sans-serif;padding:3px 6px;border-radius:6px;opacity:.85}</style>
<script>
if(window.DevShell)Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{request:async()=>{
  DevShell.keepAwake(true);return{addEventListener(){},release:async()=>DevShell.keepAwake(false)}}}});
</script>
</head>""",
)
swap("</body>", f'<div id="devtag" dir="ltr">{label}</div>\n</body>')

(out / "assets").mkdir(parents=True, exist_ok=True)
(out / "assets" / "index.html").write_text(html, encoding="utf-8")
# The artwork and fonts sit next to the page, under the same relative path.
shutil.copytree(root / "assets", out / "assets" / "assets", dirs_exist_ok=True)

# Adaptive icon foreground: the existing maskable icon plus a DEV pill inside the safe zone.
icon = Image.open(next((root / "icons").glob("icon-maskable-512-*.png"))).convert("RGBA")
draw = ImageDraw.Draw(icon)
draw.rounded_rectangle((162, 342, 350, 418), radius=30, fill=(255, 61, 113, 255))
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
draw.text((256, 380), "DEV", font=font, fill="white", anchor="mm")
(out / "res" / "drawable-xxxhdpi").mkdir(parents=True, exist_ok=True)
icon.resize((432, 432), Image.LANCZOS).save(out / "res" / "drawable-xxxhdpi" / "ic_dev.png")
