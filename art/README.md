# Art direction and sources

**One character, brought to life.** The owl the game always had (pointed ear tufts, a joined cream mask, orange eyes, three rows of chest marks) as a soft 3D figure with a big head, expressions and wings that gesture. Each of the 16 owls wears one small thing of its own. The owl carries the depth, the life and the humour; the board is clean and vivid, and everything else is quiet warm paper.

| Token | Value | Use |
|---|---|---|
| warm paper | `#f8f2e8` | page behind the board and all lists |
| white | `#ffffff` | board frame, panels, round buttons |
| honey orange | `#ff9c33` to `#f47d0f`, edge `#d96a10` | the one main action on a screen |
| day blue | `#6fa4ff` to `#4f86f2` | the daily puzzle |
| forest ink | `#2c3f35`, soft `#5b6a5e` | text |
| ember | `#c4560f` | score and numbers |
| night green | `#2f7a4e` to `#0b2219` | only behind a celebration or a pack, with gold rays |
| berry | `#ee4b4b` | counts on buttons, mistakes |

Board colours are solid and saturated (`COLORS` in `index.html`), marks are white. Type: Rubik.

Rules of thumb: during play nothing covers the board. The owl in use peeks from behind it, only where there is empty room, and moves only in answer to the player. The piece on the board is the owl's head, as large as the square allows. One orange button per screen, one icon per meaning. Drama belongs to winning, not to playing. Never: one pale colour over everything, grey marks, a stiff owl without an expression.

## Life

The owl pictures hold only the irises. The game draws the pupils (`EYES` in `index.html`), so owls look at the square the player touches, glance around, and blink with the closed-eyes picture.

## Making the pictures

Everything is modelled in code and rendered with Blender's Python module (`pip install bpy numpy pillow scikit-image`, CPU is enough):

```
python art/owls.py  OUT/owls               # 16 owls × 5 poses: standing, eyes closed, cheering, head, head with eyes closed
python art/icons.py OUT/icons
python art/world.py OUT/world              # map models and the branch on the home screen
python art/pack.py  OUT assets             # small WebP files the game loads; adds the owl's face to two icons
python art/backdrop.py OUT assets          # the soft forest behind the home screen
python art/appicon.py OUT icons            # app icons
```

`python art/owls.py OUT/owls 1,10 0 300` renders chosen owls, poses and size. `python art/world.py OUT/world pine0,lm3` renders single pieces. A new file in `assets/` also has to be listed in `sw.js` (a test checks it).
