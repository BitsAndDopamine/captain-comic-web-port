import assert from 'node:assert/strict';
import test from 'node:test';
import { REMASTERED_STORAGE_KEY, renderImages, remappedDrawArguments, remasteredContext, RemasteredMode } from '../web/src/remastered.js';
import { drawTilemap } from '../web/src/tilemap.js';
import { drawDoorOpening } from '../web/src/doors.js';

const memory = () => { const values = new Map(); return { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) }; };
function fixture() {
  const image = (width = 16, height = 16) => ({ width, height });
  const assets = { sprites: { PLAYER: { img: image(160, 32) }, FIREBALL: { img: image(32, 8) } },
    tiles: { FOREST: { img: image(256, 96) } }, sys: { SYS003: { img: image(320, 200) } },
    hudImgs: { items: { boots: { img: image(14, 15) } } },
    paletteScreens: { SYS000: Array.from({ length: 5 }, () => image(320, 200)) } };
  const manifest = { version: 8, scale: 4, scenes: [], entries: [...renderImages(assets)].map(([key, source]) => ({ key,
    sheet: `assets/remastered/${key.replaceAll(':', '_')}.png`, scale: 4, width: source.width, height: source.height })) };
  const ctx = { transforms: [], calls: [], fills: [], paths: [], setTransform(...args) { this.transforms.push(args); },
    drawImage(...args) { this.calls.push(args); }, save() {}, restore() {}, beginPath() {}, rect(...args) { this.paths.push(args); }, clip() {},
    fillRect(...args) { this.fills.push(args); }, strokeRect() {}, fillText() {},
    createRadialGradient() { return { addColorStop() {} }; } };
  const canvas = { width: 320, height: 200, getContext: () => ctx };
  let loads = 0, active = 0, maximum = 0;
  const loadImage = async url => {
    loads++; active++; maximum = Math.max(maximum, active); await Promise.resolve(); active--;
    const entry = [...manifest.entries, ...manifest.scenes].find(entry => entry.sheet === url.split('?')[0]);
    return { width: (entry.width + (entry.overscan ? entry.width / entry.frameWidth * 2 * entry.overscan : 0)) * entry.scale,
      height: entry.height * entry.scale, url };
  };
  return { assets, manifest, canvas, ctx, loadImage, loadManifest: async () => manifest, stats: () => ({ loads, maximum }) };
}

test('registry includes every sprite, tile, HUD item, screen and cached palette frame', () => {
  const { assets } = fixture(), images = renderImages(assets);
  assert.equal(images.size, 10); assert.equal(images.get('sprite:PLAYER'), assets.sprites.PLAYER.img);
  assert.equal(images.get('item:boots'), assets.hudImgs.items.boots.img);
  assert.equal(images.get('palette:SYS000:4'), assets.paletteScreens.SYS000[4]);
});

test('all drawImage overloads keep logical destinations and scale only HD source rectangles', () => {
  const original = { width: 160, height: 32 }, hd = { width: 640, height: 128 };
  const replacements = new Map([[original, { image: hd, scale: 4, width: 160, height: 32 }]]);
  assert.deepEqual(remappedDrawArguments([original, 7, 8], replacements), [hd, 7, 8, 160, 32]);
  assert.deepEqual(remappedDrawArguments([original, 7, 8, 16, 32], replacements), [hd, 7, 8, 16, 32]);
  const args = [original, 32, 0, 16, 32, 7, 8, 16, 32];
  assert.deepEqual(remappedDrawArguments(args, replacements), [hd, 128, 0, 64, 128, 7, 8, 16, 32]);
  assert.equal(args[1], 32, 'caller arguments unchanged');
  const other = [{}, 0, 0]; assert.equal(remappedDrawArguments(other, replacements), other);
});

test('context forwards native receiver/state and preserves save/restore semantics', () => {
  const f = fixture(), source = f.assets.sprites.PLAYER.img, hd = {};
  const context = remasteredContext(f.ctx, new Map([[source, { image: hd, scale: 4, width: 160, height: 32 }]]));
  context.fillStyle = '#fff'; assert.equal(f.ctx.fillStyle, '#fff');
  context.setTransform(4, 0, 0, 4, 0, 0); assert.deepEqual(f.ctx.transforms[0], [4, 0, 0, 4, 0, 0]);
  context.drawImage(source, 16, 0, 16, 32, 0, 0, 16, 32);
  assert.deepEqual(f.ctx.calls[0], [hd, 64, 0, 64, 128, 0, 0, 16, 32]);
});

