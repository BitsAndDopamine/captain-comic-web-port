# Action sounds and the original speaker channel

`tools/export_audio.py` now associates all 14 tables with confirmed callers and
their CL priority in the EXEPACK-decompressed image. WAV filenames/IDs are stable.
The normal web exporter also regenerates the audio manifest and WAVs.

| Action event | Cue | Priority | Original call image offset(s) |
|---|---|---:|---|
| `intro` | `intro_theme` | 4 | `0448`, `14e2` (also reused by the ending) |
| `door` | `sound_02` | 4 | `10d3`, `1144` |
| `contactDeath` | `sound_03` | 4 | `1252` |
| `teleportShift` | `sound_04` | 2 | `1346` |
| `victoryTally` | `sound_05` | 3 | `149a`, `14be` |
| `teleport` | `sound_06` | 4 | `1542`, `15ca` |
| `gameOver` | `sound_07` | 2 | `1435` |
| `stripChange` | `sound_08` | 4 | `1a91` |
| `death` | `sound_09` | 4 | `1860` |
| `fire` | `sound_10` | 0 | `2035` |
| `enemyHit` | `sound_11` | 1 | `212c` |
| `extraLife` | `sound_12` | 4 | `2139` |
| `damage` | `sound_13` | 2 | `2206` |
| `pickup` | `sound_14` | 3 | `2506` |

The INT 3 handler at `0x086f` ignores a new cue if its CL priority is **lower**
than the current cue's priority. Equal or greater priority replaces the current
sequence; there is no mixing and no queue. The browser's `SoundChannel` follows
that rule. For example, firing cannot interrupt a door/extra-life cue, but repeated
successful shots can restart the firing beep. A Game Over cue request can itself be
suppressed while the higher-priority life-loss sound is still active, as in the EXE.

## Gameplay integration

- A firing beep is requested only when a projectile slot is actually allocated,
  not merely when Space/Fire is held, energy is empty or all slots are occupied.
- Doors request a cue once at departure and once after the three-tick arrival wait.
  Connected left/right strip crossings request `stripChange`; debug selectors do
  not invent a second door or level sound.
- Pickups request their cue once on collection. A treasure/full-shield pickup or
  score milestone can then request the higher-priority extra-life cue, including
  an award converted to points at the spare-life cap.
- Shield hits request `damage`; an already-empty shield starts `contactDeath`.
  The shared life-loss cue starts after the explosion and two-tick wait (or after
  the optional one-tick fall crop plus two blank ticks for falling). Game Over
  requests its cue after its own one-tick wait, not each render frame. Guarded
  enemy contacts during the explosion can request `damage` even at zero shield;
  original single-channel priorities still decide which requests are audible.
- Startup uses the same player for the theme, stops it when leaving the legend,
  and requests `teleport` once when arrival-effect frames begin. The silent startup
  life-counter setup remains silent, matching the muted EXE initialization.
- Wand shift now requests `teleportShift` once when Caps Lock activates the owned
  Wand while grounded; its six-tick effect is distinct from startup arrival.
- Victory tally requests its cue for every original bonus increment; the ending
  reuses the theme. Its later Game Over panel intentionally has no Game Over cue.

## Browser behavior

Assets are fetched ahead of time; a real key/click creates/resumes Web Audio and
decodes the buffers. Before that gesture, action requests are discarded rather
than accumulating. During decoding, at most the latest highest-priority cue is
pending. Mute/restart invalidates pending requests and stops the current source.
Unavailable/blocked audio does not stop gameplay. Restart reuses the same audio
context; it does not leak a new context for each run.

F1 enables sound, F2 disables it; the footer Sound button toggles the same setting.
`window.__audio` exposes the controller for inspection. Unit tests cover event
mapping, priority replacement/rejection, expiry, stop/mute and life-system events.

## Remastered: 1980s synth voices (same cues, nothing added)

With **Remastered** on, the 14 original cues (the opening/ending theme and the 13 action sounds) are
played in 1980s-synth voices instead of the PC-speaker square wave. Original mode is unchanged. The
Remastered pack adds **no** new sounds and **no** background music: the game has no music while playing,
as in 1988, and still does not.

- `tools/synth80s.py` is a small numpy synthesizer (band-limited saw/pulse oscillators, supersaw and brass
  voices, FM bell, plucks, filter sweeps, delay and reverb). `tools/synth_effects.py` renders each cue from
  the original note list in `web/assets/audio/sounds.json`, so pitches, order and timing match the EXE:
  door = a filtered saw sweep, shield damage and death = low pulse thuds, pickup = a bell/pluck arpeggio
  (D F# A D), extra life / strip change / Game Over = the original notes on brass or strings, and so on.
  The opening theme is the exact 67-note melody (one octave up) on layered brass/supersaw with echo and
  reverb, with no added drums, bass or chords.
- `tools/export_synth_audio.py` (run by the normal exporter, cached by source hash) writes stereo 16-bit
  32 kHz WAVs and a manifest to `web/assets/remastered/audio/` (about 5 MB, generated and git-ignored).
- **Priority rule unchanged:** the single channel still ends a cue at the *original* duration
  (`nominal`), not at the synth buffer length, so a reverb tail never blocks a later shot. The tail keeps
  ringing until the same or a higher-priority cue replaces it. `SoundChannel.play(..., duration)` carries this.
- `GameAudio.setSynth(enabled)` follows the Remastered toggle (it also starts fetching early when the saved
  preference is on). A missing or undecodable synth buffer falls back to the PC-speaker cue.
- Tests: `tests/test_synth_audio.py` (levels, durations, original pitches in every melodic cue, all 67 theme
  notes present, nothing exported beyond the 14 cues) and `tests/test_synth_voices.mjs`.
- I cannot listen to audio, so the voices were verified by measurement (pitch, timing, level, spectrum),
  not by ear. Tune levels or timbres in `synth_effects.py` if something sounds off.
