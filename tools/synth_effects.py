"""1980s-synth re-voicings of the original PC-speaker cues (Remastered mode only).

Every cue follows the original's notes and timing (from `sounds.json`, which comes from COMIC.EXE), so the
single-channel priority rules keep their exact meaning; only the *voice* changes. Nothing is added: no
backing parts, no new sounds and no music. Tails (reverb/echo) ring after the nominal duration.
"""
from __future__ import annotations

import math

import numpy as np

import synth80s as S

TICK = 65_536 / 1_193_182          # seconds per original timer tick


def nominal_seconds(notes) -> float:
    return sum(n['durationTicks'] for n in notes) * TICK


def contour(notes, total: int, glide: float = 0.0) -> np.ndarray:
    """Frequency (Hz) per sample following the cue's notes; optional smoothing of the steps."""
    freq = np.zeros(total)
    cursor = 0.0
    for note in notes:
        start = int(round(cursor * S.SR)); cursor += note['durationTicks'] * TICK
        end = int(round(cursor * S.SR))
        freq[start:min(end, total)] = note['frequencyHz']
    freq[freq == 0] = notes[-1]['frequencyHz']
    freq[int(round(cursor * S.SR)):] = notes[-1]['frequencyHz']
    if glide > 0:
        width = max(3, int(glide * S.SR))
        kernel = np.ones(width) / width
        padded = np.pad(np.log(freq), (width, width), mode='edge')
        freq = np.exp(np.convolve(padded, kernel, mode='same')[width:-width])
    return freq


def note_spans(notes):
    cursor = 0.0
    for note in notes:
        yield cursor, note['durationTicks'] * TICK, note['frequencyHz']
        cursor += note['durationTicks'] * TICK


def midi_of(freq: float) -> int:
    return int(round(69 + 12 * math.log2(freq / 440.0)))


def stage(total: int):
    return np.zeros((total, 2))


def put(buffer: np.ndarray, sound: np.ndarray, start: float, gain: float = 1.0) -> None:
    s = int(round(start * S.SR))
    end = min(len(buffer), s + len(sound))
    if s < len(buffer):
        buffer[s:end] += sound[: end - s] * gain


def finish(dry: np.ndarray, rng, reverb: float = 0.0, echo: float = 0.0, echo_time: float = 0.14,
           peak: float = 0.85, tail: float = 0.0) -> np.ndarray:
    """Add reverb/echo, trim to its length and normalise to `peak`."""
    out = dry.copy()
    if echo:
        out += S.echo(dry, echo_time, 0.4, taps=4) * echo
    if reverb:
        ir = S.make_reverb(max(0.5, tail + 0.4), rng, damping=4200)
        out += S.convolve_stereo(dry, ir) * reverb * 2.0
    top = float(np.max(np.abs(out)))
    out = out * (peak / top if top else 1.0)
    # Fade the final 12 ms to avoid clicks on cut.
    fade = min(len(out), int(0.012 * S.SR))
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return out


def pitch_sweep(start_hz: float, end_hz: float, n: int, curve: float = 4.0) -> np.ndarray:
    t = np.linspace(0, 1, n)
    return end_hz + (start_hz - end_hz) * np.exp(-curve * t)


# ------------------------------------------------------------------ effects

def fx_fire(notes, rng):
    n = int(0.17 * S.SR)
    freq = pitch_sweep(1500, 230, n, 5.5)
    tone = S.saw(freq, n) * .7 + S.pulse(freq * .5, n, .3) * .5
    tone = S.swept_lowpass(tone, np.minimum(1200 + 5000 * S.expdecay(n, .045), 0.45 * S.SR), .4)
    click = S.highpass(S.noise(n, rng), 2500) * S.expdecay(n, .008) * .4
    env = S.adsr(n, .002, .05, .12, .06)
    return finish(S.pan((tone * env + click) * .8, 0.0), rng, echo=0.12, echo_time=.05, peak=.55)


