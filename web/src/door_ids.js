// Stable door IDs: AREA-n, n counting from 1 per level in strip order, then door slot.
// Example: LAKE-3 is the third door of the Lake (strip 2, slot 0).

export function doorCatalog(world) {
  const catalog = [];
  for (const area of world.areas) {
    let n = 0;
    for (const strip of area.strips) {
      for (const door of strip.doors) {
        n++;
        catalog.push({
          id: `${area.area}-${n}`, area: area.area, number: n,
          strip: strip.strip, slot: door.slot,
          target: `${door.targetArea}-${door.targetStrip}`,
        });
      }
    }
  }
  return catalog;
}

export function doorId(world, area, strip, slot) {
  return doorCatalog(world).find(d => d.area === area && d.strip === strip && d.slot === slot)?.id ?? null;
}

// Accepts "lake-3", "LAKE3", "lake_3" or "lake 3"; anything else is ignored.
export function findDoor(world, text) {
  const match = /^([a-z]+)[-_ ]?(\d{1,3})$/.exec(String(text ?? '').trim().toLowerCase());
  if (!match) return null;
  const id = `${match[1].toUpperCase()}-${Number(match[2])}`;
  return doorCatalog(world).find(d => d.id === id) ?? null;
}
