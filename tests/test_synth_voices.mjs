import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import test from 'node:test';
import { GameAudio, SoundChannel } from '../web/src/audio.js';

const manifest = JSON.parse(readFileSync(new URL('../web/assets/audio/sounds.json', import.meta.url)));
const synthUrl = new URL('../web/assets/remastered/audio/sounds.json', import.meta.url);

function audioWith({ synth }) {
  const starts = [];
  const backend = { currentTime: 0, start(buffer, volume) { starts.push({ buffer, volume }); return { stop() {} }; } };
  const audio = Object.assign(Object.create(GameAudio.prototype), {
    enabled: true, failed: false, context: { state: 'running' }, channel: new SoundChannel(backend), manifest,
    epoch: 0, pending: null, synth,
    nominal: new Map(manifest.sounds.map(s => [s.id, s.durationSeconds])),
    buffers: new Map(manifest.sounds.map(s => [s.id, { tag: 'pc', duration: s.durationSeconds }])),
    synthBuffers: new Map(manifest.sounds.map(s => [s.id, { tag: 'synth', duration: s.durationSeconds + 1.5 }])),
  });
  return { audio, starts, backend };
}

test('Remastered uses synth voices; Original keeps the PC-speaker buffers', () => {
  const remastered = audioWith({ synth: true }), original = audioWith({ synth: false });
  remastered.audio.playEvent('pickup'); original.audio.playEvent('pickup');
  assert.equal(remastered.starts[0].buffer.tag, 'synth');
  assert.equal(original.starts[0].buffer.tag, 'pc');
});

test('priority timing follows the original cue length, not the synth tail', () => {
  const { audio, backend, starts } = audioWith({ synth: true });
  assert.equal(audio.playEvent('door'), true);                   // priority 4, nominal 0.49 s, synth buffer 2 s
  assert.equal(audio.playEvent('fire'), false);
  backend.currentTime = 0.5;                                      // original cue is over, the tail still rings
  assert.equal(audio.playEvent('fire'), true);
  assert.equal(starts.length, 2);
});

test('a missing synth buffer falls back to the original cue', () => {
  const { audio, starts } = audioWith({ synth: true });
  audio.synthBuffers.delete('sound_14');
  audio.playEvent('pickup');
  assert.equal(starts[0].buffer.tag, 'pc');
});

test('setSynth only switches the voice: no music, no extra channel', () => {
  const audio = Object.assign(Object.create(GameAudio.prototype), { synth: false });
  audio.ensureSynth = () => { audio.requested = true; };
  audio.setSynth(true);
  assert.equal(audio.synth, true); assert.equal(audio.requested, true);
  audio.setSynth(false);
  assert.equal(audio.synth, false);
  for (const name of ['setMusic', 'musicPlayer', 'applyMusic', 'loadMusic', 'createMusic']) {
    assert.equal(name in GameAudio.prototype || name in audio, false, `${name} must not exist`);
  }
});

test('the synth pack mirrors the original cues exactly and adds nothing', { skip: !existsSync(synthUrl) }, () => {
  const synth = JSON.parse(readFileSync(synthUrl));
  assert.deepEqual(synth.sounds.map(s => s.id).sort(), manifest.sounds.map(s => s.id).sort());
  for (const s of synth.sounds) assert.equal(s.priority, manifest.sounds.find(o => o.id === s.id).priority);
  assert.equal(synth.music, undefined);
  assert.deepEqual(Object.keys(synth).sort(), ['format', 'inputHash', 'note', 'sampleRate', 'sounds']);
});