test('mode lazily loads complete art, uses true 1280x800 backing, and restores exact original rendering', async () => {
  const f = fixture(), storage = memory(), source = f.assets.sprites.PLAYER.img;
  const mode = new RemasteredMode(f.canvas, f.assets, { ...f, storage });
  assert.equal(mode.enabled, false); assert.equal(f.stats().loads, 0);
  assert.equal(await mode.toggle(), true); assert.equal(mode.enabled, true);
  assert.deepEqual([f.canvas.width, f.canvas.height], [1280, 800]);
  assert.deepEqual(f.ctx.transforms.at(-1), [4, 0, 0, 4, 0, 0]);
  assert.equal(f.assets.sprites.PLAYER.img, source); assert.equal(source.width, 160);
  mode.context.drawImage(source, 0, 0); assert.notEqual(f.ctx.calls.at(-1)[0], source);
  const count = f.stats().loads; assert.equal(count, f.manifest.entries.length); assert.ok(f.stats().maximum <= 6);
  mode.finishFrame(); await mode.toggle();
  assert.deepEqual([f.canvas.width, f.canvas.height], [320, 200]); assert.equal(mode.context, f.ctx);
  assert.equal(f.ctx.imageSmoothingEnabled, false); assert.equal(storage.getItem(REMASTERED_STORAGE_KEY), 'off');
  mode.context.drawImage(source, 0, 0); assert.equal(f.ctx.calls.at(-1)[0], source);
  await mode.toggle(); assert.equal(f.stats().loads, count, 'reuse decoded art when toggling');
});

test('first enable announces a busy state until the complete art pack is ready', async () => {
  const f = fixture(), changes = [];
  let releaseManifest;
  f.loadManifest = () => new Promise(resolve => { releaseManifest = resolve; });
  const mode = new RemasteredMode(f.canvas, f.assets, { ...f, onChange: current => changes.push(current.loading) });
  const enabling = mode.toggle();
  assert.equal(mode.loading, true);
  assert.deepEqual(changes, [true], 'the button can start its loading animation before fetching finishes');
  releaseManifest(f.manifest);
  assert.equal(await enabling, true);
  assert.equal(mode.loading, false);
  assert.deepEqual(changes, [true, false]);
});

test('preference restore is opt-in and blocked storage still allows the mode', async () => {
  const f = fixture(), store = memory(); store.setItem(REMASTERED_STORAGE_KEY, 'on');
  const mode = new RemasteredMode(f.canvas, f.assets, { ...f, storage: store });
  await mode.restore(); assert.equal(mode.enabled, true);
  const denied = new RemasteredMode(f.canvas, f.assets, { ...f, storage: {
    getItem() { throw Error(); }, setItem() { throw Error(); } } });
  assert.equal(denied.requested, false); await denied.toggle(); assert.equal(denied.enabled, true); assert.equal(denied.warning, true);
  let writes = 0;
  const restored = new RemasteredMode(f.canvas, f.assets, { ...f, storage: {
    getItem: () => 'on', setItem() { writes++; } } });
  await restored.restore(); assert.equal(writes, 0, 'automatic restore must not overwrite a newer preference');
});

test('missing or malformed art fails atomically, leaving original mode usable', async () => {
  const corruptions = [m => { m.entries.pop(); }, m => { m.entries[1].key = m.entries[0].key; },
    m => { m.entries[0].sheet = 'https://untrusted.invalid/art.png'; }, m => { m.entries[0].width++; }, m => { m.scale = 2; },
     m => { m.backgrounds = []; }, m => { m.version = 2; }, m => { m.version = 3; }, m => { m.version = 4; }, m => { m.version = 5; }, m => { m.version = 6; }, m => { m.version = 7; },
    m => { m.entries[0].overscan = 100; m.entries[0].frameWidth = 16; },
    m => { m.entries[0].sheet = 'assets/remastered/backgrounds/FOREST.png'; },
    m => { m.entries[0].sheet = 'assets/remastered/sys/SYS000.gif'; },
    m => { m.entries[0].sheet = 'https://untrusted.invalid/sys/SYS000.webp'; }];
  for (const corrupt of corruptions) {
    const f = fixture(); corrupt(f.manifest);
    const mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
    assert.equal(mode.enabled, false); assert.equal(mode.ready, false); assert.equal(mode.loading, false);
    assert.equal(mode.replacements.size, 0); assert.ok(mode.error); assert.equal(f.canvas.width, 320);
  }
  const f = fixture(), mode = new RemasteredMode(f.canvas, f.assets, { ...f, loadImage: async () => ({ width: 1, height: 1 }) });
  await mode.toggle(); assert.equal(mode.enabled, false); assert.equal(mode.replacements.size, 0);
});

