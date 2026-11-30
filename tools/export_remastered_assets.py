#!/usr/bin/env python3
"""Comic actors, cassette interface, tile fallback and whole-scene Forest paintings.

Only explicitly scoped local masters are used, not earlier rejected experiments.
Original files/data stay untouched. Export never calls an image service.
"""
import argparse
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image
from video_palette import RGBI_COLORS, mode0d_color
from remastered_interface import console_hud, interface_sheet, legend_screen, score_screen
from remastered_comic import comic_frame, cassette_frame
from forest_illustration import ForestIllustration
from remastered_scenes import export_scenes
import remastered_screens

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'web/assets'
OUT = ASSETS / 'remastered'
ART = ROOT / 'local-art/remastered'
SCALE = 4
AREAS = ['LAKE', 'FOREST', 'SPACE', 'BASE', 'CAVE', 'SHED', 'CASTLE', 'COMP']
TERRAIN_COLUMNS = 8
TERRAIN_CELL = 128
COLORS = np.array([
    (12, 22, 25), (32, 63, 80), (66, 115, 91), (49, 137, 144),
    (168, 64, 33), (128, 76, 84), (136, 99, 57), (191, 184, 157),
    (59, 69, 68), (92, 144, 163), (153, 185, 129), (144, 229, 214),
    (242, 137, 63), (202, 139, 117), (246, 216, 143), (238, 232, 203),
], dtype=np.float32)
GROUPS = {
    'player': {'names': ['PLAYER'], 'cols': 5, 'cell': [192, 256], 'factor': 6},
    'enemies_a': {'names': ['BALL', 'BEE', 'BIRD', 'BIRD2', 'BUG', 'CUBE', 'FB'], 'cols': 6, 'cell': [128, 128], 'factor': 6},
    'enemies_b': {'names': ['FROG', 'GLOBE', 'ROCK', 'SAUCER', 'STAR1', 'STAR2', 'STAR3'], 'cols': 6, 'cell': [128, 128], 'factor': 6},
    'items': {'names': ['ITEMS'], 'cols': 8, 'cell': [128, 128], 'factor': 6},
    'effects': {'names': ['PLAYER_DEATH', 'TELEPORT', 'WAND_SHIFT', 'ENEMY_EFFECTS', 'FIREBALL'], 'cols': 12, 'cell': [96, 160], 'factor': 4},
}


def read_rgba(path):
    return np.array(Image.open(path).convert('RGBA'))


def resample(array, width, height):
    """Bilinear NumPy scaler (PIL resize crashes in the development environment)."""
    h, w = array.shape[:2]
    xs = np.clip((np.arange(width) + .5) * w / width - .5, 0, w - 1)
    ys = np.clip((np.arange(height) + .5) * h / height - .5, 0, h - 1)
    x0, y0 = xs.astype(int), ys.astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    wx, wy = (xs - x0)[None, :, None], (ys - y0)[:, None, None]
    a = array.astype(np.float32)
    return ((a[y0[:, None], x0] * (1 - wx) + a[y0[:, None], x1] * wx) * (1 - wy)
            + (a[y1[:, None], x0] * (1 - wx) + a[y1[:, None], x1] * wx) * wy)


def material_frame(rgba, painted=None):
    """Rebuild each frame independently: no bleeding from adjacent animations."""
    h, w = rgba.shape[:2]
    if painted is not None:
        enhanced = fit_painting(rgba, painted)
        if enhanced is not None:
            return enhanced
    # Palette lookup is exact for exported DOS graphics; transparent RGB is ignored.
    distances = np.sum((rgba[:, :, None, :3].astype(np.float32) - np.array(RGBI_COLORS)[None, None]) ** 2, axis=3)
    indices = distances.argmin(axis=2)
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255
    mapped = np.concatenate([COLORS[indices] * alpha, alpha], axis=2)
    scaled = resample(mapped, w * SCALE, h * SCALE)
    mask = scaled[:, :, 3:4]
    color = scaled[:, :, :3] / np.maximum(mask, .001)
    yy, xx = np.mgrid[:h * SCALE, :w * SCALE]
    # Enamel, milled-metal rim lighting, hairline panel seams and fine film grain.
    light = color.mean(axis=2)
    dy, dx = np.gradient(light)
    ay, ax = np.gradient(mask[:, :, 0])
    bevel = np.clip((-dx - dy) * .34 + (ax + ay) * 27, -20, 28)
    grain = (((xx * 37 + yy * 17) % 13) - 6) * .25
    finish = bevel + grain + np.sin(yy * .8) * .8
    color += finish[:, :, None]
    return np.concatenate([np.clip(color, 0, 255), np.clip(mask * 255, 0, 255)], axis=2).astype(np.uint8)


