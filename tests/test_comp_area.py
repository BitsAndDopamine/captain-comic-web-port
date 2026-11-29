"""COMP (inside a computer): painted-collision material, picture-first pruning, doors, grass meadow."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import painted_collision as PC


def px(color):
    return np.array([[(*color, 255)]], np.uint8)


class MaterialTests(unittest.TestCase):
    def test_chrome_coils_caps_and_grass_are_solid_material(self):
        for name, color in {'chrome': (205, 210, 215), 'shaded chrome': (130, 135, 140), 'ribbed groove': (68, 70, 75), 'copper coil': (205, 55, 40),
                            'blue cap': (40, 95, 210), 'grass': (85, 200, 60)}.items():
            self.assertTrue(PC.comp_material(px(color))[0, 0], name)

    def test_board_traces_dim_scenery_and_voids_are_not_material(self):
        for name, color in {'near-black board': (8, 14, 14), 'maroon board': (60, 18, 20), 'hex trace': (125, 25, 25),
                            'solder pad': (30, 45, 42), 'black hatch': (0, 0, 0),
                            'wooden fence plank': (150, 95, 45), 'soil': (125, 80, 40)}.items():
            self.assertFalse(PC.comp_material(px(color))[0, 0], name)


class WideDoorSearchTests(unittest.TestCase):
    def scene(self):
        scene = np.zeros((640, 8192, 4), np.uint8); scene[:, :] = (8, 14, 14, 255)        # near-black board: dark at the usual threshold
        scene[60 * 4:140 * 4, 20 * 4:100 * 4, :3] = (110, 112, 125)                        # a brick cottage
        scene[92 * 4:126 * 4, 50 * 4:77 * 4, :3] = (0, 0, 0)                                # pure-black doorway, ~18 px above its record
        return scene

    def test_a_painted_doorway_displaced_from_its_record_is_found_by_the_wide_search(self):
        record = {'slot': 0, 'x': 48, 'y': 112}
        door = PC.measure_door(self.scene(), record, [[0., 126., 200., 20., 'ground']], lake=True, double=True, search=30, dark_max=12)
        self.assertIsNotNone(door)
        opening = door['door']
        self.assertAlmostEqual(opening['x'], 50, delta=1); self.assertAlmostEqual(opening['w'], 27, delta=1.5)
        self.assertAlmostEqual(opening['y'], 92, delta=1); self.assertAlmostEqual(opening['sill'], 126, delta=1)

    def test_the_usual_narrow_search_cannot_find_it_and_a_scene_without_a_doorway_finds_nothing(self):
        record = {'slot': 0, 'x': 48, 'y': 112}
        narrow = PC.measure_door(self.scene(), record, [[0., 126., 200., 20., 'ground']], lake=True, double=True, dark_max=12)
        self.assertTrue(narrow is None or abs(narrow['door']['y'] - 92) > 5, 'the 32 px record box misses most of the displaced doorway')
        blank = np.zeros((640, 8192, 4), np.uint8); blank[:, :] = (8, 14, 14, 255)
        self.assertIsNone(PC.measure_door(blank, record, [], lake=True, double=True, search=30, dark_max=12))


class PruneTests(unittest.TestCase):
    def setup(self):
        grid = np.zeros((10, 128), int); grid[2:7, 20] = 30; grid[8, 40] = 30          # a 5-cell pipe and a stray solid cell
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}; tiles = {'solid': [int(i >= 30) for i in range(56)]}
        scene = np.zeros((640, 8192, 4), np.uint8); scene[:, :] = (8, 14, 14, 255)
        scene[2 * 64:5 * 64, 20 * 64 + 8:21 * 64 - 8, :3] = (205, 210, 215)              # the painter drew the pipe only 3 cells tall
        return level, tiles, scene

    def test_a_solid_map_cell_with_nothing_painted_is_dropped_when_the_picture_wins(self):
        level, tiles, scene = self.setup()
        covered = lambda c, x, y: any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in c['solids'])
        plain = PC.derive_lake_collision(scene, level, tiles, 0, 'COMP', PC.comp_material, .7, 3, fill_mass=True)
        pruned = PC.derive_lake_collision(scene, level, tiles, 0, 'COMP', PC.comp_material, .7, 3, fill_mass=True, prune=.25)
        self.assertTrue(covered(plain, 20 * 16 + 8, 6 * 16 + 8), 'without pruning the unpainted pipe end stays solid')
        self.assertFalse(covered(pruned, 20 * 16 + 8, 6 * 16 + 8), 'pruned: no invisible solid under the shorter pipe')
        self.assertFalse(covered(pruned, 40 * 16 + 8, 8 * 16 + 8), 'a stray solid cell with no painting is dropped')
        self.assertTrue(covered(pruned, 20 * 16 + 8, 3 * 16 + 8), 'the painted pipe stays solid')


@unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists()
                     and (ROOT / 'local-art/remastered/comp_scene/COMP_0_painted_panels.png').exists(), 'COMP masters not installed')
class ExportedCompTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        cls.scenes = {s['strip']: s for s in manifest['scenes'] if s['area'] == 'COMP'}

    def covered(self, index, x, y):
        return any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in self.scenes[index]['collision']['solids'])

    def test_all_strips_exported_with_the_two_original_doors(self):
        self.assertEqual(sorted(self.scenes), [0, 1, 2])
        self.assertEqual([len(self.scenes[i]['collision']['doors']) for i in range(3)], [1, 0, 1])

    def test_the_grass_meadow_at_the_end_of_strip_2_is_a_walkable_floor(self):
        # The painted turf runs along the right end of the strip (its top is the floor at y~128); the cottage door stands on it.
        for x in (1800, 1900, 1990):
            self.assertTrue(self.covered(2, x, 133), f'turf at x={x}')
        door = self.scenes[2]['collision']['doors'][0]
        self.assertGreater(door['x'], 1900); self.assertAlmostEqual(door['sill'], 128.25, delta=1.5, msg='the doorway stands on the turf')
        for y in (60, 90, 110):          # the cottage bricks are scenery: no wall in front of the door
            self.assertFalse(self.covered(2, 1925, y), f'cottage left of the door is walk-through at y={y}')

    def test_pipes_are_thin_platforms_not_filled_walls(self):
        # Between two horizontal pipes of the maze in strip 0 the board is open air.
        rects = self.scenes[0]['collision']['solids']
        self.assertGreater(len(rects), 80)
        tall = [r for r in rects if r[2] > 100 and r[3] > 40]
        self.assertLessEqual(len(tall), 12, 'few big solid masses (the chrome plate blocks only)')


if __name__ == '__main__':
    unittest.main()
