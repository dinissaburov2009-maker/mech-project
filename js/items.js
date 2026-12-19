// ============ Super Mechs Web — js/items.js ============
// Loads and normalizes data/items.json (version 3), resolves item sprites
// without touching the dead spritesSheet URL, interpolates tier/level stats,
// and provides real or synthetic attachment points for mech assembly.

import {
  IMAGE_ALIASES,
  MAX_LEVEL,
  PATHS,
  TIERS,
  interpolateStat,
  normalizeName,
  urlItemImage,
} from './config.js';

const INITIAL_TO_TIER = {
  C: 'common',
  R: 'rare',
  E: 'epic',
  L: 'legendary',
  M: 'mythical',
  D: 'divine',
};

let cachedData = null;
let loadPromise = null;

// ---------- Helpers ----------
function cloneStatValue(val) {
  return Array.isArray(val) ? [val[0], val[1]] : val;
}

function mergeStats(target, source) {
  if (!source || typeof source !== 'object') { return target; }
  for (const [key, val] of Object.entries(source)) {
    if (val === undefined || val === null) { continue; }
    target[key] = cloneStatValue(val);
  }
  return target;
}

// Recover static weight if it appears only inside a max_<tier> block (e.g. id 211)
function findFallbackWeight(raw) {
  for (const tier of TIERS) {
    if (raw[tier] && typeof raw[tier].weight === 'number') {
      return raw[tier].weight;
    }
    const maxBlock = raw[`max_${tier}`];
    if (maxBlock && typeof maxBlock.weight === 'number') {
      return maxBlock.weight;
    }
  }
  return 0;
}

function parseTransformRange(raw) {
  const rangeStr = String(raw.transform_range || '').trim().toUpperCase();
  const parts = rangeStr.split('-');
  const startTier = INITIAL_TO_TIER[parts[0]];
  const endTier = INITIAL_TO_TIER[parts[1] || parts[0]];

  if (startTier && endTier) {
    const startIdx = TIERS.indexOf(startTier);
    const endIdx = TIERS.indexOf(endTier);
    if (startIdx !== -1 && endIdx >= startIdx) {
      const tiers = [];
      for (let i = startIdx; i <= endIdx; i++) {
        const tier = TIERS[i];
        if (raw[tier]) {
          tiers.push(tier);
        }
      }
      if (tiers.length > 0) {
        return tiers;
      }
    }
  }

  return TIERS.filter((tier) => Boolean(raw[tier]));
}

function buildStages(raw, tiers) {
  const stages = {};
  const rolling = {};
  const fallbackWeight = findFallbackWeight(raw);

  for (let i = 0; i < tiers.length; i++) {
    const tier = tiers[i];
    mergeStats(rolling, raw[tier]);

    if (rolling.weight === undefined) {
      rolling.weight = fallbackWeight;
    }

    const baseStats = mergeStats({}, rolling);
    const rawMax = raw[`max_${tier}`];
    const hasMaxBlock = Boolean(rawMax && typeof rawMax === 'object' && Object.keys(rawMax).length > 0);
    const maxStats = hasMaxBlock ? mergeStats({}, rawMax) : null;

    // 0-based max level index: 0 for static tiers (divine / no max_<tier>), else MAX_LEVEL[tier] - 1
    const maxLevelIndex = hasMaxBlock && tier !== 'divine'
      ? Math.max(0, (MAX_LEVEL[tier] || 1) - 1)
      : 0;

    stages[tier] = {
      tier,
      baseStats,
      maxStats,
      maxLevelIndex,
      levelCount: maxLevelIndex + 1,
    };
  }

  return stages;
}

function buildOptionalImageIndexMap(indexData) {
  const map = new Map();
  if (!indexData) { return map; }

  if (Array.isArray(indexData)) {
    for (const file of indexData) {
      const str = String(file);
      const base = str.replace(/\.png$/i, '');
      map.set(normalizeName(base), str.endsWith('.png') ? str : `${str}.png`);
    }
    return map;
  }

  if (typeof indexData === 'object') {
    const entries = Array.isArray(indexData.files)
      ? indexData.files.map((f) => [f.replace(/\.png$/i, ''), f])
      : Object.entries(indexData);

    for (const [k, v] of entries) {
      if (typeof v === 'string') {
        map.set(normalizeName(k), v);
      }
    }
  }

  return map;
}

