"""Painted FROG and BEE: frame layout, exact bee mirror, identity colours, in-place body."""
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'local-art/remastered/forest_cover'
SHEETS = ROOT / 'web/assets/remastered/sprites'


def frames(name, count):
    with Image.open(SHEETS / f'{name}.png') as image:
        data = np.array(image.convert('RGBA'))
    assert data.shape[1] == count * data.shape[0], f'{name}: {data.shape}'
    size = data.shape[0]
    return [data[:, n * size:(n + 1) * size] for n in range(count)]


@unittest.skipUnless((ART / 'frog_actions.png').exists() and (ART / 'bee_actions.png').exists()
                     and (SHEETS / 'FROG.png').exists(), 'enemy masters or remastered pack not installed')
class CaveEnemyTests(unittest.TestCase):
    def test_frog_has_three_distinct_green_frames_with_the_original_jump_growth(self):
        cells = frames('FROG', 3)
        self.assertEqual(len({c.tobytes() for c in cells}), 3)
        heights = []
        for cell in cells:
            alpha = cell[:, :, 3] > 16; rows = np.flatnonzero(alpha.any(axis=1)); heights.append(rows.max() - rows.min() + 1)
            rgb = cell[alpha][:, :3].astype(int)
            green = ((rgb[:, 1] > rgb[:, 0] + 20) & (rgb[:, 1] > rgb[:, 2] + 20)).mean()
            self.assertGreater(green, .4, 'a green frog')
        self.assertLess(heights[0], heights[1]); self.assertLess(heights[1], heights[2])

    def test_bee_right_bank_is_the_exact_mirror_of_the_left_facing_bank(self):
        cells = frames('BEE', 6)
        for n in range(3):
            np.testing.assert_array_equal(cells[n + 3], cells[n][:, ::-1], f'bank +3 frame {n}')
        self.assertEqual(len({c.tobytes() for c in cells[:3]}), 3, 'the wing moves')

    def test_bee_keeps_its_yellow_body_and_pink_eye_and_stays_in_place(self):
        cells = frames('BEE', 6)[:3]
        for n, cell in enumerate(cells):
            rgb = cell[:, :, :3].astype(int); opaque = cell[:, :, 3] > 200
            yellow = opaque & (rgb[:, :, 0] > 200) & (rgb[:, :, 1] > 150) & (rgb[:, :, 2] < 90)
            pink = opaque & (rgb[:, :, 0] > 200) & (rgb[:, :, 1] < 90) & (rgb[:, :, 2] > 90)
            self.assertGreater(int(yellow.sum()), 150, f'frame {n} yellow body'); self.assertGreater(int(pink.sum()), 12, f'frame {n} pink eye')
        # the body (yellow) does not move between frames
        centres = []
        for cell in cells:
            rgb = cell[:, :, :3].astype(int)
            mask = (cell[:, :, 3] > 200) & (rgb[:, :, 0] > 200) & (rgb[:, :, 1] > 150) & (rgb[:, :, 2] < 90)
            ys, xs = np.nonzero(mask); centres.append((xs.mean(), ys.mean()))
        for c in centres[1:]: self.assertLess(abs(c[0] - centres[0][0]) + abs(c[1] - centres[0][1]), 14, 'body stays put')

    def test_frames_stay_inside_their_64px_cell_and_are_not_the_old_pixel_art(self):
        for name, count in (('FROG', 3), ('BEE', 6)):
            for cell in frames(name, count):
                alpha = cell[:, :, 3]
                self.assertTrue(alpha.any()); self.assertEqual(int(alpha[:2].max()), 0); self.assertEqual(int(alpha[-2:].max()), 0)
                self.assertGreater(len(np.unique(cell[alpha > 200][:, :3], axis=0)), 400, 'smooth painted shading, not a few flat colours')


