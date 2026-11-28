"""Register complete painted obstacles to gameplay surfaces; never paste tile bars.

Only render-time artwork is resampled. Original tiles, maps and physics are not
modified, and material is never generated from the DOS pixel silhouettes.
"""
from collections import deque

import numpy as np

SCALE = 4
WOOD_IDS = (69, 70, 71, 72, 73, 74, 75)


def sample_grid(image, xs, ys):
    xs = np.clip(xs, 0, image.shape[1] - 1); ys = np.clip(ys, 0, image.shape[0] - 1)
    ax, ay = xs.astype(int), ys.astype(int)
    bx, by = np.minimum(ax + 1, image.shape[1] - 1), np.minimum(ay + 1, image.shape[0] - 1)
    wx, wy = (xs - ax)[:, :, None], (ys - ay)[:, :, None]
    return np.rint((image[ay, ax] * (1 - wx) + image[ay, bx] * wx) * (1 - wy)
                   + (image[by, ax] * (1 - wx) + image[by, bx] * wx) * wy).astype(np.uint8)


def wood_components(grid):
    remaining = {(int(r), int(c)) for r, c in zip(*np.where(np.isin(grid, WOOD_IDS)))}
    groups = []
    while remaining:
        first = min(remaining); remaining.remove(first); queue = deque([first]); group = []
        while queue:
            r, c = queue.popleft(); group.append((r, c))
            for neighbor in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if neighbor in remaining: remaining.remove(neighbor); queue.append(neighbor)
        groups.append(sorted(group))
    return groups


def wood_pixels(rgb):
    r, g, b = rgb.astype(float).transpose(2, 0, 1)
    return (r > 55) & (r > g * 1.12) & (r < g * 2.8) & (g > b * 1.3) & (r - b > 35)


