# Frame presentation and fixed-tick gameplay

The canvas renders on every `requestAnimationFrame` callback available from the
browser. There is no frame-rate switch or saved animation preference. On an active
tab, drawing follows the display/browser cadence; browsers may throttle background
tabs or slower devices.

Moving actors and the camera are interpolated for display between original
simulation ticks. This is presentation only; game state remains on the recovered
DOS clock:

- Movement, jumps, collisions, enemy AI/spawning and pickups keep their original timing.
- Fireballs, energy/shield recharge, scoring and audio keep their original timing.
- Startup, doors, death, victory, effects and sprite-frame sequences keep their original timing.
- Input polling continues independently of rendering.

Displayed movement can trail collision state by up to one original tick (about
55 ms). Transitions, spawns, teleports and scene changes reset the visual history
instead of sliding actors across the screen. Remastered and Original use the same
presentation cadence; only their artwork and optional painted collision differ.

`web/src/animation.js` contains the always-on render-only `VisualTimeline`.
`web/src/main.js` advances the game on its fixed simulation clock and draws on
every browser animation frame.

```sh
node --test tests/test_animation.mjs
```

Tests cover interpolation at different frame fractions, unchanged gameplay state,
transition resets, integer pixel destinations, and preserved door/victory timing.
