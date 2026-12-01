# BASE (space station interior): painted scenes, collision and enemies

Fourth painted area after Forest, Lake and Space, same art-first pipeline
(`tools/remastered_scenes.py`, `tools/painted_collision.py`, version-8 scene manifest).
Painted runs use the practice score board; Original mode is untouched. Active masters
are ignored by Git; the owner has a complete external backup.

## What BASE is

A grey station interior. **Only tiles 60-63 are solid** (the turquoise blocks and thin slabs); everything
else is background: wall panels, starfield windows with planets, indicator lamps, consoles, scorch marks,
cracks, orange crystals, a capsule machine, the red "TAMBI" sign and the red double doors. The floor row
has bottom-row pits (8 in strip 0, 10 in strip 1, 9 runs in strip 2, one 20 tiles wide). 8 doors in total
(`BASE-1`..`BASE-8`), all 2x2-tile double doors. Enemies: BUG (art from Lake) and GLOBE.

## Paintings

`python3 tools/remastered_scenes.py BASE` writes the stacked 768x160 guides (x=0/640/1280) to
`local-art/remastered/base_scene/BASE_{n}_panels_guide.png`. **Pits are drawn pure black in the guide only**
(`VOID_PITS`): otherwise the grey wall shows through every gap and pits are invisible (same lesson as Space).
Inputs per strip: the guide, then `forest_scene/FOREST_0_painted_panels.png` as the style reference.
Outputs the active `base_scene/BASE_{n}_painted_panels.png` masters (1586x992), all with
the tool-selected **`openai/gpt-image-2.6-flare`**. `BASE_LAYOUTS` splits the panels at exact thirds.

| Strip | Job | SHA-256 |
| --- | --- | --- |
| 0 | `image_226a90cee001EU1eWz1HwRml0t` | `04a480a06b1548ed48cb519cd314d4b30c82da8b819bc5d1adba41b48508b427` |
| 1 | `image_226a929ef001PeQVxC8u6Rww47` | `fa210052a0876560725c4b84159fe57af12892e45bfa8800fd716496eaa03eb2` |
| 2 | `image_226a948c2001lAROpEfcIBmm3I` | `629dbe24a1f7043a4874ee4665acfa711368304c6221cb3708732a85e05d2600` |

Common prompt (the strip content paragraph follows it; the opening is the same guide/panel/overlap/style
paragraph as the Lake prompt):

```text
Re-imagine every object as a fully painted illustration while keeping its position, size and silhouette registered to the guide. The setting is the INTERIOR of a retro-futuristic alien SPACE BASE, side-on orthographic view, no perspective.

MOST IMPORTANT, FOREGROUND VERSUS BACKGROUND MUST BE UNMISTAKABLE AT A GLANCE. FOREGROUND (the walkable game surface): every TURQUOISE-CYAN block in the guide (the square blocks with a square-spiral emblem, the thin floating slabs, the staircase-shaped mass and the long floors and ceilings) is a chunky glossy turquoise-cyan metal armour block, the brightest and most saturated thing in the picture, with a thick BLACK ink outline around each block group, a bright rim-lit top edge, riveted bevels and a darker teal underside; each run of blocks reads as one solid object with a clear edge. Keep every block top surface, width, step and gap exactly where the guide has them. BACKGROUND (everything that is grey in the guide): the station bulkhead walls are VERY DARK slate-blue-grey painted metal panels with subtle rivets, seams and recessed panel frames, low contrast, desaturated, with NO ink outline and no bright highlights, at least three times darker than the cyan blocks, clearly far behind them.

THE PITS: every pure black rectangle in the floor row of the guide is an open pit. Paint each as a deep black void shaft with a few faint stars and NO wall, NO machinery and NO haze in it, so every pit is an obvious dark vertical hole between the bright outlined cyan blocks. Never bridge a pit.

Details exactly where the guide has them: the starfield windows are real viewports with chunky silver frames showing deep space with painted stars; small wall lamps with red-green indicator lights; computer consoles with a magenta screen and a cyan screen and small buttons; black scorch starburst marks and thin cracks in the wall; orange crystalline growth clumps; a glowing green and magenta energy capsule machine; cracked cyan blocks stay cracked. The red double doors in the guide are painted as an EMPTY dark open doorway of EXACTLY the same size and position, with a silver frame and no door leaf. Each object must be one coherent drawing: no tile seams, no grid lines, no repeated stamp look. No sun disc, fog, glow, vignette, text or UI. Scenery only: NO hero, NO enemies, NO pickups, NO particles.
```

