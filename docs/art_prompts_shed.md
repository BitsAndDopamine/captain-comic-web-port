# SHED (stone storeroom with toy cubes): painted scenes, collision and enemies

Sixth painted area after Forest, Lake, Space, BASE and CAVE, same art-first pipeline (`tools/remastered_scenes.py`,
`tools/painted_collision.py`, manifest v7 scenes with `collision`; painted runs use the practice score board, Original
mode is untouched). Back up `local-art/`; it is git-ignored and generation is not deterministic.

## What SHED is

A stone castle storeroom. Solid tiles are the **light grey brick masonry** (ceilings, floors, pillars, ledges, the
thin slat ledges with a red handrail) and the **coloured square cubes** (blue, green, red, magenta, cyan; towers and
single cubes). The dark grey brick wall, the landscape windows and the red arches are scenery. The floor row is mostly
open (pit columns: 59 / 34 / 61 of 128), so a bottomless gap is the normal case. 4 doors (`SHED-1`..`SHED-4`), all
2x2-tile teal double doors. Enemies: BIRD, BEE (new art), BALL (new art, shared with Castle).

## Paintings

`python3 tools/remastered_scenes.py SHED` writes the stacked guides (x=0/640/1280) to
`local-art/remastered/shed_scene/SHED_{n}_panels_guide.png`. **Pits are drawn pure black in the guide only**
(`VOID_PITS`): the dark brick wall would otherwise show through every gap. Inputs per strip: the guide, then
`forest_scene/FOREST_0_painted_panels_v3.png` as style reference. Outputs `shed_scene/SHED_{n}_painted_panels.png`
(1586x992; copies and guides in `backups/shed_v1/`), all with the tool-selected **`openai/gpt-image-2.6-flare`**.
`SHED_LAYOUTS` splits the panels at exact thirds.

| Strip | Job | SHA-256 |
| --- | --- | --- |
| 0 | `image_226f9b6c3001bG3BcfBKhbRCDU` | `fab0902c042773e03434114d849ccd98c21c5efca240f54954efa572813ace48` |
| 1 | `image_226f9d2bd001XdSGj6MCECcL7a` | `57f7c1a3125e9296151cb23b61db48d121b24851aa0e719b55aed76f0ee56077` |
| 2 | `image_226f9eebc001ML4NBmFAJuhrID` | `1eb74a688ba981306248d2a37d8c1f5951e964507bf2a349fe7875f6c9c877bb` |

Common prompt (after the same guide/panel/overlap/style opening paragraph as BASE and CAVE; strip content follows):

```text
Re-imagine every object as a fully painted illustration while keeping its position, size and silhouette registered to the guide. The setting is the interior of an old stone castle storeroom full of giant painted wooden toy building blocks, side-on orthographic view, no perspective.

MOST IMPORTANT, FOREGROUND VERSUS BACKGROUND MUST BE UNMISTAKABLE AT A GLANCE. FOREGROUND (the walkable game surface): every LIGHT GREY BRICK mass, ceiling, floor and ledge in the guide is solid pale warm limestone masonry in light cream-grey cut blocks with a thick BLACK ink outline around each mass, a bright rim-lit top edge and a darker underside; every COLOURED SQUARE BLOCK in the guide (blue, green, red, magenta, cyan) is a glossy painted wooden toy cube with a thick black outline, bevelled edges, a small stamped square emblem and strongly saturated colour, and stacked cubes read as one tower; keep every top surface, step, width and gap exactly where the guide has them. BACKGROUND (everything DARK grey brick in the guide): the wall is VERY DARK charcoal blue-grey old brick, low contrast, desaturated, NO ink outline, no highlights, at least three times darker than the foreground masonry, only faint mortar seams; it contains no cubes and no light stone. The landscape windows are recessed stone-framed openings with a dark frame showing a muted, hazy, slightly desaturated painted vista of grey mountains, pine trees and a lake, clearly less bright and less saturated than the foreground, and framed by the dark wall, not by outlined foreground masonry.

THE PITS: every pure black rectangle at the bottom of the guide is an open bottomless pit. Paint each as pure black void with NO wall pattern and NO texture, so the pale stone bases have obvious black gaps between them, and never bridge it.

Details exactly where the guide has them: the teal double door is painted as an EMPTY dark open doorway of EXACTLY the same size and position with a dark metal frame and no door leaf; a red arched handrail over a small metal grille ledge. Each object must be one coherent drawing: no tile seams, no grid lines, no repeated stamp look. No sun disc, fog, vignette, text or UI. Scenery only: NO hero, NO enemies, NO pickups, NO particles.
```

