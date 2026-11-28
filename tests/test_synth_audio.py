"""Remastered 1980s-synth voices of the original cues (nothing is added)."""
import json
from pathlib import Path
import sys
import unittest
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import synth80s as S
import synth_effects as E

AUDIO = ROOT / 'web/assets/remastered/audio'
ORIGINAL = json.loads((ROOT / 'web/assets/audio/sounds.json').read_text())


def load(name):
    with wave.open(str(AUDIO / name)) as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (2, 2, S.SR)
        return np.frombuffer(wav.readframes(wav.getnframes()), '<i2').reshape(-1, 2) / 32768


class VoiceTests(unittest.TestCase):
    def test_effects_are_deterministic_for_a_seed(self):
        notes = next(s for s in ORIGINAL['sounds'] if s['id'] == 'sound_14')['notes']
        a = E.fx_pickup(notes, np.random.default_rng(5)); b = E.fx_pickup(notes, np.random.default_rng(5))
        np.testing.assert_array_equal(a, b)


class ExportedAudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (AUDIO / 'sounds.json').exists():
            raise unittest.SkipTest('Synth audio not exported')
        cls.manifest = json.loads((AUDIO / 'sounds.json').read_text())

    def test_no_music_or_extra_sounds_are_exported(self):
        self.assertNotIn('music', self.manifest)
        self.assertEqual(sorted(p.name for p in AUDIO.glob('*.wav')), sorted(s['file'] for s in self.manifest['sounds']))
        self.assertEqual(len(self.manifest['sounds']), 14)
        self.assertFalse(hasattr(E, 'M'), 'no level-music composer is linked in')

    def test_theme_has_the_original_length_and_only_the_melody(self):
        notes = next(s for s in ORIGINAL['sounds'] if s['id'] == 'intro_theme')['notes']
        data = load('intro_theme.wav').mean(axis=1)
        nominal = E.nominal_seconds(notes)
        self.assertGreaterEqual(len(data) / S.SR, nominal)
        self.assertLessEqual(len(data) / S.SR, nominal + 2.0)
        # No drums: nothing outside the melody's pitch range carries low-frequency energy.
        power = np.abs(np.fft.rfft(data[:int(nominal * S.SR)])) ** 2; f = np.fft.rfftfreq(int(nominal * S.SR), 1 / S.SR)
        self.assertLess(power[(f > 20) & (f < 120)].sum() / power.sum(), .03)

    def test_manifest_mirrors_every_original_cue(self):
        originals = {s['id']: s for s in ORIGINAL['sounds']}
        self.assertEqual({s['id'] for s in self.manifest['sounds']}, set(originals))
        for sound in self.manifest['sounds']:
            original = originals[sound['id']]
            self.assertEqual((sound['event'], sound['priority']), (original['event'], original['priority']))
            self.assertEqual(sound['nominalSeconds'], original['durationSeconds'])

    def test_cues_cover_the_original_length_without_clipping_and_keep_relative_loudness(self):
        peaks = {}
        for sound in self.manifest['sounds']:
            data = load(sound['file'])
            duration = len(data) / S.SR
            self.assertGreaterEqual(duration, sound['nominalSeconds'] - .02, sound['id'])
            self.assertLessEqual(duration, sound['nominalSeconds'] + 2.5, sound['id'])
            self.assertTrue(np.isfinite(data).all())
            peaks[sound['id']] = float(np.abs(data).max())
            self.assertLessEqual(peaks[sound['id']], .95, sound['id'])
            self.assertGreaterEqual(peaks[sound['id']], .4, sound['id'])
            self.assertLess(np.abs(data[-1]).max(), .01, f"{sound['id']} ends without a click")
        self.assertLess(peaks['sound_10'], peaks['sound_14'], 'repeated fire is quieter than a pickup')

    def test_synth_cues_keep_the_original_pitches(self):
        def peak_near(segment, target):
            spectrum = np.abs(np.fft.rfft(segment * np.hanning(len(segment)), 1 << 16)); f = np.fft.rfftfreq(1 << 16, 1 / S.SR)
            band = (f > target * .97) & (f < target * 1.03)
            return spectrum[band].max() > 2.5 * np.median(spectrum[(f > target * .5) & (f < target * 2.2)])
        for cue, octave in (('sound_14', 1), ('sound_12', 1), ('sound_08', 1)):
            notes = next(s for s in ORIGINAL['sounds'] if s['id'] == cue)['notes']
            data = load(f'{cue}.wav').mean(axis=1)
            start, hits = 0.0, 0
            for note in notes:
                dur = note['durationTicks'] * E.TICK
                segment = data[int((start + dur * .15) * S.SR):int((start + dur * .95) * S.SR)]
                hits += peak_near(segment, S.midi(E.midi_of(note['frequencyHz'])) * 2 ** octave) or peak_near(segment, S.midi(E.midi_of(note['frequencyHz'])))
                start += dur
            self.assertEqual(hits, len(notes), cue)

    def test_theme_plays_every_original_melody_note_at_its_pitch(self):
        notes = next(s for s in ORIGINAL['sounds'] if s['id'] == 'intro_theme')['notes']
        data = load('intro_theme.wav').mean(axis=1)
        cursor, found = 0.0, 0
        for note in notes:
            dur = note['durationTicks'] * E.TICK
            segment = data[int((cursor + dur * .25) * S.SR):int((cursor + dur * .85) * S.SR)]; cursor += dur
            spectrum = np.abs(np.fft.rfft(segment * np.hanning(len(segment)), 1 << 16)); f = np.fft.rfftfreq(1 << 16, 1 / S.SR)
            target = note['frequencyHz'] * 2
            band = (f > target * .97) & (f < target * 1.03)
            found += spectrum[band].max() > 2.0 * np.median(spectrum[(f > target * .5) & (f < target * 2.2)])
        self.assertGreaterEqual(found / len(notes), .95)



if __name__ == '__main__':
    unittest.main()
