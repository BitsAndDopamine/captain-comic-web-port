"""Unwarped whole-strip paintings with separate optional art-matched collisions.

Each Forest strip is painted in three overlapping, full-height scene panels
to avoid asking an image service for an impractically thin 13:1 canvas. No tiles
are extracted from the painting, and no image service is called during export.
Legacy deformation helpers below are historical only; export_scenes never uses
them. Original mode's maps/collisions are not changed.
"""
import json
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image
from forest_scene_registration import register_wood, register_ledges, sample_grid
from painted_collision import base_material, castle_material, cave_material, comp_material, derive_collision, shed_material, space_material

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'web/assets'
ART = ROOT / 'local-art/remastered/forest_scene'
AREA_ART = {'FOREST': ART, 'LAKE': ROOT / 'local-art/remastered/lake_scene',
            'SPACE': ROOT / 'local-art/remastered/space_scene', 'BASE': ROOT / 'local-art/remastered/base_scene',
            'CAVE': ROOT / 'local-art/remastered/cave_scene', 'SHED': ROOT / 'local-art/remastered/shed_scene',
            'CASTLE': ROOT / 'local-art/remastered/castle_scene',
            'COMP': ROOT / 'local-art/remastered/comp_scene'}
GAP_HILL_TILES = {'SPACE': set(range(14, 20))}
VOID_PITS = {'BASE', 'SHED', 'CASTLE'}     # areas whose bottom-row gaps are drawn as pure black voids in the guide
PANEL_STARTS = (0, 640, 1280)
PANEL_WIDTH = 768
SCALE = 4
# Explicit registrations for the preserved image outputs. Exclude generated
# separator/footer rows instead of stretching those into playable scenery.
MASTER_LAYOUTS = {
    0: {'size': (1586, 992), 'rows': ((0, 329), (332, 327), (662, 330))},
    1: {'size': (1585, 992), 'rows': ((0, 328), (330, 328), (661, 331))},
    2: {'size': (1585, 992), 'rows': ((0, 329), (332, 328), (662, 330))},
}
LAKE_LAYOUTS = {
    0: {'size': (1586, 992), 'rows': ((0, 331), (332, 329), (662, 330))},
    1: {'size': (1586, 992), 'rows': ((0, 329), (330, 330), (661, 331))},
    2: {'size': (1586, 992), 'rows': ((0, 330), (331, 329), (661, 331))},
}
SPACE_LAYOUTS = {n: {'size': (1586, 992), 'rows': ((0, 331), (331, 330), (661, 331))} for n in range(3)}
BASE_LAYOUTS = {n: {'size': (1586, 992), 'rows': ((0, 331), (331, 330), (661, 331))} for n in range(3)}
CAVE_LAYOUTS = BASE_LAYOUTS
SHED_LAYOUTS = BASE_LAYOUTS
CASTLE_LAYOUTS = BASE_LAYOUTS
LAYOUTS = {'FOREST': MASTER_LAYOUTS, 'LAKE': LAKE_LAYOUTS, 'SPACE': SPACE_LAYOUTS, 'BASE': BASE_LAYOUTS, 'CAVE': CAVE_LAYOUTS, 'SHED': SHED_LAYOUTS,
           'CASTLE': CASTLE_LAYOUTS, 'COMP': BASE_LAYOUTS}
# Inner doorway bounds measured in the assembled strip-2 painting. Register the
# complete surrounds before clearing/drawing the original 32x32 moving panels.
PAINTED_PORTALS = ((1280, 112, 1280.25, 106.75, 1303.25, 141.25),
                   (1904, 96, 1917.5, 96.25, 1939.75, 126.75))


def render_strip(tiles, columns, strip, width=128, height=10):
    result = np.zeros((height * 16, width * 16, 4), np.uint8)
    for row in range(height):
        for col in range(width):
            tile = strip[row * width + col]
            x, y = tile % columns * 16, tile // columns * 16
            result[row * 16:(row + 1) * 16, col * 16:(col + 1) * 16] = tiles[y:y + 16, x:x + 16]
    return result


