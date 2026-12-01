"""BASE (space station interior): painted-collision rules, double doors, pits in the guide."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import painted_collision as PC
import remastered_scenes as RS

CYAN, SLATE, SILVER = (20, 205, 225), (60, 78, 92), (170, 175, 180)


def paint(h=160, w=128, color=SLATE):
    scene = np.zeros((h * 4, w * 4, 4), np.uint8); scene[:, :] = (*color, 255)
    return scene


def fill(scene, x, y, w, h, color):
    scene[int(y * 4):int((y + h) * 4), int(x * 4):int((x + w) * 4), :3] = color


class MaterialTests(unittest.TestCase):
    def test_only_turquoise_metal_counts_as_solid_block(self):
        samples = {'cyan': CYAN, 'dark teal underside': (0, 150, 170)}
        for name, color in samples.items():
            self.assertTrue(PC.base_material(np.array([[(*color, 255)]], np.uint8))[0, 0], name)
        for name, color in {'bulkhead': SLATE, 'silver frame': SILVER, 'blue planet': (40, 110, 210), 'green planet': (60, 175, 70),
                            'red planet': (210, 70, 40), 'orange crystal': (230, 120, 50), 'black': (0, 0, 0)}.items():
            self.assertFalse(PC.base_material(np.array([[(*color, 255)]], np.uint8))[0, 0], name)


class BaseDamageTests(unittest.TestCase):
    def test_export_overlay_copies_original_cracks_rubble_and_broken_block_marks(self):
        level = json.loads((ROOT / 'web/assets/levels/BASE.json').read_text())
        atlas = np.array(Image.open(ROOT / 'web/assets/tiles/BASE.png').convert('RGBA'))
        base = np.full((640, 8192, 4), (30, 50, 60, 255), np.uint8)
        outputs = {i: RS.overlay_base_damage(base, level, atlas, i) for i in (0, 2)}
        for strip, row, col, tile_id in (
            (0, 1, 112, 29), (0, 2, 112, 30),  # the long crack above the broken wall
            (0, 3, 100, 32),                    # the passable fractured-wall rubble
            (0, 3, 99, 62),                      # original cracked cyan block
            (2, 1, 11, 29), (2, 2, 11, 30),
            (2, 3, 7, 32), (2, 3, 11, 33), (2, 3, 22, 63),
        ):
            grid = np.asarray(level['strips'][strip]).reshape(10, 128)
            self.assertEqual(grid[row, col], tile_id)
            out = outputs[strip]
            sx, sy = col * 64, row * 64
            tile = atlas[(tile_id // 16) * 16:(tile_id // 16 + 1) * 16,
                         (tile_id % 16) * 16:(tile_id % 16 + 1) * 16]
            if tile_id in (29, 30):
                black = np.all(tile[:, :, :3] == (0, 0, 0), axis=2)
                white = np.all(tile[:, :, :3] == (255, 255, 255), axis=2)
                padded = np.pad(black, 1)
                adjacent = (padded[:-2, :-2] | padded[:-2, 1:-1] | padded[:-2, 2:]
                            | padded[1:-1, :-2] | padded[1:-1, 2:]
                            | padded[2:, :-2] | padded[2:, 1:-1] | padded[2:, 2:])
                mask = black | (white & adjacent)
                if tile_id == 30: mask[12] = black[12]
            elif tile_id in (32, 33):
                mask = np.any(tile[:, :, :3] != (170, 170, 170), axis=2)
            else:
                intact_id = 60 if tile_id == 62 else 61
                intact = atlas[(intact_id // 16) * 16:(intact_id // 16 + 1) * 16,
                               (intact_id % 16) * 16:(intact_id % 16 + 1) * 16]
                mask = np.any(tile[:, :, :3] != intact[:, :, :3], axis=2)
            mask4 = np.repeat(np.repeat(mask, 4, axis=0), 4, axis=1)
            expected = np.repeat(np.repeat(tile, 4, axis=0), 4, axis=1)
            actual = out[sy:sy + 64, sx:sx + 64]
            np.testing.assert_array_equal(actual[mask4], expected[mask4])
            self.assertTrue(np.all(actual[~mask4] == (30, 50, 60, 255)), 'the painted background stays intact')

    def test_cyan_crumble_in_a_broken_base_wall_stays_passable(self):
        grid = np.zeros((10, 128), np.uint8)
        grid[3, 100] = 32   # Base0 x=1600,y=48: non-solid rubble below a wall crack.
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}
        tiles = {'solid': [int(i >= 60) for i in range(64)]}
        scene = paint(160, 2048)
        fill(scene, 100 * 16, 3 * 16, 16, 16, CYAN)
        collision = PC.derive_collision(scene, level, tiles, 0, 'BASE')
        self.assertFalse(any(x <= 100 * 16 < x + w and y <= 3 * 16 < y + h
                             for x, y, w, h, _ in collision['solids']),
                         'bright cyan rubble is decorative; its 16px opening remains traversable')


class DoorTests(unittest.TestCase):
    def double_door(self, x=40, y=50):
        scene = paint()
        fill(scene, x - 2, y - 2, 36, 36, SILVER)                       # frame
        fill(scene, x + 1, y + 1, 13, 29, (0, 0, 0)); fill(scene, x + 18, y + 1, 13, 29, (0, 0, 0))   # two dark leaves
        fill(scene, 0, y + 32, 128, 8, CYAN)                            # the floor under the door
        return scene

    def test_double_door_with_a_post_in_the_middle_is_measured_as_one_opening(self):
        scene = self.double_door()
        rects = [[0, 82, 128, 8, 'ground']]
        door = PC.measure_door(scene, {'slot': 7, 'x': 40, 'y': 50}, rects, lake=True, double=True)
        self.assertIsNotNone(door)
        opening = door['door']
        self.assertAlmostEqual(opening['x'], 41, delta=.5); self.assertAlmostEqual(opening['w'], 30, delta=1)
        self.assertAlmostEqual(opening['y'], 51, delta=.5)
        self.assertAlmostEqual(opening['h'], 29, delta=1, msg='visual panel ends at the aperture, before the sill/floor')
        self.assertEqual(opening['sill'], 82, 'the door stands on the floor block under it')
        self.assertTrue(opening['apertureMask']['rows'])
        self.assertIsNone(PC.measure_door(scene, {'slot': 7, 'x': 40, 'y': 50}, rects, lake=True, double=False),
                          'the single-opening search starts at the (silver) centre post and finds nothing')

    def test_a_door_on_the_strip_edge_does_not_crash(self):
        scene = paint()
        fill(scene, 0, 0, 32, 32, SILVER); fill(scene, 1, 1, 13, 29, (0, 0, 0)); fill(scene, 18, 1, 13, 29, (0, 0, 0))
        fill(scene, 0, 32, 128, 8, CYAN)
        door = PC.measure_door(scene, {'slot': 2, 'x': 0, 'y': 0}, [[0, 32, 128, 8, 'ground']], lake=True, double=True)
        self.assertIsNotNone(door); self.assertGreaterEqual(door['door']['x'], 0)
        self.assertIsNone(PC.measure_door(paint(), {'slot': 2, 'x': 0, 'y': 0}, [], lake=True, double=True), 'no opening painted')

        stairs = PC.measure_door(scene, {'slot': 2, 'x': 0, 'y': 0}, [[0, 80, 128, 80, 'ground']], double=True)['steps']
        self.assertTrue(stairs, 'a high edge door gets approach steps')
        self.assertTrue(all(x >= 0 and x + w <= 128 for x, _, w, _, _ in stairs),
                        'edge-door steps stay inside the painted scene')

    def test_round_arch_aperture_mask_preserves_the_arched_frame(self):
        scene = paint()
        for py in range(32 * 4, 72 * 4):
            logical_y = py / 4
            half = min(16, 8 + (logical_y - 32))
            x0, x1 = round((64 - half) * 4), round((64 + half) * 4)
            scene[py, x0:x1, :3] = 0

        result = PC.measure_door(scene, {'slot': 0, 'x': 48, 'y': 32}, [])

        self.assertIsNotNone(result)
        door = result['door']
        widths = [sum(stop - start for start, stop in row) for row in door['apertureMask']['rows']]
        self.assertLess(widths[0], max(widths), 'the aperture follows the arch instead of a square bounding box')
        self.assertAlmostEqual(door['h'], 40, delta=.25, msg='the rounded crown is included in the visual panel')
        self.assertAlmostEqual(door['h'], len(door['apertureMask']['rows']) / PC.SCALE, delta=.25)


class VisibleBlockTests(unittest.TestCase):
    def level(self):
        # 128 x 10 cells: a floor of solid tile 60 and two decorative (non-solid) tiles, 32 and 33.
        grid = np.zeros((10, 128), int); grid[9, :] = 60; grid[4, 20] = 32; grid[5, 40] = 33
        return {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}, {'solid': [int(i >= 60) for i in range(64)]}

    def test_a_decorative_cell_painted_as_a_cyan_block_becomes_solid_but_a_dull_one_does_not(self):
        level, tiles = self.level()
        wide = np.zeros((640, 8192, 4), np.uint8); wide[:, :] = (*SLATE, 255)    # a 4x scene of the whole strip
        wide[576:640] = (*CYAN, 255)                                             # the floor
        wide[256:320, 20 * 64:21 * 64, :3] = CYAN                                # decorative cell painted as a cyan block
        wide[320:384, 40 * 64:41 * 64, :3] = (50, 85, 95)                        # decorative cell painted as dull rubble
        with_visible = PC.derive_lake_collision(wide, level, tiles, 0, 'BASE', PC.base_material, .7, 3, visible=.35)
        without = PC.derive_lake_collision(wide, level, tiles, 0, 'BASE', PC.base_material, .7, 3)
        tops = lambda c: sorted((round(x), round(y)) for x, y, w, h, k in c['solids'] if y < 140)
        self.assertEqual(tops(with_visible), [(320, 64)], 'only the visibly cyan decorative cell is solid')
        self.assertEqual(tops(without), [], 'the tile map alone does not make it solid')


class MassTests(unittest.TestCase):
    def test_stacked_blocks_stay_solid_even_when_a_dark_bevel_hides_the_underside(self):
        # Three cells stacked in column 10 (rows 7-9) with a 3 px dark seam painted between the blocks.
        grid = np.zeros((10, 128), int); grid[7:, 10] = 60; grid[9, :] = 60
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}; tiles = {'solid': [int(i >= 60) for i in range(64)]}
        scene = np.zeros((640, 8192, 4), np.uint8); scene[:, :] = (*SLATE, 255)
        scene[7 * 64:10 * 64, 10 * 64:11 * 64, :3] = CYAN
        scene[8 * 64 - 6:8 * 64 + 6, 10 * 64:11 * 64, :3] = (10, 40, 50)      # dark seam between the first two blocks
        scene[9 * 64:, :, :3] = CYAN
        plain = PC.derive_lake_collision(scene, level, tiles, 0, 'BASE', PC.base_material, .7, 3)
        filled = PC.derive_lake_collision(scene, level, tiles, 0, 'BASE', PC.base_material, .7, 3, fill_mass=True)
        centre = lambda c, x, y: any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in c['solids'])
        self.assertFalse(centre(plain, 10 * 16 + 8, 8 * 16 + 8), 'without the fill, the seam ends the rectangle early')
        self.assertTrue(centre(filled, 10 * 16 + 8, 8 * 16 + 8), 'the block under the seam is solid')
        self.assertFalse(centre(filled, 11 * 16 + 8, 8 * 16 + 8), 'open air beside the pillar stays open')


class PaintedSurfaceTests(unittest.TestCase):
    def test_base_and_castle_platform_tops_snap_to_a_dense_visible_surface(self):
        material = np.zeros((160 * 4, 128 * 16 * 4), bool)
        material[48 * 4:49 * 4, 16 * 4:144 * 4] = True
        material[97 * 4:98 * 4, 16 * 4:176 * 4] = True
        material[47 * 4:48 * 4, 216 * 4:232 * 4] = True
        rects = [
            [16., 51.25, 128., 5.75, 'ground'],
            [16., 99., 160., 11.5, 'ground'],
            [0., 51.25, 8., 8., 'wood'],
            [300., 51.25, 16., 8., 'ground'],
            [200., 50., 64., 15., 'ground'],
        ]

        PC.refine_painted_surface_tops(rects, material)

        self.assertEqual((rects[0][1], rects[0][3]), (48., 9.))
        self.assertEqual((rects[1][1], rects[1][3]), (97., 13.5))
        self.assertEqual(rects[2], [0., 51.25, 8., 8., 'wood'], 'non-ground collision stays unchanged')
        self.assertEqual(rects[3], [300., 51.25, 16., 8., 'ground'], 'distant art cannot move the platform')
        local = next(r for r in rects if r[0] == 216.)
        self.assertEqual((local[1], local[3]), (47., 18.), 'local surface detection is not diluted by a long platform')


class GuideTests(unittest.TestCase):
    def test_pits_in_the_floor_row_are_pure_black_in_the_guide(self):
        if not (ROOT / 'web/assets/levels/BASE.json').exists():
            self.skipTest('assets not exported')
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory, patch.dict(RS.AREA_ART, {'BASE': Path(directory)}):
            RS.write_guides('BASE')
            level = json.loads((ROOT / 'web/assets/levels/BASE.json').read_text())
            tiles = json.loads((ROOT / 'web/assets/tiles/BASE.json').read_text())
            for index, strip in enumerate(level['strips']):
                guide = np.array(Image.open(Path(directory) / f'BASE_{index}_original.png').convert('RGB'))
                for column in range(level['w']):
                    cell = guide[144:160, column * 16:column * 16 + 16]
                    solid = tiles['solid'][strip[9 * level['w'] + column]]
                    if solid: self.assertFalse((cell == 0).all(), f'strip {index} column {column}: floor drawn black')
                    else: self.assertTrue((cell == 0).all(), f'strip {index} column {column}: pit is not black')


@unittest.skipUnless((ROOT / 'web/assets/remastered/manifest.json').exists()
                     and (ROOT / 'local-art/remastered/base_scene/BASE_0_painted_panels.png').exists(), 'BASE masters not installed')
class ExportedBaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        cls.scenes = {s['strip']: s for s in manifest['scenes'] if s['area'] == 'BASE'}

    def test_all_three_strips_and_all_eight_doors_are_measured(self):
        self.assertEqual(sorted(self.scenes), [0, 1, 2])
        counts = [len(self.scenes[i]['collision']['doors']) for i in range(3)]
        self.assertEqual(counts, [3, 3, 2])

    def test_base4_keeps_its_real_sill_without_an_invisible_stair_mountain(self):
        scene = self.scenes[1]
        door = next(d for d in scene['collision']['doors'] if d['slot'] == 0)
        self.assertEqual(door['sill'], 80, 'Base-4 remains measured on its narrow source ledge')
        solids = scene['collision']['solids']
        self.assertTrue(any(r[4] == 'ground' and r[0] <= 16 < r[0] + r[2] and r[1] == 80 for r in solids),
                        'the actual landing ledge under Base-4 is preserved')
        invisible_steps = [r for r in solids if r[4] == 'stair' and r[0] < 100 and r[0] + r[2] > 0
                           and r[1] < 141 and r[1] + r[3] > 80]
        self.assertEqual(invisible_steps, [], 'door measurement must not invent an unpainted staircase below Base-4')

    def test_every_block_under_another_block_is_solid(self):
        level = json.loads((ROOT / 'web/assets/levels/BASE.json').read_text())
        tiles = json.loads((ROOT / 'web/assets/tiles/BASE.json').read_text())
        for index, scene in self.scenes.items():
            solid = np.array(tiles['solid'], bool)[np.array(level['strips'][index]).reshape(10, 128)]
            rects = scene['collision']['solids']
            for row in range(1, 10):
                for column in range(128):
                    if solid[row, column] and solid[row - 1, column]:
                        x, y = column * 16 + 8, row * 16 + 8
                        self.assertTrue(any(r[0] <= x < r[0] + r[2] and r[1] <= y < r[1] + r[3] for r in rects),
                                        f'strip {index}: solid block at row {row} column {column} has no collision')

    def test_floor_row_is_solid_exactly_where_the_map_says_and_pits_stay_open(self):
        level = json.loads((ROOT / 'web/assets/levels/BASE.json').read_text())
        tiles = json.loads((ROOT / 'web/assets/tiles/BASE.json').read_text())
        for index, scene in self.scenes.items():
            grid = np.array(level['strips'][index]).reshape(10, 128)
            solid = np.array(tiles['solid'], bool)[grid][9]
            rects = scene['collision']['solids']
            covered = np.array([any(r[0] <= column * 16 + 8 < r[0] + r[2] and r[1] <= 152 < r[1] + r[3] for r in rects)
                                for column in range(128)])      # solid at the middle of the floor row
            mismatch = np.flatnonzero(covered != solid)
            self.assertEqual(mismatch.tolist(), [], f'strip {index}: floor/pit columns differ from the tile map')


if __name__ == '__main__':
    unittest.main()
