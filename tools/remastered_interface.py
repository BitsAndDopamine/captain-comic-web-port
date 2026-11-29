"""Label-free cassette hardware in the original HUD layout, using shared stamps."""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw
from functools import lru_cache

import forest_items
from remastered_comic import _labels, cassette_frame, comic_frame
from video_palette import RGBI_COLORS

ASSETS = Path(__file__).resolve().parents[1] / 'web/assets'
HERO_MASTER = Path(__file__).resolve().parents[1] / 'local-art/remastered/forest_cover/hero_master.png'

S = 4
INK = '#10262a'
DEEP = '#09191e'
GLASS = (14, 28, 31)          # same dark as the cassette-palette stamps use
PLASTIC = (188, 187, 181)     # warm 1980s grey ABS
PLATE = (177, 177, 173)
HOUSING = (146, 147, 148)
BEZEL = (118, 119, 121)
LIGHT = (229, 229, 223)
SHADE = (98, 99, 101)
CREAM = '#e7e7df'
METAL = '#bcbbb5'
TRIM = '#626365'
AMBER = '#efb76e'
TEAL = '#83d8c5'
ORANGE = (226, 112, 44)
RED = (196, 58, 46)
MUSTARD = (232, 176, 52)


def P(rect):
    x0, y0, x1, y1 = rect
    return round(x0 * S), round(y0 * S), max(round(x0 * S), round(x1 * S) - 1), max(round(y0 * S), round(y1 * S) - 1)


def fill(draw, rect, color, radius=0):
    if radius: draw.rounded_rectangle(P(rect), radius=round(radius * S), fill=color)
    else: draw.rectangle(P(rect), fill=color)


def raised(draw, rect, base=PLASTIC, depth=1., radius=0):
    x0, y0, x1, y1 = rect
    fill(draw, rect, SHADE, radius)
    fill(draw, (x0, y0, x1 - depth, y1 - depth), LIGHT, radius)
    fill(draw, (x0 + depth, y0 + depth, x1 - depth, y1 - depth), base, max(0, radius - depth / 2))


def sunk(draw, rect, base=BEZEL, depth=1., radius=0):
    x0, y0, x1, y1 = rect
    fill(draw, rect, LIGHT, radius)
    fill(draw, (x0, y0, x1 - depth, y1 - depth), SHADE, radius)
    fill(draw, (x0 + depth, y0 + depth, x1 - depth, y1 - depth), base, max(0, radius - depth / 2))


def well(draw, rect):
    """Dark glass with a soft inner shadow along its top and left edges."""
    x0, y0, x1, y1 = rect
    fill(draw, rect, GLASS)
    fill(draw, (x0, y0, x1, y0 + .75), (6, 13, 15))
    fill(draw, (x0, y0, x0 + .75, y1), (6, 13, 15))


def screen(draw, rect, bezel=3.):
    x0, y0, x1, y1 = rect
    sunk(draw, (x0 - bezel, y0 - bezel, x1 + bezel, y1 + bezel))
    well(draw, rect)


def disc(draw, cx, cy, r, color, outline=None):
    draw.ellipse(P((cx - r, cy - r, cx + r, cy + r)), fill=color, outline=outline)


def lamp(draw, cx, cy, r, color):
    disc(draw, cx, cy + .25, r + .55, LIGHT)
    disc(draw, cx, cy, r + .5, (48, 50, 53))
    disc(draw, cx, cy, r, color)
    disc(draw, cx - r * .35, cy - r * .35, r * .35, tuple(min(255, c + 80) for c in color))


def screw(draw, cx, cy, angle=35, r=1.5):
    disc(draw, cx + .3, cy + .4, r, SHADE)
    disc(draw, cx, cy, r, (208, 208, 203), (120, 121, 123))
    dx, dy = np.cos(np.radians(angle)) * r * .8, np.sin(np.radians(angle)) * r * .8
    draw.line((round((cx - dx) * S), round((cy - dy) * S), round((cx + dx) * S), round((cy + dy) * S)),
              fill=(88, 89, 91), width=max(1, round(.5 * S)))


