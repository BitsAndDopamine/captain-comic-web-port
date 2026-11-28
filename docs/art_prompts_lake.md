# Lake level: painted scenes, collision and enemies

Second painted area after Forest, using the same art-first pipeline
(`tools/remastered_scenes.py`, `tools/painted_collision.py`, manifest v7 scenes with
`collision`; runs on painted scenes use the practice score board, Original mode is
untouched). Back up `local-art/`; it is git-ignored and generation is not deterministic.

## Paintings

Guides come from `python3 tools/remastered_scenes.py LAKE` (stacked 768x160 windows at
x=0/640/1280, as for Forest). Inputs for each strip: `lake_scene/LAKE_{n}_panels_guide.png`,
then `forest_scene/FOREST_0_painted_panels_v3.png` as the style reference. Outputs
`lake_scene/LAKE_{n}_painted_panels.png` (1586x992; copies in `backups/lake_v1/`).
All three used the tool-selected **`openai/gpt-image-2.6-flare`**.

| Strip | Job | SHA-256 |
| --- | --- | --- |
| 0 | `image_223b526b5001xtlpMcnqnu527X` | `54e14ecfc1e40e88dd407868c3ee15e96c64cc2a3a62fde59166a4ec475d8f1b` |
| 1 | `image_223b53d1c001YtsDPo6dgrcqUH` | `21f26206288860b6a9347a94a042ae062b6a5a6d06276ca3b026b63ce70ad0d3` |
| 2 | `image_223b557ec001i4L7crRphC3H09` | `a181891e7544770c9793b80b65de041c31a2876bfe3e5fbe8890e12efdba5f91` |

Common prompt (strip-specific content follows it). Doors are asked for as EMPTY dark
doorways so `measure_door` can find them; the game draws the closed door panel.

```text
Paint a faithful high-resolution late-1980s illustrated comic remaster of LAKE strip N of the game Captain Comic. INPUT 1 is an exact layout guide with THREE HORIZONTAL SCENERY PANELS stacked vertically (no gutters), each 768x160 logical pixels, overlapping windows into ONE continuous horizontal world: top panel world x=0..768, middle x=640..1408, bottom x=1280..2048. Produce exactly the same three stacked panels with NO gutters, borders, captions or HUD, edge to edge, panel boundaries at exactly one third and two thirds of the image height. The 128-pixel overlaps at adjacent panel ends must show the identical scenery. INPUT 2 is ONLY the rendering style to follow (rich painted comic-cover look, bold clean dark ink, lush saturated colour, smooth shading); do not copy its scene.

Re-imagine every object as a fully painted illustration while keeping its position, size and silhouette registered to the guide. DAYTIME scene: bright cyan sky with soft white cartoon clouds, layered blue-grey mountains with lighter grey peaks and pine-tree lines on the distant shore, and a flat teal-blue LAKE as a backdrop band (the water surface is the same teal band in the guide; keep it flat, with gentle painted ripples only). The game platforms float on the lake: stone-brick platforms with a mossy grass top edge and rope-and-post railings (round posts joined by drooping rope chains), wooden docks and piers on timber poles with planked decks, rope railings, diagonal braces and stepped ramps, small stone buildings with blue roofs and a doorway (paint the red door as an EMPTY dark open doorway of EXACTLY the same size and position, with a stone frame), small floating stone slabs with grass. Keep EVERY platform top surface, platform width, gap between platforms, step and ramp exactly where the guide has them; gaps between platforms stay open water all the way to the image bottom and must never be bridged. Each wooden pier, stone wall and building must be one coherent drawing: no tile seams, no grid lines, no repeated stamp look. Side-on orthographic view, no perspective, no sun disc, fog, glow, vignette, text or UI. Scenery only: NO hero, NO enemies, NO pickups, NO particles.
```

Strip content sentences: **0** grassy stone platforms with rope railings in a row with open gaps
on the left; a wooden pier complex with stepped ramps and a blue-roofed stone building with a
double door on the central deck; small floating grassy slabs and longer platforms on the right; a
second blue-roofed building with a door at the far right of the lower platform. **1** stone
slabs and a grassy block, a long low stone causeway, small floating grass slabs and a pole
platform; separate wooden platforms on poles over open water leading to a long wooden walkway;
more pole platforms; a grassy stone block at the lower right; NO doors. **2** stone platform with
a blue-roofed building and door, a big stepped masonry hill with a second building/door and a
tall tower wall; stone wall block, the rocket on a wooden pier with a red "Tour the Moon" sign
(sign text kept) and an empty hatch doorway; floating slabs and piers; a tall stone tower and
piers on tall poles; a tiny distant castle on the shore.

`MASTER_LAYOUTS` row splits for Lake (`LAKE_LAYOUTS`) were measured from the sky/water cut
between panels (there are no dark divider lines this time).

## Collision (measured, not hand-tuned)

`derive_lake_collision`: the original tile map says *where* platforms are (exposed runs of
solid cells); the picture says *how*: the top is the first painted row, with a transition from
open air, that is at least 80% platform material for 2 logical px (rope chains and posts are
thinner); left/right follow the painted material; the underside follows the painted thickness
(decks) or the original mass (masonry). Doors are measured by `measure_door` on the original
door records; a narrow stoop (the rocket stairs) gets steps of at most 6.4 px. Tests:
`test_painted_terrain.mjs` (walks to every door), `test_remastered_scenes.py` (both areas).

## Enemies

- **Fire ball (`FB`)**: the shared fireball master (`fireball_master.png`) in three growing sizes
  (34/46/60 px) recoloured crimson/coral with a white-hot core (`forest_items.enemy_fireball_frames`).
- **Bug-eyes (`BUG`)**: new illustration, job `image_223c29d1a001Icb2uzLCt3Qbmp`
  (`bug_actions.png`, 2126x740, SHA-256 `73011eb04532079d5a6928f21c613c6f117d802404a6ca53945579f4d16731c2`),
  inputs `original_bug_white.png` (the 3 original frames) then `bird_actions.png` for style.

```text
Create a production sprite strip of THREE animation frames of the SAME cartoon flying enemy for a retro space-adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel-art sprite (three wing-flap frames of a BUG-EYES creature): keep its identity and colours. IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outlines, smooth cel-shaded airbrush highlights, saturated colours, friendly chunky comic shapes); use image 2 only for style. The creature: a plump round RED body with a lighter coral belly, two big round BLUE eyes with dark pupils and white highlights set wide apart on a rounded head, a small YELLOW beak-like mouth, two short coral dangling legs with tiny feet, and two large translucent glassy wings made of a light grey-white lattice (checkered, like a dragonfly wing with gray veins) sticking out at the upper left and upper right of the body. Front view, symmetric. Frame 1: wings raised high and spread. Frame 2: wings out level. Frame 3: wings angled down. Same body, eyes, mouth and legs in every frame; only the wings (and a slight leg response) change. Three equal square cells in one row, each creature centred at the same position and scale with generous empty white margin. Pure WHITE background, no captions, no cell borders, no scenery, no shadows. Not pixel art, not photorealistic. Bold readable silhouette that works at 16 pixels.
```

Both sprites are shared with the other areas that use them (the registration is by original
source bytes), so they carry over automatically.
