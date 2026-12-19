// ============ Super Mechs Web — js/assets.js ============
// Lazy asset loader & cache for items, UI, backgrounds and frame-by-frame effects.
// Resolves single-frame vs multi-frame paths via sorted/ui_catalog.json.

import {
  ACTION_ICONS,
  ARENAS,
  BATTLE_UI,
  MECH_SHADOW,
  MULTI_FRAME_UI,
  PATHS,
  STAT_ICONS,
  urlAsset,
} from './config.js';

const imageCache = new Map();       // url -> HTMLImageElement
const loadingImages = new Map();    // url -> Promise<HTMLImageElement | null>
const failedUrls = new Set();       // urls that returned error

let uiCatalog = null;               // map: name -> { category, frames, files }
let uiCatalogPromise = null;

let swfCatalog = null;              // sorted/catalog.json (optional helper sprites)
let swfCatalogPromise = null;

const effectCache = new Map();      // effectName -> { name, frames, images }
const effectPromises = new Map();   // effectName -> Promise<EffectSequence>

// ---------- Low-level image loading ----------
export function isImageReady(img) {
  return Boolean(img && img.complete && img.naturalWidth > 0);
}

export function getCachedImage(url) {
  if (!url) { return null; }
  const img = imageCache.get(url);
  return isImageReady(img) ? img : null;
}

function loadRawImage(url) {
  if (!url) { return Promise.resolve(null); }
  if (failedUrls.has(url)) { return Promise.resolve(null); }

  const cached = imageCache.get(url);
  if (cached) {
    if (isImageReady(cached)) { return Promise.resolve(cached); }
    if (loadingImages.has(url)) { return loadingImages.get(url); }
  }

  if (loadingImages.has(url)) { return loadingImages.get(url); }

  const promise = new Promise((resolve) => {
    const img = new Image();
    img.decoding = 'async';

    img.onload = async () => {
      try {
        if (typeof img.decode === 'function') {
          await img.decode();
        }
      } catch {
        // Some mobile browsers reject decode() even when naturalWidth > 0
      }
      if (img.naturalWidth > 0) {
        imageCache.set(url, img);
        loadingImages.delete(url);
        resolve(img);
      } else {
        failedUrls.add(url);
        loadingImages.delete(url);
        resolve(null);
      }
    };

    img.onerror = () => {
      failedUrls.add(url);
      loadingImages.delete(url);
      resolve(null);
    };

    img.src = url;
  });

  loadingImages.set(url, promise);
  return promise;
}

export async function loadImage(url, fallbackUrl = null) {
  const img = await loadRawImage(url);
  if (img) { return img; }
  if (fallbackUrl && fallbackUrl !== url) {
    return loadRawImage(fallbackUrl);
  }
  return null;
}

export async function loadItemImage(url) {
  if (!url) {
    return loadRawImage(PATHS.unknownItemIcon);
  }
  return loadImage(url, PATHS.unknownItemIcon);
}

// ---------- Catalogs ----------
export async function loadUiCatalog() {
  if (uiCatalog) { return uiCatalog; }
  if (uiCatalogPromise) { return uiCatalogPromise; }

  uiCatalogPromise = (async () => {
    try {
      const res = await fetch(PATHS.uiCatalog);
      if (!res.ok) {
        uiCatalog = {};
        return uiCatalog;
      }
      const data = await res.json();
      uiCatalog = data && typeof data === 'object' ? data : {};
      return uiCatalog;
    } catch (err) {
      console.warn('assets.loadUiCatalog failed:', err);
      uiCatalog = {};
      return uiCatalog;
    } finally {
      uiCatalogPromise = null;
    }
  })();

  return uiCatalogPromise;
}

