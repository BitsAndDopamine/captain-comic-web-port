# Forest whole-scene pilot: exact art record

This is the historical record of the approved first strip. The user subsequently
requested the rest of Forest; [strips 1–2 and their exact prompts are recorded
here](art_prompts_forest_continuation.md). All three now have complete paintings.
The strip-0 master and exported art remain unchanged.

This user-approved experiment replaces tile-based scenery in **Forest strip 0
only**. It supersedes the earlier no-panorama direction for this pilot, not for
all areas. Static architecture, ground and whole trees are painted together;
actors, pickups, effects and moving door panels remain separate.

## Inputs and generation

Input order:

1. `local-art/remastered/forest_scene/FOREST_0_panels_guide.png`
2. `local-art/remastered/forest_cover/cover_reference.jpg`

The cover reference is the previously supplied Captain Comic II cover, locally
backed up from
`https://upload.wikimedia.org/wikipedia/en/6/6c/Captain_Comic_II_Fractured_Reality_cover.jpg`.

Output: `local-art/remastered/forest_scene/FOREST_0_painted_panels.png`

Tool-reported model: **`openai/gpt-image-2.6-flare`** (no model override).
Job: **`image_21ee93663001d97HDm2eIlOhAi`**.
Actual master dimensions: **1586×992**. Three 1586×330 painted panels start at
y=0, 331 and 662. The two separator rows are excluded during export.
Master SHA-256: `45707a063e78b955f3baf0c4fbf4448500b30485d81ed560cdc2e1de11e959ee`.
A local safety copy and prompt are kept in the ignored
`local-art/remastered/backups/forest_scene_v1/`; copy them off this machine too.

Exact prompt:

```text
Paint a faithful high-resolution 1980s illustrated comic-cover remaster of this Captain Comic Forest game scenery. INPUT 1 is an exact composition/layout guide containing THREE HORIZONTAL SCENERY PANELS stacked vertically, each 768 pixels wide by 160 pixels high in logical coordinates. Produce exactly the same THREE stacked panels with NO gutters, NO borders, NO captions, NO HUD. Output a 3072 x 1920 image if possible (three panels, each 3072 x 640). Keep panel boundaries exactly at one third and two thirds of the image height. These are overlapping windows into ONE continuous horizontal world, NOT three different worlds. Top panel covers world x=0..768, middle x=640..1408, bottom x=1280..2048; the overlapping 128-pixel scenery at adjacent panel ends must depict the same objects and colors. INPUT 2 is ONLY the desired rich illustrated comic-cover rendering style; do not insert its people, text or composition.

Preserve the guide's exact side-on orthographic game layout, scale, camera, object positions, ground surface heights, castle towers, door openings, wall mound silhouette, tree trunk centers and canopy extents. Do NOT move, add, delete, enlarge or rearrange gameplay terrain. Keep the night sky dark navy, sparse tiny stars, gray stone castles and walls with blue conical roofs, warm amber-brown tree trunks, lush natural green canopies and grassy earth. Render each complete tree and castle as a single coherent drawing with organic connected branches, natural flared roots, continuous foliage and consistent stonework. No repeated tile borders, no black grid lines, no seams through trees or architecture. Detailed clean comic inks and smooth rich painted cover shading, beautifully illustrated rather than pixel art or a filtered upscale. Natural believable bark grain; avoid stacked tree collars, cylindrical pipes, horizontal bark rings, squashed leaf patterns or obvious tiled textures. Keep every walkable ground line and opening registered to the guide. Do not add foreground scenery that hides the walkable surface. No perspective floor, no horizon reinterpretation, no added mountains, moon, fog, glow, vignette, labels or UI. Scenery only: NO hero, NO enemies, NO birds, NO pickups, NO weapons, NO particles. The red castle doors in the guide must instead be empty dark open doorways of EXACTLY the same width, height and position, with an attractive stone surround; moving door panels will be drawn separately by the game. Preserve the composition all the way to every outer edge; no margins.
```

## Local preparation (no further image requests)

```sh
python3 tools/export_web_assets.py
python3 tools/remastered_scenes.py   # regenerate original, actor-free guides only
```

`remastered_scenes.py` renders the complete original 2048×160 scenery strip from
the exported tile/level data. The image reference stacks overlapping 768×160
windows beginning at x=0, 640 and 1280, enlarged 2× with NumPy. Full castles/trees
are visible as scene compositions; no enemies, HUD or pickup records are drawn.
This avoids a very thin 13:1 image request without going back to a tile atlas.

Normal export reads the separately preserved painting, excludes separator rows,
resamples each panel to 3072×640 and assembles an **8192×640** RGBA panorama. It
chooses low-difference joins inside the 128-logical-pixel overlaps, penalizes cuts
through brown trunks, and feathers a narrow band. Current joins are at logical
x=677 and x=1353.25. The image service supplied fewer source pixels than requested;
the exported backing resolution does not imply 8192 native generated pixels.

The original stone treads (tile IDs 81/84) are registered as continuous limestone
ledges at their collision tops; painted rocks are left intact. The 32×32 door
opening at (96,96) is cleared to opaque black. Closed door panels are separate HD
overlays; the existing door-opening/shutter animation then draws over that same
rectangle. No pickup, actor, projectile or particle is baked into scenery.

`manifest.json` version 6 has a separately validated `scenes` registry, keyed by
area/strip with fixed original logical dimensions and scale 4. The scene camera
uses the same rounded/clamped render camera as actors. World state, collisions,
strip links and game timing are not modified. Other strips retain their previous
tile art. Missing local master means an empty scene registry and ordinary fallback.

## Scope and limitations

- One complete first Forest strip only; the next strip has not been repainted.
- This is an art-direction/playability pilot, not a full painted-collision parity
  claim. Generated decorative silhouettes can drift slightly from original data.
- Whole-scene scenery may vary naturally; shared actors and HUD retain their
  canonical repeated artwork. Original mode is restored exactly when toggled off.
- Prior rejected panorama files are not used. No image service is called by export.
- Guides, masters and exported art remain Git-ignored. Back up the actual painting
  separately: regenerating from an identical prompt is not deterministic.
