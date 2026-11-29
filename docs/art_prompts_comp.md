# COMP (inside a computer): painted scenes, collision and enemies

Eighth and last painted area after Forest, Lake, Space, BASE, CAVE, SHED and CASTLE, same art-first pipeline
(`tools/remastered_scenes.py`, `tools/painted_collision.py`, manifest v7 scenes with `collision`; painted runs use the
practice score board, Original mode is untouched). Back up `local-art/`; it is git-ignored and generation is not deterministic.

## What COMP is

A miniature world on a circuit board. **Every pipe tile is solid**: grey ribbed chrome pipes and riveted plates and mesh-vent
boxes, and the red-and-white wireframe coolant hoses with blue end caps. The board itself is background: a red hexagon grid in
the upper left of strip 0 and the top of strip 1, a black field with dotted circles everywhere else. Most of the floor row is open.
Strip 2 ends in a small meadow (grass turf, wooden picket fence, two rocks) with a grey brick cottage whose door leads to the
Forest. 2 doors (`COMP-1`, `COMP-2`; strip 1 has none). Enemies: STAR1, STAR2, STAR3 (all new).

## Paintings

`python3 tools/remastered_scenes.py COMP` writes the stacked guides (x=0/640/1280) to
`local-art/remastered/comp_scene/COMP_{n}_panels_guide.png`. No `VOID_PITS`: the board is already black. Inputs per strip: the
guide, then `forest_scene/FOREST_0_painted_panels_v3.png` as style reference. Outputs `comp_scene/COMP_{n}_painted_panels.png`
(1586x992; copies and guides in `backups/comp_v1/`), all with the tool-selected **`openai/gpt-image-2.6-flare`**.
`COMP` uses the exact-thirds layout (`BASE_LAYOUTS`).

| Strip | Job | SHA-256 |
| --- | --- | --- |
| 0 | `image_2271d8fd5001XIUH5K4DaVWGX5` | `370371099a8c3178cf30c45227bb0d20e5697b6bd6a60f735eba5e656303aaa5` |
| 1 | `image_2271dad19001iRpRIGuoDakv3d` | `ac42e5e41e39bcf51a70b26c20f17ba776b580a4875e4de899e8711e73c71c56` |
| 2 | `image_2271defc5001OY9EAoYV0Ih0yY` | `2462ab815462ccd8b63f6b95f86032fc1d73bbf6cc365da180135e81f059865f` |