def fx_enemy_hit(notes, rng):
    total = int(0.3 * S.SR)
    out = stage(total)
    put(out, S.bell(880, int(.28 * S.SR), 1.0, rng, ratio=2.76, decay=.12), 0.0, 1.2)
    put(out, S.bell(1760, int(.22 * S.SR), .9, rng, ratio=3.5, decay=.08), 0.05, 1.0)
    burst = S.bandpass(S.noise(total, rng), 3000, 1800) * S.expdecay(total, .02) * .5
    out += S.pan(burst, 0.2)
    return finish(out, rng, reverb=.12, echo=.2, echo_time=.07, peak=.62, tail=.15)


def fx_pickup(notes, rng):
    total = int((nominal_seconds(notes) + 0.9) * S.SR)
    out = stage(total)
    for i, (start, dur, freq) in enumerate(note_spans(notes)):
        m = midi_of(freq)
        put(out, S.bell(S.midi(m + 12), int(.75 * S.SR), 1.0, rng, side=-.4 + i * .27, ratio=3.5, decay=.3), start, 1.0)
        put(out, S.pluck(S.midi(m), int(.3 * S.SR), 1.0, rng, side=.2, width=.4), start, .9)
    return finish(out, rng, reverb=.22, echo=.3, echo_time=.11, peak=.8, tail=.55)


def fx_damage(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + 0.45) * S.SR)
    out = stage(total)
    freq = contour(notes, total, glide=.03)
    body = S.pulse(freq * .5, total, .35) * S.expdecay(total, .35) * .9 + S.sine(freq * .5, total) * .9
    body = S.swept_lowpass(body, np.minimum(250 + 1700 * S.expdecay(total, .1), 0.4 * S.SR), .3)
    out += S.pan(body, 0.0)
    crack = S.bandpass(S.noise(total, rng), 1800, 1200) * S.expdecay(total, .05) * .8
    out += S.pan(crack, -.1)
    put(out, S.bell(freq[0] * 4, int(.4 * S.SR), 1.0, rng, ratio=1.41, decay=.1), 0.0, .6)
    return finish(out, rng, reverb=.18, peak=.85, tail=.3)


def fx_victory_tally(notes, rng):
    total = int(0.35 * S.SR)
    out = stage(total)
    for i, (start, dur, freq) in enumerate(note_spans(notes)):
        put(out, S.pluck(freq * 4, int(.18 * S.SR), 1.0, rng, width=.5), start, 1.0)
        put(out, S.bell(freq * 8, int(.28 * S.SR), .8, rng, decay=.08), start, .6)
    return finish(out, rng, reverb=.1, echo=.18, echo_time=.06, peak=.7, tail=.2)


def fx_extra_life(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + 1.2) * S.SR)
    out = stage(total)
    for start, dur, freq in note_spans(notes):
        m = midi_of(freq)
        put(out, S.brass(S.midi(m), int((dur + .2) * S.SR), 1.0, rng), start, 1.0)
        put(out, S.bell(S.midi(m + 12), int(1.2 * S.SR), 1.0, rng, decay=.4), start, .8)
    return finish(out, rng, reverb=.28, echo=.28, echo_time=.18, peak=.88, tail=1.0)


def fx_game_over(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + 1.8) * S.SR)
    out = stage(total)
    for start, dur, freq in note_spans(notes):
        m = midi_of(freq)
        put(out, S.strings(S.midi(m), int((dur + .5) * S.SR), 1.0, rng), start, 1.3)
        put(out, S.epiano(S.midi(m + 12), int((dur + .6) * S.SR), .7, rng), start, .5)
    return finish(out, rng, reverb=.45, echo=.2, echo_time=.34, peak=.8, tail=1.6)