def overlay_base_damage(scene, level, tile_sheet, strip_index):
    """Restore the source-registered Base wall fractures, rubble and broken blocks.

    The whole-scene master supplies the painted station art. These small marks are
    copied from the original tile atlas at their exact map cells so the distinctive
    wall cracks and damaged cyan blocks retain their original silhouettes/placement.
    Debris is detail only; Base collision is still determined by the original solid
    tile IDs, not by these cyan-colored pixels.
    """
    result = scene.copy()
    grid = np.asarray(level['strips'][strip_index]).reshape(level['h'], level['w'])
    atlas = np.asarray(tile_sheet)
    if atlas.shape[2] == 3:
        atlas = np.concatenate([atlas, np.full((*atlas.shape[:2], 1), 255, np.uint8)], axis=2)

    def tile_pixels(index):
        x, y = index % 16 * 16, index // 16 * 16
        return atlas[y:y + 16, x:x + 16]

    def mark_mask(index, original):
        if index in (29, 30):
            # The source wall crack is black with a one-pixel white edge. Ignore
            # the panel's own gray/white horizontal frame where the crack crosses it.
            rgb = original[:, :, :3]
            black = np.all(rgb == (0, 0, 0), axis=2)
            white = np.all(rgb == (255, 255, 255), axis=2)
            padded = np.pad(black, 1)
            adjacent = (padded[:-2, :-2] | padded[:-2, 1:-1] | padded[:-2, 2:]
                        | padded[1:-1, :-2] | padded[1:-1, 2:]
                        | padded[2:, :-2] | padded[2:, 1:-1] | padded[2:, 2:])
            mask = black | (white & adjacent)
            if index == 30:
                # This row is the panel's long white sill; only the black crack
                # itself crosses it, not the rest of the bright frame.
                mask[12] = black[12]
            return mask
        if index in (32, 33):
            # These are cyan rubble silhouettes on a flat grey wall tile.
            return np.any(original[:, :, :3] != blank_wall, axis=2)
        intact = normal_block if index == 62 else normal_slab
        return np.any(original[:, :, :3] != intact[:, :, :3], axis=2)

    blank_wall = np.array([170, 170, 170], np.uint8)
    normal_block, normal_slab = tile_pixels(60), tile_pixels(61)
    for row, col in zip(*np.where(np.isin(grid, (29, 30, 32, 33, 62, 63)))):
        index = int(grid[row, col])
        original = tile_pixels(index)
        mask = mark_mask(index, original)
        scaled = np.repeat(np.repeat(original, SCALE, axis=0), SCALE, axis=1)
        scaled_mask = np.repeat(np.repeat(mask, SCALE, axis=0), SCALE, axis=1)
        y, x = int(row) * 16 * SCALE, int(col) * 16 * SCALE
        patch = result[y:y + 16 * SCALE, x:x + 16 * SCALE]
        patch[scaled_mask] = scaled[scaled_mask]
    return result


def write_guides(area='FOREST'):
    art = AREA_ART[area]; art.mkdir(parents=True, exist_ok=True)
    level = json.loads((ASSETS / f'levels/{area}.json').read_text())
    info = json.loads((ASSETS / f'tiles/{area}.json').read_text())
    tiles = np.array(Image.open(ASSETS / f'tiles/{area}.png').convert('RGBA'))
    for index, strip in enumerate(level['strips']):
        if area in GAP_HILL_TILES:
            # The original lets the far hill continue behind pits, which hides them. The guide shows every
            # pit as open starfield below the ground line (guide only; the game's tiles are unchanged).
            strip = list(strip); last = (level['h'] - 1) * level['w']
            for column in range(level['w']):
                if strip[last + column] in GAP_HILL_TILES[area] and not info['solid'][strip[last + column]]: strip[last + column] = 0
        guide = render_strip(tiles, info['cols'], strip, level['w'], level['h'])
        if area in VOID_PITS:
            # The grey station wall also shows through every gap in the deck, so pits are hard to see. The
            # guide draws each pit as pure black open space (guide only; the game's tiles are unchanged).
            bottom = (level['h'] - 1) * 16
            for column in range(level['w']):
                if not info['solid'][strip[(level['h'] - 1) * level['w'] + column]]:
                    guide[bottom:bottom + 16, column * 16:column * 16 + 16] = (0, 0, 0, 255)
        Image.fromarray(guide).save(art / f'{area}_{index}_original.png')
        Image.fromarray(np.kron(guide, np.ones((2, 2, 1), np.uint8))).save(art / f'{area}_{index}_guide.png')
        panels = np.concatenate([guide[:, start:start + PANEL_WIDTH] for start in PANEL_STARTS], axis=0)
        Image.fromarray(np.kron(panels, np.ones((2, 2, 1), np.uint8))).save(art / f'{area}_{index}_panels_guide.png')


