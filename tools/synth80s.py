"""Small offline 1980s-style synthesizer (numpy only, deterministic).

Voices: detuned supersaw lead, PWM pad, filtered saw/sub bass, plucks, FM bell and
electric piano, brass, string ensemble and analog drums, plus a delay/reverb bus and
sidechain pumping. Everything renders to float stereo arrays at SR.

No samples and no external services: every sound is computed from oscillators, filters
and noise. Filters are zero-phase FFT filters (the sweep is interpolated between a few
fixed cutoffs), so the whole engine is vectorised and fast enough to export on demand.
"""
from __future__ import annotations

import numpy as np

SR = 32_000


def midi(note: float) -> float:
    return 440.0 * 2.0 ** ((note - 69.0) / 12.0)


def seconds(samples: int) -> float:
    return samples / SR


# ----------------------------------------------------------------- oscillators

def _blep_saw(phase: np.ndarray, dt: np.ndarray) -> np.ndarray:
    y = 2.0 * phase - 1.0
    low = phase < dt
    t = phase[low] / dt[low]
    y[low] -= t + t - t * t - 1.0
    high = phase > 1.0 - dt
    t = (phase[high] - 1.0) / dt[high]
    y[high] -= t * t + t + t + 1.0
    return y


def phase_of(freq, n: int, start: float = 0.0):
    f = np.broadcast_to(np.asarray(freq, np.float64), (n,)).copy()
    dt = np.clip(f / SR, 1e-6, 0.45)
    return (start + np.cumsum(dt)) % 1.0, dt


def saw(freq, n: int, start: float = 0.0) -> np.ndarray:
    ph, dt = phase_of(freq, n, start)
    return _blep_saw(ph, dt)


def pulse(freq, n: int, width=0.5, start: float = 0.0) -> np.ndarray:
    ph, dt = phase_of(freq, n, start)
    w = np.broadcast_to(np.asarray(width, np.float64), (n,))
    second = (ph + w) % 1.0
    y = _blep_saw(ph, dt) - _blep_saw(second, dt)
    return y - np.mean(y) if n > 1 else y


def sine(freq, n: int, start: float = 0.0) -> np.ndarray:
    ph, _ = phase_of(freq, n, start)
    return np.sin(2 * np.pi * ph)


def noise(n: int, rng: np.random.Generator) -> np.ndarray:
    return rng.uniform(-1.0, 1.0, n)


# ------------------------------------------------------------------ envelopes

