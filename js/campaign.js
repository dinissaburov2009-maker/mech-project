// js/campaign.js — Кампания: миссии и боссы, Normal / Hard / Insane (файл 12 из 13).
// Подключается из main.js автоматически: init() один раз, onShow() при каждом входе на экран.
//
// Важно: в исходниках (AS3 / справочниках) НЕТ данных миссий — они приходили с сервера.
// Поэтому кампания здесь собрана оффлайн: 9 миссий (по одной на арену 1..9), каждая 3-я — босс.
// Противники строятся через main.makeBotBuild + main.toBattleMech, бой — через battle.startBattle.
//
// Что умеет:
//   - выбор сложности (#difficulty), последовательное открытие миссий, звёзды за остаток HP;
//   - выбор меха игрока (вкладки #campaign-mech-tabs; по умолчанию мех, выбранный в main.js);
//   - прогресс и награды хранятся в localStorage (ключ smw_campaign_v1);
//   - монеты начисляются через main.addCoins(n), если такой экспорт есть (иначе копятся в кампании);
//   - Hard открывается после прохождения всех миссий Normal, Insane — после Hard;
//   - кнопка «Сбросить прогресс».

import * as CFG from './config.js';
import * as Mech from './mech.js';
import { AI_LEVELS } from './ai.js';
import { startBattle } from './battle.js';

const $ = (id) => document.getElementById(id);
const toast = (t) => { if (window.toast) window.toast(t); };

// ---------------------------------------------------------------------------
// описание миссий
// ---------------------------------------------------------------------------
const DIFFS = ['normal', 'hard', 'insane'];
const DIFF_NAMES = { normal: 'Normal', hard: 'Hard', insane: 'Insane' };

// Базовый уровень ИИ (1..5) для 9 миссий на сложности Normal.
const BASE_LEVELS = [1, 1, 2, 2, 3, 3, 4, 4, 5];
// Доля максимума Arena Shop у бота, добавляемая сложностью.
const DIFF_SHOP_BONUS = { normal: 0, hard: 0.15, insane: 0.3 };
const DIFF_LEVEL_BONUS = { normal: 0, hard: 1, insane: 2 };
const DIFF_REWARD_MULT = { normal: 1, hard: 1.5, insane: 2 };

const MISSIONS = [
  { n: 1, arena: 1, name: 'Первый контакт', boss: false },
  { n: 2, arena: 2, name: 'Патруль пустоши', boss: false },
  { n: 3, arena: 3, name: 'Босс: Ржавый Страж', boss: true },
  { n: 4, arena: 4, name: 'Конвой', boss: false },
  { n: 5, arena: 5, name: 'Засада в каньоне', boss: false },
  { n: 6, arena: 6, name: 'Босс: Железный Волк', boss: true },
  { n: 7, arena: 7, name: 'Штурм базы', boss: false },
  { n: 8, arena: 8, name: 'Последний рубеж', boss: false },
  { n: 9, arena: 9, name: 'Босс: Титан', boss: true },
];

function missionConfig(m, diff) {
  const base = BASE_LEVELS[m.n - 1] + (DIFF_LEVEL_BONUS[diff] || 0) + (m.boss ? 1 : 0);
  const level = Math.max(1, Math.min(5, base));
  const shopFrac = Math.max(0, Math.min(1,
    (level - 1) / 8 + (DIFF_SHOP_BONUS[diff] || 0) + (m.boss ? 0.1 : 0)));
  const reward = Math.round((50 + 25 * (m.n - 1)) * (m.boss ? 2 : 1) * (DIFF_REWARD_MULT[diff] || 1));
  return { level, shopFrac, reward };
}

function botShopFrac(frac) {
  const shop = {};
  for (const c of Mech.SHOP_CATEGORIES) shop[c] = Math.floor(Mech.shopMaxLevel(c) * frac);
  return shop;
}

// ---------------------------------------------------------------------------
// сохранение
// ---------------------------------------------------------------------------
const SAVE_KEY = 'smw_campaign_v1';

function freshSave() {
  return { diff: 'normal', done: { normal: {}, hard: {}, insane: {} }, coins: 0 };
}

