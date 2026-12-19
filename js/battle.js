// js/battle.js — пошаговая боевая система Super Mechs (файл 9 из 13).
// Часть 1: ДВИЖОК правил (без DOM, детерминируется через rng) — правила из раздела 4C мастер-промта.
// Часть 2: КОНТРОЛЛЕР экрана боя (HUD, кнопки, анимации через render.js, звук, итог боя).
//
// Контракт с ai.js (файл 10):  export function nextAction(battle, side, level) -> action | Promise<action>
//   action = { type:'use', key, cell? } | { type:'walk'|'jump', dir:-1|1 } | { type:'cooldown' }
//          | { type:'drone', on:boolean } | { type:'endTurn' }
//   Все допустимые действия: battle.getLegalActions(side).
//
// VERIFY (нет в исходниках клиента — бой в оригинале считает сервер):
//  V1 порядок эффектов: урон → Energy Break (по энергии ДО дренажа капа) → дренажи → тепло → смещение цели → смещение стрелка → backfire
//  V2 recoil и retreat оба отодвигают стрелка от цели (recoil — первым)
//  V3 активация/деактивация дрона стоит 0 AP; во время полного Shutdown дрон не стреляет
//  V4 радиус урона телепортера = stats.range[1] (если нет — 1); дальность hook = stats.range (если нет — вся арена)
//  V5 ходьба упирается во врага (останавливается рядом), прыжок через врага допустим, приземление на врага запрещено
//  V6 стартовая пара START_POSITIONS[i] = [клетка игрока 0, клетка игрока 1]

import { ARENA, SFX, ACTION_ICONS, urlUi } from './config.js';
import * as Audio from './audio.js';
import * as Assets from './assets.js';
import { createRenderer } from './render.js';
import * as Items from './items.js';

const SIZE = ARENA.SIZE;
const AP_MAX = ARENA.AP_MAX;
const DRONE_TOGGLE_AP = 0;      // V3
const TURN_LIMIT = 200;          // защита от вечного боя: победа по % HP

const DMG_KEYS = [['phyDmg', 'phy', 'PHYSICAL'], ['expDmg', 'exp', 'EXPLOSIVE'], ['eleDmg', 'ele', 'ELECTRIC']];
const RES_DRAIN = { phyResDmg: 'phy', expResDmg: 'exp', eleResDmg: 'ele' };

// ===========================================================================
// 1. ДВИЖОК
// ===========================================================================
const num = (v) => (typeof v === 'number' && isFinite(v) ? v : 0);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const range2 = (v, def) => (Array.isArray(v) ? [num(v[0]), num(v[1] != null ? v[1] : v[0])] : def);

function makeFighter(side, mech, cell, name) {
  const st = mech.stats;
  const f = {
    side, name: name || mech.name || ('Mech ' + (side + 1)), mech, cell,
    hpMax: Math.max(1, Math.round(st.hp)), hp: Math.max(1, Math.round(st.hp)),
    energyMax: Math.max(1, Math.round(st.energyMax)), energy: Math.max(1, Math.round(st.energyMax)),
    energyRegen: Math.max(1, Math.round(st.energyRegen)),
    heatMax: Math.max(1, Math.round(st.heatMax)), heat: 0,
    heatCooling: Math.max(1, Math.round(st.heatCooling)),
    resist: { phy: num(st.resist.phy), exp: num(st.resist.exp), ele: num(st.resist.ele) },
    walk: num(st.walk), jump: num(st.jump),
    weapons: [], used: new Set(), droneActive: false, shutdown: false,
  };
  const push = (key, item, kind) => {
    if (!item) return;
    const s = item.stats || {};
    const hasDamage = DMG_KEYS.some(([k]) => s[k]) || s.eneDmg || s.heaDmg || s.push || s.pull;
    if (kind === 'stomp' && !hasDamage) return;
    f.weapons.push({
      key, kind, item, name: item.name, stats: s, element: item.element,
      usesLeft: typeof s.uses === 'number' ? s.uses : Infinity,
    });
  };
  const it = mech.items;
  mech.top.forEach((x, i) => push('top' + (i + 1), x, 'weapon'));
  mech.side.forEach((x, i) => push('side' + (i + 1), x, 'weapon'));
  push('legs', it.legs, 'stomp');
  push('charge', it.charge, 'charge');
  push('hook', it.hook, 'hook');
  push('teleporter', it.teleporter, 'teleport');
  push('drone', it.drone, 'drone');
  return f;
}

export class Battle {
  /**
   * @param mechA,mechB результат getBattleMech(build)
   * @param opts { startIndex=0, firstSide=0, rng, names:[a,b] }
   */
  constructor(mechA, mechB, opts = {}) {
    this.rng = opts.rng || Math.random;
    const pos = (ARENA.START_POSITIONS || [[4, 5]])[opts.startIndex || 0] || [4, 5];
    const names = opts.names || [];
    this.fighters = [makeFighter(0, mechA, pos[0], names[0]), makeFighter(1, mechB, pos[1], names[1])];
    this.active = opts.firstSide != null ? opts.firstSide : 0;
    this.firstSide = this.active;
    this.turn = 0;          // номер хода (с 1)
    this.ap = 0;
    this.over = false;
    this.winner = null;
    this.firstTurnPending = true;
  }

