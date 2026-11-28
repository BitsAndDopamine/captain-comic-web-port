"""Connected foliage, branch forks and root flares in the optional Forest art."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from forest_trees import TREE_TILES, leaf_mask, periodic_leaves, repair_tree_tiles
from forest_trunks import SKY


def fixture():
    tiles = {n: np.broadcast_to(SKY, (64, 64, 4)).copy() for n in range(87)}
    y, x = np.mgrid[:64, :64]
    for n in range(24, 37):
        tiles[n][:] = np.stack([40 + x, 100 + (x * 3 + y * 7) % 100, 20 + y, x * 0 + 255], axis=2)
    for a, b in ((37, 38), (39, 40), (41, 42)):
        pair = np.broadcast_to(SKY, (64, 128, 4)).copy()
        pair[:, 40:88] = [170, 95, 32, 255]
        tiles[a], tiles[b] = pair[:, :64].copy(), pair[:, 64:].copy()
    return tiles


class TreePreparationTests(unittest.TestCase):
    def test_leaf_material_wraps_without_dark_perimeter_or_blurred_whole_tile_blends(self):
        tile = fixture()[26]
        tile[:5] = SKY; tile[-5:] = SKY; tile[:, :5] = SKY; tile[:, -5:] = SKY
        leaves = periodic_leaves(tile)
        np.testing.assert_array_equal(leaves[0], leaves[-1])
        np.testing.assert_array_equal(leaves[:, 0], leaves[:, -1])
        self.assertGreater(int(leaves[:, :, 1].min()), 60)
        self.assertGreater(len(np.unique(leaves[:, :, :3].reshape(-1, 3), axis=0)), 500)

    def test_only_tree_junctions_and_canopy_change_without_mutating_inputs_or_shaft(self):
        tiles = fixture(); snapshots = {n: tile.copy() for n, tile in tiles.items()}
        result = repair_tree_tiles(tiles)
        for n in tiles:
            np.testing.assert_array_equal(tiles[n], snapshots[n])
            if n not in TREE_TILES: self.assertIs(result[n], tiles[n])
            self.assertTrue(np.all(result[n][:, :, 3] == 255))

    def test_crown_and_root_connector_use_the_exact_unchanged_shaft(self):
        tiles = fixture(); result = repair_tree_tiles(tiles)
        for a, b in ((34, 39), (35, 40)):
            np.testing.assert_array_equal(result[a][-1], tiles[b][-1])
        for a, b in ((41, 39), (42, 40)):
            np.testing.assert_array_equal(result[a][0], tiles[b][-1])

    def test_internal_leaf_faces_have_no_sky_insets(self):
        self.assertTrue(leaf_mask(26).all())
        for n in (24, 31, 32): self.assertTrue(leaf_mask(n)[-1].all())
        for n in (25, 27, 28, 29, 30): self.assertTrue(leaf_mask(n)[0].all())

    def test_root_body_flares_from_the_shaft_without_a_narrow_neck(self):
        result = repair_tree_tiles(fixture())
        roots = np.concatenate([result[41], result[42]], axis=1)
        widths = []
        for row in roots[:48]:
            x = np.flatnonzero(np.max(np.abs(row[:, :3].astype(int) - SKY[:3]), axis=1) > 12)
            widths.append(int(x[-1] - x[0] + 1))
        self.assertGreaterEqual(min(widths), 48)
        self.assertGreater(widths[-1], widths[0] + 30)
        self.assertLessEqual(int(np.max(np.abs(np.diff(widths)))), 4)


class ExportedTreeTests(unittest.TestCase):
    def test_every_real_tree_neighbor_matches_across_all_three_maps(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        if 'forest' not in manifest.get('illustration', {}).get('groups', []):
            self.skipTest('Local Forest illustration is not installed')
        with Image.open(ROOT / 'web/assets/remastered/tiles/FOREST.png') as image:
            atlas = np.array(image.convert('RGBA'))
        tiles = {n: atlas[n // 16 * 64:n // 16 * 64 + 64, n % 16 * 64:n % 16 * 64 + 64] for n in range(24, 43)}
        horizontal, vertical = set(), set()
        levels = json.loads((ROOT / 'web/assets/levels/FOREST.json').read_text())
        for strip in levels['strips']:
            grid = np.array(strip).reshape(10, 128)
            for y in range(10):
                for x in range(128):
                    a = int(grid[y, x])
                    if a not in tiles: continue
                    if x < 127 and int(grid[y, x + 1]) in tiles: horizontal.add((a, int(grid[y, x + 1])))
                    if y < 9 and int(grid[y + 1, x]) in tiles: vertical.add((a, int(grid[y + 1, x])))
        for a, b in horizontal:
            np.testing.assert_array_equal(tiles[a][:, -1], tiles[b][:, 0], f'Horizontal {a}/{b}')
        for a, b in vertical:
            np.testing.assert_array_equal(tiles[a][-1], tiles[b][0], f'Vertical {a}/{b}')
        self.assertEqual((len(horizontal), len(vertical)), (22, 27))


if __name__ == '__main__':
    unittest.main()