def adsr(n: int, a: float, d: float, s: float, r: float, hold: int | None = None) -> np.ndarray:
    """Envelope of n samples; the note is held for `hold` samples (default n - release)."""
    rs = int(r * SR)
    hold = max(1, n - rs if hold is None else hold)
    out = np.zeros(n)
    t = np.arange(n) / SR
    body = np.where(t < a, t / max(a, 1e-5), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    out[:hold] = body[:hold]
    if hold < n:
        level = out[hold - 1]
        tail = np.arange(n - hold) / max(rs, 1)
        out[hold:] = level * np.clip(1.0 - tail, 0, 1) ** 2
    return out


def expdecay(n: int, tau: float) -> np.ndarray:
    return np.exp(-np.arange(n) / SR / max(tau, 1e-4))


# -------------------------------------------------------------------- filters

def _fft_apply(x: np.ndarray, response) -> np.ndarray:
    size = 1 << int(np.ceil(np.log2(len(x) + 8)))
    spectrum = np.fft.rfft(x, size)
    freqs = np.fft.rfftfreq(size, 1 / SR)
    return np.fft.irfft(spectrum * response(freqs), size)[: len(x)]


def lowpass(x: np.ndarray, cutoff: float, res: float = 0.0, order: int = 2) -> np.ndarray:
    def h(f):
        mag = 1.0 / np.sqrt(1.0 + (f / cutoff) ** (2 * order))
        if res:
            mag = mag * (1.0 + res * np.exp(-(((f - cutoff) / (0.18 * cutoff)) ** 2)))
        return mag
    return _fft_apply(x, h)


def highpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    return _fft_apply(x, lambda f: 1.0 / np.sqrt(1.0 + (cutoff / np.maximum(f, 1e-3)) ** (2 * order)))


def bandpass(x: np.ndarray, centre: float, width: float) -> np.ndarray:
    return _fft_apply(x, lambda f: np.exp(-(((f - centre) / width) ** 2)))


def swept_lowpass(x: np.ndarray, cutoff: np.ndarray, res: float = 0.0, levels: int = 6) -> np.ndarray:
    """Low-pass whose cutoff follows `cutoff` (Hz per sample), interpolated between fixed cutoffs."""
    lo, hi = float(np.min(cutoff)), float(np.max(cutoff))
    if hi / max(lo, 1) < 1.05:
        return lowpass(x, hi, res)
    grid = np.geomspace(lo, hi, levels)
    stack = np.stack([lowpass(x, c, res) for c in grid])
    position = (np.log(np.clip(cutoff, lo, hi)) - np.log(lo)) / (np.log(hi) - np.log(lo)) * (levels - 1)
    index = np.minimum(position.astype(int), levels - 2)
    frac = position - index
    columns = np.arange(len(x))
    return stack[index, columns] * (1 - frac) + stack[index + 1, columns] * frac


# ------------------------------------------------------------------- helpers

def pan(mono: np.ndarray, position: float) -> np.ndarray:
    """Equal-power pan; position -1 (left) .. 1 (right)."""
    angle = (position + 1) * np.pi / 4
    return np.stack([mono * np.cos(angle), mono * np.sin(angle)], axis=1)


def vibrato(n: int, rate: float, cents: float, delay: float = 0.0, ramp: float = 0.3) -> np.ndarray:
    t = np.arange(n) / SR
    depth = np.clip((t - delay) / max(ramp, 1e-3), 0, 1) * cents
    return 2.0 ** (depth * np.sin(2 * np.pi * rate * t) / 1200.0)


def fit(x: np.ndarray, n: int) -> np.ndarray:
    if len(x) >= n:
        return x[:n]
    pad = np.zeros((n - len(x),) + x.shape[1:])
    return np.concatenate([x, pad])


# --------------------------------------------------------------------- voices
# Every voice returns a float stereo array of `n` samples (note + release tail).

def supersaw_lead(f: float, n: int, vel: float = 1.0, rng=None, glide_from: float | None = None,
                  bright: float = 1.0) -> np.ndarray:
    freq = np.full(n, f) if glide_from is None else np.geomspace(glide_from, f, n)
    freq = freq * vibrato(n, 5.4, 9, delay=0.18, ramp=0.4)
    out = np.zeros((n, 2))
    for i, cents in enumerate((-15, -7, 0, 7, 15)):
        osc = saw(freq * 2.0 ** (cents / 1200.0), n, start=i * 0.19)
        out += pan(osc, (i - 2) * 0.28) * (1.0 if i == 2 else 0.7)
    env = adsr(n, 0.008, 0.18, 0.72, 0.22)
    cutoff = (1800 + 5200 * bright * expdecay(n, 0.22)) * (0.8 + 0.4 * vel)
    cutoff = np.minimum(cutoff, 0.45 * SR)
    left = swept_lowpass(out[:, 0], cutoff, 0.25); right = swept_lowpass(out[:, 1], cutoff, 0.25)
    return np.stack([left, right], axis=1) * env[:, None] * 0.22 * vel


def brass(f: float, n: int, vel: float = 1.0, rng=None) -> np.ndarray:
    freq = f * vibrato(n, 5.0, 14, delay=0.25, ramp=0.5)
    out = np.zeros((n, 2))
    for i, cents in enumerate((-9, 0, 9)):
        out += pan(saw(freq * 2.0 ** (cents / 1200.0), n, start=i * 0.31), (i - 1) * 0.35)
    t = np.arange(n) / SR
    cutoff = np.minimum(900 + 3600 * np.clip(t / 0.12, 0, 1) ** 0.6 * (0.7 + 0.3 * vel), 0.45 * SR)
    env = adsr(n, 0.03, 0.2, 0.8, 0.18)
    left = swept_lowpass(out[:, 0], cutoff, 0.1); right = swept_lowpass(out[:, 1], cutoff, 0.1)
    return np.stack([left, right], axis=1) * env[:, None] * 0.2 * vel


def pwm_pad(f: float, n: int, vel: float = 1.0, rng=None, attack: float = 0.35, release: float = 0.9) -> np.ndarray:
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for i, (cents, rate, side) in enumerate(((-7, 0.37, -0.7), (7, 0.29, 0.7), (0, 0.23, 0.0))):
        width = 0.5 + 0.34 * np.sin(2 * np.pi * rate * t + i)
        out += pan(pulse(f * 2.0 ** (cents / 1200.0), n, width, start=i * 0.27), side)
    env = adsr(n, attack, 0.5, 0.85, release)
    left = lowpass(out[:, 0], 2400, 0.1); right = lowpass(out[:, 1], 2400, 0.1)
    return np.stack([left, right], axis=1) * env[:, None] * 0.16 * vel


def strings(f: float, n: int, vel: float = 1.0, rng=None) -> np.ndarray:
    freq = f * vibrato(n, 5.8, 7, delay=0.3, ramp=0.6)
    out = np.zeros((n, 2))
    for i, cents in enumerate((-12, -5, 5, 12)):
        out += pan(saw(freq * 2.0 ** (cents / 1200.0), n, start=i * 0.23), -0.8 + i * 0.53)
    env = adsr(n, 0.28, 0.4, 0.85, 0.7)
    left = lowpass(out[:, 0], 3300); right = lowpass(out[:, 1], 3300)
    return np.stack([left, right], axis=1) * env[:, None] * 0.12 * vel


def bass_moog(f: float, n: int, vel: float = 1.0, rng=None, decay: float = 0.16) -> np.ndarray:
    osc = saw(f, n) * 0.8 + pulse(f, n, 0.5) * 0.35 + sine(f * 0.5, n) * 0.9
    cutoff = np.minimum(220 + 2200 * vel * expdecay(n, decay), 0.4 * SR)
    filtered = swept_lowpass(osc, cutoff, 0.35)
    env = adsr(n, 0.003, 0.25, 0.6, 0.07)
    return pan(filtered * env * 0.34 * vel, 0.0)


def sub_bass(f: float, n: int, vel: float = 1.0, rng=None) -> np.ndarray:
    env = adsr(n, 0.02, 0.4, 0.9, 0.25)
    tone = sine(f, n) + 0.25 * sine(2 * f, n)
    return pan(tone * env * 0.36 * vel, 0.0)


def pluck(f: float, n: int, vel: float = 1.0, rng=None, side: float = 0.0, width: float = 0.3) -> np.ndarray:
    osc = pulse(f, n, width) * 0.7 + saw(f * 1.004, n) * 0.4
    cutoff = np.minimum(1100 + 4200 * vel * expdecay(n, 0.09), 0.45 * SR)
    filtered = swept_lowpass(osc, cutoff, 0.2)
    env = adsr(n, 0.002, 0.11, 0.0, 0.05) * 1.0
    return pan(filtered * env * 0.3 * vel, side)


def bell(f: float, n: int, vel: float = 1.0, rng=None, side: float = 0.0, ratio: float = 3.5, decay: float = 0.55) -> np.ndarray:
    index = 3.2 * vel * expdecay(n, 0.35) + 0.4
    carrier_phase, _ = phase_of(f, n)
    mod = np.sin(2 * np.pi * phase_of(f * ratio, n)[0])
    tone = np.sin(2 * np.pi * carrier_phase + index * mod)
    shimmer = np.sin(2 * np.pi * phase_of(f * 2.0, n)[0]) * 0.25 * expdecay(n, 0.25)
    env = adsr(n, 0.002, decay, 0.0, 0.12)
    return pan((tone + shimmer) * env * 0.28 * vel, side)


def epiano(f: float, n: int, vel: float = 1.0, rng=None, side: float = 0.0) -> np.ndarray:
    index = (1.4 + 1.6 * vel) * expdecay(n, 0.28)
    mod = np.sin(2 * np.pi * phase_of(f, n)[0])
    body = np.sin(2 * np.pi * phase_of(f, n)[0] + index * mod)
    tine = np.sin(2 * np.pi * phase_of(f * 7, n)[0] + 2.0 * np.sin(2 * np.pi * phase_of(f * 14, n)[0])) * 0.18 * expdecay(n, 0.05)
    env = adsr(n, 0.003, 0.7, 0.18, 0.2)
    return pan((body + tine) * env * 0.3 * vel, side)


def chip_square(f: float, n: int, vel: float = 1.0, rng=None, side: float = 0.0, width: float = 0.25) -> np.ndarray:
    osc = pulse(f, n, width)
    env = adsr(n, 0.002, 0.08, 0.55, 0.04)
    return pan(lowpass(osc, 7000) * env * 0.2 * vel, side)


# --------------------------------------------------------------------- drums

def kick(rng, length: float = 0.38, vel: float = 1.0) -> np.ndarray:
    n = int(length * SR)
    t = np.arange(n) / SR
    freq = 46 + 130 * np.exp(-t / 0.028)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.16)
    click = lowpass(noise(n, rng), 3500) * np.exp(-t / 0.004) * 0.35
    return pan(np.tanh((body * 1.3 + click) * 1.4) * 0.8 * vel, 0.0)