  // ---------- утилиты ----------
  me(side = this.active) { return this.fighters[side]; }
  foe(side = this.active) { return this.fighters[1 - side]; }
  dist() { return Math.abs(this.fighters[0].cell - this.fighters[1].cell); }
  snap() {
    return this.fighters.map((f) => ({
      hp: f.hp, hpMax: f.hpMax, energy: f.energy, energyMax: f.energyMax, heat: f.heat, heatMax: f.heatMax,
      cell: f.cell, shutdown: f.shutdown, droneActive: f.droneActive,
    }));
  }
  roll(a, b) { return a + Math.floor(this.rng() * (b - a + 1)); }
  ev(list, e) { e.snap = this.snap(); list.push(e); return e; }

  // ---------- начало хода (Overheat / Shutdown) ----------
  startTurn() {
    const out = [];
    const f = this.me();
    this.turn += 1;
    f.used.clear();
    f.shutdown = false;
    this.ap = AP_MAX;
    if (this.turn === 1 && this.firstTurnPending) this.ap = ARENA.AP_FIRST_TURN_FIRST_PLAYER || 1;
    this.firstTurnPending = false;
    this.ev(out, { t: 'turnStart', side: f.side, turn: this.turn, ap: this.ap });
    if (f.heat > f.heatMax) {
      if (f.heat - f.heatCooling > f.heatMax) {
        f.heat = Math.max(0, f.heat - f.heatCooling * 2);
        f.shutdown = true;
        this.ap = 0;
        this.ev(out, { t: 'shutdown', side: f.side });
      } else {
        f.heat = Math.max(0, f.heat - f.heatCooling);
        this.ap = Math.max(0, this.ap - 1);
        this.ev(out, { t: 'forcedCool', side: f.side });
      }
    }
    if (this.ap <= 0) out.push(...this.endTurn(true));
    return out;
  }

  // ---------- конец хода ----------
  endTurn(auto = false) {
    const out = [];
    const f = this.me();
    this.ap = 0;
    if (!f.shutdown) out.push(...this.fireDrone(f));
    if (this.over) return out;
    f.energy = Math.min(f.energyMax, f.energy + f.energyRegen);
    this.ev(out, { t: 'regen', side: f.side });
    this.ev(out, { t: 'turnEnd', side: f.side, auto });
    if (this.turn >= TURN_LIMIT) { out.push(...this.finish(null)); return out; }
    this.active = 1 - this.active;
    out.push(...this.startTurn());
    return out;
  }

  // ---------- дрон ----------
  droneWeapon(f) { return f.weapons.find((w) => w.kind === 'drone') || null; }
  fireDrone(f) {
    const out = [];
    const w = this.droneWeapon(f);
    if (!w || !f.droneActive) return out;
    if (this.canUse(f, w, true).ok) out.push(...this.resolveUse(f, w, {}, true));
    return out;
  }

  // ---------- проверка применимости оружия ----------
  weaponRange(w) {
    if (w.stats.range) return range2(w.stats.range, [1, SIZE]);
    return w.kind === 'stomp' ? [1, 1] : [1, SIZE];
  }
  canUse(f, w, isDrone = false) {
    const s = w.stats;
    if (this.over) return { ok: false, why: 'over' };
    if (!isDrone) {
      if (this.ap < 1) return { ok: false, why: 'ap' };
      if (f.shutdown) return { ok: false, why: 'shutdown' };
    }
    if (w.kind === 'drone' && !isDrone) return { ok: false, why: 'drone' };
    if (f.used.has(w.key) && !isDrone) return { ok: false, why: 'used' };
    if (w.usesLeft <= 0) return { ok: false, why: 'uses' };
    if (num(s.eneCost) > f.energy) return { ok: false, why: 'energy' };
    if (num(s.backfire) > 0 && f.hp <= num(s.backfire)) return { ok: false, why: 'backfire' };
    const d = this.dist();
    if (w.kind === 'weapon' || w.kind === 'stomp' || w.kind === 'drone') {
      const [a, b] = this.weaponRange(w);
      if (d < a || d > b) return { ok: false, why: 'range' };
    } else if (w.kind === 'hook' && s.range) {
      const [a, b] = this.weaponRange(w);
      if (d < a || d > b) return { ok: false, why: 'range' };
    }
    return { ok: true };
  }

