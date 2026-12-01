import { doorCatalog } from './door_ids.js';
import { terrainIsDark } from './items.js';
import { hasAllTreasures } from './victory.js';

export const DEBUG_INVENTORY = Object.freeze([
  { id: 'key', label: 'Door Key' },
  { id: 'boots', label: 'Boots' },
  { id: 'wand', label: 'Teleport Wand' },
  { id: 'lantern', label: 'Lantern' },
  { id: 'corkscrew', label: 'Corkscrew' },
  { id: 'gems', label: 'Gems' },
  { id: 'crown', label: 'Crown' },
  { id: 'gold', label: 'Gold' },
]);

const INVENTORY_IDS = new Set(DEBUG_INVENTORY.map(item => item.id));
const TREASURES = new Set(['gems', 'crown', 'gold']);
export const FULL_POWER_ITEMS = Object.freeze(['key', 'boots', 'wand', 'lantern', 'corkscrew']);

export function debugDoorGroups(world) {
  const groups = new Map();
  for (const door of doorCatalog(world)) {
    if (!groups.has(door.area)) groups.set(door.area, []);
    groups.get(door.area).push(door);
  }
  return [...groups].map(([area, doors]) => ({ area, doors }));
}

export function setDebugInventoryItem(game, item, checked) {
  if (!INVENTORY_IDS.has(item)) return false;
  const has = game.inventory.has(item);
  if (has === Boolean(checked)) return false;
  if (checked) game.inventory.add(item); else game.inventory.delete(item);
  game.practice = true;

  if (item === 'boots' && !game.player.vertical.airborne) {
    const physics = game.assets.mechanics.playerPhysics;
    game.player.vertical.boostCounter = checked ? physics.bootsJumpCounter : physics.normalJumpCounter;
  }
  if (TREASURES.has(item)) {
    if (hasAllTreasures(game.inventory, game.assets.mechanics.victory)) game.armVictory();
    else game.victory = null;
  }
  if (item === 'lantern') {
    game.world.dark = terrainIsDark(game.area, game.inventory, game.assets.mechanics.items.lantern);
  }
  return true;
}

export function clearDebugInventory(game) {
  if (!game.inventory.size) return false;
  game.inventory.clear(); game.practice = true; game.victory = null;
  if (!game.player.vertical.airborne) {
    game.player.vertical.boostCounter = game.assets.mechanics.playerPhysics.normalJumpCounter;
  }
  game.world.dark = terrainIsDark(game.area, game.inventory, game.assets.mechanics.items.lantern);
  return true;
}

export function setDebugFireballCapacity(game, value) {
  const max = game.assets.mechanics.fireball.maxCapacity;
  if (!Number.isInteger(value) || value < 0 || value > max || value === game.colas) return false;
  game.colas = value; game.practice = true;
  return true;
}

export function grantDebugFullPower(game) {
  let changed = false;
  for (const item of FULL_POWER_ITEMS) changed = setDebugInventoryItem(game, item, true) || changed;
  changed = setDebugFireballCapacity(game, 5) || changed;
  // A single grant is always a practice action, even when the loadout was already complete.
  game.practice = true;
  return changed;
}

export function setDebugFireballEnergy(game, value) {
  const max = game.assets.mechanics.fireball.maxEnergy;
  if (!Number.isInteger(value) || value < 0 || value > max || value === game.weapon) return false;
  game.weapon = value; game.weaponRechargeTicks = 0; game.practice = true;
  return true;
}

export function clearDebugFireballs(game) {
  if (!game.fireballs.length) return false;
  game.fireballs = []; game.practice = true; game.visuals.reset();
  return true;
}

export function jumpToDebugDoor(game, door) {
  if (!door || typeof game?.startAtDoor !== 'function') return false;
  game.practice = true; game.victory = null;
  game.startAtDoor(door);
  game.practice = true; // Door starts are practice even in Original mode.
  return true;
}

