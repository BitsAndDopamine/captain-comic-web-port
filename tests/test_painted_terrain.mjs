import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { PaintedTerrain, PAINTED_PLAYER_HEIGHT, validPaintedCollision } from '../web/src/painted_terrain.js';
import { Player } from '../web/src/player.js';
import { Pickup, pickupVisualY } from '../web/src/entities.js';
import { Game } from '../web/src/main.js';
import { doorAtPlayer, doorArrival, drawDoorOpening, drawRemasteredHiddenDoor } from '../web/src/doors.js';

const json = name => JSON.parse(readFileSync(new URL(`../web/assets/${name}.json`, import.meta.url)));
const config = json('mechanics').playerPhysics;
const collision = solids => ({ version: 1, solids, doors: [] });
const world = data => ({ area: 'FOREST', paintedTerrain: new PaintedTerrain(data), stripData: { leftStrip: null, rightStrip: 1 } });
const player = (x, feet) => new Player(x + 2, feet - 15, config, { w: 16, h: 32 });

test('painted collision validates bounded geometry without modifying the original tile mask', () => {
  const data = collision([[0, 140.25, 2048, 19.75, 'ground']]);
  assert.equal(validPaintedCollision(data, 2048, 160), true);
  const apertureMask = { scale: 4, width: 64, offsetX: 0, offsetY: 0,
    rows: Array.from({ length: 64 }, () => [[0, 64]]) };
  const withDoor = { ...data, doors: [{ slot: 0, x: 0, y: 80, w: 16, h: 16, sill: 96, apertureMask }] };
  assert.equal(validPaintedCollision(withDoor, 2048, 160), true);
  for (const bad of [collision([[-1, 140, 2048, 20, 'ground']]), collision([[0, NaN, 20, 20, 'wood']]),
    collision([[0, 150, 20, 20, 'wood']]), { ...data, doors: [{ slot: 0, x: 0, y: 0, w: 999, h: 32 }] },
    { ...withDoor, doors: [{ ...withDoor.doors[0], apertureMask: { ...apertureMask, rows: [[[0, 80]]] } }] }]) {
    assert.equal(validPaintedCollision(bad, 2048, 160), false);
  }
});

test('Remastered Cola rests on a nearby painted sill without changing pickup coordinates or Original', () => {
  const terrain = new PaintedTerrain(collision([
    [0, 144.5, 848, 15.5, 'ground'], [95.75, 130, 34, 9.75, 'stair'],
  ]));
  const cola = new Pickup('cola', { img: 'items' }, 8, 96, 112, 'FOREST:0');
  assert.equal(pickupVisualY(cola, terrain), 114, 'visual bottom aligns to the sill at y=130');
  assert.equal(cola.y, 112, 'the original pickup record remains unchanged');
  const calls = [];
  cola.draw({ drawImage: (...args) => calls.push(args) }, { x: 7, y: 7 }, 0, 0, 0, pickupVisualY(cola, terrain));
  assert.equal(calls[0][6], 121, 'draw uses the adjusted visual position');
  assert.equal(pickupVisualY(cola, null), 112, 'Original mode keeps the original placement');
  assert.equal(pickupVisualY(new Pickup('key', {}, 1, 96, 112, 'FOREST:0'), terrain), 112,
    'other pickup kinds keep their recorded visual positions');
});

test('player lands exactly on the unmodified painted fractional-height ledge', () => {
  const data = collision([[100, 91.5, 50, 8, 'ledge']]), before = JSON.stringify(data);
  const p = player(104, 80); p.vertical.airborne = true; p.vertical.velocity = 16; p.vertical.boostCounter = 1;
  p.tick({}, world(data));
  assert.equal(p.y + p.h, 91.5); assert.equal(p.onGround, true); assert.equal(p.vertical.velocity, 0);
  p.tick({}, world(data)); assert.equal(p.y + p.h, 91.5, 'standing does not fall back to the DOS 8px grid');
  assert.equal(JSON.stringify(data), before);
});

test('painted movement retains turn-before-walk, original jump clock and a solid wall', () => {
  const w = world(collision([[0, 140, 2048, 20, 'ground'], [170, 64, 20, 76, 'wood']]));
  const p = player(100, 140); p.onGround = true;
  p.tick({ left: true }, w); assert.equal(p.x, 102); assert.equal(p.facing, -1);
  p.tick({ left: true }, w); assert.equal(p.x, 94);
  p.sampleInput({ jump: true, jumpPressed: true }); p.tick({ jump: true }, w);
  assert.equal(p.y + p.h, 132, 'first DOS jump displacement is still eight pixels');
  const blocked = player(152, 140); blocked.onGround = true; blocked.tick({ right: true }, w);
  assert.equal(blocked.x + blocked.w, 170, 'stops at the actual painted wall edge');
});