function loadSave() {
  const s = freshSave();
  try {
    const raw = localStorage.getItem(SAVE_KEY);
    if (!raw) return s;
    const d = JSON.parse(raw);
    if (DIFFS.includes(d.diff)) s.diff = d.diff;
    if (Number.isFinite(d.coins)) s.coins = d.coins;
    for (const k of DIFFS) {
      const src = d.done && d.done[k];
      if (!src || typeof src !== 'object') continue;
      for (const [n, v] of Object.entries(src)) {
        const num = Number(n);
        if (num >= 1 && num <= MISSIONS.length && v && Number.isFinite(v.stars)) {
          s.done[k][num] = { stars: Math.max(1, Math.min(3, v.stars | 0)), wins: Math.max(1, v.wins | 0 || 1) };
        }
      }
    }
  } catch (e) { /* нет хранилища или битые данные */ }
  return s;
}

const C = {
  inited: false,
  save: freshSave(),
  mech: 0,
  starting: false,
};

function persist() {
  try { localStorage.setItem(SAVE_KEY, JSON.stringify(C.save)); } catch (e) { /* ignore */ }
}

function isDiffUnlocked(diff) {
  if (diff === 'normal') return true;
  const prev = DIFFS[DIFFS.indexOf(diff) - 1];
  return MISSIONS.every((m) => C.save.done[prev][m.n]);
}

function isMissionUnlocked(diff, n) {
  return n === 1 || !!C.save.done[diff][n - 1];
}

// ---------------------------------------------------------------------------
// звук и мех игрока
// ---------------------------------------------------------------------------
async function click() {
  try { const A = await import('./audio.js'); A.playSfx('click'); } catch (e) { /* ignore */ }
}

async function getMain() {
  try { return await import('./main.js'); } catch (e) { return null; }
}

function mainSelectedMech(main) {
  try {
    const s = main && main.getSelection && main.getSelection();
    if (s && Number.isInteger(s.mech)) return s.mech;
  } catch (e) { /* ignore */ }
  try { return Number(Mech.getSelectedMech()) || 0; } catch (e) { return 0; }
}

function resolvePlayerMech(main, index) {
  const v = Mech.validateMech(index);
  if (v && v.ok) {
    const mech = Mech.getBattleMechByIndex(index);
    if (mech) return { mech, name: (Mech.getMech(index) || {}).name || `Мех ${index + 1}`, starter: false };
  }
  const onlyEmpty = v && v.errors.length > 0 && v.errors.every((e) => e.code === 'NO_TORSO' || e.code === 'NO_LEGS');
  if (onlyEmpty && main && main.makeBotBuild) {
    const made = main.makeBotBuild(3, 'Стартовый мех', Mech.getShop());
    if (made) {
      const mech = main.toBattleMech(made.build, made.shop);
      if (mech) return { mech, name: 'Стартовый мех', starter: true };
    }
    toast('Не удалось собрать стартовый мех');
    return null;
  }
  toast((v && v.errors[0] && v.errors[0].message) || 'Мех не готов к бою');
  return null;
}

// ---------------------------------------------------------------------------
// запуск миссии
// ---------------------------------------------------------------------------
function starsFor(result) {
  const frac = result.playerHpMax > 0 ? result.playerHp / result.playerHpMax : 0;
  if (frac >= 0.66) return 3;
  if (frac >= 0.33) return 2;
  return 1;
}

async function addCoins(main, amount) {
  if (amount <= 0) return false;
  if (main && typeof main.addCoins === 'function') {
    try { main.addCoins(amount); return true; } catch (e) { /* упадём в локальный счётчик */ }
  }
  C.save.coins += amount;
  return false;
}

