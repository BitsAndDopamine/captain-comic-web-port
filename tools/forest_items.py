"""Collectible icons and the fireball from the illustrated masters.

One source of truth: the world pickups, inventory icons, the fireball projectile,
the capacity counter and the HUD weapon/shield icons all come from these frames, so
the same shield and the same fireball appear everywhere. Returns None when the
local (git-ignored) masters are not installed so callers keep their fallbacks.
"""
from collections import deque
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'local-art/remastered/forest_cover'
ITEMS_MASTER = ART / 'items_master.png'
FIREBALL_MASTER = ART / 'fireball_master.png'
# ITEMS frame index for each cell of the 5x2 master, row-major.
ITEM_ORDER = (0, 1, 2, 3, 4, 5, 6, 7, 8, 14)
SHIELD_FRAME = 14
GLINT_FRAMES = (3, 4, 5, 6, 7, 8)   # the original alternate bank only twinkles on these


def available():
    return ITEMS_MASTER.exists() and FIREBALL_MASTER.exists()


def area_resize(array, width, height):
    """Box average then bilinear (PIL resize is unusable in the development environment)."""
    h, w = array.shape[:2]
    k = max(1, int(min(h / height, w / width)))
    a = array[:h // k * k, :w // k * k].astype(np.float32)
    if k > 1: a = a.reshape(h // k, k, w // k, k, a.shape[2]).mean(axis=(1, 3))
    h, w = a.shape[:2]
    xs = np.clip((np.arange(width) + .5) * w / width - .5, 0, w - 1)
    ys = np.clip((np.arange(height) + .5) * h / height - .5, 0, h - 1)
    x0, y0 = xs.astype(int), ys.astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    wx, wy = (xs - x0)[None, :, None], (ys - y0)[:, None, None]
    return ((a[y0[:, None], x0] * (1 - wx) + a[y0[:, None], x1] * wx) * (1 - wy)
            + (a[y1[:, None], x0] * (1 - wx) + a[y1[:, None], x1] * wx) * wy)


def resize_rgba(art, width, height):
    a = art[:, :, 3:4].astype(np.float32) / 255
    small = area_resize(np.concatenate([art[:, :, :3] * a, a], axis=2), width, height)
    alpha = small[:, :, 3:4]
    return np.concatenate([small[:, :, :3] / np.maximum(alpha, .001), alpha * 255], axis=2).clip(0, 255).astype(np.uint8)


@lru_cache(maxsize=4)
def _matted(path):
    from forest_illustration import read_rgba, remove_matte
    return remove_matte(read_rgba(Path(path)))


def trim(art):
    ys, xs = np.where(art[:, :, 3] > 16)
    return art[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def clear_enclosed_white(art, keep=None):
    """Make white areas fully enclosed by the item (key bow, lantern bail) transparent."""
    near = (art[:, :, 3] > 200) & (art[:, :, :3].min(axis=2) >= 236)
    height, width = near.shape; seen = np.zeros(near.shape, bool); result = art.copy()
    for y, x in zip(*np.where(near)):
        if seen[y, x]: continue
        queue = deque([(y, x)]); seen[y, x] = True; points = []
        while queue:
            cy, cx = queue.popleft(); points.append((cy, cx))
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < height and 0 <= nx < width and near[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; queue.append((ny, nx))
        points = np.array(points)
        if len(points) < 120: continue
        if keep is None or keep(points, art.shape): result[points[:, 0], points[:, 1], 3] = 0
    return result


def _cut(profile, nominal, span):
    """Emptiest position near a nominal split, so an item overlapping its cell edge stays whole."""
    lo, hi = max(1, nominal - span), min(len(profile) - 1, nominal + span)
    window = profile[lo:hi]
    best = np.flatnonzero(window == window.min())
    return lo + int(best[len(best) // 2])


def _cells():
    art = _matted(str(ITEMS_MASTER)); h, w = art.shape[:2]
    ink = art[:, :, 3] > 16
    row_cut = _cut(ink.sum(axis=1), h // 2, h // 12)
    for row, (y0, y1) in enumerate(((0, row_cut), (row_cut, h))):
        band = ink[y0:y1].sum(axis=0)
        cuts = [0] + [_cut(band, w * k // 5, w // 14) for k in range(1, 5)] + [w]
        for col in range(5):
            yield ITEM_ORDER[row * 5 + col], trim(art[y0:y1, cuts[col]:cuts[col + 1]])


@lru_cache(maxsize=1)
def item_frames():
    """{ITEMS frame index: 64x64 RGBA} for corkscrew, key, boots, lantern, wand, gems, crown, gold, cola, shield."""
    if not ITEMS_MASTER.exists(): return None
    frames = {}
    for index, crop in _cells():
        if index == 1: crop = trim(clear_enclosed_white(crop, lambda p, s: True))
        elif index == 3: crop = trim(clear_enclosed_white(crop, lambda p, s: p[:, 0].mean() < s[0] * .34))
        frame = np.zeros((64, 64, 4), np.uint8)
        if index == 8:  # Cola: match the original 10x16 opaque pickup bounds and foot baseline.
            h = 64
            w = max(1, round(crop.shape[1] * h / crop.shape[0]))
            frame[:h, (64 - w) // 2:(64 - w) // 2 + w] = resize_rgba(crop, w, h)
        else:
            factor = min(54 / crop.shape[1], 56 / crop.shape[0])
            w, h = max(1, round(crop.shape[1] * factor)), max(1, round(crop.shape[0] * factor))
            frame[(64 - h) // 2:(64 - h) // 2 + h, (64 - w) // 2:(64 - w) // 2 + w] = resize_rgba(crop, w, h)
        frames[index] = frame
    return frames


def glint(frame):
    """Alternate-bank twinkle: a small white four-point star on the item's upper right."""
    ys, xs = np.where(frame[:, :, 3] > 200)
    cx, cy = xs.min() + .68 * (xs.max() - xs.min()), ys.min() + .3 * (ys.max() - ys.min())
    yy, xx = np.mgrid[:64, :64]; dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    star = np.clip(1 - np.minimum(dx * 3.2 + dy * .9, dy * 3.2 + dx * .9) / 8, 0, 1) ** 1.2
    star = np.maximum(star, np.clip(1 - np.hypot(dx, dy) / 2.6, 0, 1))
    result = frame.copy().astype(np.float32); inside = (frame[:, :, 3] > 200)[:, :, None]
    mix = (star[:, :, None] * .92) * inside
    result[:, :, :3] = result[:, :, :3] * (1 - mix) + 255 * mix
    return result.clip(0, 255).astype(np.uint8)


def item_frame(index, alternate=False):
    frames = item_frames()
    if frames is None or index not in frames: return None
    return glint(frames[index]) if alternate and index in GLINT_FRAMES else frames[index].copy()


@lru_cache(maxsize=1)
def _fireball_crops():
    art = _matted(str(FIREBALL_MASTER)); h, w = art.shape[:2]
    return [trim(art[:, n * w // 2:(n + 1) * w // 2]) for n in range(2)]


@lru_cache(maxsize=16)
def _fireball(size, n):
    crops = _fireball_crops()
    scale = size / max(crops[0].shape[:2])           # one scale for both flicker frames
    crop = crops[n]
    w, h = max(1, round(crop.shape[1] * scale)), max(1, round(crop.shape[0] * scale))
    frame = np.zeros((size, size, 4), np.uint8)
    frame[(size - h) // 2:(size - h) // 2 + h, (size - w) // 2:(size - w) // 2 + w] = resize_rgba(crop, min(w, size), min(h, size))
    frame.flags.writeable = False
    return frame


def fireball_frame(size, n=0):
    """The fireball as a size x size RGBA (the projectile and capacity counter use 32; the HUD icon 56)."""
    if not FIREBALL_MASTER.exists(): return None
    return _fireball(size, n % 2).copy()


def shield_icon():
    """The shield exactly as the world pickup/inventory draw it, trimmed to its pixels."""
    frame = item_frame(SHIELD_FRAME)
    return None if frame is None else trim(frame)


def over(base, overlay, x, y):
    """Alpha-composite an RGBA overlay onto an RGBA base at (x, y); returns a new array."""
    result = base.astype(np.float32).copy()
    h, w = overlay.shape[:2]
    region = result[y:y + h, x:x + w]
    a = overlay[:, :, 3:4].astype(np.float32) / 255; b = region[:, :, 3:4] / 255
    out_a = a + b * (1 - a)
    region[:, :, :3] = (overlay[:, :, :3] * a + region[:, :, :3] * b * (1 - a)) / np.maximum(out_a, .001)
    region[:, :, 3:4] = out_a * 255
    return result.clip(0, 255).astype(np.uint8)


def item_art(index, height):
    """An item at an arbitrary height (full master detail), for larger uses such as the pause box."""
    if not ITEMS_MASTER.exists(): return None
    for frame_index, crop in _cells():
        if frame_index != index: continue
        if index == 1: crop = trim(clear_enclosed_white(crop, lambda p, s: True))
        elif index == 3: crop = trim(clear_enclosed_white(crop, lambda p, s: p[:, 0].mean() < s[0] * .34))
        width = max(1, round(crop.shape[1] * height / crop.shape[0]))
        return resize_rgba(crop, width, height)
    return None


def enemy_fireball_frames():
    """The three growing frames of the Lake fire-ball enemy: the shared fireball art in a crimson palette.

    The player's shot stays orange/yellow; the enemy uses deep red and coral with the same white-hot core,
    so it is recognisably the same fire but reads as a hazard.
    """
    if not FIREBALL_MASTER.exists(): return None
    crop = _fireball_crops()[0]
    frames = []
    ramp_h = (0., .3, .55, .8, 1.)
    ramp = {0: (110, 150, 245, 255, 255), 1: (10, 24, 95, 235, 255), 2: (30, 40, 100, 120, 255)}
    for size in (34, 46, 60):
        scale = size / max(crop.shape[:2])
        w, h = max(1, round(crop.shape[1] * scale)), max(1, round(crop.shape[0] * scale))
        small = resize_rgba(crop, w, h)
        rgb = small[:, :, :3].astype(np.float32)
        heat = np.clip(rgb[:, :, 1] / 255 * .8 + rgb[:, :, 2] / 255 * .4, 0, 1)
        ink = rgb.max(axis=2) < 75
        recolored = np.stack([np.interp(heat, ramp_h, ramp[c]) for c in range(3)], axis=2)
        recolored[ink] = (45, 6, 16)
        frame = np.zeros((64, 64, 4), np.uint8)
        y0, x0 = (64 - h) // 2, (64 - w) // 2
        frame[y0:y0 + h, x0:x0 + w, :3] = recolored.clip(0, 255)
        frame[y0:y0 + h, x0:x0 + w, 3] = small[:, :, 3]
        frames.append(frame)
    return frames
