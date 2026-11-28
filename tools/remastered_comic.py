"""Original-derived 1980s comic ink and a separate cassette-hardware palette.

No per-tile/frame randomization: identical source elements share the same cached
rendering, including across sheets and areas. Original RGBI hues and silhouettes
are retained rather than reinterpreted as unrelated scenery or characters.
"""
from functools import lru_cache

import numpy as np
from video_palette import RGBI_COLORS

SCALE = 4
COMIC_COLORS = np.array([
    (12, 13, 25), (35, 51, 169), (30, 153, 63), (27, 166, 183),
    (183, 39, 45), (171, 43, 159), (164, 94, 40), (180, 181, 175),
    (73, 76, 88), (103, 124, 239), (123, 218, 91), (111, 230, 233),
    (249, 104, 88), (244, 119, 218), (250, 224, 88), (255, 248, 222),
], dtype=np.float32)
CASSETTE_COLORS = np.array([
    (14, 28, 31), (33, 66, 78), (67, 112, 88), (49, 127, 133),
    (187, 103, 44), (147, 102, 82), (130, 91, 48), (178, 177, 158),
    (74, 84, 81), (95, 141, 150), (149, 179, 129), (143, 215, 199),
    (242, 175, 90), (211, 153, 111), (244, 213, 139), (239, 233, 207),
], dtype=np.float32)


def scale2x(labels):
    # Edge-preserving contour reconstruction, not a blurred enlargement. Repeat
    # twice for 4x detail; matching tile edges remain on the same pixel grid.
    padded = np.pad(labels, 1, mode='edge')
    b, d = padded[:-2, 1:-1], padded[1:-1, :-2]
    f, h = padded[1:-1, 2:], padded[2:, 1:-1]
    condition = (b != h) & (d != f)
    result = np.empty((labels.shape[0] * 2, labels.shape[1] * 2), dtype=labels.dtype)
    for ys, xs, neighbor, match in [(0, 0, d, d == b), (0, 1, f, b == f),
                                    (1, 0, d, d == h), (1, 1, f, h == f)]:
        result[ys::2, xs::2] = np.where(condition & match, neighbor, labels)
    return result


def _labels(rgba):
    rgb = rgba[:, :, :3].astype(np.float32)
    palette = np.array(RGBI_COLORS, dtype=np.float32)
    indices = np.sum((rgb[:, :, None] - palette[None, None]) ** 2, axis=3).argmin(axis=2).astype(np.uint8)
    indices[rgba[:, :, 3] < 128] = 16  # Opaque black (0) is never transparent.
    return scale2x(scale2x(indices))


@lru_cache(maxsize=2048)
def _render(height, width, pixels, profile):
    source = np.frombuffer(pixels, np.uint8).reshape(height, width, 4)
    labels = _labels(source)
    opaque = labels != 16
    palette = COMIC_COLORS if profile == 'comic' else CASSETTE_COLORS
    colors = palette[np.minimum(labels, 15)].copy()
    light = colors[:, :, 0] * .2126 + colors[:, :, 1] * .7152 + colors[:, :, 2] * .0722
    padded_labels = np.pad(labels, 1, mode='edge')
    padded_light = np.pad(light, 1, mode='edge')
    edges = np.zeros(labels.shape, bool)
    rim = np.zeros(labels.shape, bool)
    for neighbor, other in [(padded_labels[:-2, 1:-1], padded_light[:-2, 1:-1]),
                            (padded_labels[2:, 1:-1], padded_light[2:, 1:-1]),
                            (padded_labels[1:-1, :-2], padded_light[1:-1, :-2]),
                            (padded_labels[1:-1, 2:], padded_light[1:-1, 2:])]:
        family_edge = (labels % 8 != neighbor % 8) if profile == 'comic' else True
        edges |= opaque & (neighbor != 16) & (labels != neighbor) & family_edge & (light + 25 < other)
        rim |= opaque & (neighbor == 16)
    yy, xx = np.mgrid[:height * SCALE, :width * SCALE]
    if profile == 'comic':
        # Clean keylines, flat original-like colors and restrained Ben-Day dots.
        dots = (((xx % 8) - 3.5) ** 2 + ((yy % 8) - 3.5) ** 2 < 1.4) & (light > 50) & (light < 205)
        colors[dots] *= .82
        ink = edges | rim
        colors[ink] = colors[ink] * .28 + COMIC_COLORS[0] * .72
    else:
        # Stable local surface finish, repeated on the same phase for each UI
        # stamp. No frame index, tile ID, area seed or global vignette involved.
        grain = ((((xx % 8) * 3 + (yy % 8) * 5) % 7) - 3) * .28
        colors += grain[:, :, None]
        colors[edges] *= .82
    alpha = (opaque.astype(np.uint8) * 255)[:, :, None]
    colors[~opaque] = 0
    result = np.concatenate([np.clip(colors, 0, 255).astype(np.uint8), alpha], axis=2)
    result.flags.writeable = False
    return result


def comic_frame(rgba):
    return _render(rgba.shape[0], rgba.shape[1], np.ascontiguousarray(rgba).tobytes(), 'comic')


def cassette_frame(rgba):
    return _render(rgba.shape[0], rgba.shape[1], np.ascontiguousarray(rgba).tobytes(), 'cassette')
