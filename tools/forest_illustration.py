"""First-area illustrated art pass: clean artwork, never old pixel silhouettes.

Local generated masters are optional and Git-ignored. They override only the
player, Forest's shared birds/pickups/effects and Forest terrain. Duplicates are
registered by original source bytes so repeated source assets stay identical.
"""
from pathlib import Path
from collections import deque
import json

import numpy as np
from PIL import Image, ImageDraw
from forest_trunks import repair_trunk_tiles
from forest_trees import repair_tree_tiles
import forest_items
from remastered_comic import comic_frame

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'local-art/remastered/forest_cover'
ASSETS = ROOT / 'web/assets'
SCALE = 4


def write_pose_guide():
    ART.mkdir(parents=True, exist_ok=True)
    sheet = Image.new('RGB', (1280, 512), 'white')
    poses = [
        ([(142, 276), (150, 375), (158, 478)], [(112, 276), (104, 374), (99, 478)],
         [(164, 145), (183, 220), (185, 291)], [(94, 150), (78, 221), (82, 292)]),
        ([(142, 276), (180, 367), (210, 478)], [(112, 276), (76, 367), (43, 478)],
         [(164, 145), (185, 212), (222, 183)], [(94, 150), (61, 214), (57, 282)]),
        ([(142, 276), (129, 370), (143, 478)], [(112, 276), (171, 321), (139, 391)],
         [(164, 145), (185, 213), (189, 286)], [(94, 150), (77, 212), (82, 281)]),
        ([(142, 276), (107, 370), (60, 478)], [(112, 276), (158, 367), (202, 478)],
         [(164, 145), (185, 217), (192, 288)], [(94, 150), (75, 207), (116, 183)]),
        ([(142, 276), (165, 371), (176, 478)], [(112, 276), (186, 304), (157, 368)],
         [(164, 145), (189, 85), (182, 30)], [(94, 150), (65, 215), (96, 253)]),
    ]
    for n, (near_leg, far_leg, near_arm, far_arm) in enumerate(poses):
        frame = Image.new('RGB', (256, 512), 'white'); d = ImageDraw.Draw(frame)
        for leg in (far_leg, near_leg):
            d.line(leg, fill='#1852ad', width=40, joint='curve')
            x, y = leg[-1]; d.rounded_rectangle((x - 21, y - 47, x + 30, y + 14), radius=10, fill='#bd2539', outline='#17213b', width=3)
        for arm in (far_arm, near_arm):
            d.line(arm, fill='#c51e37', width=39, joint='curve')
            x, y = arm[-1]; d.ellipse((x - 21, y - 20, x + 21, y + 29), fill='#efca45', outline='#17213b', width=3)
        d.polygon([(89, 125), (163, 125), (170, 204), (155, 274), (104, 274), (84, 202)], fill='#1d62be', outline='#17213b')
        d.ellipse((88, 27, 170, 115), fill='#367ecb', outline='#17213b', width=4)
        d.rounded_rectangle((121, 61, 170, 99), radius=10, fill='#24383f', outline='#101a28', width=3)
        d.line((127, 66, 154, 92, 164, 71), fill='#d9eee1', width=5)
        d.polygon([(141, 151), (126, 180), (140, 178), (126, 202), (150, 168), (138, 170)], fill='#efd044')
        sheet.paste(frame, (n * 256, 0))
    sheet.save(ART / 'hero_pose_guide.png')


def read_rgba(path):
    with Image.open(path) as image:
        return np.array(image.convert('RGBA'))


def resize_rgba(array, width, height, resample):
    a = array[:, :, 3:4].astype(np.float32) / 255
    data = resample(np.concatenate([array[:, :, :3] * a, a], axis=2), width, height)
    return np.concatenate([data[:, :, :3] / np.maximum(data[:, :, 3:4], .001), data[:, :, 3:4] * 255], axis=2).clip(0, 255).astype(np.uint8)


