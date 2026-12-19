// ============ Super Mechs Web — js/ai.js ============
// Tactical AI for Battle v3 (compatible with js/battle.js, js/main.js, js/campaign.js).
// AI_LEVELS is an Array [{ id: 1..5, name, ... }] as expected by main.js & campaign.js.

import { ARENA } from './config.js';

export const AI_LEVELS = [
  { id: 1, name: 'Новичок', noise: 45, depth: 1, threatWeight: 0.0,  randomChance: 0.45 },
  { id: 2, name: 'Боец',    noise: 18, depth: 1, threatWeight: 0.15, randomChance: 0.15 },
  { id: 3, name: 'Тактик',  noise: 6,  depth: 1, threatWeight: 0.45, randomChance: 0.0  },
  { id: 4, name: 'Ветеран', noise: 2,  depth: 2, threatWeight: 0.75, randomChance: 0.0  },
  { id: 5, name: 'Мастер',  noise: 0,  depth: 2, threatWeight: 1.0,  randomChance: 0.0  },
];

const MAX_CELL = (ARENA?.CELL_COUNT || ARENA?.SIZE || 10) - 1;
const droneToggledTurns = new WeakMap();

// ---------- Helpers ----------
function clamp(v, min, max) {
  return Math.max(min, Math.min(max, v));
}

function avgVal(val) {
  if (Array.isArray(val)) {
    const a = Number(val[0]) || 0;
    const b = Number(val[1] ?? a) || 0;
    return (a + b) * 0.5;
  }
  return Number(val) || 0;
}

function getRange(st) {
  if (!st || st.range === undefined || st.range === null) { return [0, 99]; }
  if (Array.isArray(st.range)) {
    return [Number(st.range[0]) || 0, Number(st.range[1] ?? st.range[0]) || 99];
  }
  const r = Number(st.range);
  return Number.isFinite(r) ? [r, r] : [0, 99];
}

function getEnergyCost(st) {
  return Number(st?.eneCost ?? st?.energyCost ?? 0) || 0;
}

function getHeatCost(st) {
  return Number(st?.heaCost ?? st?.heatCost ?? 0) || 0;
}

function isUsesDepleted(obj) {
  if (!obj) { return true; }
  if (typeof obj.usesLeft === 'number') {
    return obj.usesLeft === 0;
  }
  if (typeof obj.uses === 'number' && obj.uses >= 0) {
    return obj.uses === 0;
  }
  return false;
}

function isUsedThisTurn(obj) {
  return Boolean(obj && (obj.usedThisTurn || obj.firedThisTurn || obj.used));
}

function cloneWrap(w) {
  if (!w) { return null; }
  return {
    ...w,
    stats: w.stats || {},
    usesLeft: typeof w.usesLeft === 'number' ? w.usesLeft : (typeof w.uses === 'number' ? w.uses : -1),
    usedThisTurn: Boolean(w.usedThisTurn || w.firedThisTurn),
  };
}

function cloneMech(m) {
  if (!m) { return null; }
  return {
    side: m.side,
    cell: m.cell,
    ap: m.ap,
    hp: m.hp,
    hpMax: m.hpMax,
    energy: m.energy,
    energyMax: m.energyMax,
    energyRegen: m.energyRegen || 0,
    heat: m.heat,
    heatMax: m.heatMax,
    heatCooling: m.heatCooling || 0,
    phyRes: m.phyRes || 0,
    expRes: m.expRes || 0,
    eleRes: m.eleRes || 0,
    walk: m.walk ?? m.walkSteps ?? 1,
    jump: m.jump ?? m.jumpSteps ?? 0,
    shutdown: Boolean(m.shutdown),
    weapons: Array.isArray(m.weapons) ? m.weapons.map(cloneWrap) : [],
    drone: cloneWrap(m.drone),
    charge: cloneWrap(m.charge),
    hook: cloneWrap(m.hook),
    teleporter: cloneWrap(m.teleporter),
    legs: cloneWrap(m.legs || m.mech?.items?.legs),
  };
}