def footholds(level, solid, strip_index=0):
    """Exposed raised collision tops that must not disappear into painted walls."""
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    occupied = np.array(solid, bool)[grid]
    ledges = []
    for row in range(level['h'] - 1):
        # Read-only historical surface hints, never instructions to paint bars.
        exposed = occupied[row] & np.isin(grid[row], (81, 84)) & (~occupied[row - 1] if row else True)
        padded = np.pad(exposed.astype(int), 1)
        for start, end in zip(np.flatnonzero(np.diff(padded) == 1), np.flatnonzero(np.diff(padded) == -1)):
            ledges.append((int(start) * 16, row * 16, int(end - start) * 16))
    return ledges


def assemble_panels(master, resample, strip_index=0, area='FOREST'):
    layout = LAYOUTS[area][strip_index]; width, height = layout['size']
    if master.shape[:2] != (height, width):
        raise ValueError(f'{area} {strip_index} scene master must be the documented {width}x{height} three-panel painting')
    panels = [resample(master[y:y + h], PANEL_WIDTH * SCALE, 160 * SCALE).round().clip(0, 255).astype(np.uint8)
              for y, h in layout['rows']]
    scene = np.zeros((160 * SCALE, 2048 * SCALE, 4), np.uint8)
    scene[:, :PANEL_WIDTH * SCALE] = panels[0]
    joins = []
    for start, panel in zip(PANEL_STARTS[1:], panels[1:]):
        x = start * SCALE; overlap = 128 * SCALE
        left, right = scene[:, x:x + overlap].astype(float), panel[:, :overlap].astype(float)
        # Place joins between trunks where possible, not through a tree figure.
        brown = lambda a: (a[:, :, 0] > a[:, :, 1] * 1.2) & (a[:, :, 1] > a[:, :, 2] * 1.2) & (a[:, :, 0] > 65)
        cost = np.abs(left[:, :, :3] - right[:, :, :3]).mean(axis=(0, 2))
        cost += (brown(left) | brown(right)).mean(axis=0) * 150
        # A crossfade through a limestone ledge ghosts two slightly shifted copies of it.
        cream = lambda a: (a[:, :, 0] > 200) & (a[:, :, 1] > 180) & (a[:, :, 2] > 120) & (a[:, :, 0] - a[:, :, 2] > 35)
        cost += (cream(left) | cream(right)).mean(axis=0) * 600
        if area == 'LAKE':   # keep joins in open sky/water, never through railings, decks or masonry
            art = lambda a: (a[:, :, 2] - a[:, :, 0] < 55) | (a[:, :, 1] > a[:, :, 2] * 1.1)
            cost += (art(left) | art(right)).mean(axis=0) * 250
        if area == 'SPACE':  # keep joins in open space, never through rock, amber slabs or buildings
            cost += (space_material(left) | space_material(right)).mean(axis=0) * 250
        if area == 'COMP':   # keep joins out of pipes, plates and hoses, where a double image would show
            cost += (comp_material(left) | comp_material(right)).mean(axis=0) * 250
        if area == 'CASTLE':   # keep joins out of stone and oak, where a double image would show
            cost += (castle_material(left) | castle_material(right)).mean(axis=0) * 250
        if area == 'SHED':   # keep joins out of stone and cubes, where a double image would show
            cost += (shed_material(left) | shed_material(right)).mean(axis=0) * 250
        if area == 'CAVE':   # keep joins out of rock and brick, where a double image would show
            cost += (cave_material(left) | cave_material(right)).mean(axis=0) * 250
        if area == 'BASE':   # keep joins out of the cyan blocks, where a double image would show
            cost += (base_material(left) | base_material(right)).mean(axis=0) * 250
        cost = np.convolve(cost, np.ones(33) / 33, mode='same')
        margin = 24 * SCALE
        seam = int(np.argmin(cost[margin:-margin]) + margin)
        radius = 6 * SCALE
        alpha = np.clip((np.arange(overlap) - seam + radius) / (2 * radius), 0, 1)[None, :, None]
        scene[:, x:x + overlap] = np.rint(left * (1 - alpha) + right * alpha).astype(np.uint8)
        scene[:, x + overlap:x + panel.shape[1]] = panel[:, overlap:]
        joins.append(start + seam / SCALE)
    scene[:, :, 3] = 255
    return scene, joins


def register_interactions(scene, level, tiles, doors, strip_index=0):
    """Clear exact door openings. Do not stamp artificial platform overlays."""
    result = scene.copy()
    for door in doors:
        x, y = door['x'] * SCALE, door['y'] * SCALE
        result[y:y + 32 * SCALE, x:x + 32 * SCALE] = [0, 0, 0, 255]
    return result


