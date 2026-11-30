# Remastered: painted Forest, Lake and Space, and the original-layout cassette HUD

The footer button, labelled **Slop remaster** while this mode is unfinished (its internal id and
setting key stay `remastered`), toggles illustrated/comic game art and a separate
1980s cassette-futurist interface. The current artistic reinterpretation pass is
limited to the **player, Forest strips 0–2, Lake strips 0–2, Space (moon) strips 0–2, BASE (space station) strips 0–2, CAVE (magenta cavern) strips 0–2, SHED (stone storeroom) strips 0–2, CASTLE (night castle halls) strips 0–2 and COMP (inside a computer) strips 0–2: every area is painted now** (see
[art_prompts_lake.md](art_prompts_lake.md), [art_prompts_space.md](art_prompts_space.md), [art_prompts_base.md](art_prompts_base.md), [art_prompts_cave.md](art_prompts_cave.md), [art_prompts_shed.md](art_prompts_shed.md), [art_prompts_castle.md](art_prompts_castle.md), [art_prompts_comp.md](art_prompts_comp.md)). Other area-specific scenery keeps
the preceding original-derived comic treatment. **All three Forest strips now
use complete painted scenes**, superseding the unsuccessful tile-seam experiments.
The approved strip-0 painting is unchanged; strips 1–2 extend its style.
Original mode remains the default; the setting is saved in this browser under
`captain-comic.remastered.v1`. The button's pressed state and amber indicator show
when it is enabled. The first activation loads/validates the HD pack before
changing the display; unavailable art leaves original mode usable, with the error
in the button's label/title. A saved enabled preference is restored asynchronously.

## Artwork and display

- **27 sprite sheets / 163 frames** have 4× versions, preserving logical frame
  dimensions and order. The new player art is 96×128 per 16×32 logical frame,
  with four logical pixels of source overscan on each side. At draw time the
  player is scaled uniformly to 90%, centered horizontally and anchored at the
  original foot baseline; its proportions remain unchanged. Standard enemies/items
  are 64×64 per 16×16 logical frame.
- The player and Forest are fresh artistic reinterpretations of the supplied
  *Captain Comic II* cover: blue armor, red sleeves, yellow gloves, a chrome visor,
  heroic adult anatomy, clean inks and rich smooth comic-cover shading. The art is
  not an enlarged old pixel silhouette, and does not inherit its distorted limbs,
  face/helmet shapes, worm-like textures or scaling artifacts. Red/blue birds,
  the Cola/key/shield pickups and player/combat effects receive matching artwork.
  See [the exact generation prompts](art_prompts_forest_cover.md).
- The cassette HUD keeps the **original frame and icon layout** (playfield window
  7,7 196x162; score, weapon/shield, inventory wells; life strip) but is drawn as a
  **grey 1980s plastic dashboard**: warm-grey ABS case with bevels and speckle grain,
  a monitor housing around the playfield, and a right instrument plate whose small
  recessed screens (score, weapon, shield, inventory, life strip) have their own
  bezels, plus screws, lamps, vent slits, a knob, a speaker grille and orange/red/
  mustard decal stripes. `tools/remastered_interface.py: dashboard()` draws it
  procedurally at 4x (no image model); the dynamic stamps keep the cassette amber
  on dark glass (14,28,31). The life counter uses the redesigned spacesuit hero's
  own helmet (cut from `forest_cover/hero_master.png`, lit; dimmed grey for the
  spent spare) via `helmet_icons()`; without the local master the original-derived
  icon is kept, with its grey tile keyed to the glass.
  Pause, Game Over and the score screen reuse the same plastic housing and the page
  footer/buttons/panels in `presentation.css` use the same greys with orange for
  pressed/active. Added labels, branding and service captions stay removed.
  Score/capacity numbers remain. The pause and Game Over boxes keep the original
  colours, proportions and wording: the original cyan frame, teal panel and green
  lettering in their exact EGA colours (smoothed to 4x from the original bitmap, no
  system font), "Game Paused / Press 'Q' to Quit" or "Game Over". Only the hero and the
  cola can are redrawn, in their original boxes at original sizes (hero 16x32 at 8,8;
  can 11x16 at 110,23) with the new spacesuit hero and the new can. Functional web
  buttons/forms, the original notice/story and footer instructions remain readable.
