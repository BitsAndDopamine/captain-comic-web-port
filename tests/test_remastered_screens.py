"""Remastered title/story/ending screens, the reveal steps, and the bundled terminal font."""
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import remastered_screens as R

MASTERS = all((R.SCREENS / name).exists() for name in ('title_logo.png', 'space_backdrop_a.png', 'space_backdrop_title.png'))
PACK = ROOT / 'web/assets/remastered/manifest.json'


class MatteTests(unittest.TestCase):
    def synthetic_logo(self):
        """White matte, a red-outlined green disc with a pale highlight, a hole ringed by red, and a gap."""
        image = np.full((120, 160, 4), 255, np.uint8)
        yy, xx = np.mgrid[:120, :160]
        red = ((xx - 50) ** 2 + (yy - 60) ** 2) < 40 ** 2
        green = ((xx - 50) ** 2 + (yy - 60) ** 2) < 33 ** 2
        image[red, :3] = (220, 20, 20); image[green, :3] = (80, 230, 40)
        highlight = ((xx - 40) ** 2 + (yy - 45) ** 2) < 6 ** 2
        image[highlight, :3] = (255, 255, 255)
        # Counter: white hole inside a red ring on the right.
        ring = ((xx - 125) ** 2 + (yy - 60) ** 2) < 28 ** 2
        hole = ((xx - 125) ** 2 + (yy - 60) ** 2) < 12 ** 2
        image[ring, :3] = (220, 20, 20); image[hole, :3] = (255, 255, 255)
        image[:, :, 3] = 255
        return image

    def test_counters_are_transparent_but_gloss_highlights_stay(self):
        alpha = R.matte_logo(self.synthetic_logo())[:, :, 3]
        self.assertEqual(alpha[5, 5], 0, 'outer matte is removed')
        self.assertEqual(alpha[60, 125], 0, 'an enclosed counter ringed by the red outline is removed')
        self.assertEqual(alpha[45, 40], 255, 'a highlight ringed by the green face stays opaque')
        self.assertEqual(alpha[60, 70], 255, 'solid letter body stays opaque')


class GradeTests(unittest.TestCase):
    def test_reveal_steps_follow_the_dos_sequence(self):
        rgb = np.array([[[220, 20, 20], [80, 230, 40]]], np.float32)
        final = R.grade(rgb, 4)
        np.testing.assert_array_equal(final, rgb)
        for step in (0, 1, 2):
            graded = R.grade(rgb, step)
            self.assertTrue((graded[:, :, 0] == graded[:, :, 1]).all() and (graded[:, :, 1] == graded[:, :, 2]).all(), f'step {step} is grey')
        self.assertLess(R.grade(rgb, 0).mean(), R.grade(rgb, 1).mean())
        self.assertLess(R.grade(rgb, 1).mean(), R.grade(rgb, 2).mean())
        step3 = R.grade(rgb, 3, red_white=True)
        self.assertGreater(step3[0, 0, 1], 150, 'the red outline is still white-ish at step 3')
        self.assertEqual(tuple(step3[0, 1]), tuple(rgb[0, 1]), 'green keeps its colour at step 3')