test('painted terrain sweeps prevent tunnelling through thin platforms and ceilings', () => {
  const t = new PaintedTerrain(collision([[50, 85.25, 50, 2, 'ledge']]));
  assert.deepEqual(t.vertical(60, 32, 12, 32, 40), { y: 53.25, hit: true });
  assert.deepEqual(t.vertical(60, 100, 12, 32, -40), { y: 87.25, hit: true });
});

test('Remastered player fits and walks through a painted 30px corridor without changing Original body height', () => {
  const terrain = new PaintedTerrain(collision([[0, 0, 128, 70, 'ground'], [0, 100, 128, 60, 'ground']]));
  const w = { area: 'BASE', paintedTerrain: terrain, stripData: { leftStrip: null, rightStrip: null } };
  const p = player(20, 100); p.onGround = true;
  assert.equal(PAINTED_PLAYER_HEIGHT, 28.8);
  assert.equal(terrain.overlaps(p.x, p.y + p.h - PAINTED_PLAYER_HEIGHT, p.w, PAINTED_PLAYER_HEIGHT), false,
    'the rendered 90%-height player fits the 30px opening');
  assert.equal(terrain.overlaps(p.x, p.y + p.h - 32, p.w, 32), true,
    'Original-sized body would intersect the low ceiling');
  p.tick({ right: true }, w);
  assert.ok(p.x > 22, 'painted movement can pass the narrow section');
  assert.equal(p.y + p.h, 100, 'feet stay supported on the visible floor');
  assert.deepEqual([p.w, p.h], [12, 15], 'legacy hitbox adapter dimensions remain unchanged');
});

test('tight Base passages in all three strips are traversable at the Remastered player height', () => {
  const scenes = json('remastered/manifest').scenes;
  for (const [strip, startX, floor] of [[0, 880, 46], [1, 1400, 94], [2, 1728, 95]]) {
    const scene = scenes.find(s => s.area === 'BASE' && s.strip === strip);
    const terrain = new PaintedTerrain(scene.collision), w = { area: 'BASE', paintedTerrain: terrain,
      stripData: { leftStrip: null, rightStrip: null } };
    const p = player(startX, floor); p.onGround = true;
    assert.equal(terrain.support(startX, 12, floor - .1, floor + .1, floor), floor,
      `strip ${strip}: approach stands on its measured floor`);
    assert.equal(terrain.overlaps(p.x, p.y + p.h - 32, p.w, 32), true,
      `strip ${strip}: original-height box intersects the low ceiling`);
    assert.equal(terrain.overlaps(p.x, p.y + p.h - PAINTED_PLAYER_HEIGHT, p.w, PAINTED_PLAYER_HEIGHT), false,
      `strip ${strip}: rendered-height Remastered body fits`);
    p.tick({ right: true }, w);
    assert.ok(p.x > startX + 2, `strip ${strip}: player moves through the passage`);
    assert.equal(p.y + p.h, floor, `strip ${strip}: feet stay supported`);
    assert.equal(p.onGround, true, `strip ${strip}: player remains grounded`);
  }
});

test('Base-0 broken-wall rubble leaves the exact jump-through opening into the box above', () => {
  const scene = json('remastered/manifest').scenes.find(s => s.area === 'BASE' && s.strip === 0);
  const terrain = new PaintedTerrain(scene.collision), w = { area: 'BASE', paintedTerrain: terrain,
    stripData: { leftStrip: null, rightStrip: null } };
  const x = 1600, floor = 95, p = player(x, floor); p.onGround = true;
  assert.equal(terrain.overlaps(p.x, 48, p.w, 16), false,
    'the original rubble tile leaves a clear 16px passage at x=1600');
  p.sampleInput({ jump: true, jumpPressed: true });
  let highestFeet = floor;
  for (let i = 0; i < 18; i++) {
    p.tick({ jump: true }, w);
    highestFeet = Math.min(highestFeet, p.y + p.h);
  }
  assert.ok(highestFeet < 48, `the player rises through the broken wall into the upper box (feet=${highestFeet})`);
});

