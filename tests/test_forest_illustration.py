"""Cover-inspired first-area artwork; clean proportions, shared masters, no gameplay changes."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from forest_illustration import remove_matte, connected_figures, clear_key_hole
from remastered_comic import comic_frame


class IllustrationPreparationTests(unittest.TestCase):
    def test_white_matte_is_removed_but_black_ink_and_enclosed_white_highlights_survive(self):
        image = np.full((40, 40, 4), 255, np.uint8)
        image[5:35, 5:35, :3] = 0
        image[8:32, 8:32, :3] = [20, 90, 190]
        image[15:20, 15:20, :3] = 255
        cleaned = remove_matte(image)
        self.assertEqual(int(cleaned[0, 0, 3]), 0)
        self.assertEqual(int(cleaned[6, 6, 3]), 255)
        self.assertEqual(int(cleaned[17, 17, 3]), 255)

    def test_whole_figure_extraction_does_not_cut_strides_at_grid_boundaries(self):
        image = np.zeros((64, 128, 4), np.uint8)
        image[4:60, 4:60] = [40, 70, 190, 255]
        image[4:60, 64:124] = [190, 40, 30, 255]
        figures = connected_figures(image, 2)
        self.assertEqual([f.shape[1] for f in figures], [56, 60])
        self.assertTrue(all(f.shape[0] == 56 for f in figures))

    def test_key_bow_hole_is_transparent_instead_of_a_white_disc(self):
        image = np.full((64, 64, 4), 255, np.uint8)
        image[8:56, 8:56, :3] = [220, 160, 40]
        image[20:44, 20:44, :3] = 255
        key = clear_key_hole(remove_matte(image))
        self.assertEqual(int(key[30, 30, 3]), 0)
        self.assertEqual(int(key[10, 10, 3]), 255)


class ForestArtPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        cls.entries = {e['key']: e for e in cls.pack['entries']}

    def test_player_is_illustrated_and_left_frames_are_exact_mirrors(self):
        if 'player' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated master is not installed')
        entry = self.entries['sprite:PLAYER']
        self.assertEqual((entry['frameWidth'], entry['overscan']), (16, 4))
        with Image.open(ROOT / 'web' / entry['sheet']) as image:
            atlas = np.array(image.convert('RGBA'))
        self.assertEqual(atlas.shape, (128, 960, 4))
        for n in range(5):
            right = atlas[:, n * 96:(n + 1) * 96]
            left = atlas[:, (n + 5) * 96:(n + 6) * 96]
            np.testing.assert_array_equal(left, right[:, ::-1])
            self.assertGreater(len(np.unique(right[right[:, :, 3] > 128, :3], axis=0)), 200)
            self.assertTrue(right[-1, :, 3].any(), 'shared grounded foot baseline')

    def test_player_action_silhouettes_stay_close_to_the_original_16px_envelope(self):
        if 'player' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated master is not installed')
        entry = self.entries['sprite:PLAYER']
        with Image.open(ROOT / 'web' / entry['sheet']) as image:
            atlas = np.array(image.convert('RGBA'))
        widths, heights, centres = [], [], []
        for n in range(5):
            frame = atlas[:, n * 96:(n + 1) * 96]
            ys, xs = np.where(frame[:, :, 3] > 128)
            widths.append(xs.max() - xs.min() + 1)
            heights.append(ys.max() - ys.min() + 1)
            centres.append((xs.min() + xs.max()) / 2)
        self.assertLessEqual(max(widths), 72, 'poses stay at or below 18 logical px, closer to the original 10–14 px silhouettes')
        self.assertGreaterEqual(min(heights), 112, 'do not shrink the original near-full 32 px standing height')
        self.assertLess(max(centres) - min(centres), 4, 'poses share one centered body axis')

    def test_uniform_player_scale_matches_original_pose_heights_without_distortion(self):
        if 'player' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated master is not installed')
        entry = self.entries['sprite:PLAYER']
        with Image.open(ROOT / 'web' / entry['sheet']) as image:
            atlas = np.array(image.convert('RGBA'))
        with Image.open(ROOT / 'web/assets/sprites/PLAYER.png') as image:
            original = np.array(image.convert('RGBA'))
        original_heights = []
        fitted_heights = []
        for n in range(5):
            frame = original[:, n * 16:(n + 1) * 16]
            ys = np.where(frame[:, :, 3] > 0)[0]
            original_heights.append(ys.max() - ys.min() + 1)
            remastered = atlas[:, n * 96:(n + 1) * 96]
            ys = np.where(remastered[:, :, 3] > 128)[0]
            fitted_heights.append((ys.max() - ys.min() + 1) / 4 * .9)
        self.assertLessEqual(max(abs(a - b) for a, b in zip(fitted_heights, original_heights)), 2,
                             'uniform 90% scaling brings pose heights within 2 logical px of the original')

    def test_enemy_contact_effect_bank_is_red_like_the_original(self):
        if 'player' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated effects are not installed')
        with Image.open(ROOT / 'web/assets/remastered/sprites/ENEMY_EFFECTS.png') as image:
            atlas = np.array(image.convert('RGBA'))
        for n in range(11):
            frame = atlas[:, n * 64:(n + 1) * 64]
            red = (frame[:, :, 0] > 160) & (frame[:, :, 1] <= frame[:, :, 0] * .34) \
                & (frame[:, :, 2] <= frame[:, :, 0] * .34) & (frame[:, :, 3] > 128)
            if n >= 6:
                self.assertGreater(int(red.sum()), 20, f'contact effect frame {n} remains red')
            else:
                self.assertEqual(int(red.sum()), 0, f'ordinary hit frame {n} keeps its warm/original palette')

    def test_all_collectibles_have_new_shared_world_art(self):
        if 'pickups' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated pickups are not installed')
        with Image.open(ROOT / 'web/assets/remastered/sprites/ITEMS.png') as image:
            atlas = np.array(image.convert('RGBA'))
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 14):
            base = atlas[:, n * 64:(n + 1) * 64]
            alternate = atlas[:, (n + 16) * 64:(n + 17) * 64]
            if n in (3, 4, 5, 6, 7, 8): self.assertFalse(np.array_equal(base, alternate), f'item {n} twinkles in the alternate bank')
            else: np.testing.assert_array_equal(base, alternate)
            self.assertEqual((base[:, :, 3] > 200).tolist(), (alternate[:, :, 3] > 200).tolist(), 'twinkle never changes the silhouette')
            self.assertGreater(len(np.unique(base[base[:, :, 3] > 128, :3], axis=0)), 100)

    def test_cola_pickup_matches_original_size_and_bottom_baseline(self):
        if 'pickups' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated pickups are not installed')
        with Image.open(ROOT / 'web/assets/sprites/ITEMS.png') as image:
            original = np.array(image.convert('RGBA'))[:, 8 * 16:9 * 16]
        entry = self.entries['sprite:ITEMS']
        with Image.open(ROOT / 'web' / entry['sheet']) as image:
            atlas = np.array(image.convert('RGBA'))
        original_y, original_x = np.where(original[:, :, 3] > 128)
        frame = atlas[:, 8 * 64:9 * 64]
        remastered_y, remastered_x = np.where(frame[:, :, 3] > 128)
        original_size = (original_x.max() + 1 - original_x.min(), original_y.max() + 1 - original_y.min())
        remastered_size = ((remastered_x.max() + 1 - remastered_x.min()) / 4,
                           (remastered_y.max() + 1 - remastered_y.min()) / 4)
        self.assertAlmostEqual(remastered_size[0], original_size[0], delta=.5)
        self.assertAlmostEqual(remastered_size[1], original_size[1], delta=.25)
        self.assertLessEqual(abs(remastered_x.min() + remastered_x.max() + 1 - 64), 1, 'can stays horizontally centred')
        self.assertEqual(remastered_y.max() + 1, 64, 'can bottom touches the original 16px pickup baseline')

    def test_fireball_is_one_design_in_projectile_capacity_counter_and_hud(self):
        if 'pickups' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated pickups are not installed')
        glass = np.array([14, 28, 31], np.float32)
        def flat(rgba):
            a = rgba[:, :, 3:4] / 255.
            return np.rint(rgba[:, :, :3] * a + glass * (1 - a)).astype(np.uint8)
        with Image.open(ROOT / 'web/assets/remastered/sprites/FIREBALL.png') as image: ball = np.array(image.convert('RGBA'))
        with Image.open(ROOT / 'web/assets/remastered/sprites/FIREBALL_CAPACITY.png') as image: capacity = np.array(image.convert('RGBA'))
        with Image.open(ROOT / 'web/assets/remastered/sprites/ITEMS.png') as image: items = np.array(image.convert('RGBA'))
        self.assertFalse(np.array_equal(ball[:, :64], ball[:, 64:128]), 'two flicker frames')
        for n in range(10):
            projectile = ball[:, (n // 5) * 64:(n // 5 + 1) * 64][:, 16:48]
            counter = capacity[32:64, n * 64 + 16:n * 64 + 48]
            np.testing.assert_allclose(flat(projectile).astype(int), counter[:, :, :3].astype(int), atol=3, err_msg=f'capacity frame {n}')
        for digit in range(5):
            for bank in range(2):
                icon = items[32:64, (9 + digit + 16 * bank) * 64 + 16:(9 + digit + 16 * bank) * 64 + 48]
                expected = ball[:, bank * 64 + 16:bank * 64 + 48]
                np.testing.assert_allclose(icon[:, :, 3].astype(int), expected[:, :, 3].astype(int), atol=1)
                visible = expected[:, :, 3] > 8
                np.testing.assert_allclose(icon[visible, :3].astype(int), expected[visible, :3].astype(int), atol=2)
        import sys; sys.path.insert(0, str(ROOT / 'tools'))
        import forest_items
        with Image.open(ROOT / 'web/assets/remastered/sys/SYS003.png') as image: hud = np.array(image.convert('RGBA'))
        icon = hud[55 * 4:55 * 4 + 56, 231 * 4:231 * 4 + 56]
        np.testing.assert_allclose(flat(forest_items.fireball_frame(56, 0)).astype(int), icon[:, :, :3].astype(int), atol=1)

    def test_hud_shield_is_exactly_the_pickup_shield(self):
        if 'pickups' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated pickups are not installed')
        with Image.open(ROOT / 'web/assets/remastered/sprites/ITEMS.png') as image: items = np.array(image.convert('RGBA'))
        with Image.open(ROOT / 'web/assets/remastered/sys/SYS003.png') as image: hud = np.array(image.convert('RGBA'))
        shield = items[:, 14 * 64:15 * 64]
        yy, xx = np.where(shield[:, :, 3] > 16); crop = shield[yy.min():yy.max() + 1, xx.min():xx.max() + 1]
        h, w = crop.shape[:2]
        top, left = 83 * 4 + (56 - h) // 2, 231 * 4 + (56 - w) // 2
        region = hud[top:top + h, left:left + w, :3].astype(np.float32); a = crop[:, :, 3:4] / 255.
        expected = crop[:, :, :3] * a + np.array([14, 28, 31], np.float32) * (1 - a)
        np.testing.assert_allclose(region, expected, atol=1.5)
        self.assertGreater(float((crop[:, :, 3] > 200).mean()), .5)
        with Image.open(ROOT / 'web/assets/remastered/hud/item_shield.png') as image: inventory = np.array(image.convert('RGBA'))
        self.assertGreater(float((inventory[:, :, 3] > 200).mean()), .4)

    def test_birds_follow_original_enemy_bank_directions(self):
        if 'birds' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated birds are not installed')
        for name in ('BIRD', 'BIRD2'):
            with Image.open(ROOT / f'web/assets/remastered/sprites/{name}.png') as image:
                atlas = np.array(image.convert('RGBA'))
            yy, xx = np.mgrid[:64, :64]
            color_frame = atlas[:, :64]
            if name == 'BIRD':
                original_color = (color_frame[:, :, 2] > color_frame[:, :, 0] * 1.4) & (color_frame[:, :, 2] > color_frame[:, :, 1] * 1.25)
            else:
                original_color = (color_frame[:, :, 0] > color_frame[:, :, 1] * 1.7) & (color_frame[:, :, 0] > color_frame[:, :, 2] * 1.7)
            self.assertTrue(np.any(original_color & (color_frame[:, :, 3] > 128)), f'{name} keeps its Original-mode color')
            for n in range(3):
                left, right = atlas[:, n * 64:(n + 1) * 64], atlas[:, (n + 3) * 64:(n + 4) * 64]
                np.testing.assert_array_equal(left, right[:, ::-1])
                for frame, faces_right in ((left, False), (right, True)):
                    gold = (frame[:, :, 0] > 130) & (frame[:, :, 1] > 80) & (frame[:, :, 2] < 100) & (frame[:, :, 3] > 128) & (yy < 42)
                    self.assertTrue(gold.any())
                    self.assertEqual(float(xx[gold].mean()) > 32, faces_right, name)

    def test_non_forest_specific_terrain_is_not_redesigned(self):
        with Image.open(ROOT / 'web/assets/tiles/FOREST.png') as image:
            forest = np.array(image.convert('RGBA'))
        info = json.loads((ROOT / 'web/assets/tiles/FOREST.json').read_text())
        shared = {forest[n // info['cols'] * 16:n // info['cols'] * 16 + 16,
                         n % info['cols'] * 16:n % info['cols'] * 16 + 16].tobytes() for n in range(info['tileCount'])}
        checked = 0
        for area in ('LAKE', 'SPACE', 'BASE', 'CAVE', 'SHED', 'CASTLE', 'COMP'):
            info = json.loads((ROOT / f'web/assets/tiles/{area}.json').read_text())
            with Image.open(ROOT / f'web/assets/tiles/{area}.png') as image:
                original = np.array(image.convert('RGBA'))
            with Image.open(ROOT / f'web/assets/remastered/tiles/{area}.png') as image:
                hd = np.array(image.convert('RGBA'))
            for n in range(info['tileCount']):
                x, y = n % info['cols'] * 16, n // info['cols'] * 16
                source = original[y:y + 16, x:x + 16]
                if source.tobytes() in shared: continue
                np.testing.assert_array_equal(hd[y * 4:(y + 16) * 4, x * 4:(x + 16) * 4], comic_frame(source))
                checked += 1
        self.assertGreater(checked, 300)

    def test_sky_star_tiles_remain_small_stars_not_floating_foreground_props(self):
        if 'forest' not in self.pack.get('illustration', {}).get('groups', []):
            self.skipTest('Local illustrated terrain is not installed')
        with Image.open(ROOT / 'web/assets/remastered/tiles/FOREST.png') as image:
            atlas = np.array(image.convert('RGBA'))
        for n in (61, 62):
            x, y = n % 16 * 64, n // 16 * 64
            tile = atlas[y:y + 64, x:x + 64]
            marks = np.any(tile[:, :, :3] != [12, 13, 25], axis=2)
            self.assertGreater(int(marks.sum()), 5)
            self.assertLess(int(marks.sum()), 100)


if __name__ == '__main__':
    unittest.main()
