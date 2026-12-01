// Optional skin and art-first terrain; original images and map records stay intact.
import { validPaintedCollision } from './painted_terrain.js?v=9-painted-clearance';
import { clipDoorAperture } from './doors.js?v=8-door-apertures';
export const REMASTERED_STORAGE_KEY = 'captain-comic.remastered.v1';
export const REMASTERED_SCALE = 4;

export function renderImages(assets) {
  const images = new Map();
  for (const [group, prefix] of [['sprites', 'sprite'], ['tiles', 'tile'], ['sys', 'sys']]) {
    for (const [name, value] of Object.entries(assets[group] ?? {})) images.set(`${prefix}:${name}`, value.img);
  }
  for (const [name, value] of Object.entries(assets.hudImgs ?? {})) {
    if (name === 'items') {
      for (const [item, info] of Object.entries(value)) images.set(`item:${item}`, info.img);
    } else if (value?.img) images.set(`hud:${name}`, value.img);
  }
  for (const [name, frames] of Object.entries(assets.paletteScreens ?? {})) {
    frames.forEach((frame, index) => images.set(`palette:${name}:${index}`, frame));
  }
  return images;
}

export function remappedDrawArguments(args, replacements) {
  const replacement = replacements.get(args[0]);
  if (!replacement) return args;
  const { image, scale, width, height, overscan = 0, frameWidth, uniformScale = 1 } = replacement;
  if (args.length === 3) return [image, args[1], args[2], width, height];
  if (args.length === 5) return [image, ...args.slice(1)];
  if (args.length === 9) {
    if (overscan) {
      const [_, sx, sy, sw, sh, dx, dy, dw, dh] = args;
      const frame = Math.floor(sx / frameWidth), localX = sx % frameWidth;
      if (localX === 0 && sw === frameWidth) {
        if (uniformScale !== 1) {
          // Keep the art's proportions and anchor the reduced pose at its feet.
          const destWidth = dw * (sw + 2 * overscan) / sw * uniformScale;
          const destHeight = dh * uniformScale;
          return [image, frame * (frameWidth + 2 * overscan) * scale, sy * scale,
            (sw + 2 * overscan) * scale, sh * scale,
            dx + dw / 2 - destWidth / 2, dy + dh - destHeight, destWidth, destHeight];
        }
        return [image, frame * (frameWidth + 2 * overscan) * scale, sy * scale,
          (sw + 2 * overscan) * scale, sh * scale,
          dx - overscan * dw / sw, dy, dw * (sw + 2 * overscan) / sw, dh];
      }
      return [image, (frame * (frameWidth + 2 * overscan) + overscan + localX) * scale,
        sy * scale, sw * scale, sh * scale, dx, dy, dw, dh];
    }
    return [image, ...args.slice(1, 5).map(n => n * scale), ...args.slice(5)];
  }
  throw Error('Unsupported sprite draw overload');
}

