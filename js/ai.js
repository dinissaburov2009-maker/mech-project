// js/ai.js — тактический ИИ-бот Super Mechs Web (файл 10 из 13).
//
// Контракт с battle.js:
//   export function nextAction(battle, side, level) -> action
//   action = { type:'use', key, cell? } | { type:'walk'|'jump', dir:-1|1 } | { type:'cooldown' }
//          | { type:'drone', on:boolean } | { type:'endTurn' }
//
// Как думает бот:
//   1) Включает/выключает дрона (стоит 0 AP).
//   2) Перебирает последовательности действий (глубина = оставшиеся AP, максимум 2)
//      на КОПИИ боя с «средними» бросками урона (rng = 0.5).
//   3) Оценивает итоговое состояние: HP, перегрев, энергия, угроза от врага
//      на следующем ходу, собственный потенциал урона.
//   4) Возвращает ПЕРВОЕ действие лучшей последовательности (или endTurn).
//
// Уровни сложности 1..5 (экспортируются как AI_LEVELS для main.js).

import { ARENA } from './config.js';

export const AI_LEVELS = Object.freeze([
  Object.freeze({ id: 1, name: 'Новичок' }),
  Object.freeze({ id: 2, name: 'Лёгкий' }),
  Object.freeze({ id: 3, name: 'Средний' }),
  Object.freeze({ id: 4, name: 'Сложный' }),
  Object.freeze({ id: 5, name: 'Эксперт' }),
]);

// depth — максимум действий в плане; threatW — вес угрозы от врага; noise — случайный шум оценки;
// randomP — шанс сделать случайное действие; useDrone — использовать ли дрона; energyW — вес энергии.
const LEVEL_CFG = {
  1: { depth: 1, threatW: 0,   noise: 40, randomP: 0.40, useDrone: false, energyW: 0 },
  2: { depth: 1, threatW: 0.3, noise: 15, randomP: 0.15, useDrone: true,  energyW: 0 },
  3: { depth: 2, threatW: 0.6, noise: 6,  randomP: 0.05, useDrone: true,  energyW: 4 },
  4: { depth: 2, threatW: 1.0, noise: 2,  randomP: 0,    useDrone: true,  energyW: 6 },
  5: { depth: 2, threatW: 1.2, noise: 0,  randomP: 0,    useDrone: true,  energyW: 8 },
};

const DMG_KEYS = [['phyDmg', 'phy'], ['expDmg', 'exp'], ['eleDmg', 'ele']];
const NODE_LIMIT = 4000;
const WIN_SCORE = 1e6;

// ---------------------------------------------------------------------------
// утилиты
// ---------------------------------------------------------------------------
const num = (v) => (typeof v === 'number' && isFinite(v) ? v : 0);
const mid = (v) => (Array.isArray(v) ? (num(v[0]) + num(v[1] != null ? v[1] : v[0])) / 2 : num(v));
const rangeOf = (v, def) => (Array.isArray(v) ? [num(v[0]), num(v[1] != null ? v[1] : v[0])] : def);
const clampLevel = (l) => Math.max(1, Math.min(5, Math.round(num(l)) || 1));

const sizeOf = () => (ARENA && ARENA.SIZE) || 10;

function cloneBattle(b) {
  const c = Object.create(Object.getPrototypeOf(b));
  Object.assign(c, b);
  c.rng = () => 0.5;                                  // средний бросок урона
  c.fighters = b.fighters.map((f) => ({
    ...f,
    resist: { ...f.resist },
    used: new Set(f.used),
    weapons: f.weapons.map((w) => ({ ...w })),
  }));
  return c;
}

/** Ожидаемый урон оружия w по цели t (по среднему броску, с учётом резистов). */
function expectedDamage(w, t) {
  const s = w.stats || {};
  let total = 0;
  for (const [key, rk] of DMG_KEYS) {
    if (!s[key]) continue;
    const m = mid(s[key]);
    if (m <= 0) continue;
    total += Math.max(1, m - num(t.resist[rk]));
  }
  // побочные эффекты переводим в «условный урон»
  if (num(s.eneDmg)) total += Math.min(num(s.eneDmg), t.energy) * 0.25 + Math.max(0, num(s.eneDmg) - t.energy);
  if (num(s.heaDmg)) total += num(s.heaDmg) * 0.2;
  for (const k of ['phyResDmg', 'expResDmg', 'eleResDmg']) if (num(s[k])) total += num(s[k]) * 1.5;
  for (const k of ['eneCapDmg', 'eneRegDmg', 'heaCapDmg', 'heaColDmg']) if (num(s[k])) total += num(s[k]) * 0.4;
  return total;
}