test('failed network/decode can be retried without a page reload or unhandled rejection', async () => {
  const f = fixture(), mode = new RemasteredMode(f.canvas, f.assets, { ...f, loadManifest: async () => { throw Error('Pack missing'); } });
  assert.equal(await mode.toggle(), false); assert.equal(mode.error, 'Pack missing');
  mode.loadManifest = f.loadManifest; assert.equal(await mode.toggle(), true); assert.equal(mode.error, '');
});

test('unpainted strips retain every original tile, including opaque zero and non-solid artwork', async () => {
  const f = fixture(), mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  const world = { w: 3, h: 1, strip: [0, 1, 0], tiles: { img: f.assets.tiles.FOREST.img, cols: 16 } };
  const before = JSON.stringify(world), pf = { x: 7, y: 7, w: 48, h: 16 };
  drawTilemap(mode.context, world, pf, 0, 0);
  assert.equal(f.ctx.calls.length, 3, 'every original scenery cell is rendered');
  assert.deepEqual(f.ctx.calls.map(call => call.slice(5)), [[7, 7, 16, 16], [23, 7, 16, 16], [39, 7, 16, 16]]);
  assert.equal(JSON.stringify(world), before, 'no tile/collision/door data mutation');
  assert.equal(mode.context.drawRemasteredScene(world, pf, 0, 0), false, 'no scene for this strip');
});

test('legacy rejected panorama resources are never requested by the fallback pack', async () => {
  const f = fixture(), urls = [];
  const mode = new RemasteredMode(f.canvas, f.assets, { ...f, loadImage: async url => { urls.push(url); return f.loadImage(url); } });
  await mode.toggle();
  assert.equal(mode.enabled, true);
  assert.ok(urls.every(url => !url.includes('/backgrounds/')));
  assert.equal(mode.backgrounds, undefined);
  assert.equal(mode.context.drawRemasteredDoor, undefined, 'door tile animation stays on its original renderer');
});

function paintedFixture() {
  const f = fixture();
  f.assets.levels = { FOREST: { w: 128, h: 10, strips: [Array(1280).fill(0)] } };
  f.manifest.scenes.push({ area: 'FOREST', strip: 0, sheet: 'assets/remastered/scenes/FOREST_0.png', width: 2048, height: 160, scale: 4,
    collision: { version: 1, solids: [[0, 140, 2048, 20, 'ground']], doors: [] } });
  return f;
}

test('complete-scene pilot scrolls in world coordinates with unchanged geometry and map-end clamp', async () => {
  const f = paintedFixture(), mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  assert.equal(mode.scenes.size, 1);
  const world = { area: 'FOREST', stripIndex: 0, w: 128, h: 10, strip: f.assets.levels.FOREST.strips[0],
    tiles: { img: f.assets.tiles.FOREST.img, cols: 16 }, stripData: { doors: [] } };
  const state = JSON.stringify(world), pf = { x: 7, y: 7, w: 196, h: 162 };
  drawTilemap(mode.context, world, pf, 1856.4, 0);
  assert.equal(f.ctx.calls.length, 1);
  assert.deepEqual(f.ctx.calls[0].slice(1), [1852 * 4, 0, 784, 640, 7, 7, 196, 160]);
  assert.equal(JSON.stringify(world), state);
  world.stripIndex = 1; f.ctx.calls.length = 0;
  drawTilemap(mode.context, world, pf, 0, 0);
  assert.ok(f.ctx.calls.length > 1, 'next strip has no painting and retains tile fallback');
  await mode.toggle(); f.ctx.calls.length = 0;
  drawTilemap(mode.context, world, pf, 1856, 0);
  assert.ok(f.ctx.calls.length > 1, 'Original mode uses original tiles, never the painting');
  assert.ok(f.ctx.calls.every(call => call[0] === world.tiles.img));
});

test('a door without a measured painted opening draws no closed-door overlay (CAVE has no door art)', async () => {
  const f = paintedFixture(), mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  const world = { area: 'FOREST', stripIndex: 0, w: 128, h: 10, tiles: { img: f.assets.tiles.FOREST.img, cols: 16 },
    stripData: { doors: [{ slot: 0, x: 96, y: 96 }] }, areaData: { transitionTiles: [5, 5, 5, 5] } };
  drawTilemap(mode.context, world, { x: 7, y: 7, w: 196, h: 162 }, 24, 0);
  assert.equal(f.ctx.calls.length, 1, 'only the scene: no 32x32 patch of plain-wall tiles over the painting');
});