@unittest.skipUnless((ART / 'ball_actions.png').exists() and (SHEETS / 'BALL.png').exists(), 'ball master or remastered pack not installed')
class ToyBallTests(unittest.TestCase):
    # Stripe order left to right per frame, from the original sprite: green, blue, red, magenta rotating one place per frame.
    ORDER = [('green', 'blue', 'red', 'magenta'), ('magenta', 'green', 'blue', 'red'),
             ('red', 'magenta', 'green', 'blue'), ('blue', 'red', 'magenta', 'green')]

    @staticmethod
    def name(rgb):
        r, g, b = (int(v) for v in rgb)
        if g > r + 40 and g > b + 40: return 'green'
        if b > r + 60 and b > g + 40: return 'blue'
        if r > g + 60 and r > b + 40: return 'red'
        if r > g + 60 and b > g + 60: return 'magenta'
        return None

    def test_four_distinct_round_frames_with_the_original_stripe_order(self):
        cells = frames('BALL', 4)
        self.assertEqual(len({c.tobytes() for c in cells}), 4)
        for n, cell in enumerate(cells):
            alpha = cell[:, :, 3] > 200; ys, xs = np.nonzero(alpha)
            self.assertLess(abs((xs.max() - xs.min()) - (ys.max() - ys.min())), 6, 'round')
            row = cell[(ys.min() + ys.max()) // 2]
            runs = []                                  # (colour, length); shaded stripe edges are shorter than 4 px
            for x in range(xs.min() + 2, xs.max() - 1):
                colour = self.name(row[x, :3])
                if runs and runs[-1][0] == colour: runs[-1][1] += 1
                else: runs.append([colour, 1])
            seen = []
            for colour, length in runs:
                if colour and length >= 4 and (not seen or seen[-1] != colour): seen.append(colour)
            self.assertEqual(tuple(seen), self.ORDER[n], f'frame {n}: {runs}')

    def test_ball_stays_in_place_between_frames(self):
        boxes = []
        for cell in frames('BALL', 4):
            ys, xs = np.nonzero(cell[:, :, 3] > 200); boxes.append((xs.min(), xs.max(), ys.min(), ys.max()))
        for box in boxes[1:]: self.assertLessEqual(max(abs(a - b) for a, b in zip(box, boxes[0])), 2)


@unittest.skipUnless((ART / 'cube_actions.png').exists() and (SHEETS / 'CUBE.png').exists(), 'cube master or remastered pack not installed')
class GemCubeTests(unittest.TestCase):
    @staticmethod
    def name(rgb):
        r, g, b = (int(v) for v in rgb)
        if r > 200 and g > 180 and b < 110: return 'yellow'
        if g > r + 50 and g > b + 50: return 'green'
        if r > 200 and g < 110 and b < 110: return 'red'
        if r > 170 and b > 150 and g < 120: return 'magenta'
        return None

    def facet(self, cell, dx, dy):
        ys, xs = np.nonzero(cell[:, :, 3] > 200); cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
        w, h = xs.max() - xs.min(), ys.max() - ys.min()
        return self.name(cell[cy + int(dy * h), cx + int(dx * w), :3])

    def test_four_frames_alternate_diamond_and_square_with_the_original_colour_positions(self):
        cells = frames('CUBE', 4)
        # top-left, top-right, bottom-left, bottom-right of a diamond; top, left, right, bottom of a square
        expected = [('diamond', ['yellow', 'red', 'magenta', 'green']), ('square', ['green', 'red', 'magenta', 'yellow']),
                    ('diamond', ['magenta', 'yellow', 'green', 'red']), ('square', ['magenta', 'green', 'yellow', 'red'])]
        for n, (shape, colours) in enumerate(expected):
            cell = cells[n]
            offsets = [(-.2, -.2), (.2, -.2), (-.2, .2), (.2, .2)] if shape == 'diamond' else [(0, -.3), (-.3, 0), (.3, 0), (0, .3)]
            self.assertEqual([self.facet(cell, dx, dy) for dx, dy in offsets], colours, f'frame {n} ({shape})')
        self.assertEqual(len({c.tobytes() for c in cells}), 4)


@unittest.skipUnless(all((ART / f'star{n}_actions.png').exists() for n in (1, 2, 3)) and (SHEETS / 'STAR3.png').exists(), 'star masters or pack not installed')
class StarEnemyTests(unittest.TestCase):
    def test_each_star_has_its_frame_count_distinct_frames_centred_on_one_point(self):
        for name, count in (('STAR1', 4), ('STAR2', 4), ('STAR3', 3)):
            cells = frames(name, count)
            self.assertEqual(len({c.tobytes() for c in cells}), count, name)
            centres = []
            for cell in cells:
                ys, xs = np.nonzero(cell[:, :, 3] > 16); self.assertTrue(len(xs))
                self.assertGreater(xs.min(), 0); self.assertGreater(ys.min(), 0)         # nothing is cut off by the cell edge
                self.assertLess(xs.max(), cell.shape[1] - 1); self.assertLess(ys.max(), cell.shape[0] - 1)
                centres.append(((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2))
            for c in centres[1:]: self.assertLess(abs(c[0] - centres[0][0]) + abs(c[1] - centres[0][1]), 3, f'{name}: frames share a centre')

    def test_star1_colours_follow_red_yellow_green_magenta(self):
        dominant = []
        for cell in frames('STAR1', 4):
            rgb = cell[cell[:, :, 3] > 200][:, :3].astype(int); lit = rgb[rgb.max(axis=1) - rgb.min(axis=1) > 120]
            r, g, b = lit.mean(axis=0)
            dominant.append('magenta' if r > 150 and b > 120 and g < 90 else 'red' if r > 150 and g < 90 else 'yellow' if r > 150 and g > 130 and b < 90 else 'green' if g > r + 40 else None)
        self.assertEqual(dominant, ['red', 'yellow', 'green', 'magenta'])

    def test_star2_satellites_alternate_between_diagonal_and_cardinal_positions(self):
        for n, cell in enumerate(frames('STAR2', 4)):
            rgb = cell[:, :, :3].astype(int); opaque = cell[:, :, 3] > 200
            sat = opaque & (((rgb[:, :, 0] > 190) & (rgb[:, :, 1] < 90) & (rgb[:, :, 2] < 90)) | ((rgb[:, :, 1] > 170) & (rgb[:, :, 0] < 120) & (rgb[:, :, 2] < 120)))
            ys, xs = np.nonzero(sat); cx, cy = (np.nonzero(opaque)[1].min() + np.nonzero(opaque)[1].max()) / 2, (np.nonzero(opaque)[0].min() + np.nonzero(opaque)[0].max()) / 2
            offsets = np.array([abs(x - cx) > 8 and abs(y - cy) > 8 for x, y in zip(xs, ys)])
            diagonal = offsets.mean() > .6
            self.assertEqual(diagonal, n % 2 == 0, f'frame {n}: satellites {"diagonal" if diagonal else "cardinal"}')


if __name__ == '__main__':
    unittest.main()