@unittest.skipUnless(MASTERS, 'local screen masters not installed')
class ScreenTests(unittest.TestCase):
    def test_every_screen_is_opaque_hd_at_every_step(self):
        for name in ('SYS000', 'SYS001', 'SYS002'):
            for step in range(R.STEPS):
                image = R.screen(name, step)
                self.assertEqual(image.shape, (800, 1280, 4), (name, step))
                self.assertTrue((image[:, :, 3] == 255).all())

    def test_story_lettering_is_the_original_glyphs_smoothed_in_place(self):
        for name in ('SYS001', 'SYS002'):
            face, plate = R.text_masks(name)
            painted = R.screen(name, 0)[:, :, :3].astype(int)
            back = R.backdrop('space_backdrop_a.png', flip=(name == 'SYS002')).astype(int)
            changed = np.abs(painted - back).max(axis=2) > 10
            allowed = R.gauss(np.pad(np.kron(plate.astype(np.float32), np.ones((4, 4), np.float32)), 40), 12)[40:-40, 40:-40] > .02
            self.assertFalse((changed & ~allowed).any(), f'{name}: lettering drawn away from the original glyphs')
            # Every original face pixel centre is covered by the finished lettering.
            ys, xs = np.where(face)
            covered = changed[ys * 4 + 2, xs * 4 + 2].mean()
            self.assertGreater(covered, .97, f'{name}: original glyph pixels missing ({covered:.3f})')

    def test_final_step_is_stable_and_steps_differ_before_it(self):
        for name in ('SYS000', 'SYS001'):
            images = [R.screen(name, step)[:, :, :3] for step in range(R.STEPS)]
            self.assertFalse(np.array_equal(images[0], images[2]))
            self.assertFalse(np.array_equal(images[2], images[4]))
        # Story/ending: the DOS palette reaches its final colours at step 3 and stays there.
        story = [R.screen('SYS001', step) for step in (3, 4)]
        np.testing.assert_array_equal(story[0], story[1])

    def test_title_logo_sits_in_the_original_title_box(self):
        rgb, alpha = R.logo_layer()
        ys, xs = np.where(alpha > .5)
        x0, y0, x1, y1 = (v * 4 for v in R.TITLE_BOX)
        self.assertGreaterEqual(xs.min(), x0 - 8); self.assertLessEqual(xs.max(), x1 + 8)
        self.assertGreaterEqual(ys.min(), y0 - 8); self.assertLessEqual(ys.max(), y1 + 8)
        self.assertGreater(xs.max() - xs.min(), (x1 - x0) * .9, 'the logo fills the original title width')


class LegendTests(unittest.TestCase):
    SPRITES = json.loads((ROOT / 'web/assets/sprites.json').read_text())

    def original_icon(self, name, frame):
        sheet = np.array(Image.open(ROOT / 'web' / self.SPRITES[name]['sheet']).convert('RGBA'))
        return sheet[:, frame * 16:(frame + 1) * 16]

    def test_every_icon_sits_where_the_original_legend_draws_it(self):
        original = np.array(Image.open(ROOT / 'web/assets/sys/SYS004.png').convert('RGB'))
        self.assertEqual(len(R.LEGEND_ICONS), 24, '10 items + 14 enemies')
        for name, frame, x, y in R.LEGEND_ICONS:
            icon = self.original_icon(name, frame); opaque = icon[:, :, 3] > 128
            match = (original[y:y + 16, x:x + 16][opaque] == icon[:, :, :3][opaque]).all(axis=1).mean()
            self.assertGreater(match, .85, f'{name} frame {frame} at ({x},{y}) matches the original by {match:.2f}')

    def test_labels_are_the_original_glyph_pixels_outside_the_icon_boxes(self):
        face, plate = R.legend_text_masks()
        self.assertGreater(face.sum(), 1500)
        for _, _, x, y in R.LEGEND_ICONS:
            self.assertFalse(face[y:y + 16, x:x + 16].any(), 'icon pixels are not lettering')
        original, _ = R.text_masks('SYS004')
        self.assertTrue((face <= original).all(), 'no glyph pixel is invented')

    @unittest.skipUnless(MASTERS, 'local screen masters not installed')
    def test_legend_uses_the_supplied_icon_art_and_is_opaque_hd(self):
        calls = []

        def tile(name, frame):
            calls.append((name, frame))
            out = np.zeros((64, 64, 4), np.uint8); out[16:48, 16:48] = (255, 0, 255, 255)
            return out
        image = R.legend_screen(tile)
        self.assertEqual(image.shape, (800, 1280, 4)); self.assertTrue((image[:, :, 3] == 255).all())
        self.assertEqual(calls, [(n, f) for n, f, _, _ in R.LEGEND_ICONS])
        for _, _, x, y in R.LEGEND_ICONS:
            np.testing.assert_allclose(image[y * 4 + 32, x * 4 + 32, :3], (255, 0, 255), atol=2, err_msg='icon centre')


