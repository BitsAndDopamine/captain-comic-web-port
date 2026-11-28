# Painted Forest: overlay removal and solid-surface alignment

**Historical, superseded approach.** The user rejected the remaining deformations
and chose [art-first collision adaptation](art_first_collisions.md). None of the
image warps, inpainting or local repairs described below run in the active exporter.

The user reported remaining map overlays and a player standing inside a raised
bare-tree branch. The continuation exporter still added flat/outlined limestone
strips and copied rectangular stone patches into the scenery. Several painted
stump/branch caps were also 8–12 logical pixels above their collision planes.

This correction uses the **same preserved paintings**, with no further image
generation. It does not change the original collision grid, movement, camera,
doors, actors, pickup positions or simulation timing.

## No platform stamps

`register_interactions()` now clears door rectangles only. No flat gray panels,
limestone texture strips, added highlight lines or artificial mortar seams are
drawn over platforms, including the first Forest strip's steps.

`forest_scene_registration.py` locates the existing painted limestone ledges near
the original 81-tile surface runs. It aligns their actual faces/shadows with the
logical top and width. Eighteen painted ledges are registered across the three
strips. All ledge adjustments share one smoothly tapered displacement field;
overlapping rectangular image patches are not pasted back over one another.
Door stairs retain their painted artwork rather than gaining rectangular covers.

The long decorative wall's false grass floor is removed by smoothly extending
that complete painted wall downward. No repeated rectangular masonry crops are
copied into cells. Ledges are aligned first and their painted faces/shadows are
pinned while the surrounding masonry is deformed, so the lower two steps cannot
be dragged below their collision surfaces. Bottomless sky
holes and floating branches keep the existing void-registration safeguards.
The source wall behind each protected ledge is repaired from its own adjacent
bare masonry before stretching, so the foreground face is not duplicated lower
down. This is one object-sized background repair, not repeated scenery-tile stamps.

The old void safeguard also replaced whole sky cells with column-median navy,
leaving visible blue rectangular patches. It now preserves existing painted
night-sky texture byte-for-byte and repairs only grass/earth that falsely bridges
an actual pit. No solid-blue panels are laid over already-correct sky.

## Complete bare-tree obstacles

The original wood collision cells (69–75) identify connected whole obstacles and
their support planes, not source art to trace or independently generated tiles.
For each painted obstacle the preparation:

1. Finds its stem, cap and branch extents in the actual amber artwork.
2. Registers the complete stem width and each branch/cap top to their physical
   positions. Roots stay at their ground baseline.
3. Lifts the painted wood and ink outline off the old position, repairing only
   that footprint from surrounding scenery instead of dragging a rectangular
   piece of sky, fence or foliage with the figure.
4. Resamples the connected painted figure into the registered geometry and keeps
   contradictory old bark/ink above a support from cutting through the boots.

This addresses both the last tall grounded trunk and the floating split-branch
trunk in the final strip. Diagnostics render collision planes separately; those
colored diagnostic lines are **not** exported into the game.

## Cache safety and scope

Scene entries now include a 16-hex-digit content revision derived from their
exported RGBA bytes. The loader validates it and requests `scene.png?v=revision`
so a cached old painting cannot hide the repair. Manifest schema remains 6.
The manifest request disables normal HTTP caching and uses a fresh request token
for hosts/proxies that retain older responses. Large images still reuse their
content-revision URLs. The module release query was advanced for this correction.

The original painting masters, all original/gameplay assets, actors, HUD and
other area artwork remain unchanged. Forest scene exports intentionally change
to remove the overlays and align obstacles; the earlier guarantee that scene 0's
**export** stays byte-identical is superseded by this bug fix. Its master remains
byte-identical. Original mode still restores the original renderer and pixels.

Regression coverage includes no-stamp door preparation, complete connected wood
registration, input/map immutability, moving an existing painted ledge, content
revision validation, both strip borders and pit/door registration. Real exported
art checks all 16 bare-wood support columns: clear space above each standing
plane and visible wood immediately below it. This is targeted verification, not
a claim of a full manual playthrough of every painted decorative silhouette.