export async function loadSwfCatalog() {
  if (swfCatalog) { return swfCatalog; }
  if (swfCatalogPromise) { return swfCatalogPromise; }

  swfCatalogPromise = (async () => {
    try {
      const res = await fetch(PATHS.catalog);
      if (!res.ok) {
        swfCatalog = {};
        return swfCatalog;
      }
      const data = await res.json();
      swfCatalog = data && typeof data === 'object' ? data : {};
      return swfCatalog;
    } catch (err) {
      console.warn('assets.loadSwfCatalog failed:', err);
      swfCatalog = {};
      return swfCatalog;
    } finally {
      swfCatalogPromise = null;
    }
  })();

  return swfCatalogPromise;
}

export function getUiCatalogEntry(name) {
  if (!uiCatalog || !name) { return null; }
  return uiCatalog[name] || null;
}

export function getAssetFrameCount(name, fallbackCategory = 'ui') {
  const entry = getUiCatalogEntry(name);
  if (entry && typeof entry.frames === 'number' && entry.frames > 0) {
    return entry.frames;
  }
  if (fallbackCategory === 'ui' && MULTI_FRAME_UI[name]) {
    return MULTI_FRAME_UI[name];
  }
  return 1;
}

export function resolveAssetUrl(category, name, frame = 1) {
  if (!name) { return null; }
  const entry = getUiCatalogEntry(name);

  if (entry) {
    const cat = entry.category || category;
    const frames = entry.frames || 1;
    const safeFrame = Math.max(1, Math.min(frame, frames));

    if (Array.isArray(entry.files) && entry.files[safeFrame - 1]) {
      return entry.files[safeFrame - 1];
    }
    return urlAsset(cat, name, frames, safeFrame);
  }

  const knownFrames = category === 'ui' ? (MULTI_FRAME_UI[name] || 1) : 1;
  const safeFrame = Math.max(1, Math.min(frame, knownFrames));
  return urlAsset(category, name, knownFrames, safeFrame);
}

// ---------- High-level loaders (Backgrounds, UI, Effects, Other) ----------
export async function loadAssetImage(category, name, frame = 1, fallbackUrl = null) {
  await loadUiCatalog();
  const url = resolveAssetUrl(category, name, frame);
  return loadImage(url, fallbackUrl);
}

export function getCachedAssetImage(category, name, frame = 1) {
  const url = resolveAssetUrl(category, name, frame);
  return getCachedImage(url);
}

export async function loadBackground(name) {
  return loadAssetImage('backgrounds', name, 1);
}

export async function loadUi(name, frame = 1) {
  return loadAssetImage('ui', name, frame, PATHS.unknownItemIcon);
}

export async function loadOtherSprite(name) {
  await loadUiCatalog();
  const uiEntry = getUiCatalogEntry(name);
  if (uiEntry) {
    const url = resolveAssetUrl(uiEntry.category || 'ui', name, 1);
    const img = await loadImage(url);
    if (img) { return img; }
  }
  const catalog = await loadSwfCatalog();
  const entry = catalog[name];
  const primary = entry && entry.img ? entry.img : `sorted/items/other/${name}.png`;
  const fallback = entry && entry.src ? entry.src : null;
  return loadImage(primary, fallback);
}

export async function loadEffect(name) {
  if (!name) { return null; }
  if (effectCache.has(name)) { return effectCache.get(name); }
  if (effectPromises.has(name)) { return effectPromises.get(name); }

  const promise = (async () => {
    await loadUiCatalog();
    const entry = getUiCatalogEntry(name);
    const frames = entry && entry.frames ? entry.frames : 1;
    const category = entry && entry.category ? entry.category : 'effects';

    const urls = [];
    for (let f = 1; f <= frames; f++) {
      if (entry && Array.isArray(entry.files) && entry.files[f - 1]) {
        urls.push(entry.files[f - 1]);
      } else {
        urls.push(urlAsset(category, name, frames, f));
      }
    }

    const images = await Promise.all(urls.map((u) => loadRawImage(u)));
    const valid = images.filter(Boolean);
    if (valid.length === 0) {
      effectPromises.delete(name);
      return null;
    }

    const seq = { name, frames, images };
    effectCache.set(name, seq);
    effectPromises.delete(name);
    return seq;
  })();

  effectPromises.set(name, promise);
  return promise;
}

