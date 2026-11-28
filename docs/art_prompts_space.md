# Space (moon) level: painted scenes, collision and enemies

Third painted area after Forest and Lake, same art-first pipeline
(`tools/remastered_scenes.py`, `tools/painted_collision.py`, manifest v7 scenes with
`collision`; painted runs use the practice score board, Original mode is untouched).
Back up `local-art/`; it is git-ignored and generation is not deterministic.

## Paintings (v2, current)

**Why v2:** in the original, the far hill continues behind every pit, so holes are hard to see
(and the first Space paintings inherited that). v2 fixes it at the source:

1. `write_guides('SPACE')` now replaces hill tiles (14-19, `GAP_HILL_TILES`) in the bottom tile row
   of every pit with the plain star tile, **in the guide only** (game tiles/collision are untouched),
   so each pit is pure black open space under the ground line. Run
   `python3 tools/remastered_scenes.py SPACE`.
2. The prompt stresses foreground vs background: ground and chunks are warm bright cream rock with
   a thick black outline and rim light; hills are very dark, cool, hazy, outline-free and end flat on the
   ground line; every pit is deep black starry space with no hill, rock or haze.

Inputs per strip: `space_scene/SPACE_{n}_panels_guide.png` (v2 guide), then
`forest_scene/FOREST_0_painted_panels_v3.png` as style reference. Outputs
`space_scene/SPACE_{n}_painted_panels.png` (1586x992; copies and guides in `backups/space_v2/`;
the superseded first version is in `backups/space_v1/` and `backups/space_v1_guides/`), all with the
tool-selected **`openai/gpt-image-2.6-flare`**. `SPACE_LAYOUTS` splits the stacked panels at exact
thirds (the model followed the guide's proportions; the dark background has no detectable seam).

| Strip | Job | SHA-256 |
| --- | --- | --- |
| 0 | `image_223e65903001pjQgFvwI4oYQJ5` | `edf1673af133563a2f58009a6356b28dce5eb0125d8db02fe98a0fd5945012d5` |
| 1 | `image_223e673a4001SnqVu0V3wCYX4y` | `041d2a095e9519b8d222c7bed7e0c0e23ea7d55782d4527f08e650aab8c73bb5` |
| 2 | `image_223e68e4700100jjaecJ6CP9fI` | `bd9d130b14db4942b86bba650c81d88cbf5599ceb9008b158bb3ce79dccd8073` |

(v1 jobs, superseded: `image_223da5ac5001PRDK3KkmHevm23`, `image_223da732d001dZuIDIq8DTJSn0`,
`image_223da89ff001gWPUmQBwMEIY8T`.)

Common prompt (strip content follows it). Same opening as the Lake prompt (guide/panel/overlap/style
paragraph), then:

```text
Re-imagine every object as a fully painted illustration while keeping its position, size and silhouette registered to the guide. NIGHT scene in outer space on the Moon: deep navy-black starfield with painted twinkling stars, faint violet and teal nebula wisps, distant colourful planets (round green, blue, red and cyan globes exactly where the guide has them), and small spiral galaxies.

MOST IMPORTANT, FOREGROUND VERSUS BACKGROUND MUST BE UNMISTAKABLE AT A GLANCE. FOREGROUND (the walkable game surface): the MOON GROUND slabs are WARM, BRIGHT cream-white cratered lunar rock, the brightest thing in the picture apart from stars, with a thick BLACK ink outline on the top, the sides and the rounded underside, a glowing pale rim-lit top edge, and rounded rock chunks under the slab. Each ground piece reads as a separate solid object with a clear edge. [strips 1-2: the floating platforms are slabs of glossy amber-gold crystalline rock with a thick black ink outline, bright top edge and swirling veins.] BACKGROUND: the far lunar hills are VERY DARK, cool, desaturated, hazy navy-slate silhouettes, only slightly lighter than the sky, with NO ink outline, no bright highlights and low contrast, clearly far away. The hills must be at least three times darker than the ground slabs. Every hill ENDS exactly at the top line of the ground (a flat misty base on the ground line); a hill must NEVER continue downward into a gap.

THE GAPS (PITS) BETWEEN GROUND PIECES MUST BE OBVIOUS: in the guide every gap between ground pieces is pure black open space from the ground-top line down to the image bottom. Paint every gap as deep open black starry space with stars, NO hill, NO rock, NO fog and NO haze in it, so that each gap is a dark vertical hole with the bright ink-outlined ground edges on both sides. Keep EVERY ground [and platform] top surface, its width, and EVERY gap exactly where the guide has them and never bridge a gap.

Alien plants standing on the ground: tall green cacti with magenta flowers, spiky green grass tufts and small magenta-flowered sprouts. Each object must be one coherent drawing: no tile seams, no grid lines, no repeated stamp look. Side-on orthographic view, no perspective, no sun disc, fog, glow, vignette, text or UI. Scenery only: NO hero, NO enemies, NO pickups, NO particles.
```

Strip content: **0** at the far left of the top panel a tall silver-and-grey rocket with red fins,
stepped base and a red door painted as an EMPTY dark hatch of exactly the same size and position;
long ground with dark hills and cacti and separate pieces with narrow black gaps at its right end;
ground continuing at the left of the middle panel, then a wide gap; ground with dark hills in the
bottom panel. **1** (no doors) several separate short ground chunks at the left, a long ground with
grass tufts, four floating amber platforms in a row, more amber platforms, a ground with a dark hill at
the lower right. **2** ground with a very dark hill, a row of separate floating grey rock chunks, many
amber platforms, and at the lower right a ground with a grey concrete MOON BASE bunker (blue roof,
stepped entrance, door painted as an EMPTY dark doorway) flanked by cacti; the green globe beside
the bunker is requested as a smooth striped planet, not a tree (v1 painted it like a tree canopy).

## Collision (measured from the picture, tile layout as a guard)

`derive_lake_collision(..., 'SPACE', space_material, .7, 3)`: the tile map says where rock is; the
picture gives the top row (first row that is at least 70% bright warm cream/grey rock or amber crystal
for 2 logical px; blue-tinted and saturated pixels are never rock) and the underside. Planets (saturated), stars (tiny) and hills (dark) are not
material. Two Space-specific guards: left/right edges stay within 3 px of the tile run (rounded
rock shoulders are painted dark and would otherwise be cut off, creating visible-but-unwalkable
rock), and a measured top more than 4 px from the tile top (rocket fins, glare) falls back to the
tile top. Both doors are the 16 px stoop of the original map (rocket stairs, bunker steps); they
get steps of at most 6.4 px like the Lake rocket. Tests: `test_painted_terrain.mjs`,
`test_remastered_scenes.py`.

## Enemies

Both are own illustrations from white-background sheets of the original four frames
(`original_rock_white.png`, `original_saucer_white.png`) plus `bird_actions.png` for style,
loaded by `ForestIllustration.load_space_enemies` / `load_cells` (64x64 per frame):

- **Rock** (`ROCK`): job `image_223ddb0ea001L2Zd55jlscqEVk`, `rock_actions.png` 2137x736,
  SHA-256 `b463cc82d1513a8e258ffc069c923d92e8c899fa95f95a0d30128b3c1a7bb98d`. A rotating
  golden-orange cratered asteroid with a thick dark outline.
- **Saucer** (`SAUCER`): job `image_223ddbfab001V0DJqWC0DEsZUj`, `saucer_actions.png` 2073x758,
  SHA-256 `477fb1e128c9a0dacd6853201be2f6678ce9e6faf495e6f5985357253ba85bcf`. A red/coral banded
  saucer with a ring of yellow lights and a blue cap and stub that pulse between frames.

```text
ROCK: Create a production sprite strip of FOUR animation frames of the SAME cartoon tumbling space ROCK enemy for a retro space-adventure game, as a polished late-1980s comic illustration. IMAGE 1 is the original 1988 pixel-art sprite (four rotation frames of a lumpy meteor): keep its identity and colours (golden-yellow lit surface with orange-brown craters and shadow). IMAGE 2 shows the exact RENDERING STYLE to use (...); use image 2 only for style. The creature: a round lumpy asteroid boulder, warm golden-yellow on the lit upper-left with deep orange-brown craters, pits and cracks, a thick dark ink outline, no face, no limbs. Frames 1-4: the SAME rock slowly rotating, so the craters and highlight patches shift position from frame to frame while the overall silhouette stays about the same round size. Four equal square cells in one row ... Pure WHITE background, no captions, no cell borders, no scenery, no shadows, no motion lines. Not pixel art, not photorealistic. Bold readable silhouette that works at 16 pixels.

SAUCER: ... FOUR animation frames of the SAME cartoon flying SAUCER enemy ... IMAGE 1 is the original 1988 pixel-art sprite (four frames of a spinning-top shaped saucer: a red and coral banded round hull with a ring of yellow lights around the middle, and a small blue cap above and a small blue stub below that change shape from frame to frame) ... a retro flying saucer seen from the side, a plump lens-shaped hull in glossy red and coral horizontal bands with dark red shading, a bright ring of round yellow lights around the equator, a small blue glass dome/cap on top and a small blue thruster stub below. Frames 1-4: the SAME saucer; the equator lights chase around and the blue cap and thruster pulse slightly wider/narrower from frame to frame, while the hull silhouette stays the same. ... no pilot.
```

The shared fire ball/bug art from the Lake carries over by source-byte registration.
