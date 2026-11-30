# Forest cover-art pass — generation prompts

Date: **2026-11-27**. Scope: the player and the first area, **Forest strips 0–2**.
These are the exact prompts used for the current illustrated pass, not the
earlier rejected panorama or automatic-upscaling experiments.

Image tool/model reported for the first five requests: **`openai/gpt-image-2.6-sunburst`**.
The later bark correction (request 6) reported **`openai/gpt-image-2.6-flare`**.
No model override was requested. Generations are separate from the local Python
asset export; exporting assets does not contact an image service.

## Art direction and reference

The user's reference was the *Captain Comic II: Fractured Reality* cover:
blue armor/helmet, a reflective face-covering visor, red sleeves, yellow gloves,
heroic anatomy, bold comic inks and rich 1980s cover-style shading. This is a
style/character reference for an Episode I port, not a request to port Episode II.

A matching reference was saved locally as:

```text
local-art/remastered/forest_cover/cover_reference.jpg
```

Source URL: <https://upload.wikimedia.org/wikipedia/en/6/6c/Captain_Comic_II_Fractured_Reality_cover.jpg>

The cover and generated image files are ignored local artwork. This document
records the prompts; it does not grant redistribution rights to the reference or
original game assets. Generative reruns are not guaranteed to be pixel-identical.
Keep the actual local masters to reproduce this installation's artwork exactly.

## 1. Player design master

- Input: `local-art/remastered/forest_cover/cover_reference.jpg`
- Output: `local-art/remastered/forest_cover/hero_master.png`
- Job: `image_21e385e9f001oNo5zSO6K37jRh`

```text
Create a NEW artistic reinterpretation of Captain Comic, based on the hero design and late-1980s cover illustration style in the reference. This is a production character MASTER for a side-scrolling game, not a cover reproduction. Isolate ONE full-body superhero facing RIGHT in a neutral ready stance, clear near-side profile/three-quarter side view, entire figure visible. Natural heroic comic anatomy: broad shoulders, strong but believable arms, torso and legs, six-to-seven-head-tall adult proportions, NOT a toy, NOT a squat pixel character, no deformed limbs or oversized ear. Rounded BLUE helmet with a broad CHROME MIRRORED visor covering the face; no exposed face, no pink circle/ear. Blue fitted chest armor and blue legs, glossy RED sleeves/upper arms and red boot accents, YELLOW gloves and small yellow lightning chest emblem. Bold controlled comic inks with rich smooth airbrushed/cel shading and confident specular highlights like the reference, not photorealistic, not flat vector and not pixel art or a pixel upscale. Keep the outfit faithful to the supplied cover. Plain WHITE background, no captions, no logo, no extra characters, no scenery, no cast shadow. Leave clean margins. Full standing body with feet near a common ground baseline, arms in a relaxed slightly forward battle-ready position.
```

## 2. Forest scenery sprites

- Input 1: `local-art/remastered/forest_cover/cover_reference.jpg`
- Input 2: `local-art/remastered/terrain/FOREST_guide.png`
- Output: `local-art/remastered/forest_cover/forest_tiles.png`
- Job: `image_21e385ec8001eXh79pXxce8nfS`

The old tile guide is an **index/role reference only**, not a silhouette to trace.
The generated art is not clipped back to the old pixel mask or mixed with its
upscaling artifacts. Tile coordinates/collision remain gameplay data.

