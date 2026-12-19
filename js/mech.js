// js/mech.js
// Mech builds for Super Mechs Web: slots, weight/overload, stat resolving,
// resistance-stack rule, Arena Shop buffs and localStorage persistence.
//
// Sources of truth:
//   - gamerules.py / mech.py / tools/stats.py / arenashop.py (AI_FORMULAS_REF.txt)
//   - BMMechBattleData.as (HP / energy / heat / resistances are summed over
//     TORSO + LEGS + MODULES only), BMMechStatsResolver.as (shop uses Math.ceil)
//
// This file reads the RAW data/items.json records itself (it does not depend on
// the shape of js/items.js). Items equipped in a build are stored as plain refs:
//   { id: <items.json id>, tier: 'common'|'rare'|'epic'|'legendary'|'mythical'|'divine', level: <0..maxLevel> }

import * as CFG from './config.js';

// ---------------------------------------------------------------------------
// 1. Constants and rules
// ---------------------------------------------------------------------------

const TIER_ORDER = ['common', 'rare', 'epic', 'legendary', 'mythical', 'divine'];
const TIER_INITIAL = { C: 0, R: 1, E: 2, L: 3, M: 4, D: 5 };
// Max level (0-based, inclusive) of each tier. Divine has no max_ block -> static stats.
const FALLBACK_MAX_LEVEL = { common: 10, rare: 20, epic: 30, legendary: 40, mythical: 50, divine: 0 };

function pickNumber(...candidates) {
  for (const c of candidates) {
    if (typeof c === 'number' && Number.isFinite(c)) return c;
  }
  return undefined;
}

const BUILD_CFG = (CFG && typeof CFG.BUILD === 'object' && CFG.BUILD) || {};

export const RULES = Object.freeze({
  MAX_WEIGHT: pickNumber(BUILD_CFG.MAX_WEIGHT, BUILD_CFG.maxWeight) ?? 1000,
  OVERLOAD: pickNumber(BUILD_CFG.OVERLOAD, BUILD_CFG.overload) ?? 10,
  // HP lost per kg above MAX_WEIGHT (STAT_PENALTIES_PER_KG[hit_points] = 15)
  HP_PENALTY_PER_KG:
    pickNumber(
      BUILD_CFG.HP_PENALTY_PER_KG,
      BUILD_CFG.STAT_PENALTIES_PER_KG && BUILD_CFG.STAT_PENALTIES_PER_KG.health,
      BUILD_CFG.STAT_PENALTIES_PER_KG && BUILD_CFG.STAT_PENALTIES_PER_KG.hit_points
    ) ?? 15,
  // items.json stat keys that may occur in at most ONE module of a mech
  EXCLUSIVE_STATS: Object.freeze(['phyRes', 'expRes', 'eleRes']),
  MECH_COUNT: pickNumber(BUILD_CFG.MECH_COUNT, BUILD_CFG.mechCount) ?? 3,
});

/** Absolute weight limit: above it the mech cannot enter a battle. */
export const MAX_ALLOWED_WEIGHT = RULES.MAX_WEIGHT + RULES.OVERLOAD;

// Slots in a mech build (ids are used as keys in saved builds).
export const SLOT_DEFS = Object.freeze([
  { id: 'torso', type: 'TORSO' },
  { id: 'legs', type: 'LEGS' },
  { id: 'top1', type: 'TOP_WEAPON' },
  { id: 'top2', type: 'TOP_WEAPON' },
  { id: 'side1', type: 'SIDE_WEAPON' },
  { id: 'side2', type: 'SIDE_WEAPON' },
  { id: 'side3', type: 'SIDE_WEAPON' },
  { id: 'side4', type: 'SIDE_WEAPON' },
  { id: 'drone', type: 'DRONE' },
  { id: 'module1', type: 'MODULE' },
  { id: 'module2', type: 'MODULE' },
  { id: 'module3', type: 'MODULE' },
  { id: 'module4', type: 'MODULE' },
  { id: 'module5', type: 'MODULE' },
  { id: 'module6', type: 'MODULE' },
  { id: 'module7', type: 'MODULE' },
  { id: 'module8', type: 'MODULE' },
  { id: 'charge', type: 'CHARGE' },
  { id: 'hook', type: 'HOOK' },
  { id: 'teleporter', type: 'TELEPORTER' },
]);

export const SLOT_IDS = Object.freeze(SLOT_DEFS.map((s) => s.id));
const SLOT_TYPE = new Map(SLOT_DEFS.map((s) => [s.id, s.type]));

/** Slot ids that accept the given items.json type, in build order. */
export function slotsForType(type) {
  return SLOT_DEFS.filter((s) => s.type === type).map((s) => s.id);
}

/** items.json type required by a slot id (or undefined). */
export function slotType(slotId) {
  return SLOT_TYPE.get(slotId);
}