async function startMission(n) {
  if (C.starting) return;
  const diff = C.save.diff;
  const m = MISSIONS[n - 1];
  if (!m) return;
  if (!isMissionUnlocked(diff, n)) { toast('Сначала пройди предыдущую миссию'); return; }

  C.starting = true;
  try {
    const main = await getMain();
    if (!main || !main.makeBotBuild || !main.toBattleMech) { toast('main.js не готов'); return; }
    const player = resolvePlayerMech(main, C.mech);
    if (!player) return;

    const mc = missionConfig(m, diff);
    const shop = botShopFrac(mc.shopFrac);
    const enemyName = m.name;
    let enemy = null;
    let enemyMech = null;
    for (let i = 0; i < 4 && !enemyMech; i++) {
      enemy = main.makeBotBuild(mc.level, enemyName, shop);
      enemyMech = enemy ? main.toBattleMech(enemy.build, enemy.shop) : null;
    }
    if (!enemyMech) { toast('Не удалось собрать мех противника, попробуй ещё раз'); return; }
    if (player.starter) toast('Мех пуст: собран стартовый мех');

    const positions = (CFG.ARENA && CFG.ARENA.START_POSITIONS) || [[4, 5]];
    await startBattle({
      mechA: player.mech,
      mechB: enemyMech,
      arenaId: m.arena,
      aiLevel: mc.level,
      names: [player.name, enemyName],
      playerSide: 0,
      startIndex: Math.floor(Math.random() * positions.length),
      onEnd: (result) => onMissionEnd(main, m, diff, mc, result),
    });
  } catch (err) {
    console.error('campaign.startMission:', err);
    toast('Ошибка запуска миссии: открой консоль браузера');
  } finally {
    C.starting = false;
  }
}

async function onMissionEnd(main, m, diff, mc, result) {
  if (!result || !result.win) {
    return '<p>Миссия не пройдена. Попробуй ещё раз или собери мех сильнее в Ангаре.</p>';
  }
  const stars = starsFor(result);
  const rec = C.save.done[diff][m.n];
  const first = !rec;
  const prevStars = rec ? rec.stars : 0;
  C.save.done[diff][m.n] = { stars: Math.max(prevStars, stars), wins: (rec ? rec.wins : 0) + 1 };

  const reward = Math.round(mc.reward * (first ? 1 : 0.25) * (1 + (stars - 1) * 0.1));
  const viaMain = await addCoins(main, reward);
  persist();
  try { const A = await import('./audio.js'); if (first) A.playSfx('levelUp'); } catch (e) { /* ignore */ }

  let html = `<p>${'★'.repeat(stars)}${'☆'.repeat(3 - stars)}</p>`;
  html += `<p>Награда: +${reward} Arena Coins${first ? '' : ' (повторное прохождение)'}</p>`;
  if (!viaMain) html += '<p>Монеты записаны в кампании (в main.js нет addCoins).</p>';
  if (first && m.n < MISSIONS.length) html += `<p>Открыта миссия ${m.n + 1}.</p>`;
  if (first && MISSIONS.every((x) => C.save.done[diff][x.n])) {
    const next = DIFFS[DIFFS.indexOf(diff) + 1];
    html += next ? `<p>Кампания пройдена! Открыта сложность ${DIFF_NAMES[next]}.</p>` : '<p>Кампания полностью пройдена!</p>';
  }
  return html;
}

// ---------------------------------------------------------------------------
// отрисовка
// ---------------------------------------------------------------------------
function injectStyle() {
  if (document.getElementById('campaign-style')) return;
  const st = document.createElement('style');
  st.id = 'campaign-style';
  st.textContent = `
    .campaign-tools { display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin:8px 0; }
    .campaign-tools .coins { margin-left:auto; }
    .campaign-stars { color: var(--accent); letter-spacing: 2px; }
    .campaign-card img { width:100%; height:80px; object-fit:contain; }
    .campaign-card .card-sub.boss { color: var(--danger); font-weight:700; }
  `;
  document.head.appendChild(st);
}

function renderTools() {
  const list = $('campaign-list');
  if (!list || !list.parentNode) return;
  let box = $('campaign-tools');
  if (!box) {
    box = document.createElement('div');
    box.id = 'campaign-tools';
    box.className = 'campaign-tools';
    list.parentNode.insertBefore(box, list);

    const tabs = document.createElement('div');
    tabs.id = 'campaign-mech-tabs';
    tabs.className = 'tabs';
    tabs.addEventListener('click', (e) => {
      const tab = e.target.closest('.tab');
      if (!tab) return;
      C.mech = Number(tab.dataset.mech) || 0;
      renderTools();
    });

    const reset = document.createElement('button');
    reset.type = 'button';
    reset.className = 'btn btn-small';
    reset.textContent = 'Сбросить прогресс';
    reset.onclick = () => {
      if (!window.confirm('Сбросить весь прогресс кампании?')) return;
      C.save = freshSave();
      persist();
      renderAll();
    };

    const coins = document.createElement('span');
    coins.id = 'campaign-coins';
    coins.className = 'coins';

    box.append(tabs, reset, coins);
  }
  const tabs = $('campaign-mech-tabs');
  tabs.innerHTML = '';
  for (let i = 0; i < Mech.getMechCount(); i++) {
    const b = Mech.getMech(i) || {};
    const t = document.createElement('button');
    t.type = 'button';
    t.className = 'tab' + (i === C.mech ? ' active' : '');
    t.dataset.mech = String(i);
    t.textContent = b.name || `Мех ${i + 1}`;
    tabs.appendChild(t);
  }
  const coins = $('campaign-coins');
  if (coins) coins.textContent = C.save.coins > 0 ? `В кампании: ${C.save.coins}` : '';
}

