# Art direction and sources

**A miniature forest in moonlight.** Clay and felt figurines, lit by a warm lantern from the upper left and a cool moon from behind. The one memorable image is the owl in front of the big moon; everything around it stays quiet.

| Token | Value | Use |
|---|---|---|
| night | `#0a2029` | deepest background, behind panels |
| forest | `#0f2c33`, `#17393f` | page and panels |
| moonlight | `#ffe9b8`, `#f7eed9` | headings, numbers, text |
| lantern amber | `#f5a83c`, edge `#a85a14` | the one main action on a screen |
| paper | `#f6ecd6`, ink `#33251a` | dialogs |
| moss, berry | `#9cc870`, `#d9434e` | done, mistake |

Type: Suez One for titles, levels and scores; Rubik for everything else.

Rules of thumb: one amber button per screen, one icon per meaning, and a number appears only where the player acts on it.

## Making the pictures

Everything is modelled in code and rendered with Blender's Python module (`pip install bpy numpy pillow`, CPU is enough):

```
python art/owls.py  OUT/owls               # 16 owls × 3 poses: sitting, eyes closed, cheering
python art/icons.py OUT/icons
python art/world.py OUT/world              # map models; "home" and "home-wide" go to OUT/fin
python art/pack.py  OUT assets             # small WebP files the game loads
python art/appicon.py OUT icons            # app icons
```

`python art/world.py OUT/world pine0,lm3` renders single pieces, and `SPP=16 SCALE=.4` gives quick drafts. A new file in `assets/` also has to be listed in `sw.js` (a test checks it).