def remove_matte(array):
    result = array.copy(); alpha = result[:, :, 3]
    white_matte = np.mean(alpha < 250) < .01
    candidate = (result[:, :, :3].min(axis=2) > 239) | (alpha < 4)
    height, width = candidate.shape; background = np.zeros(candidate.shape, bool); queue = deque()
    for x in range(width):
        for y in (0, height - 1):
            if candidate[y, x] and not background[y, x]: background[y, x] = True; queue.append((y, x))
    for y in range(height):
        for x in (0, width - 1):
            if candidate[y, x] and not background[y, x]: background[y, x] = True; queue.append((y, x))
    while queue:
        y, x = queue.popleft()
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= yy < height and 0 <= xx < width and candidate[yy, xx] and not background[yy, xx]:
                background[yy, xx] = True; queue.append((yy, xx))
    result[background, 3] = 0
    if white_matte:
        padded = np.pad(background, 1, constant_values=True)
        edge = (~background) & (padded[:-2, 1:-1] | padded[2:, 1:-1] | padded[1:-1, :-2] | padded[1:-1, 2:])
        minimum = result[:, :, :3].min(axis=2)
        soft = edge & (minimum > 100)
        a = ((255 - minimum[soft].astype(float)) / 255)[:, None]
        result[soft, :3] = np.clip((result[soft, :3] - 255 * (1 - a)) / np.maximum(a, .001), 0, 255)
        result[soft, 3] = np.clip(a[:, 0] * 255, 0, 255)
    result[result[:, :, 3] == 0, :3] = 0
    return result


def connected_figures(array, count):
    """Extract whole figures before cutting a grid, so a wide stride isn't cut."""
    mask = array[:, :, 3] > 32; seen = np.zeros(mask.shape, bool); components = []
    for y, x in zip(*np.where(mask)):
        if seen[y, x]: continue
        queue = deque([(y, x)]); seen[y, x] = True; points = []
        while queue:
            yy, xx = queue.popleft(); points.append((yy, xx))
            for ny, nx in ((yy - 1, xx), (yy + 1, xx), (yy, xx - 1), (yy, xx + 1)):
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; queue.append((ny, nx))
        if len(points) > 100:
            data = np.array(points); components.append((len(points), data))
    selected = sorted(components, key=lambda c: c[0], reverse=True)[:count]
    if len(selected) != count: raise ValueError(f'Expected {count} separate illustrated figures, found {len(selected)}')
    selected.sort(key=lambda c: c[1][:, 1].mean())
    figures = []
    for _, points in selected:
        y0, x0 = points.min(axis=0); y1, x1 = points.max(axis=0) + 1
        crop = array[y0:y1, x0:x1].copy(); component = np.zeros(crop.shape[:2], bool)
        component[points[:, 0] - y0, points[:, 1] - x0] = True
        crop[~component] = 0
        figures.append(crop)
    return figures


def trim(array):
    yy, xx = np.where(array[:, :, 3] > 16)
    if not len(xx):
        return array[:1, :1]
    return array[yy.min():yy.max() + 1, xx.min():xx.max() + 1]


