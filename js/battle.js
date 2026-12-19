// ============ Super Mechs Web — js/battle.js (Stage 0 + Stage 1 Complete Sync) ============
// Пошаговый бой по BMScreenBattle.as, BMBattleManager.as, BMScreenBattleInterfaceTop.as,
// BMScreenBattleInterfaceBottom.as, BMScreenBattleOptions.as, BMBattleTimerDisplay.as,
// BMButtonBattle.as, BMMechBattleTooltip.as (сцена 800x480 @ 30 FPS).

import * as AI from './ai.js';
import * as Assets from './assets.js';
import * as Audio from './audio.js';
import {
  ACTION_ICONS,
  ANIM,
  ARENA,
  BATTLE,
  BATTLE_UI,
  SFX,
  STAT_ICONS,
  urlItemImage,
} from './config.js';
import * as Items from './items.js';
import { createRenderer } from './render.js';

const MAX_CELL = ARENA.CELL_COUNT - 1;
const OPTIONS_STORAGE_KEY = 'smw_battle_options_v1';
const PARTICLE_LABELS = ['Выкл.', 'Низк.', 'Средн.', 'Выс.'];

let activeBattle = null;

// ---------- Helpers ----------
function randInt(min, max) {
  const a = Math.min(min, max);
  const b = Math.max(min, max);
  return Math.floor(a + Math.random() * (b - a + 1));
}

function rollStat(val) {
  if (Array.isArray(val)) { return randInt(Number(val[0]) || 0, Number(val[1]) || 0); }
  return Number(val) || 0;
}

function rangeText(val) {
  if (Array.isArray(val)) {
    const a = Number(val[0]) || 0;
    const b = Number(val[1] ?? a) || 0;
    return a === b ? `${a}` : `${a}–${b}`;
  }
  const n = Number(val) || 0;
  return `${n}`;
}

function clamp(v, min, max) {
  return Math.max(min, Math.min(max, v));
}

function fmtNum(n) {
  const v = Math.round(Number(n) || 0);
  return v.toLocaleString('en-US');
}

function loadBattleOptions() {
  const defaults = { speed: 1, breathing: true, particles: 3, autoplay: false };
  try {
    const raw = localStorage.getItem(OPTIONS_STORAGE_KEY);
    if (!raw) { return defaults; }
    const parsed = JSON.parse(raw);
    return {
      speed: parsed.speed === 2 ? 2 : 1,
      breathing: parsed.breathing !== false,
      particles: clamp(Math.round(Number(parsed.particles ?? 3)), 0, 3),
      autoplay: Boolean(parsed.autoplay),
    };
  } catch {
    return defaults;
  }
}

function saveBattleOptions(opts) {
  try {
    localStorage.setItem(OPTIONS_STORAGE_KEY, JSON.stringify({
      speed: opts.speed,
      breathing: opts.breathing,
      particles: opts.particles,
      autoplay: Boolean(opts.autoplay),
    }));
  } catch {}
}

function playSfxSafe(sfxEntry) {
  if (!sfxEntry) { return; }
  const pick = Array.isArray(sfxEntry)
    ? sfxEntry[Math.floor(Math.random() * sfxEntry.length)]
    : sfxEntry;
  if (pick) { Audio.playSfx(pick); }
}

function uiUrl(name, frame = 1) {
  return name && Assets.getUiCatalogEntry(name) ? Assets.resolveAssetUrl('ui', name, frame) : null;
}

function itemUrl(item) {
  if (!item) { return null; }
  if (item.imageUrl) { return item.imageUrl; }
  const byItems = Items.getItemImageUrl(item);
  if (byItems) { return byItems; }
  if (item.name) { return urlItemImage(`${item.name}.png`); }
  return null;
}

function makeUsesObj(item, slot) {
  if (!item) { return null; }
  const stats = item.stats || item;
  const maxUses = typeof stats.uses === 'number' && stats.uses > 0 ? stats.uses : -1;
  return {
    slot,
    name: item.name || slot,
    element: item.element || 'PHYSICAL',
    item,
    stats,
    maxUses,
    usesLeft: maxUses,
    usedThisTurn: false,
  };
}

function getStompStats(legsItem) {
  if (!legsItem) { return null; }
  const s = legsItem.stats || legsItem;
  const dmg = rollStat(s.phyDmg) + rollStat(s.expDmg) + rollStat(s.eleDmg) + rollStat(s.eneDmg) + rollStat(s.heaDmg);
  if (dmg <= 0 && !s.phyDmg && !s.expDmg && !s.eleDmg) { return null; }
  return {
    ...s,
    range: Array.isArray(s.range) ? s.range : [1, 1],
  };
}

function normalizeBattleMech(raw, side, startCell) {
  const stats = raw?.stats || {};
  const items = raw?.items || {};
  const hasStats = raw && (raw.stats || items.legs);
  const walk = hasStats && stats.walk !== undefined ? Math.max(0, Math.round(stats.walk)) : 1;
  const jump = hasStats && stats.jump !== undefined ? Math.max(0, Math.round(stats.jump)) : 2;
  const hpMax = Math.max(1, Math.round(stats.hp || raw?.hp || 400));
  const energyMax = Math.max(0, Math.round(stats.energyMax ?? stats.eneCap ?? raw?.energyMax ?? 0));
  const heatMax = Math.max(10, Math.round(stats.heatMax ?? stats.heaCap ?? raw?.heatMax ?? 150));

  const weapons = [];
  if (Array.isArray(raw?.top)) {
    raw.top.forEach((w, i) => {
      if (w) { weapons.push(makeUsesObj(w, `top${i + 1}`)); }
    });
  }
  if (Array.isArray(raw?.side)) {
    raw.side.forEach((w, i) => {
      if (w) { weapons.push(makeUsesObj(w, `side${i + 1}`)); }
    });
  }
  if (weapons.length === 0 && Array.isArray(raw?.weapons)) {
    raw.weapons.forEach((w, i) => {
      if (w) { weapons.push(makeUsesObj(w, w.slot || `w${i + 1}`)); }
    });
  }

  const droneItem = items.drone || raw?.drone || null;
  const legsItem = items.legs || raw?.legs || null;
  const stompStats = getStompStats(legsItem);

  return {
    side,
    name: raw?.name || (side === 'player' ? 'Игрок' : 'Бот'),
    cell: startCell,
    ap: 0,
    hp: hpMax,
    hpMax,
    energy: energyMax,
    energyMax,
    energyRegen: Math.max(0, Math.round(stats.energyRegen ?? stats.eneReg ?? raw?.energyRegen ?? 0)),
    heat: 0,
    heatMax,
    heatCooling: Math.max(1, Math.round(stats.heatCooling ?? stats.heaCol ?? raw?.heatCooling ?? 20)),
    phyRes: Math.round(stats.resist?.phy ?? stats.phyRes ?? 0),
    expRes: Math.round(stats.resist?.exp ?? stats.expRes ?? 0),
    eleRes: Math.round(stats.resist?.ele ?? stats.eleRes ?? 0),
    walk,
    jump,
    shutdown: false,
    mech: raw || {},
    torso: items.torso || raw?.torso || null,
    legs: legsItem,
    stomp: stompStats ? {
      slot: 'stomp',
      name: `${legsItem?.name || 'Ноги'} (Топот)`,
      element: legsItem?.element || 'PHYSICAL',
      item: legsItem,
      stats: stompStats,
      maxUses: -1,
      usesLeft: -1,
      usedThisTurn: false,
    } : null,
    weapons,
    drone: droneItem ? { ...makeUsesObj(droneItem, 'drone'), active: true } : null,
    charge: makeUsesObj(items.charge || raw?.charge, 'charge'),
    hook: makeUsesObj(items.hook || raw?.hook, 'hook'),
    teleporter: makeUsesObj(items.teleporter || raw?.teleporter, 'teleporter'),
  };
}

function getRangeBounds(stats) {
  const r = stats?.range;
  if (Array.isArray(r)) { return [Number(r[0]) || 0, Number(r[1] ?? r[0]) || 9]; }
  if (typeof r === 'number') { return [r, r]; }
  return [1, 9];
}

function elementColor(el) {
  if (el === 'EXPLOSIVE') { return '#ff7638'; }
  if (el === 'ELECTRIC') { return '#4fc2ff'; }
  if (el === 'COMBINED') { return '#e66eff'; }
  return '#ffcf5c';
}

function elementEffect(el) {
  if (el === 'EXPLOSIVE') { return 'effect_explosionMedium1'; }
  if (el === 'ELECTRIC') { return 'effect_electricity2'; }
  return 'effect_getHitSpark1';
}

// ---------- Battle Engine ----------
export class Battle {
  constructor(cfg = {}) {
    this.cfg = { ...cfg };
    this.arenaId = cfg.arenaId || 1;
    this.aiLevel = cfg.aiLevel || 3;
    this.onEnd = typeof cfg.onEnd === 'function' ? cfg.onEnd : null;
    this.destroyed = false;

    const savedOpts = loadBattleOptions();
    this.speedMultiplier = cfg.speed || savedOpts.speed || 1;
    this.breathingEnabled = savedOpts.breathing !== false;
    this.particlesLevel = savedOpts.particles ?? 3;
    this.autoplay = Boolean(savedOpts.autoplay);

    const positions = ARENA.START_POSITIONS || [[4, 5]];
    const startPair = positions[cfg.startIndex ?? 0] || positions[0] || [4, 5];
    const pCell = cfg.playerCell ?? startPair[0];
    const eCell = cfg.enemyCell ?? startPair[1];

    const playerMech = normalizeBattleMech(cfg.mechA || cfg.player, 'player', pCell);
    const enemyMech = normalizeBattleMech(cfg.mechB || cfg.enemy, 'enemy', eCell);
    if (Array.isArray(cfg.names)) {
      if (cfg.names[0]) { playerMech.name = cfg.names[0]; }
      if (cfg.names[1]) { enemyMech.name = cfg.names[1]; }
    }

    this.state = {
      turn: 'player',
      turnNumber: 1,
      over: false,
      winner: null,
      player: playerMech,
      enemy: enemyMech,
    };

    this.submenu = 'menu'; // 'menu' | 'weapons' | 'movement' | 'specials' | 'teleport'
    this.busy = false;
    this.turnSecondsLeft = BATTLE.TURN_TIMER_SECONDS;
    this.lastTickSoundSec = -1;
    this.turnTimerId = null;
    this.unsubFns = [];
    this.holdTimer = null;
    this.holdTriggered = false;
    this.hoverTick = 0;

    this.dom = this.queryDom();
    this.canvas = this.dom.canvas;
    this.renderer = this.canvas ? createRenderer(this.canvas, {
      arenaId: this.arenaId,
      breathing: this.breathingEnabled,
      particles: this.particlesLevel,
    }) : null;
  }

