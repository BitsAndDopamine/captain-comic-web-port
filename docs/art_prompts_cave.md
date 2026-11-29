# CAVE (magenta cavern): painted scenes, collision and enemies

Fifth painted area after Forest, Lake, Space and BASE, same art-first pipeline (`tools/remastered_scenes.py`,
`tools/painted_collision.py`, manifest v7 scenes with `collision`; painted runs use the practice score board, Original
mode is untouched). Back up `local-art/`; it is git-ignored and generation is not deterministic.

## Paintings

`python3 tools/remastered_scenes.py CAVE` writes the stacked 768x160 guides (x=0/640/1280) to
`local-art/remastered/cave_scene/CAVE_{n}_panels_guide.png`. Inputs per strip: the guide, then
`forest_scene/FOREST_0_painted_panels_v3.png` as style reference. Outputs `cave_scene/CAVE_{n}_painted_panels.png`
(1586x992; copies and guides in `backups/cave_v1/`), all with the tool-selected **`openai/gpt-image-2.6-flare`**.
`CAVE_LAYOUTS` splits the panels at exact thirds. An earlier attempt failed only because image credits had run out.

| Strip | Job | SHA-256 |
| --- | --- | --- |
| 0 | `image_226e2bfe5001353NoSPBJPpWcG` | `798569f88163f5143d4a88f1d33699db3b0d7e578f7925db3e05f67cc97f386d` |
| 1 | `image_226e2d85e001j94HXWg2tg8g2A` | `e0f3036c4f9f3aa788c5334b41c0a20b7293b4a51db5358b0bc3a7d28c304023` |
| 2 | `image_226e2f30000115QHi7Rac2U65j` | `33ee3ea2a4fdd41d3feede32a19e2cf8fac98b084b79ce6bbfe68da2cee3361c` |

## What CAVE is

Tiles 10-32 are solid: **magenta rock** and the **grey stone-brick** ledges/stairs. Tiles 0-9 are the black
teal-gridded back wall and wall torches. The strips are floor/ceiling bands with many 1-tile notches and fields
of thin stalagmite columns (1-tile gaps between them). 5 doors (`CAVE-1`..`CAVE-5`); the original draws **no door
art** (transition tile 5 is plain wall), so painted doors stay unmeasured and use the original door records.
Enemies: FROG and BEE (art not redone yet). Strip 2 has a small rock formation (crooked pillar + three knobs).

## Collision (measured from the picture, tile layout as a guard)

`derive_lake_collision(..., 'CAVE', cave_material, .7, 3, fill_mass=True)`:

- `cave_material`: vivid magenta rock (`r>=110, b>=90, g <= 0.6*min(r,b)`) or light grey stone brick (all channels
  >=120, spread <=55). The very dark teal wall, orange torches and black pits never match.
- The tile map says where solids are; the picture gives each top and underside. In the paintings no scenery cell is
  painted as solid and only a handful of edge cells of the stalagmites are less than 40% covered.
- `fill_mass` keeps every block under another block solid (as in BASE).
- **No painted doors.** The original draws no door art (transition tile 5 is plain wall), so `derive_lake_collision`
  skips door measuring for CAVE and the original door records are used. All five arrivals were checked: free of rock
  and standing on a painted floor top.
- `remastered.js` draws the closed-door overlay only for doors with a measured painted opening, so CAVE shows no stray
  32x32 patch of the plain-wall transition tile over the painting (regression in `tests/test_remastered.mjs`).
- Join seams are kept out of rock and brick (`assemble_panels`).

Tests: `tests/test_cave_area.py` (material, no door measuring, open slots and solid cells vs. the tile map).

## Enemies (frog and wasp-bee, painted)

