# AGENTS.md — Captain Comic (1988) repo notes

## What this is
- Original 1988 DOS shareware release of *The Adventures of Captain Comic* (Episode I,
  "Planet of Death") by Michael A. Denio, plus docs and one Python script.
- Source-only Git repo. No package manager or build system. Export verification tests:
  `python3 -m unittest discover -s tests` (run the web exporter first).
  Door interaction regressions: `node --test tests/test_doors.mjs`.
  All browser-independent JS regressions: `node --test tests/*.mjs`.
- Layout: `game files/` = the 54 original game files (read-only reference data) ·
  `rendered/` = generated PNG previews · `web/` = the web port (vanilla JS ES modules,
  no build step; `web/assets/` is generated) · `tools/` = Python asset scripts ·
  `README.md` = full documentation (reverse-engineered file formats in §5 — read it
  before touching the scripts).

## Working rules
- **Never modify, rename, or delete anything in `game files/`.** The shareware license
  in `COMIC.DOC` forbids modifying the program/graphics/doc files, and `COMIC.EXE`
  references the names internally (lowercase, e.g. `forest0.pt`, while files on disk
  are uppercase — fine on DOS's case-insensitive filesystem, but matters if assets are
  ever served from a case-sensitive web server).
- The folder name contains a space — quote it in shell commands: `ls "game files"`.
- `rendered/` is 100% generated output. Safe to delete and regenerate at any time.

## Commands
- Regenerate all previews: `python3 tools/render_assets.py`
  (works from any cwd — paths derive from the script's `__file__`; reads `game files/`,
  writes `rendered/`). Needs Python 3 with `numpy` and `Pillow`.
- Sanity check after running: `ls rendered | wc -l` → **55**
  (8 tile sheets + 24 level strips + 8 level composites + 14 sprite sheets + 1 overview).
- Export web assets: `python3 tools/export_web_assets.py` → writes `web/assets/`
  (tile sheets + level JSON + RGBA sprite sheets + `areas.json` parsed from COMIC.EXE).
  `web/assets/` is 100% generated — safe to delete and re-export.