  queryDom() {
    const q = (id) => document.getElementById(id);
    return {
      canvas: q('battle-canvas'),
      hudPlayer: q('hud-player'),
      hudEnemy: q('hud-enemy'),
      pName: q('hud-player-name'),
      eName: q('hud-enemy-name'),
      pAvatar: q('hud-player-avatar-img'),
      eAvatar: q('hud-enemy-avatar-img'),
      pOverheat: q('hud-player-overheat'),
      eOverheat: q('hud-enemy-overheat'),
      pAp: q('hud-player-ap'),
      eAp: q('hud-enemy-ap'),
      pResists: q('hud-player-resists'),
      eResists: q('hud-enemy-resists'),
      pEnergyRow: q('hud-player-energy-row'),
      eEnergyRow: q('hud-enemy-energy-row'),
      pIconEnergy: q('hud-player-icon-energy'),
      eIconEnergy: q('hud-enemy-icon-energy'),
      pIconHeat: q('hud-player-icon-heat'),
      eIconHeat: q('hud-enemy-icon-heat'),
      turnLabel: q('hud-turn'),
      timer: q('hud-timer'),
      btnZoomIn: q('btn-zoom-in'),
      btnZoomOut: q('btn-zoom-out'),
      btnOptions: q('btn-battle-options'),
      btnLeave: q('btn-leave-battle'),
      banner: q('battle-banner'),
      announcer: q('battle-announcer'),
      errorMsg: q('battle-error'),
      tooltip: q('battle-tooltip'),
      tooltipLeft: q('battle-tooltip-left'),
      tooltipRight: q('battle-tooltip-right'),
      bottom: q('battle-bottom'),
      infoText: q('battle-info-text'),
      buttons: q('battle-buttons'),
      autoplayPanel: q('battle-autoplay-panel'),
      btnAutoplay: q('btn-battle-autoplay'),
      btnSpeed: q('btn-battle-speed'),
      optMusic: q('opt-music-toggle'),
      optSfx: q('opt-sfx-toggle'),
      optBreathing: q('opt-breathing-toggle'),
      optParticlesMinus: q('opt-particles-minus'),
      optParticlesLabel: q('opt-particles-label'),
      optParticlesPlus: q('opt-particles-plus'),
      optSpeed: q('opt-speed-toggle'),
      optSurrender: q('opt-surrender'),
      resultAgain: q('result-again'),
      resultMenu: q('result-menu'),
    };
  }

  getMech(side = 'player') {
    return side === 'enemy' ? this.state.enemy : this.state.player;
  }

  getEnemy(side = 'player') {
    return side === 'enemy' ? this.state.player : this.state.enemy;
  }

  getDistance() {
    return Math.abs(this.state.player.cell - this.state.enemy.cell);
  }

  getWalkTarget(side, dir) {
    const m = this.getMech(side);
    const o = this.getEnemy(side);
    if (!m || !o || m.walk <= 0) { return null; }
    let c = m.cell;
    for (let i = 0; i < m.walk; i++) {
      const n = c + dir;
      if (n < 0 || n > MAX_CELL || n === o.cell) { break; }
      c = n;
    }
    return c !== m.cell ? c : null;
  }

  canWalk(side, dir) {
    const m = this.getMech(side);
    return Boolean(m && m.ap >= 1 && !m.shutdown && m.walk > 0 && this.getWalkTarget(side, dir) !== null);
  }

  getJumpTarget(side, dir) {
    const m = this.getMech(side);
    const o = this.getEnemy(side);
    if (!m || !o || m.jump <= 0) { return null; }
    let dest = clamp(m.cell + dir * m.jump, 0, MAX_CELL);
    if (dest === o.cell) {
      const over = dest + dir;
      dest = over >= 0 && over <= MAX_CELL ? over : dest - dir;
    }
    return dest !== m.cell && dest !== o.cell ? dest : null;
  }

  canJump(side, dir) {
    const m = this.getMech(side);
    return Boolean(m && m.ap >= 1 && !m.shutdown && m.jump > 0 && this.getJumpTarget(side, dir) !== null);
  }

  getStompReason(side) {
    const m = this.getMech(side);
    if (!m || !m.stomp) { return 'noItem'; }
    if (m.ap < 1 || m.shutdown) { return 'noAp'; }
    const s = m.stomp.stats || {};
    const dist = this.getDistance();
    const [rMin, rMax] = getRangeBounds(s);
    if (dist < rMin || dist > rMax) { return 'outOfRange'; }
    const eCost = s.eneCost || 0;
    if (m.energy < eCost) { return 'notEnoughEnergy'; }
    const hpCost = s.hpCost || s.backfire || 0;
    if (hpCost > 0 && m.hp <= hpCost) { return 'notEnoughHP'; }
    return null;
  }

  canStomp(side) {
    return this.getStompReason(side) === null;
  }

  getWeaponBlockReason(side, w) {
    const m = this.getMech(side);
    if (!m || !w) { return 'noItem'; }
    if (w.usesLeft === 0) { return 'usesDepleted'; }
    if (w.usedThisTurn) { return 'alreadyFired'; }
    const s = w.stats || {};
    const dist = this.getDistance();
    const [rMin, rMax] = getRangeBounds(s);
    if (dist < rMin || dist > rMax) { return 'outOfRange'; }
    const eCost = s.eneCost || 0;
    if (m.energy < eCost) { return 'notEnoughEnergy'; }
    const bf = (s.backfire || 0) + (s.hpCost || 0);
    if (bf > 0 && m.hp <= bf) { return 'notEnoughHP'; }
    if (m.ap < 1 || m.shutdown) { return 'noAp'; }
    return null;
  }

  canUseWeapon(side, w) {
    return this.getWeaponBlockReason(side, w) === null;
  }

  getSpecialBlockReason(side, kind) {
    const m = this.getMech(side);
    const spec = m?.[kind];
    if (!spec) { return 'noItem'; }
    if (spec.usesLeft === 0) { return 'usesDepleted'; }
    if (spec.usedThisTurn) { return 'alreadyFired'; }
    const s = spec.stats || {};
    const eCost = s.eneCost || 0;
    if (m.energy < eCost) { return 'notEnoughEnergy'; }
    const dist = this.getDistance();
    if (kind === 'charge') {
      if (dist <= 1) { return 'outOfRange'; }
    } else if (kind === 'hook') {
      const [rMin, rMax] = getRangeBounds(s);
      if (dist < rMin || dist > rMax || dist <= 1) { return 'outOfRange'; }
    } else if (kind === 'teleporter') {
      const cells = this.getTeleportCells(side);
      if (cells.length === 0) { return 'outOfRange'; }
    }
    if (m.ap < 1 || m.shutdown) { return 'noAp'; }
    return null;
  }

  canUseCharge(side) { return this.getSpecialBlockReason(side, 'charge') === null; }
  canUseHook(side) { return this.getSpecialBlockReason(side, 'hook') === null; }
  canUseTeleporter(side) { return this.getSpecialBlockReason(side, 'teleporter') === null; }
  canToggleDrone(side) {
    const m = this.getMech(side);
    return Boolean(m && m.ap >= 1 && !m.shutdown && m.drone);
  }
  canCoolDown(side) {
    const m = this.getMech(side);
    return Boolean(m && m.ap >= 1 && !m.shutdown && m.heat > 0);
  }

  getTeleportCells(side) {
    const m = this.getMech(side);
    const o = this.getEnemy(side);
    if (!m || !o || !m.teleporter) { return []; }
    const [rMin, rMax] = getRangeBounds(m.teleporter.stats);
    const out = [];
    for (let c = 0; c <= MAX_CELL; c++) {
      if (c === m.cell || c === o.cell) { continue; }
      const d = Math.abs(c - m.cell);
      if (d >= rMin && d <= rMax) { out.push(c); }
    }
    return out;
  }

  getAvailableActions(side) {
    const m = this.getMech(side);
    if (!m || m.ap <= 0 || m.shutdown || this.state.over) { return []; }
    const out = [];
    if (this.canWalk(side, -1)) { out.push({ type: 'walk', dir: -1, cell: this.getWalkTarget(side, -1) }); }
    if (this.canWalk(side, 1)) { out.push({ type: 'walk', dir: 1, cell: this.getWalkTarget(side, 1) }); }
    if (this.canJump(side, -1)) { out.push({ type: 'jump', dir: -1, targetCell: this.getJumpTarget(side, -1) }); }
    if (this.canJump(side, 1)) { out.push({ type: 'jump', dir: 1, targetCell: this.getJumpTarget(side, 1) }); }
    for (const w of m.weapons) {
      if (this.canUseWeapon(side, w)) { out.push({ type: 'weapon', weapon: w, slot: w.slot }); }
    }
    if (this.canStomp(side)) { out.push({ type: 'stomp', weapon: m.stomp }); }
    if (this.canUseCharge(side)) { out.push({ type: 'charge' }); }
    if (this.canUseHook(side)) { out.push({ type: 'hook' }); }
    if (this.canUseTeleporter(side)) {
      for (const c of this.getTeleportCells(side)) {
        out.push({ type: 'teleport', targetCell: c, cell: c });
      }
    }
    if (this.canToggleDrone(side)) {
      out.push({ type: 'drone', active: !m.drone.active });
    }
    if (this.canCoolDown(side)) { out.push({ type: 'cooldown' }); }
    out.push({ type: 'skip' });
    return out;
  }

