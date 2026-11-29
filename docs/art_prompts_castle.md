# CASTLE (night castle halls): painted scenes, collision and enemies

Seventh painted area after Forest, Lake, Space, BASE, CAVE and SHED, same art-first pipeline
(`tools/remastered_scenes.py`, `tools/painted_collision.py`, manifest v7 scenes with `collision`; painted runs use the
practice score board, Original mode is untouched). Back up `local-art/`; it is git-ignored and generation is not deterministic.

## What CASTLE is

A grey stone brick hall. Solid tiles are only the **light grey stone slabs/floors/steps** (tiles 77-79) and the
**brown wooden shelves and bracket steps** (tiles 75-76, long galleries and diagonal stairs of single steps). Everything else
is scenery: arched night windows with ivy, torches, topiary, banners, bookcases, wall trophies (swords and shields; these are
tile decoration, not pickups). The floor row has few pits (21 / 0 / 14 of 128 columns). 7 doors (`CASTLE-1`..`CASTLE-7`),
all 2x2 wooden double doors. Enemies: BIRD, BEE, BALL (existing new art) and CUBE (new). The area is dark without the Lantern:
the existing darkness guard hides terrain only, never collision or sprites, and also guards painted scenes.

## Paintings

`python3 tools/remastered_scenes.py CASTLE` writes the stacked guides (x=0/640/1280) to
`local-art/remastered/castle_scene/CASTLE_{n}_panels_guide.png`. **Pits are drawn pure black in the guide only**
(`VOID_PITS`). Inputs per strip: the guide, then `forest_scene/FOREST_0_painted_panels_v3.png` as style reference. Outputs
`castle_scene/CASTLE_{n}_painted_panels.png` (1586x992; copies and guides in `backups/castle_v1/`), all with the tool-selected
**`openai/gpt-image-2.6-flare`**. `CASTLE_LAYOUTS` splits the panels at exact thirds.

| Strip | Job | SHA-256 |
| --- | --- | --- |
| 0 | `image_2270facfc001fliWtQjzmmv04y` | `3c1099a0e290c60db448d4986926fbe75c75ca654ac58f42339f3015c844482a` |
| 1 | `image_2270fcb55001d1jMBqv3x7MUFS` | `bdc6486818be1ea9464fd8d8c85ac56ea9b07901e729cc5a026c0e98b3f7f336` |
| 2 | `image_22711b4e8001j8ISO4p8yxi7eI` | `f32c35da029b9010432b270e4d03b8495c4e627f6e85e58a8122052d05b67bc0` |

**Strip 2 was generated twice.** The first result (`image_2270fec2b001yCYXcaSUiDVYVJ`, kept as `CASTLE_2_attempt1_1536x1024.png`)
came back at 1536x1024 with thin masonry separator bands between the panels, so the fixed panel rows did not fit and
trying to find the real panel rows by matching masks was not reliable. The retry added "NO separator bands ... a 1536:960
canvas, three panels of exactly equal height, the stone floor of each panel touching its bottom edge" and came back at exactly
1586x992. A wrong-size master is rejected by `assemble_panels`, so regenerate rather than rescale.

Common prompt (after the same guide/panel/overlap/style opening paragraph as BASE; strip content follows):

```text
Re-imagine every object as a fully painted illustration while keeping its position, size and silhouette registered to the guide. The setting is the interior halls of a fantasy stone castle at night, side-on orthographic view, no perspective.

MOST IMPORTANT, FOREGROUND VERSUS BACKGROUND MUST BE UNMISTAKABLE AT A GLANCE. FOREGROUND (the walkable game surface): every LIGHT GREY STONE slab, floor, stair block and ledge in the guide is solid light silver-grey cut granite with a thick BLACK ink outline around each mass, a bright rim-lit top edge and a darker underside; every BROWN WOODEN SHELF, plank ledge and tiny bracket step in the guide (including the diagonal stairs of small wooden steps) is a solid bright warm orange-brown oak plank with a lighter top edge, a thick black outline, a red-brown trim and a carved bracket underneath; these two materials are the brightest, cleanest shapes in the picture; keep every top surface, step, width and gap exactly where the guide has them. BACKGROUND (everything else): the castle wall is VERY DARK blue-charcoal old stone brick, low contrast, desaturated, NO ink outline, no highlights, at least three times darker than the foreground stone, only faint mortar seams; all decoration on the wall is clearly dim and secondary: tall arched night windows with grey stone frames showing a deep blue starry sky and a little dark green ivy on the sills, small arched slit windows, wall torches with iron brackets and orange flames with a faint warm glow on the wall only, green potted topiary in red clay pots, heraldic banners, a sword and a small heater shield with a green cross on a red field hung on the wall as dim trophies (decoration only, not a pickup), and bookcases set into the wall in very dark mahogany with black interiors and colourful book spines, much darker and less saturated than the oak shelves.

THE PITS: every pure black rectangle gap in a floor in the guide is an open bottomless pit. Paint each as pure black void with NO wall pattern and NO texture, and never bridge it.

Details exactly where the guide has them: each wooden double door in the guide is painted as an EMPTY dark open stone-arched doorway of EXACTLY the same size and position with a stone frame and no door leaf. Each object must be one coherent drawing: no tile seams, no grid lines, no repeated stamp look. No sun disc, fog, vignette, text or UI. Scenery only: NO hero, NO enemies, NO pickups, NO particles.
```