Prompt core (after the same guide/panel/overlap/style opening as CASTLE strip 2, including "NO separator bands ... a 1536:960
canvas ... panel boundaries at exactly one third and two thirds"; strip content follows). All three came back at exactly 1586x992.

```text
Re-imagine every object as a fully painted illustration while keeping its position, size and silhouette registered to the guide. The setting is the INSIDE of a giant computer, a miniature world on a printed circuit board, side-on orthographic view, no perspective.

MOST IMPORTANT, FOREGROUND VERSUS BACKGROUND MUST BE UNMISTAKABLE AT A GLANCE. FOREGROUND (the walkable game surface): every GREY RIBBED PIPE, conduit, riveted steel plate and block, and every grey mesh-vent box with a thick frame in the guide is solid polished chrome and brushed steel with a thick BLACK ink outline, bright rim-lit highlights, rivets, ribbed grooves and clean pipe end collars; every RED-AND-WHITE WIREFRAME TUBE in the guide (the curved coolant hoses with elbows, loops, U-bends and blue end caps) is a solid glossy glass tube with a thick black outline, red copper coil windings visible inside, a white glass sheen and a blue-metal end cap; they are the brightest, cleanest, most saturated shapes in the picture; keep every pipe and hose run, corner, width, height and gap exactly where the guide has them, and keep every thin pipe thin. BACKGROUND (everything else): a printed circuit board that is VERY DARK, low contrast, desaturated, NO ink outline, no highlights, at least three times darker than the chrome. Where the guide shows a black field with red hexagon lines, paint very dark maroon board with faint dim hexagonal copper traces; where the guide shows black with a dotted grid of circles, paint near-black board with faint dim round solder pads. Nothing in the background may be bright.

Details exactly where the guide has them: the magenta door panel with a glyph is painted as an EMPTY dark open rectangular access hatch of EXACTLY the same size and position with a steel frame and no door leaf. Each object must be one coherent drawing: no tile seams, no grid lines, no repeated stamp look. No sun disc, fog, vignette, text or UI. Scenery only: NO hero, NO enemies, NO pickups, NO particles.
```

Strip 2 adds: "only at the far right of the bottom panel the board ends in a small sunny meadow outside the machine ... the strip of green
grass is solid bright green turf with a thick black outline and a brown soil underside ... the small wooden picket fence, the two
grey stones and the grey brick cottage with a pitched roof are painted dim, muted and clearly secondary scenery ... the magenta
cottage door is painted as an EMPTY dark open doorway with a stone frame".
Strip content: **0** a maze of thin chrome pipes on a maroon hexagon board with the empty hatch at the upper left, a big frame of
riveted plates with two mesh vents at the right. **1** a maroon maze at the top left, two long mesh vents in chrome frames at the
top right, a skyline of riveted chrome block towers with a glass hose looping over them, hoses with blue caps winding across the
bottom. **2** hoses with elbows and blue caps hanging at the left, a large cluster of vertical and horizontal chrome conduits in
the centre with a small mesh vent box, long hoses with a U-bend, short chrome pipes and the meadow with the cottage.

## Collision (measured from the picture, tile layout as a guard)

`derive_lake_collision(..., 'COMP', comp_material, .7, 3, visible=.55, fill_mass=True, headroom=True, prune=.25, no_add=...)`.

- `comp_material`: chrome (`low>=55`, spread `<=50`; the ribbed grooves are dark steel and the board never exceeds ~30), saturated
  copper-coil red, blue end caps and grass. Near-black or maroon board, hex traces, the black hatch, fence planks and soil do not match.
- **The painter drew several features about one cell off the guide** (the three floating pipes and the meadow in strip 2 sit ~16 px
  higher). Two picture-first rules handle it: `prune=.25` drops a map-solid cell with almost nothing painted in it (no invisible
  solid under a pipe that is shorter than the guide's), and `visible=.55` adds a clearly painted cell the map calls empty. Grass
  counts at a lower coverage (`.55 * .65`) so the turf is one continuous floor.
- **Cottage stays walk-through.** Its grey bricks look like steel to a colour test. `COMP_NO_ADD` boxes the cottage in strip 2: inside
  it only grass may be added as solid, so the turf under the door is a floor but the bricks are not a wall. The rocks (map tiles
  38/39 are solid) keep their small solids.
- **Doors.** The strip 0 hatch is found like the other doors. The cottage doorway sits ~16 px above its record and the board is
  near-black, so `measure_door` gets `search=30` (`DOOR_SEARCH`) and `dark_max=12` (pure black only): it picks the one connected,
  rectangular, door-sized pure-black blob, and its sill is the turf top (128.25).
- `headroom=True` and join seams out of chrome/hoses as in CASTLE.

Tests: `tests/test_comp_area.py` (material, prune, the wide door search), plus COMP in `test_remastered_scenes.py`,
`test_forest_scene_registration.py` and the walk-to-every-door test.

## Enemies

All three are new illustrations in the same style as the other enemies; input 1 is the original sprite on white
(`forest_cover/original_star{1,2,3}_white.png`), input 2 is `bird_actions.png`. The painter did not space the frames evenly (the last
STAR2 satellite crossed the equal-width cell boundary), so `load_cells(..., recentre=True)` / `centred_cells` split the sheet at its
widest empty column gaps and centre each frame on its own bounding box. Loaded by `ForestIllustration.load_comp_enemies`.

| Enemy | Original | Job | SHA-256 |
| --- | --- | --- | --- |
| STAR1 | pulsing spark: tiny red diamond, ring of 8 yellow dots, bigger ring of 8 green dots with a blue core, tiny magenta diamond | `image_2271e0093001aPhl5TB6F3oN2m` | `aca6a34a4f5e59439dab3c9e067eb8cf8e76756527a55960930d03e32a0aa6ae` |
| STAR2 | four-colour core with four satellites that alternate between diagonal and cardinal positions and rotate colours | `image_2271e147a001wfpK0yQEmnw7Wy` | `c37ab6b280f3ba6b5222e863bfb4636c89b36c788d3202ba3acc6ebf4b14bd91` |
| STAR3 | lattice of red star-flowers with yellow cores: 4 large + centre dot, 8 in a ring, a dense 3x3 | `image_2271e2222001vZCVqT02pOnj5r` | `b09f72929b5c24a9b3e310b340aeb740900ba764a48b8c1d1e1c9365707a43f5` |

The exact per-frame prompts are in `local-art/remastered/forest_cover/` history (jobs above); the colour positions of every frame
match the original sprite and are checked in `tests/test_cave_enemies.py`.