def snare(rng, length: float = 0.42, vel: float = 1.0) -> np.ndarray:
    n = int(length * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(190 + 80 * np.exp(-t / 0.02)) / SR) * np.exp(-t / 0.07) * 0.5
    hiss = highpass(noise(n, rng), 1500) * np.exp(-t / 0.11)
    return pan(np.tanh((tone + hiss * 0.75) * 1.3) * 0.7 * vel, 0.05)


def clap(rng, length: float = 0.3, vel: float = 1.0) -> np.ndarray:
    n = int(length * SR)
    t = np.arange(n) / SR
    bursts = sum(np.exp(-np.clip(t - d, 0, None) / 0.016) * (t >= d) for d in (0.0, 0.011, 0.023)) * 0.6
    tail = np.exp(-t / 0.09) * (t >= 0.03)
    body = bandpass(noise(n, rng), 1500, 900) * (bursts + tail * 0.8)
    return pan(body * 1.6 * vel, -0.05)


def hat(rng, open_: bool = False, vel: float = 1.0) -> np.ndarray:
    n = int((0.28 if open_ else 0.07) * SR)
    t = np.arange(n) / SR
    body = highpass(noise(n, rng), 7000) * np.exp(-t / (0.09 if open_ else 0.018))
    return pan(body * 0.5 * vel, 0.3)


