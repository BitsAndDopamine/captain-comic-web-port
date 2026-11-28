import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { doorCatalog, doorId, findDoor } from '../web/src/door_ids.js';
import { doorArrival } from '../web/src/doors.js';
import { parseTestOptions } from '../web/src/test_options.js';
import { isPracticeSetup } from '../web/src/high_scores.js';

const json = path => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const world = json('../web/assets/world.json');
const mechanics = json('../web/assets/mechanics.json');

test('every original door has a unique AREA-n id counted per level in strip/slot order', () => {
  const catalog = doorCatalog(world);
  assert.equal(catalog.length, 36);
  assert.equal(new Set(catalog.map(d => d.id)).size, 36);
  for (const area of world.areas) {
    const own = catalog.filter(d => d.area === area.area);
    assert.deepEqual(own.map(d => d.number), own.map((_, i) => i + 1));
    assert.equal(own.length, area.strips.reduce((n, s) => n + s.doors.length, 0));
  }
  assert.deepEqual(catalog.find(d => d.id === 'LAKE-3'), {
    id: 'LAKE-3', area: 'LAKE', number: 3, strip: 2, slot: 0, target: 'CAVE-0' });
  assert.equal(doorId(world, 'BASE', 1, 2), 'BASE-6');
  assert.equal(doorId(world, 'FOREST', 1, 0), null);
});

test('door lookup accepts case, dash, underscore, space and rejects junk', () => {
  for (const text of ['lake-3', 'LAKE3', ' Lake_3 ', 'lake 3', 'lake-03']) assert.equal(findDoor(world, text)?.id, 'LAKE-3', text);
  for (const text of ['lake-6', 'lake-0', 'moon-1', 'lake', '3', '', null, 'lake-3;x', '../lake-3']) assert.equal(findDoor(world, text), null, String(text));
});

test('?door= is parsed against the world, ignored without one, and marks the run as practice', () => {
  const door = parseTestOptions('?door=castle-4&skipIntro=1', mechanics, world).door;
  assert.equal(door.id, 'CASTLE-4'); assert.equal(door.strip, 1);
  assert.equal(parseTestOptions('?door=castle-4', mechanics).door, null);
  assert.equal(parseTestOptions('?door=nope', mechanics, world).door, null);
  assert.equal(isPracticeSetup(parseTestOptions('?door=lake-1', mechanics, world)), true);
  assert.equal(isPracticeSetup(parseTestOptions('?door=nope', mechanics, world)), false);
});

test('starting at any door places the player in free space on the original map', () => {
  const sprite = { w: 16, h: 32 }, player = { w: 12, h: 15 };
  const tiles = {}, levels = {};
  for (const d of doorCatalog(world)) {
    tiles[d.area] ??= json(`../web/assets/tiles/${d.area}.json`);
    levels[d.area] ??= json(`../web/assets/levels/${d.area}.json`);
    const record = world.areas.find(a => a.area === d.area).strips[d.strip].doors.find(x => x.slot === d.slot);
    const a = doorArrival(player, sprite, record), level = levels[d.area];
    const solid = (x, y) => tiles[d.area].solid[level.strips[d.strip][Math.floor(y / 16) * level.w + Math.floor(x / 16)]];
    assert.ok(a.x >= 0 && a.x + player.w <= level.w * 16, `${d.id} inside the strip horizontally`);
    for (const x of [a.x, a.x + player.w - 1]) for (const y of [a.y, a.y + player.h - 1]) {
      assert.ok(!solid(x, y), `${d.id} starts outside solid tiles (${x},${y})`);
    }
  }
});