test('painted-height fall still dies at the original 168px foot plane', () => {
  const w = world(collision([])); w.area = 'BASE';
  const p = player(32, 144); p.onGround = true;
  let feet = p.y + p.h;
  for (let n = 0; n < 10 && !p.dead; n++) { p.tick({}, w); feet = p.y + p.h; }
  assert.equal(p.dead, true);
  assert.ok(feet >= 168, `death feet stay at or below the original plane (${feet})`);
});

test('painted collision keeps the original 56px jump and 72px Boots boost', () => {
  const w = world(collision([[0, 140, 2048, 20, 'ground']]));
  for (const boots of [false, true]) {
    const p = player(100, 140); let highest = 140;
    p.sampleInput({ jump: true, jumpPressed: true }, boots);
    for (let i = 0; i < 18; i++) { p.tick({ jump: true }, w, boots); highest = Math.min(highest, p.y + p.h); }
    assert.equal(140 - highest, boots ? 72 : 56);
  }
});

test('switching terrain can resolve an overlap without trapping the player inside a painted stem', () => {
  const t = new PaintedTerrain(collision([[0, 140, 2048, 20, 'ground'], [100, 90, 16, 50, 'wood']]));
  const p = t.resolve(99, 112, 12, 32);
  assert.equal(p.moved, true); assert.equal(t.overlaps(p.x, p.y, 12, 32), false);
});

function assetsFixture() {
  const assets = Object.fromEntries(['areas', 'world', 'mechanics', 'startup', 'sprites'].map(name => [name, json(name)]));
  assets.levels = {}; assets.tiles = {};
  for (const area of assets.world.areas) { assets.levels[area.area] = json(`levels/${area.area}`); assets.tiles[area.area] = json(`tiles/${area.area}`); }
  return assets;
}

test('art-first collision is opt-in, survives strip loads and uses practice scores', () => {
  const assets = assetsFixture(), original = JSON.stringify([assets.levels, assets.tiles, assets.world]);
  const g = new Game(assets), h = new Game(assets);
  const scenes = new Map([['FOREST:0', { collision: collision([[0, 132.5, 2048, 27.5, 'ground']]) }],
    ['FOREST:1', { collision: collision([[0, 139.25, 2048, 20.75, 'ground']]) }]]);
  g.setPaintedScenes(scenes);
  assert.ok(g.world.paintedTerrain); assert.equal(g.practice, true); assert.equal(h.world.paintedTerrain, null);
  assert.equal(g.world.solidAtPx(100, 133), true);
  g.loadStrip(1); assert.equal(g.world.solidAtPx(100, 139), false); assert.equal(g.world.solidAtPx(100, 140), true);
  g.setPaintedScenes(null); assert.equal(g.world.paintedTerrain, null);
  for (let r = 0; r < 10; r++) for (let c = 0; c < 128; c++) assert.equal(Boolean(g.world.tile(c, r)), Boolean(g.world.solid[g.world.strip[r * 128 + c]]));
  assert.equal(JSON.stringify([assets.levels, assets.tiles, assets.world]), original);
  assert.equal(g.practice, true, 'disabling the variant does not move an adapted run onto the original board');
});

test('toggling the skin in an unpainted area does not move the player or alter original collisions', () => {
  const g = new Game(assetsFixture()); g.areaIdx = g.areaNames.indexOf('LAKE'); g.loadStrip(0);
  const before = JSON.stringify(g.player); g.setPaintedScenes(new Map());
  assert.equal(JSON.stringify(g.player), before); assert.equal(g.world.paintedTerrain, null); assert.equal(g.practice, false);
});

test('painted doors interact, arrive and animate at the existing painted frame, not a warped background', () => {
  const door = { painting: true, x: 1917.5, y: 96.25, w: 22.25, h: 30.5, slot: 0 };
  const p = { w: 12, h: 15 }; Object.assign(p, doorArrival(p, { w: 16, h: 32 }, door));
  assert.equal(doorAtPlayer(p, { w: 16, h: 32 }, [door], true), door);
  assert.equal(doorAtPlayer(p, { w: 16, h: 32 }, [door], false), null);
  const calls = [], ctx = { save() {}, restore() {}, beginPath() {}, rect() {}, clip() {}, fillRect: (...a) => calls.push(a), drawImage() {} };
  drawDoorOpening(ctx, { img: {}, cols: 16 }, [48, 49, 48, 49], door, { opening: true, shutters: false }, { x: 7, y: 7 }, 1852, 0);
  assert.deepEqual(calls[0].slice(2), [22.25, 30.5]);
  assert.deepEqual(calls[0].slice(0, 2), [72.5, 103.25]);
});