def clear_bottom_voids(scene, level, strip_index):
    """Keep actual bottomless holes open, without erasing backdrop stone walls.

    Only original sky cells connected to the bottom in the last three rows are
    cleared. A floating branch interrupts the clearance, so it stays painted.
    """
    result = scene.copy()
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    for col in range(level['w']):
        row = level['h'] - 1
        while row >= level['h'] - 3 and grid[row, col] in (0, 61, 62): row -= 1
        if row == level['h'] - 1: continue
        x = col * 16 * SCALE
        y0 = (row + 1) * 16 * SCALE
        rgb = scene[y0:, x:x + 16 * SCALE, :3].astype(float)
        # Preserve the painting's existing textured night sky. The former
        # whole-cell median fill itself looked like a blue rectangular overlay.
        green = (rgb[:, :, 1] > rgb[:, :, 0] * 1.1) & (rgb[:, :, 1] > rgb[:, :, 2] * 1.3)
        earth = (rgb[:, :, 0] > rgb[:, :, 1] * 1.05) & (rgb[:, :, 1] > rgb[:, :, 2] * 1.1) & (rgb[:, :, 0] - rgb[:, :, 2] > 18)
        false_floor = green | earth
        for _ in range(3):
            padded = np.pad(false_floor, 1)
            false_floor = (padded[1:-1, 1:-1] | padded[:-2, 1:-1] | padded[2:, 1:-1]
                           | padded[1:-1, :-2] | padded[1:-1, 2:])
        if not false_floor.any(): continue
        ys = (32 * SCALE + np.arange(scene.shape[0] - y0)[::-1] % (32 * SCALE)).astype(int)
        sky = scene[ys, x:x + 16 * SCALE, :3].copy()
        invalid = ~((sky[:, :, 2] > sky[:, :, 0] * 1.1) & (sky[:, :, 2] > sky[:, :, 1] * .8))
        fallback = np.median(scene[:32 * SCALE, x:x + 16 * SCALE, :3], axis=0).astype(np.uint8)
        sky[invalid] = np.broadcast_to(fallback, sky.shape)[invalid]
        result[y0:, x:x + 16 * SCALE, :3][false_floor] = sky[false_floor]
    return result


def register_wall_floor(scene, level, strip_index, ledges=()):
    """Continue the whole painted wall by deformation, never pasted stone cells."""
    result = scene.copy()
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    # Separate the existing painted faces from the background being stretched.
    # Otherwise the same ledge is sampled a second time lower down the wall.
    masonry = scene.copy()
    for x, y, width in ledges:
        a, b = max(0, (x - 2) * SCALE), min(scene.shape[1], (x + width + 2) * SCALE)
        top, bottom = max(1, (y - 2) * SCALE), min(scene.shape[0] - 1, (y + 12) * SCALE)
        # One object-sized sample from its own adjacent bare wall preserves
        # stone texture. A linear color fill becomes vertical streaks when the
        # wall is extended; per-cell or repeated material stamps are not used.
        height = bottom - top
        source_rows = np.maximum(0, np.arange(top - height, top))
        masonry[top:bottom, a:b, :3] = scene[source_rows, a:b, :3]
    changes = np.diff(np.pad((grid[-1] == 44).astype(int), 1))
    for start, end in zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)):
        x0, x1 = int(start) * 16 * SCALE, int(end) * 16 * SCALE
        rgb = scene[:, x0:x1, :3].astype(float)
        green = ((rgb[:, :, 1] > rgb[:, :, 0] * 1.15) & (rgb[:, :, 1] > rgb[:, :, 2] * 1.4)).mean(axis=1)
        rows = np.flatnonzero(green[112 * SCALE:] > .3)
        stop = min(139, 111 + rows[0] / SCALE) if len(rows) else 139
        anchor = min(104, stop - 16)
        xx, yy = np.meshgrid(np.arange(x0, x1), np.arange(scene.shape[0]))
        source_y = np.interp(np.arange(scene.shape[0]) / SCALE, [0, anchor, 160], [0, anchor, stop]) * SCALE
        # Smooth the deformation at the ends of each complete wall section.
        edge = np.minimum(np.arange(x1 - x0), np.arange(x1 - x0)[::-1]) / (4 * SCALE)
        weight = np.clip(edge, 0, 1)[None, :]
        sy = yy * (1 - weight) + source_y[:, None] * weight
        # Existing painted ledges were already aligned. Pin their complete
        # faces/shadows while extending only the masonry around/below them.
        protect = np.zeros(sy.shape, float)
        for x, y, width in ledges:
            if (x + width + 8) * SCALE <= x0 or (x - 8) * SCALE >= x1: continue
            wx = np.clip(np.minimum((xx / SCALE - x + 8) / 8,
                                   (x + width + 8 - xx / SCALE) / 8), 0, 1)
            wy = np.clip(np.minimum((yy / SCALE - y + 8) / 8,
                                   (y + 17 - yy / SCALE) / 8), 0, 1)
            wx = wx * wx * (3 - 2 * wx); wy = wy * wy * (3 - 2 * wy)
            protect = np.maximum(protect, wx * wy)
        warped = sample_grid(masonry, xx, sy)
        result[:, x0:x1] = np.rint(warped * (1 - protect[:, :, None])
                                    + scene[:, x0:x1] * protect[:, :, None]).astype(np.uint8)
    return result