- Each Forest strip uses an **8192×640 complete scenery painting**, registered to
  its 2048×160 logical strip. Whole trees and castles are coherent drawings. The
  **517 tile sprites** remain the fallback for every unpainted strip.
- The actual canvas backing store switches from **320×200 to 1280×800**. This is
  not merely CSS enlargement or a filter over the original low-resolution canvas.
  A draw adapter scales source rectangles only, while retaining logical placement.
- Hardware-like cream/graphite/amber website controls are opt-in too. There is no
  global vignette or lighting pass that changes a repeated component's colors.
  Original mode restores its original EGA controls, images,
  nearest-neighbour rendering and 320×200 backing store.

Original mode preserves its DOS-backed gameplay and collisions. The latest
user-approved **painted Forest variant adapts collisions to the picture**, rather
than deforming the picture to the old tile grid. It keeps simulation speed and
jump constants but deliberately changes terrain resolution and uses **practice
scores**. Unpainted areas retain original collisions. Original and Remastered share
the same adaptive `requestAnimationFrame` presentation and always-on render
interpolation; their gameplay clocks remain unchanged.

## Scenery versus collision

Original mode always uses the original tile renderer. Remastered uses a validated
whole-scene image where supplied, otherwise the complete tile fallback (including
opaque tile zero). Paintings include static solid foreground scenery as well as
decorative background architecture; they are not parallax wallpaper. In painted
Remastered, separate measured collision surfaces follow the existing grass,
ledges, bare wood and rocks. Original map files are untouched. Actors, pickups and
effects are never baked in. Dynamic door panels/opening/shutters fit the measured
painted frames; interaction and arrival use those same positions without cutting
or warping the background. Door overlays are clipped to a per-door aperture mask,
so round masonry and floor pixels stay in front; the stored scene image remains
byte-identical. CAVE has no painted door frames, so its invisible records use a
brief Cave-colored iris only during the existing transition ticks. Door links and
key rules remain unchanged.

Castle darkness still hides all terrain without the Lantern. Original mode keeps
the original atlas images; Remastered maps their source rectangles to HD tile
sprites. The existing shared map-edge camera clamp applies to painted scenes too.
The scene is skipped by the same darkness guard as tile scenery. Original mode
always returns to the original map, movement implementation and image rendering.

### Complete Forest scenery

`python3 tools/remastered_scenes.py` renders an actor-free full-strip layout guide
from original exported graphics. Because a 13:1 painting is unwieldy, the image
request uses three overlapping full-height windows into the **same** strip:
0–768, 640–1408 and 1280–2048. This is scene-level composition, not a tile atlas.
The accepted pilot and two continuation masters have explicitly measured panel
registrations (see [the continuation art record](art_prompts_forest_continuation.md)).
Export excludes their separator/footer rows, registers each panel to world coordinates and
joins the overlaps away from trunks where possible. No painted tile extraction
or old silhouette masks are used. **There are no active local wall, ledge, wood or
portal deformations, inpainting, platform stamps, sky fills, door cuts or mirrored
edge bands.** Exported scene pixels equal the assembled painting byte-for-byte.
Collision geometry is separate metadata; see [the current art-first policy and
implementation](art_first_collisions.md). The previous
[alignment/warping pass](forest_scene_alignment.md) is superseded history.

This is an art-direction/playability pass, not a claim of pixel-perfect painted
silhouette/collision agreement or full-playthrough validation. Generated detail
can differ slightly from the old geometry. All Forest strips are covered; other
areas have not been repainted and keep their previous fallback art.

## Player registration without distorted proportions