  // ---------- Lifecycle & Async Helpers ----------
  waitFrames(frames) {
    const ms = Math.max(16, (frames * (1000 / ANIM.FPS)) / this.speedMultiplier);
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  persistOptions() {
    saveBattleOptions({
      speed: this.speedMultiplier,
      breathing: this.breathingEnabled,
      particles: this.particlesLevel,
      autoplay: this.autoplay,
    });
    if (this.renderer) {
      this.renderer.setOptions({
        breathing: this.breathingEnabled,
        particles: this.particlesLevel,
      });
    }
  }

  async start() {
    await Assets.loadUiCatalog();
    if (this.destroyed) { return; }

    this.setupStaticIcons();
    this.bindEvents();
    this.syncOptionsModal();
    this.syncAutoplayPanel();

    if (this.renderer) {
      this.renderer.setArena(this.arenaId);
      this.renderer.setState(this.state);
      this.renderer.setOptions({
        breathing: this.breathingEnabled,
        particles: this.particlesLevel,
      });
      this.renderer.start();
    }

    Assets.preloadBattleCore(this.arenaId).catch(() => {});
    Audio.playMusic('battle');
    playSfxSafe(SFX.horn);
    await this.beginTurn('player', true);
  }

  setupStaticIcons() {
    const setBtnIcon = (btn, uiName, fallbackTxt) => {
      if (!btn) { return; }
      const url = uiUrl(uiName, 1);
      if (url) {
        btn.innerHTML = `<img src="${url}" alt="${fallbackTxt}">`;
      } else if (fallbackTxt) {
        btn.textContent = fallbackTxt;
      }
    };
    setBtnIcon(this.dom.btnZoomIn, BATTLE_UI.zoomIn, '+');
    setBtnIcon(this.dom.btnZoomOut, BATTLE_UI.zoomOut, '−');
    setBtnIcon(this.dom.btnOptions, BATTLE_UI.options, '⚙');
    setBtnIcon(this.dom.btnLeave, BATTLE_UI.quit, '✕');

    const ohUrl = uiUrl(BATTLE_UI.overheat, 1);
    for (const el of [this.dom.pOverheat, this.dom.eOverheat]) {
      if (el && ohUrl) { el.style.backgroundImage = `url("${ohUrl}")`; }
    }

    const eIconUrl = uiUrl(STAT_ICONS.energy, 1);
    const hIconUrl = uiUrl(STAT_ICONS.heat, 1);
    for (const img of [this.dom.pIconEnergy, this.dom.eIconEnergy]) {
      if (img && eIconUrl) { img.src = eIconUrl; }
    }
    for (const img of [this.dom.pIconHeat, this.dom.eIconHeat]) {
      if (img && hIconUrl) { img.src = hIconUrl; }
    }
  }

  bindEvents() {
    const on = (el, ev, fn) => {
      if (!el) { return; }
      el.addEventListener(ev, fn);
      this.unsubFns.push(() => el.removeEventListener(ev, fn));
    };

    on(this.dom.btnZoomIn, 'click', () => {
      playSfxSafe(SFX.click);
      this.renderer?.zoomIn();
    });
    on(this.dom.btnZoomOut, 'click', () => {
      playSfxSafe(SFX.click);
      this.renderer?.zoomOut();
    });
    on(this.dom.btnOptions, 'click', () => {
      playSfxSafe(SFX.click);
      this.syncOptionsModal();
      window.openModal?.('battle-options-modal');
    });
    on(this.dom.btnLeave, 'click', () => {
      playSfxSafe(SFX.click);
      this.forfeit();
    });

    on(this.dom.btnAutoplay, 'click', () => {
      playSfxSafe(SFX.click);
      this.autoplay = !this.autoplay;
      this.persistOptions();
      this.syncAutoplayPanel();
      if (this.autoplay && this.state.turn === 'player' && !this.busy && !this.state.over) {
        this.runAutoplayTurn();
      }
    });

    const toggleSpeed = () => {
      playSfxSafe(SFX.click);
      this.speedMultiplier = this.speedMultiplier === 1 ? 2 : 1;
      this.persistOptions();
      this.syncAutoplayPanel();
      this.syncOptionsModal();
    };
    on(this.dom.btnSpeed, 'click', toggleSpeed);
    on(this.dom.optSpeed, 'click', toggleSpeed);

    on(this.dom.optMusic, 'click', () => {
      Audio.toggleMusic();
      playSfxSafe(SFX.click);
      this.syncOptionsModal();
    });
    on(this.dom.optSfx, 'click', () => {
      Audio.toggleSfx();
      playSfxSafe(SFX.click);
      this.syncOptionsModal();
    });
    on(this.dom.optBreathing, 'click', () => {
      playSfxSafe(SFX.click);
      this.breathingEnabled = !this.breathingEnabled;
      this.persistOptions();
      this.syncOptionsModal();
    });
    on(this.dom.optParticlesMinus, 'click', () => {
      playSfxSafe(SFX.click);
      this.particlesLevel = Math.max(0, this.particlesLevel - 1);
      this.persistOptions();
      this.syncOptionsModal();
    });
    on(this.dom.optParticlesPlus, 'click', () => {
      playSfxSafe(SFX.click);
      this.particlesLevel = Math.min(3, this.particlesLevel + 1);
      this.persistOptions();
      this.syncOptionsModal();
    });
    on(this.dom.optSurrender, 'click', () => {
      window.closeModal?.('battle-options-modal');
      this.forfeit();
    });

    on(this.dom.resultAgain, 'click', () => {
      playSfxSafe(SFX.click);
      window.closeModal?.('result-modal');
      startBattle(this.cfg);
    });
    on(this.dom.resultMenu, 'click', () => {
      playSfxSafe(SFX.click);
      window.closeModal?.('result-modal');
      stopBattle();
      window.showScreen?.('menu');
    });

    // Top HUD bar & resist tooltips
    const topBars = document.querySelectorAll('#battle-top [data-hud-tip]');
    topBars.forEach((el) => {
      on(el, 'pointerenter', () => this.showHudBarTooltip(el.dataset.hudTip));
      on(el, 'pointerleave', () => this.hideHudBarTooltip());
      on(el, 'click', () => {
        this.showHudBarTooltip(el.dataset.hudTip);
        setTimeout(() => this.hideHudBarTooltip(), 1800);
      });
    });

    // Arena canvas pointer move & tap (teleport + movement cells)
    on(this.canvas, 'pointermove', (e) => {
      if (!this.renderer || this.state.turn !== 'player') { return; }
      const c = this.renderer.screenToCell(e.clientX);
      this.renderer.setHoverCell(c);
    });
    on(this.canvas, 'pointerleave', () => {
      this.renderer?.setHoverCell(null);
    });
    on(this.canvas, 'click', (e) => {
      if (!this.renderer || this.busy || this.state.over || this.state.turn !== 'player') { return; }
      const cell = this.renderer.screenToCell(e.clientX);
      if (cell === null) { return; }

      if (this.submenu === 'teleport') {
        const valid = this.getTeleportCells('player');
        if (valid.includes(cell)) {
          this.executePlayerAction({ type: 'teleport', targetCell: cell });
        } else {
          this.showError('Сюда нельзя телепортироваться');
        }
        return;
      }

      if (this.submenu === 'movement') {
        for (const dir of [-1, 1]) {
          if (this.canWalk('player', dir) && this.getWalkTarget('player', dir) === cell) {
            this.executePlayerAction({ type: 'walk', dir });
            return;
          }
          if (this.canJump('player', dir) && this.getJumpTarget('player', dir) === cell) {
            this.executePlayerAction({ type: 'jump', dir, targetCell: cell });
            return;
          }
        }
      }
    });

    // Keyboard hotkeys (1..9, 0, Escape)
    on(document, 'keydown', (e) => {
      if (this.destroyed || this.busy || this.state.over || this.state.turn !== 'player') { return; }
      const screenEl = document.getElementById('screen-battle');
      if (!screenEl || screenEl.hidden) { return; }
      if (e.key === 'Escape') {
        if (this.submenu !== 'menu') {
          playSfxSafe(SFX.click);
          this.submenu = 'menu';
          this.clearPreviews();
          this.renderBottomBar();
        }
        return;
      }
      const idx = e.key === '0' ? 9 : (e.key >= '1' && e.key <= '9' ? Number(e.key) - 1 : -1);
      if (idx >= 0) {
        const btns = this.dom.buttons?.querySelectorAll('.b-btn');
        const target = btns?.[idx];
        if (target && !target.classList.contains('is-blank')) { target.click(); }
      }
    });
  }

  syncOptionsModal() {
    const s = Audio.getSettings();
    if (this.dom.optMusic) { this.dom.optMusic.textContent = `Музыка: ${s.music ? 'вкл' : 'выкл'}`; }
    if (this.dom.optSfx) { this.dom.optSfx.textContent = `Звуки: ${s.sfx ? 'вкл' : 'выкл'}`; }
    if (this.dom.optBreathing) { this.dom.optBreathing.textContent = `Дыхание мехов: ${this.breathingEnabled ? 'вкл' : 'выкл'}`; }
    if (this.dom.optParticlesLabel) { this.dom.optParticlesLabel.textContent = PARTICLE_LABELS[this.particlesLevel] || 'Выс.'; }
    if (this.dom.optSpeed) { this.dom.optSpeed.textContent = `Скорость боя: ${this.speedMultiplier}x`; }
  }

  syncAutoplayPanel() {
    if (this.dom.btnAutoplay) {
      this.dom.btnAutoplay.classList.toggle('active', this.autoplay);
      const sp = this.dom.btnAutoplay.querySelector('span');
      if (sp) { sp.textContent = this.autoplay ? 'ON' : 'OFF'; }
    }
    if (this.dom.btnSpeed) {
      this.dom.btnSpeed.classList.toggle('fast', this.speedMultiplier === 2);
      const sp = this.dom.btnSpeed.querySelector('span');
      if (sp) { sp.textContent = `${this.speedMultiplier}x`; }
    }
  }

  // ---------- Turn Flow & Timer ----------
  startTurnTimer() {
    this.stopTurnTimer();
    this.turnSecondsLeft = BATTLE.TURN_TIMER_SECONDS;
    this.lastTickSoundSec = -1;
    this.updateTimerDom();
    this.turnTimerId = setInterval(() => {
      if (this.destroyed || this.state.over || this.state.turn !== 'player' || this.busy) { return; }
      this.turnSecondsLeft = Math.max(0, this.turnSecondsLeft - 1);
      if (this.turnSecondsLeft <= 3 && this.turnSecondsLeft !== this.lastTickSoundSec) {
        this.lastTickSoundSec = this.turnSecondsLeft;
        playSfxSafe(SFX.clockTick);
      }
      this.updateTimerDom();
      if (this.turnSecondsLeft <= 0) {
        this.stopTurnTimer();
        this.executePlayerAction({ type: 'skip' });
      }
    }, Math.round(1000 / this.speedMultiplier));
  }

  stopTurnTimer() {
    if (this.turnTimerId !== null) {
      clearInterval(this.turnTimerId);
      this.turnTimerId = null;
    }
  }

  updateTimerDom() {
    const el = this.dom.timer;
    if (!el) { return; }
    if (this.state.turn !== 'player' || this.state.over) {
      el.textContent = '--';
      el.className = 'hud-timer off';
      return;
    }
    const sec = this.turnSecondsLeft;
    el.textContent = String(sec);
    el.className = 'hud-timer'
      + (sec <= 0 ? ' alert' : sec <= 7 ? ' danger' : sec <= 15 ? ' warn' : '');
  }

  showBanner(text, danger = false, frames = 26) {
    const el = this.dom.banner;
    if (!el) { return; }
    el.textContent = text;
    el.className = 'battle-banner' + (danger ? ' danger' : '');
    el.hidden = false;
    clearTimeout(this._bannerT);
    this._bannerT = setTimeout(() => { el.hidden = true; }, (frames * (1000 / ANIM.FPS)) / this.speedMultiplier);
  }

  showAnnouncer(text, frames = 30) {
    const el = this.dom.announcer;
    if (!el) { return; }
    el.textContent = text;
    el.hidden = false;
    clearTimeout(this._annT);
    this._annT = setTimeout(() => { el.hidden = true; }, (frames * (1000 / ANIM.FPS)) / this.speedMultiplier);
  }

  showError(text) {
    const el = this.dom.errorMsg;
    if (!el) { return; }
    el.textContent = text;
    el.hidden = false;
    clearTimeout(this._errT);
    this._errT = setTimeout(() => { el.hidden = true; }, 1400);
  }

  setInfoText(text) {
    const el = this.dom.infoText;
    if (!el) { return; }
    if (!text) { el.hidden = true; el.textContent = ''; return; }
    el.textContent = text;
    el.hidden = false;
  }

  clearPreviews() {
    this.renderer?.clearHighlight();
    this.renderer?.setHologram(null, null);
    this.renderer?.setTargetGlow('player', false);
    this.renderer?.setTargetGlow('enemy', false);
    this.hideMechBattleTooltip();
  }

  showHudBarTooltip(tipKey) {
    const el = this.dom.tooltip;
    if (!el || !tipKey) { return; }
    const [side, stat] = tipKey.split('-');
    const m = this.getMech(side);
    if (!m) { return; }
    let html = '';
    if (stat === 'hp') {
      html = `<b>${m.name} — Броня (HP)</b><br>${fmtNum(m.hp)} / ${fmtNum(m.hpMax)}`;
    } else if (stat === 'energy') {
      html = `<b>${m.name} — Энергия</b><br>${fmtNum(m.energy)} / ${fmtNum(m.energyMax)} • Реген: +${fmtNum(m.energyRegen)}/ход`;
    } else if (stat === 'heat') {
      html = `<b>${m.name} — Нагрев</b><br>${fmtNum(m.heat)} / ${fmtNum(m.heatMax)} • Охлаждение: −${fmtNum(m.heatCooling)}/ход`;
    }
    if (!html) { return; }
    el.innerHTML = html;
    el.hidden = false;
  }

  hideHudBarTooltip() {
    if (this.dom.tooltip) { this.dom.tooltip.hidden = true; }
  }

  async beginTurn(side, isVeryFirstTurn = false) {
    if (this.destroyed || this.state.over) { return; }
    this.busy = true;
    this.state.turn = side;
    this.submenu = 'menu';
    this.clearPreviews();

    const m = this.getMech(side);
    for (const w of m.weapons) { w.usedThisTurn = false; }
    if (m.charge) { m.charge.usedThisTurn = false; }
    if (m.hook) { m.hook.usedThisTurn = false; }
    if (m.teleporter) { m.teleporter.usedThisTurn = false; }
    m.shutdown = false;

    const baseAp = isVeryFirstTurn ? ARENA.AP_FIRST_TURN_FIRST_PLAYER : ARENA.AP_MAX;
    m.ap = baseAp;

    if (m.heat > m.heatMax) {
      const afterCool = m.heat - m.heatCooling;
      if (afterCool > m.heatMax) {
        m.shutdown = true;
        m.ap = 0;
        m.heat = Math.max(0, m.heat - m.heatCooling * BATTLE.SHUTDOWN_COOLING_MULT);
        playSfxSafe(SFX.shutDown);
        this.showBanner(`${m.name}: ОТКЛЮЧЕНИЕ (SHUTDOWN)!`, true, 40);
        this.renderer?.spawnFloatText(this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 100, 'SHUTDOWN', '#ff473d');
      } else {
        m.ap = Math.max(0, m.ap - BATTLE.FORCED_COOL_AP);
        m.heat = Math.max(0, afterCool);
        playSfxSafe(SFX.shutDown);
        this.showBanner(`${m.name}: Перегрев (−1 ОД)`, true, 32);
        this.renderer?.spawnFloatText(this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 100, `-${m.heatCooling} HEAT`, '#ff8c38');
      }
    } else if (m.heat > m.heatMax * ANIM.OVERHEAT_WARNING_RATIO_SLOW) {
      this.showAnnouncer(`${m.name}: Внимание — высокий нагрев!`, 32);
    }

    this.updateHud();
    this.showBanner(side === 'player' ? 'ВАШ ХОД' : 'ХОД ПРОТИВНИКА', false, 24);
    await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
    if (this.destroyed || this.state.over) { return; }

    this.busy = false;
    this.updateHud();

    if (m.ap <= 0 || m.shutdown) {
      await this.waitFrames(18);
      await this.endTurn();
      return;
    }

    if (side === 'player') {
      if (this.autoplay) {
        await this.runAutoplayTurn();
      } else {
        this.startTurnTimer();
      }
    } else {
      await this.runBotTurn();
    }
  }

  async runAutoplayTurn() {
    while (this.state.turn === 'player' && !this.state.over && this.state.player.ap > 0 && this.autoplay && !this.destroyed) {
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
      if (this.state.over || this.state.turn !== 'player' || !this.autoplay) { break; }
      const act = AI.nextAction(this, 'player', 4);
      if (!act || act.type === 'skip' || act.type === 'pass' || act.type === 'endTurn') {
        await this.executeAction('player', { type: 'skip' });
        break;
      }
      await this.executeAction('player', act);
    }
    if (!this.destroyed && !this.state.over && this.state.turn === 'player' && this.autoplay) {
      await this.endTurn();
    } else if (!this.destroyed && !this.state.over && this.state.turn === 'player' && !this.autoplay) {
      this.startTurnTimer();
    }
  }

  async runBotTurn() {
    while (this.state.turn === 'enemy' && !this.state.over && this.state.enemy.ap > 0 && !this.destroyed) {
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
      if (this.state.over || this.state.turn !== 'enemy') { break; }
      const act = AI.nextAction(this, 'enemy', this.aiLevel);
      if (!act || act.type === 'skip' || act.type === 'pass' || act.type === 'endTurn') {
        await this.executeAction('enemy', { type: 'skip' });
        break;
      }
      await this.executeAction('enemy', act);
    }
    if (!this.destroyed && !this.state.over && this.state.turn === 'enemy') {
      await this.endTurn();
    }
  }

  async endTurn() {
    if (this.destroyed || this.state.over) { return; }
    this.busy = true;
    this.stopTurnTimer();
    this.clearPreviews();

    const side = this.state.turn;
    const m = this.getMech(side);
    const o = this.getEnemy(side);

    // Drone phase
    if (m.drone && m.drone.active && m.hp > 0 && o.hp > 0) {
      const ds = m.drone.stats || {};
      const [rMin, rMax] = getRangeBounds(ds);
      const dist = this.getDistance();
      const eCost = ds.eneCost || 0;
      const bf = ds.backfire || ds.hpCost || 0;
      if (dist >= rMin && dist <= rMax && m.energy >= eCost && m.hp > bf) {
        await this.fireProjectileAction(side, m.drone, true);
        if (this.checkVictory()) { return; }
        await this.waitFrames(ANIM.ENERGY_REGEN_DELAY_FRAMES);
      }
    }

    // Energy regeneration phase
    if (m.hp > 0 && m.energyMax > 0 && m.energyRegen > 0 && m.energy < m.energyMax) {
      const before = m.energy;
      m.energy = Math.min(m.energyMax, m.energy + m.energyRegen);
      const gained = m.energy - before;
      if (gained > 0) {
        this.renderer?.spawnFloatText(this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 90, `+${gained} EN`, '#4fc2ff');
      }
    }

    this.updateHud();
    await this.waitFrames(ANIM.DELAY_END_TURN_FRAMES);
    if (this.destroyed || this.state.over) { return; }

    if (side === 'enemy') { this.state.turnNumber += 1; }
    const nextSide = side === 'player' ? 'enemy' : 'player';
    await this.beginTurn(nextSide, false);
  }

  async executePlayerAction(act) {
    if (this.busy || this.state.over || this.state.turn !== 'player') { return; }
    this.stopTurnTimer();
    this.clearPreviews();
    this.busy = true;
    await this.executeAction('player', act);
    if (this.destroyed || this.state.over) { return; }
    this.busy = false;
    this.submenu = 'menu';
    this.updateHud();
    if (this.state.player.ap <= 0) {
      await this.endTurn();
    } else if (this.autoplay) {
      await this.runAutoplayTurn();
    } else {
      this.startTurnTimer();
    }
  }

  async executeAction(side, act) {
    const m = this.getMech(side);
    const o = this.getEnemy(side);
    if (!m || !o || this.state.over) { return false; }

    if (act.type === 'skip' || act.type === 'pass' || act.type === 'endTurn') {
      m.ap = 0;
      this.updateHud();
      return true;
    }

    if (act.type === 'cooldown' || act.type === 'coolDown') {
      if (!this.canCoolDown(side)) { return false; }
      m.ap = Math.max(0, m.ap - BATTLE.MANUAL_COOL_AP);
      const before = m.heat;
      m.heat = Math.max(0, m.heat - m.heatCooling);
      const cooled = before - m.heat;
      playSfxSafe(SFX.shutDown);
      this.renderer?.spawnFloatText(this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 95, `-${cooled} HEAT`, '#6ed2ff');
      this.updateHud();
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
      return true;
    }

    if (act.type === 'drone' || act.type === 'droneToggle') {
      if (!this.canToggleDrone(side)) { return false; }
      m.drone.active = act.active !== undefined ? Boolean(act.active) : !m.drone.active;
      playSfxSafe(m.drone.active ? SFX.droneOn : SFX.droneOff);
      this.showAnnouncer(m.drone.active ? 'Дрон активирован' : 'Дрон отключён', 20);
      this.updateHud();
      return true;
    }

    if (act.type === 'walk') {
      const dest = this.getWalkTarget(side, act.dir);
      if (dest === null || !this.canWalk(side, act.dir)) { return false; }
      m.ap -= 1;
      const from = m.cell;
      m.cell = dest;
      playSfxSafe(SFX.step);
      this.renderer?.setMechMotion(side, { fromCell: from, toCell: dest, frames: ANIM.WALKING_FRAMES, type: 'walk' });
      this.updateHud();
      await this.waitFrames(ANIM.WALKING_FRAMES);
      return true;
    }

    if (act.type === 'jump') {
      const dest = this.getJumpTarget(side, act.dir);
      if (dest === null || !this.canJump(side, act.dir)) { return false; }
      m.ap -= 1;
      const from = m.cell;
      m.cell = dest;
      playSfxSafe(SFX.charge);
      this.renderer?.setMechMotion(side, { fromCell: from, toCell: dest, frames: ANIM.JUMPING_FRAMES, type: 'jump', arcHeight: 115 });
      this.updateHud();
      await this.waitFrames(ANIM.JUMPING_FRAMES);
      return true;
    }

    if (act.type === 'teleport' || act.type === 'teleporter') {
      const target = act.targetCell ?? act.cell;
      const valid = this.getTeleportCells(side);
      if (!this.canUseTeleporter(side) || !valid.includes(target)) { return false; }
      const s = m.teleporter.stats || {};
      m.ap -= 1;
      m.energy = Math.max(0, m.energy - (s.eneCost || 0));
      m.heat += (s.heaCost || 0);
      m.teleporter.usedThisTurn = true;
      if (m.teleporter.usesLeft > 0) { m.teleporter.usesLeft -= 1; }
      playSfxSafe(SFX.teleportDisappear);
      this.renderer?.spawnEffect('effect_teleport', this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 60);
      await this.waitFrames(12);
      m.cell = target;
      playSfxSafe(SFX.teleportAppear);
      this.renderer?.spawnEffect('effect_teleport', this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 60);
      this.updateHud();
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
      return true;
    }

    if (act.type === 'charge') {
      if (!this.canUseCharge(side)) { return false; }
      const c = m.charge;
      const s = c.stats || {};
      m.ap -= 1;
      m.energy = Math.max(0, m.energy - (s.eneCost || 0));
      m.heat += (s.heaCost || 0);
      c.usedThisTurn = true;
      if (c.usesLeft > 0) { c.usesLeft -= 1; }
      const stepSign = o.cell > m.cell ? 1 : -1;
      const from = m.cell;
      const dest = clamp(o.cell - stepSign, 0, MAX_CELL);
      m.cell = dest;
      playSfxSafe(SFX.charge);
      this.renderer?.setMechMotion(side, { fromCell: from, toCell: dest, frames: ANIM.WALKING_FRAMES, type: 'walk' });
      await this.waitFrames(ANIM.WALKING_FRAMES);
      const dmg = Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, rollStat(s.phyDmg || s.damage || 0) - o.phyRes);
      o.hp -= dmg;
      playSfxSafe(SFX.hit);
      this.renderer?.shake(8, 12);
      this.renderer?.spawnEffect('effect_getHitSpark1', this.renderer.getCellX(o.cell), this.renderer.getGroundY() - 75);
      this.renderer?.spawnFloatText(this.renderer.getCellX(o.cell), this.renderer.getGroundY() - 95, `-${dmg}`, '#ffe159');
      this.updateHud();
      this.checkVictory();
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
      return true;
    }

    if (act.type === 'hook') {
      if (!this.canUseHook(side)) { return false; }
      const h = m.hook;
      const s = h.stats || {};
      m.ap -= 1;
      m.energy = Math.max(0, m.energy - (s.eneCost || 0));
      m.heat += (s.heaCost || 0);
      h.usedThisTurn = true;
      if (h.usesLeft > 0) { h.usesLeft -= 1; }
      const stepSign = o.cell > m.cell ? 1 : -1;
      const fromO = o.cell;
      const destO = clamp(m.cell + stepSign, 0, MAX_CELL);
      o.cell = destO;
      playSfxSafe(SFX.fire.bullet);
      this.renderer?.spawnProjectile({
        fromX: this.renderer.getCellX(m.cell),
        toX: this.renderer.getCellX(fromO),
        kind: 'beam',
        color: '#b8c7d9',
        frames: 8,
      });
      await this.waitFrames(8);
      this.renderer?.setMechMotion(o.side, { fromCell: fromO, toCell: destO, frames: 12, type: 'walk' });
      const dmg = Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, rollStat(s.phyDmg || s.damage || 0) - o.phyRes);
      o.hp -= dmg;
      playSfxSafe(SFX.hit);
      this.renderer?.shake(6, 10);
      this.renderer?.spawnFloatText(this.renderer.getCellX(o.cell), this.renderer.getGroundY() - 95, `-${dmg}`, '#ffe159');
      this.updateHud();
      this.checkVictory();
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
      return true;
    }