function createSimState(battle) {
  return {
    player: cloneMech(battle.getMech('player')),
    enemy: cloneMech(battle.getMech('enemy')),
  };
}

function getTurnMarker(battle, side) {
  const turnNum = battle?.state?.turnNumber ?? 0;
  return `${turnNum}:${side}`;
}

function markDroneToggled(battle, side) {
  if (!battle || typeof battle !== 'object') { return; }
  droneToggledTurns.set(battle, getTurnMarker(battle, side));
}

function wasDroneToggledThisTurn(battle, side) {
  if (!battle || typeof battle !== 'object') { return false; }
  return droneToggledTurns.get(battle) === getTurnMarker(battle, side);
}

function getPreferredDistanceRange(me) {
  const mins = [];
  const maxs = [];
  for (const w of me.weapons || []) {
    if (!w || isUsesDepleted(w)) { continue; }
    const [rMin, rMax] = getRange(w.stats);
    mins.push(rMin);
    maxs.push(rMax);
  }
  if (mins.length === 0) {
    return { min: 1, max: 3 };
  }
  mins.sort((a, b) => a - b);
  maxs.sort((a, b) => a - b);
  const mid = Math.floor(mins.length / 2);
  return { min: mins[mid], max: maxs[mid] };
}

function countWeaponsInRange(me, dist, checkResources = true) {
  let count = 0;
  for (const w of me.weapons || []) {
    if (!w || isUsedThisTurn(w) || isUsesDepleted(w)) { continue; }
    const [rMin, rMax] = getRange(w.stats);
    if (dist < rMin || dist > rMax) { continue; }
    if (checkResources) {
      const eCost = getEnergyCost(w.stats);
      const bf = Number(w.stats?.backfire ?? 0);
      if (me.energy < eCost) { continue; }
      if (bf > 0 && me.hp <= bf) { continue; }
    }
    count += 1;
  }
  return count;
}

function estimateWeaponImpact(attacker, defender, stats) {
  const s = stats || {};
  const phyRaw = avgVal(s.phyDmg);
  const expRaw = avgVal(s.expDmg);
  const eleRaw = avgVal(s.eleDmg);

  const phyHit = phyRaw > 0 ? Math.max(1, phyRaw - (defender.phyRes || 0)) : 0;
  const expHit = expRaw > 0 ? Math.max(1, expRaw - (defender.expRes || 0)) : 0;
  const eleHit = eleRaw > 0 ? Math.max(1, eleRaw - (defender.eleRes || 0)) : 0;

  const eneDmg = avgVal(s.eneDmg);
  const heaDmg = avgVal(s.heaDmg);
  const eneOverflow = eneDmg > defender.energy ? (eneDmg - defender.energy) : 0;

  return {
    hpDamage: phyHit + expHit + eleHit + eneOverflow,
    eneDmg,
    heaDmg,
    backfire: avgVal(s.backfire) + avgVal(s.hpCost),
    eCost: getEnergyCost(s),
    hCost: getHeatCost(s),
    resShred: avgVal(s.phyResDmg) + avgVal(s.expResDmg) + avgVal(s.eleResDmg),
    capDmg: avgVal(s.eneCapDmg) + avgVal(s.heaCapDmg),
  };
}

