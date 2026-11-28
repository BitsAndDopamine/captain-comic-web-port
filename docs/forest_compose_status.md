# Forest remaster: current state (compositor experiment SHELVED)

**Decision:** the user chose to keep the shipping painted-scene pipeline (art-first
collisions, manifest v7). The compositor described below is shelved, not deleted,
and nothing depends on it.

Status snapshot of the Remastered Forest work. Read this first; it supersedes the
"current" claims in older docs where they conflict. Nothing here has been committed.

## TL;DR

- **Shipping pipeline (still active, unchanged):** three AI-painted whole-strip
  masters are cropped into 8192×640 scenes (`tools/remastered_scenes.py`), and
  *collision is adapted to the painting* (`tools/painted_collision.py` →
  manifest v7 `scene.collision`, `web/src/painted_terrain.js`). Runs that use it are
  forced onto the practice score board. See `art_first_collisions.md`.
- **Known problem with that pipeline (the reason for the new experiment):** the
  generated paintings do **not** line up with the level data. Stumps, branches, stone
  ledges, pits and walls sit several logical pixels away from their original
  positions, and no amount of warping fixed it (warping was removed because it
  distorted the pictures). Collision adaptation only hides this and changes gameplay.
- **New experiment (not wired in, unfinished):** `tools/forest_compose.py` repaints
  each strip *from the original layout* using new AI-generated material swatches,
  so every shape lands exactly where the original collision map has it. Original
  collision can then be used unchanged. It runs and produces promising output but
  has known defects and **is not used by the exporter, game, manifest or tests**.

## What exists on disk

### Active (old) pipeline — works, 261 tests passed at last full run
| File | Role |
| --- | --- |
| `tools/remastered_scenes.py` | `export_scenes()`: crops the three painted masters (`MASTER_LAYOUTS`), writes `web/assets/remastered/scenes/FOREST_{0,1,2}.png`, adds `collision` + `revision` per scene |
| `tools/painted_collision.py` | measures ground/wood/ledge/rock/door shapes from the painting → collision rectangles |
| `web/src/painted_terrain.js` | `PaintedTerrain`, `paintedPlayerTick`: precise-surface movement used only when a scene has collision |
| `web/src/main.js`, `player.js`, `doors.js`, `remastered.js` | `Game.setPaintedScenes`, painted doors, manifest v7 validation |
| `tools/forest_scene_registration.py`, `tools/forest_trees.py`, `tools/forest_trunks.py` | **historical/inactive** image-warping and tile-seam repair experiments; no longer called by the exporter |

### New experiment — present but unintegrated
- `tools/forest_compose.py` (untracked). Entry point
  `python3 tools/forest_compose.py` → writes
  `local-art/remastered/forest_compose/FOREST_{0,1,2}.png` plus previews. Runs in
  about one minute. Nothing imports it (verified by grep).
- `local-art/remastered/forest_materials/*.png` (git-ignored): seven new swatches,
  recorded below.
- `local-art/remastered/forest_compose/` (git-ignored): the three composed strips
  and preview crops (`view_*_a.png`, `overview_0.png`).

## How the compositor works

1. Render the original strip (tiles → 2048×160 RGB) and keep the tile-id grid.
2. Classify every pixel from its exact EGA colour and tile id: stone, roof,
   foliage, wood, ground, ledge (tile 81, rows 0–8), step (84–86), rock (82/83),
   door (48/49), decor (50, 52, flowers in 51), stars (61/62), grass tufts.
   Tile facts verified from the data: 51/54/55 are fence; 69/70 branch stubs
   (top 9 rows only); 71–75 stems; 76–80 ground with the grass line at the cell top
   (y = row·16); 81 slab at the cell top; 84–86 castle/gatehouse stoops.
3. Close dither speckles (3×3), upsample masks 4× with a small blur, and fill each
   class with a **world-space** texture (mirror-tiled, so no tile seams) plus
   shading derived from the silhouette (inner depth, cylinder shading for trunks,
   rim light, ink outline). Foliage edges follow the leaf texture itself.
4. Window/door openings are black holes enclosed by stone; they get a dark interior
   and a limestone frame. The runtime still draws the real door tiles over them.
5. Ledges and steps are limestone slabs whose top edge is flush with the collision
   top. Ground is soil with a grass layer whose top is the original surface line.

No collision, tile, map or door data is read-modified. If this approach is adopted,
scene entries would carry **no** `collision` (the game then uses the original DOS
terrain, normal score board, original door rectangles).

## Observed state of the experiment (honest assessment)