```text
Create NEW high-resolution illustrated sprite art for Captain Comic's first FOREST level, using the comic cover as the rendering-style reference. Second image is an 8-column by 11-row tile-ID reference atlas: use it ONLY to identify which tile is a roof, wall, tree, ground, door, etc., NOT to trace its pixel contours. Produce an exact 8x11 registered sprite atlas, same cell order, with no text labels, borders or gutters. Reinterpret the scenery with clean natural proportions, bold late-1980s comic inks, rich smoothly shaded color and luminous highlights like the cover. Blue conical castle roofs, believable gray rectangular masonry blocks, red/brown wooden doors, healthy green leaf clusters, natural tree trunks/branches, mossy grass/earth ledges, stone steps, boulders and graveyard details. Do NOT turn everything into machinery. Do NOT keep pixel worms, weird holes, stair-step outlines, squashed trees, deformed rocks, dithering or upscale artifacts. EMPTY SKY stays flat near-black, no full painted backdrop or panorama. Every wall brick should use the same regular design and lighting, every repeated material must be consistent; modular edges must join when tiles are reassembled. Ground/platform pieces have clean usable top edges. Exact 8-column x11-row framing, 87 valid cells followed by one blank cell. The game engine will reuse these sprites; this is not a single scene.
```

## 3. Bird animation master

- Input: `local-art/remastered/forest_cover/cover_reference.jpg`
- Output: `local-art/remastered/forest_cover/bird_actions.png`
- Job: `image_21e385eb100119zqlc0mKLwNad`

```text
Create a production sprite strip of THREE animation poses of the SAME red cartoon bird enemy for Captain Comic's forest level. Late-1980s illustrated comic shading like the supplied cover: bold clean ink outlines, saturated red feathers, yellow/golden beak and feet, small white eye with clear black pupil, rich smooth shaded highlights. Organic bird, NOT a mechanical drone, not photorealistic, not pixel art. All three face RIGHT in strict readable side view, anatomically sensible and consistent: cell1 wings raised, cell2 wings level, cell3 wings down. Same head, beak, eye, body size, color placement and proportions in every cell; only wings and a slight tail response move. Each cell is square, three equal columns in one row, same body-center position and scale, generous pure WHITE spacing/background, no captions, no cell borders, no scenery, no ground shadow. No extra figures or unused poses. Intended to be mirrored for left-facing animation and recolored blue for the second bird type. Fresh illustrations, not enlarged pixel outlines.
```

## 4. Forest pickups

- Input: `local-art/remastered/forest_cover/cover_reference.jpg`
- Output: `local-art/remastered/forest_cover/pickups.png`
- Job: `image_21e385ebb00132Az6CxWFV2dJ2`

```text
Create a production item-sprite strip for the FIRST forest level of Captain Comic: THREE isolated comic illustrations in equal square cells, one horizontal row. Use the rich late-1980s comic ink/airbrush shading and saturated blue/red/yellow/metallic colors of the reference, not pixel art or an upscale. Left cell: a recognizable BLUE energy-cola can, cylindrical and correctly proportioned, a simple red-and-ivory band but NO readable writing or brand text. Middle cell: a classic YELLOW/GOLD reusable door KEY, with a clear round bow, straight shank and two clean rectangular teeth, tilted slightly diagonally. Right cell: a golden/orange circular SHIELD ENERGY medallion/orb with a bold red four-way energy-cross emblem and a restrained warm glow. Fresh confident contours and highlights, no pixel stair-steps, misshapen circles or distorted silhouettes. Consistent top-left lighting. Pure WHITE background, each object centered inside its own cell with margins. Exactly THREE columns, no labels, no borders, no scenery, no shadows outside the items. These will be reused identically as world pickups and inventory icons.
```

## 5. Player animation atlas

- Input 1: `local-art/remastered/forest_cover/hero_master.png` from request 1.
- Input 2: `local-art/remastered/forest_cover/hero_pose_guide.png`
- Output: `local-art/remastered/forest_cover/hero_actions.png`
- Job: `image_21e3a99f9001uQ2Km2x7C64wQ3`

The pose guide is drawn by `python3 tools/forest_illustration.py`. It specifies
five equal 256×512 cells and anatomical anchors; it is not enlarged DOS artwork.