def knob(draw, cx, cy, r, angle=-60):
    disc(draw, cx + .6, cy + .8, r, (122, 123, 124))
    disc(draw, cx, cy, r, (58, 59, 62))
    for k in range(24):
        a = np.radians(k * 15)
        draw.line((round((cx + np.cos(a) * r * .8) * S), round((cy + np.sin(a) * r * .8) * S),
                   round((cx + np.cos(a) * r) * S), round((cy + np.sin(a) * r) * S)), fill=(30, 31, 33), width=max(1, S // 2))
    disc(draw, cx, cy, r * .68, (96, 97, 99))
    disc(draw, cx - .1, cy - .15, r * .62, (214, 214, 209))
    disc(draw, cx + r * .12, cy + r * .15, r * .5, (196, 196, 191))
    a = np.radians(angle)
    draw.line((round(cx * S), round(cy * S), round((cx + np.cos(a) * r * .6) * S), round((cy + np.sin(a) * r * .6) * S)),
              fill=ORANGE, width=max(1, round(.9 * S)))


def slits(draw, x0, y0, x1, n, height=1.6, pitch=2.6, vertical=False):
    for k in range(n):
        if vertical:
            x = x0 + k * pitch; fill(draw, (x + .3, y0, x + .3 + height, x1), LIGHT, .5); fill(draw, (x, y0, x + height, x1 - .3), (60, 61, 63), .5)
        else:
            y = y0 + k * pitch; fill(draw, (x0, y + .3, x1, y + .3 + height), LIGHT, .5); fill(draw, (x0, y, x1, y + height), (60, 61, 63), .5)


def stripes(draw, x0, y, x1, height=1.1, gap=.35):
    for k, color in enumerate((ORANGE, RED, MUSTARD)):
        fill(draw, (x0, y + k * (height + gap), x1, y + k * (height + gap) + height), color)


def groove(draw, x0, y0, x1, y1):
    fill(draw, (x0, y0, x1, y1), SHADE)
    fill(draw, (x0 + (0 if x1 - x0 > y1 - y0 else .5), y0 + (.5 if x1 - x0 > y1 - y0 else 0), x1 + (0 if x1 - x0 > y1 - y0 else .5), y1 + (.5 if x1 - x0 > y1 - y0 else 0)), LIGHT)
    fill(draw, (x0, y0, x1, y1), SHADE)


def box(draw, rect, fill_color, outline=None, width=.5):
    draw.rectangle(tuple(round(n * S) for n in rect), fill=fill_color, outline=outline, width=max(1, round(width * S)))


def panel(draw, rect, fill_color=GLASS):
    """Small raised plastic housing around a dark screen (pause/game-over/score)."""
    x0, y0, x1, y1 = rect
    raised(draw, rect, PLASTIC, .9)
    sunk(draw, (x0 + 1.6, y0 + 1.6, x1 - 1.6, y1 - 1.6), BEZEL, .8)
    box(draw, (x0 + 2.6, y0 + 2.6, x1 - 2.6, y1 - 2.6), fill_color)
    fill(draw, (x0 + 2.6, y0 + 2.6, x1 - 2.6, y0 + 3.3), (6, 13, 15))
    fill(draw, (x0 + 2.6, y0 + 2.6, x0 + 3.3, y1 - 2.6), (6, 13, 15))


def hud_icon(top):
    """Weapon (top=54) and shield (top=82) icons: the very same art as the game's fireball and shield."""
    size = 14 * S
    if forest_items.available():
        art = forest_items.fireball_frame(size, 0) if top == 54 else forest_items.shield_icon()
        if art is not None:
            if top == 82:   # shield: untouched pixels of the world/inventory pickup, centred in the icon well
                canvas = np.zeros((size, size, 4), np.uint8)
                h, w = art.shape[:2]; canvas[(size - h) // 2:(size - h) // 2 + h, (size - w) // 2:(size - w) // 2 + w] = art
                art = canvas
            return Image.fromarray(art)
    source = np.array(Image.open(ASSETS / 'sys/SYS003.png').convert('RGBA'))
    tile = source[top + 1:top + 15, 231:245].copy()
    tile[(tile[:, :, :3] == 170).all(axis=2), 3] = 0
    return Image.fromarray(cassette_frame(tile))


def dashboard():
    """Chassis of a grey 1980s plastic dashboard in the unchanged 320x200 HUD layout."""
    image = Image.new('RGB', (320 * S, 200 * S), PLASTIC); d = ImageDraw.Draw(image)
    raised(d, (0, 0, 320, 200), PLASTIC, .8)
    groove(d, 211, 4, 211.5, 196)
    # Playfield monitor housing: window geometry (7,7,196,162) is unchanged.
    # The glass ends right under the window (rows 7..168), so the black lip is 2 px on every side. The
    # world is 160 rows in the 162-row window, so its last 2 rows are the bottom lip; no extra black below.
    raised(d, (1, 1, 210, 173), HOUSING, 1)
    sunk(d, (3, 3, 208, 171), (92, 93, 95), 1.2)
    fill(d, (5, 5, 205, 169), (2, 4, 5))
    # Right instrument plate with the original score/weapon/shield/inventory wells.
    raised(d, (213, 3, 317, 190), PLATE, 1, 1)
    for x, y, a in ((218, 8, 20), (312, 8, 70), (218, 185, 110), (312, 185, 155)):
        screw(d, x, y, a)
    for x, color in ((233, MUSTARD), (242, (96, 204, 112)), (251, RED)):
        lamp(d, x, 11, 1.5, color)
    slits(d, 268, 7.5, 298, 3, 1.1, 1.9)
    screen(d, (230, 22, 298, 41), 3)
    stripes(d, 230, 45.1, 298, 1.0, .3)
    for top in (54, 82):
        sunk(d, (227, top - 3, 301, top + 19), BEZEL, 1)
        # Exactly six 8px meter cells fit the 48px right-hand well; avoid a
        # leftover 1px glass stripe beside the final filled cell.
        well(d, (230, top, 246, top + 16)); well(d, (248, top, 296, top + 16))
    slits(d, 232, 74.2, 296, 2, 1.0, 2.0)
    fill(d, (230, 102, 298, 105.5), (150, 151, 152))
    for k in range(34):
        fill(d, (230.4 + k * 2, 102, 231.2 + k * 2, 105.5), (96, 97, 99))
    screen(d, (230, 110, 298, 178), 3)
    stripes(d, 230, 183.4, 298, 1.0, .3)
    # Life strip, speaker and decorations under the playfield.
    sunk(d, (35.5, 176.5, 170.5, 200), BEZEL, 1); well(d, (37, 178, 169, 198))
    knob(d, 17, 188, 7)
    sunk(d, (177, 179, 210, 197), (150, 151, 152), .8)
    slits(d, 180, 181.5, 207, 6, 1.4, 2.4)
    for x, color in ((226, (96, 204, 112)), (235, MUSTARD), (244, RED)):
        lamp(d, x, 195, 1.4, color)
    stripes(d, 256, 193.2, 310, 1.0, .35)
    array = np.asarray(image).astype(np.float32)
    rng = np.random.default_rng(1988)
    grain = np.kron(rng.normal(0, 1, (400, 640)), np.ones((2, 2))).astype(np.float32)
    shade = (1 + grain * .011) * np.linspace(1.025, .975, 800, dtype=np.float32)[:, None]
    lit = ~(array < 48).all(axis=2)
    array[lit] *= shade[lit][:, None]
    return Image.fromarray(np.clip(array, 0, 255).astype(np.uint8)).convert('RGBA')


def console_hud():
    source = np.array(Image.open(ASSETS / 'sys/SYS003.png').convert('RGBA'))
    # Retain the exact original window/well geometry, without word labels. Credits
    # remain in the unchanged original assets and project documentation.
    source[7:29, 7:203, :3] = 0
    image = dashboard()
    image.paste(Image.fromarray(comic_frame(source[7:169, 7:203])), (7 * S, 7 * S))
    info = json.loads((ASSETS / 'sprites.json').read_text())
    for top in (54, 82):
        image.alpha_composite(hud_icon(top), (231 * S, (top + 1) * S))
    def stamp(name, frame, x, y):
        spec = info[name]
        sheet = Image.fromarray(interface_sheet(name, spec))
        crop = sheet.crop((frame * spec['w'] * S, 0, (frame + 1) * spec['w'] * S, spec['h'] * S))
        image.paste(crop, (x * S, y * S))
    for n in range(8):
        stamp('SCORE_DIGITS', 0, 232 + n * 8, 24)
    for y in (54, 82):
        for n in range(6):
            stamp('ENERGY_CELLS', 2, 248 + n * 8, y)
    for n in range(5):
        stamp('LIFE_ICONS', 0, 48 + n * 24, 180)
    return np.array(image)


def _area_resize(array, width, height):
    """Box-average then bilinear; PIL resize is unusable in the development environment."""
    h, w = array.shape[:2]
    k = max(1, int(min(h / height, w / width)))
    a = array[:h // k * k, :w // k * k].astype(np.float32)
    a = a.reshape(h // k, k, w // k, k, a.shape[2]).mean(axis=(1, 3)) if k > 1 else a
    h, w = a.shape[:2]
    xs = np.clip((np.arange(width) + .5) * w / width - .5, 0, w - 1)
    ys = np.clip((np.arange(height) + .5) * h / height - .5, 0, h - 1)
    x0, y0 = xs.astype(int), ys.astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    wx, wy = (xs - x0)[None, :, None], (ys - y0)[:, None, None]
    return ((a[y0[:, None], x0] * (1 - wx) + a[y0[:, None], x1] * wx) * (1 - wy)
            + (a[y1[:, None], x0] * (1 - wx) + a[y1[:, None], x1] * wx) * wy)


@lru_cache(maxsize=1)
def helmet_icons():
    """Lit/unlit life icons cut from the redesigned spacesuit hero's own helmet.

    Returns (lit, unlit) opaque 64x64 RGBA arrays on the dark glass colour, or None
    when the local hero master is not installed (the original-derived icon stays).
    """
    if not HERO_MASTER.exists(): return None
    from forest_illustration import read_rgba, remove_matte
    art = remove_matte(read_rgba(HERO_MASTER)); h, w = art.shape[:2]
    mask = art[:, :, 3] > 32
    rows = np.where(mask.any(axis=1))[0]; top = rows[0]
    # Helmet shell only: the top ~29% of the standing figure (stops above the neck ring).
    bottom = top + round((rows[-1] - top) * .277)
    head = art[top:bottom].copy()
    columns = np.where((head[:, :, 3] > 32).any(axis=0))[0]
    head = head[:, columns[0]:columns[-1] + 1]
    # Drop shoulder pixels below the helmet shell (outside the neck ring width).
    yy, xx = np.mgrid[:head.shape[0], :head.shape[1]]
    neck_left, neck_right = head.shape[1] * .30, head.shape[1] * .70
    head[(yy > head.shape[0] * .86) & ((xx < neck_left) | (xx > neck_right)), 3] = 0
    ys, xs = np.where(head[:, :, 3] > 32)
    head = head[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    side = 60
    scale = min(side / head.shape[1], side / head.shape[0])
    tw, th = max(1, round(head.shape[1] * scale)), max(1, round(head.shape[0] * scale))
    a = head[:, :, 3:4].astype(np.float32) / 255
    small = _area_resize(np.concatenate([head[:, :, :3] * a, a], axis=2), tw, th)
    alpha = small[:, :, 3:4]
    color = small[:, :, :3] / np.maximum(alpha, .001)
    canvas = np.zeros((64, 64, 3), np.float32); canvas[:] = GLASS
    cover = np.zeros((64, 64, 1), np.float32)
    x0, y0 = (64 - tw) // 2, (64 - th) // 2      # centred both ways in the icon cell, so the black well shows equal bars
    cover[y0:y0 + th, x0:x0 + tw] = alpha
    canvas[y0:y0 + th, x0:x0 + tw] = color * alpha + canvas[y0:y0 + th, x0:x0 + tw] * (1 - alpha)
    lit = np.clip(canvas, 0, 255).astype(np.uint8)
    grey = canvas.mean(axis=2, keepdims=True)
    dim = (grey * .5 + canvas * .12) * .6 + np.array(GLASS, np.float32) * .55
    unlit = np.clip(dim * cover + np.array(GLASS, np.float32) * (1 - cover), 0, 255).astype(np.uint8)
    opaque = np.full((64, 64, 1), 255, np.uint8)
    return np.concatenate([lit, opaque], axis=2), np.concatenate([unlit, opaque], axis=2)


def interface_sheet(name, info, player_sheet=None, player_overscan=0):
    if name not in ('SCORE_DIGITS', 'ENERGY_CELLS', 'LIFE_ICONS', 'FIREBALL_CAPACITY', 'PAUSE', 'GAME_OVER'):
        return None
    w, h, frames = info['w'], info['h'], info['frames']
    if name == 'LIFE_ICONS' and (w, h, frames) == (16, 16, 2) and helmet_icons() is not None:
        return np.concatenate(helmet_icons(), axis=1)
    if name == 'FIREBALL_CAPACITY' and frames == 10 and forest_items.available():
        # Digit from the original frame, fireball identical to the projectile (32x32).
        source = np.array(Image.open(ASSETS / 'sprites' / f'{name}.png').convert('RGBA'))
        sheet = []
        for n in range(frames):
            digit = source[:, n * w:(n + 1) * w].copy(); digit[8:, :, :3] = 0
            sheet.append(forest_items.over(cassette_frame(digit), forest_items.fireball_frame(32, n // 5), 16, 32))
        return np.concatenate(sheet, axis=1)
    if name not in ('PAUSE', 'GAME_OVER'):
        source = np.array(Image.open(ASSETS / 'sprites' / f'{name}.png').convert('RGBA'))
        if name == 'LIFE_ICONS': source[(source[:, :, :3] == 170).all(axis=2), :3] = 0  # sits on dark glass, not a grey tile
        return np.concatenate([cassette_frame(source[:, n * w:(n + 1) * w]) for n in range(frames)], axis=1)
    # The original box in its own EGA colours and proportions, smoothed to 4x. Only the hero and
    # the can are redrawn, inside their original boxes and at their original sizes.
    original = np.array(Image.open(ASSETS / 'sprites' / f'{name}.png').convert('RGB'))
    backdrop = np.array((0, 170, 170)); keep = [(0, 0, 0), (0, 170, 170), (85, 255, 255)]
    for x0, x1 in ((6, 26), (108, 124)):
        region = original[6:43, x0:x1]
        art = ~np.any([(region == c).all(axis=2) for c in keep], axis=0)
        region[art] = backdrop
    indices = _labels(np.concatenate([original, np.full(original.shape[:2] + (1,), 255, np.uint8)], axis=2))
    image = Image.fromarray(np.array(RGBI_COLORS, np.uint8)[indices]).convert('RGBA')
    if player_sheet is not None:      # same 16x32 box as the in-game sprite, at the original spot (8,8)
        width = (16 + 2 * player_overscan) * S
        icon = Image.fromarray(player_sheet[:, :width])
        image.alpha_composite(icon, ((8 - player_overscan) * S, 8 * S))
    else:
        sprite = np.array(Image.open(ASSETS / 'sprites/PLAYER.png').convert('RGBA'))[:, :16]
        image.alpha_composite(Image.fromarray(comic_frame(np.ascontiguousarray(sprite))), (8 * S, 8 * S))
    can = forest_items.item_art(8, 16 * S)       # the original can is 11x16 at (110,23)
    if can is not None:
        image.alpha_composite(Image.fromarray(can), (110 * S + (11 * S - can.shape[1]) // 2, 23 * S))
    return np.array(image)


def legend_screen(sprites, sheets):
    image = Image.new('RGBA', (1280, 800), DEEP); draw = ImageDraw.Draw(image)

    def icon(name, frame, x, y):
        info = sprites[name]
        sheet = Image.fromarray(sheets[name])
        tile = sheet.crop((frame * info['w'] * S, 0, (frame + 1) * info['w'] * S, info['h'] * S))
        image.alpha_composite(tile, (x * S, y * S))

    tools = [(0, 40, 8), (2, 124, 8), (4, 208, 8), (1, 40, 30), (3, 124, 30),
             (8, 208, 30), (5, 40, 52), (6, 124, 52), (7, 208, 52), (14, 124, 74)]
    for frame, x, y in tools:
        icon('ITEMS', frame, x, y)
    box(draw, (8, 98, 312, 98.25), '#476b60')
    enemies = [('BIRD', 'BRAVE BIRD'), ('BIRD2', 'SHY BIRD'), ('BUG', 'BUG-EYES'), ('FB', 'FIRE BALL'),
               ('BALL', 'PEACH BALL'), ('CUBE', 'SPINNER'), ('GLOBE', 'GLOW GLOBE'), ('FROG', 'BLIND TOAD'),
               ('BEE', 'KILLER BEE'), ('STAR1', 'SPARK'), ('STAR2', 'ATOM'), ('STAR3', 'F.W. BROS.'),
               ('SAUCER', 'SAUCER'), ('ROCK', 'SPACE POLLEN')]
    for n, (name, label) in enumerate(enemies):
        x, y = 8 + n % 4 * 78, 112 + n // 4 * 22
        icon(name, 0, x, y)
    return np.array(image)


def score_screen():
    image = Image.new('RGB', (1280, 800), PLASTIC); draw = ImageDraw.Draw(image)
    raised(draw, (0, 0, 320, 200), PLASTIC, .8)
    raised(draw, (3, 3, 317, 197), PLATE, 1, 1)
    screen(draw, (34, 44, 286, 156), 2.6)
    for y in (52, 138, 154):
        box(draw, (36, y, 284, y + .25), '#355850')
    for x in (12, 306):
        slits(draw, x, 47, 169, 3, 1.1, 2.0, vertical=True)
    for x, y, a in ((9, 9, 20), (311, 9, 70), (9, 191, 110), (311, 191, 155)):
        screw(draw, x, y, a)
    stripes(draw, 100, 176, 220, 1.0, .35)
    for x, color in ((60, (96, 204, 112)), (69, MUSTARD), (78, RED)):
        lamp(draw, x, 179, 1.5, color)
    return np.array(image.convert('RGBA'))
