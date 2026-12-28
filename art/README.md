# Art direction and sources

**One character, brought to life.** The owl the game always had (pointed ear tufts, a joined cream mask, orange eyes, three rows of chest marks) as a soft 3D figure with a big head, expressions and wings that gesture. Each of the 16 owls wears one small thing of its own. The owl carries the depth, the life and the humour; the board is clean and vivid, and everything else is quiet warm paper.

| Token | Value | Use |
|---|---|---|
| warm paper | `#f8f2e8` | page behind the board and all lists |
| white | `#ffffff` | board frame, panels |
| dark wood | `#5b3114` (text), planks from `art/wood.py` | the one main action on a screen, with cream `#fff3dc` letters |
| light wood | planks from `art/wood.py` | the second action |
| honey orange | `#ff9632` | progress bars and highlights, never a button |
| forest ink | `#2c3f35`, soft `#5b6a5e` | text |
| ember | `#c4560f` | score and numbers |
| the day (`--day`) | `assets/meadow.webp` | behind every screen: clear on home, the map header, winning, packs and the gift; under morning mist (`--mist`) behind the board, lists and cards |
| berry | `#ee4b4b` | mistakes, a small dot for news |

Board colours are solid and saturated (`COLORS` in `index.html`), marks are white. Type: Fredoka, 600 for titles and 400 to 500 for text, never under 14 px.

Rules of thumb: during play nothing covers the board. The owl in use peeks from behind it, only where there is empty room, and moves only in answer to the player. The piece on the board is the owl's head, as large as the square allows. Buttons are wood from the owl's own tree: one dark plank per screen, light planks beside it, everything else only an icon or a word. The main button on the home screen hangs from the branch. Buttons get no gloss, outline or colour of their own. One icon per meaning. One world: every screen is the same day in the forest, with brown titles, the same header (way back, title, one number), white cards of one shape, and trunk slices for steps on the way (levels, gift days). Winning is the home scene in a party mood, never a dark room. Never: one pale colour over everything, grey marks, a stiff owl without an expression.

## Life

The owl pictures hold only the irises. The game draws the pupils (`EYES` in `index.html`), so owls look at the square the player touches, glance around, and blink with the closed-eyes picture.

## Making the pictures

Everything is modelled in code and rendered with Blender's Python module (`pip install bpy numpy scipy pillow scikit-image`, CPU is enough):

```
python art/owls.py  OUT/owls               # 16 owls × 5 poses: standing, eyes closed, cheering, head, head with eyes closed
python art/icons.py OUT/icons
python art/world.py OUT/world              # map models in daylight, the branch, cloud and leaf of the home screen
python art/wood.py  OUT/wood               # wooden buttons and the level slices of the map
python art/pack.py  OUT assets             # small WebP files the game loads; adds the owl's face to two icons
python art/backdrop.py OUT assets          # the soft forest behind the home screen
python art/owls.py OUT/icon 1 0 1400       # the big owl for the app icon
python art/appicon.py OUT icons            # app icons; puts their new names in the page, sw.js and the manifest
```

`python art/owls.py OUT/owls 1,10 0 300` renders chosen owls, poses and size. `python art/world.py OUT/world pine0,lm3` renders single pieces. A new file in `assets/` also has to be listed in `sw.js` (a test checks it).
