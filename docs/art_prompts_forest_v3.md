# Forest scene masters v3 (current shipping art)

Replaces the earlier masters (kept in `local-art/remastered/backups/forest_scene_v1` and
`_v2`). The user asked for completely new Forest images. Pipeline unchanged: three
stacked-panel paintings are cropped by `tools/remastered_scenes.py` (art-first, no
warping) and collision is measured from them (`docs/art_first_collisions.md`).

Installed as `local-art/remastered/forest_scene/FOREST_{0,1,2}_painted_panels.png`
(copies of `*_v3.png`; extra safety copies in `local-art/remastered/backups/forest_scene_v3_source/`).
Back these up off this machine: `local-art/` is git-ignored and generation is not deterministic.

| Strip | Job | Model (tool-selected) | Size | SHA-256 |
| --- | --- | --- | --- | --- |
| 0 | `image_22338ec40001KoU7NERk3I7Y1e` | `openai/gpt-image-2.6-flare` | 1586x992 | `1fd20c121a9c6562a5abc8ec2c10c2f09151b31e1a5ea4b543df8645917a0105` |
| 1 | `image_2234bcae5001moIxa2qtynigXH` | `openai/gpt-image-2.6-sunburst` | 1585x992 | `dad5e7402e48a923bdfccc08b3c6faaf29a0290fbe7b88ef8dc423ceed1f5da6` |
| 2 | `image_2234be27c001XkK4RIvvhgC4OV` | `openai/gpt-image-2.6-sunburst` | 1585x992 | `a1b01e8de572f65664119d85965f98897023e77a75910a2e07459e67ac067fb3` |

Input order: strip 0 = `FOREST_0_panels_guide.png`, then `forest_cover/cover_reference.jpg`.
Strips 1 and 2 = their own `FOREST_{1,2}_panels_guide.png`, then the new strip-0 master
(`FOREST_0_painted_panels_v3.png`) as the style reference.

`MASTER_LAYOUTS` row splits (separator rows excluded) were measured from the dark
divider lines in each image.

## Strip 0 prompt (verbatim)

```text
Paint a brand-new, completely redrawn high-resolution 1980s illustrated comic-cover remaster of this Captain Comic FOREST game scenery. INPUT 1 is an exact layout guide containing THREE HORIZONTAL SCENERY PANELS stacked vertically (no gutters), each 768x160 logical pixels, overlapping windows into ONE continuous horizontal world: top panel world x=0..768, middle x=640..1408, bottom x=1280..2048. Produce exactly the same three stacked panels with NO gutters, NO borders, NO captions, NO HUD, edge to edge, panel boundaries at exactly one third and two thirds of the image height. The 128-pixel overlaps at adjacent panel ends must show the identical scenery. INPUT 2 is ONLY the desired rich painted comic-cover style (saturated, clean dark ink, natural anatomy-like organic shapes); do not insert its people, text or composition.

Do NOT trace or upscale the pixel art. Re-imagine every object as a fully painted illustration while keeping each object's position, size and silhouette registered to the guide: ground surface line and grass top edge, castle towers and blue conical roofs, crenellated walls, door opening (paint the red door as an EMPTY dark open stone doorway with stone steps in front), tree trunk centers and canopy extents, the ruined stone wall outline with its pale flat stone treads at the exact same heights, rocks, fences, flowers and cattails. Night scene: deep navy sky with sparse small stars, warm amber-brown bark with natural grain and flared roots, lush layered green leaves with lime highlights, mossy grass and brown soil along the bottom, gray fieldstone masonry with blue-gray and warm tones, pale cream limestone ledges. Each tree and castle must be one coherent organic drawing: no tile seams, no grid lines, no stacked collars, no repeating textures. Side-on orthographic view, no perspective floor, no horizon, moon, fog, glow, vignette, mountains or labels. Scenery only: NO hero, NO enemies, NO birds, NO pickups, NO particles. Walkable ground and ledges must stay clearly readable and unobstructed.
```

## Strips 1 and 2 prompts

Same text as `FOREST_1_generation_prompt.txt` / `FOREST_2_generation_prompt.txt`
(see `art_prompts_forest_continuation.md`) with these edits: INPUT 2 is the new strip-0
painting; the style list reads "navy sky with small stars, lighting, painted grass,
limestone ledges, gray fieldstone masonry, amber bark and lush layered foliage";
"gutters" added to the no-margins list; strip 1's closing sky sentence ends "dark navy
sky." (no "not black panel outlines"); strip 2's sky sentence is unchanged.
