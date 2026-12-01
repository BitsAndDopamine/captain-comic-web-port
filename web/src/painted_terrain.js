// Optional, art-first terrain. Never replaces or mutates the original map data.
const EPS = 0.01;
// Remastered's player draw uses a uniform 90% scale and keeps its foot baseline.
// Match the painted-terrain body height to that rendered height; Original still
// runs the recovered 16x32 DOS collision path in player.js.
export const PAINTED_PLAYER_HEIGHT = 28.8;
// Painted trunks can top the original map by a few pixels; let a full jump rise past the strip top.
const HEADROOM = -48;
function validApertureMask(mask, width, height) {
  if (mask === undefined) return true;
  return mask && mask.scale === 4 && Number.isInteger(mask.width) && mask.width > 0
    && mask.width <= Math.ceil(width * mask.scale) + 1 && Number.isFinite(mask.offsetX) && Math.abs(mask.offsetX) <= 1
    && Number.isFinite(mask.offsetY) && Math.abs(mask.offsetY) <= 1 && Array.isArray(mask.rows)
    && mask.rows.length > 0 && mask.rows.length <= Math.ceil(height * mask.scale) + 1
    && mask.rows.every(row => Array.isArray(row) && row.length <= 32 && row.every(run => Array.isArray(run)
      && run.length === 2 && run.every(Number.isInteger) && run[0] >= 0 && run[0] < run[1] && run[1] <= mask.width)
      && row.every((run, i) => i === 0 || run[0] >= row[i - 1][1]));
}
export function validPaintedCollision(data, width, height) {
  return data?.version === 1 && Array.isArray(data.solids) && data.solids.length <= 4096
    && data.solids.every(r => Array.isArray(r) && r.length === 5 && r.slice(0, 4).every(Number.isFinite)
      && r[0] >= 0 && r[1] >= 0 && r[2] > 0 && r[3] > 0 && r[0] + r[2] <= width + EPS
      && r[1] + r[3] <= height + EPS && ['ground', 'wood', 'ledge', 'rock', 'stair'].includes(r[4]))
    && Array.isArray(data.doors) && data.doors.length <= 8
    && data.doors.every(d => Number.isInteger(d.slot) && d.slot >= 0 && [d.x, d.y, d.w, d.h].every(Number.isFinite)
      && d.x >= 0 && d.y >= 0 && d.w > 0 && d.h > 0 && d.w <= 64 && d.h <= 64
      && d.x + d.w <= width && d.y + d.h <= height && validApertureMask(d.apertureMask, d.w, d.h)
      && (d.sill === undefined || (Number.isFinite(d.sill) && d.sill > d.y && d.sill <= height)))
    && new Set(data.doors.map(d => d.slot)).size === data.doors.length;
}

export class PaintedTerrain {
  constructor(data) { this.rects = data.solids; this.doors = data.doors; }
  overlaps(x, y, width, height) {
    return this.rects.some(([a, b, w, h]) => x < a + w - EPS && x + width > a + EPS && y < b + h - EPS && y + height > b + EPS);
  }
  solidAt(x, y) { return this.overlaps(x, y, .02, .02); }
  resolve(x, y, width, height) {
    let moved = false;
    for (let i = 0; i < 12; i++) {
      const moves = [];
      for (const [a, b, w, h] of this.rects) {
        if (x >= a + w - EPS || x + width <= a + EPS || y >= b + h - EPS || y + height <= b + EPS) continue;
        moves.push([a - x - width, 0], [a + w - x, 0], [0, b - y - height], [0, b + h - y]);
      }
      if (!moves.length) break;
      const [dx, dy] = moves.reduce((a, b) => Math.abs(a[0] + a[1]) < Math.abs(b[0] + b[1]) ? a : b);
      x += dx; y += dy; moved = true;
    }
    return { x, y, moved };
  }
  support(x, width, low, high, nearest = low, highest = false) {
    const tops = this.rects.filter(([a, b, w]) => x + width > a + EPS && x < a + w - EPS && b >= low - EPS && b <= high + EPS).map(r => r[1]);
    if (!tops.length) return null;
    // Walking onto a step: take the highest surface inside the knee-height window, not the
    // grass top hidden under a stair block that is nearer to the feet.
    if (highest) return Math.min(...tops);
    return tops.reduce((a, b) => Math.abs(a - nearest) < Math.abs(b - nearest) ? a : b);
  }
  vertical(x, y, width, height, delta) {
    if (delta >= 0) {
      const top = this.support(x, width, y + height, y + height + delta, y + height);
      return top === null ? { y: y + delta, hit: false } : { y: top - height, hit: true };
    }
    const ceilings = this.rects.filter(([a, b, w, h]) => x + width > a + EPS && x < a + w - EPS
      && b + h <= y + EPS && b + h >= y + delta - EPS).map(r => r[1] + r[3]);
    return ceilings.length ? { y: Math.max(...ceilings), hit: true } : { y: Math.max(HEADROOM, y + delta), hit: y + delta < HEADROOM };
  }
  horizontal(x, y, width, height, delta) {
    let result = x + delta;
    for (const [a, b, w, h] of this.rects) {
      if (y >= b + h - EPS || y + height <= b + EPS) continue;
      if (delta > 0 && x + width <= a + EPS && result + width > a) result = Math.min(result, a - width);
      if (delta < 0 && x >= a + w - EPS && result < a + w) result = Math.max(result, a + w);
    }
    return result;
  }
}