test('painted door panels clip to the aperture mask, not the round frame or sill', () => {
  const calls = [], clips = [];
  const ctx = { save() {}, restore() {}, beginPath() {}, rect: (...a) => clips.push(a),
    clip() { calls.push('clip'); }, fillRect: (...a) => calls.push(['fill', ...a]), drawImage: (...a) => calls.push(['tile', ...a]) };
  const door = { painting: true, x: 40, y: 50, w: 20, h: 30, apertureMask: {
    scale: 4, width: 80, offsetX: 0, offsetY: 0, rows: [[[30, 50]], [[20, 60]], [[8, 72]], [[0, 80]]],
  } };
  drawDoorOpening(ctx, { img: {}, cols: 16 }, [48, 49, 48, 49], door,
    { opening: true, shutters: false }, { x: 7, y: 7 }, 0, 0);
  assert.deepEqual(clips.slice(0, 4), [[54.5, 57, 5, .25], [52, 57.25, 10, .25],
    [49, 57.5, 16, .25], [47, 57.75, 20, .25]], 'arch-shaped aperture clips the rectangular panel');
  assert.ok(calls.includes('clip'));
  assert.deepEqual(calls.find(c => Array.isArray(c) && c[0] === 'fill').slice(1), [47, 57, 20, 30]);
});

