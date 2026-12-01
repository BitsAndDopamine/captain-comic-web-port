"""Measure optional Remastered collision geometry; never reshape the painting."""
import json
from collections import deque
from pathlib import Path

import numpy as np

from forest_scene_registration import ledge_bounds, wood_components, wood_pixels

SCALE = 4
WORLD = Path(__file__).resolve().parents[1] / 'web/assets/world.json'
MAX_RISE = 6.4          # a step no taller than this is always walkable (the player climbs 8)
STEP_MARGIN = (3., 6.5)  # first step beyond the door each side, then per extra step
def runs(mask):
    change = np.diff(np.pad(np.asarray(mask, int), 1))
    return [(int(a), int(b)) for a, b in zip(np.flatnonzero(change == 1), np.flatnonzero(change == -1))]


def measure_wood(scene, grid):
    """Bounding surfaces of each actual painted stem and its branch ends."""
    result = []
    for cells in wood_components(grid):
        columns = sorted({c for r, c in cells})
        tops = {c: min(r for r, cc in cells if cc == c) * 16 for c in columns}
        bottoms = {c: (max(r for r, cc in cells if cc == c) + 1) * 16 for c in columns}
        stem = max(columns, key=lambda c: bottoms[c] - tops[c])
        x0, x1 = max(0, columns[0] * 16 - 16), min(2048, (columns[-1] + 1) * 16 + 16)
        y0, y1 = max(0, min(tops.values()) - 24), min(160, max(bottoms.values()))
        brown = wood_pixels(scene[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE, :3])
        a, b = max(x0, stem * 16 - 12), min(x1, (stem + 1) * 16 + 12)
        density = brown[:max(1, (min(tops[stem] + 28, 136) - y0) * SCALE), (a - x0) * SCALE:(b - x0) * SCALE].sum(axis=0)
        center = int(np.convolve(density, np.ones(7) / 7, mode='same').argmax()) + (a - x0) * SCALE
        rows = np.flatnonzero(brown[:, max(0, center - 3):center + 4].any(axis=1))
        if not len(rows): continue
        cap = int(rows[0]); probe = min(cap + 6 * SCALE, len(brown) - 1)
        xs = np.flatnonzero(brown[max(cap, probe - 3):probe + 4].any(axis=0))
        xs = xs[np.abs(xs - center) < 14 * SCALE]
        if not len(xs): continue
        left, right = x0 + xs.min() / SCALE - .5, x0 + (xs.max() + 1) / SCALE + .5
        top = y0 + cap / SCALE - .5
        result.append([float(left), float(top), float(right - left), float(bottoms[stem] - top), 'wood'])
        for c, is_left in ((columns[0], True), (columns[-1], False)):
            if c == stem: continue
            begin = max(0, (tops[c] - 24 - y0) * SCALE)
            end = min(len(brown), (tops[c] + 8 - y0) * SCALE)
            part = brown[begin:end].copy()
            if is_left: part[:, max(0, int((left - x0 - 2) * SCALE)):] = False
            else: part[:, :min(part.shape[1], int((right - x0 + 2) * SCALE))] = False
            ys = np.flatnonzero(part.any(axis=1))
            if not len(ys): continue
            first = int(ys[0]); points = np.flatnonzero(part[first:first + 4 * SCALE].any(axis=0))
            if not len(points): continue
            branch_top = y0 + (begin + first) / SCALE - .5
            branch_left = x0 + points.min() / SCALE - .5 if is_left else right - 1
            branch_right = left + 1 if is_left else x0 + (points.max() + 1) / SCALE + .5
            # A split wooden tip remains one solid branch; its small visual
            # notch is not a passage for the 32px hero.
            height = min(12, max(4, bottoms[c] - branch_top))
            result.append([float(branch_left), float(branch_top), float(branch_right - branch_left), float(height), 'wood'])
    return result