The five right-facing poses are extracted as whole connected figures before any
grid cut, so wide strides crossing an atlas cell are not amputated or transferred
to a neighboring pose. All five use **one uniform scale**, rather than independent
width/height fits, then share a grounded foot baseline and center anchor. Left
poses are exact mirrors. The PLAYER's source envelope is 24×32 logical pixels. The
adapter uniformly scales its draw to 90%, keeping the original center and foot
baseline while reducing height from 32px to 28.8px. Width uses the same scale, so
the illustration is not distorted. It never changes sprite metadata, collision
probes or the camera's gameplay math.

The optional `overscan: 4` / `frameWidth: 16` metadata is restricted to PLAYER,
PLAYER_DEATH, TELEPORT and WAND_SHIFT. Only the PLAYER gets the uniform 90% draw
scale; death/teleport/Wand effects retain centered overscan. Other assets keep their
original frame stride. Decoded sheet dimensions are checked before the new pack is
enabled.

## Identical repeated elements

`tools/remastered_comic.py` caches masters by source RGBA bytes, size and rendering
profile—not tile ID, frame number, area, time or random seed. The illustrated pass
also registers source-identical tiles/frames to one canonical new master. Identical
source tiles across fallback areas therefore have byte-identical HD artwork. Whole
scene paintings intentionally permit natural variation in repeated scenery. Original
intentional differences (different poses, states or colors) remain distinct.

The HUD copies the very same zero glyph, meter cell and helmet frame to every
repeated position, and gameplay uses those same sheets for dynamic updates.
Inventory icons are crops of the canonical world-item art, scaled only where the
original inventory has a smaller slot. There is no independently generated
version of the same key/boot/gem. Global postfilters are disabled so repeated
components also retain identical pixels on the backing canvas.
The illustrated Cola keeps the original 10×16 opaque pickup bounds and bottom
baseline, so its added detail does not make it appear smaller or float above its
original placement.

Startup/story/ending palette variants are supplied at HD resolution too; their
existing step timing is unchanged. No original files or original exported PNGs
are overwritten. Switching modes does not restart, resume, or advance a run.

## Asset pipeline and source-only publication

The normal exporter also builds the optional pack:

```sh
python3 tools/export_web_assets.py
```

To rebuild only the HD pack after normal assets exist:

```sh
python3 tools/export_remastered_assets.py
```

Output: version-8 `web/assets/remastered/manifest.json`, 66 RGBA fallback/sprite/UI
images, plus three scene images when all local Forest masters are installed. `scenes`
is validated separately against the original level dimensions and strip indices.
All of `web/assets/` remains ignored generated material.

The illustrated pass uses these ignored local masters:

```text
local-art/remastered/forest_cover/hero_actions.png
local-art/remastered/forest_cover/bird_actions.png
local-art/remastered/forest_cover/pickups.png
local-art/remastered/forest_cover/forest_tiles.png
local-art/remastered/forest_cover/trunk_bark_master.png
local-art/remastered/forest_scene/FOREST_0_painted_panels.png
local-art/remastered/forest_scene/FOREST_1_painted_panels.png
local-art/remastered/forest_scene/FOREST_2_painted_panels.png
```

Keep `hero_master.png`, `hero_pose_guide.png` and `cover_reference.jpg` there too
if you want to revise/recreate the art. [Prompts and input order](art_prompts_forest_cover.md)
are documented verbatim. Image generation is not deterministic: back up the actual
masters. They are intentionally **not in Git**. On a fresh source-only checkout
without them, the exporter produces the previous original-derived comic fallback,
not the new cover-style illustrations. The interface remains reproducible from
original assets. `--guides-only` still creates original reference sheets, while
`python3 tools/forest_illustration.py` creates the anatomical pose guide.

Only the explicitly scoped `forest_scene` masters are active as panoramas.
Earlier rejected panorama experiments are still unused. Each missing master uses
the tile fallback for that strip; without any masters `scenes` is empty. No image service is called
by asset export. Exact scene prompt, references and job/model are documented in
[the pilot art record](art_prompts_forest_scene.md) and
[the continuation record](art_prompts_forest_continuation.md).

