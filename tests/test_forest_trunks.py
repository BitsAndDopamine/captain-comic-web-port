"""Modular tree seams: repeated shafts and branch/root connectors match exactly."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from forest_trunks import repair_trunk_tiles, TRUNK_PAIRS, SKY


def source_tiles():
    tiles = {n: np.broadcast_to(SKY, (64, 64, 4)).copy() for n in range(87)}
    for kind, (a, b) in enumerate(TRUNK_PAIRS):
        pair = np.broadcast_to(SKY, (64, 128, 4)).copy()
        for y in range(64):
            width = round(44 + 12 * np.cos(y * np.pi / 32 + kind))
            if kind == 3: width += y // 2
            start = (128 - width) // 2
            pair[y, start:start + width] = [175 + y % 11, 92 + y % 9, 35, 255]
            pair[y, 64:67] = [225, 145, 56, 255]
        pair[-1, :20] = [40, 80, 15, 255]  # Stray colored edge from the old atlas.
        tiles[a], tiles[b] = pair[:, :64].copy(), pair[:, 64:].copy()
    return tiles


def material():
    yy, xx = np.mgrid[:256, :128]
    image = np.empty((256, 128, 4), np.uint8)
    image[:, :, 0] = 165 + (xx % 17) * 3
    image[:, :, 1] = 80 + (xx % 17) * 2
    image[:, :, 2] = 30 + yy % 5
    image[:, :, 3] = 255
    return image


class TrunkPreparationTests(unittest.TestCase):
    def test_all_vertical_joins_and_horizontal_halves_share_exact_edge_pixels(self):
        for bark in (None, material()):
            fixed = repair_trunk_tiles(source_tiles(), bark)
            pairs = [np.concatenate([fixed[a], fixed[b]], axis=1) for a, b in TRUNK_PAIRS]
            for top, bottom in zip(pairs, pairs[1:]):
                np.testing.assert_array_equal(top[-1], bottom[0])
            np.testing.assert_array_equal(pairs[2][-1], pairs[2][0], 'middle must repeat vertically')
            np.testing.assert_array_equal(pairs[1], pairs[2], 'collar and middle reuse one shaft master')
            for a, b in TRUNK_PAIRS:
                np.testing.assert_array_equal(fixed[a][:, -1], fixed[b][:, 0])
                self.assertTrue(np.all(fixed[a][:, :, 3] == 255))

    def test_only_trunk_tiles_change_and_original_inputs_are_never_modified(self):
        original = source_tiles(); snapshots = {n: image.copy() for n, image in original.items()}
        fixed = repair_trunk_tiles(original, material())
        changed = {n for pair in TRUNK_PAIRS for n in pair}
        for n in original:
            np.testing.assert_array_equal(original[n], snapshots[n])
            if n not in changed: self.assertIs(fixed[n], original[n])
        self.assertFalse(np.array_equal(fixed[39], original[39]))

    def test_repeating_shaft_has_no_barrel_bulges_or_stray_horizontal_lines(self):
        fixed = repair_trunk_tiles(source_tiles(), material())
        shaft = np.concatenate([fixed[39], fixed[40]], axis=1)
        mask = np.any(np.abs(shaft[:, :, :3].astype(int) - SKY[:3]) > 8, axis=2)
        widths = [int(np.flatnonzero(row)[-1] - np.flatnonzero(row)[0] + 1) for row in mask]
        self.assertLessEqual(max(widths) - min(widths), 4)
        np.testing.assert_array_equal(shaft[:, :20], np.broadcast_to(SKY, (64, 20, 4)))
        np.testing.assert_array_equal(shaft[:, 108:], np.broadcast_to(SKY, (64, 20, 4)))

    def test_branch_crown_and_root_base_are_preserved_away_from_connectors(self):
        source = source_tiles(); fixed = repair_trunk_tiles(source, material())
        for n in (34, 35):
            # Only the shared two-pixel center split and lower 16 rows are edited.
            columns = slice(None, -1) if n == 34 else slice(1, None)
            np.testing.assert_array_equal(fixed[n][:48, columns], source[n][:48, columns])
        for n in (41, 42):
            columns = slice(None, -1) if n == 41 else slice(1, None)
            np.testing.assert_array_equal(fixed[n][16:, columns], source[n][16:, columns])


class ExportedTrunkTests(unittest.TestCase):
    def test_real_forest_trunk_adjacencies_join_in_all_three_strips(self):
        manifest = json.loads((ROOT / 'web/assets/remastered/manifest.json').read_text())
        if 'forest' not in manifest.get('illustration', {}).get('groups', []):
            self.skipTest('Local Forest painting is not installed')
        with Image.open(ROOT / 'web/assets/remastered/tiles/FOREST.png') as image:
            atlas = np.array(image.convert('RGBA'))
        def tile(n): return atlas[n // 16 * 64:(n // 16 + 1) * 64, n % 16 * 64:(n % 16 + 1) * 64]
        for a, b in TRUNK_PAIRS:
            np.testing.assert_array_equal(tile(a)[:, -1], tile(b)[:, 0])
        observed = set()
        levels = json.loads((ROOT / 'web/assets/levels/FOREST.json').read_text())
        for strip in levels['strips']:
            for row in range(9):
                for col in range(128):
                    a, b = strip[row * 128 + col], strip[(row + 1) * 128 + col]
                    if (a in (34, 37, 39) and b in (37, 39, 41)) or (a in (35, 38, 40) and b in (38, 40, 42)):
                        np.testing.assert_array_equal(tile(a)[-1], tile(b)[0], f'{a} above {b}')
                        observed.add((a, b))
        self.assertIn((39, 39), observed)
        self.assertIn((40, 42), observed)


if __name__ == '__main__':
    unittest.main()