test('scene doors stay separate at exact original positions and use HD door frames', async () => {
  const f = paintedFixture(), mode = new RemasteredMode(f.canvas, f.assets, f);
  f.manifest.scenes[0].collision.doors = [{ slot: 0, x: 96, y: 96, w: 32, h: 32, sill: 128,
    apertureMask: { scale: 4, width: 128, offsetX: 0, offsetY: 0,
      rows: Array.from({ length: 128 }, (_, y) => [[y < 32 ? 32 : 0, y < 32 ? 96 : 128]]) } }];
  await mode.toggle();
  const world = { area: 'FOREST', stripIndex: 0, w: 128, h: 10, tiles: { img: f.assets.tiles.FOREST.img, cols: 16 },
    stripData: { doors: [{ slot: 0, x: 96, y: 96 }] }, areaData: { transitionTiles: [48, 49, 48, 49] } };
  const pf = { x: 7, y: 7, w: 196, h: 162 };
  drawTilemap(mode.context, world, pf, 24, 0);
  assert.equal(f.ctx.calls.length, 5, 'one scene plus four closed-door cells');
  assert.equal(f.ctx.paths.length, 128, 'door panels clip to the transparent aperture mask');
  assert.deepEqual(f.ctx.calls.slice(1).map(c => c.slice(5)), [[79, 103, 16, 16], [95, 103, 16, 16], [79, 119, 16, 16], [95, 119, 16, 16]]);
  assert.equal(f.ctx.calls[1][0], mode.replacements.get(world.tiles.img).image);
  drawDoorOpening(mode.context, world.tiles, world.areaData.transitionTiles, world.stripData.doors[0],
    { opening: true, shutters: false }, pf, 24, 0);
  assert.deepEqual(f.ctx.fills.at(-1), [79, 103, 32, 32], 'open frame erases the separately drawn closed panels');
  f.ctx.calls.length = 0; drawTilemap(mode.context, world, pf, 600, 0);
  assert.equal(f.ctx.calls.length, 1, 'offscreen door is culled');
});

test('all three Forest scenes select distinct paintings without affecting other areas', async () => {
  const f = paintedFixture();
  f.assets.levels.FOREST.strips.push(Array(1280).fill(0), Array(1280).fill(0));
  for (const strip of [1, 2]) f.manifest.scenes.push({ ...f.manifest.scenes[0], strip,
    sheet: `assets/remastered/scenes/FOREST_${strip}.png` });
  const mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  assert.equal(mode.scenes.size, 3);
  const world = { area: 'FOREST', w: 128, h: 10, tiles: { img: f.assets.tiles.FOREST.img, cols: 16 },
    strip: f.assets.levels.FOREST.strips[0], stripData: { doors: [] } };
  const pf = { x: 7, y: 7, w: 196, h: 162 };
  for (const stripIndex of [0, 1, 2]) {
    world.stripIndex = stripIndex; f.ctx.calls.length = 0;
    drawTilemap(mode.context, world, pf, 64, 0);
    assert.equal(f.ctx.calls.length, 1);
    assert.equal(f.ctx.calls[0][0].url, `assets/remastered/scenes/FOREST_${stripIndex}.png`);
  }
  world.area = 'CASTLE'; f.ctx.calls.length = 0; drawTilemap(mode.context, world, pf, 64, 0);
  assert.ok(f.ctx.calls.length > 1, 'no Forest painting in a different area');
});

test('scene manifest and dimensions are validated before either registry is committed', async () => {
  for (const corrupt of [s => { s.width--; }, s => { s.strip = 1; }, s => { s.scale = 8; },
    s => { s.sheet = 'https://invalid.example/scene.png'; }, s => { s.key = 'tile:FOREST'; },
    s => { s.revision = 'not/a/revision'; }, s => { delete s.collision; },
    s => { s.collision = { version: 1, solids: [[-5, 0, 10, 10, 'wood']], doors: [] }; }]) {
    const f = paintedFixture(); corrupt(f.manifest.scenes[0]);
    const mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
    assert.equal(mode.enabled, false); assert.equal(mode.scenes.size, 0); assert.equal(mode.replacements.size, 0);
  }
  const f = paintedFixture(); f.manifest.scenes.push({ ...f.manifest.scenes[0] });
  const mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  assert.equal(mode.enabled, false); assert.match(mode.error, /scene manifest/);
  const badDecode = paintedFixture(), wrong = new RemasteredMode(badDecode.canvas, badDecode.assets, {
    ...badDecode, loadImage: url => url.includes('/scenes/') ? { width: 1, height: 1 } : badDecode.loadImage(url) });
  await wrong.toggle(); assert.equal(wrong.enabled, false); assert.equal(wrong.replacements.size, 0); assert.equal(wrong.scenes.size, 0);
});