export class DebugTools {
  constructor(root, world, getGame, { onOpen = () => {}, onClose = () => {} } = {}) {
    Object.assign(this, { root, world, getGame, onOpen, onClose });
    this.siblings = [];
    root.innerHTML = `
      <div class="debug-tools-panel">
        <div class="debug-tools-heading">
          <h2 id="debug-tools-title">Debug tools</h2>
          <button id="debug-tools-close" type="button" data-icon="×">Close</button>
        </div>
        <p id="debug-tools-help">Testing controls change this run only and mark it as practice. Grants add no points or lives; all three treasures preview the ending. Full power grants the five tools and five Colas in one click.</p>
        <fieldset class="debug-inventory">
          <legend>Inventory</legend>
          <button id="debug-full-power" type="button" data-icon="⚡">Full power</button>
          <div id="debug-inventory-items" class="debug-item-grid"></div>
          <button id="debug-clear-inventory" type="button" data-icon="✕">Clear inventory</button>
        </fieldset>
        <fieldset class="debug-fireballs">
          <legend>Fireballs</legend>
          <div class="debug-resource-grid">
            <label for="debug-fireball-capacity">Capacity (Colas)<select id="debug-fireball-capacity"></select></label>
            <label for="debug-fireball-energy">Weapon energy<select id="debug-fireball-energy"></select></label>
            <button id="debug-clear-fireballs" type="button" data-icon="✕">Clear active shots</button>
          </div>
          <p>Capacity and energy are independent; setting them grants no pickup points. Corkscrew changes projectile motion. Shield energy is separate.</p>
        </fieldset>
        <section class="debug-door-section" aria-labelledby="debug-doors-title">
          <h3 id="debug-doors-title">Jump to a world door</h3>
          <div id="debug-door-groups" class="debug-door-groups"></div>
        </section>
        <p id="debug-tools-status" role="status" aria-live="polite"></p>
      </div>`;
    root.setAttribute('role', 'dialog');
    root.setAttribute('aria-modal', 'true');
    root.setAttribute('aria-labelledby', 'debug-tools-title');
    root.setAttribute('aria-describedby', 'debug-tools-help');
    root.tabIndex = -1;
    this.find = id => root.querySelector(`#${id}`);
    this.find('debug-tools-close').addEventListener('click', () => this.close());
    this.find('debug-clear-inventory').addEventListener('click', () => {
      const changed = clearDebugInventory(this.getGame());
      this.renderInventory();
      this.message(changed ? 'Inventory cleared. This run remains practice.' : 'Inventory is already empty.');
    });
    this.find('debug-full-power').addEventListener('click', () => {
      const game = this.getGame();
      grantDebugFullPower(game);
      this.renderInventory(); this.renderFireballs();
      this.message('Full power ready: Door Key, Boots, Teleport Wand, Lantern, Corkscrew and 5 Colas. This run is practice.');
    });
    this.find('debug-fireball-capacity').addEventListener('change', event => {
      const game = this.getGame(), value = Number(event.target.value);
      const changed = setDebugFireballCapacity(game, value);
      this.message(changed ? `Fireball capacity set to ${value}. This run is practice.` : 'Fireball capacity unchanged.');
    });
    this.find('debug-fireball-energy').addEventListener('change', event => {
      const game = this.getGame(), value = Number(event.target.value);
      const changed = setDebugFireballEnergy(game, value);
      this.message(changed ? `Weapon energy set to ${value}. This run is practice.` : 'Weapon energy unchanged.');
    });
    this.find('debug-clear-fireballs').addEventListener('click', () => {
      const changed = clearDebugFireballs(this.getGame());
      this.message(changed ? 'Active fireballs cleared. This run is practice.' : 'No active fireballs.');
    });
  }

  get active() { return !this.root.hidden; }