```text
Create the FINAL production PLAYER ANIMATION SPRITE ATLAS using image1 as the exact character design and image2 ONLY as a pose/framing guide. Five equal columns in ONE row, no rows beneath. Each cell is 256x512 in the guide (total1280x512). All five characters face RIGHT. In order: (1) neutral ready idle, (2) running contact stride, (3) running passing stride, (4) opposite running contact stride, (5) airborne with near arm raised and one leg extended. Same helmet/head size, body scale, face-covering chrome visor, blue torso/legs, glossy RED arms and boot accents, YELLOW gloves, yellow lightning chest emblem in EVERY frame. Adult heroic anatomy from image1, natural clean proportions and well-formed hands/limbs, smooth rich 1980s comic-cover shading and bold confident ink. Do not copy the crude body shapes of the pose guide; it only identifies motion and anchors. Do not trace pixel art or create an upscaled game sprite. Do not add extra limbs, equipment or characters. Keep head/torso size consistent across all poses; all contact feet share one baseline near the bottom, complete body and all limbs stay inside their own cell. Pure WHITE background with no shadows, no captions, no grid lines or separators. Exact five-column canvas aspect ratio from image2. Production animation art, not a poster or cover. We will mirror these five frames for left-facing versions.
```

## 6. Seamless trunk bark material

- Input: `local-art/remastered/forest_cover/forest_tiles.png`
- Output: `local-art/remastered/forest_cover/trunk_bark_master.png`
- Model: `openai/gpt-image-2.6-flare`
- Job: `image_21ed014e8001I2ZN6s7X4L1W8B`

This texture corrects the separately drawn trunk cells' flared ends and lighting
cuts. It is not a replacement panorama or a new tree silhouette.

```text
Create ONE high-resolution VERTICALLY SEAMLESS BARK MATERIAL SWATCH for the trunks in this illustrated Forest sprite sheet. Use the supplied sheet ONLY as the color/ink/shading reference. This is NOT a new tree and NOT another tile atlas. Fill the ENTIRE image edge to edge with warm golden-brown tree bark: long mostly vertical organic fibers and thin dark ink grooves, rich smooth late-1980s comic-cover highlights, clean detailed illustrated material. Uniform illumination from top to bottom. The top and bottom edges must connect seamlessly when this texture repeats vertically. NO branch forks, roots, foliage, sky, text, frames, grid lines, isolated trunk silhouette, cut ends, rings, horizontal bands, collars, bulges, waists, V-shaped repeating knots or separate stacked sections. No perspective. Keep the bark's warm amber/copper/brown palette consistent with the existing trees. Make a tall rectangular texture swatch, approximately 1:2 width-to-height, with fine continuous vertical grain and no large unique landmark.
```

`tools/forest_trunks.py` samples one close-up patch, normalizes whole-row lighting,
and makes a vertically periodic shaft with one shared connector cross-section.
Both shaft tile pairs reuse this master. The branch collar and root top join it;
the upper crown and lower root illustration remain intact. Joins are explicitly
matched during packing rather than trusting the generation to be seamless.

## Derived assets — no additional image prompts

The follow-up canopy/branch/root repair uses **no additional generation**.
`tools/forest_trees.py` wraps small leaf clusters sampled inside the existing
illustrated tile 26 into a shared periodic foliage material, avoiding its baked-in
dark outline. Role-based exposed silhouettes retain a rounded leafy canopy;
connected faces have no black inset. The existing four-cell painted branch fork
is registered and joined as one component, with tips covered by foliage. The
painted root flare is remapped around the unchanged shaft's center and width,
with smoothly expanding sides and normalized row lighting. Its grass is retained.
Only tiles 24–36 and 41/42 change; the shaft, other scenery and actors do not.
Real-map regression tests check all 22 horizontal and 27 vertical tree adjacency
types. This is offline tile preparation, not a painted level background.

- Left-facing hero/bird frames are mirrored from their right-facing masters.
- The blue bird is a controlled recolor of the red bird, not a separate design.
  Keep the original bank identity: `BIRD` (Brave Bird) is blue and `BIRD2` (Shy Bird) is red.