def tom(rng, pitch: float = 110, vel: float = 1.0, length: float = 0.45) -> np.ndarray:
    n = int(length * SR)
    t = np.arange(n) / SR
    freq = pitch * (1 + 0.8 * np.exp(-t / 0.05))
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t / 0.18)
    return pan(np.tanh(body * 1.4) * 0.8 * vel, -0.3 if pitch > 100 else 0.3)


# ------------------------------------------------------------------- effects

def make_reverb(seconds_: float, rng, damping: float = 3500.0) -> np.ndarray:
    n = int(seconds_ * SR)
    t = np.arange(n) / SR
    channels = []
    for _ in range(2):
        ir = noise(n, rng) * np.exp(-t / (seconds_ / 4.2))
        ir = lowpass(ir, damping, order=1)
        ir[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
        channels.append(ir)
    stack = np.stack(channels, axis=1)
    return stack / np.sqrt((stack ** 2).sum(axis=0).max() + 1e-9) * 0.9


def convolve_stereo(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    size = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    out = np.zeros((len(x), 2))
    for ch in range(2):
        spectrum = np.fft.rfft(x[:, ch], size) * np.fft.rfft(ir[:, ch], size)
        out[:, ch] = np.fft.irfft(spectrum, size)[: len(x)]
    return out


def echo(x: np.ndarray, delay: float, feedback: float = 0.38, taps: int = 6, cutoff: float = 3200.0,
         ping_pong: bool = True) -> np.ndarray:
    """Feedback echo built from decaying shifted copies; each repeat is darker. Returns only the wet echoes."""
    shift = int(delay * SR)
    wet = np.zeros_like(x)
    current = x
    for k in range(1, taps + 1):
        current = np.stack([lowpass(current[:, 0], cutoff, order=1), lowpass(current[:, 1], cutoff, order=1)], axis=1)
        gain = feedback ** k
        moved = np.zeros_like(x)
        start = shift * k
        if start >= len(x):
            break
        moved[start:] = current[: len(x) - start]
        if ping_pong and k % 2:
            moved = moved[:, ::-1]
        wet += moved * gain
        current = moved if not ping_pong else moved
    return wet


def sidechain(n: int, beat_samples: np.ndarray, depth: float = 0.6, release: float = 0.22) -> np.ndarray:
    """Pumping gain that ducks at every beat start in `beat_samples`, recovering over `release` seconds."""
    gain = np.ones(n)
    tau = release * SR / 3.0
    for start in beat_samples:
        start = int(start)
        if start >= n:
            continue
        length = min(n - start, int(release * SR * 2))
        gain[start:start + length] = np.minimum(gain[start:start + length],
                                                1 - depth * np.exp(-np.arange(length) / tau))
    return gain


def soft_clip(x: np.ndarray, drive: float = 1.0) -> np.ndarray:
    return np.tanh(x * drive) / np.tanh(drive)


def to_int16(stereo: np.ndarray, peak: float = 0.9) -> np.ndarray:
    top = float(np.max(np.abs(stereo)))
    scaled = stereo * (peak / top if top > 0 else 1.0)
    return np.round(np.clip(scaled, -1, 1) * 32767).astype('<i2')


class Stem:
    """A stereo accumulator with note placement helpers."""

    def __init__(self, n: int):
        self.n = n
        self.data = np.zeros((n, 2))

    def add(self, sound: np.ndarray, start: int, gain: float = 1.0) -> None:
        if start >= self.n or start + len(sound) <= 0:
            return
        s0 = max(0, -start)
        end = min(len(sound), self.n - start)
        self.data[start + s0:start + end] += sound[s0:end] * gain
