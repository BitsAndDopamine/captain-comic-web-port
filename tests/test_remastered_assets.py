"""Generated HD pack validation. Run the normal asset exporter first."""
import json
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from export_remastered_assets import material_frame, fit_painting, terrain_frame, SCALE, AREAS
from remastered_interface import GLASS, console_hud, interface_sheet, legend_screen, score_screen
from remastered_comic import comic_frame, cassette_frame


class RemasteredAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        cls.sprites = json.loads((ROOT / 'web/assets/sprites.json').read_text())

    def test_all_sprite_sheets_and_frames_have_high_resolution_versions(self):
        manifest = self.manifest
        self.assertEqual(manifest['scale'], 4)
        self.assertEqual(manifest['sprites'], len(self.sprites))
        self.assertEqual(manifest['frames'], sum(info['frames'] for info in self.sprites.values()))
        entries = {entry['key']: entry for entry in manifest['entries']}
        self.assertEqual(len(entries), len(manifest['entries']))
        for name, info in self.sprites.items():
            entry = entries[f'sprite:{name}']
            frame_width = (info['w'] + 2 * entry.get('overscan', 0)) * SCALE
            with Image.open(ROOT / 'web' / entry['sheet']) as image:
                self.assertEqual(image.size, (frame_width * info['frames'], info['h'] * SCALE), name)
                alpha = np.array(image.convert('RGBA'))[:, :, 3]
            with Image.open(ROOT / 'web' / info['sheet']) as original:
                original_alpha = np.array(original.convert('RGBA'))[:, :, 3]
            for n in range(info['frames']):
                source = original_alpha[:, n * info['w']:(n + 1) * info['w']]
                target = alpha[:, n * frame_width:(n + 1) * frame_width]
                self.assertEqual(bool(source.any()), bool(target.any()), f'{name}:{n} transparency')

    def test_every_manifest_image_has_the_declared_dimensions(self):
        for entry in self.manifest['entries']:
            self.assertTrue(entry['sheet'].startswith('assets/remastered/'))
            with Image.open(ROOT / 'web' / entry['sheet']) as image:
                extra = entry['width'] // entry.get('frameWidth', 1) * 2 * entry.get('overscan', 0)
                self.assertEqual(image.size, ((entry['width'] + extra) * SCALE, entry['height'] * SCALE), entry['key'])
                if entry['sheet'].endswith('.webp'):
                    # libwebp stores a fully opaque image without an alpha channel.
                    self.assertIn(image.mode, ('RGB', 'RGBA'), entry['key'])
                    if image.mode == 'RGBA':
                        self.assertEqual(int(np.array(image)[:, :, 3].min()), 255, entry['key'])
                else:
                    self.assertEqual(image.mode, 'RGBA')

    def test_material_renderer_preserves_opaque_black_and_is_reproducible(self):
        source = np.zeros((4, 4, 4), np.uint8)
        source[1:3, 1:3, 3] = 255
        first = material_frame(source)
        self.assertTrue(first[6:10, 6:10, 3].all())
        self.assertEqual(int(first[0, 0, 3]), 0)
        np.testing.assert_array_equal(first, material_frame(source))

    def test_painted_matte_removal_handles_mixed_white_and_transparent_background(self):
        source = np.zeros((8, 8, 4), np.uint8); source[1:7, 1:7, 3] = 255
        painted = np.full((32, 32, 4), 255, np.uint8)
        painted[0, 0, 3] = 0  # A mixed matte used to bypass white removal.
        painted[8:24, 8:24, :3] = [180, 90, 40]
        painted[14:18, 14:18, :3] = 255  # Hole in a key ring.
        image = fit_painting(source, painted)
        self.assertEqual(int(image[0, 0, 3]), 0)
        self.assertEqual(int(image[16, 16, 3]), 0)
        self.assertTrue(image[:, :, 3].any())
        self.assertFalse(np.any(np.all(image[:, :, :3] > 250, axis=2) & (image[:, :, 3] > 128)))

    def test_blank_original_frames_remain_blank_even_with_painted_art(self):
        source = np.zeros((8, 8, 4), np.uint8)
        painted = np.full((32, 32, 4), 255, np.uint8); painted[:, :, :3] = [255, 120, 20]
        self.assertFalse(fit_painting(source, painted)[:, :, 3].any())

    def test_fallback_scenery_keeps_all_517_registered_opaque_tiles(self):
        self.assertEqual(self.manifest['version'], 8)
        self.assertIsInstance(self.manifest['scenes'], list)
        self.assertNotIn('backgrounds', self.manifest)
        self.assertEqual(set(self.manifest['terrain']), set(AREAS))
        self.assertEqual(sum(item['tiles'] for item in self.manifest['terrain'].values()), 517)
        self.assertFalse(any('/backgrounds/' in entry['sheet'] for entry in self.manifest['entries']))
        for area in AREAS:
            with Image.open(ROOT / f'web/assets/remastered/tiles/{area}.png') as image:
                self.assertTrue(np.all(np.array(image)[:, :, 3] == 255), area + ' tile zero/background must stay opaque')

    def test_obsolete_backgrounds_and_player_atlas_are_not_shipped(self):
        self.assertFalse((ROOT / 'web/assets/remastered/backgrounds').exists())
        self.assertFalse((ROOT / 'web/assets/remastered/sprites/PLAYER_old.png').exists())

    def test_redesigned_hud_keeps_logical_dimensions_and_each_state_distinct(self):
        self.assertEqual(console_hud().shape, (800, 1280, 4))
        self.assertEqual(score_screen().shape, (800, 1280, 4))
        sheets = {name: np.array(Image.open(ROOT / 'web/assets/remastered/sprites' / f'{name}.png')) for name in self.sprites}
        self.assertEqual(legend_screen(self.sprites, sheets).shape, (800, 1280, 4))
        for name in ('SCORE_DIGITS', 'ENERGY_CELLS', 'LIFE_ICONS', 'FIREBALL_CAPACITY', 'PAUSE', 'GAME_OVER'):
            info = self.sprites[name]
            sheet = interface_sheet(name, info)
            self.assertEqual(sheet.shape, (info['h'] * SCALE, info['w'] * info['frames'] * SCALE, 4))
            self.assertTrue(np.all(sheet[:, :, 3] == 255), name + ' must clear prior HUD states')
            if info['frames'] > 1:
                frames = {sheet[:, n * info['w'] * SCALE:(n + 1) * info['w'] * SCALE].tobytes() for n in range(info['frames'])}
                with Image.open(ROOT / f'web/assets/sprites/{name}.png') as image:
                    original = np.array(image.convert('RGBA'))
                original_states = {original[:, n * info['w']:(n + 1) * info['w']].tobytes() for n in range(info['frames'])}
                self.assertEqual(len(frames), len(original_states), name)

    def test_scenery_sprite_edges_and_empty_sky_stay_registered(self):
        source = np.full((16, 16, 4), 255, np.uint8); source[:, :, :3] = 0
        source[4:12, 4:12, :3] = [0, 170, 0]
        base = comic_frame(source); sprite = terrain_frame(source)
        np.testing.assert_array_equal(sprite, base)
        self.assertTrue(np.all(sprite[:, :, 3] == 255))
        np.testing.assert_array_equal(terrain_frame(source), base)

    def test_identical_source_tiles_are_identical_across_all_areas(self):
        canonical = {}; repeated = 0
        for area in AREAS:
            info = json.loads((ROOT / f'web/assets/tiles/{area}.json').read_text())
            with Image.open(ROOT / f'web/assets/tiles/{area}.png') as image:
                original = np.array(image.convert('RGBA'))
            with Image.open(ROOT / f'web/assets/remastered/tiles/{area}.png') as image:
                hd = np.array(image.convert('RGBA'))
            for n in range(info['tileCount']):
                x, y = n % info['cols'] * 16, n // info['cols'] * 16
                key = original[y:y + 16, x:x + 16].tobytes()
                actual = hd[y * 4:(y + 16) * 4, x * 4:(x + 16) * 4].tobytes()
                if key in canonical:
                    self.assertEqual(actual, canonical[key], f'{area}:{n} repeat changed')
                    repeated += 1
                else:
                    canonical[key] = actual
        self.assertGreater(repeated, 0)

    def test_repeated_sprite_frames_share_identical_masters(self):
        canonical = {}; repeated = 0
        interface = {'SCORE_DIGITS', 'ENERGY_CELLS', 'LIFE_ICONS', 'FIREBALL_CAPACITY', 'PAUSE', 'GAME_OVER'}
        entries = {entry['key']: entry for entry in self.manifest['entries']}
        for name, info in self.sprites.items():
            with Image.open(ROOT / 'web' / info['sheet']) as image:
                source = np.array(image.convert('RGBA'))
            with Image.open(ROOT / f'web/assets/remastered/sprites/{name}.png') as image:
                hd = np.array(image.convert('RGBA'))
            for n in range(info['frames']):
                w = info['w']
                fw = (w + 2 * entries[f'sprite:{name}'].get('overscan', 0)) * 4
                key = (name in interface, w, info['h'], source[:, n * w:(n + 1) * w].tobytes())
                actual = hd[:, n * fw:(n + 1) * fw].tobytes()
                if key in canonical:
                    self.assertEqual(actual, canonical[key], f'{name}:{n} duplicate frame changed')
                    repeated += 1
                else:
                    canonical[key] = actual
        self.assertGreater(repeated, 0)

    def test_hud_reuses_the_same_cells_helmets_and_zero_glyphs(self):
        hud = console_hud()
        info = self.sprites
        for name, frame, locations in [
            ('SCORE_DIGITS', 0, [(232 + n * 8, 24) for n in range(8)]),
            ('ENERGY_CELLS', 2, [(248 + n * 8, y) for n in range(6) for y in (54, 82)]),
            ('LIFE_ICONS', 0, [(48 + n * 24, 180) for n in range(5)]),
        ]:
            spec = info[name]; w, h = spec['w'] * 4, spec['h'] * 4
            master = interface_sheet(name, spec)[:, frame * w:(frame + 1) * w]
            for x, y in locations:
                np.testing.assert_array_equal(hud[y * 4:y * 4 + h, x * 4:x * 4 + w], master)

    def test_black_glass_lip_around_the_playfield_is_equal_on_all_sides(self):
        hud = console_hud()[:, :, :3].astype(int)
        glass = lambda pixel: int(pixel.max()) < 30
        x, y = 105, 90            # a point in the middle of the playfield window (logical)
        def run(points):          # leading glass pixels walking away from the window
            count = 0
            for px, py in points:
                if not glass(hud[py * 4 + 2, px * 4 + 2]):
                    break
                count += 1
            return count
        top = run((x, 6 - n) for n in range(7)); left = run((6 - n, y) for n in range(7))
        right = run((203 + n, y) for n in range(7))
        # Below the window the dashboard glass must end with the window: its last 2 rows (167, 168 at
        # runtime) are the world's unpainted rows, so no further black may follow at row 169.
        below = run((x, 169 + n) for n in range(7))
        self.assertEqual((top, left, right), (2, 2, 2))
        self.assertEqual(below, 0, 'no extra black band under the playfield window')

    def test_life_helmets_are_centred_in_the_black_well(self):
        from remastered_interface import GLASS, helmet_icons
        if helmet_icons() is None:
            self.skipTest('hero master not installed')
        glass = np.array(GLASS)
        sheet = interface_sheet('LIFE_ICONS', self.sprites['LIFE_ICONS'])
        for frame in (0, 1):            # lit and dimmed spare
            icon = sheet[:, frame * 64:(frame + 1) * 64, :3].astype(int)
            ys, xs = np.where(np.abs(icon - glass).max(axis=2) > 6)
            top, bottom = ys.min(), 63 - ys.max()
            left, right = xs.min(), 63 - xs.max()
            self.assertLessEqual(abs(top - bottom), 1, f'frame {frame}: bars above/below are {top}/{bottom}px')
            self.assertLessEqual(abs(left - right), 1, f'frame {frame}: bars left/right are {left}/{right}px')
        # The icon cells sit centred in the well (37,178)-(169,198): 2 logical px above and below.
        lives = json.loads((ROOT / 'web/assets/hud.json').read_text())['lifeIcons']
        self.assertEqual((lives['y'] - 178, 198 - (lives['y'] + lives['h'])), (2, 2))

    def test_comic_and_cassette_masters_are_cached_without_mutating_sources(self):
        source = np.zeros((16, 16, 4), np.uint8); source[2:14, 2:14] = [255, 85, 85, 255]
        before = source.copy()
        first = comic_frame(source)
        self.assertIs(first, comic_frame(source.copy()))
        self.assertFalse(first.flags.writeable)
        self.assertFalse(np.array_equal(first, cassette_frame(source)))
        np.testing.assert_array_equal(source, before)

    def test_custom_interface_uses_no_drawn_text_labels(self):
        sheets = {}
        for name in self.sprites:
            with Image.open(ROOT / f'web/assets/remastered/sprites/{name}.png') as image:
                sheets[name] = np.array(image.convert('RGBA'))
        with patch('PIL.ImageDraw.ImageDraw.text', side_effect=AssertionError('No interface labels')):
            console_hud(); legend_screen(self.sprites, sheets); score_screen()
            for name in ('SCORE_DIGITS', 'ENERGY_CELLS', 'LIFE_ICONS', 'FIREBALL_CAPACITY', 'PAUSE', 'GAME_OVER'):
                interface_sheet(name, self.sprites[name])

    def test_energy_meter_wells_end_at_the_last_cell_without_a_black_edge_sliver(self):
        hud = console_hud()
        for top in (54, 82):
            y = (top + 8) * SCALE + 2
            last_cell = hud[y, 295 * SCALE + 2, :3]
            right_edge = hud[y, 296 * SCALE + 2, :3]
            self.assertGreater(int(last_cell[0]), 200, 'the final meter cell remains fully visible')
            self.assertFalse(np.array_equal(right_edge, GLASS), 'no stray black glass column after the last cell')

    def test_inventory_reuses_world_item_masters_when_dimensions_match(self):
        hud = json.loads((ROOT / 'web/assets/hud.json').read_text())
        with Image.open(ROOT / 'web/assets/sprites/ITEMS.png') as image:
            original = np.array(image.convert('RGBA'))
        with Image.open(ROOT / 'web/assets/remastered/sprites/ITEMS.png') as image:
            master = np.array(image.convert('RGBA'))
        checked = 0
        for index, name in self.sprites['ITEMS']['kinds'].items():
            index = int(index); source = original[:, index * 16:(index + 1) * 16]
            yy, xx = np.where(source[:, :, 3] > 0)
            info = hud['items'][name]
            if 'pickups' in self.manifest.get('illustration', {}).get('groups', []):
                continue  # All collectibles have new art with deliberately different proportions.
            if (xx.max() - xx.min() + 1, yy.max() - yy.min() + 1) != (info['w'], info['h']):
                continue
            crop = master[yy.min() * 4:(yy.max() + 1) * 4, (index * 16 + xx.min()) * 4:(index * 16 + xx.max() + 1) * 4]
            with Image.open(ROOT / f'web/assets/remastered/hud/item_{name}.png') as image:
                np.testing.assert_array_equal(np.array(image.convert('RGBA')), crop)
            checked += 1
        self.assertGreater(checked, 0) if 'pickups' not in self.manifest.get('illustration', {}).get('groups', []) else None


if __name__ == '__main__':
    unittest.main()