Strip 0 start (castle) was inspected visually and **fits the original layout**:
crenellations, towers, door cell, stoop and ground line are where the map puts them,
the swatch materials look consistent, and the render is seam-free. Strips 1 and 2
were rendered but **not yet inspected**; foliage, wood (trunks, stumps, fences),
rocks, flowers and the long ruined wall have **not been reviewed at all**.

Known defects seen so far:
1. **Spurious window frames.** Tiny black mortar/dither holes next to real windows
   and the stoop are detected as "openings" and get frames, drawn as small "+"
   marks. Fix: label hole components and keep only ones with area ≳ 10 px.
2. **Possible sky discontinuity** above the castle wall (a visible tone change near
   x≈32 logical). Sampled pixel values differ between x=60–100 and x≥200 at y≈150
   (the left values are the tower/wall region), so this may simply be the wall edge,
   but it was not resolved.
3. Unreviewed risks: trunk bark grain is vertical for horizontal branches; leaf
   fringe on canopies; grass tuft mask; the 3×3 closing may fill narrow real gaps;
   `enclosed_holes` is restricted to stone so canopy pockets are not misread.
4. Runtime is ~20 s per strip, ~60 s total; memory use is a few hundred MB.

## Not done (needed before this can ship)

- Fix defects above and review all three strips at full size (trees, stumps,
  fence, ledges, pits, wall, gatehouse).
- Add a verification test: composed ground tops, ledge tops and stem columns match
  the original tile geometry within 1 logical pixel (the whole point of the method).
- Wire into `export_scenes()` (new `scenes` entries without `collision`; manifest
  schema/validators in `remastered.js` currently **require** `collision`, version 7).
- Decide the fate of the old path: `painted_collision.py`, `painted_terrain.js`,
  practice-score forcing, `forest_scene_registration.py`, `forest_trees.py`,
  `forest_trunks.py` and their tests become obsolete if the compositor is adopted.
- Update `README.md`, `docs/remastered.md`, `AGENTS.md` to the chosen approach.
- Re-run `python3 tools/export_web_assets.py`, `node --test tests/*.mjs`,
  `python3 -m unittest discover -s tests`, and check the browser for console errors.

## Newly generated material swatches (exact record)

All seven were requested together, tool-selected model
**`openai/gpt-image-2.6-sunburst`** (no override). Each used one reference image
for palette/style only (see "Input"). Outputs are 1254×1254 RGB except limestone
(1561×1007). Generation is not deterministic: **back these files up**; they are
git-ignored. The bark swatch is the earlier
`local-art/remastered/forest_cover/trunk_bark_master.png` (prompt in
`art_prompts_forest_cover.md`).

| Swatch | Job | Input (reference) | SHA-256 |
| --- | --- | --- | --- |
| `foliage.png` | `image_2232d1cbc001wILByF3nrsttUG` | `forest_scene/FOREST_0_painted_panels.png` | `126cfcf68723c7bf6bd2d5866de82112c6e28ad55786c02660220438278f99dd` |
| `masonry.png` | `image_2232d26c7001GxpH9InKTQ9RmR` | `forest_scene/FOREST_1_painted_panels.png` | `729b805617dbfa13f1402cb60547034539e183bff925a6bfea760343fb105e5f` |
| `soil.png` | `image_2232d2e7b0016dz3rzIICmDfcb` | `forest_scene/FOREST_2_painted_panels.png` | `c04c748011319d12e9f46aff8aa44d549a2585926b05224e11361ec6245c13a8` |
| `grass.png` | `image_2232d3672001OpwLm442Y4G8sG` | `forest_scene/FOREST_2_painted_panels.png` | `26025fac03913c4e76a2afbfebea6bc1ff9a6f8d36e024a6e002298f86285a6e` |
| `limestone.png` | `image_2232d3ed1001AivOMgHEouymrb` | `forest_scene/FOREST_1_painted_panels.png` | `70df00550eda5d09242736d9c0a3b8f6404bb3d27e06dd0099f9413995086858` |
| `roof.png` | `image_2232d4645001xMOfb568uihqzl` | `forest_scene/FOREST_0_painted_panels.png` | `ad73ddbd3bc9e25cb708ff5a44e19b3e1c0c444afa190c6b5fab8f312a86d3b1` |
| `sky.png` | `image_2232d4d3e001ZMY8IODQfFSFXp` | `forest_scene/FOREST_0_painted_panels.png` | `e97692733e08d3fecbabb5c699a80cfcdf3b451a23265345c5b25ecb48d4a955` |

Prompts, verbatim (each begins "Create a flat, edge-to-edge MATERIAL TEXTURE SWATCH"):

