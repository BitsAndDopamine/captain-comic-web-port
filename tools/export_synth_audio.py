#!/usr/bin/env python3
"""Render the optional Remastered audio: the original cues re-voiced with 1980s synth sounds.

Reads the original cue notes from web/assets/audio/sounds.json (written by export_audio.py) and
writes stereo 16-bit WAVs plus a manifest to web/assets/remastered/audio/. Output is deterministic
and skipped when the synth sources and the cue data are unchanged. Original-mode audio is untouched.
"""
from __future__ import annotations

import hashlib
import json
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth80s as S
import synth_effects as E

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'web/assets/audio/sounds.json'
OUT = ROOT / 'web/assets/remastered/audio'


def input_hash(sounds: dict) -> str:
    h = hashlib.sha256()
    for name in ('synth80s.py', 'synth_effects.py', 'export_synth_audio.py'):
        h.update((Path(__file__).resolve().parent / name).read_bytes())
    h.update(json.dumps([s['notes'] for s in sounds['sounds']], sort_keys=True).encode())
    return h.hexdigest()[:16]


def write_wav(path: Path, stereo: np.ndarray) -> float:
    data = np.round(np.clip(stereo, -1.0, 1.0) * 32767).astype('<i2')   # levels were set by each renderer
    with wave.open(str(path), 'wb') as wav:
        wav.setnchannels(2); wav.setsampwidth(2); wav.setframerate(S.SR)
        wav.writeframes(data.tobytes())
    return len(data) / S.SR


def main(force: bool = False) -> dict:
    sounds = json.loads(SOURCE.read_text())
    digest = input_hash(sounds)
    manifest_path = OUT / 'sounds.json'
    if not force and manifest_path.exists():
        old = json.loads(manifest_path.read_text())
        if old.get('inputHash') == digest and all((OUT / s['file']).exists() for s in old['sounds']):
            print(f'Synth audio up to date ({digest})')
            return old
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1988)
    entries = []
    for sound in sounds['sounds']:
        cue = sound['id']
        if cue == 'intro_theme':
            audio = E.render_theme(sound['notes'], rng)
        else:
            audio = E.EFFECTS[cue](sound['notes'], rng)
        file = f'{cue}.wav'
        duration = write_wav(OUT / file, audio)
        entries.append({'id': cue, 'event': sound['event'], 'priority': sound['priority'], 'file': file,
                        'durationSeconds': round(duration, 4), 'nominalSeconds': sound['durationSeconds'],
                        'label': sound['label']})
    manifest = {
        'format': 'WAV PCM, stereo, signed 16-bit little-endian', 'sampleRate': S.SR, 'inputHash': digest,
        'note': 'Optional Remastered audio: the original cues in 1980s-style synth voices. No new sounds or music.',
        'sounds': entries,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2))
    keep = {e['file'] for e in entries} | {'sounds.json'}
    for stale in OUT.glob('*.wav'):
        if stale.name not in keep:
            stale.unlink()   # e.g. level music from an earlier experiment
    print(f'Synth audio: {len(entries)} cues -> {OUT.relative_to(ROOT)}')
    return manifest


if __name__ == '__main__':
    main(force='--force' in sys.argv)