test('unpainted Remastered doors show an iris animation only while opening', () => {
  const ellipses = [];
  const ctx = { save() {}, restore() {}, beginPath() {}, rect() {}, clip() {}, fill() {}, stroke() {},
    ellipse: (...args) => ellipses.push(args) };
  const door = { x: 64, y: 96 };
  const frame = { opening: true, shutters: true };
  for (let tick = 0; tick < 3; tick++) {
    drawRemasteredHiddenDoor(ctx, door, frame, { x: 7, y: 7 }, 0, 0, 'departure', tick);
  }
  assert.deepEqual(ellipses.filter((_, i) => i % 2 === 0).map(call => call[2]), [12, 14, 16], 'iris opens across door ticks');
  const count = ellipses.length;
  assert.equal(drawRemasteredHiddenDoor(ctx, door, { opening: false }, { x: 7, y: 7 }, 0, 0, 'departure', 3), false);
  assert.equal(ellipses.length, count, 'closed/unpainted portals remain invisible at rest');
  const main = readFileSync(new URL('../web/src/main.js', import.meta.url), 'utf8');
  assert.match(main, /this\.world\.paintedTerrain && !transition\.door\.painting/);
  assert.match(main, /drawRemasteredHiddenDoor\(/);
});

test('a full jump may rise past the strip top so a painted trunk taller than the DOS map stays reachable', () => {
  const w = world(collision([[0, 140, 2048, 20, 'ground'], [100, 46.75, 24, 12, 'ledge'], [124, 25.75, 17, 118, 'wood']]));
  const p = player(104, 46.75); p.onGround = true; p.sampleInput({ jump: true, jumpPressed: true });
  let highest = 46.75;
  for (let i = 0; i < 18; i++) { p.tick({ jump: true }, w); highest = Math.min(highest, p.y + p.h); }
  assert.equal(46.75 - highest, 56, 'unclamped DOS jump height');
  assert.ok(highest < 25.75, 'apex clears the painted trunk top');
});

test('every painted door can be reached on foot and is usable there', () => {
  const manifest = json('remastered/manifest'), sprite = { w: 16, h: 32 };
  const walk = (terrain, w, startX, ground, side, centre) => {
    const p = player(startX - 6, ground); p.onGround = true; p.facing = -side;
    // DOS steps are 8px, so stopping within half a step always lands on the door.
    for (let i = 0; i < 40 && Math.abs(p.x + p.w / 2 - centre) > 4; i++) p.tick({ [side < 0 ? 'right' : 'left']: true }, w);
    return p;
  };
  const checked = { FOREST: 0, LAKE: 0, SPACE: 0, BASE: 0 };
  for (const scene of manifest.scenes) for (const door of scene.collision.doors) {
    const terrain = new PaintedTerrain(scene.collision), w = { area: scene.area, paintedTerrain: terrain, stripData: { leftStrip: null, rightStrip: null } };
    const centre = door.x + door.w / 2, sill = door.sill ?? door.y + door.h, label = `${scene.area} strip ${scene.strip} door ${door.slot}`;
    let sides = 0;
    for (const side of [-1, 1]) {
      let startX = null, ground = null, reachedPlayer = null;
      if (scene.area === 'FOREST') {   // stoops are climbed from the grass
        startX = Math.round(centre + side * 60); ground = terrain.support(startX, 12, 100, 160, 150);
        assert.notEqual(ground, null, `${label}: ground near the door`);
      } else {                         // piers and decks: walk along the platform the door stands on
        for (let d = 60; d >= 20 && startX === null; d -= 4) {
          const x = Math.round(centre + side * d);
          if (scene.area === 'BASE') {
            const surface = terrain.support(x - 6, 12, sill - 16, sill + 16, sill);
            if (surface !== null) {
              const body = player(x - 6, surface);
              // Base platforms can have individually measured surface heights. Try the actual
              // step logic from each nearby support instead of assuming a single flat approach.
              if (!terrain.overlaps(body.x, body.y + body.h - 32, body.w, 32)) {
                const attempt = walk(terrain, w, x, surface, side, centre);
                if (Math.abs(attempt.x + attempt.w / 2 - centre) <= 6
                  && Math.abs(attempt.y + attempt.h - sill) <= .6
                  && doorAtPlayer(attempt, sprite, [{ ...door, painting: true }], true)) {
                  startX = x; ground = surface; reachedPlayer = attempt;
                }
              }
            }
          } else {
            let level = true;
            for (let k = 0; k <= d; k += 4) {
              const at = Math.round(centre + side * k) - 6, body = player(at, sill);
              if (terrain.support(at, 12, sill - .6, sill + .6, sill) === null
                || terrain.overlaps(body.x, body.y + body.h - 32, body.w, 32)) level = false;
            }
            if (level) { startX = x; ground = sill; }
          }
        }
        if (startX === null && terrain.rects.some(r => r[4] === 'stair' && Math.abs(r[0] + r[2] / 2 - centre) < 3)) {
          // A stoop (e.g. the rocket stairs) is climbed from the deck below it.
          startX = Math.round(centre + side * 40); ground = terrain.support(startX - 6, 12, sill, sill + 40, sill + 20);
          if (ground === null) startX = null;
        }
        if (startX === null) continue;
      }
      const p = reachedPlayer ?? walk(terrain, w, startX, ground, side, centre); sides++;
      assert.ok(Math.abs(p.x + p.w / 2 - centre) <= 6, `${label}: walked to the door from the ${side < 0 ? 'left' : 'right'}`);
      assert.ok(Math.abs(p.y + p.h - sill) <= .6, `${label}: standing on the sill (${p.y + p.h} vs ${sill})`);
      assert.ok(doorAtPlayer(p, sprite, [{ ...door, painting: true }], true), `${label}: door usable from the ${side < 0 ? 'left' : 'right'}`);
    }
    assert.ok(sides >= (scene.area === 'FOREST' ? 2 : 1), `${label}: reachable on foot`);
    checked[scene.area] += sides;
  }
  assert.ok(checked.FOREST >= 6); assert.ok(checked.LAKE >= 3); assert.ok(checked.SPACE >= 2);
  if (manifest.scenes.some(scene => scene.area === 'BASE')) assert.ok(checked.BASE >= 6, `BASE doors reached on foot: ${checked.BASE}`);
});

test('walking over a one-tile pit with the key held drops into it, as in DOS (vertical before horizontal drift)', () => {
  const w = world(collision([[0, 144, 416, 16, 'ground'], [432, 144, 400, 16, 'ground']]));
  for (const start of [376, 384]) {
    const p = player(start + 2, 144); p.onGround = true; p.facing = 1;
    let lowest = 0;
    for (let i = 0; i < 12; i++) { p.tick({ right: true }, w); lowest = Math.max(lowest, p.y + p.h); }
    assert.ok(lowest > 160, `start ${start}: fell below the floor (feet ${lowest})`);
    assert.ok(p.x - 2 < 432 && p.dead !== undefined, 'did not drift across to the far side');
  }
});

test('a wide pit and a jump across a one-tile pit both still work', () => {
  const w = world(collision([[0, 144, 416, 16, 'ground'], [432, 144, 400, 16, 'ground']]));
  const p = player(408, 144); p.onGround = true; p.facing = 1;
  p.sampleInput({ jump: true, jumpPressed: true, right: true });
  for (let i = 0; i < 30; i++) p.tick({ jump: i < 4, right: true }, w);
  assert.ok(p.x - 2 >= 432 && Math.abs(p.y + p.h - 144) < .01 && p.onGround, `landed beyond the pit (x ${p.x}, feet ${p.y + p.h})`);
});