// ---------- Lightweight state simulator ----------
function getSimActions(sim, side) {
  const m = sim[side];
  const o = sim[side === 'player' ? 'enemy' : 'player'];
  if (!m || !o || m.ap <= 0 || m.hp <= 0 || o.hp <= 0 || m.shutdown) {
    return [];
  }

  const dist = Math.abs(m.cell - o.cell);
  const actions = [];

  if (m.walk > 0) {
    for (const dir of [-1, 1]) {
      let c = m.cell;
      for (let i = 0; i < m.walk; i++) {
        const n = c + dir;
        if (n < 0 || n > MAX_CELL || n === o.cell) { break; }
        c = n;
      }
      if (c !== m.cell) { actions.push({ type: 'walk', dir, cell: c }); }
    }
  }

  if (m.jump > 0) {
    for (const dir of [-1, 1]) {
      let t = clamp(m.cell + dir * m.jump, 0, MAX_CELL);
      if (t === o.cell) {
        const over = t + dir;
        t = over >= 0 && over <= MAX_CELL ? over : t - dir;
      }
      if (t !== m.cell && t !== o.cell) {
        actions.push({ type: 'jump', dir, targetCell: t, cell: t });
      }
    }
  }

  for (const w of m.weapons || []) {
    if (!w || isUsedThisTurn(w) || isUsesDepleted(w)) { continue; }
    const [rMin, rMax] = getRange(w.stats);
    if (dist < rMin || dist > rMax) { continue; }
    const eCost = getEnergyCost(w.stats);
    const bf = Number(w.stats?.backfire ?? 0);
    if (m.energy < eCost) { continue; }
    if (bf > 0 && m.hp <= bf) { continue; }
    actions.push({ type: 'weapon', weapon: w, slot: w.slot });
  }

  if (m.legs && dist === 1) {
    const ls = m.legs.stats || {};
    if (avgVal(ls.phyDmg) + avgVal(ls.expDmg) + avgVal(ls.eleDmg) > 0) {
      actions.push({ type: 'stomp', stats: ls });
    }
  }

  if (m.charge && !isUsedThisTurn(m.charge) && !isUsesDepleted(m.charge)) {
    const s = m.charge.stats || {};
    if (dist > 1 && m.energy >= getEnergyCost(s)) {
      const stepSign = o.cell > m.cell ? 1 : -1;
      const dest = o.cell - stepSign;
      if (dest >= 0 && dest <= MAX_CELL && dest !== m.cell) {
        actions.push({ type: 'charge', cell: dest });
      }
    }
  }

  if (m.hook && !isUsedThisTurn(m.hook) && !isUsesDepleted(m.hook)) {
    const s = m.hook.stats || {};
    const [rMin, rMax] = getRange(s);
    if (dist >= rMin && dist <= rMax && dist > 1 && m.energy >= getEnergyCost(s)) {
      const stepSign = o.cell > m.cell ? 1 : -1;
      const pullCell = m.cell + stepSign;
      if (pullCell >= 0 && pullCell <= MAX_CELL) {
        actions.push({ type: 'hook', cell: pullCell });
      }
    }
  }

  if (m.teleporter && !isUsedThisTurn(m.teleporter) && !isUsesDepleted(m.teleporter)) {
    if (m.energy >= getEnergyCost(m.teleporter.stats)) {
      for (let c = 0; c <= MAX_CELL; c++) {
        if (c !== m.cell && c !== o.cell) {
          actions.push({ type: 'teleport', targetCell: c, cell: c });
        }
      }
    }
  }

  actions.push({ type: 'cooldown' });
  actions.push({ type: 'skip' });
  return actions;
}

function normalizeActType(t) {
  if (t === 'coolDown' || t === 'cool') { return 'cooldown'; }
  if (t === 'teleporter') { return 'teleport'; }
  if (t === 'droneToggle') { return 'drone'; }
  if (t === 'move') { return 'walk'; }
  return t;
}