  // ---------- движение ----------
  walkTarget(f, dir) {
    const o = this.foe(f.side);
    let c = f.cell;
    for (let i = 0; i < f.walk; i++) {
      const n = c + dir;
      if (n < 0 || n >= SIZE || n === o.cell) break;     // V5
      c = n;
    }
    return c;
  }
  jumpTarget(f, dir) {
    const o = this.foe(f.side);
    const n = clamp(f.cell + dir * f.jump, 0, SIZE - 1);
    if (f.jump <= 0 || n === f.cell || n === o.cell) return f.cell;
    return n;
  }
  /** сместить бойца на k клеток в сторону dir, не заходя на врага и за границы */
  shift(f, dir, k) {
    const o = this.foe(f.side);
    let c = f.cell;
    for (let i = 0; i < k; i++) {
      const n = c + dir;
      if (n < 0 || n >= SIZE || n === o.cell) break;
      c = n;
    }
    return c;
  }

  // ---------- список допустимых действий ----------
  getLegalActions(side = this.active) {
    if (this.over || side !== this.active) return [];
    const f = this.me(side);
    const acts = [];
    if (this.ap >= 1) {
      for (const dir of [-1, 1]) {
        if (this.walkTarget(f, dir) !== f.cell) acts.push({ type: 'walk', dir });
        if (this.jumpTarget(f, dir) !== f.cell) acts.push({ type: 'jump', dir });
      }
      for (const w of f.weapons) {
        if (w.kind === 'drone') continue;
        if (!this.canUse(f, w).ok) continue;
        if (w.kind === 'teleport') {
          const o = this.foe(side);
          for (let c = 0; c < SIZE; c++) if (c !== f.cell && c !== o.cell) acts.push({ type: 'use', key: w.key, cell: c });
        } else acts.push({ type: 'use', key: w.key });
      }
      if (f.heat > 0) acts.push({ type: 'cooldown' });
    }
    const dw = this.droneWeapon(f);
    if (dw) acts.push({ type: 'drone', on: !f.droneActive });
    acts.push({ type: 'endTurn' });
    return acts;
  }

  // ---------- выполнение действия ----------
  perform(action) {
    if (this.over) return [];
    const out = [];
    const f = this.me();
    switch (action.type) {
      case 'walk':
      case 'jump': {
        if (this.ap < 1) return out;
        const to = action.type === 'walk' ? this.walkTarget(f, action.dir) : this.jumpTarget(f, action.dir);
        if (to === f.cell) return out;
        const from = f.cell; f.cell = to; this.ap -= 1;
        this.ev(out, { t: 'move', side: f.side, from, to, mode: action.type });
        break;
      }
      case 'cooldown': {
        if (this.ap < 1) return out;
        f.heat = Math.max(0, f.heat - f.heatCooling); this.ap -= 1;
        this.ev(out, { t: 'cooldown', side: f.side });
        break;
      }
      case 'drone': {
        if (!this.droneWeapon(f)) return out;
        f.droneActive = !!action.on; this.ap = Math.max(0, this.ap - DRONE_TOGGLE_AP);
        this.ev(out, { t: 'drone', side: f.side, on: f.droneActive });
        break;
      }
      case 'use': {
        const w = f.weapons.find((x) => x.key === action.key);
        if (!w || !this.canUse(f, w).ok) return out;
        if (w.kind === 'teleport') {
          const o = this.foe(f.side);
          if (action.cell == null || action.cell < 0 || action.cell >= SIZE || action.cell === o.cell || action.cell === f.cell) return out;
        }
        this.ap -= 1;
        out.push(...this.resolveUse(f, w, action, false));
        break;
      }
      case 'endTurn':
        return this.endTurn(false);
      default:
        return out;
    }
    if (!this.over && this.ap <= 0) out.push(...this.endTurn(true));
    return out;
  }

