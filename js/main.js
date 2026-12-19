// js/main.js — точка входа Super Mechs Web.
// Вызывается из index.html: main.init() после первого касания (звук уже разблокирован).
//
// Что делает:
//   - грузит данные (Mech.initMech) и сохранённое состояние;
//   - меню: кнопка музыки, монеты, музыка по экранам;
//   - «Быстрый бой»: выбор арены, сложности бота (1..5), меха игрока -> startBattle();
//   - Arena Shop: уровни улучшений (цены в исходниках не подтверждены -> уровни бесплатные);
//   - если ангара нет или мех пустой, собирает стартовый мех автоматически (мех в сохранении не меняется);
//   - если рядом лежат hangar.js / campaign.js, подключает их (init / onShow).
//
// Экспорт для hangar.js / campaign.js: init, startQuickBattle, makeBotBuild, toBattleMech, getSelection.

import * as CFG from './config.js';
import * as Audio from './audio.js';
import * as Mech from './mech.js';
import { AI_LEVELS } from './ai.js';
import { startBattle } from './battle.js';

const $ = (id) => document.getElementById(id);
const toast = (t) => { if (typeof window !== 'undefined' && window.toast) window.toast(t); };

// ---------------------------------------------------------------------------
// сохранение выбора (отдельный ключ, чтобы не пересекаться с audio.js и mech.js)
// ---------------------------------------------------------------------------
const MAIN_KEY = 'smw_main_v1';
const sel = { arena: 1, ai: 3, mech: 0, coins: (CFG.START && CFG.START.arenaCoins) || 0 };

function loadSel() {
  try {
    const raw = localStorage.getItem(MAIN_KEY);
    if (!raw) return;
    const d = JSON.parse(raw);
    if (Number.isInteger(d.arena)) sel.arena = d.arena;
    if (Number.isInteger(d.ai)) sel.ai = Math.max(1, Math.min(5, d.ai));
    if (Number.isInteger(d.mech)) sel.mech = Math.max(0, Math.min(Mech.getMechCount() - 1, d.mech));
    if (Number.isFinite(d.coins)) sel.coins = d.coins;
  } catch (e) { /* нет хранилища или битые данные */ }
}

function saveSel() {
  try { localStorage.setItem(MAIN_KEY, JSON.stringify(sel)); } catch (e) { /* ignore */ }
}

export function getSelection() { return { ...sel }; }

/** Начисляет Arena Coins (используется campaign.js). Возвращает новый баланс. */
export function addCoins(n) {
  const add = Math.floor(Number(n));
  if (!Number.isFinite(add) || add === 0) return sel.coins;
  sel.coins = Math.max(0, sel.coins + add);
  saveSel();
  updateCoins();
  return sel.coins;
}

// ---------------------------------------------------------------------------
// генератор мехов бота (и стартового меха игрока)
// ---------------------------------------------------------------------------
const WANT_TIER = ['common', 'rare', 'epic', 'legendary', 'mythical'];
const TIER_RANK = { common: 0, rare: 1, epic: 2, legendary: 3, mythical: 4, divine: 5 };

function shuffle(a) {
  const r = a.slice();
  for (let i = r.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [r[i], r[j]] = [r[j], r[i]];
  }
  return r;
}

function pickRef(item, level) {
  const tiers = Mech.itemTiers(item);
  if (!tiers.length) return null;
  const want = WANT_TIER[Math.max(0, Math.min(4, level - 1))];
  let tier;
  if (tiers.includes(want)) tier = want;
  else {
    const last = tiers[tiers.length - 1];
    tier = TIER_RANK[want] > TIER_RANK[last] ? last : tiers[0];
  }
  const maxLv = Mech.itemMaxLevel(item, tier);
  const frac = Math.min(1, 0.3 + 0.14 * level);
  return Mech.makeItemRef(item.id, tier, Math.floor(maxLv * frac));
}

/** Пробует поставить случайный подходящий предмет в слот так, чтобы не было перегруза. */
function tryFill(build, slotId, level, shop) {
  const cands = shuffle(Mech.getItemsForSlot(slotId)).slice(0, 16);
  for (const item of cands) {
    const ref = pickRef(item, level);
    if (!ref) continue;
    if (!Mech.canEquip(build, slotId, ref).ok) continue;
    build.slots[slotId] = ref;
    const st = Mech.computeMechStats(build, { shop });
    if (!st.overweight && st.overloadKg <= 0 && st.hp >= 1) return true;
    delete build.slots[slotId];
  }
  return false;
}

/** Улучшения Arena Shop у бота растут с уровнем сложности. */
function botShop(level) {
  const shop = {};
  for (const c of Mech.SHOP_CATEGORIES) {
    shop[c] = Math.floor((Mech.shopMaxLevel(c) * (level - 1)) / 8);
  }
  return shop;
}