- Bird packing follows the original enemy banks: frames 0–2 face left and 3–5
  face right. Player packing is right-first, so the two layouts are not conflated.
- World pickups and inventory use the same item masters.
- Player teleport/Wand effects use the new hero silhouette. Death, impact and
  projectile effects are drawn deterministically by `tools/forest_illustration.py`.
- Forest tile IDs 61/62 are rebuilt as small sky-star sprites. The generated
  atlas mistook their tiny reference marks for crosses/foreground props; those
  mistakes are not retained in the runtime art.
- Repeated original assets share canonical registrations; no per-occurrence image
  generation is used. Empty original frames remain empty.
- Packing uses the existing logical frame slots without stretching art to old
  pixel masks. Gameplay coordinates, timers and collisions are unchanged.

The final hero atlas has a few natural running strides that cross the conceptual
cell boundaries. Preparation extracts whole connected figures first, uses one
uniform scale for all five poses, aligns their feet and mirrors them. The source
PLAYER art and its body-sized effects use a centered 24×32 envelope (four logical
pixels of horizontal overscan per side) while keeping the 16×32 gameplay dimensions.
At runtime PLAYER alone is drawn at a uniform 90% scale, centered horizontally and
anchored to the original foot baseline; proportions are unchanged and visible
height is reduced. Death/teleport/Wand effects retain centered overscan. The pack
loader checks the extended stride metadata; ordinary sprites/terrain retain their
normal stride.

The cassette-style interface is outside the scope of this new art pass and is not
regenerated by these prompts. Other area-specific scenery is not redesigned;
shared hero/bird assets naturally appear wherever the game already uses them.

## 7. Player redesign: 1980s spacesuit (CURRENT hero art)

Supersedes the muscular cover-style hero of sections 1 and 5 (kept for history in
`local-art/remastered/backups/hero_v1_muscular/`). User direction: closer to the
original sprite, not muscular, 1980s spacesuit, keep the colours. The cover
reference is no longer used for the player.

Installed as `forest_cover/hero_master.png` / `hero_actions.png` (copies of
`hero_master_suit.png` / `hero_actions_suit.png`). Both models were tool-selected
**`openai/gpt-image-2.6-flare`**. Generation is not deterministic; back these up.

### 7a. Design master

- Input: `forest_cover/original_player_white.png` (the 10 original frames, 6x, on white,
  made from `web/assets/sprites/PLAYER.png`).
- Output: `forest_cover/hero_master_suit.png` (1216x1294), job `image_22373f4da001dkYFJDVgRXqgiT`,
  SHA-256 `0b0fc0c249bffecfb4c8dfd7274442958f6555d8db489828cf6c7b198899d5aa`.

```text
Create a production character MASTER for a side-scrolling game: a redesigned CAPTAIN COMIC in a late-1980s retro-futuristic SPACESUIT, drawn in rich illustrated comic style. INPUT is the original 1988 pixel-art sprite strip of this character (ten small frames): use it for the character's identity, silhouette and proportions and COLOURS. Keep the exact same colour scheme: BLUE suit and helmet shell, RED arms/sleeves and boots, YELLOW gloves and small cuffs, a yellow lightning-bolt emblem on the chest, and the big round MAGENTA/purple-pink glass face visor of the original. Design: a compact, slightly stocky, friendly adult astronaut about FOUR heads tall, NOT muscular, NO bulging muscles, NO abs, NO superhero physique. Large rounded blue space helmet with a big round glossy magenta-purple tinted visor window with a soft white reflection, a small neck ring; softly padded, slightly puffy 1980s NASA-style suit with ribbed bellows at the elbows, waist and knees, a chest control panel patch carrying the yellow lightning bolt, red padded sleeves, chunky yellow gauntlet gloves, chunky red moon boots. Simple, readable, charming shapes like the original, clean dark comic ink outlines with smooth cel-shaded airbrush highlights, not photorealistic and not pixel art. ONE full-body figure facing RIGHT in a neutral ready stance, clear side/three-quarter view, entire figure visible with clean margins, feet on a common baseline, arms relaxed at the sides. Plain WHITE background, no captions, no logo, no scenery, no cast shadow.
```