  // ---------- применение оружия ----------
  resolveUse(f, w, action, isDrone) {
    const out = [];
    const t = this.foe(f.side);
    const s = w.stats;
    if (!isDrone) f.used.add(w.key);
    if (w.usesLeft !== Infinity) w.usesLeft -= 1;
    f.energy = Math.max(0, f.energy - num(s.eneCost));
    f.heat += num(s.heaCost);
    this.ev(out, { t: 'use', side: f.side, key: w.key, kind: w.kind, element: w.element, name: w.name, drone: isDrone });

    // предварительное перемещение (charge / hook / teleporter)
    if (w.kind === 'charge') {
      const dir = t.cell > f.cell ? 1 : -1;
      const to = t.cell - dir;
      if (to !== f.cell) { const from = f.cell; f.cell = to; this.ev(out, { t: 'move', side: f.side, from, to, mode: 'charge' }); }
    } else if (w.kind === 'hook') {
      const dir = f.cell > t.cell ? 1 : -1;
      const to = f.cell - dir;                        // притянуть врага вплотную
      if (to !== t.cell) { const from = t.cell; t.cell = to; this.ev(out, { t: 'move', side: t.side, from, to, mode: 'slide' }); }
    } else if (w.kind === 'teleport') {
      const from = f.cell; f.cell = action.cell;
      this.ev(out, { t: 'move', side: f.side, from, to: action.cell, mode: 'teleport' });
    }

    // цель в зоне поражения?
    let inZone = true;
    if (w.kind === 'teleport') inZone = this.dist() <= (s.range ? range2(s.range, [1, 1])[1] : 1);   // V4
    if (inZone) out.push(...this.applyHit(f, t, w));

    // перемещения после выстрела (V1, V2)
    if (!this.over && inZone) {
      const away = f.cell > t.cell ? 1 : -1;      // направление «от цели» для стрелка
      const toward = -away;
      if (num(s.push) > 0) { const to = this.shift(t, -away, s.push); this.moveEv(out, t, to, 'slide'); }
      if (num(s.pull) > 0) {
        const room = Math.abs(t.cell - f.cell) - 1;
        const to = this.shift(t, away, Math.min(s.pull, Math.max(0, room)));
        this.moveEv(out, t, to, 'slide');
      }
      if (num(s.recoil) > 0) this.moveEv(out, f, this.shift(f, away, s.recoil), 'slide');
      if (num(s.retreat) > 0) this.moveEv(out, f, this.shift(f, away, s.retreat), 'slide');
      if (num(s.advance) > 0) {
        const room = Math.abs(t.cell - f.cell) - 1;
        this.moveEv(out, f, this.shift(f, toward, Math.min(s.advance, Math.max(0, room))), 'slide');
      }
    }

    // backfire
    if (!this.over && num(s.backfire) > 0) {
      f.hp = Math.max(1, f.hp - num(s.backfire));
      this.ev(out, { t: 'backfire', side: f.side, amount: num(s.backfire) });
    }
    return out;
  }

  moveEv(out, f, to, mode) {
    if (to === f.cell) return;
    const from = f.cell; f.cell = to;
    this.ev(out, { t: 'move', side: f.side, from, to, mode });
  }

  applyHit(f, t, w) {
    const out = [];
    const s = w.stats;
    const parts = { phy: 0, exp: 0, ele: 0 };
    let total = 0;
    let element = w.element || 'PHYSICAL';
    let bestPart = 0;
    for (const [key, rk, el] of DMG_KEYS) {
      if (!s[key]) continue;
      const [a, b] = range2(s[key], [0, 0]);
      if (b <= 0) continue;
      const rolled = this.roll(a, b);
      const dealt = Math.max(1, rolled - t.resist[rk]);
      parts[rk] = dealt; total += dealt;
      if (dealt >= bestPart) { bestPart = dealt; element = el; }
    }
    t.hp = Math.max(0, t.hp - total);

    const drain = {};
    // Energy Break
    let breakDmg = 0;
    if (num(s.eneDmg)) {
      if (s.eneDmg > t.energy) { breakDmg = s.eneDmg - t.energy; t.energy = 0; t.hp = Math.max(0, t.hp - breakDmg); }
      else t.energy -= s.eneDmg;
    }
    // дренажи
    for (const [k, rk] of Object.entries(RES_DRAIN)) if (num(s[k])) { t.resist[rk] -= s[k]; drain[k] = s[k]; }
    if (num(s.eneCapDmg)) { t.energyMax = Math.max(1, t.energyMax - s.eneCapDmg); t.energy = Math.min(t.energy, t.energyMax); drain.eneCapDmg = s.eneCapDmg; }
    if (num(s.eneRegDmg)) { t.energyRegen = Math.max(1, t.energyRegen - s.eneRegDmg); drain.eneRegDmg = s.eneRegDmg; }
    if (num(s.heaCapDmg)) { t.heatMax = Math.max(1, t.heatMax - s.heaCapDmg); drain.heaCapDmg = s.heaCapDmg; }
    if (num(s.heaColDmg)) { t.heatCooling = Math.max(1, t.heatCooling - s.heaColDmg); drain.heaColDmg = s.heaColDmg; }

    // тепловой урон
    if (num(s.heaDmg)) t.heat += s.heaDmg;

    this.ev(out, { t: 'hit', side: t.side, from: f.side, key: w.key, element, parts, total, drain, breakDmg, heatDmg: num(s.heaDmg), eneDmg: num(s.eneDmg), name: w.name });
    if (t.hp <= 0) out.push(...this.finish(f.side));
    return out;
  }

  finish(winner) {
    const out = [];
    if (this.over) return out;
    this.over = true;
    if (winner == null) {      // лимит ходов: по доле HP
      const [a, b] = this.fighters.map((x) => x.hp / x.hpMax);
      winner = a === b ? null : (a > b ? 0 : 1);
    }
    this.winner = winner;
    if (winner != null) this.ev(out, { t: 'death', side: 1 - winner });
    this.ev(out, { t: 'end', winner });
    return out;
  }

  /** Запустить бой: возвращает события начала первого хода. */
  begin() { return this.startTurn(); }
}