Own illustrations in the same style as the other enemies: input 1 is the original sprite on white
(`forest_cover/original_frog_white.png`, `original_bee_white.png`, three 16x16 frames each at 16x), input 2 is
`forest_cover/bird_actions.png` for style. Outputs `forest_cover/frog_actions.png` and `bee_actions.png` (three equal cells
on white; copies in `backups/cave_v1/`), tool-selected `openai/gpt-image-2.6-flare`.
`ForestIllustration.load_cave_enemies` crops each sheet with one shared box (the body stays in place) and registers 64x64
frames. FROG has one bank. BEE is drawn facing LEFT (bank 0, as the original); bank +3 (right) is its exact mirror. BEE is
shared by Cave, Shed and Castle, so those areas get it too.

| Enemy | Job | SHA-256 |
| --- | --- | --- |
| FROG | `image_226f1f4ad001A6au0nzulEhDvB` | `6adc0484a83d5154bc0211efe26d964a3560838c9ec781ba1562cf73f8e2bdcd` |
| BEE | `image_226f20571001R9vHROJQKBU3wO` | `b0e7b728f2e4ad232df61ab65d5aab3f2da7bf4a5c8a63399c7b19bbb5ecbd3f` |

```text
FROG: Create a production sprite strip of THREE animation frames of the SAME cartoon cave FROG enemy for a retro adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel-art sprite: three frames of a front-view green frog doing a jump cycle: frame 1 a low squat with wide folded legs, frame 2 stretching up with bent legs, frame 3 tallest with long legs extended wide and the body lifted. It has two big bulging pale-lime eyes on top of the head, bright coral-red cheek patches at the sides of the head, a darker red mouth line and red-brown inner thighs, a green body: keep this identity, colours and the proportions of each pose. IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outlines, smooth cel-shaded airbrush highlights, saturated colours, friendly chunky comic shapes); use image 2 only for style. Paint a plump glossy emerald-green frog with a slightly lighter belly, big pale-lime shiny eyes with small black pupils, coral-red cheeks, a wide mouth, damp specular highlights; the legs follow image 1 exactly in each frame. Show the frog front-on, symmetrical, exactly as in image 1. Three equal square cells in one row; use the SAME scale in all three cells and keep the same ground line near the bottom of each cell, so the frog visibly gets taller from frame 1 to frame 3 as in image 1; generous empty white margin. Pure WHITE background, no captions, no cell borders, no scenery, no shadows, no motion lines. Not pixel art, not photorealistic. Bold readable silhouette that works at 16 pixels.

BEE: Create a production sprite strip of THREE animation frames of the SAME cartoon giant WASP-BEE enemy for a retro adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel-art sprite: three frames of a side-view flying yellow insect FACING LEFT, with a yellow head with one bright pink eye, brown curved antennae pointing up-left, a yellow thorax, a long yellow-and-dark-grey checkered striped abdomen with a stinger pointing down-right, two brown dangling legs, and one pale grey wing that flaps: frame 1 wing folded low and flat behind the back, frame 2 wing raised diagonally up and back, frame 3 wing raised high as a thin vertical-diagonal blade. Keep this identity, colours, pose and direction: the insect FACES LEFT in all three frames. IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outlines, smooth cel-shaded airbrush highlights, saturated colours, friendly chunky comic shapes); use image 2 only for style. Paint a plump glossy golden-yellow insect with dark charcoal stripes on the abdomen, a big shiny pink-magenta eye with a white highlight, brown antennae and legs, a pointed dark stinger, and a translucent pale grey-blue veined wing with highlights; the body stays in the same place and size in every frame and only the wing moves, exactly as in image 1. Three equal square cells in one row, the insect centred at the same position and scale in each cell with generous empty white margin. Pure WHITE background, no captions, no cell borders, no scenery, no shadows, no motion lines. Not pixel art, not photorealistic. Bold readable silhouette that works at 16 pixels.
```

## Prompts