/**
 * Собирает случайный мех под уровень 1..5.
 * Возвращает { build, shop } или null, если не удалось.
 */
export function makeBotBuild(level = 3, name = 'Бот', shop = botShop(level)) {
  const lv = Math.max(1, Math.min(5, Math.round(level) || 1));
  const plan = ['top1'];
  if (lv >= 3) plan.push('top2');
  for (let i = 1; i <= Math.min(4, lv); i++) plan.push('side' + i);
  if (lv >= 2 && Math.random() < 0.7) plan.push('drone');
  for (let i = 1; i <= Math.min(6, lv + 1); i++) plan.push('module' + i);
  if (lv >= 4) {
    if (Math.random() < 0.4) plan.push('hook');
    if (Math.random() < 0.4) plan.push('charge');
    if (Math.random() < 0.3) plan.push('teleporter');
  }

  for (let attempt = 0; attempt < 8; attempt++) {
    const build = Mech.createEmptyBuild(name);
    if (!tryFill(build, 'torso', lv, shop)) continue;
    if (!tryFill(build, 'legs', lv, shop)) continue;
    for (const slot of plan) tryFill(build, slot, lv, shop);
    if (Mech.getBattleMech(build, { shop })) return { build, shop };
  }
  return null;
}

export function toBattleMech(build, shop) {
  return Mech.getBattleMech(build, shop ? { shop } : {});
}

// ---------------------------------------------------------------------------
// мех игрока
// ---------------------------------------------------------------------------
function resolvePlayerMech(index) {
  const v = Mech.validateMech(index);
  if (v && v.ok) {
    const mech = Mech.getBattleMechByIndex(index);
    if (mech) return { mech, name: (Mech.getMech(index) || {}).name || `Мех ${index + 1}`, starter: false };
  }
  const onlyEmpty = v && v.errors.length > 0 && v.errors.every((e) => e.code === 'NO_TORSO' || e.code === 'NO_LEGS');
  if (onlyEmpty) {
    const made = makeBotBuild(3, 'Стартовый мех', Mech.getShop());
    if (made) {
      const mech = toBattleMech(made.build, made.shop);
      if (mech) return { mech, name: 'Стартовый мех', starter: true };
    }
    toast('Не удалось собрать стартовый мех');
    return null;
  }
  toast((v && v.errors[0] && v.errors[0].message) || 'Мех не готов к бою');
  return null;
}

// ---------------------------------------------------------------------------
// быстрый бой
// ---------------------------------------------------------------------------
let starting = false;

export async function startQuickBattle(opts = {}) {
  if (starting) return;
  starting = true;
  try {
    const arenaId = opts.arena != null ? opts.arena : sel.arena;
    const level = opts.ai != null ? opts.ai : sel.ai;
    const mechIndex = opts.mech != null ? opts.mech : sel.mech;

    const player = resolvePlayerMech(mechIndex);
    if (!player) return;
    const enemyName = 'Бот: ' + ((AI_LEVELS[level - 1] || {}).name || 'ур. ' + level);
    const enemy = makeBotBuild(level, enemyName);
    if (!enemy) { toast('Не удалось собрать мех бота'); return; }
    const enemyMech = toBattleMech(enemy.build, enemy.shop);
    if (!enemyMech) { toast('Мех бота получился некорректным, попробуй ещё раз'); return; }

    if (player.starter) toast('Ангара пока нет: собран стартовый мех');

    await startBattle({
      mechA: player.mech,
      mechB: enemyMech,
      arenaId,
      aiLevel: level,
      names: [player.name, enemyName],
      playerSide: 0,
      startIndex: Math.floor(Math.random() * ((CFG.ARENA.START_POSITIONS || [[4, 5]]).length)),
    });
  } catch (err) {
    console.error('startQuickBattle:', err);
    toast('Ошибка запуска боя: открой консоль браузера');
  } finally {
    starting = false;
  }
}

// ---------------------------------------------------------------------------
// экран выбора арены
// ---------------------------------------------------------------------------
function renderArenaSelect() {
  const list = $('arena-list');
  if (list) {
    list.innerHTML = '';
    for (const a of CFG.ARENAS) {
      const card = document.createElement('div');
      card.className = 'card' + (a.id === sel.arena ? ' selected' : '');
      card.dataset.arena = String(a.id);
      const img = document.createElement('img');
      img.alt = '';
      img.loading = 'lazy';
      img.src = CFG.urlBackground(a.background);
      img.onerror = () => { img.style.visibility = 'hidden'; };
      const title = document.createElement('div');
      title.className = 'card-title';
      title.textContent = a.name;
      card.append(img, title);
      list.appendChild(card);
    }
  }

  const lv = $('ai-level-list');
  if (lv) {
    lv.innerHTML = '';
    for (const l of AI_LEVELS) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'chip' + (l.id === sel.ai ? ' active' : '');
      b.dataset.level = String(l.id);
      b.textContent = `${l.id}. ${l.name}`;
      lv.appendChild(b);
    }
  }
  renderMechTabs();
}