def fit_painting(original, painted):
    """Extract one painted cell, remove its matte, register it to the old bounds."""
    h, w = original.shape[:2]
    target = np.zeros((h * SCALE, w * SCALE, 4), np.uint8)
    oy, ox = np.where(original[:, :, 3] > 0)
    if not len(ox):
        return target  # Blank original frames must stay blank.
    art = painted.astype(np.float32)
    alpha = art[:, :, 3:4] / 255
    # Some painted atlases mix white matte and real transparency. Remove only
    # border-connected white, preserving ivory highlights enclosed by outlines.
    candidate = (art[:, :, :3].min(axis=2) > 235) | (alpha[:, :, 0] < .02)
    background = np.zeros(candidate.shape, bool)
    height, width = candidate.shape
    queue = deque()
    for y in range(height):
        for x in (0, width - 1):
            if candidate[y, x] and not background[y, x]: background[y, x] = True; queue.append((y, x))
    for x in range(width):
        for y in (0, height - 1):
            if candidate[y, x] and not background[y, x]: background[y, x] = True; queue.append((y, x))
    while queue:
        y, x = queue.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < height and 0 <= nx < width and candidate[ny, nx] and not background[ny, nx]:
                background[ny, nx] = True; queue.append((ny, nx))
    alpha[background] = 0
    alpha[art[:, :, :3].min(axis=2) > 250] = 0  # White-matte holes (key rings, wings).
    yy, xx = np.where(alpha[:, :, 0] > .2)
    if len(xx) < 4:
        return None
    bounds = (slice(yy.min(), yy.max() + 1), slice(xx.min(), xx.max() + 1))
    crop = np.concatenate([art[:, :, :3] * alpha, alpha], axis=2)[bounds]
    x, y = int(ox.min()) * SCALE, int(oy.min()) * SCALE
    width, height = int(ox.max() - ox.min() + 1) * SCALE, int(oy.max() - oy.min() + 1) * SCALE
    result = resample(crop, width, height)
    a = result[:, :, 3:4]
    target[y:y + height, x:x + width] = np.concatenate([
        np.clip(result[:, :, :3] / np.maximum(a, .001), 0, 255), np.clip(a * 255, 0, 255)], axis=2).astype(np.uint8)
    return target


