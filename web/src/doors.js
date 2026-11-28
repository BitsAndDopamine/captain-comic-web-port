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

export function drawDoorOpening(ctx, tiles, tileIds, door, frame, pf, camX, camY) {
  if (!frame.opening) return;
  const x = door.painting ? pf.x + door.x - camX : Math.round(pf.x + door.x - camX);
  const y = door.painting ? pf.y + door.y - camY : Math.round(pf.y + door.y - camY);
  const scaleX = door.painting ? door.w / 32 : 1, scaleY = door.painting ? door.h / 32 : 1;
  ctx.fillStyle = '#000';
  ctx.fillRect(x, y, 32 * scaleX, 32 * scaleY);
  if (!frame.shutters) return;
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