async function tryLoadOptionalImageIndex() {
  if (!PATHS.itemImagesIndexOptional) { return null; }
  try {
    const res = await fetch(PATHS.itemImagesIndexOptional);
    if (!res.ok) { return null; }
    return await res.json();
  } catch {
    return null;
  }
}

function resolveItemImageUrl(rawName, spriteKeyMap, optionalIndexMap) {
  if (Object.prototype.hasOwnProperty.call(IMAGE_ALIASES, rawName)) {
    const alias = IMAGE_ALIASES[rawName];
    return alias ? urlItemImage(alias) : PATHS.unknownItemIcon;
  }

  const norm = normalizeName(rawName);
  const spriteKey = spriteKeyMap.get(norm);
  if (spriteKey) {
    return urlItemImage(`${spriteKey}.png`);
  }

  const optFile = optionalIndexMap.get(norm);
  if (optFile) {
    return urlItemImage(optFile);
  }

  return PATHS.unknownItemIcon;
}

function resolveItemSpriteSize(raw, spritesMap, spriteKeyMap) {
  const norm = normalizeName(raw.name);
  const spriteKey = spriteKeyMap.get(norm);
  const spriteBox = spriteKey && spritesMap ? spritesMap[spriteKey] : null;

  const width = typeof raw.width === 'number' && raw.width > 0
    ? raw.width
    : (spriteBox && spriteBox.width) || 160;
  const height = typeof raw.height === 'number' && raw.height > 0
    ? raw.height
    : (spriteBox && spriteBox.height) || 160;

  return { width, height };
}

function createSyntheticAttachments(width, height, type) {
  const w = Number.isFinite(width) && width > 0 ? width : 160;
  const h = Number.isFinite(height) && height > 0 ? height : 160;

  if (type === 'TORSO') {
    return {
      leg1:   { x: w * 0.40, y: h * 0.90 },
      leg2:   { x: w * 0.80, y: h * 0.90 },
      side1:  { x: w * 0.25, y: h * 0.60 },
      side3:  { x: w * 0.20, y: h * 0.30 },
      side2:  { x: w * 0.75, y: h * 0.60 },
      side4:  { x: w * 0.80, y: h * 0.30 },
      top1:   { x: w * 0.25, y: h * 0.10 },
      top2:   { x: w * 0.75, y: h * 0.10 },
      hat:    { x: w * 0.50, y: h * 0.10 },
      charge: { x: w * 0.10, y: h * 0.50 },
    };
  }
  if (type === 'LEGS') {
    return { x: w * 0.50, y: h * 0.10 };
  }
  if (type === 'SIDE_WEAPON') {
    return { x: w * 0.30, y: h * 0.50 };
  }
  if (type === 'TOP_WEAPON') {
    return { x: w * 0.30, y: h * 0.80 };
  }
  return null;
}

function cloneAttachments(att) {
  if (!att || typeof att !== 'object') { return null; }
  if (typeof att.x === 'number' && typeof att.y === 'number') {
    return { x: att.x, y: att.y };
  }
  const copy = {};
  for (const [k, pt] of Object.entries(att)) {
    if (pt && typeof pt.x === 'number' && typeof pt.y === 'number') {
      copy[k] = { x: pt.x, y: pt.y };
    }
  }
  return copy;
}

function normalizeItem(raw, spritesMap, spriteKeyMap, optionalIndexMap) {
  const tiers = parseTransformRange(raw);
  const stages = buildStages(raw, tiers);
  const startTier = tiers[0];
  const finalTier = tiers[tiers.length - 1];
  const rawTags = Array.isArray(raw.tags) ? raw.tags : [];
  const startStats = stages[startTier] ? stages[startTier].baseStats : {};
  const size = resolveItemSpriteSize(raw, spritesMap, spriteKeyMap);

  const tags = {
    melee: rawTags.includes('melee'),
    sword: rawTags.includes('sword'),
    roller: rawTags.includes('roller'),
    premium: TIERS.indexOf(startTier) >= TIERS.indexOf('legendary'),
    requireJump: Boolean(startStats.advance || startStats.retreat),
  };

  const attachment = cloneAttachments(raw.attachment)
    || createSyntheticAttachments(size.width, size.height, raw.type);

  return {
    id: Number(raw.id),
    name: String(raw.name),
    type: String(raw.type),
    element: String(raw.element || 'PHYSICAL'),
    transformRange: String(raw.transform_range || ''),
    tiers,
    startTier,
    finalTier,
    stages,
    tags,
    width: size.width,
    height: size.height,
    attachment,
    hasRealAttachment: Boolean(raw.attachment),
    imageUrl: resolveItemImageUrl(raw.name, spriteKeyMap, optionalIndexMap),
  };
}