def measure_ground(scene, supported_runs=None):
    rgb = scene[:, :, :3].astype(float); r, g, b = rgb.transpose(2, 0, 1)
    green = (g > r * 1.08) & (g > b * 1.3) & (g > 40)
    soil = (r > g * 1.08) & (g > b * 1.12) & (r > 35)
    grass_nearby = np.convolve(green[128 * SCALE:153 * SCALE].any(axis=0), np.ones(33 * SCALE) / (33 * SCALE), mode='same') > .12
    present = soil[144 * SCALE:].any(axis=0) & grass_nearby
    # Mortar speckles and highlights are not holes in an earth island. Only
    # bridge sub-4px texture gaps; the painted pits are much wider than this.
    for a, b in runs(~present):
        if a and b < len(present) and b - a <= 4 * SCALE: present[a:b] = True
    result = []
    for a, b in runs(present):
        if b - a < 8 * SCALE: continue
        spans = [(a, b)] if supported_runs is None else [
            (max(a, left), min(b, right)) for left, right in supported_runs if min(b, right) > max(a, left)]
        for left, right in spans:
            if right - left < 8 * SCALE: continue
            # Measure the dense lawn within each supported island, not the
            # first tall blade anywhere along it. Sparse tufts are decoration
            # and must not leave the player hovering.
            coverage = green[128 * SCALE:153 * SCALE, left:right].mean(axis=1)
            smooth = np.convolve(coverage, np.ones(5) / 5, mode='same')
            threshold = max(.36, float(smooth.max()) * .93)
            ys = np.flatnonzero(smooth >= threshold)
            top = 128 + ys[0] / SCALE if len(ys) else 144
            result.append([left / SCALE, float(top), (right - left) / SCALE, 160 - float(top), 'ground'])
    return result


def measure_rocks(scene, grid):
    """Approximate each visible forest boulder with short horizontal contour slices.

    A single bounding rectangle catches the empty corners around a rounded stone. The retained 2px-high
    slices follow the low-chroma rock pixels, with a 1px allowance for the dark ink edge. Texture gaps are
    bridged only when one slice is missing; flowers, grass and nearby backdrops are excluded by material.
    """
    rgb = scene[:, :, :3].astype(float)
    spread = rgb.max(axis=2) - rgb.min(axis=2)
    mean = rgb.mean(axis=2)
    material = (spread < 55) & (mean > 55)
    result = []
    for row in range(grid.shape[0]):
        for a, b in runs(np.isin(grid[row], (82, 83))):
            x0, x1 = max(0, a * 16 - 8), min(2048, b * 16 + 8)
            y0, y1 = max(0, row * 16 - 12), min(160, (row + 1) * 16)
            mask = material[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE]
            h, w = y1 - y0, x1 - x0
            coverage = mask.reshape(h, SCALE, w, SCALE).mean(axis=(1, 3))
            spans = []
            for y in range(0, h, 2):
                band = coverage[y:min(y + 2, h)]
                columns = np.flatnonzero((band >= .10).any(axis=0))
                spans.append((int(columns.min()), int(columns.max()) + 1)
                             if len(columns) >= 10 else None)

            # Rock texture can leave one 2px band empty. Bridge at most one such band, never a real gap.
            valid = [i for i, span in enumerate(spans) if span is not None]
            for first, last in zip(valid, valid[1:]):
                if last - first == 2:
                    left0, right0 = spans[first]; left1, right1 = spans[last]
                    spans[first + 1] = (round((left0 + left1) / 2), round((right0 + right1) / 2))

            for n, span in enumerate(spans):
                if span is None: continue
                left, right = span
                top = y0 + n * 2
                bottom = min(y1, top + 2)
                left = max(x0, x0 + left - 1.)
                right = min(x1, x0 + right + 1.)
                if right > left and bottom > top:
                    result.append([float(left), float(top), float(right - left), float(bottom - top), 'rock'])
    return result


def clip_ground_to_original_floor(rects, grid, solid_tiles):
    """Keep measured grass collision only over cells that have original bottom-row support.

    A painted grass strip can visually bridge an original fall-through shaft (Forest 0 has an 11-cell
    shaft under the ruined wall). Preserve that gameplay pit in the Remastered collision without editing
    the painting. Foreground ledges, wood, rocks and door steps are separate shapes and are not clipped.
    """
    floor = np.asarray(solid_tiles, bool)[grid[-1]]
    supported = runs(floor)
    clipped = []
    for x, y, w, h, kind in rects:
        if kind != 'ground':
            clipped.append([x, y, w, h, kind])
            continue
        right = x + w
        for start, end in supported:
            left, stop = max(x, start * 16), min(right, end * 16)
            if stop > left:
                clipped.append([float(left), y, float(stop - left), h, kind])
    return clipped


def original_doors(strip_index, area_name='FOREST'):
    world = json.loads(WORLD.read_text())
    area = next(a for a in world['areas'] if a['area'] == area_name)
    return area['strips'][strip_index]['doors']


