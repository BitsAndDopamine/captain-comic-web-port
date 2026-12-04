import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { VisualTimeline } from '../web/src/animation.js';
import { Game } from '../web/src/main.js';
import { doorArrival } from '../web/src/doors.js';

const json = path => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const assets = Object.fromEntries(['areas', 'world', 'mechanics', 'startup', 'sprites', 'hud'].map(name => [name, json(`../web/assets/${name}.json`)]));
assets.levels = {}; assets.tiles = {}; assets.hudImgs = { items: {} };
assets.sys = Object.fromEntries(['SYS000', 'SYS001', 'SYS002', 'SYS003', 'SYS004', 'SYS005'].map(name => [name, { img: name }]));
for (const [name, sprite] of Object.entries(assets.sprites)) sprite.img = name;
for (const area of assets.world.areas) {
  assets.levels[area.area] = json(`../web/assets/levels/${area.area}.json`);
  assets.tiles[area.area] = { ...json(`../web/assets/tiles/${area.area}.json`), img: area.area };
}
const context = () => {
  const calls = [];
  return { calls, save() {}, restore() {}, beginPath() {}, rect() {}, clip() {}, fillRect() {}, fillText() {},
    drawImage(...args) { calls.push(args); } };
};
const simpleGame = () => ({ world: {}, camX: 24, camY: 0, player: { x: 100, y: 96 },
  enemies: [{ xUnits: 20, yUnits: 10, state: 1 }], fireballs: [{ x: 112, y: 104 }] });

test('the frame-rate switcher and saved animation mode are removed; canvas draws per animation frame', () => {
  const html = readFileSync(new URL('../web/index.html', import.meta.url), 'utf8');
  const main = readFileSync(new URL('../web/src/main.js', import.meta.url), 'utf8');
  assert.doesNotMatch(html, /animation-toggle|Animation: (Original|30 FPS)/);
  assert.doesNotMatch(main, /AnimationMode|animationMode|shouldDraw|captain-comic\.animation\.v1/);
  assert.match(main, /drawOpening\(now\);\s*requestAnimationFrame\(frame\);/);
});

test('the first render uses current positions until a second simulation snapshot exists', () => {
  const timeline = new VisualTimeline(), game = simpleGame();
  timeline.capture(game);
  const view = timeline.sample(game, 0.5);
  assert.deepEqual([view.player.x, view.player.y], [game.player.x, game.player.y]);
  assert.deepEqual([view.enemies[0].xUnits, view.enemies[0].yUnits], [game.enemies[0].xUnits, game.enemies[0].yUnits]);
  assert.deepEqual([view.fireballs[0].x, view.fireballs[0].y], [game.fireballs[0].x, game.fireballs[0].y]);
});

test('rendering interpolates player, enemies, fireballs and camera without modifying game objects', () => {
  const timeline = new VisualTimeline(), game = simpleGame(); timeline.capture(game);
  game.camX += 8; game.player.x += 8; game.player.y -= 16; game.enemies[0].xUnits--;
  game.fireballs[0].x += 16; game.fireballs[0].y += 8;
  const before = JSON.stringify(game), view = timeline.sample(game, 0.5);
  assert.deepEqual([view.camX, view.player.x, view.player.y], [28, 104, 88]);
  assert.equal(view.enemies[0].xUnits, 19.5);
  assert.deepEqual([view.fireballs[0].x, view.fireballs[0].y], [120, 108]);
  assert.equal(JSON.stringify(game), before);
});

test('new shots interpolate from their origin, but removed shots/enemies never linger', () => {
  const timeline = new VisualTimeline(), game = simpleGame(); timeline.capture(game);
  const shot = { x: 100, y: 80 }; game.fireballs.push(shot); timeline.rememberFireball(shot); shot.x += 16;
  assert.equal(timeline.sample(game, 0.5).fireballs[1].x, 108);
  game.fireballs = []; game.enemies = [];
  const view = timeline.sample(game, 0.5); assert.deepEqual(view.fireballs, []); assert.deepEqual(view.enemies, []);
});

test('teleports, strip changes, respawns, new spawns and death/victory/door boundaries snap cleanly', () => {
  for (const change of [g => { g.world = {}; }, g => { g.player = { ...g.player }; },
    g => { g.doorTransition = { stage: 'arrival' }; }, g => { g.deathTransition = { stage: 'explosion' }; },
    g => { g.victory = { active: true, stage: 'departure' }; }]) {
    const timeline = new VisualTimeline(), game = simpleGame(); timeline.capture(game);
    game.player.x += 8; change(game);
    assert.equal(timeline.sample(game, 0).player, game.player);
    assert.equal(timeline.previous, null);
  }
  const timeline = new VisualTimeline(), game = simpleGame(); timeline.capture(game);
  game.player.x += 100; game.camX += 100; game.enemies[0].state = 0;
  let view = timeline.sample(game, 0.5);
  assert.equal(view.player, game.player); assert.equal(view.camX, game.camX); assert.equal(view.enemies[0], game.enemies[0]);
  game.enemies[0].state = 0; timeline.capture(game); game.enemies[0].state = 1; game.enemies[0].xUnits = 200;
  assert.equal(timeline.sample(game, 0).enemies[0], game.enemies[0]);
});