def guide_layout(sprites):
    layouts = {}
    for group, config in GROUPS.items():
        cols, (cw, ch), factor = config['cols'], config['cell'], config['factor']
        cells = []
        if len(config['names']) == 1:
            name = config['names'][0]
            cells = [(name, n, n % cols, n // cols) for n in range(sprites[name]['frames'])]
        else:
            for row, name in enumerate(config['names']):
                info = sprites[name]
                cells += [(name, n, n, row) for n in range(info['frames'])]
        rows = max(row for _, _, _, row in cells) + 1
        canvas = np.full((rows * ch, cols * cw, 4), 255, np.uint8)
        rects = []
        for name, frame, col, row in cells:
            info = sprites[name]
            data = read_rgba(ROOT / 'web' / info['sheet'])[:, frame * info['w']:(frame + 1) * info['w']]
            data = np.kron(data, np.ones((factor, factor, 1), dtype=np.uint8))
            x = col * cw + (cw - data.shape[1]) // 2
            y = row * ch + (ch - data.shape[0]) // 2
            rgb = data[:, :, :3].astype(np.float32) * (data[:, :, 3:4] / 255) + 255 * (1 - data[:, :, 3:4] / 255)
            canvas[y:y + data.shape[0], x:x + data.shape[1], :3] = rgb.astype(np.uint8)
            rects.append({'name': name, 'frame': frame, 'rect': [x, y, data.shape[1], data.shape[0]],
                          'cell': [col * cw, row * ch, cw, ch]})
        layouts[group] = {'width': canvas.shape[1], 'height': canvas.shape[0], 'frames': rects}
        ART.mkdir(parents=True, exist_ok=True)
        Image.fromarray(canvas).save(ART / f'{group}_guide.png')
    (ART / 'layout.json').write_text(json.dumps(layouts, indent=2) + '\n')
    return layouts


def painted_frames(layouts):
    frames = {}
    for group, layout in layouts.items():
        path = ART / f'{group}_painted.png'
        if not path.exists():
            continue
        atlas = resample(read_rgba(path), layout['width'], layout['height']).astype(np.uint8)
        for cell in layout['frames']:
            x, y, w, h = cell['cell']
            frames[cell['name'], cell['frame']] = atlas[y:y + h, x:x + w]
    return frames


def terrain_guides():
    directory = ART / 'terrain'; directory.mkdir(parents=True, exist_ok=True)
    layout = {}
    for area in AREAS:
        info = json.loads((ASSETS / 'tiles' / f'{area}.json').read_text())
        source = read_rgba(ASSETS / 'tiles' / f'{area}.png')
        rows = (info['tileCount'] + TERRAIN_COLUMNS - 1) // TERRAIN_COLUMNS
        guide = np.zeros((rows * TERRAIN_CELL, TERRAIN_COLUMNS * TERRAIN_CELL, 4), np.uint8)
        guide[:, :, 3] = 255
        for tile in range(info['tileCount']):
            sx, sy = tile % info['cols'] * 16, tile // info['cols'] * 16
            x, y = tile % TERRAIN_COLUMNS * TERRAIN_CELL, tile // TERRAIN_COLUMNS * TERRAIN_CELL
            guide[y:y + TERRAIN_CELL, x:x + TERRAIN_CELL] = np.kron(source[sy:sy + 16, sx:sx + 16], np.ones((8, 8, 1), np.uint8))
        Image.fromarray(guide).save(directory / f'{area}_guide.png')
        layout[area] = {'columns': TERRAIN_COLUMNS, 'rows': rows, 'tiles': info['tileCount'], 'cell': TERRAIN_CELL}
    (directory / 'layout.json').write_text(json.dumps(layout, indent=2) + '\n')
    return layout


def terrain_frame(original):
    return comic_frame(original)


def terrain_sheet(area, illustration=None):
    source = read_rgba(ASSETS / 'tiles' / f'{area}.png')
    result = np.zeros((source.shape[0] * SCALE, source.shape[1] * SCALE, 4), np.uint8)
    for y in range(0, source.shape[0], 16):
        for x in range(0, source.shape[1], 16):
            original = source[y:y + 16, x:x + 16]
            replacement = illustration.tile(original) if illustration else None
            result[y * SCALE:(y + 16) * SCALE, x * SCALE:(x + 16) * SCALE] = replacement if replacement is not None else terrain_frame(original)
    return result


def canonical_item_icon(name, size, sprites, sheets, illustration=None):
    index = next(int(index) for index, kind in sprites['ITEMS']['kinds'].items() if kind == name)
    master = sheets['ITEMS'][:, index * 16 * SCALE:(index + 1) * 16 * SCALE]
    original = read_rgba(ASSETS / 'sprites/ITEMS.png')[:, index * 16:(index + 1) * 16]
    if illustration and illustration.frame(original) is not None:
        yy, xx = np.where(master[:, :, 3] > 0)
        crop = master[yy.min():yy.max() + 1, xx.min():xx.max() + 1]
    else:
        yy, xx = np.where(original[:, :, 3] > 0)
        crop = master[yy.min() * SCALE:(yy.max() + 1) * SCALE, xx.min() * SCALE:(xx.max() + 1) * SCALE]
    width, height = size['w'] * SCALE, size['h'] * SCALE
    target = np.zeros((height, width, 4), np.uint8)
    factor = min(width / crop.shape[1], height / crop.shape[0])
    w, h = max(1, round(crop.shape[1] * factor)), max(1, round(crop.shape[0] * factor))
    if (w, h) == (crop.shape[1], crop.shape[0]):
        image = crop
    else:
        alpha = crop[:, :, 3:4].astype(float) / 255
        scaled = resample(np.concatenate([crop[:, :, :3] * alpha, alpha], axis=2), w, h)
        image = np.concatenate([scaled[:, :, :3] / np.maximum(scaled[:, :, 3:4], .001), scaled[:, :, 3:4] * 255], axis=2).clip(0, 255).astype(np.uint8)
    target[(height - h) // 2:(height - h) // 2 + h, (width - w) // 2:(width - w) // 2 + w] = image
    return target


def legend_overlays(target, original, sprites, sheets):
    """Replace baked-in legend icons with the same HD art used during play."""
    occupied = []
    for name in GROUPS['enemies_a']['names'] + GROUPS['enemies_b']['names'] + ['ITEMS', 'PLAYER']:
        info = sprites[name]
        source = read_rgba(ROOT / 'web' / info['sheet'])
        frames = list(map(int, info['kinds'])) if name == 'ITEMS' else range(info['frames'])
        for frame in frames:
            w, h = info['w'], info['h']
            icon = source[:, frame * w:(frame + 1) * w]
            yy, xx = np.where(icon[:, :, 3] > 128)
            if len(xx) < 4:
                continue
            candidates = np.ones((original.shape[0] - h + 1, original.shape[1] - w + 1), bool)
            for n in np.linspace(0, len(xx) - 1, min(8, len(xx)), dtype=int):
                x, y = xx[n], yy[n]
                candidates &= np.all(original[y:y + candidates.shape[0], x:x + candidates.shape[1], :3] == icon[y, x, :3], axis=2)
            for y, x in zip(*np.where(candidates)):
                if any(abs(x - old_x) < w and abs(y - old_y) < h for old_x, old_y in occupied):
                    continue
                if not np.array_equal(original[y:y + h, x:x + w, :3][yy, xx], icon[yy, xx, :3]):
                    continue
                hd = sheets[name][:, frame * w * SCALE:(frame + 1) * w * SCALE].astype(np.float32)
                alpha = hd[:, :, 3:4] / 255
                backdrop = original[y:y + h, x:x + w, :3][icon[:, :, 3] == 0]
                if len(backdrop):
                    colors, counts = np.unique(backdrop, axis=0, return_counts=True)
                    rgb = colors[counts.argmax()]
                    background = COLORS[np.sum((np.array(RGBI_COLORS) - rgb) ** 2, axis=1).argmin()]
                else:
                    background = COLORS[0]
                target[y * SCALE:(y + h) * SCALE, x * SCALE:(x + w) * SCALE, :3] = (hd[:, :, :3] * alpha + background * (1 - alpha)).astype(np.uint8)
                occupied.append((x, y))
    return len(occupied)


def main(guides_only=False):
    sprites = json.loads((ASSETS / 'sprites.json').read_text())
    if guides_only:
        guide_layout(sprites)
        terrain_guides()
        print(f'Remastered artwork guides -> {ART.relative_to(ROOT)}')
        return
    terrain_layout = {}
    for area in AREAS:
        info = json.loads((ASSETS / 'tiles' / f'{area}.json').read_text())
        terrain_layout[area] = {'columns': info['cols'], 'rows': (info['tileCount'] + info['cols'] - 1) // info['cols'],
                                'tiles': info['tileCount'], 'cell': 16 * SCALE}
    entries = []
    sheets = {}
    illustration = ForestIllustration(sprites, resample).load()

    def export(key, original, relative, frame_w=None, frame_h=None, data=None, sprite_name=None, custom=None, overscan=0):
        rgba = read_rgba(ROOT / 'web' / original) if data is None else data
        h, w = rgba.shape[:2]
        fw, fh = frame_w or w, frame_h or h
        result = np.zeros((h * SCALE, (w + w // fw * 2 * overscan) * SCALE, 4), np.uint8)
        if custom is not None:
            if custom.shape != result.shape:
                raise ValueError(f'Invalid custom interface geometry: {key}')
            result = custom
        else:
            for y in range(0, h, fh):
                for x in range(0, w, fw):
                    source = rgba[y:y + fh, x:x + fw]
                    replacement = illustration.frame(source) if sprite_name else None
                    renderer = cassette_frame if key.startswith('hud:') else comic_frame
                    rendered = replacement if replacement is not None else renderer(source)
                    dx = x // fw * (fw + 2 * overscan) * SCALE
                    result[y * SCALE:(y + fh) * SCALE, dx:dx + (fw + 2 * overscan) * SCALE] = rendered
        path = OUT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if key in ('sys:SYS004', 'sys:SYS005') and custom is None:
            legend_overlays(result, rgba, sprites, sheets)
        if path.suffix == '.webp':
            Image.fromarray(result).save(path, quality=92, method=6)   # opaque painted screens; RGBA like the rest of the pack
        else:
            Image.fromarray(result).save(path)
        entries.append({'key': key, 'sheet': f'assets/remastered/{relative}', 'scale': SCALE,
                        'width': w, 'height': h})
        if overscan:
            entries[-1].update({'overscan': overscan, 'frameWidth': fw})
        return result

    for name, info in sprites.items():
        sheets[name] = export(f'sprite:{name}', info['sheet'], f'sprites/{name}.png', info['w'], info['h'], sprite_name=name,
                              custom=interface_sheet(name, info, sheets.get('PLAYER'), illustration.overscan('PLAYER')),
                              overscan=illustration.overscan(name))
    for name in AREAS:
        export(f'tile:{name}', f'assets/tiles/{name}.png', f'tiles/{name}.png', 16, 16,
               custom=terrain_sheet(name, illustration))
    systems = json.loads((ASSETS / 'sys.json').read_text())
    palette = json.loads((ASSETS / 'palette.json').read_text())
    for name, info in systems.items():
        custom = console_hud() if name == 'SYS003' else legend_screen(sprites, sheets) if name == 'SYS004' else score_screen() if name == 'SYS005' else None
        revealed = name in palette['reveal']['screens']
        final = remastered_screens.screen(name) if revealed else None
        if name == 'SYS004':      # painted starfield, original labels, the same HD art as in play
            def icon_tile(sprite, frame):
                w = sprites[sprite]['w'] * SCALE
                return sheets[sprite][:, frame * w:(frame + 1) * w]
            final = remastered_screens.legend_screen(icon_tile)
        if final is not None:
            custom = final
        ext = 'webp' if final is not None else 'png'
        if final is not None:
            (OUT / 'sys' / f'{name}.png').unlink(missing_ok=True)
        export(f'sys:{name}', info['sheet'], f'sys/{name}.{ext}', custom=custom)
        if revealed:
            original = read_rgba(ROOT / 'web' / info['sheet'])
            for step, registers in enumerate(palette['reveal']['steps']):
                painted = remastered_screens.screen(name, step) if final is not None else None
                if painted is not None and np.array_equal(painted, final):
                    # Identical to the finished screen: share its image instead of storing a copy.
                    (OUT / 'sys' / f'{name}_{step}.png').unlink(missing_ok=True)
                    entries.append({'key': f'palette:{name}:{step}', 'sheet': f'assets/remastered/sys/{name}.{ext}',
                                    'scale': SCALE, 'width': original.shape[1], 'height': original.shape[0]})
                    continue
                data = original.copy()
                for index, register in zip(palette['reveal']['indices'], registers):
                    mask = np.all(original[:, :, :3] == palette['colors'][index], axis=2)
                    data[mask, :3] = mode0d_color(register)
                if final is not None:
                    (OUT / 'sys' / f'{name}_{step}.png').unlink(missing_ok=True)
                export(f'palette:{name}:{step}', info['sheet'], f'sys/{name}_{step}.{ext}', data=data, custom=painted)
    hud = json.loads((ASSETS / 'hud.json').read_text())
    for key, info in hud.items():
        if isinstance(info, dict) and 'img' in info:
            export(f'hud:{key}', info['img'], f'hud/{key}.png')
        elif key == 'items':
            for name, item in info.items():
                export(f'item:{name}', item['img'], f'hud/item_{name}.png',
                       custom=canonical_item_icon(name, item, sprites, sheets, illustration))
    scenes = export_scenes(resample)
    manifest = {'version': 8, 'scale': SCALE, 'style': 'Unwarped painted Forest with aperture-masked doors; cover-inspired actors; cassette interface',
                'note': 'Local generated derivatives. Original files, logical frame sizes and game data are unchanged.',
                'sprites': len(sprites), 'frames': sum(info['frames'] for info in sprites.values()),
                'entries': entries, 'scenes': scenes, 'terrain': terrain_layout, 'illustration': {'area': 'FOREST', 'groups': illustration.available,
                  'prompts': 'docs/art_prompts_forest_cover.md', 'note': 'Fresh art; no original pixel silhouettes used for fitted actors.'}}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Remastered: {len(sprites)} sheets / {manifest["frames"]} frames, {len(entries)} HD images + {len(scenes)} painted scenes at {SCALE}x -> {OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guides-only', action='store_true')
    main(parser.parse_args().guides_only)
