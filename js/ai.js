// ============ Super Mechs Web — js/ai.js ============
// Tactical AI for Battle v3 (compatible with js/battle.js).
// Supports 5 difficulty levels, lightweight 1-2 AP lookahead simulation,
// drone toggle loop protection, and all action types (including stomp).

import { ARENA } from './config.js';

export const AI_LEVELS = {
  1: { name: 'Новичок',  noise: 45, depth: 1, threatWeight: 0.0, randomChance: 0.45 },
  2: { name: 'Боец',     noise: 18, depth: 1, threatWeight: 0.15, randomChance: 0.15 },
  3: { name: 'Тактик',   noise: 6,  depth: 1, threatWeight: 0.45, randomChance: 0.0 },
  4: { name: 'Ветеран',  noise: 2,  depth: 2, threatWeight: 0.75, randomChance: 0.0 },
  5: { name: 'Мастер',   noise: 0,  depth: 2, threatWeight: 1.0,  randomChance: 0.0 },
};

const MAX_CELL = (ARENA?.CELL_COUNT || 10) - 1;
const droneToggledTurns = new WeakMap();

// ---------- Helpers ----------
function clamp(v, min, max) {
  return Math.max(min, Math.min(max, v));
}

function avgVal(val) {
  if (Array.isArray(val)) {
    return ((Number(val[0]) || 0) + (Number(val[1]) || 0)) * 0.5;
  }
  return Number(val) || 0;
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
    weapons: Array.isArray(m.weapons)
      ? m.weapons.map((w) => ({
          ...w,
          stats: w.stats || {},
        }))
      : [],
    drone: m.drone ? { ...m.drone, stats: m.drone.stats || {} } : null,
    charge: m.charge ? { ...m.charge, stats: m.charge.stats || {} } : null,
    hook: m.hook ? { ...m.hook, stats: m.hook.stats || {} } : null,
    teleporter: m.teleporter ? { ...m.teleporter, stats: m.teleporter.stats || {} } : null,
    legs: m.legs ? { ...m.legs, stats: m.legs.stats || {} } : null,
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

// Compute best distance bounds from active offensive weapons
function getPreferredDistanceRange(me) {
  const mins = [];
  const maxs = [];
  for (const w of me.weapons || []) {
    if (!w) { continue; }
    if (w.uses !== null && w.uses !== undefined && w.uses <= 0) { continue; }
    const rMin = Number(w.rangeMin ?? w.stats?.range?.[0] ?? 1);
    const rMax = Number(w.rangeMax ?? w.stats?.range?.[1] ?? 1);
    mins.push(rMin);
    maxs.push(rMax);
  }
  if (mins.length === 0) {
    return { min: 1, max: 3 };
  }
  // Median-like sweet spot covering most weapons
  mins.sort((a, b) => a - b);
  maxs.sort((a, b) => a - b);
  const mid = Math.floor(mins.length / 2);
  return { min: mins[mid], max: maxs[mid] };
}

function countWeaponsInRange(me, dist, checkResources = true) {
  let count = 0;
  for (const w of me.weapons || []) {
    if (!w || w.firedThisTurn) { continue; }
    if (w.uses !== null && w.uses !== undefined && w.uses <= 0) { continue; }
    if (w.jumpRequired && dist < 1) { continue; }
    const rMin = Number(w.rangeMin ?? w.stats?.range?.[0] ?? 1);
    const rMax = Number(w.rangeMax ?? w.stats?.range?.[1] ?? 1);
    if (dist < rMin || dist > rMax) { continue; }
    if (checkResources) {
      const eCost = Number(w.energyCost ?? w.stats?.energyCost ?? 0);
      const hpCost = Number(w.hpCost ?? w.stats?.hpCost ?? 0);
      const bf = Number(w.backfire ?? w.stats?.backfire ?? 0);
      if (me.energy < eCost) { continue; }
      if (hpCost > 0 && me.hp <= hpCost) { continue; }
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

  const hpDamage = phyHit + expHit + eleHit + eneOverflow;
  const backfire = avgVal(s.backfire) + avgVal(s.hpCost);
  const eCost = avgVal(s.energyCost);
  const hCost = avgVal(s.heatCost);
  const resShred = avgVal(s.phyResDmg) + avgVal(s.expResDmg) + avgVal(s.eleResDmg);
  const capDmg = avgVal(s.eneCapDmg) + avgVal(s.heaCapDmg);

  return {
    hpDamage,
    eneDmg,
    heaDmg,
    backfire,
    eCost,
    hCost,
    resShred,
    capDmg,
  };
}

// ---------- Lightweight state simulator ----------
function getSimActions(sim, side) {
  const m = sim[side];
  const o = sim[side === 'player' ? 'enemy' : 'player'];
  if (!m || !o || m.ap <= 0 || m.hp <= 0 || o.hp <= 0) {
    return [];
  }

  const dist = Math.abs(m.cell - o.cell);
  const actions = [];

  for (const dir of [-1, 1]) {
    const wc = m.cell + dir;
    if (wc >= 0 && wc <= MAX_CELL && wc !== o.cell) {
      actions.push({ type: 'walk', dir, cell: wc });
    }
    const jc = m.cell + dir * 2;
    if (jc >= 0 && jc <= MAX_CELL && jc !== o.cell) {
      actions.push({ type: 'jump', dir, cell: jc });
    }
  }

  for (const w of m.weapons || []) {
    if (!w || w.firedThisTurn) { continue; }
    if (w.uses !== null && w.uses !== undefined && w.uses <= 0) { continue; }
    const rMin = Number(w.rangeMin ?? w.stats?.range?.[0] ?? 1);
    const rMax = Number(w.rangeMax ?? w.stats?.range?.[1] ?? 1);
    if (dist < rMin || dist > rMax) { continue; }
    const eCost = Number(w.energyCost ?? w.stats?.energyCost ?? 0);
    const hpCost = Number(w.hpCost ?? w.stats?.hpCost ?? 0);
    const bf = Number(w.backfire ?? w.stats?.backfire ?? 0);
    if (m.energy < eCost) { continue; }
    if (hpCost > 0 && m.hp <= hpCost) { continue; }
    if (bf > 0 && m.hp <= bf) { continue; }
    actions.push({ type: 'weapon', weapon: w, slot: w.slot });
  }

  if (m.charge && !m.charge.firedThisTurn && (m.charge.uses === null || m.charge.uses > 0)) {
    const s = m.charge.stats || {};
    const rMin = Number(s.range?.[0] ?? 2);
    const rMax = Number(s.range?.[1] ?? 4);
    const eCost = Number(s.energyCost ?? 0);
    const stepSign = o.cell > m.cell ? 1 : -1;
    const dest = o.cell - stepSign;
    if (dist >= rMin && dist <= rMax && m.energy >= eCost && dest >= 0 && dest <= MAX_CELL && dest !== m.cell) {
      actions.push({ type: 'charge', cell: dest });
    }
  }

  if (m.hook && !m.hook.firedThisTurn && (m.hook.uses === null || m.hook.uses > 0)) {
    const s = m.hook.stats || {};
    const rMin = Number(s.range?.[0] ?? 2);
    const rMax = Number(s.range?.[1] ?? 5);
    const eCost = Number(s.energyCost ?? 0);
    const stepSign = o.cell > m.cell ? 1 : -1;
    const pullCell = m.cell + stepSign;
    if (dist >= rMin && dist <= rMax && m.energy >= eCost && pullCell >= 0 && pullCell <= MAX_CELL) {
      actions.push({ type: 'hook', cell: pullCell });
    }
  }

  if (m.teleporter && !m.teleporter.firedThisTurn && (m.teleporter.uses === null || m.teleporter.uses > 0)) {
    const s = m.teleporter.stats || {};
    const eCost = Number(s.energyCost ?? 0);
    if (m.energy >= eCost) {
      const rMin = Number(s.range?.[0] ?? 1);
      const rMax = Number(s.range?.[1] ?? 9);
      for (let c = 0; c <= MAX_CELL; c++) {
        if (c === m.cell || c === o.cell) { continue; }
        const d = Math.abs(c - m.cell);
        if (d >= rMin && d <= rMax) {
          actions.push({ type: 'teleporter', cell: c });
        }
      }
    }
  }

  actions.push({ type: 'coolDown' });
  actions.push({ type: 'skip' });
  return actions;
}

function applySimAction(sim, side, act) {
  const next = {
    player: cloneMech(sim.player),
    enemy: cloneMech(sim.enemy),
  };
  const m = next[side];
  const o = next[side === 'player' ? 'enemy' : 'player'];
  const signToEnemy = o.cell >= m.cell ? 1 : -1;

  if (!act || act.type === 'skip') {
    m.ap = 0;
    return next;
  }

  if (act.type === 'coolDown') {
    m.heat = Math.max(0, m.heat - m.heatCooling);
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (act.type === 'droneToggle') {
    if (m.drone) {
      m.drone.active = act.active !== undefined ? Boolean(act.active) : !m.drone.active;
    }
    return next;
  }

  if (act.type === 'walk' || act.type === 'jump' || act.type === 'teleporter') {
    if (act.type === 'teleporter' && m.teleporter) {
      const s = m.teleporter.stats || {};
      m.energy = Math.max(0, m.energy - (Number(s.energyCost) || 0));
      m.heat += Number(s.heatCost) || 0;
      m.teleporter.firedThisTurn = true;
      if (m.teleporter.uses !== null && m.teleporter.uses !== undefined) {
        m.teleporter.uses = Math.max(0, m.teleporter.uses - 1);
      }
    }
    if (typeof act.cell === 'number') {
      m.cell = clamp(act.cell, 0, MAX_CELL);
    }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (act.type === 'charge') {
    const s = m.charge?.stats || {};
    const dmg = avgVal(s.phyDmg ?? s.damage ?? 0);
    const hit = dmg > 0 ? Math.max(1, dmg - (o.phyRes || 0)) : 0;
    m.energy = Math.max(0, m.energy - (Number(s.energyCost) || 0));
    m.heat += Number(s.heatCost) || 0;
    o.hp -= hit;
    if (typeof act.cell === 'number') {
      m.cell = clamp(act.cell, 0, MAX_CELL);
    }
    if (m.charge) {
      m.charge.firedThisTurn = true;
      if (m.charge.uses !== null && m.charge.uses !== undefined) {
        m.charge.uses = Math.max(0, m.charge.uses - 1);
      }
    }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (act.type === 'hook') {
    const s = m.hook?.stats || {};
    const dmg = avgVal(s.phyDmg ?? s.damage ?? 0);
    const hit = dmg > 0 ? Math.max(1, dmg - (o.phyRes || 0)) : 0;
    m.energy = Math.max(0, m.energy - (Number(s.energyCost) || 0));
    m.heat += Number(s.heatCost) || 0;
    o.hp -= hit;
    if (typeof act.cell === 'number') {
      o.cell = clamp(act.cell, 0, MAX_CELL);
    }
    if (m.hook) {
      m.hook.firedThisTurn = true;
      if (m.hook.uses !== null && m.hook.uses !== undefined) {
        m.hook.uses = Math.max(0, m.hook.uses - 1);
      }
    }
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (act.type === 'stomp') {
    const s = act.weapon?.stats || act.stats || m.legs?.stats || {};
    const impact = estimateWeaponImpact(m, o, s);
    m.energy = Math.max(0, m.energy - impact.eCost);
    m.heat += impact.hCost;
    m.hp -= impact.backfire;
    o.hp -= impact.hpDamage;
    m.ap = Math.max(0, m.ap - 1);
    return next;
  }

  if (act.type === 'weapon') {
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

      const push = Number(w.push ?? s.push ?? 0);
      const pull = Number(w.pull ?? s.pull ?? 0);
      const adv = Number(w.advance ?? s.advance ?? 0);
      const ret = Number(w.retreat ?? s.retreat ?? 0);

      if (push > 0) {
        o.cell = clamp(o.cell + signToEnemy * push, 0, MAX_CELL);
      }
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

      w.firedThisTurn = true;
      if (w.uses !== null && w.uses !== undefined) {
        w.uses = Math.max(0, w.uses - 1);
      }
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
  // HP advantage
  score += (m.hp - o.hp) * 1.1;
  score += (m.hp / Math.max(1, m.hpMax) - o.hp / Math.max(1, o.hpMax)) * 120;

  // Heat & Shutdown risk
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

  // Energy advantage & Energy Break pressure
  if (m.energyMax > 0) {
    const eRatio = m.energy / m.energyMax;
    if (eRatio < 0.2) { score -= (0.2 - eRatio) * 120; }
  }
  if (o.energyMax > 0 && o.energy <= 10) {
    score += 75;
  }

  // Resist shred bonus
  score -= (o.phyRes + o.expRes + o.eleRes) * 1.5;

  // Positional value
  const dist = Math.abs(m.cell - o.cell);
  const pref = getPreferredDistanceRange(m);
  if (dist >= pref.min && dist <= pref.max) {
    score += 40;
  } else {
    const distOff = dist < pref.min ? (pref.min - dist) : (dist - pref.max);
    score -= distOff * 22;
  }
  score += countWeaponsInRange(m, dist, true) * 24;

  // Drone value
  if (m.drone) {
    const ds = m.drone.stats || {};
    const rMin = Number(ds.range?.[0] ?? 1);
    const rMax = Number(ds.range?.[1] ?? 9);
    const eCost = Number(ds.energyCost ?? 0);
    const hCost = Number(ds.heatCost ?? 0);
    const inRange = dist >= rMin && dist <= rMax;
    const canAfford = m.energy >= eCost && (m.heat + hCost <= m.heatMax + m.heatCooling);
    if (m.drone.active) {
      score += (inRange && canAfford) ? 35 : -25;
    }
  }

  // Opponent next-turn threat (for levels 3..5)
  if (threatWeight > 0) {
    let bestEnemyDmg = 0;
    for (const ew of o.weapons || []) {
      if (!ew) { continue; }
      if (ew.uses !== null && ew.uses !== undefined && ew.uses <= 0) { continue; }
      const rMin = Number(ew.rangeMin ?? ew.stats?.range?.[0] ?? 1);
      const rMax = Number(ew.rangeMax ?? ew.stats?.range?.[1] ?? 1);
      if (dist >= rMin && dist <= rMax) {
        const imp = estimateWeaponImpact(o, m, ew.stats);
        if (imp.hpDamage > bestEnemyDmg) {
          bestEnemyDmg = imp.hpDamage;
        }
      }
    }
    score -= bestEnemyDmg * 0.45 * threatWeight;
  }

  return score;
}

function scoreSingleAction(sim, side, act, cfg) {
  if (act.type === 'skip') {
    return -15;
  }

  if (act.type === 'droneToggle') {
    const m = sim[side];
    const o = sim[side === 'player' ? 'enemy' : 'player'];
    if (!m.drone) { return -999; }
    const ds = m.drone.stats || {};
    const dist = Math.abs(m.cell - o.cell);
    const rMin = Number(ds.range?.[0] ?? 1);
    const rMax = Number(ds.range?.[1] ?? 9);
    const eCost = Number(ds.energyCost ?? 0);
    const hCost = Number(ds.heatCost ?? 0);
    const hpCost = Number(ds.hpCost ?? 0);
    const bf = Number(ds.backfire ?? 0);
    const wantActive = Boolean(act.active);

    const useful = dist >= rMin && dist <= rMax
      && m.energy >= eCost
      && m.hp > hpCost + bf + 15
      && (m.heat + hCost <= m.heatMax + Math.floor(m.heatCooling * 0.5));

    // Strict hysteresis so ON and OFF never oscillate
    if (wantActive) {
      return useful ? 55 : -80;
    }
    return !useful ? 35 : -80;
  }

  const next = applySimAction(sim, side, act);
  let score = evaluateState(next, side, cfg.threatWeight);

  // Small situational nudges
  const m = sim[side];
  const o = sim[side === 'player' ? 'enemy' : 'player'];
  const beforeDist = Math.abs(m.cell - o.cell);

  if (act.type === 'coolDown') {
    if (m.heat <= m.heatMax * 0.45) {
      score -= 85;
    } else if (m.heat > m.heatMax) {
      score += 110;
    }
  }

  if (act.type === 'walk' || act.type === 'jump' || act.type === 'teleporter') {
    const afterDist = Math.abs(next[side].cell - next[side === 'player' ? 'enemy' : 'player'].cell);
    const beforeAvail = countWeaponsInRange(m, beforeDist, true);
    const afterAvail = countWeaponsInRange(next[side], afterDist, true);
    if (afterAvail > beforeAvail) {
      score += 32;
    }
    if (act.type === 'teleporter') {
      // Save single-use teleporter unless gaining big positional or kill advantage
      score -= 25;
    }
  }

  if (act.type === 'weapon' || act.type === 'stomp' || act.type === 'charge' || act.type === 'hook') {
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
  if (!m || m.ap <= 0 || m.hp <= 0) {
    return { type: 'skip' };
  }

  const rawActions = typeof battle.getAvailableActions === 'function'
    ? battle.getAvailableActions(side)
    : [];

  if (!Array.isArray(rawActions) || rawActions.length === 0) {
    return { type: 'skip' };
  }

  // Prevent infinite loop on 0-AP droneToggle
  const allowDroneToggle = !wasDroneToggledThisTurn(battle, side);
  const candidates = allowDroneToggle
    ? rawActions
    : rawActions.filter((a) => a.type !== 'droneToggle');

  if (candidates.length === 0) {
    return { type: 'skip' };
  }

  const cfg = AI_LEVELS[clamp(Number(level) || 3, 1, 5)] || AI_LEVELS[3];
  const sim = createSimState(battle);

  // Level 1 occasional random non-skip pick
  if (cfg.randomChance > 0 && Math.random() < cfg.randomChance) {
    const nonSkip = candidates.filter((a) => a.type !== 'skip');
    if (nonSkip.length > 0) {
      const pick = nonSkip[Math.floor(Math.random() * nonSkip.length)];
      if (pick.type === 'droneToggle') { markDroneToggled(battle, side); }
      return pick;
    }
  }

  const baseEval = evaluateState(sim, side, cfg.threatWeight);
  let bestAct = candidates.find((a) => a.type === 'skip') || candidates[0];
  let bestScore = -Infinity;

  for (const act of candidates) {
    let score = scoreSingleAction(sim, side, act, cfg);

    // 2-AP lookahead for Veteran (4) and Master (5)
    if (cfg.depth >= 2 && m.ap >= 2 && act.type !== 'skip' && act.type !== 'coolDown' && act.type !== 'droneToggle') {
      const simAfter1 = applySimAction(sim, side, act);
      const oSide = side === 'player' ? 'enemy' : 'player';
      if (simAfter1[oSide].hp > 0 && simAfter1[side].ap > 0) {
        const followUps = getSimActions(simAfter1, side);
        let bestFollow = -Infinity;
        for (const act2 of followUps) {
          const s2 = scoreSingleAction(simAfter1, side, act2, cfg);
          if (s2 > bestFollow) {
            bestFollow = s2;
          }
        }
        if (Number.isFinite(bestFollow)) {
          score = score * 0.35 + bestFollow * 0.65;
        }
      }
    }

    if (cfg.noise > 0) {
      score += (Math.random() * 2 - 1) * cfg.noise;
    }

    // Do not take strictly harmful moves over skip when nothing helps
    if (act.type === 'skip') {
      score = baseEval - 8;
    }

    if (score > bestScore) {
      bestScore = score;
      bestAct = act;
    }
  }

  if (bestAct && bestAct.type === 'droneToggle') {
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
      slot: 'top1', name: 'TestCannon', rangeMin: 1, rangeMax: 4,
      phyDmg: [80, 100], energyCost: 20, heatCost: 20, uses: 5, firedThisTurn: false,
      stats: { range: [1, 4], phyDmg: [80, 100], energyCost: 20, heatCost: 20 },
    }],
    drone: null, charge: null, hook: null, teleporter: null,
  };
  const mockBattle = {
    state: { turn: 'enemy', turnNumber: 1, over: false },
    getMech: (s) => (s === 'player' ? mockPlayer : mockEnemy),
    getEnemy: (s) => (s === 'player' ? mockEnemy : mockPlayer),
    getDistance: () => Math.abs(mockPlayer.cell - mockEnemy.cell),
    getAvailableActions: () => [
      { type: 'walk', dir: 1, cell: 4 },
      { type: 'weapon', weapon: mockEnemy.weapons[0], slot: 'top1' },
      { type: 'coolDown' },
      { type: 'skip' },
    ],
  };

  const act = nextAction(mockBattle, 'enemy', 5);
  return {
    ok: Boolean(act && act.type === 'weapon'),
    chosen: act?.type || null,
    levels: Object.keys(AI_LEVELS).length,
  };
}
