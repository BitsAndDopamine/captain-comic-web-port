"""CASTLE (night castle halls): painted-collision material, doors, oak shelves, pits in the guide."""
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
    def test_silver_granite_and_bright_oak_are_solid_material(self):
        for name, color in {'lit granite': (200, 200, 205), 'shaded granite': (140, 142, 148), 'oak top': (235, 140, 40),
                            'oak plank': (205, 100, 30), 'oak trim': (190, 85, 25)}.items():
            self.assertTrue(PC.castle_material(px(color))[0, 0], name)

    def test_wall_windows_mahogany_pots_and_pits_are_not_material(self):
        for name, color in {'dark wall': (32, 38, 50), 'wall highlight': (70, 78, 92), 'night window': (15, 25, 90),
                            'ivy': (40, 110, 50), 'dark mahogany': (95, 50, 30), 'clay pot': (190, 60, 50),
                            'torch flame glow': (60, 45, 30), 'black pit': (0, 0, 0)}.items():
            self.assertFalse(PC.castle_material(px(color))[0, 0], name)


class GuideTests(unittest.TestCase):
    def test_pits_in_the_floor_row_are_pure_black_in_the_guide(self):
        if not (ROOT / 'web/assets/levels/CASTLE.json').exists(): self.skipTest('assets not exported')
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory, patch.dict(RS.AREA_ART, {'CASTLE': Path(directory)}):
            RS.write_guides('CASTLE')
            level = json.loads((ROOT / 'web/assets/levels/CASTLE.json').read_text())
            tiles = json.loads((ROOT / 'web/assets/tiles/CASTLE.json').read_text())
            for index, strip in enumerate(level['strips']):
                guide = np.array(Image.open(Path(directory) / f'CASTLE_{index}_original.png').convert('RGB'))
                for column in range(level['w']):
                    cell = guide[144:160, column * 16:column * 16 + 16]
                    if tiles['solid'][strip[9 * level['w'] + column]]: self.assertFalse((cell == 0).all(), f'strip {index} column {column}')
                    else: self.assertTrue((cell == 0).all(), f'strip {index} column {column}: pit is not black')


@unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists()
                     and (ROOT / 'local-art/remastered/castle_scene/CASTLE_0_painted_panels.png').exists(), 'CASTLE masters not installed')
class ExportedCastleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        cls.scenes = {s['strip']: s for s in manifest['scenes'] if s['area'] == 'CASTLE'}
        cls.level = json.loads((ROOT / 'web/assets/levels/CASTLE.json').read_text())
        cls.tiles = json.loads((ROOT / 'web/assets/tiles/CASTLE.json').read_text())

    def covered(self, index, x, y):
        return any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in self.scenes[index]['collision']['solids'])

    def test_all_strips_and_all_seven_doors_are_measured(self):
        self.assertEqual(sorted(self.scenes), [0, 1, 2])
        self.assertEqual([len(self.scenes[i]['collision']['doors']) for i in range(3)], [3, 2, 2])

    def test_pits_stay_open_and_floors_stay_solid(self):
        for index in self.scenes:
            solid = np.array(self.tiles['solid'], bool)[np.array(self.level['strips'][index]).reshape(10, 128)]
            pits = [c for c in range(128) if not solid[9, c] and self.covered(index, c * 16 + 8, 9 * 16 + 8)]
            floor = [c for c in range(128) if solid[9, c] and not self.covered(index, c * 16 + 8, 9 * 16 + 12)]
            self.assertLessEqual(len(pits), 3, f'strip {index}: pit columns became solid: {pits}')
            self.assertLessEqual(len(floor), 3, f'strip {index}: floor columns without collision: {floor}')

    def test_oak_shelves_are_thin_platforms_you_can_stand_on(self):
        # Strip 1 has a gallery running the length of its middle panel; it must be a thin solid rectangle, not a wall.
        galleries = [r for r in self.scenes[1]['collision']['solids'] if r[2] >= 400 and 8 <= r[3] <= 20 and 40 < r[1] < 150]
        self.assertTrue(galleries, 'long oak galleries are measured')

    def test_every_door_has_headroom_for_the_hero(self):
        for index, scene in self.scenes.items():
            for door in scene['collision']['doors']:
                x, sill = door['x'] + door['w'] / 2, door['sill']
                ceilings = [r[1] + r[3] for r in scene['collision']['solids']
                            if r[0] <= x < r[0] + r[2] and r[1] + r[3] <= sill + .01 and r[1] + r[3] > sill - 50]
                if ceilings: self.assertLessEqual(max(ceilings), sill - 32 + .01, f'strip {index} door {door["slot"]}')


if __name__ == '__main__':
    unittest.main()