export function remasteredContext(context, replacements, scenes = new Map()) {
  return new Proxy(context, {
    get(target, key) {
      if (key === 'drawImage') return (...args) => target.drawImage(...remappedDrawArguments(args, replacements));
      if (key === 'drawRemasteredScene') return (world, pf, camX, camY) => {
        const scene = scenes.get(`${world.area}:${world.stripIndex}`);
        if (!scene) return false;
        const width = Math.min(pf.w, scene.width - camX), y = Math.max(0, camY);
        const height = Math.min(pf.h - Math.max(0, -camY), scene.height - y);
        if (width > 0 && height > 0) target.drawImage(scene.image, camX * scene.scale, y * scene.scale,
          width * scene.scale, height * scene.scale, pf.x, pf.y + y - camY, width, height);
        // Closed doors remain overlays. The existing opening/shutter animation
        // subsequently draws over these exact same 32x32 gameplay rectangles.
        for (const original of world.doors ?? world.stripData?.doors ?? []) {
          const measured = scene.collision?.doors.find(d => d.slot === original.slot);
          // An area whose original draws no door art (CAVE: the transition tile is plain wall) has no painted
          // opening either; a 32x32 patch of that tile over the painting would only show as a stray box.
          if (!measured) continue;
           const door = { ...original, ...measured, painting: true };
           const width = door.painting ? door.w : 32, height = door.painting ? door.h : 32;
           if (door.x + width <= camX || door.x >= camX + pf.w) continue;
           const x = pf.x + door.x - camX, y = pf.y + door.y - camY;
           target.save();
           clipDoorAperture(target, door, x, y);
           for (let row = 0; row < 2; row++) for (let col = 0; col < 2; col++) {
             const id = world.areaData.transitionTiles[row * 2 + col];
             const args = [world.tiles.img, id % world.tiles.cols * 16, Math.floor(id / world.tiles.cols) * 16,
               16, 16, x + col * width / 2, y + row * height / 2, width / 2, height / 2];
             target.drawImage(...remappedDrawArguments(args, replacements));
           }
           target.restore();
         }
        return true;
      };
      const value = Reflect.get(target, key, target);
      return typeof value === 'function' ? value.bind(target) : value;
    },
    set(target, key, value) { Reflect.set(target, key, value, target); return true; },
  });
}

const imageSize = image => [image.naturalWidth || image.width, image.naturalHeight || image.height];
const defaultLoadImage = url => new Promise((resolve, reject) => {
  const image = new Image(); image.onload = () => resolve(image);
  image.onerror = () => reject(Error(`Could not load ${url}`)); image.src = url;
});
const defaultManifest = async () => {
  const response = await fetch(`assets/remastered/manifest.json?v=8-door-apertures&t=${Date.now().toString(36)}`, { cache: 'no-store' });
  if (!response.ok) throw Error('Generate the remastered pack with python3 tools/export_remastered_assets.py');
  return response.json();
};