// ===========================================================================
// 2. КОНТРОЛЛЕР ЭКРАНА БОЯ
// ===========================================================================
const $ = (id) => document.getElementById(id);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const pick = (a) => (Array.isArray(a) ? a[Math.floor(Math.random() * a.length)] : a);

function sfx(file, vol) { try { if (file) Audio.playSfx(file, vol); } catch (e) { /* звук не критичен */ } }

function iconUrl(name) {
  try { if (typeof Assets.resolveAssetUrl === 'function') { const u = Assets.resolveAssetUrl('ui', name); if (u) return u; } } catch (e) { /* ignore */ }
  return urlUi(name);
}

const ACTION_DEFS = [
  { id: 'walk-1', label: 'Шаг ←', icon: ACTION_ICONS.walkLeft, act: { type: 'walk', dir: -1 } },
  { id: 'walk1', label: 'Шаг →', icon: ACTION_ICONS.walkRight, act: { type: 'walk', dir: 1 } },
  { id: 'jump-1', label: 'Прыжок ←', icon: ACTION_ICONS.jumpLeft, act: { type: 'jump', dir: -1 } },
  { id: 'jump1', label: 'Прыжок →', icon: ACTION_ICONS.jumpRight, act: { type: 'jump', dir: 1 } },
  { id: 'cool', label: 'Остыть', icon: ACTION_ICONS.shutDown, act: { type: 'cooldown' } },
  { id: 'drone', label: 'Дрон', icon: ACTION_ICONS.drone, act: { type: 'drone' }, drone: true },
  { id: 'end', label: 'Конец хода', icon: ACTION_ICONS.skipTurn, act: { type: 'endTurn' } },
];

// Простой запасной ИИ, пока нет ai.js: бьёт чем может, иначе подходит, иначе заканчивает ход.
function fallbackAi(battle, side) {
  const acts = battle.getLegalActions(side);
  const uses = acts.filter((a) => a.type === 'use' && a.key !== 'teleporter');
  if (uses.length) return uses[Math.floor(Math.random() * uses.length)];
  const f = battle.me(side); const o = battle.foe(side);
  const dir = o.cell > f.cell ? 1 : -1;
  const mv = acts.find((a) => (a.type === 'walk' || a.type === 'jump') && a.dir === dir);
  if (mv) return mv;
  return { type: 'endTurn' };
}

let aiModule = undefined;
async function loadAi() {
  if (aiModule !== undefined) return aiModule;
  try { aiModule = await import('./ai.js'); } catch (e) { aiModule = null; }
  return aiModule;
}

let session = null;   // текущий бой

export function isActive() { return !!session; }

export function stopBattle() {
  if (!session) return;
  session.dead = true;
  try { session.renderer.destroy(); } catch (e) { /* ignore */ }
  try { Audio.stopMusic(); } catch (e) { /* ignore */ }
  session = null;
}

function showBanner(text, danger = false, ms = 1100) {
  const el = $('battle-banner');
  if (!el) return;
  el.textContent = text;
  el.hidden = false;
  el.classList.toggle('danger', !!danger);
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.hidden = true; }, ms);
}

function setBar(root, sel, value, max, text) {
  const bar = root && root.querySelector(sel);
  if (!bar) return null;
  const fill = bar.querySelector('.hud-bar-fill');
  const label = bar.querySelector('.hud-bar-text');
  if (fill) fill.style.width = Math.max(0, Math.min(100, (value / Math.max(1, max)) * 100)) + '%';
  if (label) label.textContent = text != null ? text : `${Math.round(value)}/${Math.round(max)}`;
  return bar;
}

function applySnap(S, snap) {
  snap.forEach((s, i) => {
    const root = $(i === S.playerSide ? 'hud-player' : 'hud-enemy');
    const hp = setBar(root, '.hud-hp', s.hp, s.hpMax);
    if (hp) hp.classList.toggle('low', s.hp / s.hpMax <= 0.25);
    setBar(root, '.hud-energy', s.energy, s.energyMax);
    const heat = setBar(root, '.hud-heat', s.heat, s.heatMax);
    if (heat) heat.classList.toggle('over', s.heat > s.heatMax);
    S.renderer.setHpRatio(i, s.hp / s.hpMax);
  });
}

function renderAp(S) {
  const b = S.battle;
  const host = $('hud-ap');
  if (host) {
    host.innerHTML = '';
    for (let i = 0; i < AP_MAX; i++) {
      const pip = document.createElement('span');
      pip.className = 'ap-pip' + (i >= b.ap ? ' used' : '');
      host.appendChild(pip);
    }
  }
  const turn = $('hud-turn');
  if (turn) turn.textContent = `Ход ${b.turn} · ${b.active === S.playerSide ? 'Ваш ход' : 'Ход противника'}`;
}