    if (act.type === 'stomp') {
      if (!this.canStomp(side) || !m.stomp) { return false; }
      m.ap -= 1;
      await this.fireProjectileAction(side, m.stomp, false, true);
      this.checkVictory();
      await this.waitFrames(ANIM.DELAY_FIRE_FRAMES - 10);
      return true;
    }

    if (act.type === 'weapon') {
      const w = act.weapon || m.weapons.find((x) => x.slot === act.slot);
      if (!w || !this.canUseWeapon(side, w)) { return false; }
      m.ap -= 1;
      w.usedThisTurn = true;
      if (w.usesLeft > 0) { w.usesLeft -= 1; }
      await this.fireProjectileAction(side, w, false, false);
      this.checkVictory();
      await this.waitFrames(ANIM.DELAY_FIRE_FRAMES - 10);
      return true;
    }

    return false;
  }

  async fireProjectileAction(side, w, isDrone = false, isStomp = false) {
    const m = this.getMech(side);
    const o = this.getEnemy(side);
    const s = w.stats || {};
    const eCost = s.eneCost || 0;
    const hCost = s.heaCost || 0;
    const bf = (s.backfire || 0) + (s.hpCost || 0);

    m.energy = Math.max(0, m.energy - eCost);
    m.heat += hCost;
    if (bf > 0) {
      m.hp -= bf;
      this.renderer?.spawnFloatText(this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 90, `-${bf}`, '#ff6054');
    }

    const fromX = this.renderer ? this.renderer.getCellX(m.cell) : 0;
    const toX = this.renderer ? this.renderer.getCellX(o.cell) : 0;

    if (isStomp) {
      playSfxSafe(SFX.step);
      this.renderer?.setMechMotion(side, { fromCell: m.cell, toCell: m.cell, frames: 12, type: 'jump', arcHeight: 36 });
      await this.waitFrames(8);
    } else {
      const sfxCat = w.element === 'EXPLOSIVE' ? SFX.fire.rocket : (w.element === 'ELECTRIC' ? SFX.fire.laser : SFX.fire.bullet);
      playSfxSafe(sfxCat);
      this.renderer?.spawnProjectile({
        fromX,
        toX,
        color: elementColor(w.element),
        kind: w.element === 'ELECTRIC' ? 'beam' : 'shot',
        frames: 10,
      });
      await this.waitFrames(10);
    }

    let totalHpDmg = 0;
    const phyRaw = rollStat(s.phyDmg);
    const expRaw = rollStat(s.expDmg);
    const eleRaw = rollStat(s.eleDmg);
    if (phyRaw > 0) { totalHpDmg += Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, phyRaw - o.phyRes); }
    if (expRaw > 0) { totalHpDmg += Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, expRaw - o.expRes); }
    if (eleRaw > 0) { totalHpDmg += Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, eleRaw - o.eleRes); }

    const eneDmg = rollStat(s.eneDmg);
    if (eneDmg > 0) {
      const overflow = eneDmg - o.energy;
      o.energy = Math.max(0, o.energy - eneDmg);
      if (overflow > 0) { totalHpDmg += overflow; }
      this.renderer?.spawnFloatText(toX, this.renderer.getGroundY() - 125, `-${eneDmg} EN`, '#4fc2ff');
    }

    const heaDmg = rollStat(s.heaDmg);
    if (heaDmg > 0) {
      o.heat += heaDmg;
      this.renderer?.spawnFloatText(toX, this.renderer.getGroundY() - 150, `+${heaDmg} HEAT`, '#ff8a38');
    }

    if (s.phyResDmg) { o.phyRes -= rollStat(s.phyResDmg); }
    if (s.expResDmg) { o.expRes -= rollStat(s.expResDmg); }
    if (s.eleResDmg) { o.eleRes -= rollStat(s.eleResDmg); }

    if (totalHpDmg > 0) {
      o.hp -= totalHpDmg;
      this.renderer?.spawnFloatText(toX, this.renderer.getGroundY() - 95, `-${totalHpDmg}`, '#ffe159');
      if (totalHpDmg >= 75 || isStomp || w.element === 'EXPLOSIVE') {
        this.renderer?.shake(Math.min(14, 5 + totalHpDmg / 28), 11);
      }
    }

    const signToEnemy = o.cell >= m.cell ? 1 : -1;
    if (s.push) {
      const prevO = o.cell;
      o.cell = clamp(o.cell + signToEnemy * s.push, 0, MAX_CELL);
      if (o.cell !== prevO) {
        this.renderer?.setMechMotion(o.side, { fromCell: prevO, toCell: o.cell, frames: 12, type: 'walk' });
      }
    }
    if (s.pull) {
      const prevO = o.cell;
      const d = clamp(o.cell - signToEnemy * s.pull, 0, MAX_CELL);
      o.cell = d === m.cell ? clamp(m.cell + signToEnemy, 0, MAX_CELL) : d;
      if (o.cell !== prevO) {
        this.renderer?.setMechMotion(o.side, { fromCell: prevO, toCell: o.cell, frames: 12, type: 'walk' });
      }
    }
    if (s.advance) {
      const prevM = m.cell;
      let d = clamp(m.cell + signToEnemy * s.advance, 0, MAX_CELL);
      if (d === o.cell) { d = clamp(o.cell - signToEnemy, 0, MAX_CELL); }
      m.cell = d;
      if (m.cell !== prevM) {
        const isJumpArc = s.advance >= 2;
        this.renderer?.setMechMotion(side, {
          fromCell: prevM,
          toCell: m.cell,
          frames: isJumpArc ? ANIM.FIRE_JUMP_JUMP_FRAMES : 14,
          type: isJumpArc ? 'jump' : 'walk',
          arcHeight: isJumpArc ? ANIM.FIRE_JUMP_HEIGHT * 0.55 : 0,
        });
      }
    }
    if (s.retreat) {
      const prevM = m.cell;
      let d = clamp(m.cell - signToEnemy * s.retreat, 0, MAX_CELL);
      if (d === o.cell) { d = clamp(o.cell - signToEnemy, 0, MAX_CELL); }
      m.cell = d;
      if (m.cell !== prevM) {
        const isJumpArc = s.retreat >= 2;
        this.renderer?.setMechMotion(side, {
          fromCell: prevM,
          toCell: m.cell,
          frames: isJumpArc ? ANIM.FIRE_JUMP_JUMP_FRAMES : 14,
          type: isJumpArc ? 'jump' : 'walk',
          arcHeight: isJumpArc ? ANIM.FIRE_JUMP_HEIGHT * 0.55 : 0,
        });
      }
    }

    playSfxSafe(SFX.hit);
    const fxName = isStomp ? 'stompLegHit1' : elementEffect(w.element);
    this.renderer?.spawnEffect(fxName, toX, (this.renderer?.getGroundY() || 344) - (isStomp ? 32 : 70));
    this.updateHud();
    if (isDrone) { await this.waitFrames(8); }
  }

  checkVictory() {
    if (this.state.over) { return true; }
    const pDead = this.state.player.hp <= 0;
    const eDead = this.state.enemy.hp <= 0;
    if (!pDead && !eDead) { return false; }

    this.state.over = true;
    this.stopTurnTimer();
    this.clearPreviews();
    const winner = eDead ? 'player' : 'enemy';
    this.state.winner = winner;

    const deadSide = eDead ? 'enemy' : 'player';
    const deadCell = this.getMech(deadSide).cell;
    this.renderer?.setFinishDarkness(0.45);
    this.renderer?.shake(15, 22);
    playSfxSafe(SFX.explosion.big);
    if (this.renderer) {
      this.renderer.spawnEffect('effect_explosionBig1', this.renderer.getCellX(deadCell), this.renderer.getGroundY() - 75);
    }

    setTimeout(() => { this.showResult(winner); }, 950);
    return true;
  }

  forfeit() {
    if (this.state.over) { return; }
    this.state.over = true;
    this.state.winner = 'enemy';
    this.stopTurnTimer();
    this.showResult('enemy');
  }

  async showResult(winner) {
    const win = winner === 'player';
    playSfxSafe(win ? SFX.missionComplete : SFX.explosion.medium);
    const modal = document.getElementById('result-modal');
    const title = document.getElementById('result-title');
    const body = document.getElementById('result-body');
    const card = modal?.querySelector('.modal-card');
    if (title) { title.textContent = win ? 'ПОБЕДА!' : 'ПОРАЖЕНИЕ'; }
    if (card) {
      card.classList.remove('win', 'lose');
      card.classList.add(win ? 'win' : 'lose');
    }

    const summary = {
      win,
      winner,
      turns: this.state.turnNumber,
      playerHp: Math.max(0, this.state.player.hp),
      playerHpMax: this.state.player.hpMax,
      enemyHp: Math.max(0, this.state.enemy.hp),
      enemyHpMax: this.state.enemy.hpMax,
    };

    let customHtml = null;
    if (this.onEnd) {
      try { customHtml = await this.onEnd(summary); } catch (err) { console.error('onEnd:', err); }
    }

    if (body) {
      body.innerHTML = (typeof customHtml === 'string' && customHtml.trim())
        ? customHtml
        : `<div>Ходов: <b>${this.state.turnNumber}</b></div>`
          + `<div>Ваше HP: <b>${fmtNum(summary.playerHp)} / ${fmtNum(summary.playerHpMax)}</b></div>`
          + `<div>HP врага: <b>${fmtNum(summary.enemyHp)} / ${fmtNum(summary.enemyHpMax)}</b></div>`;
    }
    window.openModal?.('result-modal');
  }

  // ---------- HUD & Bottom Interface ----------
  updateHud() {
    this.updateMechHud('player', this.dom.hudPlayer, this.dom.pName, this.dom.pAvatar, this.dom.pOverheat, this.dom.pAp, this.dom.pResists, this.dom.pEnergyRow);
    this.updateMechHud('enemy', this.dom.hudEnemy, this.dom.eName, this.dom.eAvatar, this.dom.eOverheat, this.dom.eAp, this.dom.eResists, this.dom.eEnergyRow);

    if (this.dom.turnLabel) {
      this.dom.turnLabel.textContent = `Ход ${this.state.turnNumber} · ${this.state.turn === 'player' ? 'Вы' : 'Бот'}`;
    }
    this.updateTimerDom();
    this.renderBottomBar();
  }

  updateMechHud(side, root, nameEl, avatarImg, ohEl, apEl, resEl, energyRow) {
    const m = this.getMech(side);
    if (!root || !m) { return; }
    if (nameEl) { nameEl.textContent = m.name; }

    if (avatarImg) {
      const url = itemUrl(m.torso);
      if (url && avatarImg.getAttribute('src') !== url) {
        avatarImg.src = url;
      }
    }

    const setBar = (sel, val, max, opts = {}) => {
      const bar = root.querySelector(sel);
      if (!bar) { return; }
      const fill = bar.querySelector('.hud-bar-fill');
      const txt = bar.querySelector('.hud-bar-text');
      const pct = max > 0 ? clamp((val / max) * 100, 0, 100) : 0;
      if (fill) { fill.style.width = `${pct}%`; }
      if (txt) { txt.textContent = `${fmtNum(val)} / ${fmtNum(max)}`; }
      bar.classList.toggle('low', Boolean(opts.low));
      bar.classList.toggle('over', Boolean(opts.over));
      bar.classList.toggle('neg', Boolean(opts.allowNeg && val < 0));
    };

    setBar('.hud-hp', m.hp, m.hpMax, { low: m.hpMax > 0 && m.hp / m.hpMax <= 0.25, allowNeg: true });
    if (energyRow) { energyRow.hidden = m.energyMax <= 0; }
    if (m.energyMax > 0) {
      setBar('.hud-energy', m.energy, m.energyMax);
    }
    setBar('.hud-heat', m.heat, m.heatMax, { over: m.heat > m.heatMax });

    if (ohEl) {
      const ratio = m.heatMax > 0 ? m.heat / m.heatMax : 0;
      if (ratio >= ANIM.OVERHEAT_WARNING_RATIO_SLOW) {
        ohEl.hidden = false;
        ohEl.classList.toggle('fast', ratio >= ANIM.OVERHEAT_WARNING_RATIO_FAST);
        ohEl.classList.toggle('slow', ratio < ANIM.OVERHEAT_WARNING_RATIO_FAST);
      } else {
        ohEl.hidden = true;
      }
    }

    if (apEl) {
      apEl.innerHTML = '';
      const activeUrl = uiUrl(BATTLE_UI.apPoint, 1);
      const usedUrl = uiUrl(BATTLE_UI.apPoint, 2);
      for (let i = 0; i < ARENA.AP_MAX; i++) {
        const active = i < m.ap;
        const url = active ? activeUrl : usedUrl;
        if (url) {
          const img = document.createElement('img');
          img.className = 'ap-pip has-img' + (active ? '' : ' used');
          img.src = url;
          img.alt = '';
          apEl.appendChild(img);
        } else {
          const dot = document.createElement('span');
          dot.className = 'ap-pip' + (active ? '' : ' used');
          apEl.appendChild(dot);
        }
      }
    }

    if (resEl) {
      resEl.innerHTML = '';
      const list = [
        { val: m.phyRes, icon: STAT_ICONS.phyRes, title: 'Физ. защита' },
        { val: m.expRes, icon: STAT_ICONS.expRes, title: 'Взрыв. защита' },
        { val: m.eleRes, icon: STAT_ICONS.eleRes, title: 'Электр. защита' },
      ];
      for (const r of list) {
        const flag = document.createElement('span');
        flag.className = 'hud-res-flag' + (r.val < 0 ? ' neg' : '');
        flag.title = r.title;
        const u = uiUrl(r.icon, 1);
        flag.innerHTML = (u ? `<img src="${u}" alt="">` : '') + `<span>${r.val}</span>`;
        resEl.appendChild(flag);
      }
    }
  }

  // ---------- BMMechBattleTooltip (Left & Right preview cards) ----------
  computeWeaponPreview(w, isStomp = false) {
    const m = this.state.player;
    const o = this.state.enemy;
    const s = w.stats || {};
    const dist = this.getDistance();
    const [rMin, rMax] = getRangeBounds(s);
    const inRange = dist >= rMin && dist <= rMax;

    const minMax = (v, res = 0) => {
      if (!v) { return [0, 0]; }
      const lo = Array.isArray(v) ? (Number(v[0]) || 0) : (Number(v) || 0);
      const hi = Array.isArray(v) ? (Number(v[1] ?? lo) || 0) : lo;
      if (lo === 0 && hi === 0) { return [0, 0]; }
      return [
        Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, lo - res),
        Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, hi - res),
      ];
    };

    const p = minMax(s.phyDmg, o.phyRes);
    const e = minMax(s.expDmg, o.expRes);
    const el = minMax(s.eleDmg, o.eleRes);
    const dmgMin = p[0] + e[0] + el[0];
    const dmgMax = p[1] + e[1] + el[1];

    const eneDmg = s.eneDmg ? rangeText(s.eneDmg) : null;
    const heaDmg = s.heaDmg ? rangeText(s.heaDmg) : null;
    const eCost = s.eneCost || 0;
    const hCost = s.heaCost || 0;
    const bf = (s.backfire || 0) + (s.hpCost || 0);

    let leftHtml = `<div class="bmt-title">${w.name}</div>`;
    leftHtml += `<div class="bmt-row"><span class="bmt-k">Дальность:</span><span class="bmt-v">${rMin === rMax ? rMin : `${rMin}–${rMax}`}</span></div>`;
    if (eCost > 0) { leftHtml += `<div class="bmt-row"><span class="bmt-k">Энергия:</span><span class="bmt-v ene">−${eCost}</span></div>`; }
    if (hCost > 0) { leftHtml += `<div class="bmt-row"><span class="bmt-k">Нагрев:</span><span class="bmt-v hea">+${hCost}</span></div>`; }
    if (bf > 0) { leftHtml += `<div class="bmt-row"><span class="bmt-k">Отдача HP:</span><span class="bmt-v dmg">−${bf}</span></div>`; }
    if (w.maxUses > 0) { leftHtml += `<div class="bmt-row"><span class="bmt-k">Заряды:</span><span class="bmt-v">${w.usesLeft}/${w.maxUses}</span></div>`; }
    if (s.advance) { leftHtml += `<div class="bmt-row"><span class="bmt-k">Рывок вперёд:</span><span class="bmt-v ok">+${s.advance}</span></div>`; }
    if (s.retreat) { leftHtml += `<div class="bmt-row"><span class="bmt-k">Отскок назад:</span><span class="bmt-v ok">−${s.retreat}</span></div>`; }

    let rightHtml = `<div class="bmt-title">${o.name}</div>`;
    if (dmgMax > 0) {
      rightHtml += `<div class="bmt-row"><span class="bmt-k">Урон HP:</span><span class="bmt-v dmg">${dmgMin === dmgMax ? `−${dmgMin}` : `−${dmgMin}..${dmgMax}`}</span></div>`;
    }
    if (eneDmg) { rightHtml += `<div class="bmt-row"><span class="bmt-k">Сжиг. EN:</span><span class="bmt-v ene">−${eneDmg}</span></div>`; }
    if (heaDmg) { rightHtml += `<div class="bmt-row"><span class="bmt-k">Нагрев цели:</span><span class="bmt-v hea">+${heaDmg}</span></div>`; }
    if (s.push) { rightHtml += `<div class="bmt-row"><span class="bmt-k">Отброс:</span><span class="bmt-v">${s.push}</span></div>`; }
    if (s.pull) { rightHtml += `<div class="bmt-row"><span class="bmt-k">Притяж.:</span><span class="bmt-v">${s.pull}</span></div>`; }
    if (!inRange) {
      rightHtml += `<div class="bmt-warn">Вне дальности (дист. ${dist})</div>`;
    } else if (!isStomp && m.energy < eCost) {
      rightHtml += `<div class="bmt-warn">Недостаточно энергии</div>`;
    }

    return { leftHtml, rightHtml, inRange };
  }

  showMechBattleTooltip(leftHtml, rightHtml) {
    if (this.dom.tooltipLeft) {
      if (leftHtml) {
        this.dom.tooltipLeft.innerHTML = leftHtml;
        this.dom.tooltipLeft.hidden = false;
      } else {
        this.dom.tooltipLeft.hidden = true;
      }
    }
    if (this.dom.tooltipRight) {
      if (rightHtml) {
        this.dom.tooltipRight.innerHTML = rightHtml;
        this.dom.tooltipRight.hidden = false;
      } else {
        this.dom.tooltipRight.hidden = true;
      }
    }
  }

  hideMechBattleTooltip() {
    if (this.dom.tooltipLeft) { this.dom.tooltipLeft.hidden = true; }
    if (this.dom.tooltipRight) { this.dom.tooltipRight.hidden = true; }
  }

  getActionPreviewRange(b) {
    const m = this.state.player;
    const o = this.state.enemy;
    const signToEnemy = o.cell >= m.cell ? 1 : -1;

    if (b.kind === 'weapon' || b.kind === 'stomp') {
      const [rMin, rMax] = getRangeBounds(b.weapon?.stats);
      const cells = [];
      for (let c = 0; c <= MAX_CELL; c++) {
        const d = Math.abs(c - m.cell);
        if (d >= rMin && d <= rMax) { cells.push(c); }
      }
      let holoCell = null;
      const s = b.weapon?.stats || {};
      if (s.advance) {
        let d = clamp(m.cell + signToEnemy * s.advance, 0, MAX_CELL);
        if (d === o.cell) { d = clamp(o.cell - signToEnemy, 0, MAX_CELL); }
        holoCell = d;
      } else if (s.retreat) {
        let d = clamp(m.cell - signToEnemy * s.retreat, 0, MAX_CELL);
        if (d === o.cell) { d = clamp(o.cell - signToEnemy, 0, MAX_CELL); }
        holoCell = d;
      }
      const tp = this.computeWeaponPreview(b.weapon, b.kind === 'stomp');
      return {
        cells,
        color: 'red',
        mode: 'attack',
        hologramCell: holoCell,
        targetInRange: tp.inRange && !b.disabled,
        leftHtml: tp.leftHtml,
        rightHtml: tp.rightHtml,
      };
    }

    if (b.kind === 'walk' || b.kind === 'jump') {
      const target = b.kind === 'walk'
        ? this.getWalkTarget('player', b.dir)
        : this.getJumpTarget('player', b.dir);
      const cells = target !== null ? [target] : [];
      return {
        cells,
        color: 'green',
        mode: b.kind,
        hologramCell: target,
        targetInRange: false,
        leftHtml: `<div class="bmt-title">${b.label}</div><div class="bmt-row"><span class="bmt-k">Шагов:</span><span class="bmt-v ok">${b.kind === 'walk' ? m.walk : m.jump}</span></div><div class="bmt-row"><span class="bmt-k">Цена:</span><span class="bmt-v">1 ОД</span></div>`,
        rightHtml: null,
      };
    }

    if (b.kind === 'charge' || b.kind === 'hook') {
      const spec = m[b.kind];
      if (!spec) { return null; }
      const [rMin, rMax] = getRangeBounds(spec.stats);
      const cells = [];
      for (let c = 0; c <= MAX_CELL; c++) {
        const d = Math.abs(c - m.cell);
        if (d >= rMin && d <= rMax) { cells.push(c); }
      }
      const dest = b.kind === 'charge' ? clamp(o.cell - signToEnemy, 0, MAX_CELL) : null;
      const dist = this.getDistance();
      const inRange = b.kind === 'charge' ? dist > 1 : (dist >= rMin && dist <= rMax && dist > 1);
      const tp = this.computeWeaponPreview(spec, false);
      return {
        cells,
        color: 'red',
        mode: 'attack',
        hologramCell: inRange ? dest : null,
        targetInRange: inRange && !b.disabled,
        leftHtml: tp.leftHtml,
        rightHtml: tp.rightHtml,
      };
    }

    if (b.kind === 'teleport') {
      const cells = this.getTeleportCells('player');
      return {
        cells,
        color: 'green',
        mode: 'teleport',
        hologramCell: null,
        targetInRange: false,
        leftHtml: `<div class="bmt-title">Телепорт</div><div class="bmt-row"><span class="bmt-k">Энергия:</span><span class="bmt-v ene">−${m.teleporter?.stats?.eneCost || 0}</span></div>`,
        rightHtml: null,
      };
    }

    if (b.kind === 'cooldown') {
      const cooled = Math.min(m.heat, m.heatCooling);
      return {
        cells: [],
        color: 'green',
        mode: 'move',
        hologramCell: null,
        targetInRange: false,
        leftHtml: `<div class="bmt-title">Охлаждение</div><div class="bmt-row"><span class="bmt-k">Сброс нагрева:</span><span class="bmt-v ok">−${cooled}</span></div><div class="bmt-row"><span class="bmt-k">Цена:</span><span class="bmt-v">1 ОД</span></div>`,
        rightHtml: null,
      };
    }

    return null;
  }

  applyButtonPreview(b) {
    const pv = this.getActionPreviewRange(b);
    if (!pv) {
      this.clearPreviews();
      return;
    }
    if (pv.cells.length > 0) {
      this.renderer?.setHighlight(pv.cells, pv.color, pv.mode);
    } else {
      this.renderer?.clearHighlight();
    }
    this.renderer?.setHologram('player', pv.hologramCell);
    this.renderer?.setTargetGlow('enemy', Boolean(pv.targetInRange));
    this.showMechBattleTooltip(pv.leftHtml, pv.rightHtml);
  }

  renderBottomBar() {
    const bottom = this.dom.bottom;
    const container = this.dom.buttons;
    if (!bottom || !container) { return; }

    const playerTurn = this.state.turn === 'player' && !this.state.over;
    bottom.classList.toggle('is-hidden', !playerTurn);
    container.innerHTML = '';

    if (!playerTurn) {
      this.setInfoText('');
      this.clearPreviews();
      return;
    }

    const m = this.state.player;
    const slots = [];

    if (this.submenu === 'menu') {
      const hasWeapons = m.weapons.some((w) => this.canUseWeapon('player', w)) || this.canStomp('player');
      const hasMoves = this.canWalk('player', -1) || this.canWalk('player', 1) || this.canJump('player', -1) || this.canJump('player', 1);
      const hasSpecials = this.canUseCharge('player') || this.canUseHook('player') || this.canUseTeleporter('player') || this.canToggleDrone('player');

      slots.push({
        icon: ACTION_ICONS.weapons,
        label: 'Оружие',
        disabled: m.weapons.length === 0 && !m.stomp,
        dim: !hasWeapons,
        onClick: () => { this.submenu = 'weapons'; this.renderBottomBar(); },
      });
      slots.push({
        icon: ACTION_ICONS.movement,
        label: 'Перемещение',
        disabled: !hasMoves,
        onClick: () => { this.submenu = 'movement'; this.renderBottomBar(); },
      });
      slots.push({
        icon: ACTION_ICONS.specials,
        label: 'Спецспособности',
        disabled: !m.charge && !m.hook && !m.teleporter && !m.drone,
        dim: !hasSpecials,
        onClick: () => { this.submenu = 'specials'; this.renderBottomBar(); },
      });
      slots.push({
        kind: 'cooldown',
        icon: ACTION_ICONS.shutDown,
        label: m.heat > 0 ? `Охлаждение (−${Math.min(m.heat, m.heatCooling)} тепла)` : 'Пропуск хода',
        disabled: m.ap < 1 || m.shutdown,
        onClick: () => this.executePlayerAction({ type: m.heat > 0 ? 'cooldown' : 'skip' }),
      });
      this.setInfoText('Выберите действие');
    } else if (this.submenu === 'weapons') {
      slots.push({
        icon: ACTION_ICONS.back,
        label: 'Назад',
        isBack: true,
        onClick: () => { this.submenu = 'menu'; this.clearPreviews(); this.renderBottomBar(); },
      });
      for (const w of m.weapons) {
        const reason = this.getWeaponBlockReason('player', w);
        slots.push({
          kind: 'weapon',
          weapon: w,
          item: w.item,
          label: `${w.name} · Дал. ${rangeText(w.stats?.range)}`,
          disabled: Boolean(reason),
          blockReason: reason,
          usesLeft: w.usesLeft,
          maxUses: w.maxUses,
          onClick: () => {
            if (reason) {
              this.showError(reason === 'outOfRange' ? 'Цель вне дальности' : reason === 'notEnoughEnergy' ? 'Недостаточно энергии' : reason === 'usesDepleted' ? 'Заряды закончились' : reason === 'alreadyFired' ? 'Уже использовано в этом ходу' : 'Действие недоступно');
              return;
            }
            this.executePlayerAction({ type: 'weapon', weapon: w });
          },
        });
      }
      if (m.stomp) {
        const reason = this.getStompReason('player');
        slots.push({
          kind: 'stomp',
          weapon: m.stomp,
          icon: ACTION_ICONS.stomp,
          label: `${m.stomp.name} · Дал. ${rangeText(m.stomp.stats?.range)}`,
          disabled: Boolean(reason),
          blockReason: reason,
          onClick: () => {
            if (reason) {
              this.showError(reason === 'outOfRange' ? 'Топот работает только вплотную' : 'Действие недоступно');
              return;
            }
            this.executePlayerAction({ type: 'stomp', weapon: m.stomp });
          },
        });
      }
      this.setInfoText('Выберите оружие');
    } else if (this.submenu === 'movement') {
      slots.push({
        icon: ACTION_ICONS.back,
        label: 'Назад',
        isBack: true,
        onClick: () => { this.submenu = 'menu'; this.clearPreviews(); this.renderBottomBar(); },
      });
      const addM = (icon, fallbackIcon, mirrorFallback, label, dir, kind, enabled) => {
        slots.push({
          kind,
          dir,
          icon,
          fallbackIcon,
          fallbackMirror: mirrorFallback,
          label,
          disabled: !enabled,
          blockReason: enabled ? null : 'blockedMove',
          onClick: () => {
            if (!enabled) { this.showError('Путь заблокирован'); return; }
            this.executePlayerAction({ type: kind, dir });
          },
        });
      };
      addM(ACTION_ICONS.walkLeft, ACTION_ICONS.walkRight, true, `Шаг влево (${m.walk})`, -1, 'walk', this.canWalk('player', -1));
      addM(ACTION_ICONS.walkRight, null, false, `Шаг вправо (${m.walk})`, 1, 'walk', this.canWalk('player', 1));
      addM(ACTION_ICONS.jumpLeft, ACTION_ICONS.jumpRight, true, `Прыжок влево (${m.jump})`, -1, 'jump', this.canJump('player', -1));
      addM(ACTION_ICONS.jumpRight, null, false, `Прыжок вправо (${m.jump})`, 1, 'jump', this.canJump('player', 1));

      const validCells = [];
      for (const d of [-1, 1]) {
        const wC = this.getWalkTarget('player', d);
        const jC = this.getJumpTarget('player', d);
        if (this.canWalk('player', d) && wC !== null) { validCells.push(wC); }
        if (this.canJump('player', d) && jC !== null && !validCells.includes(jC)) { validCells.push(jC); }
      }
      this.renderer?.setHighlight(validCells, 'green', 'move');
      this.setInfoText('Выберите направление или нажмите на клетку');
    } else if (this.submenu === 'specials') {
      slots.push({
        icon: ACTION_ICONS.back,
        label: 'Назад',
        isBack: true,
        onClick: () => { this.submenu = 'menu'; this.clearPreviews(); this.renderBottomBar(); },
      });
      if (m.charge) {
        const r = this.getSpecialBlockReason('player', 'charge');
        slots.push({
          kind: 'charge',
          item: m.charge.item,
          icon: ACTION_ICONS.charge,
          label: 'Рывок (Charge)',
          disabled: Boolean(r),
          blockReason: r,
          usesLeft: m.charge.usesLeft,
          maxUses: m.charge.maxUses,
          onClick: () => {
            if (r) { this.showError('Рывок сейчас недоступен'); return; }
            this.executePlayerAction({ type: 'charge' });
          },
        });
      }
      if (m.hook) {
        const r = this.getSpecialBlockReason('player', 'hook');
        slots.push({
          kind: 'hook',
          item: m.hook.item,
          icon: ACTION_ICONS.hook,
          label: 'Гарпун (Hook)',
          disabled: Boolean(r),
          blockReason: r,
          usesLeft: m.hook.usesLeft,
          maxUses: m.hook.maxUses,
          onClick: () => {
            if (r) { this.showError('Гарпун сейчас недоступен'); return; }
            this.executePlayerAction({ type: 'hook' });
          },
        });
      }
      if (m.teleporter) {
        const r = this.getSpecialBlockReason('player', 'teleporter');
        slots.push({
          kind: 'teleport',
          item: m.teleporter.item,
          icon: ACTION_ICONS.teleport,
          label: 'Телепорт',
          disabled: Boolean(r),
          blockReason: r,
          usesLeft: m.teleporter.usesLeft,
          maxUses: m.teleporter.maxUses,
          onClick: () => {
            if (r) { this.showError('Телепорт сейчас недоступен'); return; }
            this.submenu = 'teleport';
            this.renderer?.setHighlight(this.getTeleportCells('player'), 'green', 'teleport');
            this.renderBottomBar();
          },
        });
      }
      if (m.drone) {
        slots.push({
          kind: 'drone',
          item: m.drone.item,
          icon: ACTION_ICONS.drone,
          label: m.drone.active ? 'Дрон: ВКЛ' : 'Дрон: ВЫКЛ',
          droneState: m.drone.active ? 'on' : 'off',
          onClick: () => this.executePlayerAction({ type: 'drone' }),
        });
      }
      this.setInfoText('Спецспособности');
    } else if (this.submenu === 'teleport') {
      slots.push({
        icon: ACTION_ICONS.cancel,
        label: 'Отмена телепорта',
        isCancel: true,
        onClick: () => {
          this.submenu = 'specials';
          this.clearPreviews();
          this.renderBottomBar();
        },
      });
      this.setInfoText('Нажмите на подсвеченную клетку арены для телепорта');
    }

    const useTen = slots.length > BATTLE.MAX_BUTTONS_WITH_AUTOPILOT;
    if (this.dom.autoplayPanel) { this.dom.autoplayPanel.hidden = useTen; }
    const targetSlots = useTen ? BATTLE.MAX_BUTTONS_IN_ROW : BATTLE.MAX_BUTTONS_WITH_AUTOPILOT;
    while (slots.length < targetSlots) { slots.push({ blank: true }); }

    const blankUrl = uiUrl(BATTLE_UI.blankButton, 1);

    slots.forEach((b, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';

      if (b.blank) {
        btn.className = 'b-btn is-blank';
        btn.disabled = true;
        if (blankUrl) { btn.innerHTML = `<img src="${blankUrl}" alt="">`; }
        container.appendChild(btn);
        return;
      }

      btn.className = 'b-btn'
        + (b.disabled ? ' is-disabled' : '')
        + (b.isBack ? ' is-back' : '')
        + (b.isCancel ? ' is-cancel' : '');
      btn.title = b.label || '';

      const primarySrc = b.item ? itemUrl(b.item) : uiUrl(b.icon, 1);
      const fallbackSrc = b.fallbackIcon ? uiUrl(b.fallbackIcon, 1) : (b.icon ? uiUrl(b.icon, 1) : null);

      const img = document.createElement('img');
      img.className = 'b-btn-icon';
      img.alt = b.label || '';
      if (primarySrc) {
        img.src = primarySrc;
      } else if (fallbackSrc) {
        img.src = fallbackSrc;
        if (b.fallbackMirror) { img.classList.add('is-mirrored'); }
      }
      img.onerror = () => {
        if (fallbackSrc && img.getAttribute('src') !== fallbackSrc) {
          img.src = fallbackSrc;
          if (b.fallbackMirror) { img.classList.add('is-mirrored'); }
          return;
        }
        img.onerror = null;
      };
      btn.appendChild(img);

      const numEl = document.createElement('span');
      numEl.className = 'b-btn-num';
      numEl.textContent = idx === 9 ? '0' : String(idx + 1);
      btn.appendChild(numEl);

      if (typeof b.maxUses === 'number' && b.maxUses > 0 && b.maxUses <= 4) {
        const usesEl = document.createElement('div');
        usesEl.className = 'b-btn-uses';
        for (let i = 0; i < b.maxUses; i++) {
          const pip = document.createElement('span');
          pip.className = 'b-use-pip' + (i < b.usesLeft ? '' : ' used');
          usesEl.appendChild(pip);
        }
        btn.appendChild(usesEl);
      }

      if (b.droneState) {
        const st = document.createElement('span');
        st.className = `b-btn-state ${b.droneState}`;
        st.textContent = b.droneState === 'on' ? 'ON' : 'OFF';
        btn.appendChild(st);
      }

      if (b.blockReason) {
        if (b.blockReason === 'usesDepleted' || b.blockReason === 'alreadyFired') {
          const ov = document.createElement('div');
          ov.className = 'b-btn-block-overlay';
          ov.innerHTML = `<span class="b-btn-block-mark">${b.blockReason === 'usesDepleted' ? '0' : '✓'}</span>`;
          btn.appendChild(ov);
        } else {
          const iconMap = {
            outOfRange: STAT_ICONS.range,
            notEnoughEnergy: STAT_ICONS.energy,
            notEnoughHP: STAT_ICONS.backfire,
            blockedMove: STAT_ICONS.walk,
          };
          const lockUrl = uiUrl(iconMap[b.blockReason], 1);
          if (lockUrl) {
            const locks = document.createElement('div');
            locks.className = 'b-btn-locks';
            locks.innerHTML = `<img class="b-lock-ico" src="${lockUrl}" alt="">`;
            btn.appendChild(locks);
          }
        }
      }

      btn.addEventListener('pointerenter', () => {
        this.setInfoText(b.label);
        const now = performance.now();
        if (now - this.hoverTick > 90) {
          this.hoverTick = now;
          playSfxSafe(SFX.hover);
        }
        this.applyButtonPreview(b);
      });

      btn.addEventListener('pointerleave', () => {
        this.clearPreviews();
      });

      btn.addEventListener('pointerdown', (e) => {
        if (e.pointerType !== 'touch') { return; }
        clearTimeout(this.holdTimer);
        this.holdTriggered = false;
        this.holdTimer = setTimeout(() => {
          this.holdTriggered = true;
          this.setInfoText(b.label);
          this.applyButtonPreview(b);
        }, BATTLE.MOBILE_TOOLTIP_HOLD_FRAMES * (1000 / ANIM.FPS));
      });

      const cancelHold = () => {
        clearTimeout(this.holdTimer);
      };
      btn.addEventListener('pointerup', cancelHold);
      btn.addEventListener('pointercancel', cancelHold);

      btn.addEventListener('click', (e) => {
        if (this.holdTriggered) {
          this.holdTriggered = false;
          e.preventDefault();
          return;
        }
        playSfxSafe(SFX.click);
        b.onClick?.();
      });

      container.appendChild(btn);
    });
  }

  destroy() {
    this.destroyed = true;
    this.stopTurnTimer();
    clearTimeout(this.holdTimer);
    clearTimeout(this._bannerT);
    clearTimeout(this._annT);
    clearTimeout(this._errT);
    this.unsubFns.forEach((fn) => fn());
    this.unsubFns = [];
    this.renderer?.destroy();
    Audio.stopMusic();
  }
}

export async function startBattle(cfg = {}) {
  stopBattle();
  window.showScreen?.('battle');
  activeBattle = new Battle(cfg);
  await activeBattle.start();
  return activeBattle;
}

export function stopBattle() {
  if (activeBattle) {
    activeBattle.destroy();
    activeBattle = null;
  }
}

export function isActive() {
  return Boolean(activeBattle && !activeBattle.state.over);
}

export function BATTLE_VERIFY() {
  return {
    stageW: ARENA.STAGE_WIDTH,
    stageH: ARENA.STAGE_HEIGHT,
    groundY: ARENA.GROUND_Y,
    fps: ANIM.FPS,
    cells: ARENA.CELL_COUNT,
    active: isActive(),
  };
}
