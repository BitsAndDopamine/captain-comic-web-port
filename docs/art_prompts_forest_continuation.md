# Painted Forest strips 1–2: exact continuation record

The prompts and original generation record below are unchanged. The CURRENT
[art-first policy](art_first_collisions.md) preserves assembled painting pixels
and adapts Remastered collision geometry instead. All local deformation passes
below are historical and inactive. A previous, now-superseded
[alignment/overlay correction](forest_scene_alignment.md) supersedes the original
limestone-strip and copied-wall preparation described in this historical record.
No new paintings were generated for that correction.

The user approved the first whole-scene Forest strip and requested the remaining
Forest level. These two requests extend that approach to **Forest strips 1 and
2 only**. The accepted strip-0 painting is not regenerated or changed. Actors,
pickups, doors, original maps and collision are still separate/unchanged.

Both requests used the tool-selected **`openai/gpt-image-2.6-flare`**, with no
model override. Each used its original actor-free rendered layout as input 1
and the accepted painted strip 0 as input 2. The cover is not a third input.
Image generation is nondeterministic; preserve the actual ignored masters.

## Strip 1 (second Forest strip)

Inputs, in order:

1. `local-art/remastered/forest_scene/FOREST_1_panels_guide.png`
2. `local-art/remastered/forest_scene/FOREST_0_painted_panels.png`

Output: `local-art/remastered/forest_scene/FOREST_1_painted_panels.png`

Job: **`image_21ef4a8fe001WWCJtyRdQXf0RQ`**.
Actual size: **1561×1008**. Registered panel rows `(start, height)`:
`(0,325)`, `(325,324)`, `(650,325)`. Remaining separator/footer pixels are not used.
Master SHA-256: `53b5d7d5d4b5e89fc561f7433b3270957b9b82bb8c3970184909d6038c46795e`.

Exact prompt:

```text
Continue the approved whole-scene Captain Comic Forest remaster with FOREST STRIP 1 (the second strip). INPUT 1 is the ORIGINAL EXACT LAYOUT: THREE overlapping horizontal scene windows stacked vertically, each 768x160 logical pixels. INPUT 2 is the APPROVED PAINTED STRIP 0: use it only for identical art direction, navy sky, lighting, painted grass, limestone, amber bark and lush foliage. Do NOT copy its castle layout into this level. Paint one image with exactly THREE full-width horizontal panels, no margins, captions, HUD or decorative borders. Match input 1's aspect ratio and panel positions; aim for 1586x992 pixels, the same framing as the approved painting. Panels cover world x=0..768, x=640..1408, x=1280..2048. Overlapping 128-pixel windows must contain the SAME scenery at the SAME locations. Keep the ground baseline and scale identical between all panels and the approved strip. Top and bottom edges must not cut off additional scenery beyond what the original guide cuts.

This strip contains fenced grassy forest, two isolated leafy trees near its left side, a very long irregular ruined stone wall with several visible flat stepping stones, trees behind that wall, three large connected-canopy trees on the right, and ascending dead tree stumps/branches at the far right. Preserve EXACT object locations, canopy extents, trunk centers, fence positions, ruin outline and cut-stump/branch heights. No castles, no new towers and no blue roofs: follow this strip's guide, not the previous strip's architecture. The broad wall is BACKDROP, not a new walkable floor; preserve the guide's exposed little stone treads/ledges at their exact heights and keep grass only where the guide has it. Do not fill its low wall region with a continuous grassy platform. The far-right bare wood is functional jumping terrain: retain flat cut tops and branch ledges, including the tall trunk at world x=1936, top y=32, and lower steps at x=1840/y=112 and x=1888/y=96. Draw connected natural whole trunks, flared roots and branches, not stacked cylinders or modular tile shapes. Join leaves as one continuous organically varied canopy, no dark grid lines, no tiled borders, no repeating collars. Rich clean late-1980s comic-cover inks and smooth painted shading, matching input 2. Exact side-on orthographic game view: no perspective floor, no camera zoom, no added horizon, moon, mountains, glow, fog, vignette, text or interface. Sparse tiny stars and dark navy sky, not black panel outlines. The left edge continues the approved strip's fence/grass; the right edge continues into the next strip's stump forest. All static solid scenery belongs in the painting, but NO hero, enemies, birds, pickups, weapons, projectiles or particles. There are no interactive doors in this strip: do not invent any. Preserve every panel edge without added gutters.
```

## Strip 2 (third/final Forest strip)

Inputs, in order:

1. `local-art/remastered/forest_scene/FOREST_2_panels_guide.png`
2. `local-art/remastered/forest_scene/FOREST_0_painted_panels.png`

Output: `local-art/remastered/forest_scene/FOREST_2_painted_panels.png`

Job: **`image_21ef4dc9c001iEVtSMPK9qLqEN`**.
Actual size: **1586×992**. Registered panel rows `(start, height)`:
`(0,304)`, `(305,324)`, `(630,335)`. Remaining separator/footer pixels are not used.
Master SHA-256: `9bd8f847b1f36d12f3f0060ac9a0c90dd1a166ceffabf308061734bf8909ff2a`.

Exact prompt:

