"""Small Forest boulders use collision slices that follow the painted silhouette."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from painted_collision import measure_rocks


def covered(rects, x, y):
    return any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in rects)


class RockContourTests(unittest.TestCase):
    def test_collision_contour_tapers_with_a_rounded_stone_not_its_bounding_box(self):
        grid = np.zeros((10, 128), int)
        grid[8, 20] = 82
        scene = np.zeros((640, 8192, 4), np.uint8)
        scene[:, :] = (8, 14, 28, 255)
        # A painted boulder whose top is narrow, shoulders widen, and foot sits in the grass.
        image = Image.fromarray(scene)
        draw = ImageDraw.Draw(image)
        draw.polygon([(328 * 4, 122 * 4), (320 * 4, 126 * 4), (316 * 4, 134 * 4),
                      (318 * 4, 142 * 4), (338 * 4, 142 * 4), (340 * 4, 134 * 4),
                      (336 * 4, 126 * 4)], fill=(140, 145, 150, 255))
        source = np.array(image)
        snapshot = source.copy()

        rects = measure_rocks(source, grid)

        self.assertGreaterEqual(len(rects), 6, 'the silhouette is retained as short contour slices')
        self.assertFalse(covered(rects, 316, 123), 'empty corner above the stone shoulder is passable')
        self.assertTrue(covered(rects, 328, 127), 'stone center is solid')
        self.assertTrue(covered(rects, 318, 137), 'the lower shoulder follows the visible stone')
        widths = [r[2] for r in rects]
        self.assertLess(min(widths), max(widths), 'the collision widens with the rounded stone')
        np.testing.assert_array_equal(source, snapshot, 'collision measurement does not repaint the scene')

    @unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists(), 'Remastered pack not exported')
    def test_exported_forest_rock_does_not_collide_at_an_empty_top_corner(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        scene = next(s for s in manifest['scenes'] if s['area'] == 'FOREST' and s['strip'] == 0)
        rocks = [r for r in scene['collision']['solids'] if r[4] == 'rock']
        self.assertGreaterEqual(len(rocks), 20, 'rounded boulders have multiple silhouette slices')
        self.assertFalse(covered(rocks, 1145, 127), 'empty upper-left corner of the first boulder is passable')
        self.assertTrue(covered(rocks, 1165, 134), 'the boulders interior remains solid')


if __name__ == '__main__':
    unittest.main()