function renderDifficulty() {
  const sel = $('difficulty');
  if (!sel) return;
  for (const opt of Array.from(sel.options)) {
    const ok = isDiffUnlocked(opt.value);
    opt.disabled = !ok;
    opt.textContent = DIFF_NAMES[opt.value] + (ok ? '' : ' 🔒');
  }
  sel.value = C.save.diff;
}

function renderList() {
  const box = $('campaign-list');
  if (!box) return;
  box.innerHTML = '';
  const diff = C.save.diff;
  for (const m of MISSIONS) {
    const mc = missionConfig(m, diff);
    const unlocked = isMissionUnlocked(diff, m.n);
    const rec = C.save.done[diff][m.n];

    const card = document.createElement('div');
    card.className = 'card campaign-card' + (unlocked ? '' : ' locked') + (rec ? ' selected' : '');
    card.dataset.mission = String(m.n);

    const img = document.createElement('img');
    img.alt = '';
    img.src = `sorted/items/other/missionAvatar_${m.boss ? 'tank' : 'jeep'}.png`;
    img.onerror = () => { img.style.display = 'none'; };

    const title = document.createElement('div');
    title.className = 'card-title';
    title.textContent = `${m.n}. ${m.name}`;

    const sub = document.createElement('div');
    sub.className = 'card-sub' + (m.boss ? ' boss' : '');
    const aiName = (AI_LEVELS[mc.level - 1] || {}).name || `ур. ${mc.level}`;
    sub.textContent = `${m.boss ? 'БОСС · ' : ''}Арена ${m.arena} · ИИ: ${aiName}`;

    const row = document.createElement('div');
    row.className = 'card-row';
    const stars = document.createElement('span');
    stars.className = 'campaign-stars';
    stars.textContent = unlocked ? '★'.repeat(rec ? rec.stars : 0) + '☆'.repeat(3 - (rec ? rec.stars : 0)) : '🔒';
    const reward = document.createElement('span');
    reward.className = 'coins';
    reward.textContent = `+${mc.reward}`;
    row.append(stars, reward);

    card.append(img, title, sub, row);
    box.appendChild(card);
  }
}

function renderAll() {
  renderTools();
  renderDifficulty();
  renderList();
}

// ---------------------------------------------------------------------------
// события
// ---------------------------------------------------------------------------
function bindScreen() {
  const sel = $('difficulty');
  if (sel) {
    sel.addEventListener('change', () => {
      const d = sel.value;
      if (!isDiffUnlocked(d)) {
        toast('Сначала пройди предыдущую сложность');
        sel.value = C.save.diff;
        return;
      }
      C.save.diff = d;
      persist();
      renderList();
    });
  }
  const list = $('campaign-list');
  if (list) {
    list.addEventListener('click', (e) => {
      const card = e.target.closest('.card');
      if (!card) return;
      const n = Number(card.dataset.mission);
      if (!n) return;
      if (!isMissionUnlocked(C.save.diff, n)) { toast('Сначала пройди предыдущую миссию'); return; }
      click();
      startMission(n);
    });
  }
}

// ---------------------------------------------------------------------------
// публичный API для main.js
// ---------------------------------------------------------------------------
export function init() {
  if (C.inited) return;
  C.inited = true;
  injectStyle();
  C.save = loadSave();
  if (!isDiffUnlocked(C.save.diff)) C.save.diff = 'normal';
  bindScreen();
  renderAll();
}

export async function onShow() {
  if (!C.inited) init();
  C.save = loadSave();
  if (!isDiffUnlocked(C.save.diff)) C.save.diff = 'normal';
  const main = await getMain();
  C.mech = Math.max(0, Math.min(Mech.getMechCount() - 1, mainSelectedMech(main)));
  renderAll();
}