Painted inputs, reference guides, generated derivatives and original game data
must not accidentally be added to the source-only repository. This feature does
not grant redistribution rights to the original game or derived artwork.

## Implementation / verification

`web/src/remastered.js` registers all sprites, tile sheets, HUD images, system
screens and cached palette canvases. It validates the complete HD manifest and
image dimensions, bounds concurrent image loads, then atomically switches a
render-only context adapter. `tools/remastered_interface.py` assembles the original-
layout HUD from shared component stamps; `tools/remastered_comic.py` supplies the
fallback comic/cassette masters; `tools/forest_illustration.py` registers the new
illustrations, mirrors/recolors, matte cleanup and effects. Logical atlas indices
stay unchanged; the PLAYER keeps its source overscan but receives a uniform 90%
draw scale to bring its visible height closer to the original. Body effects may use
centered visual overscan.

Tree-trunk joins are repaired offline by `tools/forest_trunks.py`. The branch
collar (34/35), shaft pairs (37/38 and 39/40) and roots (41/42) share exact edge
pixels. The shaft is vertically periodic, uses one consistent width/material and
does not carry the old repeated waist/flared-end shapes. The bark-master prompt
is recorded with the rest of the art prompts.

The subsequent whole-tree repair in `tools/forest_trees.py` changes only canopy/
branch tiles 24–36 and root tiles 41/42; the repaired shaft stays byte-identical.
Small illustrated leaf clusters are wrapped into one periodic material, excluding
the old dark tile outlines. Connected faces are filled edge-to-edge; only exposed
canopy silhouettes have scalloped edges. The four-cell branch junction is prepared
as one component: painted branches are registered across splits and their tips
tucked into the canopy. The complete root flare is centered, widened smoothly and
color-matched to the shaft, rather than matching only its first row. Its painted
root fibers and foot grass are reused. Every actual tree-to-tree tile adjacency
in all three Forest maps has an exact shared border. No new image generation,
panoramas, map/collision edits or runtime drawing changes are involved.
Those tile repairs are retained as fallback/history; they no longer render the
active whole-scene paintings in Forest strips 0–2.
Game assets/objects themselves are not replaced. Previously generated panorama
files may remain locally as unused artwork, but the exporter and renderer do not
read, include, request or display them.
Loaded art is reused on subsequent toggles. `window.__remastered` exposes the mode.

```sh
node --test tests/test_remastered.mjs
python3 -m unittest discover -s tests
```

Regressions cover draw overloads/source coordinates, native context state, complete
frame coverage/dimensions, opaque black versus transparency, mixed white mattes,
blank frames, preference/fallback/retry behavior, bounded loading and restoring
original rendering, complete opaque tile-sprite coverage, exclusion of painted
panoramas, identical repeated tiles/HUD stamps, canonical inventory icons,
label-free interface drawing, player height/aspect fitting, body-effect overscan, whole-figure
extraction, mirrored poses, first-area scope and all original HUD states. The pack is lazy-loaded because its decoded HD images consume
more memory than the original assets, especially on mobile devices.

## Title, story, ending and startup text

SYS000 (title), SYS001 (story) and SYS002 (ending) have painted Remastered versions: a comic-cover logo and
starfield backdrops, with the story/ending lettering typeset from the original glyph pixels so the
wording and positions are identical. The five-step DOS palette reveal is reproduced. The startup notice
and registration pages are amber VT323 terminal text in the grey plastic bezel. The legend (SYS004) is
painted too: the same starfield, the original labels typeset in place and the in-play HD item/enemy art at the
original icon positions. Details, prompts and
the bundled-font rule: [art_prompts_screens.md](art_prompts_screens.md).

## Audio

Remastered also re-voices the existing sounds (theme and action cues) with 1980s synth instruments; it adds
no music or new sounds. See [action_sounds.md](action_sounds.md#remastered-1980s-synth-voices-same-cues-nothing-added).