Strip content: **0** a cyan ceiling, rows of wide viewports with pairs of floating slabs, a thick double floor
with narrow pits at its right end; a big staircase-shaped mountain of blocks with two empty doorways;
cracked blocks, scorch marks, orange crystals and the capsule machine in dark alcoves, consoles, a double
doorway and a floor with narrow pits. **1** (adds "the big windows hold the round green, blue and red planets
exactly where the guide has them, smooth striped globes" and "a small red illuminated sign that reads exactly
TAMBI") two stacked doorways at the far left with the sign between them, tall viewports and big planet
viewports, a block staircase up to a doorway, two long floors with wide viewports between them, consoles.
**2** (adds "the small pale dotted teal pieces drifting among the top-left blocks are crumbling rubble: paint
them as dim grey-teal dust, clearly NOT solid") cracked ledges with scorch marks, crystals and the capsule
machine, an empty doorway, floating slabs, big planet viewports, a long console corridor, a stepped block mass
at the lower right with a doorway, and several wide pits.

## Collision (measured from the picture, tile layout as a guard)

`derive_lake_collision(..., 'BASE', base_material, .7, 3, fill_mass=True)`:

- `base_material`: bright turquoise-cyan metal only (`r<=110, g>=120, b>=130, |g-b|<=60, b>=r+60`). The dark
  slate bulkhead, silver frames, planets (blue/green/red) and orange crystals are never material.
- The tile map says where solids are; the picture gives each top and underside, as for Space/Lake.
- Base painted collision uses the original solid cells only (tile IDs 60–63). Do not promote a cyan-looking
  non-solid decoration into a wall: tiles 32/33 are floating broken-wall rubble, including the opening below
  the long crack in strip 0, and must remain traversable even if the painting renders them brightly.
- Scene export overlays source-registered damage details from the untouched tile atlas: tiles 29/30 provide
  the exact wall-crack shape, tiles 32/33 the scattered rubble, and 62/63 the fractured cyan block marks.
  This preserves their original map positions and pixel silhouettes without changing the active whole-scene
  masters or any original files.
- **Double doors** (`measure_door(..., double=True)`): each door is two dark leaves with a silver post
  between them, so the usual flood fill from the centre finds nothing. The opening is the bounding box of
  the dark leaves inside the original 32x32 record; the sill is the block floor under it. A search region
  that falls off the strip edge (the two doors at x=0 in strip 1) is clamped.
- **BASE-4 approach** (strip 1, slot 0): retain its measured sill at y=80, but do not synthesize Lake-style
  stairs down to the lower floor. The narrow ledge and large room below contain no painted staircase; those
  generated steps created an invisible collision mound across the art. `test_base4_keeps_its_real_sill_without_an_invisible_stair_mountain` guards it.
- Join seams are kept out of the cyan blocks (`assemble_panels`).

Tests: `tests/test_base_area.py`, plus BASE in `test_painted_terrain.mjs` (walk to every door),
`test_remastered_scenes.py` and `test_forest_scene_registration.py`.

## Enemies

- **Bug-eyes (`BUG`)**: new art, shared with Lake (see [art_prompts_lake.md](art_prompts_lake.md)).
- **Glow globe (`GLOBE`)**: painted. Job `image_226e300b7001m75S1LsN6w2Ji7` (an earlier request failed because credits had
  run out), saved as `forest_cover/globe_actions.png` (four equal cells on white, sha256
  `3b4dea4dd3c423b3c4e1c862d34403c22f6b9c3ce214ce18f24a295b29606745`).
  `ForestIllustration.load_base_enemies` loads it (64x64 per frame). Inputs: `forest_cover/original_globe_white.png`, then
  `bird_actions.png` for style. Prompt:

```text
Create a production sprite strip of FOUR animation frames of the SAME cartoon floating GLOW GLOBE enemy for a retro space-adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel-art sprite (four frames of a round deep-blue speckled globe with one small glowing red-coral spot that travels around its surface: upper-left corner in frame 1, upper left of centre in frame 2, right of centre in frame 3, lower right in frame 4): keep its identity and colours. IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outlines, smooth cel-shaded airbrush highlights, saturated colours, friendly chunky comic shapes); use image 2 only for style. The creature: a plump perfectly round glossy deep ROYAL BLUE energy globe with lighter sky-blue speckles and swirls, a bright glassy specular highlight at the upper left, a soft inner glow, and ONE small glowing red-coral light spot with a darker red rim sitting on the surface. Frames 1-4: the SAME globe, same size and silhouette, same blue body in every frame; only the red-coral spot moves, exactly as in image 1 (upper-left edge, upper-left of centre, right of centre, lower right edge), and the speckles shimmer slightly. No face, no limbs, no spikes, no halo. Four equal square cells in one row, each globe centred at the same position and scale with generous empty white margin. Pure WHITE background, no captions, no cell borders, no scenery, no shadows, no motion lines. Not pixel art, not photorealistic. Bold readable silhouette that works at 16 pixels.
```