def register_wood(scene, level, strip_index):
    """Move/reshape whole painted stumps and branches, including their sky gaps.

    Each vertical wood section has one visible top registered to its actual
    supporting plane. A fork must not project up through the player's boots.
    """
    result = scene.copy(); records = []
    grid = np.array(level['strips'][strip_index]).reshape(level['h'], level['w'])
    for cells in wood_components(grid):
        columns = sorted({c for r, c in cells})
        tops = {c: min(r for r, cc in cells if cc == c) * 16 for c in columns}
        bottoms = {c: (max(r for r, cc in cells if cc == c) + 1) * 16 for c in columns}
        stem = max(columns, key=lambda c: bottoms[c] - tops[c])
        left, right = columns[0] * 16, (columns[-1] + 1) * 16
        x0, x1 = max(0, left - 16), min(level['w'] * 16, right + 16)
        y0, y1 = max(0, min(tops.values()) - 24), min(level['h'] * 16, max(bottoms.values()) + 16)
        rgb = scene[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE, :3]
        brown = wood_pixels(rgb)
        # Locate the painted stem from its tall amber column, not fence posts
        # or flowers near its base. All measurements are in this local image.
        search0, search1 = max(x0, stem * 16 - 12), min(x1, (stem + 1) * 16 + 12)
        top = tops[stem]; end = min(top + 28, 136)
        density = brown[:max(1, (end - y0) * SCALE), (search0 - x0) * SCALE:(search1 - x0) * SCALE].sum(axis=0)
        density = np.convolve(density, np.ones(7) / 7, mode='same')
        center = int(density.argmax()) + (search0 - x0) * SCALE
        row_ids = np.flatnonzero(brown[:, max(0, center - 3):center + 4].any(axis=1))
        if not len(row_ids): continue
        cap = int(row_ids[0]); probe = min(cap + 6 * SCALE, len(brown) - 1)
        xs = np.flatnonzero(brown[max(cap, probe - 3):probe + 4].any(axis=0))
        xs = xs[np.abs(xs - center) < 14 * SCALE]
        if not len(xs): continue
        stem_left, stem_right = x0 + xs.min() / SCALE, x0 + (xs.max() + 1) / SCALE
        target_x = [x0, stem * 16, (stem + 1) * 16, x1]
        source_x = [x0, stem_left, stem_right, x1]
        if columns[0] < stem:
            branch_top = tops[columns[0]]
            rows = brown[max(0, (branch_top - 24 - y0) * SCALE):max(1, (branch_top + 8 - y0) * SCALE)]
            side = rows.copy(); side[:, max(0, int((stem_left - x0 - 2) * SCALE)):] = False
            occupied_rows = np.flatnonzero(side.any(axis=1))
            if len(occupied_rows): side = side[occupied_rows[0]:occupied_rows[0] + 4 * SCALE]
            points = np.flatnonzero(side.any(axis=0))
            if len(points):
                target_x.insert(1, left); source_x.insert(1, x0 + points.min() / SCALE)
        if columns[-1] > stem:
            branch_top = tops[columns[-1]]
            rows = brown[max(0, (branch_top - 24 - y0) * SCALE):max(1, (branch_top + 8 - y0) * SCALE)]
            side = rows.copy(); side[:, :min(side.shape[1], int((stem_right - x0 + 2) * SCALE))] = False
            occupied_rows = np.flatnonzero(side.any(axis=1))
            if len(occupied_rows): side = side[occupied_rows[0]:occupied_rows[0] + 4 * SCALE]
            points = np.flatnonzero(side.any(axis=0))
            if len(points):
                target_x.insert(-1, right); source_x.insert(-1, x0 + (points.max() + 1) / SCALE)
        if np.any(np.diff(source_x) <= 0): continue
        xcoords = np.interp(np.arange(x0 * SCALE, x1 * SCALE) / SCALE, target_x, source_x) * SCALE
        xfield = np.broadcast_to(xcoords, ((y1 - y0) * SCALE, len(xcoords)))
        yfield = np.broadcast_to(np.arange(y0 * SCALE, y1 * SCALE)[:, None], xfield.shape).astype(float).copy()
        domain = np.zeros(brown.shape, bool)
        for c in columns:
            start, end = c * 16 * SCALE - x0 * SCALE, (c + 1) * 16 * SCALE - x0 * SCALE
            first = max(0, int(xcoords[start] - x0 * SCALE + 2 * SCALE))
            last = min(brown.shape[1], int(xcoords[end - 1] - x0 * SCALE - 2 * SCALE))
            hits = np.flatnonzero(brown[:, first:max(first + 1, last)].any(axis=1))
            if not len(hits): continue
            source_top = y0 + hits[0] / SCALE
            target_top, bottom = tops[c], bottoms[c]
            if source_top >= bottom: continue
            margin = 3 * SCALE
            a = max(0, int(xcoords[start] - x0 * SCALE) - margin)
            b = min(brown.shape[1], int(xcoords[end - 1] - x0 * SCALE) + margin + 1)
            t = max(0, round((source_top - y0) * SCALE) - margin)
            domain[t:min(len(domain), (bottom - y0) * SCALE + margin), a:b] = True
            for pixel in range(c * 16 * SCALE, (c + 1) * 16 * SCALE):
                i = pixel - x0 * SCALE
                yfield[:, i] = np.interp(np.arange(y0 * SCALE, y1 * SCALE) / SCALE,
                                         [y0, target_top, bottom, y1], [y0, source_top, bottom, y1]) * SCALE
        # Lift the whole painted wood figure off its sky first. Warping the
        # entire rectangular neighborhood would stretch fences and leave ghost
        # outlines at the former cap/branch positions.
        mask = brown & domain
        for _ in range(3 * SCALE):
            padded = np.pad(mask, 1)
            mask = (padded[1:-1, 1:-1] | padded[:-2, 1:-1] | padded[2:, 1:-1]
                    | padded[1:-1, :-2] | padded[1:-1, 2:]) & domain
        background = result[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE].copy()
        for row in range(len(mask)):
            known = np.flatnonzero(~mask[row]); missing = np.flatnonzero(mask[row])
            if not len(known) or not len(missing): continue
            for channel in range(3):
                background[row, missing, channel] = np.interp(missing, known, background[row, known, channel])
        alpha = sample_grid((mask * 255).astype(np.uint8)[:, :, None],
                            xfield - x0 * SCALE, yfield - y0 * SCALE)[:, :, 0].astype(float) / 255
        for c in columns:
            a, b = (c * 16 - x0) * SCALE, ((c + 1) * 16 - x0) * SCALE
            alpha[:(tops[c] - y0) * SCALE, a:b] = 0
        patch = sample_grid(scene, xfield, yfield)
        background[:, :, :3] = np.rint(background[:, :, :3] * (1 - alpha[:, :, None])
                                       + patch[:, :, :3] * alpha[:, :, None]).astype(np.uint8)
        rgb = background[:, :, :3].astype(float)
        stray = ((rgb[:, :, 0] > rgb[:, :, 1] * 1.02) & (rgb[:, :, 1] > rgb[:, :, 2] * 1.1)
                 & (rgb[:, :, 0] - rgb[:, :, 2] > 5)) | (rgb.max(axis=2) < 34)
        sky = np.median(scene[:max(1, y0 * SCALE), x0 * SCALE:x1 * SCALE, :3], axis=0).astype(np.uint8)
        for pixel in range(max(x0, left - 8) * SCALE, min(x1, right + 8) * SCALE):
            c = min(columns[-1], max(columns[0], pixel // (16 * SCALE)))
            i = pixel - x0 * SCALE; stop = (tops[c] - y0) * SCALE
            bad = stray[:stop, i]
            background[:stop, i, :3][bad] = sky[i]
        result[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE] = background
        records.append({'columns': columns, 'stem': stem, 'sourceStem': [float(stem_left), float(stem_right)],
                        'tops': tops})
    return result, records


def ledge_bounds(scene, x, y, width):
    x0, x1 = max(0, x - 12) * SCALE, min(scene.shape[1] // SCALE, x + width + 12) * SCALE
    y0, y1 = max(0, y - 20) * SCALE, min(scene.shape[0] // SCALE, y + 24) * SCALE
    rgb = scene[y0:y1, x0:x1, :3].astype(float)
    r, g, b = rgb.transpose(2, 0, 1)
    warm = (rgb.mean(axis=2) > 142) & (r - b > 8) & (r >= g) & (r < g * 1.35) & (b > 60)
    a, z = (x + 2) * SCALE - x0, (x + width - 2) * SCALE - x0
    scores = warm[:, a:z].mean(axis=1) - np.abs(np.arange(y0, y1) / SCALE - y - 3) * .006
    row = int(scores.argmax())
    if scores[row] < .48: return None
    line = warm[row].copy()
    # Bridge only ink grooves between blocks, not entire neighboring stones.
    for start, end in zip(np.flatnonzero(np.diff(np.pad((~line).astype(int), 1)) == 1),
                          np.flatnonzero(np.diff(np.pad((~line).astype(int), 1)) == -1)):
        if start and end < len(line) and end - start <= 6: line[start:end] = True
    changes = np.diff(np.pad(line.astype(int), 1))
    runs = [(int(a), int(b)) for a, b in zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1))
            if b - a >= width * SCALE * .55]
    if not runs: return None
    a, b = min(runs, key=lambda run: abs((run[0] + run[1]) / 2 + x0 - (x + width / 2) * SCALE))
    if a < 2 or b > len(line) - 2: return None
    coverage = warm[:, a + 2:b - 2].mean(axis=1) > .48
    top = bottom = row
    while top and coverage[top - 1]: top -= 1
    while bottom + 1 < len(coverage) and coverage[bottom + 1]: bottom += 1
    if not 2 * SCALE <= bottom - top + 1 <= 14 * SCALE: return None
    return ((x0 + a - 2) / SCALE, (y0 + top - 2) / SCALE,
            (x0 + b + 2) / SCALE, (y0 + bottom + 3) / SCALE)


def register_ledges(scene, ledges):
    """Align the original painted stone objects and shadows, with no added bars."""
    result = scene.copy(); records = []; jobs = []
    for x, y, width in ledges:
        bounds = ledge_bounds(scene, x, y, width)
        if bounds is None: continue
        left, top, right, bottom = bounds
        x0, x1 = max(0, x - 12), min(scene.shape[1] // SCALE, x + width + 12)
        y0, y1 = max(0, y - 20), min(scene.shape[0] // SCALE, y + 28)
        height = min(bottom - top, 7.5)
        if y + height >= y1: continue
        xs = np.interp(np.arange(x0 * SCALE, x1 * SCALE) / SCALE,
                       [x0, x, x + width, x1], [x0, left, right, x1]) * SCALE
        ys = np.interp(np.arange(y0 * SCALE, y1 * SCALE) / SCALE,
                       [y0, y, y + height, y1], [y0, top, bottom, y1]) * SCALE
        jobs.append((x0, x1, y0, y1, x, y, width, height, xs, ys))
        records.append({'target': [x, y, width], 'source': list(bounds)})
    if not jobs: return result, records
    # One smooth displacement field for the entire wall, rather than overlapping
    # rectangular replacement patches with visible borders.
    ux, uz = min(j[0] for j in jobs), max(j[1] for j in jobs)
    uy, uv = min(j[2] for j in jobs), max(j[3] for j in jobs)
    shape = ((uv - uy) * SCALE, (uz - ux) * SCALE)
    dx = np.zeros(shape, np.float32); dy = np.zeros(shape, np.float32); weights = np.zeros(shape, np.float32)
    for x0, x1, y0, y1, x, y, width, height, xs, ys in jobs:
        xx, yy = np.arange(x0 * SCALE, x1 * SCALE), np.arange(y0 * SCALE, y1 * SCALE)
        wx = np.clip(np.minimum((xx / SCALE - x0) / max(1, x - x0),
                               (x1 - xx / SCALE) / max(1, x1 - x - width)), 0, 1)
        wy = np.clip(np.minimum((yy / SCALE - y0) / max(1, y - y0),
                               (y1 - yy / SCALE) / max(1, y1 - y - height)), 0, 1)
        wx = wx * wx * (3 - 2 * wx); wy = wy * wy * (3 - 2 * wy)
        weight = wy[:, None] * wx[None, :]
        region = np.s_[(y0 - uy) * SCALE:(y1 - uy) * SCALE, (x0 - ux) * SCALE:(x1 - ux) * SCALE]
        dx[region] += (xs - xx)[None, :] * weight
        dy[region] += (ys - yy)[:, None] * weight
        weights[region] += weight
    denom = np.maximum(weights, 1)
    xx, yy = np.meshgrid(np.arange(ux * SCALE, uz * SCALE), np.arange(uy * SCALE, uv * SCALE))
    result[uy * SCALE:uv * SCALE, ux * SCALE:uz * SCALE] = sample_grid(scene, xx + dx / denom, yy + dy / denom)
    return result, records
