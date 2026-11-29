"""Remastered title, story, ending and legend screens (SYS000..SYS002, SYS004) at 4x.

The painted pieces are local masters (`local-art/remastered/screens/`):
  title_logo.png            painted logo on a flat white matte
  space_backdrop_title.png  text-free starfield/nebula for the title
  space_backdrop_a.png      text-free dark starfield for story and ending
The story/ending lettering is NOT painted by a model: the original glyph pixels are kept exactly in
place, smoothed into clean outlines and finished (bevel, ink outline, glow) here, so the original
wording, line breaks and positions are guaranteed. Missing masters -> functions return None and the
exporter keeps the original-derived screens.

The reveal (`palette.json: reveal`) is reproduced as five graded images per screen: dark grey,
light grey and white lettering, then the colours, exactly like the DOS palette steps.
"""
import functools
import inspect
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'web/assets'
SCREENS = ROOT / 'local-art/remastered/screens'
S = 4
W, H = 320 * S, 200 * S
TITLE_BOX = (47, 37, 272, 153)      # original logo extent (x0, y0, x1, y1) in logical pixels
STEPS = 5


# ------------------------------------------------------------------ helpers

def read_rgba(path):
    return np.array(Image.open(path).convert('RGBA'))


def bilinear(array, width, height):
    h, w = array.shape[:2]
    xs = np.clip((np.arange(width) + .5) * w / width - .5, 0, w - 1)
    ys = np.clip((np.arange(height) + .5) * h / height - .5, 0, h - 1)
    x0, y0 = xs.astype(int), ys.astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    wx, wy = (xs - x0)[None, :, None], (ys - y0)[:, None, None]
    a = array.astype(np.float32)
    return ((a[y0[:, None], x0] * (1 - wx) + a[y0[:, None], x1] * wx) * (1 - wy)
            + (a[y1[:, None], x0] * (1 - wx) + a[y1[:, None], x1] * wx) * wy)


