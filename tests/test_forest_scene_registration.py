"""Painted obstacles agree with standing planes without pasted map overlays."""
import copy
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from forest_scene_registration import ledge_bounds, register_ledges, register_wood, wood_components, wood_pixels
from remastered_scenes import footholds, overlay_base_damage
from remastered_scenes import assemble_panels
from export_remastered_assets import resample
from painted_collision import measure_wood


class PaintedObstacleTests(unittest.TestCase):
    def test_split_branch_and_stem_caps_move_to_exact_supports_not_through_boots(self):
        grid = np.zeros((10, 128), int)
        grid[6:, 38] = [71, 72, 73, 75]; grid[8, 37] = 69; grid[7, 39] = 70
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}
        unchanged = copy.deepcopy(level)
        scene = np.full((640, 8192, 4), [3, 16, 45, 255], np.uint8)
        scene[88 * 4:, 610 * 4:626 * 4] = [190, 110, 40, 255]
        scene[116 * 4:124 * 4, 594 * 4:610 * 4] = [190, 110, 40, 255]
        scene[126 * 4:134 * 4, 594 * 4:610 * 4] = [190, 110, 40, 255]
        scene[104 * 4:112 * 4, 626 * 4:640 * 4] = [190, 110, 40, 255]
        scene[86 * 4:88 * 4, 610 * 4:626 * 4] = [5, 8, 15, 255]
        snapshot = scene.copy()
        result, records = register_wood(scene, level, 0)
        self.assertEqual(len(records), 1)
        for x, top in ((592, 128), (608, 96), (624, 112)):
            above = result[(top - 4) * 4:top * 4, (x + 3) * 4:(x + 13) * 4, :3]
            cap = result[top * 4:(top + 3) * 4, (x + 3) * 4:(x + 13) * 4, :3]
            self.assertFalse(wood_pixels(above).any(), f'No wood through legs above {x}/{top}')
            self.assertTrue(wood_pixels(cap).any(), f'Visible supporting branch at {x}/{top}')
        np.testing.assert_array_equal(scene, snapshot); self.assertEqual(level, unchanged)
        np.testing.assert_array_equal(result[:, :500 * 4], scene[:, :500 * 4])

    def test_ledge_registration_moves_existing_painting_without_flat_bar_stamps(self):
        scene = np.full((256, 512, 4), [80, 85, 90, 255], np.uint8)
        scene[12 * 4:18 * 4, 35 * 4:63 * 4] = [190, 175, 150, 255]
        scene[18 * 4:20 * 4, 35 * 4:63 * 4] = [30, 30, 30, 255]
        snapshot = scene.copy(); result, records = register_ledges(scene, [(32, 16, 32)])
        self.assertEqual(len(records), 1)
        self.assertGreater(int(result[18 * 4, 48 * 4, 0]), 150, 'painted face at its registered position')
        self.assertLess(int(result[13 * 4, 48 * 4, 0]), 130, 'old too-high face has moved away')
        np.testing.assert_array_equal(scene, snapshot)
        np.testing.assert_array_equal(result[:, :16 * 4], scene[:, :16 * 4])


class ExportedObstacleTests(unittest.TestCase):
    def test_all_active_scene_pixels_match_the_unwarped_paintings(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        if not manifest['scenes']: self.skipTest('No local scene masters')
        for entry in manifest['scenes']:
            strip, area = entry['strip'], entry['area']
            folder = {'FOREST': 'forest_scene', 'LAKE': 'lake_scene', 'SPACE': 'space_scene', 'BASE': 'base_scene', 'CAVE': 'cave_scene', 'SHED': 'shed_scene', 'CASTLE': 'castle_scene', 'COMP': 'comp_scene'}[area]
            with Image.open(ROOT / 'web' / entry['sheet']) as image: art = np.array(image.convert('RGBA'))
            with Image.open(ROOT / f'local-art/remastered/{folder}/{area}_{strip}_painted_panels.png') as image:
                master = np.array(image.convert('RGBA'))
            expected, _ = assemble_panels(master, resample, strip, area)
            if area == 'BASE':
                level = json.loads((ROOT / 'web/assets/levels/BASE.json').read_text())
                atlas = np.array(Image.open(ROOT / 'web/assets/tiles/BASE.png').convert('RGBA'))
                expected = overlay_base_damage(expected, level, atlas, strip)
            np.testing.assert_array_equal(art, expected, f'No local warps, sky repairs, portal cuts or copied edge bands in strip {strip}')

    def test_collision_follows_painted_obstacles_instead_of_moving_them_to_old_tiles(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        level = json.loads((ROOT / 'web/assets/levels/FOREST.json').read_text())
        supports = 0
        for entry in manifest['scenes']:
            strip = entry['strip']
            if strip == 0 or entry['area'] != 'FOREST': continue
            with Image.open(ROOT / 'web' / entry['sheet']) as image: art = np.array(image.convert('RGBA'))
            grid = np.array(level['strips'][strip]).reshape(10, 128)
            expected = [[round(float(v), 2) for v in r[:4]] + ['wood'] for r in measure_wood(art, grid)]
            actual = [r for r in entry['collision']['solids'] if r[4] == 'wood']
            self.assertEqual(actual, expected)
            supports += len(actual)
        if not supports: self.skipTest('No local Forest obstacle paintings installed')
        self.assertGreaterEqual(supports, 5)


if __name__ == '__main__':
    unittest.main()