- Run the web port locally: `cd web && python3 -m http.server 8791` then open
  `http://localhost:8791/`. No npm/build step — plain ES modules over HTTP.
  In-game: left/right arrows = walk, Up arrow = jump, Space = fire, Alt + Door Key = use a door,
  Caps Lock = Wand teleport while grounded; F1/F2 = sound on/off (also via footer),
  connected strip edges transition automatically, `1/2/3` = debug strip selection,
  `[`/`]` = debug area selection, Backquote (`) = dev overlay toggle. `window.__game` / `window.__keys`
  are exposed for driving it from the browser console (dispatch real `KeyboardEvent`s
  so the keydown edge logic runs).
- Cancel gameplay key defaults on both keydown and keyup (`controls.js`): Alt's
  release can activate the Firefox/Linux menu bar and steal input after a door.
  Score/name menus retain native keyboard behavior; do not force focus every frame.
- Startup K/J open `input_setup.js` keyboard definitions / Gamepad API setup.
  `KeyboardBindings` persists six unique physical-key mappings; touch codes remain
  canonical. `gamepad.js` supplements keyboard/touch, supports button learning and
  horizontal-axis selection, and disarms until neutral on focus/reset/reconnect.
  Disconnect pauses active runs. Poll at browser frame rate and queue edges until
  a simulation step; do not release one input source when another source releases.
  LocalStorage keys `captain-comic.keyboard.v1` / `captain-comic.gamepad.v1` have
  validated defaults and in-memory fallback. Setup is viewport-level, traps focus,
  makes the game inert and freezes startup. `__inputSetup`, `__keyboardBindings`,
  `__gamepad` exposed. See `docs/keyboard_and_controllers.md` and input-settings tests.
- View/input: `presentation.js` handles Fullscreen API (entire #game-shell) and
  labelled CSS expanded fallback, including a1.8s timeout for hung host APIs.
  `touch_controls.js` tracks each pointer separately; `gameplayInput` combines it
  with keyboard state without cross-source releases. Touch mode auto-enables for
  coarse/touch devices and has a manual footer toggle. Portrait keys below,
  landscape (height<=600) keys beside the canvas; bitmap remains320x200. Clear
  touch/capture/tap timers and edge keys on interrupts; menus/death/doors disable
  keys. Fullscreen exit/orientation change pauses active play. Mobile score dialog
  is reparented from #display to #game-shell to escape its size-query containment.
  See `docs/fullscreen_and_touch.md`; `__presentation` / `__touchControls` exposed.
- User UI style requirement: keep all added website controls/menus/forms visually
  close to the game: canonical EGA colors, square corners, gray HUD panels,
  black insets, white/dark stepped bevels and monospace text. Avoid rounded modern
  buttons, gradients and non-palette colors. Preserve large touch targets, clear
  pressed/disabled/focus states and responsive non-overlapping layouts.
 - Frame presentation: draw on every available `requestAnimationFrame`; render-only
   interpolation is always enabled for player/enemies/shots and one shared camera.
   Preserve DOS gameplay clocks, logical positions, and source animation/effect
   sequences. Reset interpolation on scene/phase/teleport/spawn boundaries, freeze
   during pause, and keep input polling fast. No frame-rate toggle or preference.
   See `docs/animation_modes.md` and `tests/test_animation.mjs`. Keep core Fireball
   tick/draw behavior original.
- USER: the footer button text is "Slop remaster" (unfinished mode; ids/keys stay `remastered`).
- USER VERSION RULE: the footer shows `1.5` beside GitHub. Bump its minor number once for every
  subsequent repository change (next is `1.6`), and update the footer markup, accessible label,
  cache-busting URLs and version regression together.
- Monochrome is a page-session display preference: apply CSS grayscale to `#display` and the
  reparented score overlay only. Do not modify source assets, gameplay state or collision.
- Remastered toggle: comic game art / cassette interface at4x, real1280x800 backing
  with unchanged320x200 logical coordinates. `remastered.js` intercepts image draws
  at the context boundary; do not swap game assets or resize sprite metadata.
  Original mode must restore exact original images/nearest-neighbour320x200 output.
  `export_remastered_assets.py` builds every sprite frame plus tiles/HUD/sys/palette
  variants after normal export; generated pack in ignored `web/assets/remastered/`.
  Earlier raw experiments are unused; only current scoped sprite and area-scene
  masters are active. Fresh source-only checkouts without them generate the fallback.
  No original files modified; new cassette colors/UI are allowed only in this
  user-requested optional skin. Animation mode is independent. See `docs/remastered.md`.
  Pack version8 includes whole-scene paintings for all three strips in all eight
  areas. A missing master falls back independently to original-derived tile art.
  Original mode always uses the original tile renderer and untouched DOS collisions.
  Never edit original maps/files. LATEST user direction: preserve every painted
  picture, adapt collision in Remastered when needed; only this optional painted-scene
  variant may change terrain resolution. HUD/score/energy/life/
  capacity/pause/Game Over are assembled by `remastered_interface.py` with unchanged
  logical geometry and distinct opaque states. Prior panoramas/AI art are unused.
  Fallback style: original-derived1980s comic game art, cassette interface
  in the original layout without added labels (now a grey plastic dashboard drawn by
  remastered_interface.dashboard(); see docs/remastered.md). `remastered_comic.py` caches by
  original RGBA bytes/size/profile, never tile IDs, areas or random seeds. Identical
  source tiles and repeated HUD stamps must be byte-identical. HUD numbers remain;
  pause/Game Over keep the original EGA colours, proportions and wording (smoothed
  original bitmap; only the hero and the 11x16 can are redrawn in their original boxes);
  functional site text and story remain readable.
  Inventory uses canonical world-item art. No global vignette/scanline lighting
  pass; it would change repeated components by position. Older AI paintings and
  terrain redesigns are unused; the current illustration override is described below.
  The current scoped illustration pass overrides PLAYER, enemies, pickups/effects
  and Forest tiles with active masters in `local-art/remastered/forest_cover/`.
  PLAYER is now a compact, non-muscular 1980s spacesuit (blue, red, yellow, magenta
  round visor) built from the original sprite, see docs/art_prompts_forest_cover.md §7;
  the muscular cover-style hero is superseded. Current player actions are the v2
  original-proportion atlas: ≤18 logical px opaque width, full-height poses, compact
  yellow mittens and relaxed small arm gestures (`docs/art_prompts_forest_cover.md` §7c).
  All ten collectibles, the shield and
  the fireball are one shared illustrated set (tools/forest_items.py,
  docs/art_prompts_forest_cover.md §8): the HUD shield/fireball icons, capacity
  counter and projectile reuse the pickup/projectile art and must stay identical to
  it. Other Forest art follows the supplied Captain Comic II cover style. Do not trace old upscaled silhouettes or fit new art
  to their masks. Whole connected figures use one uniform scale and shared foot
  baseline; left poses are exact mirrors. Reduce the Remastered PLAYER's rendered
  height with a uniform 0.9 scale (same horizontal/vertical scale), keep
  its horizontal center and grounded foot baseline fixed. Do not crop or stretch
  its proportions. Death/teleport/Wand effects retain permitted4px centered visual
  overscan; collision metadata stays16x32. Other unique area scenery and HUD stay unchanged;
  shared canonical assets may carry over; missing per-area scene masters use tile fallback.
  Exact prompts/model/input order: `docs/art_prompts_forest_cover.md`. Active masters
  stay ignored; the owner has a complete external backup. Do not keep redundant local
  backups/previews or superseded images. No image service is called by export.
  See forest-art tests.
  Forest trunk seams: `forest_trunks.py` repairs only pairs34/35,37/38,39/40,41/42
  from one periodic shaft/bark master. All vertical connectors and center-column
  splits match exactly; no stacked flares/waists or stray edge lines. Preserve
  canopy and root-base art outside connector bands. Optional local texture is
  `forest_cover/trunk_bark_master.png`; its exact prompt is documented. Regression
  tests check real adjacency in all3Forest strips, opacity and non-trunk scope.
  Whole-tree follow-up: `forest_trees.py` repairs canopy/branches24..36 and roots41/42
  after the trunk pass. Shaft37..40 remains byte-identical. Wrap illustrated leaf
  clusters without black tile outlines; keep connected foliage faces filled.
  Prepare the four-cell painted fork as one connected component and register the
  entire root flare to the shaft, not only its border row. No new AI masters are
  required. `test_forest_trees.py` checks all22horizontal/27vertical real-map tree
  adjacency types, scope and input immutability. Other scenery/HUD stays unchanged.
  Whole-scene Forest (latest user direction): `remastered_scenes.py` builds8192x640
  panoramas for FOREST0..2 from `forest_scene/FOREST_{0,1,2}_painted_panels.png`.
  It uses complete rendered-level guides and3overlapping scene panels, not tiles.
  Remastered context exposes drawRemasteredScene; tilemap.js calls it after the
  shared camera clamp, falling back when no scene exists. World darkness guards
  it normally. Original maps/files remain unchanged; static foreground scenery
  is painted too. MASTER_LAYOUTS records whole-panel crops. No active local wall,
  ledge, wood or portal warps, inpainting, sky fills, door cuts, cloned masonry or
  mirrored edge bands. Scene PNGs must equal assemble_panels output byte-for-byte.
  `forest_scene_registration.py` is retained for active read-only shape/color
  measurement helpers; its deformation routines are inactive.
  painted_collision.py measures separate version1 collision metadata from the
  intact pictures: ground islands, visible ledges, bare wood, rocks and door frames.
  Base/Castle platform collision tops snap upward to the first dense painted material
  row (max4px correction), preventing boots from sinking into bright bevel/lip art;
  cover the full Base door set and Castle-3/Castle-5 with exported-scene regressions.
  Forest grass collision is clipped at original bottom-row open cells so painted
  ground cannot close mapped fall-through pits (notably FOREST0 x=848..1024); keep
  the source artwork untouched and cover the exported collision with regression tests.
  Forest boulders use 2px-high measured contour slices rather than bounding boxes;
  flowers and grass remain decorative/non-solid. Never repaint art for collision fixes.
  painted_terrain.js is used by Player only with World.paintedTerrain; Original
  continues through the original movement code/oracles. Keep DOS clocks/speed/jump
  constants; precise surface resolution may differ only in painted Remastered.
  Painted movement's vertical body is28.8px to match PLAYER's uniform0.9 render
  scale and fit tight art passages; Original retains the original32px body/probes.
  Regress low-clearance corridors in all Base strips, preserve the original168px
  fall-death foot plane, and keep the adaptive body confined to World.paintedTerrain.
  Game.setPaintedScenes handles toggling, new games and transitions. Painted runs
  use the practice score board permanently; fresh Original runs are normal.
  Closed/animated doors and interaction/arrival fit measured painted frames,
  without clearing or stretching the background. Missing scene -> tile fallback
  and Original collision. Validate bounded finite geometry atomically with art.
  Scene revisions hash RGBA bytes; validate16hex digits and version image requests
  so old cached PNGs cannot hide fixes. Shipping policy: docs/art_first_collisions.md.
  BASE (space station, all 3 strips) too: docs/art_prompts_base.md; `base_material` (cyan blocks), pits drawn black in the guide
  (`VOID_PITS`), `measure_door(double=True)` for the 2-leaf doors. Only source tiles60–63 are solid: Base tiles32/33 are
  broken-wall rubble and remain passable even if painted cyan. Export overlays original tile29/30 wall cracks and
  tiles32/33/62/63 damage details at exact map positions; do not redraw these marks by eye. BASE-4 (strip1 slot0)
  keeps its real y=80 sill but must not get synthetic auto-stairs below it; no visible staircase exists there.
  CAVE (magenta cavern, all 3 strips) too: docs/art_prompts_cave.md; `cave_material` (magenta rock + grey brick), no painted doors
  (original draws none, original door records used). GLOBE, FROG and BEE enemy art is painted (`forest_cover/*_actions.png`;
  BEE is shared by Cave/Shed/Castle and bank +3 is the exact mirror of the left-facing bank).
  SHED (stone storeroom, all 3 strips) too: docs/art_prompts_shed.md; `shed_material` (cream stone + saturated cubes), pits black in the
  guide (`VOID_PITS`), `visible=.5` makes painted tower-top cubes solid, `measure_door(double=True)`; BALL art is painted too.
  CASTLE (night castle halls, all 3 strips) too: docs/art_prompts_castle.md; `castle_material` (silver granite + bright oak), `headroom=True`, CUBE art painted.
  A scene master must be exactly 1586x992 (a wrong size is rejected): regenerate rather than rescale.
  COMP (inside a computer, all 3 strips) too, the LAST area: docs/art_prompts_comp.md; `comp_material` (chrome, red coils, blue caps, grass),
  `prune=` drops map-solid cells with nothing painted, `COMP_NO_ADD` keeps the cottage walk-through, `measure_door(search=, dark_max=)`; STAR1-3 art painted
  (`centred_cells` splits uneven frame sheets). Every area and enemy is now painted; the SYS004 legend is painted too (see below).
  LAKE (all 3 strips) is painted the same way: docs/art_prompts_lake.md; collision is measured
  by painted_collision.derive_lake_collision, doors by measure_door; FB/BUG enemy art is
  new too. Scene files are scenes/<AREA>_<n>.png and remastered_scenes.AREA_ART lists areas.
  SPACE (moon, all 3 strips) too: docs/art_prompts_space.md; same measurer with space_material,
  tile-edge guards (3 px / 4 px) and new ROCK/SAUCER enemy art; hills are painted dark on purpose
  and the SPACE guide shows pits as pure black (GAP_HILL_TILES) so holes stay visible.
  CURRENT masters are the v3 repaintings (user asked for completely new images):
  `docs/art_prompts_forest_v3.md` and `docs/art_prompts_forest_continuation.md` have
  prompts/jobs/hashes and MASTER_LAYOUTS rows. No image API is called during export;
  only active masters remain locally, with the complete user backup stored externally.
- FONT RULE (user): never link or import fonts/stylesheets from other sites. Copy any font into
  `web/fonts/` with its licence and use a relative `@font-face` (VT323, OFL, already bundled).
- Remastered startup screens: SYS000/001/002 are painted (`tools/remastered_screens.py`, masters in
  `local-art/remastered/screens/`, prompts in `docs/art_prompts_screens.md`); story/ending lettering is the
  original glyph pixels smoothed in place, NEVER model-painted text. Final/identical reveal steps share
  one lossy WebP (manifest allows .png/.webp). Notice/registration pages are amber VT323 terminal text.
  SYS004 (legend) is built by `remastered_screens.legend_screen`: mirrored `space_backdrop_a`, original label pixels typeset (`fine=True`, the
  font has 1px strokes), and the same HD art as in play at the original icon positions (`LEGEND_ICONS`, checked against the original by tests;
  GLOBE uses its sparkling frame 1). No new master or model call. Original mode untouched.
- Pause/menu: Esc freezes the run; Continue/another key resumes, Q while paused
  quits to the startup notice (not score submission). Blur/hidden tabs auto-pause.
  `Game.paused` guards all simulation/transitions; menus freeze the startup too.
  Discard elapsed time and clear held/edge inputs on resume. Original pause graphic
  DS:bac4 (128x48 at40,64) is exported as PAUSE. High scores use SYS005 and
  `web/src/high_scores.js`; top10 strict-greater insertion, 12-character ASCII names,
  localStorage `captain-comic.high-scores.v1`, in-memory fallback. Practice grants/
  debug strip/area changes use a separate board; skipIntro alone does not. Game Over
  waits for acknowledgment, then name/table, then New game. No reload save/continue
  is claimed; the original pause code only waits or exits. See
  `docs/pause_and_scores.md`; `window.__menu` is exposed for checks.
- URL test setup: `?items=all&colas=5&shield=6&skipIntro=1`; see
  `docs/testing_urls.md` and `web/src/test_options.js`. `?door=lake-3` starts at a door; IDs are AREA-n per level
  (`web/src/door_ids.js`, 36 doors, table in the doc). Grants apply before strip
  initialization and on New game; no score/life awards or pickup flags are changed.
  `all` means five tools only. Explicit shield cancels startup refill; positive
  Cola capacity defaults to full weapon energy unless `weapon` is specified.

## Gotchas
- In this environment **PIL's `Image.resize()` crashes** (`SystemError: ... returned
  NULL without setting an exception`). The scripts upscale with `np.kron` instead —
  keep doing that; don't "simplify" it to `resize()`.
- Palette-mode PNG gotcha: build `P`-mode images with `Image.fromarray(index_array, 'P')`
  + `putpalette(...)`. Converting RGB→P first (`img.convert('P')`) **re-indexes the
  colors** and scrambles the palette — that bug already bit once in the web exporter.
- Palette verified: BIOS mode **0Dh is 200-line RGBI**, not 350-line six-bit RGB.
  Register output uses `(v&7)|((v&16)>>1)` into canonical RGBI (brown correction);
  bits3/5 alias. Steady gameplay/export colors already match the original. Do not
  repaint magenta Cave artwork or invent area palettes. `tools/video_palette.py`
  extracts the EXE blank/reveal routines into `palette.json`. `palette.js` caches
  five canvases each for SYS000/001/002; only indices2/10/12 change. Title has5
  reveal+14 hold ticks; story rejects keys for5 reveal ticks; ending has5+20.
  Other screen changes are hard page flips. Previous ending used the wrong
  350-line interpretation; now fixed. `tools/trace_video.py` (optional Unicorn)
  regenerates ignored video-call traces; see `docs/colors_and_transitions.md`.
- `SYS*.EGA` are decoded (PackBits-like RLE, see README §5) to `web/assets/sys/`.
  Player graphics are **embedded in the EXEPACK-decompressed EXE**, not missing:
  DS:75c0 / image 0x09d00 = ten original 16x32 frames. `export_exe_assets.py`
  exports them, death/teleport effects, item graphics and `world.json`; the normal
  web exporter calls it automatically. Screenshot tools are now historical only.
- Sprite format correction: `.SHP` and embedded sprites store **four color planes
  FIRST, then an inverted AND mask** (1=transparent, 0=opaque). Shared decoder:
  `tools/sprite_format.py`. Opaque black must not be made transparent.
- `KEYS.DEF` / `COMIC.HGH` are created by the game at runtime; they don't belong in
  `game files/`.
- Screen chrome: `SYS003.EGA` is the full in-game HUD screen — the web port draws it
  as the base image (gray bg + white frame + panel + bottom life strip) and blits the
  level into the playfield window x=7..202, y=7..168. Verified pixel-identical against
  `screenshot first level.png`. Dynamic HUD geometry (score digits, bars, life icons,
  inventory box) is measured into `web/assets/hud.json` by `export_hud_and_items()`.
- Tile solidity is derived from the unpacked EXE: collision routines at image offsets
  `0x0dba`/`0x0df4` compare the playfield tile ID with the first byte of the area's
  `.TT2` header (loaded at `DS:0x0c40`); IDs greater than that cutoff are solid.
  Per-area cutoffs live in `tools/solidity.json` and are validated against each file
  during export.
- Tile 0 is opaque artwork, never an empty/transparent cell. Lake/Shed use it for
  cyan sky, Base for gray panels, and Castle/COMP/Space for patterned backgrounds.
  Draw it through `web/src/tilemap.js`; skipping zero exposes the black canvas.
- Pixel-art rendering: round the camera once for all draw layers; do not round
  simulation coordinates or mutate the logical camera. `drawTilemap()` also snaps
  its camera defensively so adjacent atlas blits always have integer destinations.
  This avoids relying on browser-specific subpixel sampling at tile edges.
  `renderCameraX()` also clamps the rendered view to the map width minus PF.w:
  the logical final camera1856 exposes4px past a2048px strip in the196px HUD
  window. Use the same clamped render camera for all layers and fireball bounds;
  preserve the original logical0..232-unit camera and edge-transition timing.
- EXE addresses must refer to the **unpacked** 100,208-byte image, never packed
  file−0x200. Use `unpack_exepack()` from `tools/export_audio.py`. Main DS base is
  image 0x2740; SYS loader is 0x0a52 (RLE 0x0a80); area loader is 0x0acc.
  The CASTLE blanking branch at 0x0b14 checks the **lantern flag** DS:004d:
  it is dark-area rendering, not anti-tamper protection.
- Original world records: image 0x0fdf0 + area*208, first 203 bytes used.
  24 pickups, 36 doors, 96 enemy behavior slots; **enemy positions are dynamic**.
  `web/src/enemies.js` now implements the original spawn scheduler and five AIs at
  DOS tick rate. Shared DS:d440/d441 persist across
  strips: respawn delays 20..100 by20; spawn offset initially22, first candidate24.
  High-bit behavior seeds phase2; preserve its cadence semantics. Original shot and
  contact windows use sprite units, not the provisional player AABB. See
  `docs/enemy_ai.md`; oracle tests cover 1,440 cases and 24×400 original-code ticks.
- Door records use sprite top-lefts, not the 12x15 web hitbox top-left. Use the
  coordinate conversion in `web/src/doors.js` for both interaction and arrival;
  a grounded player at the last Forest door has hitbox y=113, sprite y=96.
- Door animations use area-record `transitionTiles`, a 32x32 opening, and 8px
  shutter halves (EXE departure 0x1111, arrival 0x1094). `mechanics.json` holds
  tick sequences. The one reusable `key` unlocks all original doors (DS:004c);
  do not invent per-color key requirements. Movement/combat pause during animation.
- User requested deferring the key/door dispute: keep current door behavior useful
  for testing. If new door/key evidence appears while investigating other code,
  revisit it rather than treating the question as permanently closed.
- Score font: DS:b784 / image 0x0dec4, ten 8x16 glyphs, four color planes without
  mask. Exported as SCORE_DIGITS. `mechanics.json` records confirmed HUD geometry,
  100 displayed points per stored score unit, 50,000-point extra-life threshold,
  and original six-unit shield / twelve-unit weapon-energy caps. Score font/scaling
  and 300/2,000 point awards are wired. `web/src/lives.js` now implements four initial
  spare lives (cap five), six-unit shield/recharge, score/treasure/full-shield extras
  and explicit Game Over. Lit/unlit LIFE_ICONS and ENERGY_CELLS use opaque blits.
  FIREBALL_CAPACITY supplies original counts 1–5 and alternate states. See
  `docs/lives_and_hud.md`; never replace those state graphics with flat gray covers.
- Fireball resources are in `web/assets/sprites/FIREBALL.png`: 2 original 16x8 frames
  from DS:8240/8290. Original capacity (DS:48) and weapon energy (DS:49) start at 0;
  Cola raises capacity to 5, Corkscrew is DS:4b. Web firing uses the ~18.2 Hz DOS
  timer model, as do enemies. Enemy contact precedes projectile movement/hits.
  User-requested range deviation: keep shots alive until the whole sprite is more
  than20px outside either visible playfield edge. `Fireball.tick` takes actual PF.w;
  do not restore the EXE's narrower0..22-unit cutoff. Offscreen hits remain active.
- Player movement in `player.js` / `vertical_motion.js` uses the shared combat DOS
  clock: 8px steps, grounded turn-before-walk, signed air momentum, knee-height wall
  probes, Boots' boost (56px →72px), SPACE gravity and head/landing probes. Camera
  scrolls one 8px unit after successful steps outside its 10..12-unit dead zone;
  initialization clamps spriteX/8−11 to 0..232. Never recenter each frame. Research:
  `docs/player_physics.md`; `mechanics.json.playerPhysics` has both implementation
  flags true. The 12x15 box remains a legacy coordinate adapter, NOT pickup/terrain collision.
  Linked edges trigger on attempted movement beyond sprite X=0/254, preserve air
  momentum/facing/state, and reset vertical velocity. Oracle tests cover synthetic
  sequences plus 1,572 single-tick real-map states (all 36 door arrivals).
  Side probes are at spriteY+24, not a 16x32 AABB; ground/landing at +32/+40.
  Optional `tools/trace_*` oracle regeneration needs Unicorn; regular tests/export do not.
- Pickups/death: `entities.js` uses original sprite-unit |dx|<2, dy0..3 and camera
  offset0..22. `collectPickups()` runs at the end of DOS ticks, not at60Hz; shared
  DS:d490 bank changes only on eligible non-contact passes. Contact death immediately
  re-enters enemies + pickups for frame0, then seven more tick frames. Guarded
  contacts still request damage at zero shield; do not recursively kill or abort
  the enemy loop. No movement/projectiles/refill during explosion; later waits
  hide/freeze all actors. Fall Y17/18/19 crops to24/16/8 rows for1 tick, then blank2
  + death15; no-spares adds1 Game Over tick. Respawn preserves tools/score/energy/
  pickups/facing/head correction/shared schedulers, resets boost counter4 even with
  Boots (release rearms5), animation0, shield0+refill6 and weapon recharge2. Do not
  replace the strip-entry checkpoint on Wand. See `docs/pickups_and_death.md`;
  `trace_pickups_and_death.py` regenerates6,720 geometry cases +192 full death traces.
- Item abilities: `items.js` selects Wand targets (0x1298), six effect phases
  (0x1348), original WAND_SHIFT [0,1,2,1,0] frames, and Castle-only Lantern darkness.
  Wand pauses movement/firing but NOT combat or shield refill. It does not replace
  the death checkpoint. Darkness hides terrain/shutters only, never collision or
  sprites. See `docs/item_abilities.md`; oracle fixtures cover 2,016 targets and
  all area/Lantern combinations. Caps Lock is edge-triggered; Space fires.
- Debug tools: `web/src/debug_tools.js` provides the footer practice panel from startup
  onward, except while score/name forms own keyboard input. It traps focus and freezes
  simulation; one-click Full power grants Key/Boots/Wand/Lantern/Corkscrew plus five Colas.
  Grants and resource controls award no points/lives or pickup flags; all debug actions
  mark practice, and door buttons use real arrival records. Keep Original rules unchanged;
  `tests/test_debug_tools.mjs` covers grants and all36doors.
- Startup: `startup.json` and `web/src/startup.js`: original notice, SYS000 title,
  SYS001 story, SYS004 legend, SYS003 planet/HUD, then 12-frame teleport arrival.
  SYS002 is the ending. Enter/Continue advances the key-wait pages; other stages
  are timed. The game is frozen during startup. Original spawn is sprite (112,96)
  / hitbox (114,113), FOREST strip 0, camera x=24 (follow offset 88 px).
- Victory: `victory.js` / `mechanics.json.victory`; third treasure arms counter20,
  triggers at1 after19 DOS ticks. Then 1+12+6 tick departure, 20x1,000 base bonus,
  10x1,000 per spare, consume one icon, wait3, repeat (score-earned extras remain
  active). Do NOT use loseLife for tally consumption or snapshot the initial lives.
  No world/combat/refill advances after departure starts. SYS002 has five local
  EGA palette steps then20 hold ticks; fresh key -> silent Game Over, second key
  -> final-score entry. `Game.runEnded` includes this victory Game Over without
  setting `life.gameOver`. Pause/focus loss freezes the sequence. All-three-treasure
  URL grants preview victory without pickup points/lives/flags, on the practice
  board. `tools/trace_victory.py` (optional Unicorn) regenerates 120 ignored oracle
  traces; see `docs/victory.md`. Score wrap carries into adjacent DS:0053, then
  increments it again; preserve this original extra-life-counter behavior.
- Remastered audio re-voices the 14 existing cues in 1980s synth (`tools/synth_effects.py`, `docs/action_sounds.md`);
  USER RULE: add NO new sounds or background music in Remastered. Priority timing uses the original cue length.
- Action audio: `sounds.json.events` maps confirmed actions and original CL
  priorities (driver 0x086f). `GameAudio` unlocks from a user gesture and uses one
  channel; lower-priority requests are ignored, equal/higher ones replace it.
  `window.__audio` is exposed. Do not play cues in unguarded render loops or queue
  old shots before activation. Normal web export also regenerates WAVs.
  See `docs/action_sounds.md` for mappings and exact trigger timing.

## Verification
- After any change to `tools/render_assets.py`:
  `rm -rf rendered && python3 tools/render_assets.py`, then confirm 55 files exist and
  spot-check `rendered/level_FOREST_all.png` and `rendered/shp_BALL.png` visually.
- After any change to `tools/export_web_assets.py` or `web/src/*`: re-run the exporter,
  reload `http://localhost:8791/` in the browser, and confirm zero console errors and a
  correctly colored level (black canvas = stale tab or broken palette export).