def clear_key_hole(array):
    candidate = (array[:, :, :3].min(axis=2) > 244) & (array[:, :, 3] > 32)
    seen = np.zeros(candidate.shape, bool); groups = []
    for y, x in zip(*np.where(candidate)):
        if seen[y, x]: continue
        seen[y, x] = True; queue = deque([(y, x)]); points = []
        while queue:
            yy, xx = queue.popleft(); points.append((yy, xx))
            for ny, nx in ((yy - 1, xx), (yy + 1, xx), (yy, xx - 1), (yy, xx + 1)):
                if 0 <= ny < candidate.shape[0] and 0 <= nx < candidate.shape[1] and candidate[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; queue.append((ny, nx))
        groups.append(points)
    if groups:
        points = max(groups, key=len)
        if len(points) > 64:
            yy, xx = np.array(points).T; array[yy, xx] = 0
    return array


def sprite_key(array):
    return array.shape[:2], array.tobytes()


def capacity_icon(source, bank):
    """Original digit (rows 0-7) over the shared illustrated fireball (8x8 at 4,8)."""
    digit = source.copy(); digit[8:] = 0
    art = comic_frame(np.ascontiguousarray(digit))
    return forest_items.over(np.array(art), forest_items.fireball_frame(32, bank), 16, 32)


def centred_cells(atlas, count):
    """Split a sheet into `count` frames at its widest empty column gaps; centre each frame's bounding box in a common window."""
    occupied = (atlas[:, :, 3] > 16).any(axis=0); columns = np.flatnonzero(occupied)
    first, last = columns.min(), columns.max()
    gaps = []                                              # (length, start) of empty runs between the first and last content column
    start = None
    for x in range(first, last + 1):
        if not occupied[x] and start is None: start = x
        if occupied[x] and start is not None: gaps.append((x - start, start)); start = None
    cuts = sorted(start for _, start in sorted(gaps, reverse=True)[:count - 1])
    if len(cuts) != count - 1: raise ValueError(f'expected {count} frames separated by empty gaps')
    edges = [first] + [c for c in cuts] + [last + 1]
    parts = []
    for n in range(count):
        part = atlas[:, edges[n]:edges[n + 1]]
        ys, xs = np.nonzero(part[:, :, 3] > 16)
        parts.append((part, (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2, xs.max() - xs.min() + 1, ys.max() - ys.min() + 1))
    window_w = int(max(p[3] for p in parts)) + 8; window_h = int(max(p[4] for p in parts)) + 8
    cells = []
    for part, cx, cy, _, _ in parts:
        cell = np.zeros((window_h, window_w, 4), np.uint8)
        x0 = int(round(window_w / 2 - cx)); y0 = int(round(window_h / 2 - cy))
        sx0, sy0 = max(0, -x0), max(0, -y0)
        w = min(part.shape[1] - sx0, window_w - max(0, x0)); h = min(part.shape[0] - sy0, window_h - max(0, y0))
        cell[max(0, y0):max(0, y0) + h, max(0, x0):max(0, x0) + w] = part[sy0:sy0 + h, sx0:sx0 + w]
        cells.append(cell)
    return cells


class ForestIllustration:
    def __init__(self, sprites, resample):
        self.sprites = sprites; self.resample = resample; self.overrides = {}; self.terrain = {}; self.available = []

    def register(self, name, frame, image):
        info = self.sprites[name]
        source = read_rgba(ROOT / 'web' / info['sheet'])[:, frame * info['w']:(frame + 1) * info['w']]
        if not source[:, :, 3].any(): image = np.zeros_like(image)
        self.overrides.setdefault(sprite_key(source), image)

    def frame(self, source):
        return self.overrides.get(sprite_key(source))

    def load(self):
        self.load_player()
        self.load_birds()
        self.load_lake_enemies()
        self.load_space_enemies()
        self.load_base_enemies()
        self.load_cave_enemies()
        self.load_shed_enemies()
        self.load_castle_enemies()
        self.load_comp_enemies()
        self.load_items()
        self.load_terrain()
        return self

    def load_player(self):
        path = ART / 'hero_actions.png'
        if not path.exists(): return
        atlas = remove_matte(resize_rgba(read_rgba(path), 1280, 512, self.resample))
        figures = connected_figures(atlas, 5)
        factor = min(92 / max(f.shape[1] for f in figures), 124 / max(f.shape[0] for f in figures))
        frames = []
        for n, figure in enumerate(figures):
            # One uniform scale across all poses; four logical pixels of source
            # overscan on each side permit natural strides. The runtime uniformly
            # scales PLAYER to 90%, retaining the proportions and foot baseline.
            width, height = max(1, round(figure.shape[1] * factor)), max(1, round(figure.shape[0] * factor))
            art = np.zeros((128, 96, 4), np.uint8)
            art[128 - height:128, (96 - width) // 2:(96 - width) // 2 + width] = resize_rgba(figure, width, height, self.resample)
            frames.append(art); self.register('PLAYER', n, art); self.register('PLAYER', n + 5, art[:, ::-1].copy())
        self.player = frames[0]; self.available.append('player')
        self.effects()

    def load_birds(self):
        path = ART / 'bird_actions.png'
        if not path.exists(): return
        atlas = resize_rgba(read_rgba(path), 768, 256, self.resample)
        for n in range(3):
            frame = resize_rgba(remove_matte(atlas[:, n * 256:(n + 1) * 256]), 64, 64, self.resample)
            blue = frame.copy(); rgb = frame[:, :, :3].astype(float); low = np.minimum(rgb[:, :, 1], rgb[:, :, 2])
            red = (rgb[:, :, 0] > rgb[:, :, 1] * 1.1) & (rgb[:, :, 0] > rgb[:, :, 2] * 1.1) & (np.abs(rgb[:, :, 1] - rgb[:, :, 2]) < (rgb[:, :, 0] - low) * .35) & (frame[:, :, 3] > 0)
            blue[red, 0] = low[red]; blue[red, 1] = low[red] + (rgb[red, 0] - low[red]) * .4; blue[red, 2] = rgb[red, 0]
            # Preserve the original sprite identities: BIRD is blue and
            # BIRD2 is red, even though the shared illustrated master is red.
            for name, image in [('BIRD', blue), ('BIRD2', frame)]:
                # Enemy bank 0 faces left; the +3 bank faces right. Player
                # frames use the opposite order, so do not share that layout.
                self.register(name, n, image[:, ::-1].copy()); self.register(name, n + 3, image)
        self.available.append('birds')

    def load_lake_enemies(self):
        """Fire ball (the shared fireball in crimson) and bug-eyes (own illustration), 64x64 per frame."""
        fire = forest_items.enemy_fireball_frames()
        if fire is not None:
            for n, frame in enumerate(fire): self.register('FB', n, frame)
            self.available.append('fire_ball')
        if self.load_cells('BUG', 'bug_actions.png', 3): self.available.append('bug_eyes')

    def load_space_enemies(self):
        """Tumbling rock and red saucer (own illustrations, four frames each), 64x64 per frame."""
        if self.load_cells('ROCK', 'rock_actions.png', 4): self.available.append('rock')
        if self.load_cells('SAUCER', 'saucer_actions.png', 4): self.available.append('saucer')

    def load_base_enemies(self):
        """Glow globe (own illustration, four frames), 64x64 per frame; the bug-eyes art comes from Lake."""
        if self.load_cells('GLOBE', 'globe_actions.png', 4): self.available.append('globe')

    def load_cave_enemies(self):
        """Frog (one bank) and wasp-bee (drawn facing left, bank +3 is the exact mirror), 64x64 per frame.

        The bee art is shared by every area that uses BEE (Cave, Shed, Castle)."""
        if self.load_cells('FROG', 'frog_actions.png', 3): self.available.append('frog')
        if self.load_cells('BEE', 'bee_actions.png', 3, mirror_bank=True): self.available.append('bee')

    def load_shed_enemies(self):
        """Striped toy ball (own illustration, four frames), 64x64 per frame; shared by Shed and Castle."""
        if self.load_cells('BALL', 'ball_actions.png', 4): self.available.append('ball')

    def load_comp_enemies(self):
        """Three computer-world sparks (own illustrations): pulsing spark, orbiting quantum bit, sparkle lattice."""
        if self.load_cells('STAR1', 'star1_actions.png', 4, recentre=True): self.available.append('star1')
        if self.load_cells('STAR2', 'star2_actions.png', 4, recentre=True): self.available.append('star2')
        if self.load_cells('STAR3', 'star3_actions.png', 3, recentre=True): self.available.append('star3')

    def load_castle_enemies(self):
        """Tumbling gem-cube (own illustration, four frames: diamond, square, diamond, square), 64x64 per frame."""
        if self.load_cells('CUBE', 'cube_actions.png', 4): self.available.append('cube')

    def load_cells(self, name, filename, count, mirror_bank=False, recentre=False):
        """Equal-width cells on a white/keyed sheet, one shared crop box so the body stays in place.

        `recentre` is for symmetric, spinning or pulsing objects whose frames the painter did not space evenly: the
        frames are split at the widest empty gaps and each is centred on its own bounding box."""
        path = ART / filename
        if not path.exists(): return False
        atlas = remove_matte(read_rgba(path)); height, width = atlas.shape[:2]
        third = width // count
        cells = [atlas[:, n * third:(n + 1) * third] for n in range(count)]
        if recentre: cells = centred_cells(atlas, count)
        ys, xs = np.where(np.any([c[:, :, 3] > 16 for c in cells], axis=0))
        box = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
        factor = min(60 / (box[3] - box[2]), 60 / (box[1] - box[0]))
        w, h = max(1, round((box[3] - box[2]) * factor)), max(1, round((box[1] - box[0]) * factor))
        for n, cell in enumerate(cells):
            frame = np.zeros((64, 64, 4), np.uint8)
            frame[(64 - h) // 2:(64 - h) // 2 + h, (64 - w) // 2:(64 - w) // 2 + w] = forest_items.resize_rgba(cell[box[0]:box[1], box[2]:box[3]], w, h)
            self.register(name, n, frame)
            if mirror_bank: self.register(name, n + count, frame[:, ::-1].copy())
        return True

    def load_items(self):
        if forest_items.available():
            self.load_illustrated_items(); return
        path = ART / 'pickups.png'
        if not path.exists(): return
        atlas = resize_rgba(read_rgba(path), 768, 256, self.resample)
        for col, index in enumerate((8, 1, 14)):
            item = remove_matte(atlas[:, col * 256:(col + 1) * 256])
            crop = trim(clear_key_hole(item) if index == 1 else item)
            factor = min(54 / crop.shape[1], 56 / crop.shape[0]); width, height = max(1, round(crop.shape[1] * factor)), max(1, round(crop.shape[0] * factor))
            frame = np.zeros((64, 64, 4), np.uint8)
            frame[(64 - height) // 2:(64 - height) // 2 + height, (64 - width) // 2:(64 - width) // 2 + width] = resize_rgba(crop, width, height, self.resample)
            self.register('ITEMS', index, frame); self.register('ITEMS', index + 16, frame.copy())
        self.available.append('pickups')

    def load_illustrated_items(self):
        """All ten collectibles, plus the capacity icons (digit + the shared fireball)."""
        for index in forest_items.ITEM_ORDER:
            self.register('ITEMS', index, forest_items.item_frame(index))
            self.register('ITEMS', index + 16, forest_items.item_frame(index, alternate=True))
        original = read_rgba(ROOT / 'web/assets/sprites/ITEMS.png')
        for digit in range(5):
            for bank in range(2):
                source = original[:, (9 + digit + 16 * bank) * 16:(10 + digit + 16 * bank) * 16].copy()
                self.register('ITEMS', 9 + digit + 16 * bank, capacity_icon(source, bank))
        self.available.append('pickups')

    def effects(self):
        yy, xx = np.mgrid[:128, :96]
        for n in range(12):
            progress = (n + 1) / 12
            frame = self.player.copy()
            frame[:, :, :3] = np.clip(frame[:, :, :3] * .45 + np.array([105, 193, 232]) * .55, 0, 255)
            scan = ((yy + n * 3) % 9 < 5) & (yy >= 128 * (1 - progress))
            frame[:, :, 3] = (frame[:, :, 3] * scan * (.45 + .55 * progress)).astype(np.uint8)
            image = Image.fromarray(frame); draw = ImageDraw.Draw(image)
            row = max(4, min(122, round(126 * (1 - progress))))
            draw.ellipse((17, row - 3, 79, row + 3), outline=(123, 220, 255, 230), width=2)
            draw.line((23, row, 73, row), fill=(240, 253, 255, 240), width=1)
            self.register('TELEPORT', n, np.array(image))
        for n in range(3):
            frame = self.player.copy()
            frame[:, :, :3] = np.clip(frame[:, :, :3] * .3 + np.array([90, 192, 243]) * .7, 0, 255)
            frame[:, :, 3] = (frame[:, :, 3] * (.45 + .2 * n) * (((yy + n * 2) % 8) < 5)).astype(np.uint8)
            self.register('WAND_SHIFT', n, frame)

        def burst(width, height, phase, total, palette='orange'):
            image = Image.new('RGBA', (width, height)); draw = ImageDraw.Draw(image)
            cx, cy = width / 2, height / 2
            radius = min(width / 2 - 2, 8 + phase * (width / 2 - 9) / max(1, total - 1))
            points = []
            for k in range(20):
                angle = k * np.pi / 10 + .15
                r = radius if k % 2 == 0 else radius * .48
                points.append((cx + np.cos(angle) * r, cy + np.sin(angle) * r * min(1.7, height / width)))
            opacity = round(255 * (1 - .42 * phase / max(1, total - 1)))
            if palette == 'red':
                outer, outline, middle, core = (170, 0, 0, opacity), (92, 0, 0, opacity), (255, 85, 85, opacity), (255, 255, 255, opacity)
            else:
                outer, outline, middle, core = (236, 92, 20, opacity), (83, 30, 24, opacity), (255, 199, 65, opacity), (255, 249, 209, opacity)
            draw.polygon(points, fill=outer, outline=outline)
            r = radius * .58
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=middle)
            r *= .55
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=core)
            return np.array(image)

        for n in range(8): self.register('PLAYER_DEATH', n, burst(96, 128, n, 8))
        for n in range(11):
            palette = 'red' if n >= 6 else 'orange'
            self.register('ENEMY_EFFECTS', n, burst(64, 64, n % 3, 3, palette))
        for n in range(2):
            ball = forest_items.fireball_frame(32, n) if forest_items.available() else None
            if ball is not None:
                frame = np.zeros((32, 64, 4), np.uint8); frame[:, 16:48] = ball
                self.register('FIREBALL', n, frame)
                continue
            image = Image.new('RGBA', (64, 32)); draw = ImageDraw.Draw(image)
            draw.ellipse((15, 2 + n, 49, 30 - n), fill='#d74b14', outline='#692011', width=2)
            draw.ellipse((19, 5 + n, 45, 27 - n), fill='#ffb82f')
            draw.ellipse((24, 8 + n, 40, 24 - n), fill='#fff2ae')
            draw.arc((19, 5 + n, 45, 27 - n), 190, 300, fill='#fffce7', width=2)
            self.register('FIREBALL', n, np.array(image))

    def load_terrain(self):
        path = ART / 'forest_tiles.png'
        if not path.exists(): return
        atlas = resize_rgba(read_rgba(path), 1024, 1408, self.resample)
        source = read_rgba(ASSETS / 'tiles/FOREST.png')
        info = json.loads((ASSETS / 'tiles/FOREST.json').read_text())
        tiles = {}
        for n in range(info['tileCount']):
            x, y = n % info['cols'] * 16, n // info['cols'] * 16
            old = source[y:y + 16, x:x + 16]
            ax, ay = n % 8 * 128, n // 8 * 128
            art = atlas[ay:ay + 128, ax:ax + 128]
            image = resize_rgba(art, 64, 64, self.resample)
            # Discard saturated matte residue copied from the old reference,
            # never bake RGBI-colored edge speckles into the new illustrations.
            rgb = image[:, :, :3]
            extremes = np.all((rgb < 8) | (rgb > 150), axis=2) & (rgb.min(axis=2) < 8) & (rgb.max(axis=2) > 150)
            image[extremes, 3] = 0
            alpha = image[:, :, 3:4].astype(float) / 255
            background = np.array([12, 13, 25], float)
            image[:, :, :3] = np.clip(image[:, :, :3] * alpha + background * (1 - alpha), 0, 255)
            image[:, :, 3] = 255
            if n == 0: image[:, :, :3] = background
            if n in (61, 62):
                # These are tiny sky stars, not the crosses/graves later in the
                # atlas. Rebuild their intended role instead of retaining the
                # generator's mistaken foreground objects in the night sky.
                image = np.zeros((64, 64, 4), np.uint8); image[:, :, :3] = background; image[:, :, 3] = 255
                yy, xx = np.where(np.any(old[:, :, :3] != 0, axis=2))
                cx, cy = round((float(xx.mean()) + .5) * 4), round((float(yy.mean()) + .5) * 4)
                star = Image.fromarray(image); draw = ImageDraw.Draw(star)
                draw.line((cx - 6, cy, cx + 6, cy), fill='#5486a8', width=1)
                draw.line((cx, cy - 6, cx, cy + 6), fill='#5486a8', width=1)
                draw.polygon([(cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy)], fill='#f5f4d4')
                draw.point((cx, cy), fill='#ffffff'); image = np.array(star)
            tiles[n] = image
        bark = ART / 'trunk_bark_master.png'
        tiles = repair_trunk_tiles(tiles, read_rgba(bark) if bark.exists() else None)
        tiles = repair_tree_tiles(tiles)
        for n, image in tiles.items():
            x, y = n % info['cols'] * 16, n // info['cols'] * 16
            self.terrain.setdefault(sprite_key(source[y:y + 16, x:x + 16]), image)
        self.available.append('forest')

    def tile(self, original):
        return self.terrain.get(sprite_key(original))

    def overscan(self, name):
        return 4 if 'player' in self.available and name in ('PLAYER', 'PLAYER_DEATH', 'TELEPORT', 'WAND_SHIFT') else 0


if __name__ == '__main__':
    write_pose_guide()