def ground_top(rects, x, below=None):
    """Topmost ground surface under x; with `below`, only surfaces at/below the door sill (Lake piers and decks)."""
    tops = [r[1] for r in rects if r[4] == 'ground' and r[0] <= x <= r[0] + r[2] and (below is None or r[1] >= below - 6)]
    return min(tops) if tops else None


def extend_round_door_top(scene, left, right, top, bottom, dark_max):
    """Include the narrow crown rows of a rounded dark doorway, not its bounding-box truncation."""
    x0, x1 = round(left * SCALE), round(right * SCALE)
    y0, y1 = round(top * SCALE), round(bottom * SCALE)
    opening = scene[y0:y1, x0:x1, :3].max(axis=2) <= dark_max
    if not opening.size: return top
    profile = opening.sum(axis=1)
    widest = int(profile.max())
    if not widest or int(profile[:SCALE].max()) >= widest * .8: return top

    centre = (x1 - x0) // 2
    extended = y0
    for y in range(y0 - 1, max(-1, y0 - 4 * SCALE - 1), -1):
        row = scene[y, x0:x1, :3].max(axis=1) <= dark_max
        span = next(((a, b) for a, b in runs(row) if a <= centre < b), None)
        if span is None or span[1] - span[0] > widest * .8: break
        extended = y
    return extended / SCALE