// Types whose stats count towards HP / energy / heat / resistances of the mech (BMMechBattleData.as).
const BODY_STAT_TYPES = new Set(['TORSO', 'LEGS', 'MODULE']);
// Types that deal damage and therefore receive Arena Shop damage buffs.
const DAMAGE_TYPES = new Set(['TOP_WEAPON', 'SIDE_WEAPON', 'DRONE', 'TELEPORTER', 'CHARGE', 'HOOK', 'LEGS']);

// ---------------------------------------------------------------------------
// 2. Arena Shop (progressions from arenashop.py; rounding from BMMechStatsResolver.as)
// ---------------------------------------------------------------------------

const TYPICAL = [0, 1, 3, 5, 7, 9, 11, 13, 15, 17, 20];
const DOUBLED = TYPICAL.map((x) => x * 2);
const NEGATIVE = TYPICAL.map((x) => -x);
const HP_PROGRESSION = [0, 10, 30, 60, 90, 120, 150, 180, 220, 260, 300, 350];

const SHOP_DEFAULTS = {
  energy_capacity: TYPICAL,
  energy_regeneration: TYPICAL,
  energy_damage: TYPICAL,
  heat_capacity: TYPICAL,
  heat_cooling: TYPICAL,
  heat_damage: TYPICAL,
  physical_damage: TYPICAL,
  explosive_damage: TYPICAL,
  electric_damage: TYPICAL,
  physical_resistance: DOUBLED,
  explosive_resistance: DOUBLED,
  electric_resistance: DOUBLED,
  total_hp: HP_PROGRESSION, // absolute HP addon, not a percent
  backfire_reduction: NEGATIVE,
};

function readShopProgression(category) {
  const fromCfg = CFG && CFG.ARENA_SHOP && CFG.ARENA_SHOP[category];
  if (Array.isArray(fromCfg) && fromCfg.length > 0) return fromCfg;
  if (fromCfg && Array.isArray(fromCfg.progression) && fromCfg.progression.length > 0) {
    return fromCfg.progression;
  }
  return SHOP_DEFAULTS[category];
}

export const SHOP_CATEGORIES = Object.freeze(Object.keys(SHOP_DEFAULTS));
const SHOP_PROGRESSION = Object.fromEntries(SHOP_CATEGORIES.map((c) => [c, readShopProgression(c)]));

/** Maximum Arena Shop level of a category. */
export function shopMaxLevel(category) {
  const p = SHOP_PROGRESSION[category];
  return p ? p.length - 1 : 0;
}

/** Bonus of a category at a level: percent (or absolute HP for total_hp). */
export function shopBonus(category, level) {
  const p = SHOP_PROGRESSION[category];
  if (!p) return 0;
  const lv = clampInt(level, 0, p.length - 1);
  return p[lv];
}

/** items.json stat key -> Arena Shop category (damage-like keys of single items). */
const ITEM_STAT_TO_CATEGORY = {
  phyDmg: 'physical_damage',
  expDmg: 'explosive_damage',
  eleDmg: 'electric_damage',
  eneDmg: 'energy_damage',
  heaDmg: 'heat_damage',
  backfire: 'backfire_reduction',
};

function freshShop() {
  return Object.fromEntries(SHOP_CATEGORIES.map((c) => [c, 0]));
}

function normalizeShop(shop) {
  const out = freshShop();
  if (shop && typeof shop === 'object') {
    for (const c of SHOP_CATEGORIES) {
      if (c in shop) out[c] = clampInt(shop[c], 0, shopMaxLevel(c));
    }
  }
  return out;
}

// BMMechStatsResolver.getValueSub: Math.ceil(value * (100 + bonus) / 100)
function buffPercent(value, category, shop) {
  const pct = shopBonus(category, shop[category]);
  if (pct === 0) return value;
  return Math.ceil((value * (100 + pct)) / 100);
}

/**
 * Applies Arena Shop buffs to the stats of ONE item (damage, energy/heat damage, backfire).
 * Range-like values (arrays) are buffed element-wise. Returns a new object.
 */