export function paintedPlayerTick(player, input, world, cameraX, boots) {
  const terrain = world.paintedTerrain, v = player.vertical, c = v.config;
  const bodyHeight = PAINTED_PLAYER_HEIGHT;
  // A Wand/respawn/skin change may have supplied an old-grid position. Resolve
  // it against the picture once necessary, without modifying any background.
  if (terrain.overlaps(player.x, player.y + player.h - bodyHeight, player.w, bodyHeight)) {
    const free = terrain.resolve(player.x, player.y + player.h - bodyHeight, player.w, bodyHeight);
    player.x = Math.max(2, Math.min(2034, free.x)); player.y = free.y + bodyHeight - player.h;
    const feet = player.y + player.h;
    v.airborne = terrain.support(player.x, player.w, feet - .02, feet + .02, feet) === null;
    v.velocity = 0; player.onGround = !v.airborne;
  }
  const oldX = player.x - 2, oldY = player.y + player.h - bodyHeight;
  let x = oldX, y = oldY;
  player.cameraX = cameraX; player.pendingStrip = null; player.pose = 0;
  player.animationPhase = player.animationPhase % 3 + 1;
  const move = (direction, air) => {
    if (!air && player.facing !== direction) { player.facing = direction; return; }
    if ((direction < 0 && x <= 0) || (direction > 0 && x >= 2032)) {
      const link = world.stripData?.[direction < 0 ? 'leftStrip' : 'rightStrip'];
      if (link !== null && link !== undefined) player.pendingStrip = direction < 0 ? 'left' : 'right';
      else player.momentum = 0;
      return;
    }
    const desired = Math.max(0, Math.min(2032, x + direction * 8));
    let stepY = y;
    if (!air) {
      const top = terrain.support(desired + 2, 12, y + bodyHeight - 8, y + bodyHeight + 8, y + bodyHeight, true);
      if (top !== null) stepY = top - bodyHeight;
    }
    const body = terrain.horizontal(x + 2, stepY + 4, 12, bodyHeight - 4, desired - x) - 2;
    if (Math.abs(body - x) < .01) { player.momentum = 0; return; }
    x = body; y = stepY; player.pose = player.animationPhase;
    const offset = (x - player.cameraX) / 8;
    if (direction < 0 && player.cameraX > 0 && offset < 10) player.cameraX -= 8;
    if (direction > 0 && player.cameraX < 1856 && offset > 12) player.cameraX += 8;
  };
  const jump = Boolean(input.jump || player.jumpQueued);
  if (!v.airborne && jump && v.boostCounter !== 1) v.airborne = true;
  if (!v.airborne) {
    if (!jump) v.boostCounter = boots ? c.bootsJumpCounter : c.normalJumpCounter;
    player.momentum = 0;
    if (input.left) { player.momentum = -c.horizontalMomentumCap; move(-1, false); }
    if (input.right && !player.pendingStrip) { player.momentum = c.horizontalMomentumCap; move(1, false); }
    const support = terrain.support(x + 2, 12, y + bodyHeight - 8, y + bodyHeight + 8, y + bodyHeight);
    if (support !== null) y = support - bodyHeight;
    else { v.airborne = true; v.velocity = c.edgeFallInitialVerticalVelocity; v.boostCounter = 1; player.momentum = Math.sign(player.momentum) * c.edgeFallHorizontalMomentum; }
  } else {
    if (--v.boostCounter === 0) { v.boostCounter = 1; v.ceilingPush = 0; }
    else if (jump) v.velocity -= c.heldJumpVelocitySubtract;
    if (input.left) { player.facing = -1; player.momentum = Math.max(-c.horizontalMomentumCap, player.momentum - 1); }
    if (input.right) { player.facing = 1; player.momentum = Math.min(c.horizontalMomentumCap, player.momentum + 1); }
    // DOS order (0x18a4): vertical displacement first, then the horizontal drift. Stepping off a one-tile pit
    // therefore drops before the sideways step, and the far block's edge is never under the body to land on.
    const delta = (v.velocity >> 3) * 8;
    const result = terrain.vertical(x + 2, y, 12, bodyHeight, delta);
    y = result.y;
    v.velocity = Math.min(c.verticalVelocityCap, v.velocity + (world.area === 'SPACE' ? c.spaceGravityPerTick : c.gravityPerTick));
    if (player.momentum < 0) { player.momentum++; move(-1, true); }
    if (player.momentum > 0 && !player.pendingStrip) { player.momentum--; move(1, true); }
    if (result.hit) { if (delta >= 0) v.airborne = false; v.velocity = 0; v.ceilingPush = 0; }
    if (v.airborne) player.pose = 4;
  }
  player.jumpQueued = false; player.x = x + 2; player.y = y + bodyHeight - player.h;
  player.vx = x - oldX; player.vy = v.velocity; player.onGround = !v.airborne;
  player.dead = y + bodyHeight >= 168; // Preserve the original foot-height death plane (sprite top 136 + 32px).
  if (player.pendingStrip) v.velocity = 0;
}