def measure_door(scene, record, rects, lake=False, double=False, search=2, dark_max=40):
    """Measure the painted doorway from the picture and build walkable steps to it.

    The painted opening is the dark region on the original 32x32 door record. Its
    floor (the lit sill just below the dark area) becomes the standing surface; any
    drop to the grass is bridged by steps no taller than MAX_RISE so the door can be
    reached on foot from either side, not only by jumping down onto it.
    """
    # `search` widens the box that is scanned for the dark opening when the painter drew the doorway noticeably off
    # the original 32x32 record (COMP's cottage door sits ~16 px higher than its record).
    pad = max(8, search + 6); span = 32 + 2 * pad
    x0, y0 = max(0, int(record['x'] - pad)), max(0, int(record['y'] - pad))      # doors at the strip edge
    region = scene[y0 * SCALE:(y0 + span) * SCALE, x0 * SCALE:(x0 + span) * SCALE, :3].astype(int)
    dark = region.max(axis=2) <= dark_max      # COMP: the board itself is near-black, so only pure black counts
    cy, cx = int((record['y'] + 16 - y0) * SCALE), int((record['x'] + 16 - x0) * SCALE)
    wide = False
    if double:
        # A painted double door: two dark leaves with a frame post between them, so the centre is not
        # dark. Take the dark leaves inside the original 32x32 record as one opening.
        bx0, bx1 = max(0, int((record['x'] - search - x0) * SCALE)), int((record['x'] + 32 + search - x0) * SCALE)
        by0, by1 = max(0, int((record['y'] - search - y0) * SCALE)), int((record['y'] + 32 + search - y0) * SCALE)
        box = dark[by0:by1, bx0:bx1]
        if search > 2:
            # Wide search: pick the one connected, rectangular, door-sized pure-black blob inside the box.
            step = 2; small = box[::step, ::step]; labels = np.zeros(small.shape, int); best = None
            for sy, sx in zip(*np.nonzero(small)):
                if labels[sy, sx]: continue
                label = labels.max() + 1; labels[sy, sx] = label; queue = deque([(sy, sx)]); cells = []
                while queue:
                    cy2, cx2 = queue.popleft(); cells.append((cy2, cx2))
                    for ny, nx in ((cy2 - 1, cx2), (cy2 + 1, cx2), (cy2, cx2 - 1), (cy2, cx2 + 1)):
                        if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] and small[ny, nx] and not labels[ny, nx]:
                            labels[ny, nx] = label; queue.append((ny, nx))
                ys2, xs2 = zip(*cells); h2, w2 = max(ys2) - min(ys2) + 1, max(xs2) - min(xs2) + 1
                size_ok = 16 * SCALE / step <= w2 <= 48 * SCALE / step and 16 * SCALE / step <= h2 <= 48 * SCALE / step
                if size_ok and len(cells) >= .85 * w2 * h2 and (best is None or len(cells) > len(best[0])): best = (cells, min(ys2), max(ys2), min(xs2), max(xs2))
            if best is None: return None
            _, ya, yb, xa, xb = best
            left, right = x0 + (bx0 + xa * step) / SCALE, x0 + (bx0 + (xb + 1) * step) / SCALE
            top, bottom = y0 + (by0 + ya * step) / SCALE, y0 + (by0 + (yb + 1) * step) / SCALE
            wide = True
        elif box.size == 0 or box.mean() < .25: return None
    if wide: pass
    elif double:
        columns = box.mean(axis=0); xs = np.flatnonzero(columns >= .5 * columns.max())
        rows = box[:, xs.min():xs.max() + 1].mean(axis=1); ys = np.flatnonzero(rows >= .5 * rows.max())
        left, right = x0 + (bx0 + xs.min()) / SCALE, x0 + (bx0 + xs.max() + 1) / SCALE
        top, bottom = y0 + (by0 + ys.min()) / SCALE, y0 + (by0 + ys.max() + 1) / SCALE
    else:
        if not dark[cy, cx]: return None
        seen = np.zeros(dark.shape, bool); queue = deque([(cy, cx)]); seen[cy, cx] = True
        while queue:
            y, x = queue.popleft()
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < dark.shape[0] and 0 <= nx < dark.shape[1] and dark[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; queue.append((ny, nx))
        # Thin dark outlines beside the frame may join the opening; keep the rows and
        # columns that are mostly dark, which is the door rectangle itself.
        columns, rows = seen.sum(axis=0), seen.sum(axis=1)
        xs = np.flatnonzero(columns >= .7 * columns.max()); ys = np.flatnonzero(rows >= .7 * rows.max())
        left, right = x0 + xs.min() / SCALE, x0 + (xs.max() + 1) / SCALE
        top, bottom = y0 + ys.min() / SCALE, y0 + (ys.max() + 1) / SCALE
    top = extend_round_door_top(scene, left, right, top, bottom, dark_max)
    centre = (left + right) / 2
    ground = ground_top(rects, centre, bottom if lake else None)
    # The lit sill face starts within a few pixels under the opening.
    band = scene[int(bottom * SCALE):int((bottom + 5) * SCALE), int((centre - 4) * SCALE):int((centre + 4) * SCALE), :3].astype(float).mean(axis=(1, 2))
    lit = np.flatnonzero(band > 70)
    sill = bottom + (lit[0] / SCALE if len(lit) else 0)
    steps = []
    scene_width = scene.shape[1] / SCALE
    def add_step(level, floor, margin):
        step_left, step_right = max(0., left - margin), min(scene_width, right + margin)
        if step_right > step_left:
            steps.append([step_left, level, step_right - step_left, floor - level, 'stair'])
    if lake and ground is not None:
        # A narrow stoop (the rocket stairs) stands above the deck: add walkable steps down to it.
        block = next((r for r in rects if r[4] == 'ground' and abs(r[1] - ground) < .6 and r[0] <= centre <= r[0] + r[2]), None)
        if block is not None and block[2] <= (right - left) + 24:
            lows = [r[1] for r in rects if r[4] == 'ground' and r[1] >= ground + 4 and r[0] < block[0] + block[2] + 12 and r[0] + r[2] > block[0] - 12]
            if lows:
                floor = min(lows); gap = floor - ground; count = int(np.ceil(gap / MAX_RISE))
                for k in range(1, count):
                    level = ground + k * gap / count; margin = STEP_MARGIN[0] + STEP_MARGIN[1] * k
                    add_step(level, floor, margin)
        sill = ground
        ground = None
    if ground is not None:
        # A doorway at ground level: the opening may run a little under the painted grass line.
        if -8 <= ground - sill <= 2.5: sill = ground
        elif ground > sill:
            gap = ground - sill; count = int(np.ceil(gap / MAX_RISE))
            for k in range(count):
                level = sill + k * gap / count
                margin = STEP_MARGIN[0] + STEP_MARGIN[1] * k
                add_step(level, ground, margin)
    # Door panels occupy only the painted dark aperture; the sill/floor remains
    # foreground scenery. Preserve its actual curved/double-leaf silhouette as
    # quarter-pixel row spans so runtime panels cannot cover the surrounding frame.
    door_x, door_y = round(float(left), 2), round(float(top), 2)
    door_w, door_h = round(float(right - left), 2), round(float(bottom - top), 2)
    mask_x0, mask_y0 = round(door_x * SCALE), round(door_y * SCALE)
    mask_x1, mask_y1 = round((door_x + door_w) * SCALE), round((door_y + door_h) * SCALE)
    aperture = scene[mask_y0:mask_y1, mask_x0:mask_x1, :3].max(axis=2) <= dark_max
    door = {'slot': record['slot'], 'x': door_x, 'y': door_y, 'w': door_w, 'h': door_h,
            'sill': round(float(sill), 2),
            'apertureMask': {
                'scale': SCALE, 'width': int(aperture.shape[1]),
                'offsetX': round(mask_x0 / SCALE - door_x, 3),
                'offsetY': round(mask_y0 / SCALE - door_y, 3),
                'rows': [[[a, b] for a, b in runs(row)] for row in aperture],
            }}
    return {'door': door, 'steps': steps}


def derive_collision(scene, level, tiles, strip_index, area='FOREST'):
    if area == 'LAKE': return derive_lake_collision(scene, level, tiles, strip_index)
    if area == 'SPACE': return derive_lake_collision(scene, level, tiles, strip_index, 'SPACE', space_material, .7, 3)
    if area == 'COMP': return derive_lake_collision(scene, level, tiles, strip_index, 'COMP', comp_material, .7, 3, visible=.55, fill_mass=True, headroom=True, prune=.25,
                                         no_add=(COMP_NO_ADD.get(strip_index, []), comp_grass))
    if area == 'CASTLE': return derive_lake_collision(scene, level, tiles, strip_index, 'CASTLE', castle_material, .7, 3, fill_mass=True, headroom=True)
    if area == 'SHED': return derive_lake_collision(scene, level, tiles, strip_index, 'SHED', shed_material, .7, 3, visible=.5, fill_mass=True, headroom=True)
    if area == 'CAVE': return derive_lake_collision(scene, level, tiles, strip_index, 'CAVE', cave_material, .7, 3, fill_mass=True)
    if area == 'BASE': return derive_lake_collision(scene, level, tiles, strip_index, 'BASE', base_material, .7, 3, fill_mass=True)
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    floor = np.asarray(tiles['solid'], bool)[grid[-1]]
    supported_runs = [(a * 16 * SCALE, b * 16 * SCALE) for a, b in runs(floor)]
    rects = clip_ground_to_original_floor(measure_ground(scene, supported_runs), grid, tiles['solid']) + measure_wood(scene, grid)
    for row in range(10):
        exposed = (grid[row] == 81) & (~np.array(tiles['solid'], bool)[grid[row - 1]] if row else True)
        for a, b in runs(exposed):
            bounds = ledge_bounds(scene, a * 16, row * 16, (b - a) * 16)
            if bounds:
                left, top, right, bottom = bounds
                rects.append([left, top, right - left, bottom - top, 'ledge'])
    # Rounded boulders are measured separately from backdrop stone walls; contour slices avoid invisible box corners.
    rects.extend(measure_rocks(scene, grid))
    doors = []
    for record in original_doors(strip_index):
        door = measure_door(scene, record, rects)
        if door is None: continue
        doors.append(door['door']); rects.extend(door['steps'])
    rects = [[round(float(x), 2), round(float(y), 2), round(float(w), 2), round(float(min(h, 160 - y)), 2), kind]
             for x, y, w, h, kind in rects if w > 0 and h > 0 and 0 <= y < 160]
    return {'version': 1, 'solids': rects, 'doors': doors}


def lake_material(scene):
    """Platform/building pixels: anything that is not open sky or lake water (both blue-dominant)."""
    rgb = scene[:, :, :3].astype(int)
    return ~(((rgb[:, :, 2] - rgb[:, :, 0]) >= 62) & (rgb[:, :, 2] >= 120))


def space_material(scene):
    """Solid moon rock: bright warm cream/grey (ground, rocket, bunker) or amber crystal slabs.

    Planets are saturated blue/green/red, stars are tiny, and the far hills are deliberately painted
    dark, so none of them pass.
    """
    rgb = scene[:, :, :3].astype(int)
    lum = rgb.mean(axis=2); spread = rgb.max(axis=2) - rgb.min(axis=2)
    grey = (lum >= 125) & (spread <= 100) & (rgb[:, :, 0] >= rgb[:, :, 2] - 10)   # warm cream/grey, never blue-tinted
    red = np.maximum(rgb[:, :, 0], 1)
    amber = (rgb[:, :, 0] >= 150) & (rgb[:, :, 1] >= 90) & (rgb[:, :, 2] <= 100) & (rgb[:, :, 1] / red >= .45) & (rgb[:, :, 1] / red <= .88)
    return grey | amber


def base_material(scene):
    """Solid station blocks: bright turquoise-cyan metal.

    The bulkhead is dark slate (low green), the window frames are silver (high red), and blue/green
    planets are not cyan (blue far above green, or green far above blue), so none of them pass.
    """
    rgb = scene[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    return (r <= 110) & (g >= 120) & (b >= 130) & (np.abs(g - b) <= 60) & (b >= r + 60)


def comp_grass(scene):
    rgb = scene[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    return (g >= 130) & (g >= r + 35) & (g >= b + 50)


# The painted cottage at the end of COMP strip 2 is decoration the hero walks into (its bricks look like grey
# steel to a colour test). Inside these boxes (x0, y0, x1, y1 in strip pixels) only grass may be added as solid.
COMP_NO_ADD = {2: [(1890, 40, 2048, 128)]}
DOOR_SEARCH = {('COMP', 2, 0): 30}      # (area, strip, slot) -> extra pixels to scan around the door record


def comp_material(scene):
    """Solid computer-world surface: chrome pipes/plates, red copper-coil hoses with blue caps and grass turf.

    The circuit board is near-black or dark maroon (red below 150 on hex traces) and the black hatch/doorway is
    black, so none of them match. Dim grey scenery (the cottage bricks) does match by colour: the tile map
    (`visible`/`prune` in derive_lake_collision) is what keeps it out.
    """
    rgb = scene[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    high, low = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    chrome = (low >= 55) & (high - low <= 50)       # ribbed grooves are dark steel, the board never exceeds ~30
    coil = (r >= 150) & (g <= 80) & (b <= 80) & (r >= g + 90)      # saturated red only: wood and soil are browner
    cap = (b >= 140) & (r <= 100) & (b >= g + 50)
    return chrome | coil | cap | comp_grass(scene)


def castle_material(scene):
    """Solid castle surface: light silver-grey granite and bright orange-brown oak.

    The wall is very dark blue-charcoal, bookcases are dark mahogany (red below 150), night windows are deep
    blue, clay pots are too dark orange-red (green close to blue), and pits are black, so none of them match.
    """
    rgb = scene[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    high, low = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    stone = (low >= 120) & (high - low <= 50)
    oak = (r >= 150) & (r >= g + 45) & (g >= b + 25) & (g >= 70) & (b <= 110)
    return stone | oak


def shed_material(scene):
    """Solid storeroom surface: cream limestone masonry and glossy saturated toy cubes.

    The back wall is very dark charcoal, the window vistas are muted (water and sky never reach the cube
    colour spread), metal frames are dark, and pits are black, so none of them match.
    """
    rgb = scene[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    stone = (r >= 150) & (g >= 135) & (b >= 90) & (r >= b + 15) & (r - b <= 120)
    high, low = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    cube = (high >= 110) & (high - low >= 85) & (low * 100 <= high * 45)
    return stone | cube


def cave_material(scene):
    """Solid cavern surface: vivid magenta crystal rock and light grey stone brick.

    The back wall is very dark teal (low red), torches are orange (blue far below red and green),
    pits are black, so none of them pass either test.
    """
    rgb = scene[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    magenta = (r >= 110) & (b >= 90) & (g * 100 <= np.minimum(r, b) * 60)
    brick = (np.minimum(np.minimum(r, g), b) >= 120) & (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) <= 55)
    return magenta | brick


def contiguous_run(row, centre, left_limit, right_limit, gap=6):
    """Extent of the material run around centre, bridging gaps of at most `gap` pixels (rope chains, posts)."""
    def walk(step, limit):
        x, misses, edge = centre, 0, centre
        while limit(x + step):
            x += step
            if row[x]: misses = 0; edge = x
            else:
                misses += 1
                if misses > gap: break
        return edge
    return walk(-1, lambda x: x >= left_limit), walk(1, lambda x: x < right_limit)


def ensure_headroom(rects, need=32., slack=8., overlap=8.):
    """Raise a measured ceiling underside so the hero (32 px tall) still fits where the original map allows it.

    A painted underside or floor top can sit a few pixels off the tile grid, leaving a two-tile corridor or a door
    chamber slightly shorter than the sprite. Where a ceiling and a floor face each other with a gap of at least
    `need - slack` but less than `need`, the ceiling's underside moves up by the deficit (the picture is not changed).
    """
    for ceiling in rects:
        bottom = ceiling[1] + ceiling[3]
        for floor in rects:
            if floor is ceiling: continue
            gap = floor[1] - bottom
            if not (need - slack <= gap < need - .01): continue
            if min(ceiling[0] + ceiling[2], floor[0] + floor[2]) - max(ceiling[0], floor[0]) < overlap: continue
            deficit = need - gap
            if ceiling[3] - deficit >= 4:
                ceiling[3] = round(ceiling[3] - deficit, 2); bottom = ceiling[1] + ceiling[3]
    return rects


def refine_painted_surface_tops(rects, material, coverage=.7, segment_width=16.):
    """Snap Base/Castle collision tops to the first dense painted surface row.

    Beveled metal, oak and granite platforms can make the generic eight-pixel run
    detector start a few pixels below the visible lip. A player then stands inside
    the foreground edge. Sample in tile-width segments so a dense local floor beside
    a door is not diluted by a long, uneven platform. Only move Base/Castle ground
    tops upward, at most four logical pixels, when the painting itself has a dense
    material row.
    """
    height, width = material.shape
    refined = []
    for rect in rects:
        if rect[4] != 'ground':
            refined.append(rect)
            continue
        x, top, w, h, _ = rect
        first = max(0, int(np.ceil(top - 4)))
        last = min(int(np.floor(top - .01)), int(np.ceil(height / SCALE)) - 1)
        end = x + w
        left = x
        while left < end - .001:
            right = min(end, left + segment_width)
            x0 = max(0, min(width, int(np.floor(left * SCALE))))
            x1 = max(0, min(width, int(np.ceil(right * SCALE))))
            surface = top
            for y in range(first, last + 1):
                band = material[y * SCALE:min(height, (y + 1) * SCALE), x0:x1]
                if band.size and band.mean() >= coverage:
                    surface = float(y)
                    break
            segment = [float(left), surface, float(right - left), float(h + top - surface), 'ground']
            if refined and refined[-1][4] == 'ground' and abs(refined[-1][0] + refined[-1][2] - left) < .001 \
                    and abs(refined[-1][1] - surface) < .001 and abs(refined[-1][3] - segment[3]) < .001:
                refined[-1][2] += segment[2]
            else:
                refined.append(segment)
            left = right
    rects[:] = refined
    return rects


def derive_lake_collision(scene, level, tiles, strip_index, area='LAKE', material=lake_material, coverage=.8, edge_slack=None, visible=None, fill_mass=False, headroom=False, prune=None, no_add=None):
    """Measure Lake platforms from the painting, using the tile map only to find where platforms are.

    Each exposed run of solid cells is located in the picture: its top is the first painted row
    that is mostly platform material (rope posts and chains are thinner), its left/right edges
    follow the painted material and its underside follows the painted thickness (decks) or the
    original mass (masonry). The picture itself is never changed. With `visible` (a coverage fraction), cells
    that the painting shows as solid material also count as solid, even where the tile map calls them scenery.
    """
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    solid = np.array(tiles['solid'], bool)[grid]
    mat = material(scene)
    if visible is not None or prune is not None:
        # Picture first: a cell the painting shows as solid material is solid in the painted collision, even
        # where the original map treats that decorative tile as scenery (art-first; Original is unchanged).
        cell = mat.reshape(level['h'], 16 * SCALE, level['w'], 16 * SCALE).mean(axis=(1, 3))
        # `prune`: the picture wins in the other direction too. A map-solid cell with (almost) nothing painted in it is
        # dropped, so a pipe the painter drew a cell shorter than the guide does not leave an invisible solid behind.
        if prune is not None: solid = solid & (cell >= prune)
        if visible is not None:
            add = cell >= visible
            if no_add:       # (boxes, allowed material): inside a box only the allowed material may add solid cells
                boxes, allowed = no_add
                allowed_cell = allowed(scene).reshape(level['h'], 16 * SCALE, level['w'], 16 * SCALE).mean(axis=(1, 3))
                for x0, y0, x1, y1 in boxes:
                    rows, cols = slice(int(y0 // 16), int(-(-y1 // 16))), slice(int(x0 // 16), int(-(-x1 // 16)))
                    add[rows, cols] = allowed_cell[rows, cols] >= visible
                add |= allowed_cell >= visible * .65     # the allowed material (grass) counts at a lower coverage, so turf is continuous
            solid = solid | add
    rects = []
    for row in range(level['h']):
        above = np.zeros(level['w'], bool) if row == 0 else solid[row - 1]
        for a, b in runs(solid[row] & ~above):
            x0, x1, y0 = a * 16, b * 16, row * 16
            cols = slice(x0 * SCALE, x1 * SCALE)
            top = None
            for y in range(int((y0 - 10) * SCALE), int((y0 + 10) * SCALE)):
                if y < 0 or y + 8 >= mat.shape[0]: continue
                # Rope chains and posts can cover well over half of a long run; a deck/grass/stone
                # surface is nearly solid across and stays so for a couple of logical pixels.
                if all(mat[y + k, cols].mean() >= coverage for k in range(8)) and mat[max(0, y - 3), cols].mean() < coverage: top = y; break
            top = y0 if top is None else top / SCALE
            if edge_slack is not None and abs(top - y0) > 4: top = y0   # fins, shrubs or glare hid the real edge
            probe = min(mat.shape[0] - 1, int((top + 3) * SCALE))
            centre = (x0 + x1) // 2 * SCALE
            left, right = contiguous_run(mat[probe], min(max(centre, 0), mat.shape[1] - 1),
                                         max(0, (x0 - 12) * SCALE), min(mat.shape[1], (x1 + 12) * SCALE))
            left, right = left / SCALE, (right + 1) / SCALE
            if right - left < 8 or abs(left - x0) > 14 or abs(right - x1) > 14: left, right = x0, x1
            if edge_slack is not None:
                # Rounded rock shoulders are shaded dark; keep the painted footprint within a few px of the tile run.
                left = x0 + min(max(left - x0, 0), edge_slack); right = x1 - min(max(x1 - right, 0), edge_slack)
            # Underside: the cells below this run that are still solid give the original mass.
            depth = row
            while depth + 1 < level['h'] and solid[depth + 1, a:b].any(): depth += 1
            nominal_bottom = (depth + 1) * 16
            measured = nominal_bottom
            band = mat[:, int(left * SCALE):int(right * SCALE)].mean(axis=1)
            for y in range(int((top + 4) * SCALE), int(nominal_bottom * SCALE)):
                if all(band[min(mat.shape[0] - 1, y + k)] < .5 for k in range(8)): measured = y / SCALE; break
            bottom = min(nominal_bottom, max(measured, top + 4))
            rects.append([float(left), float(top), float(right - left), float(bottom - top), 'ground'])
    if headroom: ensure_headroom(rects)
    if fill_mass:
        # Stacked blocks have dark bevels that can end a measured underside early. Every solid cell that sits
        # directly under another solid cell and is not inside a measured rectangle still gets collision, so a
        # mass of blocks is never walkable from the side. Cells under open air (slabs, corridors) are untouched.
        def covered(cx, cy):
            return any(r[0] <= cx < r[0] + r[2] and r[1] <= cy < r[1] + r[3] for r in rects)
        for row in range(1, level['h']):
            run = None
            for col in range(level['w'] + 1):
                gap = col < level['w'] and solid[row, col] and solid[row - 1, col] and not covered(col * 16 + 8, row * 16 + 8)
                if gap and run is None: run = col
                if not gap and run is not None:
                    rects.append([float(run * 16), float(row * 16), float((col - run) * 16), 16., 'ground']); run = None
    if area in ('BASE', 'CASTLE'):
        refine_painted_surface_tops(rects, mat, coverage=.4 if area == 'BASE' else .7)
    doors = []
    # CAVE draws no door at all (its transition tile is plain wall), so there is no opening to measure: the original
    # door records stay in use and no dark brick can be mistaken for a doorway.
    for record in ([] if area == 'CAVE' else original_doors(strip_index, area)):
        door = measure_door(scene, record, rects, lake=True, double=(area in ('BASE', 'SHED', 'CASTLE', 'COMP')),
                            search=DOOR_SEARCH.get((area, strip_index, record['slot']), 2), dark_max=12 if area == 'COMP' else 40)
        if door is None: continue
        # BASE-4 (strip 1, slot 0) sits on its own narrow source ledge above a
        # large room. The generic Lake stoop bridge invents a staircase from that
        # ledge to the lower floor, although no steps are painted there; it becomes
        # an invisible collision mound beside the doorway. Keep the measured door
        # and sill, but only use the source-map platforms for this entrance.
        if area == 'BASE' and strip_index == 1 and record['slot'] == 0:
            door['steps'] = []
        doors.append(door['door']); rects.extend(door['steps'])
    rects = [[round(float(x), 2), round(float(y), 2), round(float(w), 2), round(float(min(h, 160 - y)), 2), kind]
             for x, y, w, h, kind in rects if w > 0 and h > 0 and 0 <= y < 160]
    return {'version': 1, 'solids': rects, 'doors': doors}
