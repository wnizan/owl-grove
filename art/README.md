# Art direction and sources

**A bright morning in the forest.** Downy owls that are clearly owls (tall egg body, two face discs, ear tufts, hooked beak, folded wings, flecked chest) on calm, flat colour. The owls carry the depth and the life; everything around them stays plain.

| Token | Value | Use |
|---|---|---|
| mint mist | `#e4f3ea` | page behind the board and all lists |
| morning sky | `#bfe6f2` | home, celebration, app icon |
| hills | `#9ed8b4`, `#83c9a0` | home, map ground |
| white, warm paper | `#ffffff`, `#fffdf7` | board frame, buttons, panels, dialogs |
| sun | `#fff3c9` | the disc behind the hero owl |
| apricot | `#ff9d4d`, edge `#d9691c` | the one main action on a screen |
| pine ink | `#23463c`, soft `#587a6d` | text |
| ember | `#c4560f` | score and numbers |
| moss, berry | `#57ad72`, `#e2525a` | done, mistake |

Type: Rubik.

Rules of thumb: during play nothing moves or appears over the board except the owls themselves; an owl is always smaller than its square; one apricot button per screen, one icon per meaning, and a number appears only where the player acts on it. Never: glare, blurred photos as background, frowning brows.

## Life

The owl pictures hold only the irises. The game draws the pupils (`EYES` in `index.html`), so owls look at the square the player touches, glance around, and blink with the closed-eyes picture.

## Making the pictures

Everything is modelled in code and rendered with Blender's Python module (`pip install bpy numpy pillow`, CPU is enough):

```
python art/owls.py  OUT/owls               # 16 owls × 3 poses: sitting, eyes closed, cheering
python art/icons.py OUT/icons
python art/world.py OUT/world              # map models
python art/pack.py  OUT assets             # small WebP files the game loads; adds the owl's face to two icons
python art/appicon.py OUT icons            # app icons
```

`python art/owls.py OUT/owls 1,10 0 300` renders chosen owls, poses and size. `python art/world.py OUT/world pine0,lm3` renders single pieces, and `SPP=16 SCALE=.4` gives quick drafts. A new file in `assets/` also has to be listed in `sw.js` (a test checks it).
