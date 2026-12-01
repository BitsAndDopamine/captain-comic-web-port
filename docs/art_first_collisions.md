# Art-first Remastered collision (current behavior)

The user rejected the local background deformations and explicitly requested:
**preserve every current painted scene; where necessary adapt collision instead**.
No artwork warping or local background deformation is part of the active pipeline.

## Painting integrity

The active scene exporter now does only whole-panel cropping/resampling and
overlap composition from the three preserved masters. It no longer calls wall,
ledge, stump or portal warps; inpainting; sky repair; copied border bands; door
hole clearing; or platform overlays. Exported PNG pixels must equal the assembled
painting byte-for-byte. The stored masters and original game files are unchanged.
No additional image generation was used for this change.

`forest_scene_registration.py`'s deformation routines and the legacy preparation
helpers are historical, inactive experiments. Only their read-only shape/color
measurement helpers are reused. Do not reactivate their image-editing passes.

## Separate painted collision data

`tools/painted_collision.py` produces `scene.collision` metadata from the unwarped
picture. It measures visible grassy earth islands, existing limestone ledges,
bare-tree caps/branches and rocks. Original tile records are location/semantic
hints for distinguishing foreground obstacles from backdrop architecture, not
shapes the picture must be stretched into. A painted grassy floor is usable;
an old map floor that is not visible is not invented in the variant. Narrow
texture speckles are not gaps, while the actual painted island gaps stay open.
Ground height is measured separately on each original supported island and follows
the dense lawn rather than isolated high grass tips, preventing a visible gap below
the player's feet.

Forest boulders use 2px-high stepped collision slices fitted to the desaturated
stone pixels (including a small allowance for the dark edge), not a single
axis-aligned bounding box. This avoids invisible corner collisions on rounded
rocks; flowers and grass tufts remain decorative and non-solid. This adjustment
changes collision metadata only, never the painting.

**Original fall-through shafts are the exception:** a grass-colored picture must not silently close a bottomless gap present in the original map. For Forest, measured ground collision is clipped to the original bottom-row solid cells; standalone ledges, wood and rocks remain independently collidable. This preserves gameplay pits without changing the approved scene pixels. Forest strip 0's original 11-cell shaft under the ruined wall (x=848..1024) was previously hidden by a full-width painted-ground rectangle; it is now open in Remastered collision. Keep regression coverage for the original map gap and exported collision.

The three doorway interiors are **measured from the painting** by
`painted_collision.measure_door` (the dark opening on each original 32x32 door record;
no hard-coded numbers, so a new painting needs no re-tuning). Each door has `x/y/w/h`
for the opening (what the closed-door panel covers) and a `sill`, the walkable floor
used for interaction and arrival. Where the stoop is above the grass, `stair` blocks
rise to the sill in steps of at most 6.4 px following the painted steps, so every door
can be reached on foot from both sides, not only by dropping onto it; while walking,
the painted movement steps onto the highest surface inside the 8 px knee window.
`tests/test_painted_terrain.mjs` walks to every door from both sides. Dynamic closed
panels/opening/shutters fit those frames; interaction and arrival use the same
positions. The picture itself is not cut, moved or stretched to fit a door record.
Door links, required reusable key and animation timing remain unchanged.

Manifest version **7** validates finite, bounded collision rectangles, their
types, unique doorway slots and measured doorway dimensions before activating the
pack. Image revision hashes still prevent stale deformed images being reused.

## Runtime and Original mode

`web/src/painted_terrain.js` resolves the player against the precise painted
surfaces, including fractional-height landings, side walls, head collisions and
steps. DOS simulation tick rate, speed, turn-before-walk, momentum, gravity and
jump/Boots constants are retained; terrain resolution deliberately differs from
the old coarse 16px map. Rendering interpolates on every available browser frame
without accelerating the simulation. Enemies/Wand receive a coarse occupancy view
of this terrain.

The painted Remastered player collision body is 28.8px tall, matching the uniformly
90%-scaled drawing and its foot baseline. This lets it fit painted 30–31.75px
clearances such as the long BASE-0 upper passage; the Original 32px body and its
movement/oracle path remain unchanged. Fall death still uses the original 168px
foot plane. Real low-clearance corridor regressions cover all three Base strips,
guarding against reintroducing invisible head collisions.

`Game.setPaintedScenes()` activates this only for a painted scene while Remastered
is enabled. It handles mode changes without leaving the player inside a newly
solid object, carries the variant across strip/door loads and new games, and
restores original tile collision when disabled. Unpainted areas and missing-master
fallbacks retain original collision. Original mode still uses the untouched DOS
maps, movement implementation, original art and original score board.

Because art-matched geometry can change which routes are walkable, a run that
uses it is permanently marked **practice**. Switching back to Original does not
promote that run to the normal board. A fresh Original-mode run is normal again.
The footer button tooltip explains this distinction.

## Verification

- Exact exported-image comparison with the assembled masters (all channels and
  all three strips), including natural edges and untouched door frames/sky.
- Collision extraction input immutability and a test that does not invent an old
  tile floor where the image contains only sky.
- Fractional landings, no terrain tunnelling, head/side collisions, overlap
  recovery on mode switches, turn-before-walk and original jump displacement.
- Original-mode/oracle regressions remain unchanged; adapted geometry is opt-in,
  persists across strip loads and uses only the practice board.
- Dynamic door dimensions/interaction/arrival match their measured painted frame.

This is an optional art-first adaptation, not a claim that every decorative
pixel is a perfect physical boundary or that the variant is DOS-playthrough-identical.