@unittest.skipUnless(PACK.exists() and MASTERS, 'remastered pack with painted screens not exported')
class ExportTests(unittest.TestCase):
    def test_pack_lists_every_reveal_step_and_shares_identical_images(self):
        manifest = json.loads(PACK.read_text())
        entries = {entry['key']: entry for entry in manifest['entries']}
        for name in ('SYS000', 'SYS001', 'SYS002'):
            final = entries[f'sys:{name}']
            self.assertTrue(final['sheet'].endswith('.webp'))
            with Image.open(ROOT / 'web' / final['sheet']) as image:
                self.assertEqual(image.size, (1280, 800))
            for step in range(5):
                entry = entries[f'palette:{name}:{step}']
                self.assertTrue((ROOT / 'web' / entry['sheet']).exists(), entry['sheet'])
            self.assertEqual(entries[f'palette:{name}:4']['sheet'], final['sheet'], 'the last step is the finished screen')
        self.assertNotEqual(entries['palette:SYS000:3']['sheet'], entries['sys:SYS000']['sheet'], 'title step 3 has white outlines')
        self.assertEqual(entries['palette:SYS001:3']['sheet'], entries['sys:SYS001']['sheet'])

    def test_legend_is_a_painted_webp_screen(self):
        entry = {e['key']: e for e in json.loads(PACK.read_text())['entries']}['sys:SYS004']
        self.assertTrue(entry['sheet'].endswith('.webp'))
        with Image.open(ROOT / 'web' / entry['sheet']) as image:
            self.assertEqual(image.size, (1280, 800))

    def test_startup_overview_keeps_brave_blue_and_shy_red_birds(self):
        manifest = json.loads(PACK.read_text())
        entries = {e['key']: e for e in manifest['entries']}
        with Image.open(ROOT / 'web' / entries['sys:SYS004']['sheet']) as image:
            overview = np.array(image.convert('RGB'))
        for name, expected, predicate in (
            ('BIRD', 'blue', lambda c: (c[..., 2] > c[..., 0] * 1.35) & (c[..., 2] > c[..., 1] * 1.1)),
            ('BIRD2', 'red', lambda c: (c[..., 0] > c[..., 1] * 1.7) & (c[..., 0] > c[..., 2] * 1.7)),
        ):
            sprite_entry = entries[f'sprite:{name}']
            with Image.open(ROOT / 'web' / sprite_entry['sheet']) as image:
                frame = np.array(image.convert('RGBA'))[:, 5 * 64:6 * 64]
            source_mask = (frame[:, :, 3] > 200) & predicate(frame[:, :, :3])
            icon = next(item for item in R.LEGEND_ICONS if item[0] == name)
            _, _, x, y = icon
            displayed = overview[y * 4:(y + 16) * 4, x * 4:(x + 16) * 4]
            self.assertGreater(int(source_mask.sum()), 20, f'{name} master has the expected {expected} body color')
            self.assertGreater(float(predicate(displayed[source_mask]).mean()), .8,
                               f'SYS004 startup overview displays {name} in {expected}')


class FontTests(unittest.TestCase):
    """Fonts must be bundled in the project; nothing is linked from another site."""

    def test_font_is_bundled_with_its_licence(self):
        fonts = ROOT / 'web/fonts'
        self.assertTrue((fonts / 'VT323-Regular.ttf').stat().st_size > 50_000)
        self.assertIn('SIL OPEN FONT LICENSE', (fonts / 'OFL.txt').read_text())

    def test_no_stylesheet_or_page_pulls_a_font_or_stylesheet_from_another_site(self):
        for path in (ROOT / 'web/index.html', ROOT / 'web/presentation.css'):
            text = path.read_text()
            self.assertIsNone(re.search(r'fonts\.(googleapis|gstatic)\.com|use\.typekit|fontawesome|cdnjs|jsdelivr|unpkg', text, re.I), path.name)
            self.assertIsNone(re.search(r'@import\s+url\(\s*[\'"]?https?:', text), f'{path.name} imports a remote stylesheet')
            self.assertIsNone(re.search(r'<link[^>]+rel=["\']stylesheet["\'][^>]+href=["\']https?:', text), f'{path.name} links a remote stylesheet')
        css = (ROOT / 'web/presentation.css').read_text()
        for source in re.findall(r'@font-face\s*{[^}]*?src:\s*url\(([^)]+)\)', css):
            url = source.strip('\'" ')
            self.assertFalse(re.match(r'(https?:)?//', url), f'@font-face loads {url} from another site')
            self.assertTrue((ROOT / 'web' / url).exists(), f'bundled font missing: {url}')


if __name__ == '__main__':
    unittest.main()
