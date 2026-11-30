// Render-only interpolation; gameplay remains on the recovered DOS tick clock.
const phase = game => game.doorTransition ? `door:${game.doorTransition.stage}`
  : game.deathTransition ? `death:${game.deathTransition.stage}`
  : game.victory?.active ? `victory:${game.victory.stage}` : 'play';
const point = object => ({ x: object.x, y: object.y });
const blend = (a, b, alpha) => a + (b - a) * alpha;
const pose = (object, before, alpha, x = 'x', y = 'y', maxStep = 32) => {
  if (!before || Math.abs(object[x] - before[x]) > maxStep || Math.abs(object[y] - before[y]) > maxStep) return object;
  // A view inherits sprite frames/methods, but never writes to the game object.
  return Object.assign(Object.create(object), {
    [x]: blend(before[x], object[x], alpha), [y]: blend(before[y], object[y], alpha),
  });
};

export class VisualTimeline {
  constructor() { this.reset(); }
  reset() { this.previous = null; this.lastAlpha = 1; }
  capture(game) {
    this.previous = {
      world: game.world, phase: phase(game), playerObject: game.player,
      camX: game.camX, camY: game.camY, player: point(game.player),
      enemies: new Map(game.enemies.map(enemy => [enemy, {
        xUnits: enemy.xUnits, yUnits: enemy.yUnits, state: enemy.state,
      }])),
      fireballs: new Map(game.fireballs.map(shot => [shot, point(shot)])),
    };
  }
  rememberFireball(shot) {
    this.previous?.fireballs.set(shot, point(shot));
  }
  sample(game, fraction) {
    const current = { camX: game.camX, camY: game.camY,
      player: game.player, enemies: game.enemies, fireballs: game.fireballs };
    const previous = this.previous;
    if (!previous || previous.world !== game.world || previous.playerObject !== game.player || previous.phase !== phase(game)) {
      this.reset(); return current;
    }
    const alpha = game.paused ? this.lastAlpha : Math.max(0, Math.min(1, fraction));
    this.lastAlpha = alpha;
    return {
      camX: Math.abs(previous.camX - game.camX) <= 32 ? blend(previous.camX, game.camX, alpha) : game.camX,
      camY: Math.abs(previous.camY - game.camY) <= 32 ? blend(previous.camY, game.camY, alpha) : game.camY,
      player: pose(game.player, previous.player, alpha),
      enemies: game.enemies.map(enemy => {
        const before = previous.enemies.get(enemy);
        // Do not slide new/recycled enemies across the map or move a killed
        // enemy back toward its pre-hit position.
        return before?.state === 1 && enemy.state === 1
          ? pose(enemy, before, alpha, 'xUnits', 'yUnits', 4) : enemy;
      }),
      fireballs: game.fireballs.map(shot => pose(shot, previous.fireballs.get(shot), alpha)),
    };
  }
}
