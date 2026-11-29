"""SHED (stone storeroom with toy cubes): painted-collision material, doors, painted tower tops, pits."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import painted_collision as PC
import remastered_scenes as RS


def px(color):
    return np.array([[(*color, 255)]], np.uint8)


class MaterialTests(unittest.TestCase):
    def test_cream_stone_and_saturated_toy_cubes_are_solid_material(self):
        for name, color in {'lit stone': (228, 212, 168), 'shaded stone': (180, 160, 118), 'red cube': (215, 35, 30),
                            'dark red bevel': (140, 15, 15), 'blue cube': (25, 70, 225), 'green cube': (45, 190, 50),
                            'magenta cube': (215, 40, 190), 'cyan cube': (30, 190, 210)}.items():
            self.assertTrue(PC.shed_material(px(color))[0, 0], name)

    def test_wall_window_vistas_frames_and_pits_are_not_material(self):
        for name, color in {'dark wall': (28, 36, 46), 'wall highlight': (60, 70, 82), 'window sky': (112, 179, 217),
                            'pale sky': (160, 200, 235), 'cloud': (236, 238, 240), 'muted window water': (55, 100, 130),
                            'mountain': (110, 115, 140), 'pine': (40, 90, 55), 'metal frame': (80, 82, 88), 'black pit': (0, 0, 0)}.items():
            self.assertFalse(PC.shed_material(px(color))[0, 0], name)


class HeadroomTests(unittest.TestCase):
    def test_a_ceiling_a_few_pixels_too_low_is_raised_to_leave_the_hero_32_px(self):
        rects = [[0., 48.25, 100., 19.5, 'ground'], [10., 98., 80., 14., 'ground']]       # 30.25 px between them
        PC.ensure_headroom(rects)
        self.assertAlmostEqual(rects[1][1] - (rects[0][1] + rects[0][3]), 32.0, places=1)
        self.assertEqual(rects[1], [10., 98., 80., 14., 'ground'], 'the floor is not moved')

    def test_roomy_and_tight_gaps_are_left_alone(self):
        for gap in (40., 33., 12., 20.):                                  # roomy, fits, a real low ledge, much too low
            rects = [[0., 0., 100., 16., 'ground'], [0., 16. + gap, 100., 16., 'ground']]
            before = [list(r) for r in rects]; PC.ensure_headroom(rects)
            self.assertEqual(rects, before, f'gap {gap}')

    def test_ceiling_and_floor_that_do_not_face_each_other_are_ignored(self):
        rects = [[0., 0., 100., 20., 'ground'], [200., 50., 80., 14., 'ground']]       # 30 px gap but no x overlap
        before = [list(r) for r in rects]; PC.ensure_headroom(rects); self.assertEqual(rects, before)


class GuideTests(unittest.TestCase):
    def test_pits_in_the_floor_row_are_pure_black_in_the_guide(self):
        if not (ROOT / 'web/assets/levels/SHED.json').exists(): self.skipTest('assets not exported')
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory, patch.dict(RS.AREA_ART, {'SHED': Path(directory)}):
            RS.write_guides('SHED')
            level = json.loads((ROOT / 'web/assets/levels/SHED.json').read_text())
            tiles = json.loads((ROOT / 'web/assets/tiles/SHED.json').read_text())
            for index, strip in enumerate(level['strips']):
                guide = np.array(Image.open(Path(directory) / f'SHED_{index}_original.png').convert('RGB'))
                for column in range(level['w']):
                    cell = guide[144:160, column * 16:column * 16 + 16]
                    if tiles['solid'][strip[9 * level['w'] + column]]: self.assertFalse((cell == 0).all(), f'strip {index} column {column}')
                    else: self.assertTrue((cell == 0).all(), f'strip {index} column {column}: pit is not black')


@unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists()
                     and (ROOT / 'local-art/remastered/shed_scene/SHED_0_painted_panels.png').exists(), 'SHED masters not installed')
class ExportedShedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        cls.scenes = {s['strip']: s for s in manifest['scenes'] if s['area'] == 'SHED'}
        cls.level = json.loads((ROOT / 'web/assets/levels/SHED.json').read_text())
        cls.tiles = json.loads((ROOT / 'web/assets/tiles/SHED.json').read_text())

    def covered(self, index, x, y):
        return any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in self.scenes[index]['collision']['solids'])

    def test_all_strips_and_all_four_doors_are_measured(self):
        self.assertEqual(sorted(self.scenes), [0, 1, 2])
        self.assertEqual([len(self.scenes[i]['collision']['doors']) for i in range(3)], [1, 1, 2])

    def test_every_map_solid_cell_and_the_pits_follow_the_tile_map(self):
        for index in self.scenes:
            solid = np.array(self.tiles['solid'], bool)[np.array(self.level['strips'][index]).reshape(10, 128)]
            opened = [(r, c) for r in range(10) for c in range(128)
                      if solid[r, c] and r > 0 and solid[r - 1, c] and not self.covered(index, c * 16 + 8, r * 16 + 8)]
            self.assertEqual(opened, [], f'strip {index}: stacked solid cells without collision')
            pits = [c for c in range(128) if not solid[9, c] and self.covered(index, c * 16 + 8, 9 * 16 + 8)]
            self.assertLessEqual(len(pits), 3, f'strip {index}: pit columns became solid: {pits}')

    def test_window_vistas_add_no_collision_and_only_strip_0_towers_gain_painted_cells(self):
        # Saturated painted water can pass the cube colour test, so the real windows are checked on the export:
        # cells the tile map calls scenery may only be solid where the painter really added a cube (strip 0 towers).
        extra = {}
        for index in self.scenes:
            solid = np.array(self.tiles['solid'], bool)[np.array(self.level['strips'][index]).reshape(10, 128)]
            extra[index] = [(r, c) for r in range(10) for c in range(128)
                            if not solid[r, c] and self.covered(index, c * 16 + 8, r * 16 + 8)]
        self.assertLessEqual(len(extra[1]), 3, extra[1]); self.assertLessEqual(len(extra[2]), 5, extra[2])
        self.assertTrue(10 <= len(extra[0]) <= 45, f'strip 0 tower tops: {len(extra[0])}')

    def test_every_door_has_headroom_for_the_hero(self):
        # The 32 px hero must fit between the ceiling and the sill at every measured door (the chamber in strip 2).
        for index, scene in self.scenes.items():
            for door in scene['collision']['doors']:
                x, sill = door['x'] + door['w'] / 2, door['sill']
                ceilings = [r[1] + r[3] for r in scene['collision']['solids']
                            if r[0] <= x < r[0] + r[2] and r[1] + r[3] <= sill + .01 and r[1] + r[3] > sill - 50]
                if ceilings: self.assertLessEqual(max(ceilings), sill - 32 + .01, f'strip {index} door {door["slot"]}: ceiling {max(ceilings)} sill {sill}')

    def test_cubes_painted_above_the_original_tower_tops_are_solid(self):
        # Strip 0: the painter added a cube on top of the tallest tower (cell row 2, column 94).
        self.assertTrue(self.covered(0, 94 * 16 + 8, 2 * 16 + 8))


if __name__ == '__main__':
    unittest.main()