def downscale(array, width, height):
    """Box-average by an integer factor first so large paintings do not alias, then bilinear."""
    a = array.astype(np.float32)
    factor = min(a.shape[0] // height, a.shape[1] // width)
    if factor >= 2:
        h, w = a.shape[0] // factor * factor, a.shape[1] // factor * factor
        a = a[:h, :w].reshape(h // factor, factor, w // factor, factor, -1).mean(axis=(1, 3))
    return bilinear(a, width, height)


def gauss(a, sigma):
    """Gaussian blur of a 2-D float array via FFT (wraps at the edges; callers pad)."""
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    kernel = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * kernel, a.shape)


def smoothstep(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def shift(a, dy, dx):
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def over(base, color, alpha):
    """Composite a colour (3,) or (H,W,3) with alpha (H,W) onto float RGB."""
    return base * (1 - alpha[:, :, None]) + np.asarray(color, np.float32) * alpha[:, :, None]


# ----------------------------------------------------------------- backdrops

@functools.lru_cache(maxsize=None)
def backdrop(name, flip=False):
    path = SCREENS / name
    if not path.exists():
        return None
    image = np.array(Image.open(path).convert('RGB'))
    h, w = image.shape[:2]
    if w * 5 > h * 8:                       # crop to exactly 8:5
        crop = int(h * 8 / 5)
        image = image[:, (w - crop) // 2:(w - crop) // 2 + crop]
    else:
        crop = int(w * 5 / 8)
        image = image[(h - crop) // 2:(h - crop) // 2 + crop]
    image = downscale(image, W, H)
    return image[:, ::-1].copy() if flip else image


# ---------------------------------------------------------------- the logo

def matte_logo(array):
    """Alpha for a logo on white: remove the border background AND enclosed letter counters.

    Enclosed white regions ringed by the red/black outline are counters or gaps between lines and are
    removed; those ringed by the green letter face are specular highlights and stay.
    """
    rgb = array[:, :, :3].astype(np.int32)
    candidate = rgb.min(axis=2) > 239
    h, w = candidate.shape
    label = np.zeros((h, w), np.int32)
    background = np.zeros((h, w), bool)
    count = 0
    for y0, x0 in zip(*np.where(candidate)):
        if label[y0, x0]:
            continue
        count += 1
        queue = deque([(y0, x0)]); label[y0, x0] = count; points = []
        touches = False
        while queue:
            y, x = queue.popleft(); points.append((y, x))
            if y in (0, h - 1) or x in (0, w - 1):
                touches = True
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w and candidate[yy, xx] and not label[yy, xx]:
                    label[yy, xx] = count; queue.append((yy, xx))
        pts = np.array(points)
        if touches:
            background[pts[:, 0], pts[:, 1]] = True
            continue
        if len(pts) < 6:
            continue
        y0c, y1c = max(pts[:, 0].min() - 16, 0), min(pts[:, 0].max() + 17, h)
        x0c, x1c = max(pts[:, 1].min() - 16, 0), min(pts[:, 1].max() + 17, w)
        mask = np.zeros((y1c - y0c, x1c - x0c), bool); mask[pts[:, 0] - y0c, pts[:, 1] - x0c] = True
        near, far = gauss(mask.astype(np.float32), 2.5) > .12, gauss(mask.astype(np.float32), 5.0) > .05
        ring = far & ~near & ~candidate[y0c:y1c, x0c:x1c]      # a band a few pixels out, past the pale edge
        if not ring.any():
            continue
        r, g, b = (rgb[y0c:y1c, x0c:x1c, i][ring] for i in range(3))
        red = ((r > g + 40) | (np.maximum(np.maximum(r, g), b) < 100)).mean()
        if red > .5:                         # ringed by the red/black outline: a counter or a gap
            background[pts[:, 0], pts[:, 1]] = True
    alpha = np.where(background, 0, 255).astype(np.float32)
    # Soft edge: pixels beside the background that are partly white get fractional alpha.
    near = gauss(background.astype(np.float32), 1.0) > .02
    edge = near & ~background
    minimum = rgb.min(axis=2).astype(np.float32)
    soft = edge & (minimum > 110)
    a = (255 - minimum[soft]) / 255
    result = array[:, :, :3].astype(np.float32).copy()
    result[soft] = np.clip((result[soft] - 255 * (1 - a[:, None])) / np.maximum(a[:, None], .001), 0, 255)
    alpha[soft] = np.clip(a * 255, 0, 255)
    result[alpha == 0] = 0
    return np.dstack([result, alpha]).astype(np.uint8)


def cached_matte(path):
    """matte_logo() is a slow flood fill: keep its result next to the master, keyed by content and code."""
    import hashlib
    key = hashlib.sha256(path.read_bytes() + inspect.getsource(matte_logo).encode()).hexdigest()[:16]
    cache = path.with_name(f'.matte_{key}.npy')
    if cache.exists():
        return np.load(cache)
    for stale in path.parent.glob('.matte_*.npy'):
        stale.unlink()
    result = matte_logo(read_rgba(path))
    np.save(cache, result)
    return result


@functools.lru_cache(maxsize=None)
def logo_layer():
    path = SCREENS / 'title_logo.png'
    if not path.exists():
        return None
    rgba = cached_matte(path)
    ys, xs = np.where(rgba[:, :, 3] > 16)
    rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    x0, y0, x1, y1 = (v * S for v in TITLE_BOX)
    scale = min((x1 - x0) / rgba.shape[1], (y1 - y0) / rgba.shape[0])
    w, h = int(round(rgba.shape[1] * scale)), int(round(rgba.shape[0] * scale))
    a = rgba[:, :, 3:4].astype(np.float32) / 255
    scaled = downscale(np.concatenate([rgba[:, :, :3] * a, a * 255], axis=2), w, h)
    alpha = scaled[:, :, 3] / 255
    rgb = scaled[:, :, :3] / np.maximum(alpha[:, :, None], .001)
    canvas_rgb = np.zeros((H, W, 3), np.float32); canvas_a = np.zeros((H, W), np.float32)
    ox, oy = x0 + ((x1 - x0) - w) // 2, y0 + ((y1 - y0) - h) // 2
    canvas_rgb[oy:oy + h, ox:ox + w] = np.clip(rgb, 0, 255)
    canvas_a[oy:oy + h, ox:ox + w] = np.clip(alpha, 0, 1)
    return canvas_rgb, canvas_a


def luminance(rgb):
    return (rgb[:, :, 0] * .3 + rgb[:, :, 1] * .59 + rgb[:, :, 2] * .11) / 255


def grade(rgb, step, red_white=False):
    """The DOS reveal on a painted layer: dark grey, light grey, white, then the real colours."""
    if step >= STEPS - 1:
        return rgb
    lum = luminance(rgb)[:, :, None]
    if step == 0:
        return np.repeat(255 * (.30 + .12 * lum), 3, axis=2)
    if step == 1:
        return np.repeat(255 * (.58 + .14 * lum), 3, axis=2)
    pale = np.repeat(255 * np.clip(lum * 1.5 + .2, 0, 1), 3, axis=2)
    if step == 2:
        return pale
    # step 3: real colours, but the red outline is still white (title only)
    if red_white:
        weight = np.clip((rgb[:, :, 0] - rgb[:, :, 1]) / 255 * 3, 0, 1)[:, :, None]
        return rgb * (1 - weight) + pale * weight
    return rgb


def title_screen(step):
    back = backdrop('space_backdrop_title.png')
    logo = logo_layer()
    if back is None or logo is None:
        return None
    rgb, alpha = logo
    pad = np.pad(alpha, 40)
    shadow = shift(gauss(pad, 7), 10, 8)[40:-40, 40:-40]
    out = over(back, (2, 4, 14), np.clip(shadow * 1.1, 0, .85))
    out = over(out, grade(rgb, step, red_white=True), alpha)
    return np.clip(out, 0, 255).astype(np.uint8)


# ------------------------------------------------------------ the lettering

def text_masks(name):
    """Original glyph pixels: (face, plate) boolean masks at logical resolution."""
    colors = np.array(json.loads((ASSETS / 'palette.json').read_text())['colors'])
    a = np.array(Image.open(ASSETS / 'sys' / f'{name}.png').convert('RGB'))
    face = (a == colors[10]).all(axis=2)
    plate = (a == colors[2]).all(axis=2) | face
    return face, plate


def smooth_mask(mask, sigma=2.7, lo=.36, hi=.64):
    big = np.kron(mask.astype(np.float32), np.ones((S, S), np.float32))
    big = np.pad(big, 40, mode='edge')
    return smoothstep(gauss(big, sigma), lo, hi)[40:-40, 40:-40]


def bevel(alpha, size=5.0, strength=1.0):
    """Light from the upper left: positive on lit edges, negative on shaded ones."""
    pad = np.pad(alpha, 30)
    height = gauss(pad, size)
    lit = (height - shift(height, 3, 3))[30:-30, 30:-30]
    return np.clip(lit * 9 * strength, -1, 1)


STYLES = {
    # (plate top, plate bottom, face top, face bottom, glow)
    0: ((85, 85, 85), (60, 60, 60), (110, 110, 110), (85, 85, 85), 0.0),
    1: ((150, 150, 150), (120, 120, 120), (190, 190, 190), (160, 160, 160), 0.0),
    2: ((165, 165, 165), (130, 130, 130), (255, 255, 255), (225, 225, 225), 0.0),
    3: ((0, 150, 18), (0, 98, 12), (120, 255, 105), (40, 205, 44), 1.0),
}


def lettering(name, step):
    back = backdrop('space_backdrop_a.png', flip=(name == 'SYS002'))
    if back is None:
        return None
    return typeset(back, *text_masks(name), step)


def typeset(back, face_m, plate_m, step, fine=False):
    """Finish original-glyph masks (logical resolution) as bevelled, outlined, glowing lettering over `back`.

    `fine` is for the legend's one-pixel-stroke font: a tighter, slightly bolder smoothing that keeps the counters open.
    """
    face, plate = (smooth_mask(face_m, 1.5, .3, .55), smooth_mask(plate_m, 1.5, .3, .55)) if fine else (smooth_mask(face_m), smooth_mask(plate_m))
    plate = np.maximum(plate, face)
    plate_top, plate_bottom, face_top, face_bottom, glow = STYLES[min(step, 3)]
    # Vertical shading restarts for every text line so each row of letters is lit alike.
    line = np.zeros(H, np.float32)
    ink_rows = np.where(plate_m.any(axis=1))[0]
    groups = np.split(ink_rows, np.where(np.diff(ink_rows) > 1)[0] + 1) if len(ink_rows) else []
    for g in groups:
        y0, y1 = g[0] * S, (g[-1] + 1) * S
        line[y0:y1] = np.linspace(0, 1, y1 - y0)
    t = (line[:, None] * np.ones((1, W), np.float32))[:, :, None]
    out = back.astype(np.float32)
    if glow:
        halo = gauss(np.pad(plate, 60), 9)[60:-60, 60:-60]
        out = out + np.array([10, 90, 26], np.float32) * np.clip(halo * 1.5, 0, 1)[:, :, None] * glow
    ink = np.clip(gauss(np.pad(plate, 20), 1.8)[20:-20, 20:-20] * 2.6, 0, 1) - plate
    out = over(out, (3, 8, 4), np.clip(ink, 0, 1) * .92)
    plate_color = np.array(plate_top)[None, None] * (1 - t) + np.array(plate_bottom)[None, None] * t
    plate_color = plate_color * (1 + .22 * bevel(plate, 4.0)[:, :, None] * (1 if glow else .5))
    out = over(out, np.clip(plate_color, 0, 255), plate)
    face_color = np.array(face_top)[None, None] * (1 - t) + np.array(face_bottom)[None, None] * t
    b = bevel(face, 3.5)[:, :, None]
    face_color = face_color + (255 - face_color) * np.clip(b, 0, 1) * .55 * (1 if glow else .4) \
        - face_color * np.clip(-b, 0, 1) * .35
    out = over(out, np.clip(face_color, 0, 255), face)
    return np.clip(out, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ the legend

# SYS004 icons as the original draws them: (sprite, frame, x, y), found by matching the sprite pixels in
# the original screen (tests/test_remastered_screens.py re-checks every position). GLOBE's frame is the
# dithered, sparkling one, so it matches only ~88 %.
LEGEND_ICONS = [
    ('ITEMS', 0, 40, 8), ('ITEMS', 2, 124, 8), ('ITEMS', 4, 200, 8),
    ('ITEMS', 1, 40, 30), ('ITEMS', 3, 124, 30), ('ITEMS', 8, 200, 30),
    ('ITEMS', 5, 40, 52), ('ITEMS', 6, 124, 52), ('ITEMS', 7, 200, 52), ('ITEMS', 14, 123, 77),
    ('BIRD', 5, 8, 112), ('BIRD2', 5, 92, 112), ('BUG', 1, 168, 112), ('FB', 1, 248, 112),
    ('BALL', 0, 8, 134), ('CUBE', 0, 92, 134), ('GLOBE', 1, 168, 134), ('FROG', 1, 248, 134),
    ('BEE', 4, 8, 156), ('STAR1', 3, 92, 156), ('STAR2', 2, 168, 156), ('STAR3', 1, 248, 156),
    ('SAUCER', 2, 92, 177), ('ROCK', 1, 168, 177),
]


def legend_text_masks():
    """Original label pixels: the light-green glyphs outside every 16x16 icon box."""
    face, _ = text_masks('SYS004')
    face = face.copy()
    for _, _, x, y in LEGEND_ICONS:
        face[y:y + 16, x:x + 16] = False
    return face, face


def legend_screen(icon_tile):
    """RGBA 1280x800 SYS004: painted starfield, the original labels typeset in place, and the HD icons.

    `icon_tile(name, frame)` returns the 64x64 RGBA remastered frame (the art used in play).
    """
    back = backdrop('space_backdrop_a.png', flip=True)
    if back is None:
        return None
    out = typeset(back, *legend_text_masks(), 3, fine=True).astype(np.float32)
    for name, frame, x, y in LEGEND_ICONS:
        tile = icon_tile(name, frame)
        if tile is None:
            return None
        alpha = np.zeros((H, W), np.float32)
        rgb = np.zeros((H, W, 3), np.float32)
        h, w = tile.shape[:2]
        alpha[y * S:y * S + h, x * S:x * S + w] = tile[:, :, 3] / 255
        rgb[y * S:y * S + h, x * S:x * S + w] = tile[:, :, :3]
        shadow = shift(gauss(np.pad(alpha, 30), 3.0), 5, 4)[30:-30, 30:-30]
        out = over(out, (2, 4, 14), np.clip(shadow * .8, 0, .8))
        out = over(out, rgb, alpha)
    return np.dstack([np.clip(out, 0, 255).astype(np.uint8), np.full((H, W), 255, np.uint8)])


def screen(name, step=STEPS - 1):
    """RGBA 1280x800 for SYS000..SYS002 at a reveal step (4 = the final screen), or None."""
    image = title_screen(step) if name == 'SYS000' else lettering(name, step) if name in ('SYS001', 'SYS002') else None
    if image is None:
        return None
    return np.dstack([image, np.full((H, W), 255, np.uint8)])


if __name__ == '__main__':
    out = Path('/tmp/opencode'); out.mkdir(exist_ok=True)
    for n in ('SYS000', 'SYS001', 'SYS002'):
        for s in range(STEPS):
            img = screen(n, s)
            if img is not None:
                Image.fromarray(img[:, :, :3]).save(out / f'{n}_{s}.png')
    print('done')