function renderMechTabs() {
  const tabs = $('arena-mech-tabs');
  if (!tabs) return;
  const count = Mech.getMechCount();
  tabs.innerHTML = '';
  for (let i = 0; i < count; i++) {
    const build = Mech.getMech(i) || {};
    const v = Mech.validateMech(i);
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'tab' + (i === sel.mech ? ' active' : '');
    b.dataset.mech = String(i);
    b.textContent = (build.name || `Мех ${i + 1}`) + (v && v.ok ? '' : ' (пусто)');
    tabs.appendChild(b);
  }
}

function bindArenaSelect() {
  const list = $('arena-list');
  if (list) {
    list.addEventListener('click', (e) => {
      const card = e.target.closest('.card');
      if (!card) return;
      sel.arena = Number(card.dataset.arena) || 1;
      list.querySelectorAll('.card').forEach((c) => c.classList.toggle('selected', c === card));
      saveSel();
    });
  }
  const lv = $('ai-level-list');
  if (lv) {
    lv.addEventListener('click', (e) => {
      const chip = e.target.closest('.chip');
      if (!chip) return;
      sel.ai = Number(chip.dataset.level) || 1;
      lv.querySelectorAll('.chip').forEach((c) => c.classList.toggle('active', c === chip));
      saveSel();
    });
  }
  const tabs = $('arena-mech-tabs');
  if (tabs) {
    tabs.addEventListener('click', (e) => {
      const tab = e.target.closest('.tab');
      if (!tab) return;
      sel.mech = Number(tab.dataset.mech) || 0;
      tabs.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t === tab));
      try { Mech.setSelectedMech(sel.mech); } catch (err) { /* ignore */ }
      saveSel();
    });
  }
  const go = $('btn-start-battle');
  if (go) go.addEventListener('click', () => { startQuickBattle(); });
}

// ---------------------------------------------------------------------------
// Arena Shop
// ---------------------------------------------------------------------------
const SHOP_NAMES = {
  energy_capacity: 'Ёмкость энергии',
  energy_regeneration: 'Регенерация энергии',
  energy_damage: 'Урон по энергии',
  heat_capacity: 'Ёмкость тепла',
  heat_cooling: 'Охлаждение',
  heat_damage: 'Тепловой урон',
  physical_damage: 'Физический урон',
  explosive_damage: 'Взрывной урон',
  electric_damage: 'Электрический урон',
  physical_resistance: 'Физ. сопротивление',
  explosive_resistance: 'Взрыв. сопротивление',
  electric_resistance: 'Электр. сопротивление',
  total_hp: 'Общее HP',
  backfire_reduction: 'Снижение отдачи',
};

function updateCoins() {
  const t = 'Arena Coins: ' + sel.coins;
  const m = $('menu-coins'); if (m) m.textContent = t;
  const s = $('shop-coins'); if (s) s.textContent = String(sel.coins);
}

function renderShop() {
  const list = $('shop-list');
  if (!list) return;
  const shop = Mech.getShop();
  list.innerHTML = '';

  const head = document.createElement('div');
  head.className = 'card';
  head.style.gridColumn = '1 / -1';
  head.innerHTML = '<div class="card-title">Улучшения арены</div>' +
    '<div class="card-sub">Цены в исходниках не подтверждены, поэтому уровни выставляются бесплатно. Улучшения действуют на твои мехи в бою.</div>';
  const row = document.createElement('div');
  row.className = 'card-row';
  const bMax = document.createElement('button'); bMax.type = 'button'; bMax.className = 'btn btn-small'; bMax.textContent = 'Всё на максимум';
  const bReset = document.createElement('button'); bReset.type = 'button'; bReset.className = 'btn btn-small'; bReset.textContent = 'Сбросить';
  bMax.onclick = () => { Mech.maxShop(); renderShop(); };
  bReset.onclick = () => { Mech.resetShop(); renderShop(); };
  row.append(bMax, bReset);
  head.appendChild(row);
  list.appendChild(head);

  for (const cat of Mech.SHOP_CATEGORIES) {
    const max = Mech.shopMaxLevel(cat);
    const lvl = Math.max(0, Math.min(max, Number(shop[cat]) || 0));
    const card = document.createElement('div');
    card.className = 'card';
    card.style.cursor = 'default';

    const title = document.createElement('div');
    title.className = 'card-title';
    title.textContent = SHOP_NAMES[cat] || cat;

    const bonus = Mech.shopBonus(cat, lvl);
    const sub = document.createElement('div');
    sub.className = 'card-sub';
    sub.textContent = `Уровень ${lvl}/${max}` + (typeof bonus === 'number' && lvl > 0 ? ` (+${bonus})` : '');

    const pips = document.createElement('div');
    pips.className = 'shop-level';
    for (let i = 0; i < max; i++) {
      const p = document.createElement('span');
      p.className = 'shop-pip' + (i < lvl ? ' on' : '');
      pips.appendChild(p);
    }

    const ctl = document.createElement('div');
    ctl.className = 'card-row';
    const minus = document.createElement('button'); minus.type = 'button'; minus.className = 'btn btn-small'; minus.textContent = '−';
    const plus = document.createElement('button'); plus.type = 'button'; plus.className = 'btn btn-small'; plus.textContent = '+';
    minus.disabled = lvl <= 0; plus.disabled = lvl >= max;
    minus.onclick = () => { Mech.setShopLevel(cat, lvl - 1); renderShop(); };
    plus.onclick = () => { Mech.setShopLevel(cat, lvl + 1); renderShop(); };
    ctl.append(minus, plus);

    card.append(title, sub, pips, ctl);
    list.appendChild(card);
  }
}