Strip content: **0** a stepped stone ceiling mass, an alcove with the empty doorway, scattered single cubes, a long stone
band with a landscape window, short pillars, a second window, a stone floor with a red handrail over a grille ledge, and a row
of magenta cube towers on short stone bases with black pits between. **1** (no cubes; stone shelves with red handrails and
rows of thin stone pillars) a ceiling band with a notch, three tiny slat ledges, a big stepped mass and pillars under a window,
a long window at the left, small red-handrail shelves, a doorway on a ledge with three small windows below it.
**2** a stepped ceiling mass with a doorway alcove and a small staircase, rows of three floating cubes, tall towers on blue base
rows (blue, green, red, magenta, blue cubes up to a single cube), and a stone chamber with a doorway at the lower right.

## Collision (measured from the picture, tile layout as a guard)

`derive_lake_collision(..., 'SHED', shed_material, .7, 3, visible=.5, fill_mass=True)`; doors with
`measure_door(double=True)` (the painted opening is a dark rectangle; the original teal door art is drawn over it as in BASE).

- `shed_material`: cream limestone (`r>=150, g>=135, b>=90, r>=b+15, r-b<=120`) or a saturated cube (`high>=110`,
  `high-low>=85`, `low<=0.45*high`). The very dark wall, metal frames, black pits and the muted window vistas do not match;
  sky and water have too little spread relative to their brightness (the ratio test removes a stray rectangle in a window).
- **Visible blocks are solid** (`visible=.5`): the painter added a cube on top of several towers in strip 0 (25 cells), and
  the picture is what the player sees, so those cells are solid in the painted collision. Original is unchanged.
- `fill_mass` keeps every block under another block solid (cube towers have dark bevels).
- **Headroom** (`headroom=True`, `ensure_headroom`): a painted underside or floor top can sit a few pixels off the tile
  grid, which left the stone door chamber in strip 2 only 30.25 px tall for a 32 px hero (the walk-to-every-door test
  caught it). Where a ceiling and a floor face each other with a gap of 24..32 px, the ceiling's underside moves up by
  the deficit (the picture is not changed). Only SHED uses it so far.
- Join seams are kept out of stone and cubes (`assemble_panels`).

Tests: `tests/test_shed_area.py`, plus SHED in `test_remastered_scenes.py` and `test_forest_scene_registration.py`.

## Enemies

BIRD and BEE reuse the new art (Forest and Cave). **BALL** (striped toy ball, also in Castle): input
`forest_cover/original_ball_white.png` then `bird_actions.png`, output `forest_cover/ball_actions.png`
(sha256 `3e5296f9bc7347bd2ee129a294bfb60d3319ce08e925f0146ac73ef3f437dd44`, job `image_226fdde4b001Bhy4PP7USQhGoe`),
loaded by `ForestIllustration.load_shed_enemies`. The stripe order of every frame matches the original.

```text
Create a production sprite strip of FOUR animation frames of the SAME cartoon bouncing striped toy BEACH BALL enemy for a retro adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel-art sprite: four frames of a round ball with four vertical colour stripes (like meridians on a globe) that rotate sideways from frame to frame. Reading each frame left to right the stripe order is: frame 1: green, blue, red, magenta; frame 2: magenta, green, blue, red; frame 3: red, magenta, green, blue; frame 4: blue, red, magenta, green. Keep exactly this colour order per frame (the pattern just rotates one stripe per frame). The colours are bright grass-green, royal blue, coral red and vivid magenta. IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outlines, smooth cel-shaded airbrush highlights, saturated colours, friendly chunky comic shapes); use image 2 only for style. Paint a plump perfectly round glossy inflated toy ball with four curved meridian stripes that bulge in the middle and narrow towards the top and bottom poles, a thin dark ink line between stripes, a bright glassy specular highlight at the upper left in every frame, soft shading on the lower right. Same ball, same size, same position and same lighting in all four frames; only the stripes rotate, exactly as in image 1. No face, no limbs, no motion lines. Four equal square cells in one row, each ball centred at the same position and scale with generous empty white margin. Pure WHITE background, no captions, no cell borders, no scenery, no shadows. Not pixel art, not photorealistic. Bold readable silhouette that works at 16 pixels.
```