def match_left_edge(scene, previous, band=16 * SCALE):
    """A short fence/sky/grass continuation; never change the approved strip 0."""
    result = scene.copy()
    weight = np.linspace(0, 1, band)
    weight = weight * weight * (3 - 2 * weight)
    continuation = previous[:, -band:][:, ::-1].astype(float)
    result[:, :band] = np.rint(continuation * (1 - weight[None, :, None])
                              + scene[:, :band] * weight[None, :, None]).astype(np.uint8)
    return result


def register_painted_portals(scene):
    """Warp each whole painted portal locally, not just its black hole/one row."""
    result = scene.copy()
    for x, y, left, top, right, bottom in PAINTED_PORTALS:
        x0, x1 = x - 32, x + 64; y0, y1 = max(0, y - 48), min(160, y + 64)
        xs = np.interp(np.arange(x0 * SCALE, x1 * SCALE) / SCALE,
                       [x0, x - 8, x, x + 32, x + 40, x1],
                       [x0, left - 8, left, right, right + 8, x1]) * SCALE
        ys = np.interp(np.arange(y0 * SCALE, y1 * SCALE) / SCALE,
                       [y0, y - 8, y, y + 32, min(y + 40, y1), y1],
                       [y0, top - 8, top, bottom, min(bottom + 8, y1), y1]) * SCALE
        ax, ay = xs.astype(int), ys.astype(int)
        bx, by = np.minimum(ax + 1, scene.shape[1] - 1), np.minimum(ay + 1, scene.shape[0] - 1)
        wx, wy = (xs - ax)[None, :, None], (ys - ay)[:, None, None]
        patch = ((scene[ay[:, None], ax] * (1 - wx) + scene[ay[:, None], bx] * wx) * (1 - wy)
                 + (scene[by[:, None], ax] * (1 - wx) + scene[by[:, None], bx] * wx) * wy)
        result[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE] = np.rint(patch).astype(np.uint8)
    return result


def export_scenes(resample):
    entries = []
    for area, art in AREA_ART.items():
        if not any((art / f'{area}_{index}_painted_panels.png').exists() for index in range(3)): continue
        level = json.loads((ASSETS / f'levels/{area}.json').read_text())
        tiles = json.loads((ASSETS / f'tiles/{area}.json').read_text())
        for index in range(len(level['strips'])):
            master = art / f'{area}_{index}_painted_panels.png'
            if not master.exists(): continue
            scene, joins = assemble_panels(np.array(Image.open(master).convert('RGBA')), resample, index, area)
            if area == 'BASE':
                tile_sheet = np.array(Image.open(ASSETS / 'tiles/BASE.png').convert('RGBA'))
                scene = overlay_base_damage(scene, level, tile_sheet, index)
            # Art-first direction: no wall/ledge/wood/portal warps, sky repairs,
            # copied border bands or collision-shaped edits to this image.
            collision = derive_collision(scene, level, tiles, index, area)
            output = ASSETS / f'remastered/scenes/{area}_{index}.png'; output.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(scene).save(output)
            entries.append({'area': area, 'strip': index, 'sheet': f'assets/remastered/scenes/{area}_{index}.png',
                            'width': 2048, 'height': 160, 'scale': SCALE, 'panelJoins': joins,
                            'revision': hashlib.sha256(scene.tobytes()).hexdigest()[:16], 'collision': collision})
    return entries


if __name__ == '__main__':
    import sys
    for area in sys.argv[1:] or ['FOREST']:
        write_guides(area)
        print(f'Actor-free {area} scene guides -> {AREA_ART[area].relative_to(ROOT)}')