Opening paragraph (all strips): "Paint a faithful high-resolution late-1980s illustrated comic remaster of CAVE strip N
of the game Captain Comic. INPUT 1 is an exact layout guide with THREE HORIZONTAL SCENERY PANELS stacked vertically (no
gutters), each 768x160 logical pixels, overlapping windows into ONE continuous horizontal world: top panel world
x=0..768, middle x=640..1408, bottom x=1280..2048. Produce exactly the same three stacked panels with NO gutters,
borders, captions or HUD, edge to edge, panel boundaries at exactly one third and two thirds of the image height. The
128-pixel overlaps at adjacent panel ends must show the identical scenery. INPUT 2 is ONLY the rendering style to follow
(rich painted comic-cover look, bold clean dark ink, lush saturated colour, smooth shading); do not copy its scene."

```text
Re-imagine every object as a fully painted illustration while keeping its position, size and silhouette registered to the guide. The setting is a deep fantasy UNDERGROUND CAVERN with ancient masonry, side-on orthographic view, no perspective.

MOST IMPORTANT, FOREGROUND VERSUS BACKGROUND MUST BE UNMISTAKABLE AT A GLANCE. FOREGROUND (the walkable game surface): every MAGENTA area of the guide is solid cave rock painted as vivid saturated magenta-violet crystalline rock with a thick BLACK ink outline, bright pink rim-lit top edges, faceted crystal strata and a darker purple underside; keep it the brightest, most saturated thing in the picture and keep its silhouette, every ledge height, step, stalagmite column and gap exactly where the guide has them; the many tall thin magenta columns are crystal stalagmite spikes of exactly the guide's width and height with the narrow dark gaps between them kept open. Every pale GREY BRICK ledge, walkway or staircase in the guide is solid cut-stone masonry in light warm grey bricks with a thick black outline and a bright top edge, exactly where the guide has it. BACKGROUND (everything dark teal and black in the guide with the fine dotted grid): the cave back wall is a VERY DARK blue-teal old stone brick wall, low contrast, desaturated, no ink outline, no highlights, at least three times darker than the foreground, with only faint brick seams; it must contain NO magenta and NO light grey bricks.

THE PITS: every pure black rectangle notch or gap in a floor in the guide is an open bottomless pit. Paint each as pure black void with NO wall pattern and NO texture so it is clearly darker than the dark teal back wall, and never bridge it.

Details exactly where the guide has them: small iron-bracket wall torches with orange flames and a soft orange glow on the wall around them (glow only inside the dark wall, never on the rock). Each object must be one coherent drawing: no tile seams, no grid lines, no dotted pattern, no repeated stamp look. No sun disc, fog, vignette, text or UI. Scenery only: NO hero, NO enemies, NO pickups, NO particles.
```

Strip content paragraphs:

- **0**: top panel: a magenta cave ceiling and left wall, a magenta overhang slab, a long light grey brick walkway on magenta
  rock with narrow black pits cut into it toward the right and stepped grey brick blocks; middle panel: large separate
  magenta rock blocks with narrow slots between them under a long grey brick walkway, a row of torches; bottom panel:
  floating small grey brick ledges in a dark cavern, magenta rock floor at the bottom corners and torches.
- **1**: top panel: a magenta ceiling with a diagonal left corner, a grey brick ledge on a sloping magenta mass at the
  left, a stepped magenta mound and a field of tall stalagmite spikes of varied heights at the right; middle panel:
  hanging magenta stalactite pillars under the ceiling mass, a magenta floor with small stalagmite spikes, a raised
  plateau and another spike field; bottom panel: stalagmite spikes at the left, a magenta staircase rising to the right
  and a tall magenta wall at the far right, torches in the dark.
- **2**: as 1, plus: "The small dark-magenta figure and three small round blobs on the raised rock in the middle panel are
  just rock formations: a short crooked vine-wrapped crystal pillar and three small round mushroom-like rock knobs, solid
  and part of the rock." Top panel: a magenta ceiling with a small stalactite, a big magenta slope at the left with a grey
  brick staircase down its edge, a stepped mound and a spike field, torches; middle panel: stalactite pillars, a raised
  plateau with the pillar and three knobs, floor columns and a spike field at the right; bottom panel: stalagmite spikes at
  the left, a magenta staircase up to a plateau, a tall magenta wall at the right and torches.