def fx_strip_change(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + 1.2) * S.SR)
    out = stage(total)
    for start, dur, freq in note_spans(notes):
        m = midi_of(freq)
        put(out, S.brass(S.midi(m), int((dur + .15) * S.SR), 1.0, rng), start, 1.0)
        put(out, S.pluck(S.midi(m + 12), int(.4 * S.SR), 1.0, rng, width=.5), start, .6)
    return finish(out, rng, reverb=.25, echo=.3, echo_time=.2, peak=.85, tail=.9)


def fx_death(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + 1.4) * S.SR)
    out = stage(total)
    for start, dur, freq in note_spans(notes):
        n = int((dur + .35) * S.SR)
        bend = np.geomspace(freq, freq * .92, n)
        saw_tone = S.saw(bend, n) * .7 + S.pulse(bend * .5, n, .5) * .6
        saw_tone = S.swept_lowpass(saw_tone, np.minimum(1600 * S.expdecay(n, .5) + 180, 0.4 * S.SR), .3)
        env = S.adsr(n, .01, .5, .6, .3)
        put(out, S.pan(saw_tone * env * .5, 0.0), start, 1.0)
        put(out, S.strings(freq * 2, int((dur + .5) * S.SR), 1.0, rng), start, .6)
    thump = S.sine(pitch_sweep(140, 38, int(.4 * S.SR), 6), int(.4 * S.SR)) * S.expdecay(int(.4 * S.SR), .15)
    put(out, S.pan(thump, 0), 0.0, 1.0)
    return finish(out, rng, reverb=.4, echo=.16, echo_time=.3, peak=.85, tail=1.2)


def fx_door(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + .5) * S.SR)
    freq = contour(notes, total, glide=.02)
    out = stage(total)
    t = np.arange(total) / S.SR
    cutoff = np.minimum(600 + 4200 * np.sin(np.clip(t / nominal, 0, 1) * np.pi) ** 1.5, 0.45 * S.SR)
    chorus = np.zeros((total, 2))
    for i, cents in enumerate((-12, 0, 12)):
        voice = S.saw(freq * 2.0 ** (cents / 1200.0), total, start=i * .3)
        chorus += S.pan(voice, (i - 1) * .6)
    left = S.swept_lowpass(chorus[:, 0], cutoff, .4); right = S.swept_lowpass(chorus[:, 1], cutoff, .4)
    env = S.adsr(total, .01, .2, .8, .22, hold=int(nominal * S.SR))
    out += np.stack([left, right], axis=1) * env[:, None] * .35
    whoosh = S.bandpass(S.noise(total, rng), 2500, 1600) * np.sin(np.clip(t / nominal, 0, 1) * np.pi) * .5
    out += S.pan(whoosh * env, 0.0)
    return finish(out, rng, reverb=.25, echo=.25, echo_time=.12, peak=.82, tail=.4)


def fx_contact_death(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + .7) * S.SR)
    out = stage(total)
    boom_n = int(.6 * S.SR)
    boom = S.sine(pitch_sweep(120, 34, boom_n, 5), boom_n) * S.expdecay(boom_n, .22)
    put(out, S.pan(np.tanh(boom * 1.6), 0), 0.0, 1.0)
    crash = S.noise(total, rng) * S.expdecay(total, .16)
    crash = S.swept_lowpass(crash, np.maximum(7000 * S.expdecay(total, .18), 220), .0)
    out += S.pan(crash, 0.0) * .9
    put(out, S.bell(583, int(.5 * S.SR), 1.0, rng, ratio=1.4, decay=.15), 3 * TICK, .5)
    return finish(out, rng, reverb=.3, peak=.9, tail=.6)


