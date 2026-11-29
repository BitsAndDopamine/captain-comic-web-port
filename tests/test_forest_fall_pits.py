"""Original bottomless Forest gaps stay passable in Remastered collision."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from painted_collision import clip_ground_to_original_floor


def covers(rects, x, y, kind='ground'):
    return any(r[4] == kind and r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in rects)


class ForestPitCollisionTests(unittest.TestCase):
    def test_measured_grass_is_cut_at_bottomless_map_cells_but_other_shapes_survive(self):
        grid = np.full((10, 128), 76)
        grid[9, 53:64] = 0                    # Forest 0's 11-cell fall shaft below the stone mound
        solid = [False] * 77; solid[76] = True
        measured = [[0., 139.75, 2048., 20.25, 'ground'],
                    [900., 112., 16., 8., 'ledge'], [900., 120., 16., 24., 'wood']]

        result = clip_ground_to_original_floor(measured, grid, solid)

        self.assertTrue(covers(result, 800, 150), 'left grassy island remains supported')
        self.assertFalse(covers(result, 900, 150), 'original bottomless shaft is open')
        self.assertTrue(covers(result, 1100, 150), 'right grassy island remains supported')
        self.assertTrue(covers(result, 900, 115, 'ledge'), 'explicit foreground ledge remains')
        self.assertTrue(covers(result, 900, 125, 'wood'), 'explicit foreground wood remains')

    @unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists(), 'Remastered pack not exported')
    def test_exported_forest_zero_keeps_the_original_ruined_wall_fall_pit(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        scene = next(s for s in manifest['scenes'] if s['area'] == 'FOREST' and s['strip'] == 0)
        level = json.loads((ROOT / 'web/assets/levels/FOREST.json').read_text())
        tiles = json.loads((ROOT / 'web/assets/tiles/FOREST.json').read_text())
        grid = np.array(level['strips'][0]).reshape(10, 128)
        solid = np.array(tiles['solid'], bool)
        self.assertTrue(np.all(~solid[grid[9, 53:64]]), 'original map marks columns 53..63 as open at the bottom')

        rects = scene['collision']['solids']
        self.assertFalse(covers(rects, 900, 150), 'the remastered grass must not support the hero in this pit')
        self.assertTrue(covers(rects, 800, 150), 'nearby ground on the left is still solid')
        self.assertTrue(covers(rects, 1100, 150), 'nearby ground on the right is still solid')

    @unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists(), 'Remastered pack not exported')
    def test_no_painted_grass_floor_closes_an_original_open_bottom_cell_in_any_forest_strip(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        levels = json.loads((ROOT / 'web/assets/levels/FOREST.json').read_text())
        tiles = json.loads((ROOT / 'web/assets/tiles/FOREST.json').read_text())
        solid = np.array(tiles['solid'], bool)
        for strip in range(3):
            scene = next(s for s in manifest['scenes'] if s['area'] == 'FOREST' and s['strip'] == strip)
            grid = np.array(levels['strips'][strip]).reshape(10, 128)
            for col in np.flatnonzero(~solid[grid[-1]]):
                self.assertFalse(covers(scene['collision']['solids'], col * 16 + 8, 150),
                                 f'FOREST {strip}, bottom-open column {col} must remain a fall-through')


if __name__ == '__main__':
    unittest.main()