function weaponRange(w, size) {
  if (w.stats && w.stats.range) return rangeOf(w.stats.range, [1, size]);
  return w.kind === 'stomp' ? [1, 1] : [1, size];
}

/** Лучший суммарный урон за `shots` выстрелов с дистанции d (энергия учитывается жадно). */
function bestShots(f, t, d, shots, size) {
  if (shots <= 0) return 0;
  const list = [];
  for (const w of f.weapons) {
    if (w.kind === 'drone' || w.kind === 'teleport' || w.usesLeft <= 0) continue;
    if (w.kind === 'hook' || w.kind === 'charge') {
      // hook/charge сами сближают; урона может не быть — считаем только если он есть
      if (w.kind === 'hook' && w.stats.range) {
        const [a, b] = weaponRange(w, size);
        if (d < a || d > b) continue;
      }
    } else {
      const [a, b] = weaponRange(w, size);
      if (d < a || d > b) continue;
    }
    const dmg = expectedDamage(w, t);
    if (dmg <= 0) continue;
    list.push({ dmg, cost: num(w.stats.eneCost) });
  }
  list.sort((x, y) => y.dmg - x.dmg);
  let energy = f.energy; let total = 0; let n = 0;
  for (const it of list) {
    if (n >= shots) break;
    if (it.cost > energy) continue;
    energy -= it.cost; total += it.dmg; n++;
  }
  return total;
}

/** Потенциал урона бойца f по t на его ближайшем ходу с дистанции d (с возможностью один раз подвинуться). */
function potential(f, t, d, ap, size) {
  let best = bestShots(f, t, d, ap, size);
  if (ap >= 2) {
    const moves = new Set();
    for (const step of [f.walk, f.jump]) {
      if (step > 0) { moves.add(d + step); moves.add(d - step); }
    }
    for (let dd of moves) {
      dd = Math.max(1, Math.min(size - 1, dd));
      best = Math.max(best, bestShots(f, t, dd, ap - 1, size));
    }
  }
  return best;
}

// ---------------------------------------------------------------------------
// оценка состояния
// ---------------------------------------------------------------------------
function evaluate(sim, side, cfg, apMax, size) {
  const me = sim.fighters[side];
  const foe = sim.fighters[1 - side];
  if (sim.over) {
    if (sim.winner === side) return WIN_SCORE;
    if (sim.winner === 1 - side) return -WIN_SCORE;
    return me.hp / me.hpMax >= foe.hp / foe.hpMax ? 50 : -50;   // ничья по лимиту ходов
  }
  let score = 0;
  const myHp = me.hp / me.hpMax;
  const foeHp = foe.hp / foe.hpMax;
  score += 100 * myHp - 120 * foeHp;

  // дрон выстрелит в конце хода
  const dw = me.weapons.find((w) => w.kind === 'drone');
  if (dw && me.droneActive && !me.shutdown && sim.active === side) {
    const [a, b] = weaponRange(dw, size);
    const d = Math.abs(me.cell - foe.cell);
    if (d >= a && d <= b && dw.usesLeft > 0 && num(dw.stats.eneCost) <= me.energy) {
      score += (expectedDamage(dw, foe) / foe.hpMax) * 120;
    }
  }

  // перегрев
  const heatFrac = me.heat / me.heatMax;
  score -= Math.min(heatFrac, 1.5) * 6;
  if (me.heat > me.heatMax) {
    score -= 25;
    if (me.heat - me.heatCooling > me.heatMax) score -= 80;   // полный Shutdown
  }

  // энергия
  if (cfg.energyW) score -= (1 - me.energy / me.energyMax) * cfg.energyW;

  // позиция: что смогу я и что сможет враг на следующем ходу
  const d = Math.abs(me.cell - foe.cell);
  const myPot = potential(me, foe, d, apMax, size);
  score += (myPot / foe.hpMax) * 25;
  if (cfg.threatW > 0) {
    const threat = potential(foe, me, d, apMax, size);
    score -= (threat / me.hpMax) * 40 * cfg.threatW;
  }
  return score;
}

