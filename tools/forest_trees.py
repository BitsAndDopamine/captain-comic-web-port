"""Connected Forest crowns and roots, packed back into ordinary scenery tiles.

Use the illustrated foliage and repaired shaft as materials, not the DOS masks.
No map-dependent painting or runtime rendering hooks are involved.
"""
import numpy as np
from forest_trunks import SKY, resized_row, smooth, trunk_bounds

TREE_TILES = frozenset(range(24, 37)) | {41, 42}


def periodic_leaves(tile):
    # The painted tile's perimeter contains a dark outline on all four sides.
    # Sample inside it, then overlap the material, not black tile borders.
    texture = np.empty((64, 64, 4), float); texture[:] = [24, 64, 9, 255]
    yy, xx = np.mgrid[:64, :64]
    # Wrap small illustrated clusters, preserving individual leaf detail rather
    # than averaging opposite sides of a whole tile into blurry duplicate leaves.
    for n in range(16):
        cx = (n % 4 * 15.75 + (n // 4 % 2) * 7) % 63
        cy = (n // 4 * 15.75 + (n % 3) * 3) % 63
        dx = (xx - cx + 31.5) % 63 - 31.5
        dy = (yy - cy + 31.5) % 63 - 31.5
        radius = np.sqrt((dx / 14) ** 2 + (dy / 14) ** 2)
        alpha = np.clip((1 - radius) * 5, 0, 1)[:, :, None]
        sx, sy = 21 + n * 13 % 22, 21 + n * 19 % 22
        patch = tile[np.clip((sy + dy).astype(int), 7, 56), np.clip((sx + dx).astype(int), 7, 56)]
        texture = texture * (1 - alpha) + patch * alpha
    texture[:, :, 3] = 255
    return texture.round().clip(0, 255).astype(np.uint8)


def leaf_mask(kind):
    y, x = np.mgrid[:64, :64].astype(float)
    # Small lobes describe the silhouette only, never inset the connected edges.
    fringe = 2 * np.sin(x * np.pi / 16) ** 2
    if kind in (24, 26): return np.ones((64, 64), bool)
    if kind == 25: return y <= 48 + fringe
    if kind in (27, 28):
        side = x if kind == 27 else 63 - x
        inset = 3 * np.sin(y * np.pi / 63) ** 2
        inset[(y == 0) | (y == 63)] = 0
        return side >= inset
    if kind in (31, 32):
        side = x if kind == 31 else 63 - x
        return y >= 63 * (1 - side / 63) ** 1.8
    if kind in (29, 30):
        side = x if kind == 29 else 63 - x
        return y <= 48 * np.sqrt(np.clip(1 - ((side - 63) / 63) ** 2, 0, 1)) + fringe
    raise ValueError(f'Unknown leaf silhouette {kind}')


def composite(canvas, texture, mask):
    alpha = np.clip(mask, 0, 1)[:, :, None]
    canvas[:] = np.rint(canvas * (1 - alpha) + texture * alpha).clip(0, 255).astype(np.uint8)


def match_shaft(canvas, connector, top, band=12):
    """Continue the shaft through the junction, without a narrowed collar."""
    x = (canvas.shape[1] - len(connector)) // 2
    for distance in range(band):
        y = distance if top else len(canvas) - 1 - distance
        weight = 1 - smooth(distance / (band - 1))
        canvas[y, x:x + len(connector)] = np.rint(canvas[y, x:x + len(connector)] * (1 - weight)
                                               + connector * weight).astype(np.uint8)


def repair_tree_tiles(tiles):
    if not all(n in tiles for n in range(24, 43)): return dict(tiles)
    result = dict(tiles)
    leaves = periodic_leaves(tiles[26])
    for n in range(24, 33):
        image = np.broadcast_to(SKY, (64, 64, 4)).copy()
        composite(image, leaves, leaf_mask(n))
        result[n] = image

    pair = np.concatenate([tiles[39], tiles[40]], axis=1)
    mask = np.max(np.abs(pair[:, :, :3].astype(int) - SKY[:3]), axis=2) > 12
    columns = np.flatnonzero(mask.any(axis=0))
    left, right = int(columns[0]), int(columns[-1]) + 1
    shaft = pair[:, left:right]; width = right - left
    crown = np.concatenate([tiles[n] for n in range(33, 37)], axis=1).copy()
    # Keep the cover-style painted branches. Register both sides of each split
    # along their bark center before blending, so a branch cannot end in midair.
    for split in (64, 128, 192):
        rgb = crown[:, :, :3].astype(float)
        brown = (rgb[:, :, 0] > rgb[:, :, 1] * 1.15) & (rgb[:, :, 1] > rgb[:, :, 2] * 1.15)
        centers = []
        for x in (split - 4, split + 3):
            rows = np.flatnonzero(brown[:, x]); centers.append(float(rows.mean()) if len(rows) else 32)
        center = sum(centers) / 2
        source = crown.copy()
        for x in range(split - 12, split + 12):
            side = 0 if x < split else 1
            weight = 1 - smooth(min(abs(x - split + .5) / 12, 1))
            shift = (center - centers[side]) * weight
            for channel in range(4):
                crown[:, x, channel] = np.interp(np.arange(64) - shift, np.arange(64), source[:, x, channel])
    yy, xx = np.mgrid[:64, :256]
    # Outer hanging clusters and a high central arch expose the connected fork.
    bottom = np.interp(xx[0], [0, 32, 64, 96, 128, 160, 192, 224, 255], [48, 55, 50, 32, 10, 32, 50, 55, 48])
    bottom = bottom[None, :] + 3 * np.sin(xx * np.pi / 16) ** 2
    rgb = crown[:, :, :3].astype(float)
    old_leaves = (rgb[:, :, 1] > rgb[:, :, 0] * 1.05) & (rgb[:, :, 1] > rgb[:, :, 2] * 1.2)
    crown[old_leaves] = SKY
    composite(crown, np.tile(leaves, (1, 4, 1)), yy < bottom)
    match_shaft(crown, pair[-1], top=False)
    for i, n in enumerate(range(33, 37)): result[n] = crown[:, i * 64:(i + 1) * 64].copy()

    roots = np.broadcast_to(SKY, (64, 128, 4)).copy()
    old = np.concatenate([tiles[41], tiles[42]], axis=1)
    # Register the whole painted flare, not just its top row. It must grow out
    # from the same center/width as the shaft, not lean into a narrowed collar.
    for y in range(64):
        source_y = 16 + round(y * 47 / 63)
        bounds = trunk_bounds(old[source_y])
        if not bounds: continue
        a, b = bounds
        new_width = round(width + (124 - width) * (min(y / 59, 1) ** 2))
        x = (128 - new_width) // 2
        art = resized_row(old[source_y, a:b], new_width).astype(float)
        wood = resized_row(shaft[y], new_width)
        rgb = art[:, :3]
        brown = (rgb[:, 0] > rgb[:, 1] * 1.08) & (rgb[:, 1] > rgb[:, 2] * 1.08)
        if brown.any():
            # Remove the old root tile's row-wide lighting bands, but preserve
            # painted fibers and root separations within each row.
            art[brown, :3] *= wood[:, :3].mean(axis=0) / np.maximum(rgb[brown].mean(axis=0), 1)
            art[:, :3] = art[:, :3].clip(0, 255)
        blend = 1 - smooth(min(y / 36, 1))
        roots[y, x:x + new_width] = np.rint(art * (1 - blend) + wood * blend).astype(np.uint8)
    # Retain the illustrated grass at the foot.
    green = (old[:, :, 1].astype(int) > old[:, :, 0] * 1.12) & (old[:, :, 1] > old[:, :, 2] * 1.3)
    roots[green] = old[green]
    match_shaft(roots, pair[-1], top=True)
    result[41], result[42] = roots[:, :64].copy(), roots[:, 64:].copy()
    # A split through one illustrated component has identical border samples.
    for a, b in ((33, 34), (34, 35), (35, 36), (41, 42)):
        edge = ((result[a][:, -1].astype(np.uint16) + result[b][:, 0]) / 2).round().astype(np.uint8)
        for distance in range(6):
            weight = 1 - smooth(distance / 5)
            for tile, x in ((result[a], 63 - distance), (result[b], distance)):
                tile[:, x] = np.rint(tile[:, x] * (1 - weight) + edge * weight).astype(np.uint8)
    # Outer crown connectors join the bottom-leaf strips, not a separate dark
    # outline. Preserve the straight trunk connector after side-band repairs.
    for n, side, edge in ((33, 0, result[25][:, -1]), (36, 63, result[25][:, 0])):
        for distance in range(6):
            x = distance if side == 0 else 63 - distance
            weight = 1 - smooth(distance / 5)
            result[n][:, x] = np.rint(result[n][:, x] * (1 - weight) + edge * weight).astype(np.uint8)
    result[34][-1] = pair[-1, :64]; result[35][-1] = pair[-1, 64:]
    result[41][0] = pair[-1, :64]; result[42][0] = pair[-1, 64:]
    result[33][-1] = SKY; result[36][-1] = SKY
    for n in range(33, 37): result[n][0] = leaves[0]
    return result