export function getCachedEffect(name) {
  return effectCache.get(name) || null;
}

// ---------- Batch preloaders ----------
export async function preloadUiList(names = []) {
  await loadUiCatalog();
  const tasks = [];
  for (const name of names) {
    if (!name || !getUiCatalogEntry(name)) { continue; }
    const frames = getAssetFrameCount(name, 'ui');
    for (let f = 1; f <= frames; f++) {
      tasks.push(loadAssetImage('ui', name, f));
    }
  }
  return Promise.all(tasks);
}

export async function preloadBattleCore(arenaId = 1) {
  await loadUiCatalog();
  const arena = ARENAS.find((a) => a.id === Number(arenaId)) || ARENAS[0];

  const uiNames = [
    BATTLE_UI.apPoint,
    BATTLE_UI.turnMarker1,
    BATTLE_UI.turnMarker2,
    BATTLE_UI.turnMarker1Alt,
    BATTLE_UI.turnMarker2Alt,
    BATTLE_UI.rangeLine,
    BATTLE_UI.rangeBorder,
    BATTLE_UI.moveArrow,
    BATTLE_UI.teleportArrow,
    BATTLE_UI.guideArrow,
    BATTLE_UI.mapBorder,
    BATTLE_UI.stepNumberLine,
    BATTLE_UI.blankButton,
    BATTLE_UI.topBtnBg,
    BATTLE_UI.topBtnQuitBg,
    BATTLE_UI.zoomIn,
    BATTLE_UI.zoomOut,
    BATTLE_UI.options,
    BATTLE_UI.quit,
    BATTLE_UI.autopilotOn,
    BATTLE_UI.autopilotOff,
    BATTLE_UI.speed1x,
    BATTLE_UI.speed2x,
    BATTLE_UI.turnOwnerBg,
    BATTLE_UI.overheat,
    ACTION_ICONS.back,
    ACTION_ICONS.cancel,
    ACTION_ICONS.weapons,
    ACTION_ICONS.movement,
    ACTION_ICONS.specials,
    ACTION_ICONS.stomp,
    ACTION_ICONS.shutDown,
    ACTION_ICONS.walkLeft,
    ACTION_ICONS.walkRight,
    ACTION_ICONS.jumpLeft,
    ACTION_ICONS.jumpRight,
    ACTION_ICONS.charge,
    ACTION_ICONS.hook,
    ACTION_ICONS.teleport,
    ACTION_ICONS.drone,
    STAT_ICONS.health,
    STAT_ICONS.energy,
    STAT_ICONS.heat,
    STAT_ICONS.range,
    STAT_ICONS.backfire,
    STAT_ICONS.push,
    STAT_ICONS.pull,
    STAT_ICONS.pushSelf,
    STAT_ICONS.pullSelf,
    STAT_ICONS.phyRes,
    STAT_ICONS.expRes,
    STAT_ICONS.eleRes,
    STAT_ICONS.phyDmg,
    STAT_ICONS.expDmg,
    STAT_ICONS.eleDmg,
    STAT_ICONS.eneDmg,
    STAT_ICONS.heaDmg,
  ];

  const tasks = [
    loadBackground(arena.background),
    loadBackground(arena.floor),
    loadBackground(MECH_SHADOW),
    preloadUiList(uiNames),
    loadOtherSprite('harpoon'),
    loadEffect('effect_getHitSpark1'),
    loadEffect('effect_getHit_phys1'),
    loadEffect('effect_getHit_heat1'),
    loadEffect('effect_getHit_energy1'),
    loadEffect('effect_explosionMedium1'),
    loadEffect('effect_explosionBig1'),
    loadEffect('effect_electricity2'),
    loadEffect('shutDownAnim_fast'),
    loadEffect('jumpJetAnim_fast'),
    loadEffect('effect_teleport'),
    loadEffect('stompLegHit1'),
    loadEffect(BATTLE_UI.glowOrange),
  ];

  await Promise.all(tasks);
}

export function initAssets() {
  return loadUiCatalog();
}