test('changed painted-scene pixels use a validated content revision, bypassing stale image caches', async () => {
  const f = paintedFixture(); f.manifest.scenes[0].revision = 'a1b2c3d4e5f60718';
  const mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  assert.equal(mode.enabled, true);
  assert.equal(mode.scenes.get('FOREST:0').image.url, 'assets/remastered/scenes/FOREST_0.png?v=a1b2c3d4e5f60718');
});

test('pack refresh requests a fresh manifest even through caches retaining older responses', async () => {
  const f = fixture(), previous = globalThis.fetch; let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options }; return { ok: true, json: async () => f.manifest };
  };
  try {
    const mode = new RemasteredMode(f.canvas, f.assets, { loadImage: f.loadImage }); await mode.toggle();
    assert.equal(mode.enabled, true);
    assert.match(request.url, /^assets\/remastered\/manifest\.json\?v=[a-z0-9-]+&t=[a-z0-9]+$/);
    assert.equal(request.options.cache, 'no-store');
  } finally { globalThis.fetch = previous; }
});

test('no global lighting pass changes the colors of repeated components', async () => {
  const f = fixture(), mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  const transforms = f.ctx.transforms.length, draws = f.ctx.calls.length, fills = f.ctx.fills.length;
  mode.finishFrame();
  assert.equal(f.ctx.transforms.length, transforms);
  assert.equal(f.ctx.calls.length, draws);
  assert.equal(f.ctx.fills.length, fills);
});

test('remastered player is uniformly reduced in height, keeps proportions and stays foot-anchored', async () => {
  const f = fixture(), entry = f.manifest.entries.find(e => e.key === 'sprite:PLAYER');
  entry.overscan = 4; entry.frameWidth = 16;
  const mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  assert.equal(mode.enabled, true);
  const source = f.assets.sprites.PLAYER.img;
  mode.context.drawImage(source, 32, 0, 16, 32, 112, 96, 16, 32);
  const call = f.ctx.calls.at(-1);
  assert.deepEqual(call.slice(1), [192, 0, 96, 128, 109.2, 99.2, 21.6, 28.8]);
  assert.equal(call[5] + call[7] / 2, 120, 'pose remains centered on its original horizontal anchor');
  assert.equal(call[6] + call[8], 128, 'boots stay on the original foot baseline');
  assert.ok(Math.abs(call[3] / call[7] - call[4] / call[8]) < 1e-12, 'horizontal and vertical scale match');
  assert.ok(call[8] < 32, 'visual height is smaller while gameplay sprite metadata stays 16x32');
  assert.equal(source.width, 160, 'logical sprite metadata is unchanged');

  const effect = {}, effectHd = {};
  const effects = new Map([[effect, { image: effectHd, scale: 4, width: 160, height: 32, overscan: 4, frameWidth: 16 }]]);
  assert.deepEqual(remappedDrawArguments([effect, 0, 0, 16, 32, 20, 30, 16, 32], effects),
    [effectHd, 0, 0, 96, 128, 16, 30, 24, 32], 'visual overscan remains available for body effects');
});

test('painted startup screens may be stored as WebP, and entries may share one image', async () => {
  const f = fixture();
  for (const entry of f.manifest.entries) if (entry.key.startsWith('palette:SYS000:')) {
    entry.sheet = Number(entry.key.at(-1)) >= 3 ? 'assets/remastered/sys/SYS000.webp' : `assets/remastered/sys/SYS000_${entry.key.at(-1)}.webp`;
  }
  const mode = new RemasteredMode(f.canvas, f.assets, f); await mode.toggle();
  assert.ok(!mode.error); assert.equal(mode.enabled, true);
  assert.equal(mode.replacements.get(f.assets.paletteScreens.SYS000[4]).image.url, 'assets/remastered/sys/SYS000.webp');
  assert.equal(mode.replacements.get(f.assets.paletteScreens.SYS000[3]).image.url, 'assets/remastered/sys/SYS000.webp');
});