function fireSfxFor(ev) {
  if (ev.kind === 'charge') return SFX.charge;
  if (ev.kind === 'hook') return pick(SFX.fire.charge);
  if (ev.kind === 'teleport') return SFX.teleportDisappear;
  if (ev.kind === 'stomp') return SFX.step;
  if (ev.element === 'ELECTRIC') return pick(SFX.fire.laser);
  if (ev.element === 'EXPLOSIVE') return pick(SFX.fire.rocket);
  return pick(SFX.fire.bullet);
}

function projectileFor(ev, S) {
  if (ev.kind === 'stomp' || ev.kind === 'charge' || ev.kind === 'teleport') return null;
  if (ev.kind === 'hook') return { kind: 'chain', color: '#cfd8e3' };
  if (ev.element === 'ELECTRIC') return { kind: 'beam' };
  if (ev.element === 'EXPLOSIVE') return { kind: 'lob' };
  const w = S.battle.fighters[ev.side].weapons.find((x) => x.key === ev.key);
  const r = w ? S.battle.weaponRange(w) : [1, 1];
  return r[1] <= 1 ? null : { kind: 'bullet' };
}

async function playEvents(S, events) {
  const R = S.renderer;
  for (const ev of events) {
    if (S.dead) return;
    switch (ev.t) {
      case 'turnStart':
        R.setShutdown(ev.side, false);
        applySnap(S, ev.snap); renderAp(S);
        showBanner(ev.side === S.playerSide ? 'ВАШ ХОД' : 'ХОД ПРОТИВНИКА', false, 800);
        await sleep(450);
        continue;
      case 'shutdown':
        R.setShutdown(ev.side, true); sfx(SFX.shutDown); showBanner('SHUTDOWN', true, 1400);
        applySnap(S, ev.snap); await sleep(1200); continue;
      case 'forcedCool':
        showBanner('ПЕРЕГРЕВ: ОХЛАЖДЕНИЕ', true, 1200);
        R.addText(R.partWorldPos(ev.side, 'torso').x, R.partWorldPos(ev.side, 'torso').y - 80, 'COOLING', { color: '#7fd4ff' });
        applySnap(S, ev.snap); await sleep(900); continue;
      case 'cooldown':
        R.addText(R.partWorldPos(ev.side, 'torso').x, R.partWorldPos(ev.side, 'torso').y - 80, 'COOL DOWN', { color: '#7fd4ff' });
        applySnap(S, ev.snap); await sleep(500); continue;
      case 'drone':
        sfx(ev.on ? SFX.droneOn : SFX.droneOff); applySnap(S, ev.snap); await sleep(250); continue;
      case 'move': {
        const mode = ev.mode;
        if (mode === 'walk') for (let i = 0; i < Math.abs(ev.to - ev.from); i++) setTimeout(() => sfx(SFX.step, 0.6), i * 600);
        else if (mode === 'charge') sfx(SFX.charge);
        else if (mode === 'teleport') sfx(SFX.teleportDisappear);
        await R.moveMech(ev.side, ev.to, { mode });
        if (mode === 'teleport') sfx(SFX.teleportAppear);
        applySnap(S, ev.snap); renderAp(S); continue;
      }
      case 'use': {
        sfx(fireSfxFor(ev));
        applySnap(S, ev.snap);
        const pr = projectileFor(ev, S);
        if (pr) await R.shoot(ev.side, 1 - ev.side, { ...pr, weaponKey: ev.drone ? 'drone' : ev.key, element: ev.element });
        else R.fireWeapon(ev.side, ev.key);
        continue;
      }
      case 'hit': {
        sfx(pick(SFX.hit));
        const big = ev.total >= S.battle.fighters[ev.side].hpMax * 0.2;
        const wait = R.hitMech(ev.side, { damage: ev.total, element: ev.element, big });
        if (ev.breakDmg) { showBanner('ENERGY BREAK', true, 1000); R.playEffect('effect_electricity2', { mech: ev.side }); }
        if (ev.heatDmg) R.addText(R.partWorldPos(ev.side, 'torso').x + 40, R.partWorldPos(ev.side, 'torso').y - 30, '+' + ev.heatDmg + ' HEAT', { color: '#ff7a3a', size: 20 });
        applySnap(S, ev.snap);
        await Promise.race([wait, sleep(500)]);
        await sleep(200); continue;
      }
      case 'backfire':
        R.addText(R.partWorldPos(ev.side, 'torso').x, R.partWorldPos(ev.side, 'torso').y - 40, '-' + ev.amount, { color: '#ff9a3a', size: 22 });
        applySnap(S, ev.snap); await sleep(250); continue;
      case 'regen':
        applySnap(S, ev.snap); continue;
      case 'turnEnd':
        renderAp(S); continue;
      case 'death':
        sfx(SFX.explosion.big);
        await R.killMech(ev.side); continue;
      case 'end':
        await finishBattle(S, ev.winner); return;
      default: continue;
    }
  }
}