// Resolves id, name, raw items.json object, slot snapshot (from mech.js),
// item ref ({ id, tier, level }), or wrapper ({ item }) into a normalized item.
function resolveNormalizedItem(itemOrId, depth = 0) {
  if (!itemOrId || depth > 3) { return null; }

  if (typeof itemOrId === 'object') {
    if (itemOrId.stages && typeof itemOrId.imageUrl === 'string') {
      return itemOrId;
    }
    if (itemOrId.item && typeof itemOrId.item === 'object') {
      const nested = resolveNormalizedItem(itemOrId.item, depth + 1);
      if (nested) { return nested; }
    }
    if (itemOrId.id !== undefined && itemOrId.id !== null) {
      const byId = getItemById(itemOrId.id);
      if (byId) { return byId; }
    }
    if (itemOrId.raw && itemOrId.raw.id !== undefined && itemOrId.raw.id !== null) {
      const byRawId = getItemById(itemOrId.raw.id);
      if (byRawId) { return byRawId; }
    }
    if (itemOrId.name) {
      const byName = getItemByName(itemOrId.name);
      if (byName) { return byName; }
    }
    return null;
  }

  const byId = getItemById(itemOrId);
  if (byId) { return byId; }

  if (typeof itemOrId === 'string') {
    return getItemByName(itemOrId);
  }
  return null;
}

// ---------- Public loader ----------
export async function loadItems() {
  if (cachedData) { return cachedData; }
  if (loadPromise) { return loadPromise; }

  loadPromise = (async () => {
    const [itemsRes, optionalIndexRaw] = await Promise.all([
      fetch(PATHS.itemsJson),
      tryLoadOptionalImageIndex(),
    ]);

    if (!itemsRes.ok) {
      throw new Error(`Failed to load ${PATHS.itemsJson}: ${itemsRes.status}`);
    }

    const rawPack = await itemsRes.json();
    const spritesMap = rawPack && rawPack.spritesMap ? rawPack.spritesMap : {};
    const spriteKeyMap = new Map();
    for (const key of Object.keys(spritesMap)) {
      spriteKeyMap.set(normalizeName(key), key);
    }

    const optionalIndexMap = buildOptionalImageIndexMap(optionalIndexRaw);
    const rawItems = Array.isArray(rawPack.items) ? rawPack.items : [];

    const list = [];
    const byId = new Map();
    const byName = new Map();
    const byType = new Map();

    for (const raw of rawItems) {
      const item = normalizeItem(raw, spritesMap, spriteKeyMap, optionalIndexMap);
      list.push(item);
      byId.set(item.id, item);
      byName.set(normalizeName(item.name), item);

      if (!byType.has(item.type)) {
        byType.set(item.type, []);
      }
      byType.get(item.type).push(item);
    }

    cachedData = {
      version: rawPack.version || '3',
      list,
      byId,
      byName,
      byType,
      spritesMap,
      getById: (id) => byId.get(Number(id)) || null,
      getByName: (name) => byName.get(normalizeName(name)) || null,
    };

    return cachedData;
  })();

  try {
    return await loadPromise;
  } catch (err) {
    loadPromise = null;
    throw err;
  }
}

// ---------- Query & stat interpolation API ----------
export function getItemsData() {
  return cachedData;
}

export function getItemById(id) {
  if (!cachedData || id === null || id === undefined || id === '') { return null; }
  const numId = Number(id);
  if (!Number.isFinite(numId)) { return null; }
  return cachedData.byId.get(numId) || null;
}

export function getItemByName(name) {
  if (!cachedData || !name) { return null; }
  return cachedData.byName.get(normalizeName(name)) || null;
}

export function getItemsByType(type) {
  if (!cachedData || !type) { return []; }
  return cachedData.byType.get(String(type)) || [];
}

export const getItemByType = getItemsByType;

export function getItemImageUrl(itemOrId) {
  if (itemOrId && typeof itemOrId === 'object' && typeof itemOrId.imageUrl === 'string' && itemOrId.imageUrl) {
    return itemOrId.imageUrl;
  }
  const item = resolveNormalizedItem(itemOrId);
  if (item && typeof item.imageUrl === 'string' && item.imageUrl) {
    return item.imageUrl;
  }
  return PATHS.unknownItemIcon;
}