test('pause freezes the last interpolated pose; resetting the timeline restores current positions', () => {
  const timeline = new VisualTimeline(), game = simpleGame(); timeline.capture(game);
  game.player.x += 8; assert.equal(timeline.sample(game, 0.25).player.x, 102);
  game.paused = true;
  assert.equal(timeline.sample(game, 0.9).player.x, 102);
  timeline.reset(); assert.equal(timeline.sample(game, 0).player.x, 108);
});

const state = game => JSON.stringify({ area: game.area, strip: game.world.stripIndex,
  camX: game.camX, camY: game.camY, clock: game.dosTickAccumulator,
  life: { ...game.life, onSound: undefined }, weapon: game.weapon, recharge: game.weaponRechargeTicks, colas: game.colas,
  inventory: [...game.inventory], pickups: [...game.collectedPickups], pickupPhase: game.pickupPhase,
  player: game.player, enemies: game.enemies, fireballs: game.fireballs, scheduler: game.enemyScheduler,
  death: game.deathTransition, door: game.doorTransition, wand: game.wandTransition, victory: game.victory });

test('render interpolation leaves gameplay, enemy AI, firing, pickups, tools and death unchanged', () => {
  const original = new Game(assets), interpolated = new Game(assets);
  for (const game of [original, interpolated]) {
    game.colas = 5; game.weapon = 12; game.life.shield = 6; game.life.refillTicks = 0;
    for (const item of ['boots', 'corkscrew', 'key', 'wand', 'lantern']) game.inventory.add(item);
  }
  const ctx = context();
  for (let n = 0; n < 1200; n++) {
    const input = { right: n % 240 < 180, left: n % 240 >= 180, jump: n % 90 < 15,
      jumpPressed: n % 90 === 0, fire: n % 120 < 30, teleportPressed: n % 277 === 0 };
    original.step(input); interpolated.step(input);
    original.draw(ctx, n * 1000 / 60); interpolated.draw(ctx, n * 1000 / 60, { animationAlpha: n % 4 / 4 });
    assert.equal(state(interpolated), state(original), `step ${n}`);
    ctx.calls.length = 0;
  }
});

test('door animations, checkpoints and victory timers keep their original durations while rendering is interpolated', () => {
  const original = new Game(assets), interpolated = new Game(assets);
  for (const game of [original, interpolated]) {
    game.inventory.add('key'); game.loadStrip(2);
    Object.assign(game.player, doorArrival(game.player, assets.sprites.PLAYER, game.world.stripData.doors[0]), { onGround: true });
    game.updateCamera(); game.step({ doorPressed: true });
  }
  const ctx = context();
  for (let n = 0; n < 150; n++) {
    original.step({}); interpolated.step({}); interpolated.draw(ctx, n, { animationAlpha: 0.4 });
    assert.equal(state(interpolated), state(original), `door step ${n}`); ctx.calls.length = 0;
  }
  for (const game of [original, interpolated]) {
    for (const item of ['gems', 'gold', 'crown']) game.inventory.add(item);
    game.armVictory();
  }
  for (let n = 0; n < 700; n++) {
    original.step({}); interpolated.step({}); interpolated.draw(ctx, n, { animationAlpha: 0.5 });
    assert.equal(state(interpolated), state(original), `victory step ${n}`); ctx.calls.length = 0;
  }
});

test('always-on render interpolation uses integer destinations and resets to current poses', () => {
  const game = new Game(assets), ctx = context();
  game.dosTickAccumulator = 1; game.step({ right: true, fire: true });
  game.visuals.reset();
  game.draw(ctx, 0); const baseline = [...ctx.calls]; ctx.calls.length = 0;
  game.visuals.capture(game); game.player.x += 8; game.camX += 8;
  game.draw(ctx, 0, { animationAlpha: 0.33 });
  assert.ok(ctx.calls.every(call => call.slice(call.length === 3 ? 1 : 5).every(Number.isInteger)));
  game.player.x -= 8; game.camX -= 8; game.visuals.reset(); ctx.calls.length = 0;
  game.draw(ctx, 0); assert.deepEqual(ctx.calls, baseline);
});

