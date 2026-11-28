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


def measure_ground(scene):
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
        # One level grass surface per complete painted earth island. Fine
        # blades are decoration; no collision-grid mask is applied to the art.
        coverage = green[128 * SCALE:153 * SCALE, a:b].mean(axis=1)
        smooth = np.convolve(coverage, np.ones(5) / 5, mode='same')
        ys = np.flatnonzero(smooth > .36)
        top = 128 + ys[0] / SCALE if len(ys) else 144
        result.append([a / SCALE, float(top), (b - a) / SCALE, 160 - float(top), 'ground'])
    return result


def original_doors(strip_index, area_name='FOREST'):
    world = json.loads(WORLD.read_text())
    area = next(a for a in world['areas'] if a['area'] == area_name)
    return area['strips'][strip_index]['doors']


def ground_top(rects, x, below=None):
    """Topmost ground surface under x; with `below`, only surfaces at/below the door sill (Lake piers and decks)."""
    tops = [r[1] for r in rects if r[4] == 'ground' and r[0] <= x <= r[0] + r[2] and (below is None or r[1] >= below - 6)]
    return min(tops) if tops else None


def measure_door(scene, record, rects, lake=False):
    """Measure the painted doorway from the picture and build walkable steps to it.

    The painted opening is the dark region on the original 32x32 door record. Its
    floor (the lit sill just below the dark area) becomes the standing surface; any
    drop to the grass is bridged by steps no taller than MAX_RISE so the door can be
    reached on foot from either side, not only by jumping down onto it.
    """
    x0, y0 = int(record['x'] - 8), int(record['y'] - 8)
    region = scene[y0 * SCALE:(y0 + 48) * SCALE, x0 * SCALE:(x0 + 48) * SCALE, :3].astype(int)
    dark = region.max(axis=2) <= 40
    cy, cx = int((record['y'] + 16 - y0) * SCALE), int((record['x'] + 16 - x0) * SCALE)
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
    centre = (left + right) / 2
    ground = ground_top(rects, centre, bottom if lake else None)
    # The lit sill face starts within a few pixels under the opening.
    band = scene[int(bottom * SCALE):int((bottom + 5) * SCALE), int((centre - 4) * SCALE):int((centre + 4) * SCALE), :3].astype(float).mean(axis=(1, 2))
    lit = np.flatnonzero(band > 70)
    sill = bottom + (lit[0] / SCALE if len(lit) else 0)
    steps = []
    if lake and ground is not None:
        # A narrow stoop (the rocket stairs) stands above the deck: add walkable steps down to it.
        block = next((r for r in rects if r[4] == 'ground' and abs(r[1] - ground) < .6 and r[0] <= centre <= r[0] + r[2]), None)
        if block is not None and block[2] <= (right - left) + 24:
            lows = [r[1] for r in rects if r[4] == 'ground' and r[1] >= ground + 4 and r[0] < block[0] + block[2] + 12 and r[0] + r[2] > block[0] - 12]
            if lows:
                floor = min(lows); gap = floor - ground; count = int(np.ceil(gap / MAX_RISE))
                for k in range(1, count):
                    level = ground + k * gap / count; margin = STEP_MARGIN[0] + STEP_MARGIN[1] * k
                    steps.append([left - margin, level, (right - left) + 2 * margin, floor - level, 'stair'])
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
                steps.append([left - margin, level, (right - left) + 2 * margin, ground - level, 'stair'])
    # h spans the whole painted opening (drawn door panel); sill is the walkable floor.
    door = {'slot': record['slot'], 'x': round(float(left), 2), 'y': round(float(top), 2),
            'w': round(float(right - left), 2), 'h': round(float(max(sill, bottom) - top), 2), 'sill': round(float(sill), 2)}
    return {'door': door, 'steps': steps}


def derive_collision(scene, level, tiles, strip_index, area='FOREST'):
    if area == 'LAKE': return derive_lake_collision(scene, level, tiles, strip_index)
    if area == 'SPACE': return derive_lake_collision(scene, level, tiles, strip_index, 'SPACE', space_material, .7, 3)
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    rects = measure_ground(scene) + measure_wood(scene, grid)
    for row in range(10):
        exposed = (grid[row] == 81) & (~np.array(tiles['solid'], bool)[grid[row - 1]] if row else True)
        for a, b in runs(exposed):
            bounds = ledge_bounds(scene, a * 16, row * 16, (b - a) * 16)
            if bounds:
                left, top, right, bottom = bounds
                rects.append([left, top, right - left, bottom - top, 'ledge'])
    # Rounded rocks are measured separately from backdrop stone walls.
    for row in range(10):
        for a, b in runs(np.isin(grid[row], (82, 83))):
            x0, x1 = max(0, a * 16 - 8), min(2048, b * 16 + 8)
            y0, y1 = max(0, row * 16 - 12), min(160, (row + 1) * 16)
            rgb = scene[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE, :3].astype(float)
            rock = (rgb.max(axis=2) - rgb.min(axis=2) < 55) & (rgb.mean(axis=2) > 55)
            yy, xx = np.where(rock)
            if len(xx):
                left, top = x0 + xx.min() / SCALE, y0 + yy.min() / SCALE
                rects.append([float(left), float(top), float((xx.max() - xx.min() + 1) / SCALE), float(y1 - top), 'rock'])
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


def derive_lake_collision(scene, level, tiles, strip_index, area='LAKE', material=lake_material, coverage=.8, edge_slack=None):
    """Measure Lake platforms from the painting, using the tile map only to find where platforms are.

    Each exposed run of solid cells is located in the picture: its top is the first painted row
    that is mostly platform material (rope posts and chains are thinner), its left/right edges
    follow the painted material and its underside follows the painted thickness (decks) or the
    original mass (masonry). The picture itself is never changed.
    """
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    solid = np.array(tiles['solid'], bool)[grid]
    mat = material(scene)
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
    doors = []
    for record in original_doors(strip_index, area):
        door = measure_door(scene, record, rects, lake=True)
        if door is None: continue
        doors.append(door['door']); rects.extend(door['steps'])
    rects = [[round(float(x), 2), round(float(y), 2), round(float(w), 2), round(float(min(h, 160 - y)), 2), kind]
             for x, y, w, h, kind in rects if w > 0 and h > 0 and 0 <= y < 160]
    return {'version': 1, 'solids': rects, 'doors': doors}