// ---------------------------------------------------------------------------
// поиск плана
// ---------------------------------------------------------------------------
function search(battle, side, cfg) {
  const size = sizeOf(battle);
  const apMax = Math.max(2, battle.ap || 2);
  const rng = Math.random;
  const root = cloneBattle(battle);
  let nodes = 0;
  let best = { score: -Infinity, first: null };

  const noise = () => (cfg.noise ? (rng() - 0.5) * 2 * cfg.noise : 0);

  // оценка «ничего не делать дальше» для корня (конец хода)
  best = { score: evaluate(root, side, cfg, apMax, size) + noise(), first: { type: 'endTurn' } };

  function legalMoves(sim) {
    return sim.getLegalActions(side).filter((a) => a.type !== 'endTurn' && a.type !== 'drone');
  }

  function dfs(sim, depthLeft, first, penalty) {
    if (depthLeft <= 0 || sim.over || sim.active !== side || sim.ap < 1) return;
    for (const act of legalMoves(sim)) {
      if (++nodes > NODE_LIMIT) return;
      const child = cloneBattle(sim);
      const before = child.ap;
      const ev = child.perform(act);
      if (!ev.length && child.ap === before) continue;           // действие ничего не изменило
      const fa = first || act;
      const pen = penalty + 0.01;
      const score = evaluate(child, side, cfg, apMax, size) - pen + noise();
      if (score > best.score) best = { score, first: fa };
      dfs(child, depthLeft - 1, fa, pen);
    }
  }

  dfs(root, Math.min(cfg.depth, Math.max(1, battle.ap)), null, 0);
  return best.first;
}

function randomAction(battle, side) {
  const acts = battle.getLegalActions(side).filter((a) => a.type !== 'endTurn' && a.type !== 'drone');
  if (!acts.length) return { type: 'endTurn' };
  return acts[Math.floor(Math.random() * acts.length)];
}

// ---------------------------------------------------------------------------
// дрон
// ---------------------------------------------------------------------------
function droneDecision(battle, side, cfg) {
  const f = battle.me(side);
  const dw = f.weapons.find((w) => w.kind === 'drone');
  if (!dw) return null;
  let want = false;
  if (cfg.useDrone) {
    const cost = num(dw.stats.eneCost);
    const heatAdd = num(dw.stats.heaCost);
    want = dw.usesLeft > 0 && f.energy >= cost + 1 && f.heat + heatAdd <= f.heatMax;
  }
  if (want === f.droneActive) return null;
  const legal = battle.getLegalActions(side).some((a) => a.type === 'drone' && a.on === want);
  return legal ? { type: 'drone', on: want } : null;
}

// ---------------------------------------------------------------------------
// публичный API
// ---------------------------------------------------------------------------
export function nextAction(battle, side, level = 1) {
  if (!battle || battle.over) return { type: 'endTurn' };
  const s = side == null ? battle.active : side;
  if (battle.active !== s) return { type: 'endTurn' };
  const cfg = LEVEL_CFG[clampLevel(level)];

  const drone = droneDecision(battle, s, cfg);
  if (drone) return drone;

  const legal = battle.getLegalActions(s);
  if (!legal.some((a) => a.type !== 'endTurn' && a.type !== 'drone')) return { type: 'endTurn' };

  if (cfg.randomP > 0 && Math.random() < cfg.randomP) return randomAction(battle, s);

  try {
    const act = search(battle, s, cfg);
    return act || { type: 'endTurn' };
  } catch (e) {
    console.warn('ai.nextAction: ошибка поиска, беру простое действие', e);
    return randomAction(battle, s);
  }
}

export const AI_VERIFY = Object.freeze({ NODE_LIMIT, LEVELS: 5 });
