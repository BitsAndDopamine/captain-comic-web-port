import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { clearDebugFireballs, clearDebugInventory, debugDoorGroups, jumpToDebugDoor,
  DebugTools, grantDebugFullPower, setDebugFireballCapacity, setDebugFireballEnergy,
  setDebugInventoryItem } from '../web/src/debug_tools.js';

const world = JSON.parse(fs.readFileSync(new URL('../web/assets/world.json', import.meta.url)));
const mechanics = JSON.parse(fs.readFileSync(new URL('../web/assets/mechanics.json', import.meta.url)));
const page = fs.readFileSync(new URL('../web/index.html', import.meta.url), 'utf8');
const styles = fs.readFileSync(new URL('../web/presentation.css', import.meta.url), 'utf8');
const debugSource = fs.readFileSync(new URL('../web/src/debug_tools.js', import.meta.url), 'utf8');
const mainSource = fs.readFileSync(new URL('../web/src/main.js', import.meta.url), 'utf8');

test('Debug tools has a dedicated labelled footer button and modal panel with focusable controls', () => {
  assert.match(page, /id="debug-tools-button"[^>]*>Debug tools<\/button>/);
  assert.match(page, /id="debug-tools"[^>]*hidden/);
  assert.match(debugSource, /id="debug-tools-close" type="button" data-icon="×">Close<\/button>/);
  assert.match(debugSource, /id="debug-full-power" type="button" data-icon="⚡">Full power<\/button>/);
  assert.match(debugSource, /id="debug-fireball-capacity"/);
  assert.match(debugSource, /id="debug-fireball-energy"/);
  assert.match(debugSource, /id="debug-clear-fireballs"/);
  assert.match(debugSource, /<legend>Fireballs<\/legend>/);
  assert.match(styles, /#debug-tools\s*\{/);
  assert.match(styles, /\.debug-item-grid/);
  assert.match(styles, /\.debug-door-buttons/);
});

test('Debug Tools stays available during startup and outside score-entry screens', () => {
  assert.match(page, /id="debug-tools-button"[^>]*>Debug tools<\/button>/,
    'the footer debug button is not initially hidden');
  assert.match(mainSource, /debugButton\.hidden = isScores;/,
    'only active score/name forms temporarily hide the modal opener');
  assert.doesNotMatch(mainSource, /debugButton\.hidden\s*=\s*startup\.active/);
  assert.match(mainSource, /game\.paused = menu\.frozen \|\| inputSetup\.active \|\| debugTools\.active/,
    'opening Debug Tools freezes gameplay/startup timing');
});

test('closing the modal leaves focus restoration to the gameplay canvas, not the opener button', () => {
  let focused = null;
  const modal = Object.create(DebugTools.prototype);
  modal.root = { hidden: false };
  modal.siblings = [];
  modal.returnFocus = { isConnected: true, focus() { focused = 'debug button'; } };
  modal.onClose = () => { focused = 'game canvas'; };
  modal.close();
  assert.equal(modal.root.hidden, true);
  assert.equal(focused, 'game canvas');
});

function gameFixture() {
  return {
    assets: { mechanics }, inventory: new Set(), collectedPickups: new Set(),
    life: { score: 700, spares: 4 }, colas: 2, weapon: 3, weaponRechargeTicks: 1,
    fireballs: [{}], visuals: { resets: 0, reset() { this.resets++; } }, practice: false, victory: null,
    player: { vertical: { airborne: false, boostCounter: mechanics.playerPhysics.normalJumpCounter } },
    area: 'CASTLE', world: { dark: true },
    armVictory() { this.victory = { stage: 'pending' }; },
    startAtDoor(door) { this.startedAt = door; },
  };
}

test('Debug tools lists every linked door grouped by area with the reciprocal destination', () => {
  const groups = debugDoorGroups(world);
  assert.equal(groups.reduce((n, group) => n + group.doors.length, 0), 36);
  assert.equal(groups.length, 8);
  const forest = groups.find(group => group.area === 'FOREST');
  assert.deepEqual(forest.doors.map(door => [door.id, door.target]), [
    ['FOREST-1', 'CASTLE-0'], ['FOREST-2', 'LAKE-0'], ['FOREST-3', 'COMP-2'],
  ]);
});

test('inventory checkboxes grant/remove items without pickup rewards and mark the run practice', () => {
  const game = gameFixture();
  assert.equal(setDebugInventoryItem(game, 'key', true), true);
  assert.equal(game.inventory.has('key'), true);
  assert.equal(game.practice, true);
  assert.equal(game.life.score, 700); assert.equal(game.life.spares, 4);
  assert.deepEqual([...game.collectedPickups], []);
  assert.equal(setDebugInventoryItem(game, 'key', false), true);
  assert.equal(game.inventory.has('key'), false);
  assert.equal(setDebugInventoryItem(game, 'not-an-item', true), false);
});

test('one-click full power grants exactly the five tools and five Colas without rewards', () => {
  const game = gameFixture();
  assert.equal(grantDebugFullPower(game), true);
  assert.deepEqual([...game.inventory], ['key', 'boots', 'wand', 'lantern', 'corkscrew']);
  assert.equal(game.colas, 5);
  assert.equal(game.weapon, 3, 'weapon energy remains an independent debug resource');
  assert.equal(game.player.vertical.boostCounter, mechanics.playerPhysics.bootsJumpCounter);
  assert.equal(game.world.dark, false, 'Lantern applies immediately');
  assert.equal(game.practice, true);
  assert.equal(game.life.score, 700); assert.equal(game.life.spares, 4);
  assert.deepEqual([...game.collectedPickups], [], 'grants do not alter pickup history');
  assert.equal(grantDebugFullPower(game), false, 'repeating an already complete grant is a no-op');
  assert.equal(game.practice, true);
});

test('Boots and Lantern apply immediately; treasure previews never award pickup points/lives', () => {
  const game = gameFixture();
  setDebugInventoryItem(game, 'boots', true);
  assert.equal(game.player.vertical.boostCounter, mechanics.playerPhysics.bootsJumpCounter);
  setDebugInventoryItem(game, 'lantern', true);
  assert.equal(game.world.dark, false, 'Lantern reveals Castle terrain');
  setDebugInventoryItem(game, 'lantern', false);
  assert.equal(game.world.dark, true, 'removing Lantern restores Castle darkness');
  setDebugInventoryItem(game, 'gems', true);
  setDebugInventoryItem(game, 'crown', true);
  assert.equal(game.victory, null, 'two treasures do not arm the ending');
  setDebugInventoryItem(game, 'gold', true);
  assert.equal(game.victory.stage, 'pending', 'all three treasures arm the practice preview');
  assert.equal(game.life.score, 700); assert.equal(game.life.spares, 4);
  setDebugInventoryItem(game, 'gold', false);
  assert.equal(game.victory, null, 'removing a treasure cancels the preview countdown');
});

test('clearing inventory preserves scores/resources/pickup flags and remains practice', () => {
  const game = gameFixture();
  game.inventory.add('boots'); game.inventory.add('lantern'); game.collectedPickups.add('FOREST:0');
  assert.equal(clearDebugInventory(game), true);
  assert.equal(game.inventory.size, 0); assert.equal(game.practice, true);
  assert.equal(game.player.vertical.boostCounter, mechanics.playerPhysics.normalJumpCounter);
  assert.equal(game.collectedPickups.has('FOREST:0'), true);
  assert.equal(game.colas, 2); assert.equal(game.life.score, 700); assert.equal(game.life.spares, 4);
  assert.equal(clearDebugInventory(game), false);
});

test('Fireball capacity, energy and active shots are adjustable without Cola pickup rewards', () => {
  const game = gameFixture();
  assert.equal(setDebugFireballCapacity(game, 5), true);
  assert.equal(setDebugFireballEnergy(game, 12), true);
  assert.equal(game.colas, 5); assert.equal(game.weapon, 12); assert.equal(game.weaponRechargeTicks, 0);
  assert.equal(game.practice, true); assert.equal(game.life.score, 700); assert.equal(game.life.spares, 4);
  assert.equal(setDebugFireballCapacity(game, 6), false); assert.equal(setDebugFireballEnergy(game, -1), false);
  assert.equal(clearDebugFireballs(game), true); assert.deepEqual(game.fireballs, []);
  assert.equal(game.visuals.resets, 1);
  assert.equal(clearDebugFireballs(game), false);
});

test('jumping to any door uses its real arrival record and permanently marks the run practice', () => {
  const game = gameFixture();
  game.victory = { stage: 'pending' };
  const door = debugDoorGroups(world).find(group => group.area === 'COMP').doors.find(item => item.id === 'COMP-2');
  assert.equal(jumpToDebugDoor(game, door), true);
  assert.equal(game.startedAt, door);
  assert.equal(game.area, 'CASTLE', 'the helper does not rewrite the fixture area itself');
  assert.equal(game.practice, true);
  assert.equal(game.victory, null, 'a prior treasure preview cannot interrupt door testing');
  assert.equal(jumpToDebugDoor(game, null), false);
});