export function buffItemStats(stats, shop) {
  const s = normalizeShop(shop);
  const out = {};
  for (const [key, value] of Object.entries(stats)) {
    const category = ITEM_STAT_TO_CATEGORY[key];
    if (!category) {
      out[key] = Array.isArray(value) ? value.slice() : value;
    } else if (Array.isArray(value)) {
      out[key] = value.map((v) => (typeof v === 'number' ? buffPercent(v, category, s) : v));
    } else if (typeof value === 'number') {
      out[key] = buffPercent(value, category, s);
    } else {
      out[key] = value;
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// 3. Small helpers
// ---------------------------------------------------------------------------

function clampInt(value, min, max) {
  const n = Math.trunc(Number(value));
  if (!Number.isFinite(n)) return min;
  return Math.min(max, Math.max(min, n));
}

// Python's round(): ties go to the even integer (matches the reference lerp()).
function roundHalfEven(x) {
  const f = Math.floor(x);
  const d = x - f;
  if (d < 0.5) return f;
  if (d > 0.5) return f + 1;
  return f % 2 === 0 ? f : f + 1;
}

// supermechs/serial/stat_providers.py: lower + round((upper - lower) * weight)
function lerp(lower, upper, weight) {
  return lower + roundHalfEven((upper - lower) * weight);
}

function lerpStat(lower, upper, weight) {
  if (Array.isArray(upper)) {
    const low = Array.isArray(lower) ? lower : [];
    return upper.map((u, i) => (typeof u === 'number' && typeof low[i] === 'number' ? lerp(low[i], u, weight) : u));
  }
  if (typeof upper === 'number' && typeof lower === 'number') return lerp(lower, upper, weight);
  return upper;
}

function copyStat(value) {
  return Array.isArray(value) ? value.slice() : value;
}

function mergeBlock(target, block) {
  for (const [key, value] of Object.entries(block)) target[key] = copyStat(value);
}

function has(obj, key) {
  return obj != null && obj[key] !== undefined && obj[key] !== null;
}

function num(value) {
  return typeof value === 'number' && Number.isFinite(value) ? value : 0;
}

// ---------------------------------------------------------------------------
// 4. Item registry (raw data/items.json records)
// ---------------------------------------------------------------------------

const REG = {
  ready: false,
  list: [],
  byId: new Map(),
  byName: new Map(),
  meta: new Map(), // id -> { start, end, requireJump }
  warnings: [],
};

function buildMeta(raw) {
  let start = 0;
  let end = 5;
  const range = typeof raw.transform_range === 'string' ? raw.transform_range.split('-') : null;
  if (range && range.length === 2 && range[0] in TIER_INITIAL && range[1] in TIER_INITIAL) {
    start = TIER_INITIAL[range[0]];
    end = TIER_INITIAL[range[1]];
  } else {
    const present = TIER_ORDER.map((t, i) => (raw[t] ? i : -1)).filter((i) => i >= 0);
    if (present.length) {
      start = present[0];
      end = present[present.length - 1];
    }
  }
  // supermechs/serial/items.py: tag "require_jump" if the START stage has advance/retreat
  const startBlock = raw[TIER_ORDER[start]] || {};
  const requireJump = has(startBlock, 'advance') || has(startBlock, 'retreat');
  return { start, end, requireJump };
}

function registerItems(list) {
  REG.list = [];
  REG.byId.clear();
  REG.byName.clear();
  REG.meta.clear();
  REG.warnings = [];
  for (const raw of list) {
    if (!raw || typeof raw.id !== 'number' || typeof raw.type !== 'string') continue;
    REG.list.push(raw);
    REG.byId.set(raw.id, raw);
    REG.byName.set(String(raw.name).toLowerCase(), raw);
    const meta = buildMeta(raw);
    REG.meta.set(raw.id, meta);
    // Some items (3 mythical torsos) have no weight in the source data.
    const weight = getItemStats(raw, TIER_ORDER[meta.start], 0).weight;
    if (typeof weight !== 'number') {
      REG.warnings.push(`Item "${raw.name}" (id ${raw.id}) has no weight in items.json; counted as 0 kg.`);
    }
  }
  REG.ready = REG.list.length > 0;
}

function looksLikeRawList(list) {
  return Array.isArray(list) && list.length > 0 && typeof list[0] === 'object' && 'transform_range' in list[0];
}

/**
 * Loads item data and the saved state. Safe to call more than once.
 * options.items: optional array of RAW items.json records (otherwise data/items.json is fetched).
 */
export async function initMech(options = {}) {
  let list = null;
  const given = options.items && options.items.list ? options.items.list : options.items;
  if (looksLikeRawList(given)) list = given;

  if (!list) {
    const url = (CFG && CFG.PATHS && (CFG.PATHS.items || CFG.PATHS.itemsJson)) || 'data/items.json';
    const response = await fetch(url);
    if (!response.ok) throw new Error(`mech.js: cannot load ${url} (${response.status})`);
    const json = await response.json();
    list = Array.isArray(json) ? json : json.items;
  }
  registerItems(list);
  loadState();
  for (const w of REG.warnings) console.warn('[mech]', w);
  emit('init');
  return REG.ready;
}

export function isReady() {
  return REG.ready;
}

export function getAllItems() {
  return REG.list.slice();
}

export function getItemById(id) {
  return REG.byId.get(id) || null;
}

export function getItemByName(name) {
  return REG.byName.get(String(name).toLowerCase()) || null;
}

export function getItemsByType(type) {
  return REG.list.filter((i) => i.type === type);
}

/** Items that can be put into the given slot id. */
export function getItemsForSlot(slotId) {
  const type = slotType(slotId);
  return type ? getItemsByType(type) : [];
}

export function getDataWarnings() {
  return REG.warnings.slice();
}

function toRaw(itemOrId) {
  if (itemOrId && typeof itemOrId === 'object') return itemOrId;
  return REG.byId.get(itemOrId) || null;
}

function metaOf(raw) {
  return REG.meta.get(raw.id) || buildMeta(raw);
}

// ---------------------------------------------------------------------------
// 5. Tiers, levels and stats of a single item
// ---------------------------------------------------------------------------

function levelCap(tier) {
  if (tier === 'divine') return 0;
  const cfgMax = CFG && CFG.MAX_LEVEL;
  const fromCfg = cfgMax && pickNumber(cfgMax[tier], cfgMax[String(tier).toUpperCase()]);
  if (typeof fromCfg === 'number' && fromCfg > 0) return fromCfg;
  return FALLBACK_MAX_LEVEL[tier];
}

/** Tier names this item can have, lowest first (from transform_range). */
export function itemTiers(itemOrId) {
  const raw = toRaw(itemOrId);
  if (!raw) return [];
  const { start, end } = metaOf(raw);
  return TIER_ORDER.slice(start, end + 1);
}

/** Highest 0-based level of the item at a tier (0 if the tier has static stats). */
export function itemMaxLevel(itemOrId, tier) {
  const raw = toRaw(itemOrId);
  if (!raw) return 0;
  const t = itemTiers(raw).includes(tier) ? tier : itemTiers(raw)[0];
  return raw['max_' + t] ? levelCap(t) : 0;
}

/** Stats of an item at tier/level (items.json keys). Arrays are [min, max]. */
export function getItemStats(itemOrId, tier, level = 0) {
  const raw = toRaw(itemOrId);
  if (!raw) return {};
  const meta = metaOf(raw);
  let tierIndex = TIER_ORDER.indexOf(tier);
  if (tierIndex < meta.start) tierIndex = meta.start;
  if (tierIndex > meta.end) tierIndex = meta.end;

  // Stats not repeated in a higher tier carry over from the lower ones (rolling merge).
  const stats = {};
  for (let i = meta.start; i <= tierIndex; i++) {
    const block = raw[TIER_ORDER[i]];
    if (block) mergeBlock(stats, block);
  }

  const tierName = TIER_ORDER[tierIndex];
  const maxBlock = raw['max_' + tierName];
  if (!maxBlock) return stats;

  const maxLevel = levelCap(tierName);
  const lv = clampInt(level, 0, maxLevel);
  if (lv === 0 || maxLevel === 0) return stats;
  if (lv === maxLevel) {
    mergeBlock(stats, maxBlock);
    return stats;
  }
  const weight = lv / maxLevel;
  for (const [key, upper] of Object.entries(maxBlock)) {
    stats[key] = lerpStat(stats[key], upper, weight);
  }
  return stats;
}

/** Creates an item ref. Defaults: first tier, level 0. */
export function makeItemRef(id, tier, level = 0) {
  const raw = toRaw(id);
  if (!raw) return null;
  const tiers = itemTiers(raw);
  const t = tiers.includes(tier) ? tier : tiers[0];
  return { id: raw.id, tier: t, level: clampInt(level, 0, itemMaxLevel(raw, t)) };
}

/** Creates an item ref at final tier and max level. */
export function makeMaxedRef(id) {
  const raw = toRaw(id);
  if (!raw) return null;
  const tiers = itemTiers(raw);
  const t = tiers[tiers.length - 1];
  return { id: raw.id, tier: t, level: itemMaxLevel(raw, t) };
}

/** Level text shown in the UI: "max" at final tier and level, otherwise level + 1. */
export function itemDisplayLevel(ref) {
  const raw = ref && toRaw(ref.id);
  if (!raw) return '';
  const tiers = itemTiers(raw);
  const finalTier = tiers[tiers.length - 1];
  if (ref.tier === finalTier && ref.level >= itemMaxLevel(raw, ref.tier)) return 'max';
  return String(ref.level + 1);
}

/** Whether the item needs jumping legs (has advance/retreat). */
export function itemRequiresJump(itemOrId) {
  const raw = toRaw(itemOrId);
  return raw ? metaOf(raw).requireJump : false;
}

function sanitizeRef(ref) {
  if (!ref || typeof ref !== 'object') return null;
  return makeItemRef(ref.id, ref.tier, ref.level);
}

// ---------------------------------------------------------------------------
// 6. Builds: creation, equip rules, validation
// ---------------------------------------------------------------------------

export function createEmptyBuild(name = '') {
  return { name, slots: {} };
}

function cloneBuild(build) {
  const slots = {};
  for (const [slotId, ref] of Object.entries(build.slots || {})) {
    if (ref) slots[slotId] = { id: ref.id, tier: ref.tier, level: ref.level };
  }
  return { name: build.name || '', slots };
}

// Resolved parts of a build, in SLOT_DEFS order. Unknown items are skipped.
function resolveParts(build) {
  const parts = [];
  for (const def of SLOT_DEFS) {
    const ref = build.slots && build.slots[def.id];
    if (!ref) continue;
    const raw = REG.byId.get(ref.id);
    if (!raw) continue;
    parts.push({ slot: def.id, slotType: def.type, ref, raw, stats: getItemStats(raw, ref.tier, ref.level) });
  }
  return parts;
}

function exclusiveKeys(stats) {
  return RULES.EXCLUSIVE_STATS.filter((k) => has(stats, k));
}

function legsJump(build) {
  const ref = build.slots && build.slots.legs;
  if (!ref) return null; // unknown: no legs yet
  const raw = REG.byId.get(ref.id);
  if (!raw) return null;
  return num(getItemStats(raw, ref.tier, ref.level).jump);
}

function buildNeedsJump(build, ignoreSlot) {
  for (const [slotId, ref] of Object.entries(build.slots || {})) {
    if (!ref || slotId === ignoreSlot) continue;
    if (itemRequiresJump(ref.id)) return true;
  }
  return false;
}

/**
 * Checks whether a ref may be placed into a slot of a build.
 * Does NOT check weight (weight only blocks entering a battle, see validateBuild).
 * Returns { ok, reason?, message? }.
 */
export function canEquip(build, slotId, ref) {
  const type = slotType(slotId);
  if (!type) return fail('BAD_SLOT', 'Неизвестный слот');
  const clean = sanitizeRef(ref);
  if (!clean) return fail('UNKNOWN_ITEM', 'Неизвестный предмет');
  const raw = REG.byId.get(clean.id);
  if (raw.type !== type) return fail('WRONG_SLOT', 'Предмет не подходит для этого слота');
  if (ref.tier !== undefined && !itemTiers(raw).includes(ref.tier)) {
    return fail('TIER_UNREACHABLE', 'У предмета нет такого тира');
  }

  const stats = getItemStats(raw, clean.tier, clean.level);

  // Resistance stack: phyRes/expRes/eleRes at most once among all modules.
  if (type === 'MODULE') {
    const mine = exclusiveKeys(stats);
    if (mine.length) {
      for (const other of SLOT_IDS) {
        if (slotType(other) !== 'MODULE' || other === slotId) continue;
        const otherRef = build.slots && build.slots[other];
        if (!otherRef || !REG.byId.has(otherRef.id)) continue;
        const otherKeys = exclusiveKeys(getItemStats(otherRef.id, otherRef.tier, otherRef.level));
        if (mine.some((k) => otherKeys.includes(k))) {
          return fail('RESIST_STACK', 'Резист уже есть в другом модуле (можно только один модуль на каждый резист)');
        }
      }
    }
  }

  // Items with advance/retreat need legs that can jump (tag "require_jump").
  if (type === 'LEGS') {
    if (num(stats.jump) <= 0 && buildNeedsJump(build, 'legs')) {
      return fail('REQUIRE_JUMP', 'Этим ногам не хватает прыжка для установленного оружия');
    }
  } else if (metaOf(raw).requireJump) {
    const jump = legsJump(build);
    if (jump !== null && jump <= 0) {
      return fail('REQUIRE_JUMP', 'Для этого предмета нужны ноги с прыжком');
    }
  }
  return { ok: true };
}

function fail(reason, message) {
  return { ok: false, reason, message };
}

/** First free slot of the type in a build, or null if all are taken. */
export function findFreeSlot(build, type) {
  for (const id of slotsForType(type)) {
    if (!(build.slots && build.slots[id])) return id;
  }
  return null;
}

/**
 * Full build validation. errors block entering a battle, warnings do not.
 * opts.shop overrides the stored Arena Shop levels.
 */
export function validateBuild(build, opts = {}) {
  const errors = [];
  const warnings = [];
  const add = (list, code, message, slot) => list.push(slot ? { code, message, slot } : { code, message });

  for (const [slotId, ref] of Object.entries(build.slots || {})) {
    if (!ref) continue;
    if (!slotType(slotId)) {
      add(errors, 'BAD_SLOT', 'Неизвестный слот', slotId);
    } else if (!REG.byId.has(ref.id)) {
      add(errors, 'UNKNOWN_ITEM', 'Неизвестный предмет', slotId);
    } else if (REG.byId.get(ref.id).type !== slotType(slotId)) {
      add(errors, 'WRONG_SLOT', 'Предмет в неподходящем слоте', slotId);
    }
  }

  if (!(build.slots && build.slots.torso)) add(errors, 'NO_TORSO', 'Не установлен торс', 'torso');
  if (!(build.slots && build.slots.legs)) add(errors, 'NO_LEGS', 'Не установлены ноги', 'legs');

  // Re-check module resist stacking and jump requirement on the stored build.
  for (const slotId of SLOT_IDS) {
    const ref = build.slots && build.slots[slotId];
    if (!ref || !REG.byId.has(ref.id)) continue;
    const without = cloneBuild(build);
    delete without.slots[slotId];
    const res = canEquip(without, slotId, ref);
    if (!res.ok && (res.reason === 'RESIST_STACK' || res.reason === 'REQUIRE_JUMP')) {
      add(errors, res.reason, res.message, slotId);
    }
  }

  const stats = computeMechStats(build, opts);
  if (stats.overweight) {
    add(errors, 'OVERWEIGHT', `Перевес: ${stats.weight} кг при пределе ${MAX_ALLOWED_WEIGHT} кг`);
  } else if (stats.overloadKg > 0) {
    add(warnings, 'OVERLOADED', `Перегруз ${stats.overloadKg} кг: −${stats.hpPenalty} HP`);
  }
  if (stats.invalidHp && build.slots && build.slots.torso) {
    add(errors, 'INVALID_HP', 'После штрафа за перегруз HP меньше 1');
  }
  if (!stats.weaponCount) add(warnings, 'NO_WEAPONS', 'Нет оружия');

  return { ok: errors.length === 0, errors, warnings, stats };
}

// ---------------------------------------------------------------------------
// 7. Mech stats
// ---------------------------------------------------------------------------

/**
 * Final stats of a build.
 *   opts.shop                  Arena Shop levels (default: stored levels)
 *   opts.applyOverloadPenalty  false -> no HP penalty for overload (default true)
 * Returned fields (all numbers unless noted):
 *   weight, overloadKg, overweight(bool), hpPenalty,
 *   hp (final max HP), invalidHp(bool),
 *   energyMax, energyRegen, heatMax, heatCooling,
 *   resist { phy, exp, ele }, walk, jump, weaponCount,
 *   base { ... same values before Arena Shop and before overload penalty }
 */
export function computeMechStats(build, opts = {}) {
  const shop = normalizeShop(opts.shop !== undefined ? opts.shop : state.shop);
  const parts = resolveParts(build);

  let weight = 0;
  let weaponCount = 0;
  const sum = { health: 0, eneCap: 0, eneReg: 0, heaCap: 0, heaCol: 0, phyRes: 0, expRes: 0, eleRes: 0 };
  let legs = null;
  for (const part of parts) {
    weight += num(part.stats.weight);
    if (part.slotType === 'TOP_WEAPON' || part.slotType === 'SIDE_WEAPON') weaponCount++;
    if (part.slotType === 'LEGS') legs = part;
    if (BODY_STAT_TYPES.has(part.slotType)) {
      for (const key of Object.keys(sum)) sum[key] += num(part.stats[key]);
    }
  }

  const overloadKg = Math.max(0, weight - RULES.MAX_WEIGHT);
  const hpPenalty = opts.applyOverloadPenalty === false ? 0 : overloadKg * RULES.HP_PENALTY_PER_KG;
  const hpAddon = shopBonus('total_hp', shop.total_hp);
  const hp = sum.health - hpPenalty + hpAddon;

  return {
    weight,
    overloadKg,
    overweight: weight > MAX_ALLOWED_WEIGHT,
    hpPenalty,
    hp,
    invalidHp: hp < 1,
    energyMax: buffPercent(sum.eneCap, 'energy_capacity', shop),
    energyRegen: buffPercent(sum.eneReg, 'energy_regeneration', shop),
    heatMax: buffPercent(sum.heaCap, 'heat_capacity', shop),
    heatCooling: buffPercent(sum.heaCol, 'heat_cooling', shop),
    resist: {
      phy: buffPercent(sum.phyRes, 'physical_resistance', shop),
      exp: buffPercent(sum.expRes, 'explosive_resistance', shop),
      ele: buffPercent(sum.eleRes, 'electric_resistance', shop),
    },
    walk: legs ? num(legs.stats.walk) : 0,
    jump: legs ? num(legs.stats.jump) : 0,
    weaponCount,
    base: {
      hp: sum.health,
      energyMax: sum.eneCap,
      energyRegen: sum.eneReg,
      heatMax: sum.heaCap,
      heatCooling: sum.heaCol,
      resist: { phy: sum.phyRes, exp: sum.expRes, ele: sum.eleRes },
    },
  };
}

/** Total weight of a build in kg. */
export function buildWeight(build) {
  return computeMechStats(build).weight;
}

/**
 * Snapshot of a build for battle.js / render.js / ai.js.
 * Item stats of damage dealers already include Arena Shop buffs (item.stats),
 * unbuffed values stay in item.baseStats. Returns null if the build cannot fight
 * (check validateBuild for the reasons) unless opts.force is true.
 *   items: { torso, legs, drone, charge, hook, teleporter }  (item or null)
 *   top:   [top1, top2]    side: [side1..side4]    modules: [module1..module8]  (item or null)
 */
export function getBattleMech(build, opts = {}) {
  const shop = normalizeShop(opts.shop !== undefined ? opts.shop : state.shop);
  const check = validateBuild(build, { ...opts, shop });
  if (!check.ok && !opts.force) return null;

  const bySlot = {};
  for (const part of resolveParts(build)) {
    const buffed = DAMAGE_TYPES.has(part.slotType) ? buffItemStats(part.stats, shop) : part.stats;
    bySlot[part.slot] = {
      slot: part.slot,
      id: part.raw.id,
      name: part.raw.name,
      type: part.raw.type,
      element: part.raw.element,
      tags: (part.raw.tags || []).slice(),
      tier: part.ref.tier,
      level: part.ref.level,
      stats: buffed,
      baseStats: part.stats,
      attachment: part.raw.attachment || null,
      raw: part.raw,
    };
  }
  const pick = (ids) => ids.map((id) => bySlot[id] || null);
  return {
    name: build.name || '',
    stats: check.stats,
    items: {
      torso: bySlot.torso || null,
      legs: bySlot.legs || null,
      drone: bySlot.drone || null,
      charge: bySlot.charge || null,
      hook: bySlot.hook || null,
      teleporter: bySlot.teleporter || null,
    },
    top: pick(['top1', 'top2']),
    side: pick(['side1', 'side2', 'side3', 'side4']),
    modules: pick(SLOT_IDS.filter((id) => slotType(id) === 'MODULE')),
    errors: check.errors,
    warnings: check.warnings,
  };
}

// ---------------------------------------------------------------------------
// 8. State: mechs, Arena Shop, sandbox flag, localStorage
// ---------------------------------------------------------------------------

const STORE_VERSION = 1;
const STORE_KEY =
  (CFG && CFG.STORAGE && typeof CFG.STORAGE === 'object' && (CFG.STORAGE.mechs || CFG.STORAGE.mechState)) ||
  'supermechs.mechs.v1';

const state = {
  sandbox: false,
  selected: 0,
  mechs: Array.from({ length: RULES.MECH_COUNT }, (_, i) => createEmptyBuild(`Mech ${i + 1}`)),
  shop: freshShop(),
};

let memoryStore = null; // used if localStorage is unavailable

function storageGet() {
  try {
    if (typeof localStorage !== 'undefined') return localStorage.getItem(STORE_KEY);
  } catch (e) {
    /* private mode or blocked storage */
  }
  return memoryStore;
}

function storageSet(text) {
  try {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(STORE_KEY, text);
      return;
    }
  } catch (e) {
    /* fall through to memory */
  }
  memoryStore = text;
}

function storageRemove() {
  try {
    if (typeof localStorage !== 'undefined') localStorage.removeItem(STORE_KEY);
  } catch (e) {
    /* ignore */
  }
  memoryStore = null;
}

export function saveState() {
  const payload = {
    version: STORE_VERSION,
    sandbox: state.sandbox,
    selected: state.selected,
    shop: state.shop,
    mechs: state.mechs.map((m) => ({ name: m.name, slots: m.slots })),
  };
  storageSet(JSON.stringify(payload));
}

function loadState() {
  let data = null;
  try {
    const text = storageGet();
    data = text ? JSON.parse(text) : null;
  } catch (e) {
    data = null;
  }
  if (!data || data.version !== STORE_VERSION) return;

  state.sandbox = !!data.sandbox;
  state.selected = clampInt(data.selected, 0, RULES.MECH_COUNT - 1);
  state.shop = normalizeShop(data.shop);
  if (Array.isArray(data.mechs)) {
    for (let i = 0; i < RULES.MECH_COUNT; i++) {
      const saved = data.mechs[i];
      const build = createEmptyBuild(saved && typeof saved.name === 'string' ? saved.name : `Mech ${i + 1}`);
      if (saved && saved.slots && typeof saved.slots === 'object') {
        for (const slotId of SLOT_IDS) {
          const ref = sanitizeRef(saved.slots[slotId]);
          if (ref && REG.byId.get(ref.id).type === slotType(slotId)) build.slots[slotId] = ref;
        }
      }
      state.mechs[i] = build;
    }
  }
}

function emit(reason, mechIndex) {
  if (typeof window === 'undefined' || typeof CustomEvent === 'undefined') return;
  window.dispatchEvent(new CustomEvent('mech:change', { detail: { reason, mech: mechIndex } }));
}

function checkIndex(index) {
  return Number.isInteger(index) && index >= 0 && index < state.mechs.length;
}

export function getMechCount() {
  return state.mechs.length;
}

/** Build of the mech (0-based index). The returned object is live: change it only through equip/unequip. */
export function getMech(index) {
  return checkIndex(index) ? state.mechs[index] : null;
}

export function getSelectedMech() {
  return state.selected;
}

export function setSelectedMech(index) {
  if (!checkIndex(index)) return false;
  state.selected = index;
  saveState();
  emit('select', index);
  return true;
}

export function renameMech(index, name) {
  if (!checkIndex(index)) return false;
  state.mechs[index].name = String(name).slice(0, 24);
  saveState();
  emit('rename', index);
  return true;
}

/**
 * Puts an item into a slot (replacing what is there).
 * Returns { ok, reason?, message?, replaced? }.
 */
export function equip(index, slotId, ref) {
  if (!checkIndex(index)) return fail('BAD_MECH', 'Нет такого меха');
  const clean = sanitizeRef(ref);
  const check = canEquip(state.mechs[index], slotId, clean || ref);
  if (!check.ok) return check;
  const replaced = state.mechs[index].slots[slotId] || null;
  state.mechs[index].slots[slotId] = clean;
  saveState();
  emit('equip', index);
  return { ok: true, replaced };
}

/** Equips into the first free slot of the item's type. Returns the same result plus { slot }. */
export function equipAuto(index, ref) {
  if (!checkIndex(index)) return fail('BAD_MECH', 'Нет такого меха');
  const raw = ref && toRaw(ref.id);
  if (!raw) return fail('UNKNOWN_ITEM', 'Неизвестный предмет');
  const slot = findFreeSlot(state.mechs[index], raw.type);
  if (!slot) return fail('NO_FREE_SLOT', 'Нет свободного слота');
  const result = equip(index, slot, ref);
  return result.ok ? { ...result, slot } : result;
}

/** Changes tier and/or level of an equipped item. Returns { ok, reason?, message? }. */
export function updateEquipped(index, slotId, changes) {
  if (!checkIndex(index)) return fail('BAD_MECH', 'Нет такого меха');
  const current = state.mechs[index].slots[slotId];
  if (!current) return fail('EMPTY_SLOT', 'Слот пуст');
  const tier = changes && changes.tier !== undefined ? changes.tier : current.tier;
  const level = changes && changes.level !== undefined ? changes.level : current.level;
  return equip(index, slotId, { id: current.id, tier, level });
}

export function unequip(index, slotId) {
  if (!checkIndex(index) || !slotType(slotId)) return false;
  if (!state.mechs[index].slots[slotId]) return false;
  delete state.mechs[index].slots[slotId];
  saveState();
  emit('unequip', index);
  return true;
}

export function clearMech(index) {
  if (!checkIndex(index)) return false;
  state.mechs[index].slots = {};
  saveState();
  emit('clear', index);
  return true;
}

/** Stats / validation / battle snapshot of a stored mech (0-based index). */
export function getMechStats(index, opts) {
  return checkIndex(index) ? computeMechStats(state.mechs[index], opts) : null;
}

export function validateMech(index, opts) {
  return checkIndex(index) ? validateBuild(state.mechs[index], opts) : null;
}

export function getBattleMechByIndex(index, opts) {
  return checkIndex(index) ? getBattleMech(state.mechs[index], opts) : null;
}

// --- Arena Shop levels -------------------------------------------------------

export function getShop() {
  return { ...state.shop };
}

export function setShopLevel(category, level) {
  if (!SHOP_CATEGORIES.includes(category)) return false;
  state.shop[category] = clampInt(level, 0, shopMaxLevel(category));
  saveState();
  emit('shop');
  return true;
}

export function maxShop() {
  for (const c of SHOP_CATEGORIES) state.shop[c] = shopMaxLevel(c);
  saveState();
  emit('shop');
}

export function resetShop() {
  state.shop = freshShop();
  saveState();
  emit('shop');
}

// --- Sandbox flag ------------------------------------------------------------

export function isSandbox() {
  return state.sandbox;
}

export function setSandbox(enabled) {
  state.sandbox = !!enabled;
  saveState();
  emit('sandbox');
}

// --- Reset -------------------------------------------------------------------

/** Wipes mechs, Arena Shop and sandbox flag (also from localStorage). */
export function resetAll() {
  state.sandbox = false;
  state.selected = 0;
  state.shop = freshShop();
  state.mechs = Array.from({ length: RULES.MECH_COUNT }, (_, i) => createEmptyBuild(`Mech ${i + 1}`));
  storageRemove();
  emit('reset');
}
