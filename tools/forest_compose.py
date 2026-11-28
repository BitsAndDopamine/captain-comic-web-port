"""Deterministic Forest painter: exact original layout, painted materials.

Every pixel class (stone, foliage, wood, ground, ledges...) is read from the
original 2048x160 strip render and its tile ids, then redrawn at 4x with
continuous world-space textures (local-art/remastered/forest_materials/). Shapes
therefore land where the collision map has them, with no tile seams and no
image-model drift. Collision data is never modified.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'web/assets'
MAT = ROOT / 'local-art/remastered/forest_materials'
BARK = ROOT / 'local-art/remastered/forest_cover/trunk_bark_master.png'
S = 4
FOLIAGE_TILES = {16, 17, *range(24, 37)}
GROUND_TILES = {76, 77, 78, 79, 80}
STEP_TILES = {84, 85, 86}
DOOR_TILES = {48, 49}
DECOR_TILES = {50, 52}
STAR_TILES = {61, 62}
ROOF_TILES = {1, 2, 3, 4, 5, 6}
ROCK_TILES = {82, 83}
REQUIRED = ('foliage', 'masonry', 'soil', 'grass', 'limestone', 'roof', 'sky')

EGA = {'black': (0, 0, 0), 'g': (85, 85, 85), 'G': (170, 170, 170), 'W': (255, 255, 255),
       'n': (0, 170, 0), 'N': (85, 255, 85), 'b': (170, 85, 0), 'r': (170, 0, 0),
       'u': (0, 0, 170), 'U': (85, 85, 255), 'p': (255, 85, 85), 'c': (85, 255, 255)}


def materials_available():
    return all((MAT / f'{name}.png').exists() for name in REQUIRED)


def bilinear(img, width, height):
    h, w = img.shape[:2]
    xs = np.clip((np.arange(width) + .5) * w / width - .5, 0, w - 1)
    ys = np.clip((np.arange(height) + .5) * h / height - .5, 0, h - 1)
    x0, y0 = xs.astype(int), ys.astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    wx, wy = (xs - x0)[None, :, None], (ys - y0)[:, None, None]
    a = img.astype(np.float32)
    return ((a[y0[:, None], x0] * (1 - wx) + a[y0[:, None], x1] * wx) * (1 - wy)
            + (a[y1[:, None], x0] * (1 - wx) + a[y1[:, None], x1] * wx) * wy)


def load_texture(name, target_width, crop=None, path=None):
    """Box-average then bilinear scale (PIL resize is unusable in this environment)."""
    image = np.array(Image.open(path or MAT / f'{name}.png').convert('RGB'))
    if crop: image = image[crop[1]:crop[3], crop[0]:crop[2]]
    h, w = image.shape[:2]
    k = max(1, int(w / target_width))
    if k > 1:
        image = image[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k, 3).mean(axis=(1, 3))
    height = max(2, round(image.shape[0] * target_width / image.shape[1]))
    return np.clip(bilinear(image, target_width, height), 0, 255).astype(np.float32)


def reflect_tile(tex, height, width, ox=0, oy=0):
    h, w = tex.shape[:2]
    ys = (np.arange(height) + oy) % (2 * h); ys = np.where(ys >= h, 2 * h - 1 - ys, ys)
    xs = (np.arange(width) + ox) % (2 * w); xs = np.where(xs >= w, 2 * w - 1 - xs, xs)
    return tex[ys][:, xs]


def blur(a, radius):
    image = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255


def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def up(mask, sigma, lo=.35, hi=.65):
    big = np.kron(mask.astype(np.uint8) * 255, np.ones((S, S), np.uint8))
    return smooth(blur(big / 255.0, sigma), lo, hi) if sigma else big / 255.0


def value_noise(height, width, cell, rng):
    grid = rng.random((height // cell + 3, width // cell + 3)).astype(np.float32)
    return bilinear(grid[:, :, None], (width // cell + 3) * cell, (height // cell + 3) * cell)[:height, :width, 0]


def extents(mask):
    """Run lengths to the nearest empty pixel on all four sides (pixels)."""
    def along(m):
        h, w = m.shape; idx = np.arange(w)[None, :]
        last = np.maximum.accumulate(np.where(~m, idx, -1), axis=1)
        nxt = np.minimum.accumulate(np.where(~m, idx, w)[:, ::-1], axis=1)[:, ::-1]
        return (idx - last).astype(np.float32), (nxt - idx).astype(np.float32)
    left, right = along(mask)
    up_, down = (a.T for a in along(mask.T))
    return left, right, up_, down


def dilate(mask, n=1):
    for _ in range(n):
        p = np.pad(mask, 1)
        mask = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return mask


def erode(mask, n=1):
    return ~dilate(~mask, n)


def close(mask, n=1):
    return erode(dilate(mask, n), n)


def enclosed_holes(solid):
    reach = np.zeros(solid.shape, bool); reach[0] = reach[-1] = True; reach[:, 0] = reach[:, -1] = True
    reach &= ~solid
    while True:
        grown = dilate(reach) & ~solid
        if (grown == reach).all(): break
        reach = grown
    return ~solid & ~reach


def render_original(level, tiles, columns):
    rgb = np.zeros((160, 2048, 3), np.uint8)
    for row in range(10):
        for col in range(128):
            t = level[row * 128 + col]
            x, y = t % columns * 16, t // columns * 16
            rgb[row * 16:(row + 1) * 16, col * 16:(col + 1) * 16] = tiles[y:y + 16, x:x + 16, :3]
    return rgb


def classify(rgb, grid):
    """Per-pixel material classes (1x). Exclusive, ordered by painting priority."""
    tid = np.kron(grid, np.ones((16, 16), int)); yin = np.tile(np.arange(16), 10)[:, None] * np.ones((1, 2048), int)
    eq = lambda key: np.all(rgb == EGA[key], axis=2)
    black = eq('black'); filled = ~black
    gray = eq('g') | eq('G') | eq('W'); green = eq('n') | eq('N'); wood_c = eq('b') | eq('r')
    blue = eq('u') | eq('U'); isin = lambda s: np.isin(tid, list(s))
    c = {}
    c['ground'] = isin(GROUND_TILES) & filled
    c['ledge'] = (tid == 81) & (yin <= 8) & filled
    c['step'] = isin(STEP_TILES) & filled
    c['rock'] = isin(ROCK_TILES) & filled
    c['door'] = isin(DOOR_TILES)
    c['decor'] = isin(DECOR_TILES) & filled | ((tid == 51) & (blue | eq('c') | eq('p')))
    c['stars'] = isin(STAR_TILES) & filled
    taken = np.zeros(black.shape, bool)
    for key in ('ground', 'ledge', 'step', 'rock', 'door', 'decor', 'stars'): taken |= c[key]
    c['wood'] = wood_c & ~taken
    c['foliage'] = green & isin(FOLIAGE_TILES) & ~taken
    c['roof'] = blue & isin(ROOF_TILES) & ~taken
    c['stone'] = gray & ~taken
    c['grass'] = green & ~c['foliage'] & ~taken
    # Tile 81's lower half and other leftovers read as backdrop masonry.
    c['stone'] |= (tid == 81) & (yin > 8) & filled
    return c


def paint(canvas, alpha, color):
    a = alpha[:, :, None]
    canvas *= (1 - a); canvas += color * a


def normalise(x):
    lo, hi = np.percentile(x, (4, 96)); return np.clip((x - lo) / max(hi - lo, 1e-3), 0, 1)


def shade_from_mask(mask4, key_light=(7, 9)):
    """Directional rim light derived from the blurred silhouette (upper-left light)."""
    soft = blur(mask4.astype(np.float32), 6)
    dy, dx = key_light
    lit = np.roll(soft, (dy, dx), axis=(0, 1)) - np.roll(soft, (-dy, -dx), axis=(0, 1))
    return np.clip(lit * 1.6, -1, 1)


def ink_edge(depth, width):
    return np.clip(1 - depth / width, 0, 1)


def paint_strip(index, level, tile_img, tile_cols, materials=None, seed=7):
    rng = np.random.default_rng(seed + index)
    rgb = render_original(level, tile_img, tile_cols)
    grid = np.array(level).reshape(10, 128)
    classes = classify(rgb, grid)
    H, W = 160 * S, 2048 * S
    tex = materials or load_materials()
    canvas = np.zeros((H, W, 3), np.float32)

    # ---- sky + stars -------------------------------------------------------
    canvas[:] = reflect_tile(tex['sky'], H, W, 211 * index, 97 * index)
    vignette = np.linspace(.82, 1.12, H, dtype=np.float32)[:, None, None]
    canvas *= vignette
    sparkle = Image.fromarray(np.zeros((H, W, 4), np.uint8)); draw = ImageDraw.Draw(sparkle)
    ys, xs = np.where(classes['stars'])
    if len(xs):
        pieces = np.zeros((160, 2048), bool); pieces[ys, xs] = True
        for tx in sorted({int(x) // 16 for x in xs}):
            for ty in sorted({int(y) // 16 for y in ys[(xs // 16) == tx]}):
                yy, xx = np.where(pieces[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16])
                cx, cy = (tx * 16 + xx.mean() + .5) * S, (ty * 16 + yy.mean() + .5) * S
                draw.line((cx - 9, cy, cx + 9, cy), fill=(120, 170, 220, 150), width=2)
                draw.line((cx, cy - 9, cx, cy + 9), fill=(120, 170, 220, 150), width=2)
                draw.polygon([(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)], fill=(250, 248, 220, 255))
                draw.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=(255, 255, 255, 255))
    for _ in range(90):  # a few tiny extra stars so wide open sky is not empty
        x, y = int(rng.integers(0, W)), int(rng.integers(0, H - 90 * S // 4))
        if not classes['stone'][y // S, x // S] and not classes['foliage'][y // S, x // S]:
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(215, 225, 255, int(rng.integers(120, 230))))
    sp = np.asarray(sparkle, np.float32)
    paint(canvas, sp[:, :, 3] / 255, sp[:, :, :3])

    # ---- backdrop masonry, towers, castle ---------------------------------
    stone_u = close(classes['stone'] | classes['step'] | classes['roof'] | classes['door'], 1)
    holes = enclosed_holes(stone_u)
    holes &= ~classes['door']
    wall = close(classes['stone'], 1) | holes
    wall &= ~classes['ledge']
    wall4 = up(wall, 1.1, .4, .6)
    left, right, upd, down = extents(wall4 > .5)
    depth = np.minimum.reduce([left, right, upd, down])
    masonry = reflect_tile(tex['masonry'], H, W, 331 * index, 173)
    lit = shade_from_mask(wall4 > .5, (5, 6))
    shade = .86 + .28 * lit + .2 * smooth(depth, 0, 14)
    color = masonry * shade[:, :, None]
    color *= (1 - .7 * ink_edge(depth, 3.2))[:, :, None]
    paint(canvas, wall4, color)

    roof = close(classes['roof'], 1)
    roof4 = up(roof, 1.5, .35, .65)
    left, right, upd, down = extents(roof4 > .5)
    t = left / np.maximum(left + right, 1)
    roof_depth = np.minimum.reduce([left, right, upd, down])
    shingles = reflect_tile(tex['roof'], H, W, 57, 41 * index)
    shade = (.62 + .62 * np.cos(np.pi * (t - .34) * .92)).clip(.45, 1.2)
    color = shingles * shade[:, :, None] * (1 - .75 * ink_edge(roof_depth, 3.2))[:, :, None]
    paint(canvas, roof4, color)

    opening = holes | classes['door']
    open4 = up(opening, 1.0, .4, .6)
    frame = dilate(opening, 1) & ~opening & (wall | stone_u)
    frame4 = up(frame, .9, .4, .6)
    limestone = reflect_tile(tex['limestone'], H, W, 19, 11)
    paint(canvas, frame4 * (1 - open4), limestone * .88 * (1 - .55 * ink_edge(
        np.minimum.reduce(extents(frame4 > .5)), 2.4))[:, :, None])
    inner = np.minimum.reduce(extents(open4 > .5))
    dark = np.array([4, 7, 16], np.float32) + (np.array([14, 18, 34], np.float32) * smooth(inner, 0, 30)[:, :, None])
    paint(canvas, open4, dark)

    # ---- wood: trunks, stumps, branches, fences ---------------------------
    wood = close(classes['wood'], 1)
    wood4 = up(wood, 1.7, .38, .62)
    left, right, upd, down = extents(wood4 > .5)
    horizontal_width, vertical_height = left + right, upd + down
    use_h = horizontal_width <= vertical_height
    t = np.where(use_h, left / np.maximum(horizontal_width, 1), upd / np.maximum(vertical_height, 1))
    wood_depth = np.minimum.reduce([left, right, upd, down])
    bark = reflect_tile(tex['bark'], H, W, 91 * index, 53)
    cyl = (.56 + .66 * np.cos(np.pi * (t - .36) * .95)).clip(.42, 1.22)
    color = bark * cyl[:, :, None]
    cap = (~use_h) & (upd < 7 * S) & (vertical_height > 12 * S) & (horizontal_width > 6 * S)
    color[cap] = color[cap] * .75 + np.array([236, 180, 96], np.float32) * .25
    color *= (1 - .75 * ink_edge(wood_depth, 3.0))[:, :, None]
    paint(canvas, wood4, color)

    # ---- foliage: leaf-shaped fringe from the texture itself --------------
    leaf = close(classes['foliage'], 2)
    soft = blur(np.kron(leaf.astype(np.uint8) * 255, np.ones((S, S), np.uint8)) / 255.0, 7)
    foliage = reflect_tile(tex['foliage'], H, W, 73 * index, 211)
    lum = normalise(foliage.mean(axis=2))
    fringe = smooth(soft + .62 * (lum - .5), .43, .57)
    fringe *= (soft > .12)
    left, right, upd, down = extents(fringe > .5)
    vt = upd / np.maximum(upd + down, 1)
    leaf_depth = np.minimum.reduce([left, right, upd, down])
    shade = (1.06 - .28 * vt + .14 * shade_from_mask(fringe > .5, (6, 8)) + .1 * smooth(leaf_depth, 0, 40))
    color = foliage * shade[:, :, None] * (1 - .8 * ink_edge(leaf_depth, 2.6))[:, :, None]
    paint(canvas, fringe, color)

    # ---- ground ------------------------------------------------------------
    ground = close(classes['ground'], 1)
    ground4 = up(ground, 1.0, .4, .6)
    left, right, upd, down = extents(ground4 > .5)
    ground_depth = np.minimum(left, right)
    soil = reflect_tile(tex['soil'], H, W, 149 * index, 29)
    sh = (1.0 - .34 * smooth(upd, 18, 120) + .12 * smooth(ground_depth, 0, 16))
    grass_h = 25 + 8 * value_noise(H, W, 18, rng)
    grass_mask = np.clip((grass_h - upd) / 6, 0, 1) * (ground4 > .5)
    grass = reflect_tile(tex['grass'], H, W, 13 * index, 31)
    ground_color = soil * sh[:, :, None]
    ground_color = ground_color * (1 - grass_mask[:, :, None]) + grass * grass_mask[:, :, None]
    ground_color *= (1 - .7 * ink_edge(np.minimum(ground_depth, upd), 2.8))[:, :, None]
    paint(canvas, ground4, ground_color)

    # ---- limestone ledges and steps (top edge flush with the collision top) --
    slab = classes['ledge'] | classes['step']
    slab4 = up(slab, .9, .4, .6)
    left, right, upd, down = extents(slab4 > .5)
    sd = np.minimum.reduce([left, right, upd, down])
    stone_slab = reflect_tile(tex['limestone'], H, W, 211 + 31 * index, 7)
    shade = (.96 + .08 * smooth(sd, 0, 10) + .14 * shade_from_mask(slab4 > .5, (3, 4)))
    color = stone_slab * shade[:, :, None] * (1 - .6 * ink_edge(sd, 2.8))[:, :, None]
    top_light = ((upd < 3.5) & (slab4 > .5))[:, :, None]
    color = np.where(top_light, color * .35 + 255 * .65, color)
    # soft contact shadow on the wall just below each slab
    shadow = blur(np.roll(slab4, 5 * S // 2, axis=0) * (1 - slab4), 5) * .45
    canvas *= (1 - shadow[:, :, None] * (1 - slab4)[:, :, None])
    paint(canvas, slab4, color)

    # ---- rocks (boulders with moss) ---------------------------------------
    rock = close(classes['rock'], 1)
    rock4 = up(rock, 1.8, .38, .62)
    left, right, upd, down = extents(rock4 > .5)
    rd = np.minimum.reduce([left, right, upd, down])
    rt = np.sqrt(np.clip(rd / np.maximum(rd.max(), 1), 0, 1))
    big = reflect_tile(tex['masonry'], H, W, 20, 90)
    rock_color = big * (.55 + .75 * smooth(rd, 0, 30))[:, :, None] * (1 + .18 * shade_from_mask(rock4 > .5, (7, 8)))[:, :, None]
    moss = up(classes['rock'] & (np.all(rgb == EGA['n'], axis=2) | np.all(rgb == EGA['N'], axis=2)), 2.5, .35, .65)
    rock_color = rock_color * (1 - moss[:, :, None]) + reflect_tile(tex['grass'], H, W, 5, 5) * moss[:, :, None] * .95
    rock_color *= (1 - .75 * ink_edge(rd, 3.0))[:, :, None]
    paint(canvas, rock4, rock_color)

    # ---- grass tufts above the surface and in front of the stoops ----------
    tuft = close(classes['grass'], 1)
    tuft4 = blur(np.kron(tuft.astype(np.uint8) * 255, np.ones((S, S), np.uint8)) / 255.0, 3)
    streak = value_noise(H, W, 5, rng)  # blade-like vertical streaks need per-column variation
    streak = np.repeat(streak[:1, :], H, axis=0) * .6 + streak * .4
    blades = smooth(tuft4 + .55 * (streak - .5), .46, .54) * (tuft4 > .1)
    ground_front = np.clip(1 - ground4, 0, 1)
    left, right, upd, down = extents(blades > .5)
    bd = np.minimum(upd, down)
    blade_color = grass * (.78 + .4 * (1 - upd / np.maximum(upd + down, 1)))[:, :, None] * (1 - .6 * ink_edge(bd, 2.0))[:, :, None]
    paint(canvas, blades * ground_front, blade_color)

    # ---- small decor: tulips, cattails, flowers (kept from the original) ----
    paint_decor(canvas, rgb, classes['decor'])
    return np.clip(canvas, 0, 255).astype(np.uint8), classes


DECOR_PALETTE = {'r': (214, 44, 56), 'p': (255, 150, 160), 'b': (178, 116, 44), 'n': (34, 142, 44),
                 'N': (122, 224, 64), 'u': (66, 112, 224), 'U': (132, 184, 255), 'c': (196, 250, 250),
                 'W': (255, 255, 255), 'G': (190, 190, 190), 'g': (110, 110, 110)}


def paint_decor(canvas, rgb, mask):
    ys, xs = np.where(mask)
    if not len(xs): return
    layer = np.zeros((160, 2048, 3), np.float32)
    for key, color in DECOR_PALETTE.items():
        layer[np.all(rgb == EGA[key], axis=2) & mask] = color
    big = np.kron(layer, np.ones((S, S, 1), np.float32))
    alpha = up(mask, 1.1, .4, .6)
    blurred = np.stack([blur(big[:, :, i] / 255.0, 1.0) * 255 for i in range(3)], axis=2)
    ink = blur(up(dilate(mask, 1), 0, .5, .5), 1.2)
    paint(canvas, np.clip(ink * (1 - alpha), 0, 1) * .85, np.array([20, 18, 24], np.float32))
    paint(canvas, alpha, blurred)


def load_materials():
    tex = {'foliage': load_texture('foliage', 420), 'masonry': load_texture('masonry', 520),
           'soil': load_texture('soil', 520), 'grass': load_texture('grass', 340),
           'limestone': load_texture('limestone', 360, crop=(0, 0, 780, 500)), 'roof': load_texture('roof', 260),
           'sky': load_texture('sky', 1024)}
    tex['bark'] = load_texture('bark', 120, path=BARK) if BARK.exists() else tex['soil']
    return tex


def compose_forest():
    level = json.loads((ASSETS / 'levels/FOREST.json').read_text())
    info = json.loads((ASSETS / 'tiles/FOREST.json').read_text())
    tile_img = np.array(Image.open(ASSETS / 'tiles/FOREST.png').convert('RGBA'))
    tex = load_materials()
    return [paint_strip(i, strip, tile_img, info['cols'], tex)[0] for i, strip in enumerate(level['strips'])]


if __name__ == '__main__':
    out = ROOT / 'local-art/remastered/forest_compose'; out.mkdir(parents=True, exist_ok=True)
    level = json.loads((ASSETS / 'levels/FOREST.json').read_text())
    info = json.loads((ASSETS / 'tiles/FOREST.json').read_text())
    tile_img = np.array(Image.open(ASSETS / 'tiles/FOREST.png').convert('RGBA'))
    tex = load_materials()
    for i, strip in enumerate(level['strips']):
        scene, _ = paint_strip(i, strip, tile_img, info['cols'], tex)
        Image.fromarray(scene).save(out / f'FOREST_{i}.png')
        print('strip', i, scene.shape)