Strip content: **0** a three-step stone staircase with an empty arched doorway above it, a row of six slit windows, six very tall
windows at the right, oak shelves and floating oak bracket steps, a wide oak shelf under a bookcase, a diagonal oak stair, a stone
chamber with a doorway at the lower right and a stone floor with black pits at the bottom left. **1** two stacked doorways at the
upper left, long oak galleries across all three panels, four bookcases, many windows, swords and shields as wall trophies, a small
oak stair at the far right. **2** a stone staircase with a doorway at the upper left, two huge bookcases, small stone ledges holding
shields, a row of five hanging banners (blue with a fiery sun, green with a red beetle, coral with a white bird, green with a
blue bird, blue with a green crab), an oak balcony with a doorway above a diagonal oak stair at the lower right.

## Collision (measured from the picture, tile layout as a guard)

`derive_lake_collision(..., 'CASTLE', castle_material, .7, 3, fill_mass=True, headroom=True)`; doors with
`measure_door(double=True)` (the painted arched opening is a dark rectangle; the original wooden door art is drawn over it as in
BASE and SHED).

- `castle_material`: light silver-grey granite (all channels >=120, spread <=50) or bright orange oak (`r>=150, r>=g+45,
  g>=b+25, g>=70, b<=110`). The very dark wall, night windows, ivy, dark mahogany bookcases (red below 150), clay pots and pits
  do not match.
- Oak shelves are thin solid rectangles (the plank, not the carved bracket); long galleries are measured as one rectangle.
- `headroom=True` keeps the hero's 32 px between a ceiling and a floor where the painting is a few pixels off the tile grid.
- Join seams are kept out of stone and oak (`assemble_panels`).

Tests: `tests/test_castle_area.py`, plus CASTLE in `test_remastered_scenes.py` and `test_forest_scene_registration.py`.

## Enemies

BIRD, BEE and BALL reuse the new art from Forest, Cave and Shed. **CUBE** (tumbling four-colour gem block that alternates between a
diamond and a square): input `forest_cover/original_cube_white.png`, then `bird_actions.png`; output `forest_cover/cube_actions.png`
(sha256 `eefb4784a2969aae50f6b24cd1b100a93c68dc7fd9aceaf6d36cd8da8cc07466`, job `image_22712a4d8001eInUROHnVnMzkV`), loaded by
`ForestIllustration.load_castle_enemies`. The colour position of every facet in every frame matches the original.

```text
Create a production sprite strip of FOUR animation frames of the SAME cartoon tumbling toy GEM-CUBE enemy for a retro adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel-art sprite: four frames of a spinning object divided into four coloured triangles that alternates between a DIAMOND (a square standing on its corner) and an upright SQUARE (slightly smaller). Frame 1 (diamond): top-left triangle yellow, top-right red, bottom-left magenta, bottom-right green, meeting in the centre. Frame 2 (upright square): the top triangle pointing down is green, the left triangle pointing right is red, the right triangle pointing left is magenta, the bottom triangle pointing up is yellow. Frame 3 (diamond): top-left magenta, top-right yellow, bottom-left green, bottom-right red. Frame 4 (upright square): top triangle magenta, left triangle green, right triangle yellow, bottom triangle red. Keep exactly these colour positions and these shapes in every frame (bright yellow, coral red, vivid magenta, grass green). IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outlines, smooth cel-shaded airbrush highlights, saturated colours, friendly chunky comic shapes); use image 2 only for style. Paint it as a glossy faceted gem block: four bevelled triangular facets with a thin dark ink line between them, a bright specular highlight on each facet's upper edge, a darker rim, a small glassy glint at the centre where the four facets meet. Same object, same size, same centre, same lighting in all frames; only the orientation changes, exactly as in image 1. No face, no limbs, no motion lines. Four equal square cells in one row, each object centred at the same position and scale with generous empty white margin. Pure WHITE background, no captions, no cell borders, no scenery, no shadows. Not pixel art, not photorealistic. Bold readable silhouette that works at 16 pixels.
```
