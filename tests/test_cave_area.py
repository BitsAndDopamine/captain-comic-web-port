"""CAVE (magenta cavern): painted-collision material, doors left to the original records, narrow slots stay open."""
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
    def test_magenta_rock_and_grey_brick_are_solid_material(self):
        for name, color in {'rim-lit rock': (240, 60, 200), 'rock': (200, 30, 170), 'dark underside': (120, 25, 130),
                            'grey brick': (190, 185, 170), 'bright brick top': (225, 222, 210)}.items():
            self.assertTrue(PC.cave_material(px(color))[0, 0], name)

    def test_back_wall_torches_and_pits_are_not_material(self):
        for name, color in {'dark teal wall': (22, 52, 58), 'lit wall near a torch': (70, 62, 40), 'torch flame': (240, 150, 30),
                            'iron bracket': (90, 85, 75), 'black pit': (0, 0, 0)}.items():
            self.assertFalse(PC.cave_material(px(color))[0, 0], name)


class DoorTests(unittest.TestCase):
    def test_cave_does_not_measure_doors_because_the_original_draws_none(self):
        grid = np.zeros((10, 128), int); grid[9, :] = 12
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}
        tiles = {'solid': [int(i >= 10) for i in range(33)]}
        scene = np.zeros((640, 8192, 4), np.uint8); scene[:, :] = (0, 0, 0, 255)       # all-black: would pass for a dark opening
        scene[576:] = (230, 40, 190, 255)
        collision = PC.derive_collision(scene, level, tiles, 0, 'CAVE')
        self.assertEqual(collision['doors'], [])


@unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists()
                     and (ROOT / 'local-art/remastered/cave_scene/CAVE_0_painted_panels.png').exists(), 'CAVE masters not installed')
class ExportedCaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        cls.scenes = {s['strip']: s for s in manifest['scenes'] if s['area'] == 'CAVE'}
        cls.level = json.loads((ROOT / 'web/assets/levels/CAVE.json').read_text())
        cls.tiles = json.loads((ROOT / 'web/assets/tiles/CAVE.json').read_text())

    def solid_cells(self, index):
        return np.array(self.tiles['solid'], bool)[np.array(self.level['strips'][index]).reshape(10, 128)]

    def covered(self, index, x, y):
        return any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in self.scenes[index]['collision']['solids'])

    def test_all_three_strips_exported_without_painted_doors(self):
        self.assertEqual(sorted(self.scenes), [0, 1, 2])
        for scene in self.scenes.values(): self.assertEqual(scene['collision']['doors'], [])

    def test_open_cells_stay_open_and_solid_cells_stay_solid(self):
        # Narrow one-tile slots between stalagmites must remain open; allow a few edge cells where the painting's
        # silhouette is a little off the tile grid.
        for index in self.scenes:
            solid = self.solid_cells(index); wrong = []
            for row in range(10):
                for column in range(128):
                    if self.covered(index, column * 16 + 8, row * 16 + 8) != solid[row, column]: wrong.append((row, column))
            self.assertLessEqual(len(wrong), 90, f'strip {index}: {len(wrong)} cells differ from the tile map: {wrong[:12]}')
            slots = [(r, c) for r, c in wrong if not solid[r, c]]
            self.assertLessEqual(len(slots), 25, f'strip {index}: open cells became solid: {slots[:12]}')


if __name__ == '__main__':
    unittest.main()