test('higher render cadence retains artwork frames and HUD states at each original tick', () => {
  const original = new Game(assets), interpolated = new Game(assets);
  for (const game of [original, interpolated]) { game.colas = 5; game.weapon = 12; game.life.shield = 6; }
  const spriteNames = new Set(Object.keys(assets.sprites));
  const sourceFrames = calls => calls.filter(call => spriteNames.has(call[0]))
    .map(call => call.length === 9 ? call.slice(0, 5) : call.slice(0, 1));
  const a = context(), b = context();
  for (let n = 0; n < 200; n++) {
    const input = { right: true, fire: n % 50 < 20, jump: n % 60 < 12, jumpPressed: n % 60 === 0 };
    original.step(input); interpolated.step(input);
    original.draw(a, n * 1000 / 60, { animationAlpha: 1 }); interpolated.draw(b, n * 1000 / 60, { animationAlpha: 1 });
    assert.deepEqual(sourceFrames(b.calls), sourceFrames(a.calls), `artwork/HUD source frames at step ${n}`);
    a.calls.length = 0; b.calls.length = 0;
  }
});

test('the footer shows the version, monochrome toggle and Slop remaster button', () => {
  const html = readFileSync(new URL('../web/index.html', import.meta.url), 'utf8');
  assert.match(html, /id="remastered-toggle"[^>]*data-icon="🫟"[^>]*>Slop remaster<\/button>/);
  assert.match(html, /id="monochrome-toggle"[^>]*aria-pressed="false"[^>]*>Monochrome: off<\/button>/);
  assert.match(html, /<span id="footer-version" aria-label="Version 1\.6">1\.6<\/span>\s*<a id="repo-link"/,
    'version 1.6 appears immediately beside the GitHub link');
  assert.match(html, /href="presentation\.css\?v=[^"]+"/, 'style URL is versioned so browsers refresh icon/link layout');
  assert.doesNotMatch(html, /animation-toggle|Animation: (Original|30 FPS)/);
  const hintStart = html.indexOf('id="game-hint"'), hintEnd = html.indexOf('</span>', hintStart);
  const linkStart = html.indexOf('<a id="repo-link"'), linkEnd = html.indexOf('</a>', linkStart);
  assert.ok(hintStart >= 0 && hintEnd > hintStart && !html.slice(hintStart, hintEnd).includes('repo-link'),
    'repository link is not inside the black hint box');
  assert.match(html.slice(linkStart, linkEnd + 4), /<a id="repo-link"[^>]*>github<\/a>/);
  assert.doesNotMatch(html.slice(linkStart, linkEnd + 4), /hidden|GitHub repo/i);
  for (const icon of ['♫', 'Ⅱ', '★', '↩', '▶', '⚙', '□', '☰']) assert.ok(html.includes(`data-icon="${icon}"`), `footer icon ${icon}`);
  const main = readFileSync(new URL('../web/src/main.js', import.meta.url), 'utf8');
  assert.match(main, /'Slop remaster…'/); assert.match(main, /'Slop remaster unavailable'/);
  assert.match(main, /monochromeButton\.addEventListener\('click'/);
  assert.match(main, /classList\.toggle\('monochrome-mode', enabled\)/);
  assert.match(main, /monochromeButton\.addEventListener\('click',[\s\S]*?if \(!startup\.active && !menu\.frozen && !inputSetup\.active\) canvas\.focus\(\);/,
    'monochrome clicks restore game keyboard focus during active play');
  assert.doesNotMatch(main, /repoLink|repo-link\.hidden/);
  assert.doesNotMatch(main, /AnimationMode|animationMode|shouldDraw|captain-comic\.animation\.v1|30 FPS/);
  assert.match(main, /drawOpening\(now\);\s*requestAnimationFrame\(frame\);/);
  assert.match(main, /remasteredButton\.disabled = mode\.loading/);
  assert.match(main, /setAttribute\('aria-busy', String\(mode\.loading\)\)/);
  const styles = readFileSync(new URL('../web/presentation.css', import.meta.url), 'utf8');
  assert.match(styles, /#repo-link\s*\{[^}]*position:\s*absolute[^}]*z-index:\s*1201/s,
    'repository link is pinned into the footer corner above fullscreen menus');
  assert.match(styles, /#footer-version\s*\{[^}]*position:\s*absolute[^}]*z-index:\s*1201/s,
    'version is pinned beside the GitHub link above fullscreen menus');
  assert.match(styles, /#game-shell\.monochrome-mode #display[^}]*grayscale\(1\)/,
    'monochrome filters the rendered game display rather than editing its images');
  assert.match(styles, /button\[data-icon\]::before\s*\{\s*content:\s*attr\(data-icon\)/);
  assert.match(styles, /#remastered-toggle\[aria-busy='true'\]::after/);
  assert.match(styles, /@keyframes remaster-loading-spin/);
  assert.match(styles, /prefers-reduced-motion:\s*reduce/);
  assert.doesNotMatch(main, /textContent = [^;]*'Remastered/);
});