  open() {
    if (this.active) return;
    this.root.hidden = false;
    this.root.scrollTop = 0;
    this.siblings = [...this.root.parentElement.children]
      .filter(child => child !== this.root).map(child => [child, child.inert]);
    for (const [child] of this.siblings) child.inert = true;
    this.render(); this.message(''); this.onOpen();
    this.root.focus({ preventScroll: true });
  }

  close() {
    if (!this.active) return;
    this.root.hidden = true;
    for (const [child, wasInert] of this.siblings) child.inert = wasInert;
    this.siblings = [];
    this.onClose();
  }

  message(text) { this.find('debug-tools-status').textContent = text; }

  renderInventory() {
    const game = this.getGame(), list = this.find('debug-inventory-items');
    list.replaceChildren(...DEBUG_INVENTORY.map(item => {
      const label = document.createElement('label'), input = document.createElement('input'), text = document.createElement('span');
      input.type = 'checkbox'; input.id = `debug-item-${item.id}`; input.setAttribute('aria-label', item.label);
      label.htmlFor = input.id;
      input.checked = game.inventory.has(item.id); input.dataset.item = item.id;
      input.addEventListener('change', () => {
        setDebugInventoryItem(game, item.id, input.checked);
        this.message(`${item.label} ${input.checked ? 'added to' : 'removed from'} inventory. This run is practice.`);
      });
      text.textContent = item.label; label.append(input, text);
      return label;
    }));
  }

  renderFireballs() {
    const game = this.getGame(), config = game.assets.mechanics.fireball;
    const options = (select, max, value) => {
      select.replaceChildren(...Array.from({ length: max + 1 }, (_, n) => {
        const option = document.createElement('option'); option.value = String(n); option.textContent = String(n);
        return option;
      }));
      select.value = String(value);
    };
    options(this.find('debug-fireball-capacity'), config.maxCapacity, game.colas);
    options(this.find('debug-fireball-energy'), config.maxEnergy, game.weapon);
  }

  renderDoors() {
    const game = this.getGame(), root = this.find('debug-door-groups');
    const groups = debugDoorGroups(this.world);
    root.replaceChildren(...groups.map(group => {
      const details = document.createElement('details'); details.className = 'debug-door-group';
      details.open = group.area === game.area;
      const summary = document.createElement('summary'); summary.textContent = `${group.area} (${group.doors.length})`;
      const buttons = document.createElement('div'); buttons.className = 'debug-door-buttons';
      for (const door of group.doors) {
        const button = document.createElement('button'); button.type = 'button'; button.dataset.icon = '▣';
        button.textContent = `${door.id} → ${door.target}`;
        button.setAttribute('aria-label', `Jump to ${door.id}, leads to ${door.target}`);
        button.addEventListener('click', () => {
          const current = this.getGame();
          if (!jumpToDebugDoor(current, door)) return;
          this.message(`Jumped to ${door.id}. This run is practice.`);
          this.close();
        });
        buttons.append(button);
      }
      details.append(summary, buttons);
      return details;
    }));
  }

  render() { this.renderInventory(); this.renderFireballs(); this.renderDoors(); }

  keydown(event) {
    if (event.code === 'Escape') {
      event.preventDefault(); event.stopPropagation();
      if (!event.repeat) this.close();
      return;
    }
    if (event.code !== 'Tab') return;
    const focusable = [...this.root.querySelectorAll('button, input, summary')].filter(el =>
      !el.disabled && !el.closest('[hidden]') && (el.matches('summary') || !el.closest('details:not([open])')));
    if (!focusable.length) { event.preventDefault(); this.root.focus(); return; }
    const index = focusable.indexOf(document.activeElement);
    if (event.shiftKey && index <= 0) { event.preventDefault(); focusable.at(-1).focus(); }
    else if (!event.shiftKey && (index < 0 || index === focusable.length - 1)) {
      event.preventDefault(); focusable[0].focus();
    }
  }

  keyup(event) {
    if (event.code === 'AltLeft' || event.code === 'AltRight' || event.code === 'Escape') event.preventDefault();
  }
}