function applySimAction(sim, side, act) {
  const next = {
    player: cloneMech(sim.player),
    enemy: cloneMech(sim.enemy),
  };
  const m = next[side];
  const o = next[side === 'player' ? 'enemy' : 'player'];
  const signToEnemy = o.cell >= m.cell ? 1 : -1;
  const type = normalizeActType(act?.type);

  if (!act || type === 'skip' || type === 'pass') {
    m.ap = 0;
    return next;
  }

  if (type === 'cooldown') {
    m.heat = Math.max(0, m.heat - m.heatCooling);
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (type === 'drone') {
    if (m.drone) {
      m.drone.active = act.active !== undefined ? Boolean(act.active) : !m.drone.active;
    }
    return next;
  }

  if (type === 'walk' || type === 'jump' || type === 'teleport') {
    if (type === 'walk') {
      const dir = act.dir < 0 ? -1 : 1;
      let c = m.cell;
      for (let i = 0; i < (m.walk || 1); i++) {
        const n = c + dir;
        if (n < 0 || n > MAX_CELL || n === o.cell) { break; }
        c = n;
      }
      m.cell = c;
    } else if (type === 'jump') {
      const t = act.targetCell ?? act.cell;
      if (typeof t === 'number') {
        m.cell = clamp(t, 0, MAX_CELL);
      } else {
        const dir = act.dir < 0 ? -1 : 1;
        let dest = clamp(m.cell + dir * (m.jump || 2), 0, MAX_CELL);
        if (dest === o.cell) {
          const over = dest + dir;
          dest = over >= 0 && over <= MAX_CELL ? over : dest - dir;
        }
        m.cell = dest;
      }
    } else if (type === 'teleport') {
      if (m.teleporter) {
        const s = m.teleporter.stats || {};
        m.energy = Math.max(0, m.energy - getEnergyCost(s));
        m.heat += getHeatCost(s);
        m.teleporter.usedThisTurn = true;
        if (m.teleporter.usesLeft > 0) { m.teleporter.usesLeft -= 1; }
      }
      const t = act.targetCell ?? act.cell;
      if (typeof t === 'number') { m.cell = clamp(t, 0, MAX_CELL); }
    }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (type === 'charge') {
    const s = m.charge?.stats || {};
    const dmg = avgVal(s.phyDmg ?? s.damage ?? 0);
    const hit = dmg > 0 ? Math.max(1, dmg - (o.phyRes || 0)) : 0;
    m.energy = Math.max(0, m.energy - getEnergyCost(s));
    m.heat += getHeatCost(s);
    o.hp -= hit;
    m.cell = typeof act.cell === 'number' ? clamp(act.cell, 0, MAX_CELL) : clamp(o.cell - signToEnemy, 0, MAX_CELL);
    if (m.charge) {
      m.charge.usedThisTurn = true;
      if (m.charge.usesLeft > 0) { m.charge.usesLeft -= 1; }
    }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (type === 'hook') {
    const s = m.hook?.stats || {};
    const dmg = avgVal(s.phyDmg ?? s.damage ?? 0);
    const hit = dmg > 0 ? Math.max(1, dmg - (o.phyRes || 0)) : 0;
    m.energy = Math.max(0, m.energy - getEnergyCost(s));
    m.heat += getHeatCost(s);
    o.hp -= hit;
    const pullTo = clamp(m.cell + signToEnemy, 0, MAX_CELL);
    if (pullTo !== m.cell) { o.cell = pullTo; }
    if (m.hook) {
      m.hook.usedThisTurn = true;
      if (m.hook.usesLeft > 0) { m.hook.usesLeft -= 1; }
    }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (type === 'stomp') {
    const s = act.stats || act.weapon?.stats || m.legs?.stats || {};
    const impact = estimateWeaponImpact(m, o, s);
    m.energy = Math.max(0, m.energy - impact.eCost);
    m.heat += impact.hCost;
    m.hp -= impact.backfire;
    o.hp -= impact.hpDamage;
    const push = Number(s.push ?? 0);
    if (push > 0) { o.cell = clamp(o.cell + signToEnemy * push, 0, MAX_CELL); }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (type === 'weapon') {
    const w = (m.weapons || []).find((x) => x.slot === (act.slot || act.weapon?.slot)) || act.weapon;
    if (w) {
      const s = w.stats || {};
      const impact = estimateWeaponImpact(m, o, s);
      m.energy = Math.max(0, m.energy - impact.eCost);
      m.heat += impact.hCost;
      m.hp -= impact.backfire;
      o.hp -= impact.hpDamage;
      o.energy = Math.max(0, o.energy - impact.eneDmg);
      o.heat += impact.heaDmg;
      o.phyRes -= avgVal(s.phyResDmg);
      o.expRes -= avgVal(s.expResDmg);
      o.eleRes -= avgVal(s.eleResDmg);

      const push = Number(s.push ?? 0);
      const pull = Number(s.pull ?? 0);
      const adv = Number(s.advance ?? 0);
      const ret = Number(s.retreat ?? s.recoil ?? 0);

      if (push > 0) { o.cell = clamp(o.cell + signToEnemy * push, 0, MAX_CELL); }
      if (pull > 0) {
        const dest = clamp(o.cell - signToEnemy * pull, 0, MAX_CELL);
        o.cell = dest === m.cell ? clamp(m.cell + signToEnemy, 0, MAX_CELL) : dest;
      }
      if (adv > 0) {
        let dest = clamp(m.cell + signToEnemy * adv, 0, MAX_CELL);
        if (dest === o.cell) { dest = clamp(o.cell - signToEnemy, 0, MAX_CELL); }
        m.cell = dest;
      }
      if (ret > 0) {
        let dest = clamp(m.cell - signToEnemy * ret, 0, MAX_CELL);
        if (dest === o.cell) { dest = clamp(m.cell - signToEnemy, 0, MAX_CELL); }
        m.cell = dest;
      }

      w.usedThisTurn = true;
      if (w.usesLeft > 0) { w.usesLeft -= 1; }
    }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  return next;
}

// ---------- State evaluation ----------
function evaluateState(sim, side, threatWeight = 0.5) {
  const m = sim[side];
  const o = sim[side === 'player' ? 'enemy' : 'player'];

  if (o.hp <= 0) { return 50000 - (m.hp <= 0 ? 1000 : 0); }
  if (m.hp <= 0) { return -50000; }

  let score = 0;
  score += (m.hp - o.hp) * 1.1;
  score += (m.hp / Math.max(1, m.hpMax) - o.hp / Math.max(1, o.hpMax)) * 120;

  const myExcessHeat = Math.max(0, m.heat - m.heatMax);
  if (myExcessHeat > 0) {
    const shutdownRisk = m.heat - m.heatCooling > m.heatMax;
    score -= shutdownRisk ? 260 : 120;
    score -= myExcessHeat * 1.5;
  } else if (m.heatMax > 0) {
    const ratio = m.heat / m.heatMax;
    if (ratio > 0.75) { score -= (ratio - 0.75) * 90; }
  }

  const enemyExcessHeat = Math.max(0, o.heat - o.heatMax);
  if (enemyExcessHeat > 0) {
    const enemyShutdown = o.heat - o.heatCooling > o.heatMax;
    score += enemyShutdown ? 240 : 110;
    score += enemyExcessHeat * 1.4;
  }

  if (m.energyMax > 0) {
    const eRatio = m.energy / m.energyMax;
    if (eRatio < 0.2) { score -= (0.2 - eRatio) * 120; }
  }
  if (o.energyMax > 0 && o.energy <= 10) {
    score += 75;
  }

  score -= (o.phyRes + o.expRes + o.eleRes) * 1.5;

  const dist = Math.abs(m.cell - o.cell);
  const pref = getPreferredDistanceRange(m);
  if (dist >= pref.min && dist <= pref.max) {
    score += 40;
  } else {
    const distOff = dist < pref.min ? (pref.min - dist) : (dist - pref.max);
    score -= distOff * 22;
  }
  score += countWeaponsInRange(m, dist, true) * 24;

  if (m.drone) {
    const ds = m.drone.stats || {};
    const [rMin, rMax] = getRange(ds);
    const eCost = getEnergyCost(ds);
    const hCost = getHeatCost(ds);
    const inRange = dist >= rMin && dist <= rMax;
    const canAfford = m.energy >= eCost && (m.heat + hCost <= m.heatMax + m.heatCooling);
    if (m.drone.active) {
      score += (inRange && canAfford) ? 35 : -25;
    }
  }

  if (threatWeight > 0) {
    let bestEnemyDmg = 0;
    for (const ew of o.weapons || []) {
      if (!ew || isUsesDepleted(ew)) { continue; }
      const [rMin, rMax] = getRange(ew.stats);
      if (dist >= rMin && dist <= rMax) {
        const imp = estimateWeaponImpact(o, m, ew.stats);
        if (imp.hpDamage > bestEnemyDmg) { bestEnemyDmg = imp.hpDamage; }
      }
    }
    score -= bestEnemyDmg * 0.45 * threatWeight;
  }

  return score;
}

function scoreSingleAction(sim, side, act, cfg) {
  const type = normalizeActType(act?.type);
  if (type === 'skip' || type === 'pass') {
    return -15;
  }

  if (type === 'drone') {
    const m = sim[side];
    const o = sim[side === 'player' ? 'enemy' : 'player'];
    if (!m.drone) { return -999; }
    const ds = m.drone.stats || {};
    const dist = Math.abs(m.cell - o.cell);
    const [rMin, rMax] = getRange(ds);
    const eCost = getEnergyCost(ds);
    const hCost = getHeatCost(ds);
    const hpCost = Number(ds.hpCost ?? 0);
    const bf = Number(ds.backfire ?? 0);
    const wantActive = act.active !== undefined ? Boolean(act.active) : !m.drone.active;

    const useful = dist >= rMin && dist <= rMax
      && m.energy >= eCost
      && m.hp > hpCost + bf + 15
      && (m.heat + hCost <= m.heatMax + Math.floor(m.heatCooling * 0.5));

    if (wantActive) { return useful ? 55 : -80; }
    return !useful ? 35 : -80;
  }

  const next = applySimAction(sim, side, act);
  let score = evaluateState(next, side, cfg.threatWeight);

  const m = sim[side];
  const o = sim[side === 'player' ? 'enemy' : 'player'];
  const beforeDist = Math.abs(m.cell - o.cell);

  if (type === 'cooldown') {
    if (m.heat <= m.heatMax * 0.45) { score -= 85; }
    else if (m.heat > m.heatMax) { score += 110; }
  }

  if (type === 'walk' || type === 'jump' || type === 'teleport') {
    const afterDist = Math.abs(next[side].cell - next[side === 'player' ? 'enemy' : 'player'].cell);
    const beforeAvail = countWeaponsInRange(m, beforeDist, true);
    const afterAvail = countWeaponsInRange(next[side], afterDist, true);
    if (afterAvail > beforeAvail) { score += 32; }
    if (type === 'teleport') { score -= 25; }
  }

  if (type === 'weapon' || type === 'stomp' || type === 'charge' || type === 'hook') {
    score += 18;
  }

  return score;
}

// ---------- Public API ----------
export function nextAction(battle, side = 'enemy', level = 3) {
  if (!battle || !battle.state || battle.state.over || battle.state.turn !== side) {
    return { type: 'skip' };
  }

  const m = battle.getMech(side);
  if (!m || m.ap <= 0 || m.hp <= 0 || m.shutdown) {
    return { type: 'skip' };
  }

  const rawActions = typeof battle.getAvailableActions === 'function'
    ? battle.getAvailableActions(side)
    : [];

  if (!Array.isArray(rawActions) || rawActions.length === 0) {
    return { type: 'skip' };
  }

  const allowDroneToggle = !wasDroneToggledThisTurn(battle, side);
  const candidates = allowDroneToggle
    ? rawActions
    : rawActions.filter((a) => normalizeActType(a.type) !== 'drone');

  if (candidates.length === 0) {
    return { type: 'skip' };
  }

  const lv = clamp(Math.round(Number(level) || 3), 1, AI_LEVELS.length);
  const cfg = AI_LEVELS[lv - 1] || AI_LEVELS[2];
  const sim = createSimState(battle);

  if (cfg.randomChance > 0 && Math.random() < cfg.randomChance) {
    const nonSkip = candidates.filter((a) => normalizeActType(a.type) !== 'skip');
    if (nonSkip.length > 0) {
      const pick = nonSkip[Math.floor(Math.random() * nonSkip.length)];
      if (normalizeActType(pick.type) === 'drone') { markDroneToggled(battle, side); }
      return pick;
    }
  }

  const baseEval = evaluateState(sim, side, cfg.threatWeight);
  let bestAct = candidates.find((a) => normalizeActType(a.type) === 'skip') || candidates[0];
  let bestScore = -Infinity;

  for (const act of candidates) {
    const type = normalizeActType(act.type);
    let score = scoreSingleAction(sim, side, act, cfg);

    if (cfg.depth >= 2 && m.ap >= 2 && type !== 'skip' && type !== 'cooldown' && type !== 'drone') {
      const simAfter1 = applySimAction(sim, side, act);
      const oSide = side === 'player' ? 'enemy' : 'player';
      if (simAfter1[oSide].hp > 0 && simAfter1[side].ap > 0) {
        const followUps = getSimActions(simAfter1, side);
        let bestFollow = -Infinity;
        for (const act2 of followUps) {
          const s2 = scoreSingleAction(simAfter1, side, act2, cfg);
          if (s2 > bestFollow) { bestFollow = s2; }
        }
        if (Number.isFinite(bestFollow)) {
          score = score * 0.35 + bestFollow * 0.65;
        }
      }
    }

    if (cfg.noise > 0) {
      score += (Math.random() * 2 - 1) * cfg.noise;
    }

    if (type === 'skip') {
      score = baseEval - 8;
    }

    if (score > bestScore) {
      bestScore = score;
      bestAct = act;
    }
  }

  if (bestAct && normalizeActType(bestAct.type) === 'drone') {
    markDroneToggled(battle, side);
  }

  return bestAct || { type: 'skip' };
}

export function AI_VERIFY() {
  const mockPlayer = {
    side: 'player', cell: 5, ap: 0, hp: 500, hpMax: 500,
    energy: 200, energyMax: 200, energyRegen: 40,
    heat: 20, heatMax: 200, heatCooling: 40,
    phyRes: 10, expRes: 10, eleRes: 10,
    weapons: [], drone: null, charge: null, hook: null, teleporter: null,
  };
  const mockEnemy = {
    side: 'enemy', cell: 3, ap: 2, hp: 500, hpMax: 500,
    energy: 200, energyMax: 200, energyRegen: 40,
    heat: 20, heatMax: 200, heatCooling: 40,
    phyRes: 10, expRes: 10, eleRes: 10,
    weapons: [{
      slot: 'top1', usesLeft: 5, usedThisTurn: false,
      stats: { range: [1, 4], phyDmg: [80, 100], eneCost: 20, heaCost: 20 },
    }],
    drone: null, charge: null, hook: null, teleporter: null,
  };
  const mockBattle = {
    state: { turn: 'enemy', turnNumber: 1, over: false },
    getMech: (s) => (s === 'player' ? mockPlayer : mockEnemy),
    getEnemy: (s) => (s === 'player' ? mockEnemy : mockPlayer),
    getDistance: () => Math.abs(mockPlayer.cell - mockEnemy.cell),
    getAvailableActions: () => [
      { type: 'walk', dir: 1 },
      { type: 'weapon', weapon: mockEnemy.weapons[0] },
      { type: 'cooldown' },
      { type: 'skip' },
    ],
  };

  const act = nextAction(mockBattle, 'enemy', 5);
  return {
    ok: Boolean(act && act.type === 'weapon') && Array.isArray(AI_LEVELS) && AI_LEVELS.length === 5,
    chosen: act?.type || null,
    levels: AI_LEVELS.length,
  };
}