def fx_teleport_shift(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + .5) * S.SR)
    freq = contour(notes, total, glide=.08)
    t = np.arange(total) / S.SR
    out = stage(total)
    tremolo = .65 + .35 * np.sin(2 * np.pi * 7.5 * t)
    chorus = np.zeros((total, 2))
    for i, cents in enumerate((-10, 0, 10)):
        chorus += S.pan(S.saw(freq * 2.0 ** (cents / 1200.0) * S.vibrato(total, 6, 25, 0.0, 0.01), total, start=i * .27), (i - 1) * .6)
    cutoff = np.minimum(1000 + 3000 * np.sin(np.clip(t / nominal, 0, 1) * np.pi), 0.45 * S.SR)
    left = S.swept_lowpass(chorus[:, 0], cutoff, .5); right = S.swept_lowpass(chorus[:, 1], cutoff, .5)
    env = S.adsr(total, .03, .3, .85, .25, hold=int(nominal * S.SR))
    out += np.stack([left, right], axis=1) * (env * tremolo)[:, None] * .4
    return finish(out, rng, reverb=.3, echo=.35, echo_time=.16, peak=.8, tail=.5)


def fx_teleport(notes, rng):
    nominal = nominal_seconds(notes)
    total = int((nominal + .9) * S.SR)
    out = stage(total)
    t = np.arange(total) / S.SR
    freq = contour(notes, total, glide=.015)
    charge = int(6 * TICK * S.SR)
    wobble = freq[:total].copy()
    wob = S.supersaw_lead(220, charge, 1.0, rng, bright=1.2)
    put(out, wob, 0.0, 1.0)
    shimmer_n = int((nominal + .5) * S.SR)
    shimmer = S.highpass(S.noise(shimmer_n, rng), 3500) * np.linspace(0, 1, shimmer_n) ** 2 * .15 * S.expdecay(shimmer_n, 1.2)
    out[:shimmer_n] += S.pan(shimmer, 0.0)
    fall_start = int(charge)
    fall_n = total - fall_start
    fall_freq = freq[fall_start:]
    beam = S.saw(fall_freq, fall_n) * .8 + S.pulse(fall_freq * 2.01, fall_n, .3) * .4
    cut = np.minimum(300 + 6000 * S.expdecay(fall_n, .3), 0.45 * S.SR)
    beam = S.swept_lowpass(beam, cut, .6)
    env = S.adsr(fall_n, .004, .5, .5, .5, hold=int((nominal * S.SR) - fall_start))
    out[fall_start:] += S.pan(beam * env * .6, 0.0)
    return finish(out, rng, reverb=.4, echo=.2, echo_time=.2, peak=.88, tail=.9)


EFFECTS = {
    'sound_02': fx_door, 'sound_03': fx_contact_death, 'sound_04': fx_teleport_shift, 'sound_05': fx_victory_tally,
    'sound_06': fx_teleport, 'sound_07': fx_game_over, 'sound_08': fx_strip_change, 'sound_09': fx_death,
    'sound_10': fx_fire, 'sound_11': fx_enemy_hit, 'sound_12': fx_extra_life, 'sound_13': fx_damage, 'sound_14': fx_pickup,
}


# ------------------------------------------------------------ opening theme

def render_theme(notes, rng):
    """The original 67-note melody (exact pitches and timing, one octave up) in layered synth voices.

    Same melody, same length: no drums, bass, chords or other parts are added.
    """
    nominal = nominal_seconds(notes)
    total = int((nominal + 2.0) * S.SR)
    lead = np.zeros((total, 2))
    for start, dur, freq in note_spans(notes):
        m = midi_of(freq) + 12
        n = int((dur + .1) * S.SR)
        put(lead, S.brass(S.midi(m), n, 1.0, rng), start, 1.0)
        put(lead, S.supersaw_lead(S.midi(m), n, .8, rng), start, .7)
    out = lead + S.convolve_stereo(lead * .4, S.make_reverb(2.0, rng, 3800)) * .5
    out += S.echo(lead, 12 * TICK * .75, .4, taps=5) * .25
    top = float(np.max(np.abs(out)))
    out = S.soft_clip(out * (0.8 / top), 1.2)
    end = int((nominal + 1.4) * S.SR)
    out = out[:end]
    fade = int(.5 * S.SR)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return out * (0.9 / float(np.max(np.abs(out))))
