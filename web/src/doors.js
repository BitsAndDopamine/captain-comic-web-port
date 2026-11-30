// Door records use original sprite top-left coordinates, not the web hitbox.

export function doorAtPlayer(player, sprite, doors, hasKey) {
  if (!hasKey) return null;
  const x = player.x + (player.w - sprite.w) / 2;
  const y = player.y + player.h - sprite.h;
  // Tiny tolerance avoids floor(95.999999 / 8) at an otherwise exact landing.
  const xUnits = Math.floor((x + 0.001) / 8);
  const yUnits = Math.floor((y + 0.001) / 8);
  return doors.find(door => door.painting
    ? Math.abs(player.y + player.h - (door.sill ?? door.y + door.h)) <= 12
      && Math.abs(x + sprite.w / 2 - door.x - door.w / 2) <= door.w / 2 + 4
    : door.yUnits === yUnits && xUnits >= door.xUnits && xUnits < door.xUnits + 3) ?? null;
}

export function doorArrival(player, sprite, door) {
  if (door.painting) return { x: door.x + door.w / 2 - player.w / 2, y: (door.sill ?? door.y + door.h) - player.h };
  // DOS arrival is one horizontal unit right of the reciprocal door.
  return {
    x: (door.xUnits + 1) * 8 + (sprite.w - player.w) / 2,
    y: door.yUnits * 8 + sprite.h - player.h,
  };
}

export function doorAnimationFrame(transition, config) {
  let ticks = transition.elapsedTicks;
  for (const frame of config[transition.stage]) {
    if (ticks < frame.ticks) return frame;
    ticks -= frame.ticks;
  }
  return null;
}

export function clipDoorAperture(ctx, door, x, y) {
  const mask = door?.apertureMask;
  if (!mask) return false;
  ctx.beginPath();
  for (let row = 0; row < mask.rows.length; row++) {
    for (const [left, right] of mask.rows[row]) {
      ctx.rect(x + mask.offsetX + left / mask.scale, y + mask.offsetY + row / mask.scale,
        (right - left) / mask.scale, 1 / mask.scale);
    }
  }
  ctx.clip();
  return true;
}

export function drawDoorOpening(ctx, tiles, tileIds, door, frame, pf, camX, camY) {
  if (!frame.opening) return;
  const x = door.painting ? pf.x + door.x - camX : Math.round(pf.x + door.x - camX);
  const y = door.painting ? pf.y + door.y - camY : Math.round(pf.y + door.y - camY);
  const scaleX = door.painting ? door.w / 32 : 1, scaleY = door.painting ? door.h / 32 : 1;
  ctx.save();
  if (door.painting) clipDoorAperture(ctx, door, x, y);
  ctx.fillStyle = '#000';
  ctx.fillRect(x, y, 32 * scaleX, 32 * scaleY);
  if (frame.shutters) {
    // EXE 0x1179: second half of tiles 0/2 on the left, first half of 1/3 on
    // the right. These are area-specific door graphics, not the teleport effect.
    for (let i = 0; i < 4; i++) {
      const id = tileIds[i];
      const right = i % 2;
      ctx.drawImage(tiles.img, (id % tiles.cols) * 16 + (1 - right) * 8,
        Math.floor(id / tiles.cols) * 16, 8, 16,
        x + right * 24 * scaleX, y + Math.floor(i / 2) * 16 * scaleY, 8 * scaleX, 16 * scaleY);
    }
  }
  ctx.restore();
}

export function drawRemasteredHiddenDoor(ctx, door, frame, pf, camX, camY, stage, elapsedTicks) {
  if (!frame.opening) return false;
  const x = Math.round(pf.x + door.x - camX), y = Math.round(pf.y + door.y - camY);
  const phase = Math.max(0, Math.min(2, elapsedTicks - (stage === 'arrival' ? 4 : 0)));
  const width = [20, 24, 28][phase];
  ctx.save();
  ctx.beginPath(); ctx.rect(x, y, 32, 32); ctx.clip();
  ctx.beginPath(); ctx.ellipse(x + 16, y + 16, width / 2 + 2, 14, 0, 0, Math.PI * 2);
  ctx.fillStyle = '#631a79'; ctx.fill();
  ctx.strokeStyle = frame.shutters ? '#f39ce8' : '#b64ac6'; ctx.lineWidth = 1.25; ctx.stroke();
  ctx.beginPath(); ctx.ellipse(x + 16, y + 16, width / 2, 12, 0, 0, Math.PI * 2);
  ctx.fillStyle = '#100916'; ctx.fill();
  ctx.restore();
  return true;
}