```text
foliage: ...of dense tree foliage, painted in the same rich late-1980s comic-cover illustration style, colors and clean dark ink as the reference painting (use the reference ONLY for palette and rendering style; do NOT copy its composition). Content: overlapping layered leaves of a lush forest canopy, many medium leaf clusters, bright lime highlights, mid greens, deep emerald and blue-green shadow pockets, thin dark ink between clusters. Uniform flat lighting from the upper left, no perspective, no vignette. Fill the ENTIRE square image with leaves: NO sky, NO tree trunk, NO branches, NO ground, NO fruit, NO text, NO border, NO frame, NO single landmark. Leaf clusters should each be roughly one tenth of the image width so it can be repeated.

masonry: ...of a rough gray fieldstone rubble wall seen straight on, painted in the same rich late-1980s comic-cover illustration style, colors and clean dark ink as the reference painting (use the reference ONLY for palette and rendering style; do NOT copy its composition). Content: irregular rounded-rectangular stones of varied sizes in staggered courses, dark ink mortar gaps, cool blue-gray and warm gray stones with subtle tan highlights on top-left edges. Uniform flat lighting, orthographic, no perspective, no vignette. Fill the ENTIRE square image with stonework: NO sky, NO ground, NO grass, NO windows, NO doors, NO ledges, NO pale slabs, NO text, NO border, NO landmark. Stones roughly 1/12 of image width so it can be repeated.

soil: ...of rich brown earth soil in cross-section: warm chocolate and amber brown soil with embedded small pebbles, tiny roots and dark ink speckles, painted in the same late-1980s comic-cover illustration style as the reference painting (use the reference ONLY for palette and style; do NOT copy its composition). Uniform flat lighting, orthographic. Fill the ENTIRE square image with earth: NO grass, NO sky, NO plants, NO horizon line, NO text, NO border, NO landmark. Pebbles about 1/15 of image width so it can be repeated.

grass: ...of lush bright green grass turf seen straight on from the front: dense upright grass blades and tufts in lime, mid green and deep green with thin dark ink shadows between blades, painted in the same late-1980s comic-cover illustration style as the reference painting (use the reference ONLY for palette and style; do NOT copy its composition). Uniform flat lighting, no perspective. Fill the ENTIRE square image with grass blades: NO soil, NO sky, NO flowers, NO horizon, NO text, NO border, NO landmark. Blades are fine, with each tuft about 1/12 of image width so it can be repeated.

limestone: ...of pale cream limestone slab blocks laid in a single horizontal course: rectangular pale ivory-cream blocks with subtle chips, soft warm shading, thin dark ink joints between blocks, painted in the same late-1980s comic-cover illustration style as the reference painting (use the reference ONLY for palette and style; do NOT copy its composition). Uniform flat lighting, orthographic front view. Fill the ENTIRE image with limestone blocks (blocks each about 1/6 of image width, two or three rows of staggered blocks): NO sky, NO grass, NO wall of gray stones, NO text, NO border.

roof: ...of blue slate roof shingles: overlapping rounded scale-shaped tiles in saturated royal blue with lighter cornflower highlights and navy ink outlines, painted in the same late-1980s comic-cover illustration style as the reference painting (use the reference ONLY for palette and style; do NOT copy its composition). Uniform flat lighting, orthographic, no perspective, no cone shape. Fill the ENTIRE square image with shingles: NO sky, NO tower, NO walls, NO text, NO border. Each shingle about 1/14 of image width so it can be repeated.

sky: ...of a dark navy night sky with a subtle hand-painted brushed gouache texture: deep midnight blue, slightly lighter blue-violet mottling, very low contrast, painted in the same late-1980s comic-cover style as the reference painting (use the reference ONLY for sky color; do NOT copy its composition). Fill the ENTIRE square image: NO stars, NO moon, NO clouds, NO horizon, NO vignette, NO text, NO border, NO landmark. Evenly textured so it can be repeated.
```

## Environment and housekeeping

- Local dev server: `python3` no-cache static server on `http://localhost:8791/`
  from `web/` (restarted this session; it dies when the host restarts).
- Everything is **uncommitted** (`git status` lists ~37 modified/untracked paths).
  `local-art/` and `web/assets/` are git-ignored by design; back up `local-art/`.
- The shipping manifest on disk is still version 7 with `collision` on all three
  Forest scenes (no change was made to exports this session).
- Tests were last run (all green: 78 Python, 183 Node) *before* `forest_compose.py`
  was added; they were not re-run since, but nothing references the new module.
- Superseded-but-present documents: `forest_scene_alignment.md` (warping, inactive),
  `art_first_collisions.md` (current shipping behaviour, may be replaced),
  `art_prompts_forest_scene.md` / `art_prompts_forest_continuation.md` (whole-strip
  painting prompts, still the source of the shipping scenes).