### 7b. Animation atlas

- Input 1: `hero_master_suit.png`; input 2: `hero_pose_guide.png` (unchanged).
- Output: `forest_cover/hero_actions_suit.png` (1983x793), job `image_223743bf3001EvKCK3MO3b1Sl5`,
  SHA-256 `10a50a1286b02e29401b9bcde532d90012fde96586a6ab597fa61ed43eb0e7f9`.

```text
Create the FINAL production PLAYER ANIMATION SPRITE ATLAS using image1 as the exact character design and image2 ONLY as a pose/framing guide. Five equal columns in ONE row, no rows beneath. Each cell is 256x512 in the guide (total 1280x512). All five characters face RIGHT. In order: (1) neutral ready idle, (2) walking/running contact stride, (3) running passing stride with the rear leg bent up, (4) opposite running contact stride, (5) airborne jump with near arm raised and one leg extended. It is the SAME compact, stocky, NON-muscular retro spacesuit astronaut as image1 in every frame: same rounded blue helmet with the big round glossy magenta-purple visor and side ear piece, neck ring, blue padded suit with the chest panel carrying the yellow lightning bolt, ribbed bellows at waist and knees, red padded sleeves, chunky yellow gauntlet gloves, chunky red moon boots. KEEP image1's short four-head-tall proportions: large head, short limbs; do NOT stretch the figure taller, do NOT add muscles or a superhero physique, and do NOT copy the tall crude body shapes of the pose guide; it only identifies the motion and rough anchors. Smooth clean cel-shaded comic illustration with bold dark ink, identical to image1's rendering. Do not trace pixel art. No extra limbs, equipment or characters. Keep head and torso size identical across all poses; all contact feet share one baseline near the bottom of the cell, and the complete body and all limbs stay inside their own cell. Pure WHITE background with no shadows, no captions, no grid lines or separators. Exact five-column canvas aspect ratio from image2. Production animation art. We will mirror these five frames for left-facing versions.
```

The exporter (`forest_illustration.py: load_player`) is unchanged; it resamples the atlas
to 1280x512 and fits all five figures with one uniform scale. Teleport/Wand effects use
the same silhouette automatically.

### 7c. Original-scale / hand-gesture revision