// ---------------------------------------------------------------------------
// музыка и меню
// ---------------------------------------------------------------------------
function updateMusicButton() {
  const b = $('btn-music');
  if (!b) return;
  let on = true;
  try { on = Audio.isMusicEnabled(); } catch (e) { /* ignore */ }
  b.textContent = 'Музыка: ' + (on ? 'вкл' : 'выкл');
}

function bindMenu() {
  const b = $('btn-music');
  if (b) {
    b.addEventListener('click', () => {
      try { Audio.toggleMusic(); } catch (e) { console.warn('toggleMusic:', e); }
      updateMusicButton();
      try { if (window.getScreen && window.getScreen() === 'menu') Audio.playMusic('menu'); } catch (e) { /* ignore */ }
    });
  }
}

function music(ctx) { try { Audio.playMusic(ctx); } catch (e) { /* ignore */ } }

// ---------------------------------------------------------------------------
// необязательные модули: ангар и кампания
// ---------------------------------------------------------------------------
const optional = { hangar: null, campaign: null };

async function tryImport(path) {
  try { return await import(path); }
  catch (err) { console.info('main.js: нет модуля', path); return null; }
}

async function loadOptional() {
  optional.hangar = await tryImport('./hangar.js');
  optional.campaign = await tryImport('./campaign.js');
  for (const key of ['hangar', 'campaign']) {
    const m = optional[key];
    if (m && typeof m.init === 'function') {
      try { await m.init(); } catch (e) { console.error(key + '.init:', e); }
    }
  }
}

function onScreen(name) {
  if (name === 'menu') { music('menu'); updateMusicButton(); updateCoins(); return; }
  if (name === 'arena-select') {
    try {
      const m = Number(Mech.getSelectedMech());
      if (Number.isInteger(m) && m >= 0 && m < Mech.getMechCount()) { sel.mech = m; saveSel(); }
    } catch (e) { /* ignore */ }
    renderMechTabs();
    return;
  }
  if (name === 'shop') { updateCoins(); renderShop(); return; }
  if (name === 'hangar' || name === 'campaign') {
    const m = optional[name];
    if (!m) {
      toast(name === 'hangar' ? 'Ангар пока не добавлен' : 'Кампания пока не добавлена');
      if (window.showScreen) window.showScreen('menu');
      return;
    }
    if (name === 'hangar') music('hangar');
    if (typeof m.onShow === 'function') {
      try { m.onShow(); } catch (e) { console.error(name + '.onShow:', e); }
    }
  }
}

// ---------------------------------------------------------------------------
// запуск
// ---------------------------------------------------------------------------
let initPromise = null;

export function init() {
  if (!initPromise) initPromise = doInit();
  return initPromise;
}

async function doInit() {
  try {
    if (!Mech.isReady()) await Mech.initMech();
  } catch (err) {
    console.error('main.init: Mech.initMech:', err);
    toast('Не загрузился data/items.json: открой консоль браузера');
    return;
  }
  loadSel();
  try { Mech.setSelectedMech(sel.mech); } catch (err) { /* ignore */ }
  renderArenaSelect();
  bindArenaSelect();
  bindMenu();
  updateMusicButton();
  updateCoins();
  window.addEventListener('screenchange', (e) => onScreen(e && e.detail && e.detail.screen));
  await loadOptional();
  music('menu');
}