export class RemasteredMode {
  constructor(canvas, assets, { storage = null, loadManifest = defaultManifest,
    loadImage = defaultLoadImage, onChange = () => {} } = {}) {
    Object.assign(this, { canvas, assets, storage, loadManifest, loadImage, onChange });
    this.raw = canvas.getContext('2d'); this.enabled = false; this.loading = false;
    this.ready = false; this.error = ''; this.warning = !storage; this.requested = false;
    this.replacements = new Map(); this.scenes = new Map();
    this.hdContext = remasteredContext(this.raw, this.replacements, this.scenes);
    try { this.requested = storage?.getItem(REMASTERED_STORAGE_KEY) === 'on'; }
    catch { this.warning = true; }
  }
  get context() { return this.enabled ? this.hdContext : this.raw; }
  async prepare() {
    const manifest = await this.loadManifest(), sources = renderImages(this.assets);
    if (manifest?.version !== 8 || manifest.scale !== REMASTERED_SCALE || !Array.isArray(manifest.entries)
      || !Array.isArray(manifest.scenes)
      || manifest.entries.length !== sources.size || manifest.backgrounds !== undefined) throw Error('Remastered pack is stale or incomplete. Re-export assets.');
    const keys = new Set();
    for (const entry of manifest.entries) {
      const source = sources.get(entry.key);
      if (!source || keys.has(entry.key) || entry.scale !== REMASTERED_SCALE
        || !/^assets\/remastered\/[A-Za-z0-9_/-]+\.(png|webp)$/.test(entry.sheet)
        || entry.sheet.includes('/backgrounds/')) throw Error('Invalid remastered asset manifest');
      const [width, height] = imageSize(source);
      if (width !== entry.width || height !== entry.height) throw Error(`Remastered frame alignment mismatch: ${entry.key}`);
      if (entry.overscan !== undefined && (entry.overscan !== 4 || entry.frameWidth !== 16 || height !== 32 || width % 16
        || !['sprite:PLAYER', 'sprite:PLAYER_DEATH', 'sprite:TELEPORT', 'sprite:WAND_SHIFT'].includes(entry.key))) throw Error('Invalid actor overscan');
      keys.add(entry.key);
    }
    const sceneKeys = new Set();
    for (const scene of manifest.scenes) {
      const level = this.assets.levels?.[scene.area], key = `${scene.area}:${scene.strip}`;
      if (!level || scene.key !== undefined || scene.overscan !== undefined
        || (scene.revision !== undefined && (typeof scene.revision !== 'string' || !/^[a-f0-9]{16}$/.test(scene.revision)))
        || !Number.isInteger(scene.strip) || !level.strips[scene.strip] || sceneKeys.has(key)
        || scene.width !== level.w * 16 || scene.height !== level.h * 16 || scene.scale !== REMASTERED_SCALE
        || !validPaintedCollision(scene.collision, scene.width, scene.height)
        || scene.sheet !== `assets/remastered/scenes/${scene.area}_${scene.strip}.png`) throw Error('Invalid painted scene manifest');
      sceneKeys.add(key);
    }
    // Bound decode/network concurrency instead of flooding mobile browsers.
    const pending = new Map(), pendingScenes = new Map();
    const jobs = [...manifest.entries, ...manifest.scenes]; let cursor = 0;
    await Promise.all(Array.from({ length: Math.min(6, jobs.length) }, async () => {
      while (cursor < jobs.length) {
        const entry = jobs[cursor++];
        const url = !entry.key && entry.revision ? `${entry.sheet}?v=${entry.revision}` : entry.sheet;
        const image = await this.loadImage(url);
        const [width, height] = imageSize(image);
        const expectedWidth = entry.width * entry.scale + (entry.overscan ? entry.width / entry.frameWidth * 2 * entry.overscan * entry.scale : 0);
        if (width !== expectedWidth || height !== entry.height * entry.scale) throw Error(`Invalid HD sheet dimensions: ${entry.key}`);
        if (entry.key) pending.set(sources.get(entry.key), { image, scale: entry.scale, width: entry.width, height: entry.height,
          overscan: entry.overscan ?? 0, frameWidth: entry.frameWidth,
          uniformScale: entry.key === 'sprite:PLAYER' ? 0.9 : 1 });
        else pendingScenes.set(`${entry.area}:${entry.strip}`, { ...entry, image });
      }
    }));
    this.replacements.clear(); for (const [source, replacement] of pending) this.replacements.set(source, replacement);
    this.scenes.clear(); for (const [key, scene] of pendingScenes) this.scenes.set(key, scene);
    this.ready = true;
  }
  async setEnabled(enabled, { persist = true } = {}) {
    if (this.loading) return false;
    this.error = '';
    if (enabled && !this.ready) {
      this.loading = true; this.onChange(this);
      try { await this.prepare(); }
      catch (error) { this.error = error.message; this.loading = false; this.onChange(this); return false; }
      this.loading = false;
    }
    this.enabled = Boolean(enabled);
    const scale = this.enabled ? REMASTERED_SCALE : 1;
    this.canvas.width = 320 * scale; this.canvas.height = 200 * scale;
    this.raw.setTransform(scale, 0, 0, scale, 0, 0);
    this.raw.imageSmoothingEnabled = this.enabled;
    this.raw.imageSmoothingQuality = 'high';
    if (persist) {
      try {
        if (!this.storage) throw Error('Storage unavailable');
        this.storage.setItem(REMASTERED_STORAGE_KEY, this.enabled ? 'on' : 'off'); this.warning = false;
      } catch { this.warning = true; }
    }
    this.onChange(this); return true;
  }
  toggle() { return this.setEnabled(!this.enabled); }
  restore() { return this.requested ? this.setEnabled(true, { persist: false }) : Promise.resolve(false); }
  finishFrame() {
    // No global lighting/filter pass: identical repeated components must retain
    // identical colors everywhere, including the corners of the interface.
  }
}
