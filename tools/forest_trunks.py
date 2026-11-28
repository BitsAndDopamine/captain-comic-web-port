"""Join the illustrated Forest trunks as one modular tree, not separate waists.

Only the branch collar (34/35), shaft (37/38, 39/40) and roots (41/42) change.
One straight, vertically periodic bark master supplies both shaft tile pairs.
All vertical joins share one exact cross-section; each horizontal split shares
its center-column pixels. Maps, collision and the source painting are untouched.
"""
import numpy as np

SKY = np.array([12, 13, 25, 255], dtype=np.uint8)
TRUNK_PAIRS = ((34, 35), (37, 38), (39, 40), (41, 42))


def trunk_bounds(row):
    rgb = row[:, :3].astype(float)
    brown = (rgb[:, 0] > 35) & (rgb[:, 0] > rgb[:, 1] * 1.08) & (rgb[:, 1] > rgb[:, 2] * 1.08) & (rgb[:, 0] - rgb[:, 2] > 20)
    # Ignore stray colored lines/foliage at the sides of the original cells.
    brown[:20] = False; brown[108:] = False
    xs = np.flatnonzero(brown)
    return (max(0, int(xs.min()) - 2), min(len(row), int(xs.max()) + 3)) if len(xs) else None


def resized_row(row, width):
    x = np.linspace(0, len(row) - 1, width)
    return np.stack([np.interp(x, np.arange(len(row)), row[:, channel]) for channel in range(4)], axis=1).round().clip(0, 255).astype(np.uint8)


def smooth(value):
    return value * value * (3 - 2 * value)


def material_sample(image, width, height):
    ys = np.linspace(0, image.shape[0] - 1, height); xs = np.linspace(0, image.shape[1] - 1, width)
    y0, x0 = ys.astype(int), xs.astype(int)
    y1, x1 = np.minimum(y0 + 1, image.shape[0] - 1), np.minimum(x0 + 1, image.shape[1] - 1)
    wy, wx = (ys - y0)[:, None, None], (xs - x0)[None, :, None]
    return ((image[y0[:, None], x0] * (1 - wx) + image[y0[:, None], x1] * wx) * (1 - wy)
            + (image[y1[:, None], x0] * (1 - wx) + image[y1[:, None], x1] * wx) * wy)


def transition(pair, connector, left, width, at_top, band=16):
    result = pair.copy()
    for distance in range(band):
        y = distance if at_top else len(pair) - 1 - distance
        weight = 1 - smooth(distance / (band - 1))
        bounds = trunk_bounds(pair[y])
        row = pair[y].copy()
        if bounds:
            old_left, old_right = bounds
            new_left = round(old_left * (1 - weight) + left * weight)
            new_width = max(1, round((old_right - old_left) * (1 - weight) + width * weight))
            row[old_left:old_right] = SKY
            row[new_left:new_left + new_width] = resized_row(pair[y, old_left:old_right], new_width)
        result[y] = (row.astype(float) * (1 - weight) + connector.astype(float) * weight).round().astype(np.uint8)
    return result


def repair_trunk_tiles(tiles, bark_material=None):
    if any(n not in tiles for pair in TRUNK_PAIRS for n in pair):
        return dict(tiles)
    pairs = [np.concatenate([tiles[a], tiles[b]], axis=1) for a, b in TRUNK_PAIRS]
    if any(pair.shape != (64, 128, 4) for pair in pairs):
        raise ValueError('Tree trunk artwork must use 64px tiles')
    source = pairs[2]
    bounds = [trunk_bounds(row) for row in source]
    widths = [found[1] - found[0] for found in bounds if found is not None]
    if not widths:
        return dict(tiles)
    width = max(24, min(64, 2 * round(float(np.median(widths)) / 2)))
    left = (128 - width) // 2
    shaft = np.broadcast_to(SKY, source.shape).copy()
    for y, found in enumerate(bounds):
        if found:
            a, b = found
            shaft[y, left:left + width] = resized_row(source[y, a:b], width)
        elif y:
            shaft[y] = shaft[y - 1]
    # Do not reuse the old V-shaped knots: even with matched edge pixels they
    # still read as stacked flares. A longitudinal material has no collars.
    reference = np.median(shaft[:, left:left + width, :3], axis=0).astype(float)
    if bark_material is None:
        texture = np.broadcast_to(reference, (64, width, 3)).copy()
    else:
        # Use one close-up material patch, not a miniature of the entire tall
        # swatch (which would crush dozens of fibers into noisy speckles).
        crop_width = max(width, bark_material.shape[1] // 4)
        crop_height = min(bark_material.shape[0], round(crop_width * 64 / width))
        x0, y0 = (bark_material.shape[1] - crop_width) // 2, (bark_material.shape[0] - crop_height) // 2
        patch = bark_material[y0:y0 + crop_height, x0:x0 + crop_width, :3]
        texture = material_sample(patch.astype(float), width, 64)
        target = reference[2:-2].mean(axis=0)
        texture *= target / np.maximum(texture.mean(axis=(0, 1)), 1)
        texture += target - texture.mean(axis=1, keepdims=True)
        profile = np.clip(reference.mean(axis=1) / max(1, reference.mean()), .35, 1.4)
        texture *= profile[None, :, None]
    edge = np.clip(np.minimum(np.arange(width), width - 1 - np.arange(width)) / 2, 0, 1)[None, :, None]
    texture = texture * edge + SKY[:3] * (1 - edge)
    shaft[:, left:left + width, :3] = texture.round().clip(0, 255).astype(np.uint8)
    for y in range(64):
        offset = .9 * np.sin(2 * np.pi * y / 63)
        shaft[y] = np.stack([np.interp(np.arange(128) - offset, np.arange(128), shaft[y, :, channel])
                             for channel in range(4)], axis=1).round().clip(0, 255).astype(np.uint8)
    # A shared end row and a smooth blend remove the lighting cut as well as
    # the shape reset. The exact same shaft can repeat any number of times.
    connector = ((shaft[0].astype(np.uint16) + shaft[-1].astype(np.uint16)) / 2).round().astype(np.uint8)
    for distance in range(10):
        weight = 1 - smooth(distance / 9)
        for y in (distance, 63 - distance):
            shaft[y] = (shaft[y].astype(float) * (1 - weight) + connector.astype(float) * weight).round().astype(np.uint8)
    crown = transition(pairs[0], connector, left, width, at_top=False)
    roots = transition(pairs[3], connector, left, width, at_top=True)
    repaired = (crown, shaft, shaft, roots)
    result = dict(tiles)
    for (a, b), pair in zip(TRUNK_PAIRS, repaired):
        pair = pair.copy()
        center = ((pair[:, 63].astype(np.uint16) + pair[:, 64].astype(np.uint16)) / 2).round().astype(np.uint8)
        pair[:, 63] = center; pair[:, 64] = center
        result[a], result[b] = pair[:, :64].copy(), pair[:, 64:].copy()
    return result