The original action atlas was too broad after extraction (18–20 logical px versus the
original's 10–14 px opaque bounds), with oversized gauntlets and clenched-fist gestures.
The new atlas brings the figure back toward the original 16x32 silhouette: small relaxed
mittens, restrained arm swings and the simple raised mitten in the jump pose. It keeps the
suit master, shared baseline, uniform scale and exact software-mirrored left poses. Source
art may retain four logical pixels of overscan, but the live PLAYER draw is uniformly
reduced in both dimensions and remains foot-anchored. The original art and logical sprite
metadata are unchanged.

- Inputs in order: `hero_master_suit.png` (costume/style), `original_player_white.png`
  (original scale and gestures), `hero_pose_guide.png` (pose/cell guide only).
- Output master: `hero_actions_proportions_v2.png` (1983x793), job
  `image_228b75897001tH2t1CE9SGvZ8e`, SHA-256
  `ad15feaace3c39c0e782d418948886ab8a51e4ed5d96c4728680f1fcd1892c40`.
- Model: tool-selected `openai/gpt-image-2.6-flare`.
- Installed as both `hero_actions.png` and `hero_actions_suit.png`; previous atlas copies
  are backed up in `local-art/remastered/backups/hero_animation_v1/`.
- `test_forest_illustration.py` checks every pose remains full-height and centered, with
  source width no larger than 18 logical pixels; player-draw regressions verify uniform
  scaling and preserved aspect ratio. Left-facing poses remain exact software mirrors.

Prompt:

```text
Redraw the Captain Comic PLAYER ACTION ATLAS, keeping the existing 1980s blue/red/yellow spacesuit design but correcting the scale, body proportions and hand gestures to closely match the original sprite.

REFERENCE ORDER:
1. Exact suit design and comic rendering style. Preserve the round blue helmet, magenta round visor, blue suit, red sleeves/boots, yellow gloves and yellow lightning chest badge. Use this for costume and shading, NOT its current oversized figure proportions.
2. Original 1988 Captain Comic sprite strip on white. This is the authority for the character's size, proportions, compact silhouette and gestures. The first five little frames are the right-facing idle, walk-cycle and airborne poses; the remaining frames are left-facing mirrors and are only reference. Reinterpret these as smooth comic illustration, do not trace or enlarge the pixels.
3. Five-pose layout guide only. It identifies the pose sequence and shared baseline; do NOT copy its crude shapes or proportions.

MAKE THE FIGURE MUCH CLOSER TO REFERENCE 2: each complete pose is about 30 logical pixels tall on a 32-pixel game cell, with a compact width of about 14–16 logical pixels (roughly half its height), centered on the same body axis. The helmet is modest, about 9–10 logical pixels wide and 8–9 tall, not a huge oversized head. Narrow padded torso, short simple limbs, small shoulders, small gloves and compact boots. Keep the character short and friendly, about four heads tall, not muscular and not heroic-broad. The previous atlas was too broad: reduce the overall silhouette width and shrink the head, gauntlets and boots relative to its height. Keep one uniform figure scale and identical head/torso proportions in all five cells; do not squash any individual pose.

MOST IMPORTANT: hand gestures are small and readable like the original sprite. Yellow hands are simple compact rounded mittens, about 3x3 logical pixels, with at most a tiny thumb shape; no separated fingers, no huge clenched boxing fists, no raised-knuckle fist silhouette. In idle both arms hang relaxed at the sides with hands down near the hips. In the three modest running poses, arms swing naturally only a little forward and back, with small relaxed mittens at hip/waist height; alternate the arm swing to match the original. In the airborne pose, one small mitten lifts beside the helmet in the original's simple raised-arm gesture, not a giant fist overhead; the other arm stays low. Do not invent punching, waving or superhero victory poses.

Exactly FIVE equal cells in ONE horizontal row, all facing right, same scale and shared foot baseline, in this order: (1) relaxed neutral idle; (2) first modest running contact pose; (3) compact passing pose; (4) opposite contact pose; (5) airborne, one leg raised/extended and one small arm raised. Entire body visible in every cell, no limbs clipped or overlapping adjacent cells. Canvas aspect ratio exactly 5:2, three horizontal? No: exactly five vertical cells side by side, no extra row. Pure white background, no captions, no text, no cell borders, no shadows, no scenery. Clean bold ink and smooth cel shading in the same style as reference 1. Not pixel art, not photorealistic. This is a production game sprite atlas, not a poster.
```

## 8. Collectibles, shield and fireball (CURRENT pickup art)

Supersedes `pickups.png` (cola/key/shield only; backed up in
`local-art/remastered/backups/items_v1/`). All ten collectibles, the shield and the
fireball are illustrated, and **one shared source feeds every place they appear**
(`tools/forest_items.py`): world pickups and their alternate-bank twinkle, the
inventory icons, the legend screen, the fireball projectile, the capacity counter
(digit + the same fireball), and the HUD weapon and shield icons. The HUD shield is
the pickup shield's own pixels; the HUD fireball is the projectile's art at a larger
size. Tests: `test_hud_shield_is_exactly_the_pickup_shield`,
`test_fireball_is_one_design_in_projectile_capacity_counter_and_hud`.

Both generations used the tool-selected **`openai/gpt-image-2.6-flare`**. Inputs were
made from the original sprites on white (`original_items_white.png`, 10 icons 5x2;
`original_fireball_white.png`, 2 frames) plus `hero_master_suit.png` for style.
Generation is not deterministic; back up the masters.

| Output | Job | Size | SHA-256 |
| --- | --- | --- | --- |
| `items_master.png` | `image_223879c9b001AdVQldZwAOmZHm` | 1774x887 | `a6acf69c4fa770d70724756e28e02f742a9907f971d7271f3bd1deab38150772` |
| `fireball_master.png` | `image_22387a8f20012Wx9VyUWe1rg1p` | 1774x887 | `3896f07263a5a6f585ee09fcd8accecfda6c386ceaf8af41250e240a5238bfaa` |

### 8a. Ten collectibles (5x2 grid)

```text
Create a production ICON SHEET of TEN collectible items for a retro side-scrolling space-adventure game, redrawn as polished late-1980s comic illustrations. IMAGE 1 is the original 1988 pixel-art icon set (ten icons in 5 columns x 2 rows): keep each item's identity, main colours and the SAME order and grid positions. IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outlines, smooth cel-shaded airbrush highlights, saturated colours, chunky friendly shapes); use image 2 only for style and do not copy its character. Not pixel art, not photorealistic. Icons will be shrunk to about 14 pixels, so every item must be a bold, simple, instantly readable silhouette with a strong dark outline. Row 1, left to right: (1) a corkscrew: silver spiral screw with a golden handle, drawn diagonally; (2) a door key: golden yellow with a round bow and two teeth, drawn diagonally; (3) rocket boots: ONE brown-orange boot with yellow trim and small red studs; (4) a lantern: green metal frame with a glass body holding a red flame; (5) a magic wand: blue rod with a glowing magenta orb at the tip, drawn diagonally. Row 2, left to right: (6) a small heap of cut gems in red, green, magenta and blue; (7) a golden crown with red jewels and a white pearl; (8) a treasure: a brown pouch overflowing with gold coins; (9) an energy cola can: blue can with a red and white stripe and a silver top; (10) a shield: heraldic kite shield with a royal-blue field, a bold red cross and a narrow silver rim. Exactly 5 columns x 2 rows of equal square cells, each item centred with generous empty white margin, all items about the same visual size, consistent top-left lighting. Pure WHITE background, no text, no labels, no borders, no cast shadows, no extra objects.
```

### 8b. Fireball (two flicker frames)

```text
Create TWO animation frames of the same round FIREBALL projectile for a retro space-adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel fireball (two flicker frames, a small starburst with yellow-white core, orange body and red tips): keep its identity and colours. IMAGE 2 shows the exact RENDERING STYLE to use (bold clean dark ink outline, smooth cel-shaded airbrush highlights, saturated colours); use it only for style. Each frame: a compact blazing ball of fire with a white-hot yellow core, an orange body and red flame tips radiating all around like a small exploding star, an overall ROUND, compact silhouette with a bold dark outline, symmetric enough to read at 8 pixels. No tail, no smoke trail, no sparks far away, no text. The second frame is a flicker variation: same size and colours, flame tips rotated about 20 degrees and slightly different lengths. Two equal square cells side by side in one row, each fireball centred with generous empty white margin, same size in both. Pure WHITE background, no borders, no labels, no shadows.
```

### 8c. Derived locally (no image request)

- Cells are split at the emptiest column near each nominal boundary so an item that
  overlaps its cell (the gold pouch) stays whole. White fully enclosed inside the key
  bow and the lantern bail is made transparent.
- Every item is fitted into the 64x64 frame (max 54x56) like the old pickups.
- The original alternate bank twinkles on corkscrew-free items (lantern, wand, gems,
  crown, gold, cola); the new art adds a small white glint there and is otherwise
  identical, so silhouettes never change between banks.
- Projectile: 32x32 fireball centred in the 64x32 frame (the original burst is 8x8
  logical). Capacity counter: original digit rows over the same 32x32 fireball at
  logical (4,8); flicker frame follows the original bank (frames 5-9 use frame B).