```text
Continue the approved whole-scene Captain Comic Forest remaster with FOREST STRIP 2 (the third and final Forest strip). INPUT 1 is the ORIGINAL EXACT LAYOUT: THREE overlapping horizontal scene windows stacked vertically, each 768x160 logical pixels. INPUT 2 is the APPROVED PAINTED STRIP 0: use it only for identical art direction, navy sky, lighting, painted grass, limestone, amber bark and lush foliage. Do NOT copy its castle layout into this level. Paint one image with exactly THREE full-width horizontal panels, no margins, captions, HUD or decorative borders. Match input 1's aspect ratio and panel positions; aim for 1586x992 pixels, the same framing as the approved painting. Panels cover world x=0..768, x=640..1408, x=1280..2048. Overlapping 128-pixel windows must contain the SAME scenery at the SAME locations. Keep the ground baseline and scale identical between all panels and the approved strip.

This is a platforming scene with fenced grass, flat cut tree stumps and tall dead trunks with branch ledges, several narrow BOTTOMLESS GAPS between floating earth/grass islands, then a long rising ruined stone wall, a huge leafy tree behind it, another isolated leafy tree with fence, and a small square stone gatehouse at the far right. Preserve every pit, island width, exposed earth edge, dead-trunk cut height, branch location, wall silhouette, doorway and stone step. NEVER bridge gaps with grass, roots, fencing, soil, planks or scenery that resembles a walkable surface. Preserve the narrow gaps near world x=352..368, 416..432 and 480..496, plus the irregular floating-branch region near x=576..656. Show open dark navy void below the islands all the way to the image bottom. Include the tall flat-topped bare trunks exactly where shown; their cut tops and branches are jumping platforms, not just decorative twigs. Do not invent canopy leaves on dead trunks. There are TWO interactive doorway rectangles, at logical (1280,112) in the ruined wall and (1904,96) in the right gatehouse, both exactly 32x32. Replace the guide's red closed panels with dark EMPTY rectangular door openings of those exact sizes and positions, keeping attractive stone surrounds; moving closed-door panels will be drawn by the game separately. Do not draw any other doors. No conical-roof castle towers: the small right gatehouse has the flat battlement roof in this strip's guide. The giant tree behind the wall must be a complete connected drawing, with consistent branches, natural amber bark, flared roots and continuous lush leaves, not independent tiles. No black grid lines, no repeated collars or cylindrical stacked trunk sections. Match the approved painting's rich clean late-1980s comic-cover inks and smooth painted shading. Exact side-on orthographic game view: no perspective floor, no camera zoom, no added horizon, moon, mountains, glow, fog, vignette, text or interface. Sparse tiny stars, dark navy sky, green grassy earth and warm gray limestone. All static solid scenery belongs in the painting, but NO hero, enemies, birds, pickups (especially NO floating key above the wall), weapons, projectiles or particles. Preserve every panel edge without added gutters. The left edge continues the previous strip's fenced stump forest.
```

## Offline registration and safeguards (no further image requests)

- `python3 tools/remastered_scenes.py` generates all three original, actor-free
  strip guides. Each guide stacks windows at x=0,640,1280; each window is 768×160
  logical pixels, enlarged 2× with NumPy.
- `MASTER_LAYOUTS` explicitly registers each returned image's actual panel rows;
  separator lines/footer margins are excluded, not stretched into the game.
- Each assembled scene is 8192×640 RGBA with unchanged 2048×160 logical geometry.
  The output resolution includes offline resampling; it is not a claim of 8192
  native generated pixels. Overlap joins avoid trunks where possible.
- Strip 1 panel joins: x=665,1371.75. Strip 2: x=671.75,1383.75.
- New strips' first 16 logical pixels blend a reflected continuation of the
  previous fence/sky/grass edge into the new painting. The border columns match
  exactly. Strip 0 is never rewritten with new artwork or changed by this step.
- Bottom-connected sky cells in the last three logical rows are cleared back to
  painted navy sky. This keeps pits open while preserving floating branch cells
  and the original non-solid wall backdrop. Stars do not count as ground.
- The long background wall must not gain a false grassy floor. Where the original
  bottom cells are decorative wall 44, the local painting's masonry continues
  down to the bottom. Raised stone treads 81/84 use their own strip's coordinates,
  not the pilot's. New tread material is sampled from strip 1's painted limestone
  at logical x=900..929,y=97..104; it is not an independently generated tile.
- Strip-2 painted doorway interiors were measured at `(1280.25,106.75)` through
  `(1303.25,141.25)`, and `(1917.5,96.25)` through `(1939.75,126.75)` in the assembled
  painting. The complete nearby surrounds are locally registered to the original
  32×32 door rectangles, rather than cutting a misaligned black hole through a
  frame. Moving panels/shutters remain separate; other scenery is undisturbed.
- All original assets, collisions, world records, actors, pickups, timing and
  other areas stay unchanged. Minor decorative silhouette drift is still possible;
  this is not a full-playthrough parity or physical-controller validation claim.
- Manifest schema stays version 6; it now registers all three available Forest
  scenes. Each missing local master independently uses the existing tile fallback.
- Masters, previews and source art remain ignored. Backups and prompt copies are
  kept under `local-art/remastered/backups/forest_scene_v2/`; also back them up off
  this machine. Export never calls an image service.