async function finishBattle(S, winner) {
  S.finished = true;
  const b = S.battle;
  const win = winner === S.playerSide;
  const draw = winner == null;
  const pl = b.fighters[S.playerSide]; const en = b.fighters[1 - S.playerSide];
  const result = { winner, win, draw, turns: b.turn, playerHp: pl.hp, enemyHp: en.hp, playerHpMax: pl.hpMax, enemyHpMax: en.hpMax };
  let extra = '';
  try { if (S.cfg.onEnd) extra = (await S.cfg.onEnd(result)) || ''; } catch (e) { extra = ''; }
  sfx(win ? SFX.missionComplete : SFX.explosion.medium);
  const modal = $('result-modal');
  const card = modal && modal.querySelector('.modal-card');
  if (card) { card.classList.toggle('win', win); card.classList.toggle('lose', !win && !draw); }
  const title = $('result-title'); if (title) title.textContent = draw ? 'НИЧЬЯ' : (win ? 'ПОБЕДА' : 'ПОРАЖЕНИЕ');
  const body = $('result-body');
  if (body) body.innerHTML = `<p>Ходов: ${result.turns}</p><p>Ваш мех: ${Math.round(pl.hp)}/${pl.hpMax} HP</p><p>Противник: ${Math.round(en.hp)}/${en.hpMax} HP</p>${extra}`;
  const again = $('result-again'); const menu = $('result-menu');
  if (again) again.onclick = () => { if (window.closeModal) window.closeModal('result-modal'); const c = S.cfg; stopBattle(); startBattle(c); };
  if (menu) menu.onclick = () => { if (window.closeModal) window.closeModal('result-modal'); stopBattle(); if (window.showScreen) window.showScreen('menu'); };
  if (window.openModal) window.openModal('result-modal');
  refreshControls(S);
}

// ---------- управление ----------
function buildControls(S) {
  const actions = $('battle-actions');
  if (actions) {
    actions.innerHTML = '';
    S.actionBtns = [];
    for (const d of ACTION_DEFS) {
      if (d.drone && !S.battle.droneWeapon(S.battle.fighters[S.playerSide])) continue;
      const btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'action-btn';
      btn.innerHTML = `<img alt="" src="${iconUrl(d.icon)}"><span>${d.label}</span>`;
      btn.addEventListener('click', () => onAction(S, d));
      actions.appendChild(btn);
      S.actionBtns.push({ d, btn });
    }
  }
  const wrap = $('battle-weapons');
  if (wrap) {
    wrap.innerHTML = '';
    S.weaponBtns = [];
    for (const w of S.battle.fighters[S.playerSide].weapons) {
      if (w.kind === 'drone') continue;
      const s = w.stats;
      const rng = w.kind === 'charge' ? 'рывок' : w.kind === 'hook' ? 'крюк' : w.kind === 'teleport' ? 'телепорт' : `${S.battle.weaponRange(w).join('–')}`;
      const btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'weapon-btn';
      let img = null;
      try { img = Items.getItemImageUrl(w.item.id); } catch (e) { img = null; }
      btn.innerHTML = `${img ? `<img alt="" src="${img}">` : ''}<span class="weapon-info">${w.name}<br><small>⌖${rng} · ⚡${s.eneCost || 0} · 🔥${s.heaCost || 0}</small></span>` +
        (w.usesLeft !== Infinity ? `<span class="uses">${w.usesLeft}</span>` : '');
      btn.addEventListener('click', () => onWeapon(S, w));
      wrap.appendChild(btn);
      S.weaponBtns.push({ w, btn });
    }
  }
}

function refreshControls(S) {
  if (!S || S.dead) return;
  const b = S.battle;
  const myTurn = !S.busy && !b.over && b.active === S.playerSide;
  const legal = myTurn ? b.getLegalActions(S.playerSide) : [];
  const has = (pred) => legal.some(pred);
  for (const { d, btn } of S.actionBtns || []) {
    let ok = false;
    if (d.act.type === 'walk' || d.act.type === 'jump') ok = has((a) => a.type === d.act.type && a.dir === d.act.dir);
    else if (d.act.type === 'drone') { ok = has((a) => a.type === 'drone'); btn.classList.toggle('active', b.fighters[S.playerSide].droneActive); }
    else ok = has((a) => a.type === d.act.type);
    btn.classList.toggle('disabled', !ok);
  }
  for (const { w, btn } of S.weaponBtns || []) {
    btn.classList.toggle('disabled', !has((a) => a.type === 'use' && a.key === w.key));
    btn.classList.toggle('selected', S.selected === w.key);
    const u = btn.querySelector('.uses'); if (u) u.textContent = w.usesLeft;
  }
  renderAp(S);
}

function clearSelection(S) { S.selected = null; S.renderer.setHighlights([]); }

async function runAction(S, action) {
  if (S.busy || S.dead) return;
  S.busy = true; refreshControls(S);
  clearSelection(S);
  try {
    await playEvents(S, S.battle.perform(action));
    await aiLoop(S);
  } finally {
    S.busy = false;
    refreshControls(S);
  }
}

