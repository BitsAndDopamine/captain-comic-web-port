"""Forest scene registration, raised footholds, pits, joins and source-only fallback."""
import copy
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
from remastered_scenes import (assemble_panels, clear_bottom_voids, export_scenes, footholds,
                              match_left_edge, PAINTED_PORTALS, register_interactions,
                              register_painted_portals, register_wall_floor, render_strip)


class ScenePreparationTests(unittest.TestCase):
    def test_render_guide_includes_static_decorations_and_opaque_tile_zero_only(self):
        atlas = np.zeros((16, 32, 4), np.uint8)
        atlas[:, :16] = [0, 0, 0, 255]; atlas[:, 16:] = [100, 90, 80, 255]
        guide = render_strip(atlas, 2, [0, 1], 2, 1)
        self.assertEqual(guide.shape, (16, 32, 4))
        np.testing.assert_array_equal(guide, atlas)

    def test_registered_footholds_use_actual_collision_tops_not_painted_rocks(self):
        level = {'w': 6, 'h': 3, 'strips': [[0] * 6 + [81, 81, 0, 84, 82, 0] + [76] * 6]}
        solid = [int(n >= 55) for n in range(87)]
        self.assertEqual(footholds(level, solid), [(0, 16, 32), (48, 16, 16)])

    def test_door_is_cleared_and_footholds_do_not_modify_map_or_bake_actors(self):
        scene = np.full((192, 384, 4), 150, np.uint8); scene[:, :, 3] = 255
        level = {'w': 6, 'h': 3, 'strips': [[0] * 6 + [81, 81, 0, 0, 0, 0] + [76] * 6]}
        original = copy.deepcopy(level); original_pixels = scene.copy()
        out = register_interactions(scene, level, {'solid': [int(n >= 55) for n in range(87)]}, [{'x': 48, 'y': 0}])
        self.assertEqual(level, original); np.testing.assert_array_equal(scene, original_pixels)
        self.assertTrue(np.all(out[:128, 192:320, :3] == 0))
        self.assertTrue(np.all(out[:, :, 3] == 255))
        np.testing.assert_array_equal(out[0, 0], scene[0, 0])
        np.testing.assert_array_equal(out[64, 0], scene[64, 0], 'no artificial ledge painted over the image')

    def test_missing_local_master_exports_no_painting_and_malformed_master_is_not_stretched(self):
        with tempfile.TemporaryDirectory() as directory, patch('remastered_scenes.AREA_ART', {'FOREST': Path(directory), 'LAKE': Path(directory), 'SPACE': Path(directory), 'BASE': Path(directory), 'CAVE': Path(directory), 'SHED': Path(directory), 'CASTLE': Path(directory), 'COMP': Path(directory)}):
            self.assertEqual(export_scenes(None), [])
        with self.assertRaisesRegex(ValueError, '1586x992'):
            assemble_panels(np.zeros((100, 100, 4), np.uint8), None)

    def test_door_clearance_does_not_stamp_footholds_on_any_strip(self):
        level = {'w': 6, 'h': 3, 'strips': [[0] * 6 + [81, 0, 0, 0, 0, 0] + [76] * 6,
                                          [0] * 6 + [0, 0, 0, 0, 81, 0] + [76] * 6]}
        scene = np.full((192, 384, 4), 150, np.uint8); scene[:, :, 3] = 255
        out = register_interactions(scene, level, {'solid': [int(n >= 55) for n in range(87)]}, [], 1)
        np.testing.assert_array_equal(out[64, 0], scene[64, 0])
        np.testing.assert_array_equal(out, scene, 'painted platforms are registered separately, never pasted bars')

    def test_bottomless_pits_remain_open_but_floating_branches_and_backdrop_walls_survive(self):
        grid = np.full((10, 4), 76)
        grid[7:, 1] = [0, 62, 0]; grid[8:, 2] = [69, 0]; grid[9, 3] = 44
        level = {'w': 4, 'h': 10, 'strips': [grid.ravel().tolist()]}
        original = copy.deepcopy(level)
        scene = np.full((640, 256, 4), [80, 170, 30, 255], np.uint8)
        scene[:192] = [3, 16, 40, 255]; snapshots = scene.copy()
        out = clear_bottom_voids(scene, level, 0)
        self.assertTrue(np.all(out[448:, 64:128, :3] == [3, 16, 40]))
        np.testing.assert_array_equal(out[512:576, 128:192], scene[512:576, 128:192])
        np.testing.assert_array_equal(out[576:, 192:], scene[576:, 192:])
        np.testing.assert_array_equal(scene, snapshots); self.assertEqual(level, original)

    def test_existing_textured_sky_in_a_pit_is_not_replaced_by_rectangular_blue_fill(self):
        grid = np.full((10, 4), 76); grid[7:, 1] = 0
        level = {'w': 4, 'h': 10, 'strips': [grid.ravel().tolist()]}
        yy, xx = np.mgrid[:640, :256]
        scene = np.empty((640, 256, 4), np.uint8)
        scene[:, :, 0] = 2 + xx % 4; scene[:, :, 1] = 14 + yy % 7
        scene[:, :, 2] = 40 + (xx + yy) % 12; scene[:, :, 3] = 255
        np.testing.assert_array_equal(clear_bottom_voids(scene, level, 0), scene)

    def test_non_solid_wall_has_no_false_grass_floor_without_erasing_real_ground(self):
        grid = np.full((10, 128), 76); grid[8:, 43] = 44
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}
        scene = np.full((640, 8192, 4), [80, 85, 88, 255], np.uint8)
        scene[512:] = [80, 170, 30, 255]
        out = register_wall_floor(scene, level, 0)
        self.assertTrue(np.all(out[512:, 43 * 64 + 16:44 * 64 - 16, :3] == [80, 85, 88]))
        np.testing.assert_array_equal(out[512:, :64], scene[512:, :64])
        self.assertTrue(np.all(scene[512:, 43 * 64:44 * 64, :3] == [80, 170, 30]))

    def test_wall_extension_keeps_the_real_ledge_without_duplicating_it_below(self):
        grid = np.full((10, 128), 76); grid[8:, 43:49] = 44
        level = {'w': 128, 'h': 10, 'strips': [grid.ravel().tolist()]}
        pattern = ((np.arange(640)[:, None] // 9 % 2).astype(np.uint8)
                   ^ (np.arange(8192)[None, :] // 12 % 2).astype(np.uint8)) * 10
        scene = np.full((640, 8192, 4), 255, np.uint8)
        for channel, base in enumerate((80, 85, 88)): scene[:, :, channel] = base + pattern
        scene[512:544, 704 * 4:768 * 4] = [190, 175, 150, 255]
        scene[544:552, 704 * 4:768 * 4] = [30, 30, 30, 255]
        scene[576:] = [80, 170, 30, 255]
        out = register_wall_floor(scene, level, 0, [(704, 128, 64)])
        np.testing.assert_array_equal(out[512:544, 712 * 4:760 * 4], scene[512:544, 712 * 4:760 * 4])
        self.assertLess(int(out[145 * 4:155 * 4, 720 * 4:752 * 4, 0].max()), 150, 'no duplicate pale bar')
        self.assertGreater(int(np.ptp(out[145 * 4:155 * 4, 720 * 4:752 * 4, 0])), 0, 'masonry texture, not flat streaks')

    def test_strip_join_matches_exactly_without_changing_previous_or_distant_scenery(self):
        previous = np.full((32, 128, 4), [20, 30, 40, 255], np.uint8)
        scene = np.full((32, 128, 4), [90, 100, 110, 255], np.uint8)
        out = match_left_edge(scene, previous)
        np.testing.assert_array_equal(out[:, 0], previous[:, -1])
        np.testing.assert_array_equal(out[:, 64:], scene[:, 64:])
        self.assertTrue(np.all(previous == [20, 30, 40, 255])); self.assertTrue(np.all(scene == [90, 100, 110, 255]))

    def test_complete_painted_portals_are_registered_before_dynamic_door_panels(self):
        scene = np.full((640, 8192, 4), [130, 130, 130, 255], np.uint8)
        for x, y, left, top, right, bottom in PAINTED_PORTALS:
            scene[round(top * 4):round(bottom * 4), round(left * 4):round(right * 4), :3] = 0
        out = register_painted_portals(scene)
        for x, y, *_ in PAINTED_PORTALS:
            self.assertTrue(np.all(out[(y + 8) * 4:(y + 24) * 4, (x + 8) * 4:(x + 24) * 4, :3] == 0))
            self.assertTrue(np.all(out[(y + 16) * 4, (x - 2) * 4, :3] == 130))
        np.testing.assert_array_equal(out[:, :1000], scene[:, :1000])
        self.assertTrue(np.all(scene[(96 + 16) * 4, (1904 + 8) * 4, :3] == 130), 'source opening not moved in place')


class ExportedSceneTests(unittest.TestCase):
    def test_base_and_castle_door_arrivals_stand_on_visible_platform_tops(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        scenes = {(s['area'], s['strip']): s for s in manifest['scenes']}

        def assert_surface(scene, door, door_id, material_fn, coverage=.7):
            with Image.open(ROOT / 'web' / scene['sheet']) as image: pixels = np.array(image)
            center = door['x'] + door['w'] / 2
            ground = next((r for r in scene['collision']['solids'] if r[4] == 'ground'
                           and r[0] <= center < r[0] + r[2]
                           and abs(r[1] - door['sill']) <= .01), None)
            self.assertIsNotNone(ground, f'{door_id}: painted collision supports the door sill')
            self.assertAlmostEqual(door['sill'], round(door['sill']), places=2,
                                   msg=f'{door_id}: boots should meet a real pixel-aligned floor row')
            material = material_fn(pixels)
            center = door['x'] + door['w'] / 2
            x0, x1 = round((center - 6) * 4), round((center + 6) * 4)
            visible_rows = [y for y in range(max(0, int(door['sill']) - 4), int(door['sill']) + 1)
                            if material[y * 4:(y + 1) * 4, x0:x1].mean() >= coverage]
            self.assertTrue(visible_rows, f'{door_id}: visible painted platform surface is measured')
            self.assertEqual(visible_rows[0], round(door['sill']),
                             f'{door_id}: arrival must not sink below the first dense painted floor row')

        for door_id, strip, slot in (('CASTLE-3', 0, 2), ('CASTLE-5', 1, 1)):
            scene = scenes[('CASTLE', strip)]
            door = next(d for d in scene['collision']['doors'] if d['slot'] == slot)
            assert_surface(scene, door, door_id, PC.castle_material)

        base_count = 0
        for strip in range(3):
            scene = scenes[('BASE', strip)]
            for door in scene['collision']['doors']:
                base_count += 1
                assert_surface(scene, door, f'BASE strip {strip} door {door["slot"]}', PC.base_material, .4)
        self.assertEqual(base_count, 8, 'all Base door arrivals use the painted platform top')

    def test_whole_strip_is_opaque_hd_and_has_exact_open_door_registration(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        for name, folder in (('FOREST', 'forest_scene'), ('LAKE', 'lake_scene'), ('SPACE', 'space_scene'), ('BASE', 'base_scene'), ('CAVE', 'cave_scene'), ('SHED', 'shed_scene'), ('CASTLE', 'castle_scene'), ('COMP', 'comp_scene')):
            self.check_area(manifest, name, folder)

    def check_area(self, manifest, name, folder):
        scenes = [s for s in manifest['scenes'] if s['area'] == name]
        installed = {i for i in range(3) if (ROOT / f'local-art/remastered/{folder}/{name}_{i}_painted_panels.png').exists()}
        if not installed: return
        self.assertEqual({s['strip'] for s in scenes}, installed)
        area = next(a for a in json.loads((ROOT / 'web/assets/world.json').read_text())['areas'] if a['area'] == name)
        for scene in scenes:
            self.assertEqual((scene['area'], scene['width'], scene['height']), (name, 2048, 160))
            with Image.open(ROOT / 'web' / scene['sheet']) as image:
                self.assertEqual(image.size, (8192, 640)); data = np.array(image)
            self.assertTrue(np.all(data[:, :, 3] == 255))
            # CAVE draws no door art, so its doors are not measured (the original records are used).
            expected_doors = set() if name == 'CAVE' else {d['slot'] for d in area['strips'][scene['strip']]['doors']}
            self.assertEqual({d['slot'] for d in scene['collision']['doors']}, expected_doors)
            for door in scene['collision']['doors']:
                x0, x1 = round(door['x'] * 4), round((door['x'] + door['w']) * 4); y = round((door['y'] + door['h'] / 2) * 4)
                # A double door has a frame post in the middle: some pixel across the opening must be dark.
                self.assertLess(int(data[y, x0:x1, :3].max(axis=1).min()), 40, 'measured interior is the existing painted opening')
            self.assertEqual(len(scene['panelJoins']), 2)
            self.assertTrue(664 <= scene['panelJoins'][0] <= 744)
            self.assertTrue(1304 <= scene['panelJoins'][1] <= 1384)

    def test_painted_strip_edges_are_not_mirrored_or_stretched_to_force_a_match(self):
        scenes = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())['scenes']
        images = {}
        for scene in scenes:
            with Image.open(ROOT / 'web' / scene['sheet']) as image: images[(scene['area'], scene['strip'])] = np.array(image)
        from remastered_scenes import AREA_ART, assemble_panels, overlay_base_damage
        from export_remastered_assets import resample
        base_level = json.loads((ROOT / 'web/assets/levels/BASE.json').read_text())
        base_atlas = np.array(Image.open(ROOT / 'web/assets/tiles/BASE.png').convert('RGBA'))
        for (area, index), actual in images.items():
            with Image.open(AREA_ART[area] / f'{area}_{index}_painted_panels.png') as image:
                expected, _ = assemble_panels(np.array(image.convert('RGBA')), resample, index, area)
            if area == 'BASE': expected = overlay_base_damage(expected, base_level, base_atlas, index)
            np.testing.assert_array_equal(actual[:, :64], expected[:, :64])
            np.testing.assert_array_equal(actual[:, -64:], expected[:, -64:])

    def test_last_strips_actual_pits_are_not_covered_by_painted_grass_or_soil(self):
        scenes = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())['scenes']
        scene = next((s for s in scenes if s['strip'] == 2 and s['area'] == 'FOREST'), None)
        if not scene: self.skipTest('Last Forest painting not installed')
        with Image.open(ROOT / 'web' / scene['sheet']) as image: pixels = np.array(image)
        for x in (360, 426, 488, 600, 640):
            self.assertGreater(int(pixels[150 * 4, x * 4, 2]), int(pixels[150 * 4, x * 4, 0]), 'actual painted navy gap is preserved')
            self.assertFalse(any(a <= x < a + w and b <= 150 < b + h for a, b, w, h, kind in scene['collision']['solids'] if kind == 'ground'))

    def test_first_forest_floor_uses_the_dense_lawn_not_sparse_high_blades(self):
        scenes = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())['scenes']
        scene = next((s for s in scenes if s['area'] == 'FOREST' and s['strip'] == 0), None)
        if not scene: self.skipTest('First Forest painting not installed')
        ground = next((r for r in scene['collision']['solids'] if r[4] == 'ground' and r[0] <= 400 < r[0] + r[2]), None)
        self.assertIsNotNone(ground)
        self.assertGreaterEqual(ground[1], 143, 'collision should ignore the isolated tall grass tips')
        self.assertLessEqual(ground[1], 145, 'collision remains at the visible lawn surface')

    def test_painted_doors_have_aperture_masks_and_only_cave_keeps_invisible_records(self):
        scenes = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())['scenes']
        world = json.loads((ROOT / 'web/assets/world.json').read_text())
        by_scene = {(s['area'], s['strip']): s for s in scenes}
        for area in world['areas']:
            name = area['area']
            for strip in area['strips']:
                scene = by_scene.get((name, strip['strip']))
                self.assertIsNotNone(scene)
                doors = scene['collision']['doors']
                if name == 'CAVE':
                    self.assertEqual(doors, [], 'CAVE has no painted door art; its original door records animate separately')
                    continue
                self.assertEqual({d['slot'] for d in doors}, {d['slot'] for d in strip['doors']}, f'{name}-{strip["strip"]}')
                for door in doors:
                    mask = door.get('apertureMask')
                    self.assertIsNotNone(mask, f'{name}-{strip["strip"]}-{door["slot"]}: transparent aperture mask')
                    self.assertEqual(mask['scale'], 4)
                    self.assertLessEqual(abs(len(mask['rows']) - door['h'] * 4), 1)

        castle = by_scene[('CASTLE', 0)]['collision']['doors'][0]['apertureMask']
        widths = [sum(b - a for a, b in row) for row in castle['rows']]
        self.assertLess(min(widths[:24]), max(widths[24:80]), 'round arch remains foreground at the top corners')


if __name__ == '__main__':
    unittest.main()