export function getItemAttachments(itemOrId) {
  const item = resolveNormalizedItem(itemOrId);
  if (item) {
    return item.attachment || createSyntheticAttachments(item.width, item.height, item.type);
  }
  if (itemOrId && typeof itemOrId === 'object') {
    if (itemOrId.attachment) { return cloneAttachments(itemOrId.attachment); }
    if (itemOrId.type) {
      return createSyntheticAttachments(itemOrId.width, itemOrId.height, itemOrId.type);
    }
  }
  return null;
}

export function resolveTierForItem(item, tier) {
  if (!item || !item.tiers || item.tiers.length === 0) { return 'common'; }
  if (tier && item.stages[tier]) { return tier; }
  return item.finalTier;
}

export function getTierMaxLevelIndex(item, tier) {
  const norm = resolveNormalizedItem(item) || item;
  if (!norm || !norm.stages) { return 0; }
  const resolved = resolveTierForItem(norm, tier);
  const stage = norm.stages[resolved];
  return stage ? stage.maxLevelIndex : 0;
}

export function clampLevel(item, tier, level = 0) {
  const maxIdx = getTierMaxLevelIndex(item, tier);
  const lv = Number(level);
  if (Number.isNaN(lv)) { return 0; }
  return Math.max(0, Math.min(Math.trunc(lv), maxIdx));
}

export function getDisplayLevel(item, tier, level = 0) {
  const norm = resolveNormalizedItem(item) || item;
  if (!norm || !norm.stages) { return '1'; }
  const resolved = resolveTierForItem(norm, tier);
  const lv = clampLevel(norm, resolved, level);
  const maxIdx = getTierMaxLevelIndex(norm, resolved);
  const isFinal = resolved === norm.finalTier;
  if (isFinal && lv === maxIdx) { return 'max'; }
  return String(lv + 1);
}

export function getNextTier(item, currentTier) {
  const norm = resolveNormalizedItem(item) || item;
  if (!norm || !norm.tiers) { return null; }
  const idx = norm.tiers.indexOf(currentTier);
  if (idx === -1 || idx + 1 >= norm.tiers.length) { return null; }
  return norm.tiers[idx + 1];
}

export function getItemStats(itemOrId, tier, level = 0) {
  const item = resolveNormalizedItem(itemOrId);
  if (!item || !item.stages) { return {}; }

  const resolvedTier = resolveTierForItem(item, tier);
  const stage = item.stages[resolvedTier];
  if (!stage) { return {}; }

  const maxIdx = stage.maxLevelIndex;
  const lv = clampLevel(item, resolvedTier, level);
  const base = stage.baseStats;
  const max = stage.maxStats;
  const out = {};

  for (const [key, baseVal] of Object.entries(base)) {
    const maxVal = max ? max[key] : undefined;

    if (Array.isArray(baseVal)) {
      const m0 = Array.isArray(maxVal) ? maxVal[0] : undefined;
      const m1 = Array.isArray(maxVal) ? maxVal[1] : undefined;
      out[key] = [
        interpolateStat(baseVal[0], m0, lv, maxIdx),
        interpolateStat(baseVal[1], m1, lv, maxIdx),
      ];
    } else if (typeof baseVal === 'number') {
      out[key] = interpolateStat(baseVal, maxVal, lv, maxIdx);
    }
  }

  return out;
}

export function getItemMaxStats(itemOrId) {
  const item = resolveNormalizedItem(itemOrId);
  if (!item) { return {}; }
  const maxIdx = getTierMaxLevelIndex(item, item.finalTier);
  return getItemStats(item, item.finalTier, maxIdx);
}

export function getItemWeight(itemOrId) {
  const item = resolveNormalizedItem(itemOrId);
  if (!item || !item.stages) { return 0; }
  const stage = item.stages[item.startTier];
  return stage && typeof stage.baseStats.weight === 'number' ? stage.baseStats.weight : 0;
}

export function isResistModule(itemOrId) {
  const item = resolveNormalizedItem(itemOrId);
  if (!item || item.type !== 'MODULE' || !item.stages) { return false; }
  const stats = item.stages[item.startTier]?.baseStats || {};
  return Boolean(stats.phyRes || stats.expRes || stats.eleRes);
}

export function createItemInstance(itemOrId, maxed = true) {
  const item = resolveNormalizedItem(itemOrId);
  if (!item) { return null; }
  const tier = maxed ? item.finalTier : item.startTier;
  const level = maxed ? getTierMaxLevelIndex(item, tier) : 0;
  return { id: item.id, tier, level };
}