function onAction(S, d) {
  if (S.busy || S.battle.over || S.battle.active !== S.playerSide) return;
  sfx(SFX.click);
  let act = { ...d.act };
  if (act.type === 'drone') act.on = !S.battle.fighters[S.playerSide].droneActive;
  if (!S.battle.getLegalActions(S.playerSide).some((a) => a.type === act.type && (a.dir == null || a.dir === act.dir))) return;
  runAction(S, act);
}

function onWeapon(S, w) {
  const b = S.battle;
  if (S.busy || b.over || b.active !== S.playerSide) return;
  if (!b.getLegalActions(S.playerSide).some((a) => a.type === 'use' && a.key === w.key)) return;
  sfx(SFX.click);
  if (w.kind === 'teleport') {
    S.selected = w.key;
    const f = b.fighters[S.playerSide]; const o = b.fighters[1 - S.playerSide];
    const cells = []; for (let c = 0; c < SIZE; c++) if (c !== f.cell && c !== o.cell) cells.push(c);
    S.renderer.setHighlights(cells, '#b98cff');
    refreshControls(S);
    return;
  }
  if (S.selected === w.key) { runAction(S, { type: 'use', key: w.key }); return; }   // второй тап = огонь
  S.selected = w.key;
  const f = b.fighters[S.playerSide];
  const [a, z] = (w.kind === 'weapon' || w.kind === 'stomp' || w.kind === 'hook') ? b.weaponRange(w) : [1, SIZE];
  const cells = [];
  for (let c = 0; c < SIZE; c++) { const d = Math.abs(c - f.cell); if (d >= a && d <= z) cells.push(c); }
  S.renderer.setHighlights(cells, '#37e6ff');
  refreshControls(S);
}

function onCanvasTap(S, ev) {
  const pt = ev.changedTouches ? ev.changedTouches[0] : ev;
  const cell = S.renderer.cellAtScreen(pt.clientX, pt.clientY);
  if (cell < 0 || S.busy || S.battle.active !== S.playerSide) return;
  if (S.selected === 'teleporter') {
    if (S.battle.getLegalActions(S.playerSide).some((a) => a.type === 'use' && a.key === 'teleporter' && a.cell === cell)) {
      runAction(S, { type: 'use', key: 'teleporter', cell });
    }
  }
}

async function aiLoop(S) {
  const b = S.battle;
  const aiSide = 1 - S.playerSide;
  let guard = 0;
  while (!S.dead && !b.over && b.active === aiSide && guard++ < 16) {
    await sleep(350);
    let action;
    try {
      const mod = await loadAi();
      action = mod && mod.nextAction ? await mod.nextAction(b, aiSide, S.cfg.aiLevel || 1) : fallbackAi(b, aiSide);
    } catch (e) { action = fallbackAi(b, aiSide); }
    let ev = b.perform(action || { type: 'endTurn' });
    if (!ev.length) ev = b.perform({ type: 'endTurn' });     // нелегальное действие ИИ -> конец хода
    await playEvents(S, ev);
  }
}

// ---------- запуск ----------
/**
 * cfg: { mechA, mechB (результаты getBattleMech), arenaId=1, aiLevel=1, names=[a,b],
 *        playerSide=0, startIndex=0, onEnd(result) -> html|undefined }
 */
export async function startBattle(cfg) {
  stopBattle();
  if (window.showScreen) window.showScreen('battle');
  const canvas = $('battle-canvas');
  const battle = new Battle(cfg.mechA, cfg.mechB, { names: cfg.names, startIndex: cfg.startIndex, firstSide: cfg.playerSide || 0 });
  const renderer = createRenderer(canvas, { arena: cfg.arenaId || 1 });
  const S = { cfg, battle, renderer, playerSide: cfg.playerSide || 0, busy: true, selected: null, dead: false, finished: false };
  session = S;
  renderer.setMechs([cfg.mechA, cfg.mechB], battle.fighters.map((f) => f.cell));
  renderer.start();
  const pn = $('hud-player-name'); const en = $('hud-enemy-name');
  if (pn) pn.textContent = battle.fighters[S.playerSide].name;
  if (en) en.textContent = battle.fighters[1 - S.playerSide].name;
  const leave = $('btn-leave-battle');
  if (leave) leave.onclick = () => { stopBattle(); if (window.showScreen) window.showScreen('menu'); };
  canvas.onclick = (e) => onCanvasTap(S, e);
  buildControls(S);
  applySnap(S, battle.snap());
  try { Audio.playMusic('battle'); } catch (e) { /* ignore */ }
  sfx(pick(SFX.horn));
  try {
    await playEvents(S, battle.begin());
    await aiLoop(S);
  } finally {
    S.busy = false;
    refreshControls(S);
  }
  return S;
}

export const BATTLE_VERIFY = Object.freeze({ DRONE_TOGGLE_AP, TURN_LIMIT });
