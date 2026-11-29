"""Art-first collision export never edits or forces pixels to the DOS grid."""
import copy
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from painted_collision import derive_collision, measure_ground


class PaintedCollisionTests(unittest.TestCase):
    def test_painted_earth_is_solid_but_visible_pit_is_not_bridged(self):
        art = np.full((640, 512, 4), [3, 16, 45, 255], np.uint8)
        art[550:600] = [40, 150, 30, 255]; art[600:] = [130, 80, 25, 255]
        art[512:, 48 * 4:64 * 4] = [3, 16, 45, 255]
        snapshot = art.copy(); rects = measure_ground(art)
        self.assertEqual(len(rects), 2)
        for x in (16, 80): self.assertTrue(any(a <= x < a + w for a, b, w, h, kind in rects))
        self.assertFalse(any(a <= 56 < a + w for a, b, w, h, kind in rects))
        self.assertTrue(all(abs(r[1] - 137.5) <= 1 for r in rects))
        np.testing.assert_array_equal(art, snapshot)

    def test_sparse_tall_grass_does_not_lift_the_walkable_lawn_surface(self):
        art = np.full((640, 512, 4), [3, 16, 45, 255], np.uint8)
        art[580:600] = [40, 150, 30, 255]
        art[540:580, :64] = [40, 150, 30, 255]  # isolated blades, 12.5% of the island
        art[600:] = [130, 80, 25, 255]

        rects = measure_ground(art)

        self.assertEqual(len(rects), 1)
        self.assertGreaterEqual(rects[0][1], 144.5)
        self.assertLessEqual(rects[0][1], 146)

    def test_original_map_does_not_create_an_invisible_floor_where_the_painting_has_none(self):
        grid = np.zeros((10, 128), int); grid[9] = 76
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()] * 2}
        tiles = {'solid': [int(i >= 55) for i in range(87)]}
        original = copy.deepcopy(level)
        art = np.full((640, 8192, 4), [3, 16, 45, 255], np.uint8)
        data = derive_collision(art, level, tiles, 1)
        self.assertEqual(data, {'version': 1, 'solids': [], 'doors': []})
        self.assertEqual(level, original)
        self.assertTrue(np.all(art == [3, 16, 45, 255]))


if __name__ == '__main__':
    unittest.main()
