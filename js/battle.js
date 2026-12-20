// ============ Super Mechs Web — js/battle.js (v5.2, Stage 1: AP init, Energy/Heat number format, original block icons) ============
// Пошаговый бой по BMScreenBattle.as, BMBattleManager.as, BMScreenBattleInterfaceTop.as,
// BMScreenBattleInterfaceBottom.as, BMScreenBattleOptions.as, BMBattleTimerDisplay.as,
// BMAutoplayAndGameSpeedPanel.as, BMButtonBattle.as, BMMechBattleTooltip.as, BMScreenConfirmation.as (800x480 @ 30 FPS).

import * as AI from './ai.js';
import * as Assets from './assets.js';
import * as Audio from './audio.js';
import {
  ACTION_ICONS,
  ANIM,
  ARENA,
  BATTLE,
  BATTLE_MENU_SPRITES,
  BATTLE_UI,
  CLEAN_UI,
  CLEAN_UI_V2,
  MULTI_FRAME_UI,
  PATHS,
  SFX,
  STAT_ICONS,
  urlItemImage,
} from './config.js';
import * as Items from './items.js';
import { createRenderer } from './render.js';

const MAX_CELL = ARENA.CELL_COUNT - 1;
const OPTIONS_STORAGE_KEY = 'smw_battle_options_v1';
const PARTICLE_LABELS = ['Выкл.', 'Низкий', 'Средний', 'Высокий'];
const QUALITY_LABEL = 'Высокий';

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

function detectTouchDevice() {
  return Boolean(
    (typeof window !== 'undefined' && 'ontouchstart' in window)
    || (typeof navigator !== 'undefined' && navigator.maxTouchPoints > 0)
    || (typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(pointer: coarse)').matches),
  );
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
  if (!name) { return null; }
  const entry = Assets.getUiCatalogEntry(name);
  if (entry) { return Assets.resolveAssetUrl('ui', name, frame); }
  const mf = MULTI_FRAME_UI[name];
  if (mf && mf > 1) {
    const safeF = Math.max(1, Math.min(frame, mf));
    return `${PATHS.ui}${name}/${safeF}.png`;
  }
  return null;
}

function directUiFrameUrl(name, frame = 1) {
  return uiUrl(name, frame) || `${PATHS.ui}${name}/${frame}.png`;
}

function icoImg(statKey) {
  const u = uiUrl(statKey, 1) || `${PATHS.ui}${statKey}.png`;
  return u ? `<img class="bmt-ico" src="${u}" alt="">` : '';
}

// mcActionPoint_111: кадр 1 = доступная точка, кадр 2 = потраченная (AP HUD и mcUses1..4 на кнопках)
function apDotUrl(active) {
  return (active ? CLEAN_UI_V2.apDotAvail : CLEAN_UI_V2.apDotUsed)
    || directUiFrameUrl(BATTLE_UI.apPoint, active ? 1 : 2);
}

function usePipHtml(active) {
  const u = apDotUrl(active);
  if (u) { return `<img class="b-use-pip-img${active ? '' : ' used'}" src="${u}" alt="">`; }
  return `<span class="b-use-pip${active ? '' : ' used'}"></span>`;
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
  if (Array.isArray(raw?.side)) {
    raw.side.forEach((w, i) => {
      if (w) { weapons.push(makeUsesObj(w, `side${i + 1}`)); }
    });
  }
  if (Array.isArray(raw?.top)) {
    raw.top.forEach((w, i) => {
      if (w) { weapons.push(makeUsesObj(w, `top${i + 1}`)); }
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

function damageIconByElement(el) {
  if (el === 'EXPLOSIVE') { return STAT_ICONS.expDmg; }
  if (el === 'ELECTRIC') { return STAT_ICONS.eleDmg; }
  return STAT_ICONS.phyDmg;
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
    // Оригинальный скриншот (01_battle_main): до своего хода у врага обе AP-точки залиты ("available")
    enemyMech.ap = ARENA.AP_MAX;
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

    this.submenu = 'menu'; // 'menu' | 'weapons' | 'movement' | 'moveToStep' | 'specials' | 'teleport'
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
      hudCenterBg: q('hud-center-bg'),
      clockHousing: q('hud-clock-housing'),
      hudPlayer: q('hud-player'),
      hudEnemy: q('hud-enemy'),
      pFrame: q('hud-player-frame'),
      eFrame: q('hud-enemy-frame'),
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
      timer10s: q('hud-timer-10s'),
      timer1s: q('hud-timer-1s'),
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
      bottomRow: q('battle-bottom-row'),
      infoText: q('battle-info-text'),
      buttons: q('battle-buttons'),
      autoplayPanel: q('battle-autoplay-panel'),
      btnAutoplay: q('btn-battle-autoplay'),
      btnSpeed: q('btn-battle-speed'),
      optBg: q('battle-options-bg'),
      optLines: q('battle-options-lines'),
      optClose: q('battle-options-close'),
      optMusic: q('opt-music-toggle'),
      optSfx: q('opt-sfx-toggle'),
      optBreathing: q('opt-breathing-toggle'),
      optQualityLabel: q('opt-quality-label'),
      optParticlesMinus: q('opt-particles-minus'),
      optParticlesLabel: q('opt-particles-label'),
      optParticlesPlus: q('opt-particles-plus'),
      quitBg: q('battle-quit-bg'),
      quitCancel: q('quit-cancel'),
      quitConfirm: q('quit-confirm'),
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
    if (typeof document !== 'undefined' && document.body) {
      document.body.classList.toggle('is-touch', detectTouchDevice());
    }

    await Assets.loadUiCatalog();
    if (this.destroyed) { return; }

    this.preloadClockDigits();
    this.setupStaticIcons();
    this.bindEvents();
    this.syncOptionsModal();
    this.syncAutoplayPanel();
    this.syncZoomButtons();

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

  preloadClockDigits() {
    const frames = [32];
    for (let i = 2; i <= 31; i++) { frames.push(i); }
    for (const f of frames) {
      Assets.loadImage(directUiFrameUrl(BATTLE_UI.clockNumber, f)).catch(() => {});
    }
    for (const u of [
      CLEAN_UI_V2.barFillYellow,
      CLEAN_UI_V2.barFillBlue,
      CLEAN_UI_V2.barFillOrange2,
      CLEAN_UI_V2.barFillRed,
      CLEAN_UI_V2.btnRegularBlue,
      CLEAN_UI_V2.battleOptionsMarker,
      CLEAN_UI_V2.confirmationBg,
      CLEAN_UI_V2.btnPictureA,
      CLEAN_UI_V2.btnPictureB,
      CLEAN_UI_V2.btnPictureC,
      CLEAN_UI_V2.btnPictureD,
      CLEAN_UI_V2.btnPictureE,
      CLEAN_UI_V2.btnPictureF,
      CLEAN_UI_V2.btnPictureI,
      CLEAN_UI_V2.iconCheck,
      CLEAN_UI_V2.iconCancel,
      CLEAN_UI_V2.apDotAvail,
      CLEAN_UI_V2.apDotUsed,
      BATTLE_MENU_SPRITES.btnBlockedBg,
    ]) {
      if (u) { Assets.loadImage(u).catch(() => {}); }
    }
  }

  setupStaticIcons() {
    if (this.dom.pFrame) {
      this.dom.pFrame.src = CLEAN_UI.battleHudLeft || BATTLE_MENU_SPRITES.topHudLeft;
    }
    if (this.dom.eFrame) {
      this.dom.eFrame.src = CLEAN_UI.battleHudRight || BATTLE_MENU_SPRITES.topHudRight;
    }
    if (this.dom.clockHousing) {
      this.dom.clockHousing.src = CLEAN_UI.battleClockHousing || `${PATHS.uiClean}battle_clock_housing_clean.png`;
    }
    if (this.dom.hudCenterBg && BATTLE_MENU_SPRITES.topCenterBezel) {
      this.dom.hudCenterBg.src = BATTLE_MENU_SPRITES.topCenterBezel;
    }
    if (this.dom.bottomRow) {
      const trayUrl = CLEAN_UI_V2.battleBottomTray || BATTLE_MENU_SPRITES.bottomTray;
      if (trayUrl) {
        this.dom.bottomRow.classList.add('has-skin');
        this.dom.bottomRow.style.backgroundImage = `url("${trayUrl}")`;
      }
    }
    if (this.dom.optBg) {
      this.dom.optBg.src = CLEAN_UI_V2.battleOptionsBgOnly || CLEAN_UI.battleOptionsBg;
    }
    if (this.dom.optLines) {
      this.dom.optLines.src = CLEAN_UI_V2.battleOptionsLines || CLEAN_UI.battleOptionsLines;
    }
    if (this.dom.quitBg) {
      this.dom.quitBg.src = CLEAN_UI_V2.confirmationBg;
    }
    if (this.dom.optQualityLabel) {
      this.dom.optQualityLabel.textContent = QUALITY_LABEL;
    }

    const setBtnIcon = (btn, cleanBgUrl, fallbackBgName, cleanIconUrl, fallbackIconName, fallbackTxt) => {
      if (!btn) { return; }
      const bgUrl = cleanBgUrl || uiUrl(fallbackBgName, 1);
      const iconUrl = cleanIconUrl || uiUrl(fallbackIconName, 1);
      if (bgUrl) {
        btn.classList.add('has-skin');
        btn.style.backgroundImage = `url("${bgUrl}")`;
      } else {
        btn.classList.remove('has-skin');
        btn.style.backgroundImage = '';
      }
      if (iconUrl) {
        btn.innerHTML = `<img src="${iconUrl}" alt="${fallbackTxt || ''}">`;
      } else if (fallbackTxt) {
        btn.textContent = fallbackTxt;
      }
    };

    // Чистые btn_picture*_clean.png (без слоя disabledEffect) из sorted/ui_clean/v2/
    setBtnIcon(this.dom.btnZoomIn, CLEAN_UI_V2.btnPictureI, BATTLE_UI.topBtnBg, CLEAN_UI_V2.iconZoomIn, BATTLE_UI.zoomIn, '+');
    setBtnIcon(this.dom.btnZoomOut, CLEAN_UI_V2.btnPictureI, BATTLE_UI.topBtnBg, CLEAN_UI_V2.iconZoomOut, BATTLE_UI.zoomOut, '−');
    setBtnIcon(this.dom.btnOptions, CLEAN_UI_V2.btnPictureI, BATTLE_UI.topBtnBg, CLEAN_UI_V2.iconOptions, BATTLE_UI.options, '⚙');
    setBtnIcon(this.dom.btnLeave, CLEAN_UI_V2.btnPictureC, BATTLE_UI.topBtnQuitBg, CLEAN_UI_V2.iconQuit, BATTLE_UI.quit, '✕');

    setBtnIcon(this.dom.optClose, CLEAN_UI_V2.btnPictureE, null, CLEAN_UI_V2.iconCancel, BATTLE_UI.cancel, '✕');
    setBtnIcon(this.dom.optParticlesMinus, CLEAN_UI_V2.btnPictureE, null, CLEAN_UI_V2.iconMinus, BATTLE_UI.minus, '−');
    setBtnIcon(this.dom.optParticlesPlus, CLEAN_UI_V2.btnPictureE, null, CLEAN_UI_V2.iconPlus, BATTLE_UI.plus, '+');

    setBtnIcon(this.dom.quitCancel, CLEAN_UI_V2.btnPictureC, null, CLEAN_UI_V2.iconCancel, BATTLE_UI.cancel, '✕');
    setBtnIcon(this.dom.quitConfirm, CLEAN_UI_V2.btnPictureD, null, CLEAN_UI_V2.iconCheck, null, '✓');

    const ohUrl = uiUrl(BATTLE_UI.overheat, 1);
    for (const el of [this.dom.pOverheat, this.dom.eOverheat]) {
      if (el && ohUrl) {
        el.style.backgroundImage = `url("${ohUrl}")`;
      }
    }

    const eIconUrl = uiUrl(STAT_ICONS.energy, 1) || `${PATHS.ui}${STAT_ICONS.energy}.png`;
    const hIconUrl = uiUrl(STAT_ICONS.heat, 1) || `${PATHS.ui}${STAT_ICONS.heat}.png`;
    for (const img of [this.dom.pIconEnergy, this.dom.eIconEnergy]) {
      if (img && eIconUrl) { img.src = eIconUrl; }
    }
    for (const img of [this.dom.pIconHeat, this.dom.eIconHeat]) {
      if (img && hIconUrl) { img.src = hIconUrl; }
    }
  }

  syncZoomButtons() {
    const mode = this.renderer ? this.renderer.getZoomMode() : 'auto';
    const isOut = mode === 'out';
    if (this.dom.btnZoomOut) { this.dom.btnZoomOut.hidden = isOut; }
    if (this.dom.btnZoomIn) { this.dom.btnZoomIn.hidden = !isOut; }
  }

  bindSideCtrlSkin(btn, getSkinName, fallbackHtml) {
    if (!btn) { return; }
    const skin = getSkinName();
    const u1 = directUiFrameUrl(skin, 1);
    if (!u1) {
      btn.classList.remove('has-skin');
      btn.innerHTML = fallbackHtml();
      return;
    }
    btn.classList.add('has-skin');
    btn.innerHTML = `<img class="b-side-ctrl-img" src="${u1}" alt="">`;
  }

  bindSideCtrlEvents(btn, getSkinName) {
    if (!btn) { return; }
    const setFrame = (frame) => {
      const img = btn.querySelector('.b-side-ctrl-img');
      if (!img) { return; }
      const u = directUiFrameUrl(getSkinName(), frame);
      if (u) { img.src = u; }
    };
    const on = (ev, fn) => {
      btn.addEventListener(ev, fn);
      this.unsubFns.push(() => btn.removeEventListener(ev, fn));
    };
    on('pointerenter', (e) => { if (e.pointerType !== 'touch') { setFrame(2); } });
    on('pointerleave', () => setFrame(1));
    on('pointerdown', () => setFrame(3));
    on('pointerup', () => setFrame(1));
    on('pointercancel', () => setFrame(1));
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
      this.syncZoomButtons();
    });
    on(this.dom.btnZoomOut, 'click', () => {
      playSfxSafe(SFX.click);
      this.renderer?.zoomOut();
      this.syncZoomButtons();
    });
    on(this.dom.btnOptions, 'click', () => {
      playSfxSafe(SFX.click);
      this.syncOptionsModal();
      window.openModal?.('battle-options-modal');
    });
    on(this.dom.optClose, 'click', () => {
      playSfxSafe(SFX.click);
      window.closeModal?.('battle-options-modal');
    });
    on(this.dom.btnLeave, 'click', () => {
      playSfxSafe(SFX.click);
      if (document.getElementById('battle-quit-modal')) {
        window.openModal?.('battle-quit-modal');
      } else {
        this.forfeit();
      }
    });
    on(this.dom.quitCancel, 'click', () => {
      playSfxSafe(SFX.click);
      window.closeModal?.('battle-quit-modal');
    });
    on(this.dom.quitConfirm, 'click', () => {
      playSfxSafe(SFX.click);
      window.closeModal?.('battle-quit-modal');
      this.forfeit();
    });

    this.bindSideCtrlEvents(
      this.dom.btnAutoplay,
      () => (this.autoplay ? BATTLE_UI.autopilotOff : BATTLE_UI.autopilotOn),
    );
    this.bindSideCtrlEvents(
      this.dom.btnSpeed,
      () => (this.speedMultiplier === 2 ? BATTLE_UI.speed2x : BATTLE_UI.speed1x),
    );

    on(this.dom.btnAutoplay, 'click', () => {
      playSfxSafe(SFX.click);
      this.autoplay = !this.autoplay;
      this.persistOptions();
      this.syncAutoplayPanel();
      if (this.autoplay && this.state.turn === 'player' && !this.busy && !this.state.over) {
        this.runAutoplayTurn();
      }
    });

    on(this.dom.btnSpeed, 'click', () => {
      playSfxSafe(SFX.click);
      this.speedMultiplier = this.speedMultiplier === 1 ? 2 : 1;
      this.persistOptions();
      this.syncAutoplayPanel();
    });

    on(this.dom.optMusic, 'click', (e) => {
      const choiceBtn = e.target.closest('[data-choice]');
      if (!choiceBtn) { return; }
      const want = choiceBtn.dataset.choice === 'on';
      if (Audio.isMusicEnabled() === want) { return; }
      Audio.setMusicEnabled(want);
      playSfxSafe(SFX.click);
      this.syncOptionsModal();
    });
    on(this.dom.optSfx, 'click', (e) => {
      const choiceBtn = e.target.closest('[data-choice]');
      if (!choiceBtn) { return; }
      const want = choiceBtn.dataset.choice === 'on';
      if (Audio.isSfxEnabled() === want) { return; }
      Audio.setSfxEnabled(want);
      playSfxSafe(SFX.click);
      this.syncOptionsModal();
    });
    on(this.dom.optBreathing, 'click', (e) => {
      const choiceBtn = e.target.closest('[data-choice]');
      if (!choiceBtn) { return; }
      const want = choiceBtn.dataset.choice === 'on';
      if (this.breathingEnabled === want) { return; }
      this.breathingEnabled = want;
      playSfxSafe(SFX.click);
      this.persistOptions();
      this.syncOptionsModal();
    });
    on(this.dom.optParticlesMinus, 'click', () => {
      if (this.particlesLevel <= 0) { return; }
      playSfxSafe(SFX.click);
      this.particlesLevel = Math.max(0, this.particlesLevel - 1);
      this.persistOptions();
      this.syncOptionsModal();
    });
    on(this.dom.optParticlesPlus, 'click', () => {
      if (this.particlesLevel >= 3) { return; }
      playSfxSafe(SFX.click);
      this.particlesLevel = Math.min(3, this.particlesLevel + 1);
      this.persistOptions();
      this.syncOptionsModal();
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

    // Top HUD bar tooltips
    const topBars = document.querySelectorAll('#battle-top [data-hud-tip]');
    topBars.forEach((el) => {
      on(el, 'pointerenter', () => this.showHudBarTooltip(el.dataset.hudTip));
      on(el, 'pointerleave', () => this.hideHudBarTooltip());
      on(el, 'click', () => {
        this.showHudBarTooltip(el.dataset.hudTip);
        setTimeout(() => this.hideHudBarTooltip(), 1800);
      });
    });

    // Arena canvas pointer move & tap (teleport + movement / moveToStep cells)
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

      if (this.submenu === 'movement' || this.submenu === 'moveToStep') {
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

  // BMScreenBattleOptions: синяя кнопка 06_blue (.bopt-choice-bg, z-index 1) поверх оранжевого маркера (z-index 0)
  syncOptionsModal() {
    const musicOn = Audio.isMusicEnabled();
    const sfxOn = Audio.isSfxEnabled();
    const blueSkin = CLEAN_UI_V2.btnRegularBlue;
    const markerUrl = CLEAN_UI_V2.battleOptionsMarker;

    const syncGroup = (groupEl, isOn) => {
      if (!groupEl) { return; }
      let choiceBtns = groupEl.querySelectorAll('.bopt-choice-btn');
      if (choiceBtns.length < 2) {
        groupEl.innerHTML = '<button type="button" class="bopt-choice-btn" data-choice="off"><span class="bopt-choice-txt">Выключить</span></button>'
          + '<button type="button" class="bopt-choice-btn" data-choice="on"><span class="bopt-choice-txt">Включить</span></button>';
        choiceBtns = groupEl.querySelectorAll('.bopt-choice-btn');
      }
      choiceBtns.forEach((btn) => {
        const active = (btn.dataset.choice === 'on') === Boolean(isOn);
        btn.classList.toggle('is-active', active);

        let txt = btn.querySelector('.bopt-choice-txt');
        if (!txt) {
          const label = btn.textContent.trim() || (btn.dataset.choice === 'on' ? 'Включить' : 'Выключить');
          Array.from(btn.childNodes).forEach((n) => { if (n.nodeType === 3) { n.remove(); } });
          txt = document.createElement('span');
          txt.className = 'bopt-choice-txt';
          txt.textContent = label;
          btn.appendChild(txt);
        }

        let bg = btn.querySelector('.bopt-choice-bg');
        if (!bg) {
          bg = document.createElement('img');
          bg.className = 'bopt-choice-bg';
          bg.alt = '';
          btn.insertBefore(bg, btn.firstChild);
        }
        if (blueSkin && bg.getAttribute('src') !== blueSkin) { bg.src = blueSkin; }

        let marker = btn.querySelector('.bopt-marker');
        if (active && markerUrl) {
          if (!marker) {
            marker = document.createElement('img');
            marker.className = 'bopt-marker';
            marker.alt = '';
            btn.insertBefore(marker, btn.firstChild);
          }
          if (marker.getAttribute('src') !== markerUrl) { marker.src = markerUrl; }
        } else if (marker) {
          marker.remove();
        }
      });
    };

    syncGroup(this.dom.optMusic, musicOn);
    syncGroup(this.dom.optSfx, sfxOn);
    syncGroup(this.dom.optBreathing, this.breathingEnabled);

    if (this.dom.optQualityLabel) {
      this.dom.optQualityLabel.textContent = QUALITY_LABEL;
    }
    if (this.dom.optParticlesLabel) {
      this.dom.optParticlesLabel.textContent = PARTICLE_LABELS[this.particlesLevel] || QUALITY_LABEL;
    }
    this.dom.optParticlesMinus?.classList.toggle('is-limit', this.particlesLevel <= 0);
    this.dom.optParticlesPlus?.classList.toggle('is-limit', this.particlesLevel >= 3);
  }

  syncAutoplayPanel() {
    if (this.dom.btnAutoplay) {
      this.dom.btnAutoplay.classList.toggle('active', this.autoplay);
      this.bindSideCtrlSkin(
        this.dom.btnAutoplay,
        () => (this.autoplay ? BATTLE_UI.autopilotOff : BATTLE_UI.autopilotOn),
        () => (this.autoplay ? '❚❚' : '▶'),
      );
    }
    if (this.dom.btnSpeed) {
      this.dom.btnSpeed.classList.toggle('fast', this.speedMultiplier === 2);
      this.bindSideCtrlSkin(
        this.dom.btnSpeed,
        () => (this.speedMultiplier === 2 ? BATTLE_UI.speed2x : BATTLE_UI.speed1x),
        () => `X${this.speedMultiplier}`,
      );
    }
  }

  // ---------- Turn Flow & 7-Segment Clock (clockNumber_151) ----------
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
    const d10El = this.dom.timer10s;
    const d1El = this.dom.timer1s;
    if (!el) { return; }

    const isOff = this.state.turn !== 'player' || this.state.over;
    if (isOff) {
      el.className = 'hud-timer off';
      const grayUrl = CLEAN_UI_V2.clockGray8 || directUiFrameUrl(BATTLE_UI.clockNumber, 32);
      if (d10El && grayUrl) { d10El.src = grayUrl; }
      if (d1El && grayUrl) { d1El.src = grayUrl; }
      return;
    }

    const sec = clamp(this.turnSecondsLeft, 0, 99);
    const maxSec = BATTLE.TURN_TIMER_SECONDS;
    // clockNumber_151: 2..11=green 0..9, 12..21=yellow 0..9, 22..31=red 0..9, 32=gray8
    let baseFrame = 2;
    let stateCls = '';
    if (sec <= maxSec * 0.25) {
      baseFrame = 22;
      stateCls = sec <= 0 ? ' alert' : ' danger';
    } else if (sec <= maxSec * 0.5) {
      baseFrame = 12;
      stateCls = ' warn';
    }

    el.className = 'hud-timer' + stateCls;
    const u10 = directUiFrameUrl(BATTLE_UI.clockNumber, baseFrame + Math.floor(sec / 10));
    const u1 = directUiFrameUrl(BATTLE_UI.clockNumber, baseFrame + (sec % 10));
    if (d10El && u10) { d10El.src = u10; }
    if (d1El && u1) { d1El.src = u1; }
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

  // В оригинале клик по заблокированной кнопке ничего не делает (disableClickFunction), а mcActionErrorMessage
  // показывается только при наведении и берёт тексты из языкового файла (error_*). Самодельные тексты убраны.
  showError(text) {
    void text;
    const el = this.dom.errorMsg;
    if (el) { el.hidden = true; el.textContent = ''; }
  }

  // Плашка mcInfoText в оригинале есть только в десктопной сборке (в mobile удаляется), тексты берутся из infoTextDB.
  // Самодельные подсказки убраны.
  setInfoText() {
    const el = this.dom.infoText;
    if (el) { el.hidden = true; el.textContent = ''; }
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
    this.renderer?.spawnEffect(fxName, toX, (this.renderer?.getGroundY() || ARENA.GROUND_Y) - (isStomp ? 32 : 70));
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
    window.closeModal?.('battle-quit-modal');
    window.closeModal?.('battle-options-modal');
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

    // BMScreenBattleInterfaceTop.as: HP = getNumberWithComma(HP) + " / " + getNumberWithComma(HPMax) (отрицательное HP — красным),
    // Energy/Heat = value + " / " + max без разделителя тысяч.
    const setBar = (sel, val, max, opts = {}) => {
      const bar = root.querySelector(sel);
      if (!bar) { return; }
      const fill = bar.querySelector('.hud-bar-fill');
      const txt = bar.querySelector('.hud-bar-text');
      const pct = max > 0 ? clamp((val / max) * 100, 0, 100) : 0;
      if (fill) {
        fill.style.width = `${pct}%`;
        if (opts.fillUrl) {
          fill.style.backgroundImage = `url("${opts.fillUrl}")`;
        }
      }
      if (txt) {
        const fmt = opts.plain ? (n) => String(Math.round(Number(n) || 0)) : fmtNum;
        if (opts.allowNeg && val < 0) {
          txt.innerHTML = `<span style="color:#ff0000">${fmt(val)}</span> / ${fmt(max)}`;
        } else {
          txt.textContent = `${fmt(val)} / ${fmt(max)}`;
        }
      }
      bar.classList.toggle('low', Boolean(opts.low));
      bar.classList.toggle('over', Boolean(opts.over));
    };

    const isLowHp = m.hpMax > 0 && m.hp / m.hpMax <= 0.25;
    setBar('.hud-hp', m.hp, m.hpMax, {
      low: isLowHp,
      allowNeg: true,
      fillUrl: isLowHp ? CLEAN_UI_V2.barFillRed : CLEAN_UI_V2.barFillYellow,
    });
    if (energyRow) { energyRow.hidden = m.energyMax <= 0; }
    if (m.energyMax > 0) {
      setBar('.hud-energy', m.energy, m.energyMax, {
        compact: true,
        plain: true,
        fillUrl: CLEAN_UI_V2.barFillBlue,
      });
    }
    const isOverHeat = m.heat > m.heatMax;
    setBar('.hud-heat', m.heat, m.heatMax, {
      compact: true,
      plain: true,
      over: isOverHeat,
      fillUrl: isOverHeat ? CLEAN_UI_V2.barFillRed : CLEAN_UI_V2.barFillOrange2,
    });

    if (ohEl) {
      const ratio = m.heatMax > 0 ? m.heat / m.heatMax : 0;
      if (ratio >= ANIM.OVERHEAT_WARNING_RATIO_SLOW) {
        ohEl.hidden = false;
        const isFast = ratio >= ANIM.OVERHEAT_WARNING_RATIO_FAST;
        ohEl.classList.toggle('fast', isFast);
        ohEl.classList.toggle('slow', !isFast);
        const ohFrameUrl = directUiFrameUrl(BATTLE_UI.overheat, isFast ? 3 : 2);
        if (ohFrameUrl) { ohEl.style.backgroundImage = `url("${ohFrameUrl}")`; }
      } else {
        ohEl.hidden = true;
      }
    }

    if (apEl) {
      apEl.innerHTML = '';
      const activeUrl = apDotUrl(true);
      const usedUrl = apDotUrl(false);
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
      const hasAnyResist = m.phyRes !== 0 || m.expRes !== 0 || m.eleRes !== 0;
      resEl.hidden = !hasAnyResist;
      if (hasAnyResist) {
        const list = [
          { val: m.phyRes, shield: BATTLE_MENU_SPRITES.resistShieldPhy, icon: STAT_ICONS.phyRes, title: 'Физ. защита' },
          { val: m.expRes, shield: BATTLE_MENU_SPRITES.resistShieldExp, icon: STAT_ICONS.expRes, title: 'Взрыв. защита' },
          { val: m.eleRes, shield: BATTLE_MENU_SPRITES.resistShieldEle, icon: STAT_ICONS.eleRes, title: 'Электр. защита' },
        ];
        for (const r of list) {
          const flag = document.createElement('span');
          const isZero = r.val === 0;
          const shieldUrl = r.shield || BATTLE_MENU_SPRITES.resistShieldPhy;
          flag.className = 'hud-res-flag'
            + (shieldUrl ? ' has-skin' : '')
            + (isZero ? ' is-empty' : '')
            + (r.val < 0 ? ' neg' : '');
          flag.title = r.title;
          if (shieldUrl) {
            flag.style.backgroundImage = `url("${shieldUrl}")`;
            flag.innerHTML = isZero ? '' : `<span>${r.val}</span>`;
          } else {
            const u = uiUrl(r.icon, 1);
            flag.innerHTML = (u ? `<img src="${u}" alt="">` : '') + (isZero ? '' : `<span>${r.val}</span>`);
          }
          resEl.appendChild(flag);
        }
      }
    }
  }

  // ---------- BMMechBattleTooltip (Left & Right preview cards with STAT_ICONS) ----------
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
    leftHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.range)}Дальность:</span><span class="bmt-v">${rMin === rMax ? rMin : `${rMin}–${rMax}`}</span></div>`;
    if (bf > 0) { leftHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.backfire)}Отдача HP:</span><span class="bmt-v dmg">−${bf}</span></div>`; }
    if (hCost > 0) { leftHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.heat)}Нагрев:</span><span class="bmt-v hea">+${hCost}</span></div>`; }
    if (eCost > 0) { leftHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.energy)}Энергия:</span><span class="bmt-v ene">−${eCost}</span></div>`; }
    if (s.advance) { leftHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.advance)}Рывок:</span><span class="bmt-v ok">+${s.advance}</span></div>`; }
    if (s.retreat) { leftHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.recoil)}Отход:</span><span class="bmt-v ok">−${s.retreat}</span></div>`; }
    if (w.maxUses > 0) {
      let pips = '';
      for (let i = 0; i < Math.min(5, w.maxUses); i++) {
        pips += usePipHtml(i < w.usesLeft);
      }
      leftHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.uses)}Заряды:</span><span class="bmt-uses">${pips}</span></div>`;
    }

    let rightHtml = `<div class="bmt-title">${o.name}</div>`;
    if (dmgMax > 0) {
      const dmgIco = icoImg(damageIconByElement(w.element));
      rightHtml += `<div class="bmt-row"><span class="bmt-k">${dmgIco}Урон HP:</span><span class="bmt-v dmg">${dmgMin === dmgMax ? `−${dmgMin}` : `−${dmgMin}..${dmgMax}`}</span></div>`;
      const resKey = w.element === 'EXPLOSIVE' ? STAT_ICONS.expRes : (w.element === 'ELECTRIC' ? STAT_ICONS.eleRes : STAT_ICONS.phyRes);
      const resVal = w.element === 'EXPLOSIVE' ? o.expRes : (w.element === 'ELECTRIC' ? o.eleRes : o.phyRes);
      if (resVal !== 0) {
        rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(resKey)}Сопр. цели:</span><span class="bmt-v">${resVal}</span></div>`;
      }
    }
    if (eneDmg) { rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.eneDmg)}Сжиг. EN:</span><span class="bmt-v ene">−${eneDmg}</span></div>`; }
    if (heaDmg) { rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.heaDmg)}Нагрев цели:</span><span class="bmt-v hea">+${heaDmg}</span></div>`; }
    if (s.phyResDmg) { rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.phyResDmg)}Сброс физ.:</span><span class="bmt-v dmg">−${rangeText(s.phyResDmg)}</span></div>`; }
    if (s.expResDmg) { rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.expResDmg)}Сброс взр.:</span><span class="bmt-v dmg">−${rangeText(s.expResDmg)}</span></div>`; }
    if (s.eleResDmg) { rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.eleResDmg)}Сброс электр.:</span><span class="bmt-v dmg">−${rangeText(s.eleResDmg)}</span></div>`; }
    if (s.push) { rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.push)}Отброс:</span><span class="bmt-v">${s.push}</span></div>`; }
    if (s.pull) { rightHtml += `<div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.pull)}Притяж.:</span><span class="bmt-v">${s.pull}</span></div>`; }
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
        leftHtml: `<div class="bmt-title">${b.label}</div><div class="bmt-row"><span class="bmt-k">${icoImg(b.kind === 'walk' ? STAT_ICONS.walk : STAT_ICONS.jump)}Шагов:</span><span class="bmt-v ok">${b.kind === 'walk' ? m.walk : m.jump}</span></div><div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.ap)}Цена:</span><span class="bmt-v">1 ОД</span></div>`,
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
        leftHtml: `<div class="bmt-title">Телепорт</div><div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.energy)}Энергия:</span><span class="bmt-v ene">−${m.teleporter?.stats?.eneCost || 0}</span></div>`,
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
        leftHtml: `<div class="bmt-title">Охлаждение</div><div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.heat)}Сброс нагрева:</span><span class="bmt-v ok">−${cooled}</span></div><div class="bmt-row"><span class="bmt-k">${icoImg(STAT_ICONS.ap)}Цена:</span><span class="bmt-v">1 ОД</span></div>`,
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

  // ---------- Action Builders (BMScreenBattleInterfaceBottom.as) ----------
  makeMoveBtn(kind, dir) {
    const m = this.state.player;
    const isLeft = dir < 0;
    const enabled = kind === 'walk' ? this.canWalk('player', dir) : this.canJump('player', dir);
    const icon = kind === 'walk'
      ? (isLeft ? ACTION_ICONS.walkLeft : ACTION_ICONS.walkRight)
      : (isLeft ? ACTION_ICONS.jumpLeft : ACTION_ICONS.jumpRight);
    const fallbackIcon = isLeft ? (kind === 'walk' ? ACTION_ICONS.walkRight : ACTION_ICONS.jumpRight) : null;
    const fallbackMirror = isLeft;
    const label = `${kind === 'walk' ? 'Шаг' : 'Прыжок'} ${isLeft ? 'влево' : 'вправо'} (${kind === 'walk' ? m.walk : m.jump})`;
    return {
      kind,
      dir,
      icon,
      fallbackIcon,
      fallbackMirror,
      label,
      disabled: !enabled,
      blockReason: enabled ? null : 'blockedMove',
      onClick: () => {
        if (!enabled) { this.showError('Путь заблокирован'); return; }
        this.executePlayerAction({ type: kind, dir });
      },
    };
  }

  makeWeaponBtn(w) {
    const reason = this.getWeaponBlockReason('player', w);
    return {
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
    };
  }

  makeStompBtn() {
    const m = this.state.player;
    if (!m.stomp) { return null; }
    const reason = this.getStompReason('player');
    return {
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
    };
  }

  makeSpecialBtns() {
    const m = this.state.player;
    const out = [];
    if (m.drone) {
      out.push({
        kind: 'drone',
        icon: ACTION_ICONS.drone,
        label: m.drone.active ? 'Дрон: ВКЛ' : 'Дрон: ВЫКЛ',
        droneState: m.drone.active ? 'on' : 'off',
        onClick: () => this.executePlayerAction({ type: 'drone' }),
      });
    }
    if (m.teleporter) {
      const r = this.getSpecialBlockReason('player', 'teleporter');
      out.push({
        kind: 'teleport',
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
    if (m.charge) {
      const r = this.getSpecialBlockReason('player', 'charge');
      out.push({
        kind: 'charge',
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
      out.push({
        kind: 'hook',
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
    return out;
  }

  makeShutdownBtn() {
    const m = this.state.player;
    return {
      kind: 'cooldown',
      icon: ACTION_ICONS.shutDown,
      label: m.heat > 0 ? `Охлаждение (−${Math.min(m.heat, m.heatCooling)} тепла)` : 'Пропуск хода',
      disabled: m.ap < 1 || m.shutdown,
      onClick: () => this.executePlayerAction({ type: m.heat > 0 ? 'cooldown' : 'skip' }),
    };
  }

  collectMoveToStepCells() {
    const valid = [];
    for (const d of [-1, 1]) {
      const wC = this.getWalkTarget('player', d);
      const jC = this.getJumpTarget('player', d);
      if (this.canWalk('player', d) && wC !== null) { valid.push(wC); }
      if (this.canJump('player', d) && jC !== null && !valid.includes(jC)) { valid.push(jC); }
    }
    return valid;
  }

  buildTotalActions() {
    const m = this.state.player;
    const total = [];
    if (m.walk > 0 || m.jump > 0) {
      if (m.jump > 0) {
        total.push(this.makeMoveBtn('jump', -1));
        total.push(this.makeMoveBtn('walk', -1));
        total.push(this.makeMoveBtn('walk', 1));
        total.push(this.makeMoveBtn('jump', 1));
      } else if (m.walk > 1) {
        total.push({
          icon: ACTION_ICONS.movement,
          label: 'Перемещение',
          disabled: !this.canWalk('player', -1) && !this.canWalk('player', 1),
          onClick: () => { this.submenu = 'moveToStep'; this.renderBottomBar(); },
        });
      } else {
        total.push(this.makeMoveBtn('walk', -1));
        total.push(this.makeMoveBtn('walk', 1));
      }
    }
    for (const w of m.weapons) { total.push(this.makeWeaponBtn(w)); }
    total.push(...this.makeSpecialBtns());
    const stomp = this.makeStompBtn();
    if (stomp) { total.push(stomp); }
    total.push(this.makeShutdownBtn());
    return total;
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
    const totalActions = this.buildTotalActions();
    const expanded = totalActions.length <= BATTLE.MAX_BUTTONS_WITH_AUTOPILOT;
    let slots = [];

    if (this.submenu === 'teleport') {
      slots.push({
        icon: ACTION_ICONS.cancel,
        label: 'Отмена телепорта',
        isCancel: true,
        onClick: () => {
          this.submenu = expanded ? 'menu' : 'specials';
          this.clearPreviews();
          this.renderBottomBar();
        },
      });
      this.setInfoText('');
    } else if (this.submenu === 'moveToStep') {
      slots.push({
        icon: ACTION_ICONS.cancel,
        label: 'Отмена',
        isCancel: true,
        onClick: () => {
          this.submenu = 'menu';
          this.clearPreviews();
          this.renderBottomBar();
        },
      });
      this.renderer?.setHighlight(this.collectMoveToStepCells(), 'green', 'move');
      this.setInfoText('');
    } else if (expanded && this.submenu === 'menu') {
      slots = totalActions;
      this.setInfoText('');
    } else if (this.submenu === 'menu') {
      const hasWeapons = m.weapons.some((w) => this.canUseWeapon('player', w));
      const hasMoves = this.canWalk('player', -1) || this.canWalk('player', 1) || this.canJump('player', -1) || this.canJump('player', 1);
      const hasSpecials = m.charge || m.hook || m.teleporter || m.drone;

      // Exact BMScreenBattleInterfaceBottom.as menu order:
      // movement -> weapons -> specials -> (kits/blank) -> stomp -> shutDown
      if (m.walk > 0 || m.jump > 0) {
        slots.push({
          icon: ACTION_ICONS.movement,
          label: 'Перемещение',
          disabled: !hasMoves,
          onClick: () => {
            if (m.jump === 0 || (m.walk >= 2 && m.jump >= 3)) {
              this.submenu = 'moveToStep';
            } else {
              this.submenu = 'movement';
            }
            this.renderBottomBar();
          },
        });
      } else {
        slots.push({ blank: true });
      }

      if (m.weapons.length > 0) {
        slots.push({
          icon: ACTION_ICONS.weapons,
          label: 'Оружие',
          disabled: false,
          dim: !hasWeapons,
          onClick: () => { this.submenu = 'weapons'; this.renderBottomBar(); },
        });
      } else {
        slots.push({ blank: true });
      }

      if (hasSpecials) {
        slots.push({
          icon: ACTION_ICONS.specials,
          label: 'Спецспособности',
          disabled: false,
          onClick: () => { this.submenu = 'specials'; this.renderBottomBar(); },
        });
      } else {
        slots.push({ blank: true });
      }

      slots.push({ blank: true }); // kits slot placeholder

      const stomp = this.makeStompBtn();
      slots.push(stomp || { blank: true });
      slots.push(this.makeShutdownBtn());
      this.setInfoText('');
    } else if (this.submenu === 'weapons') {
      slots.push({
        icon: ACTION_ICONS.back,
        label: 'Назад',
        isBack: true,
        onClick: () => { this.submenu = 'menu'; this.clearPreviews(); this.renderBottomBar(); },
      });
      for (const w of m.weapons) { slots.push(this.makeWeaponBtn(w)); }
      this.setInfoText('');
    } else if (this.submenu === 'movement') {
      slots.push({
        icon: ACTION_ICONS.back,
        label: 'Назад',
        isBack: true,
        onClick: () => { this.submenu = 'menu'; this.clearPreviews(); this.renderBottomBar(); },
      });
      slots.push(m.jump > 0 ? this.makeMoveBtn('jump', -1) : { blank: true });
      slots.push(this.makeMoveBtn('walk', -1));
      slots.push(this.makeMoveBtn('walk', 1));
      slots.push(m.jump > 0 ? this.makeMoveBtn('jump', 1) : { blank: true });
      // В оригинале при входе в меню движения пол остаётся чистым; подсветка появляется при наведении/удержании кнопки
      this.clearPreviews();
      this.setInfoText('');
    } else if (this.submenu === 'specials') {
      slots.push({
        icon: ACTION_ICONS.back,
        label: 'Назад',
        isBack: true,
        onClick: () => { this.submenu = 'menu'; this.clearPreviews(); this.renderBottomBar(); },
      });
      slots.push(...this.makeSpecialBtns());
      this.setInfoText('');
    }

    const useTen = slots.length > BATTLE.MAX_BUTTONS_WITH_AUTOPILOT;
    container.classList.toggle('is-ten', useTen);
    if (this.dom.autoplayPanel) { this.dom.autoplayPanel.hidden = useTen; }
    const targetSlots = useTen ? BATTLE.MAX_BUTTONS_IN_ROW : BATTLE.MAX_BUTTONS_WITH_AUTOPILOT;
    while (slots.length < targetSlots) { slots.push({ blank: true }); }

    const blankUrl = uiUrl(BATTLE_UI.blankButton, 1);
    const blockedBgUrl = BATTLE_MENU_SPRITES.btnBlockedBg;

    slots.forEach((b, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';

      if (b.blank) {
        btn.className = 'b-btn is-blank' + (blankUrl ? ' has-skin' : '');
        btn.disabled = true;
        if (blankUrl) { btn.innerHTML = `<img src="${blankUrl}" alt="">`; }
        container.appendChild(btn);
        return;
      }

      const upBg = BATTLE_MENU_SPRITES.btnUp;
      const downBg = BATTLE_MENU_SPRITES.btnDown;
      const hoverBg = BATTLE_MENU_SPRITES.btnHover;
      const hasSkin = Boolean(upBg && downBg);
      // BMButtonBattle.as: заблокированная кнопка = «нажатый» фон + накладка mcBlockedBackground (sp5284), иконка не темнеет
      const restBg = b.disabled ? downBg : upBg;

      btn.className = 'b-btn'
        + (hasSkin ? ' has-skin' : '')
        + (b.disabled ? ' is-disabled' : '')
        + (b.isBack ? ' is-back' : '')
        + (b.isCancel ? ' is-cancel' : '');
      btn.title = b.label || '';
      if (hasSkin && restBg) {
        btn.style.backgroundImage = `url("${restBg}")`;
      }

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

      if (b.disabled && blockedBgUrl) {
        const bgOv = document.createElement('img');
        bgOv.className = 'b-btn-blocked-bg';
        bgOv.src = blockedBgUrl;
        bgOv.alt = '';
        btn.appendChild(bgOv);
      }

      const numEl = document.createElement('span');
      numEl.className = 'b-btn-num';
      numEl.textContent = idx === 9 ? '0' : String(idx + 1);
      btn.appendChild(numEl);

      // mcUses1..4: mcActionPoint_111 (кадр 1 = заряд есть, кадр 2 = потрачен)
      if (typeof b.maxUses === 'number' && b.maxUses > 0 && b.maxUses <= 4) {
        const usesEl = document.createElement('div');
        usesEl.className = 'b-btn-uses';
        let pipsHtml = '';
        for (let i = 0; i < b.maxUses; i++) { pipsHtml += usePipHtml(i < b.usesLeft); }
        usesEl.innerHTML = pipsHtml;
        btn.appendChild(usesEl);
      }

      if (b.droneState) {
        const arrowSrc = b.droneState === 'on'
          ? BATTLE_MENU_SPRITES.btnDeactivateArrow
          : BATTLE_MENU_SPRITES.btnActivateArrow;
        if (arrowSrc) {
          const ar = document.createElement('img');
          ar.className = 'b-btn-drone-arrow';
          ar.src = arrowSrc;
          ar.alt = '';
          btn.appendChild(ar);
        }
        const st = document.createElement('span');
        st.className = `b-btn-state ${b.droneState}`;
        st.textContent = b.droneState === 'on' ? 'ON' : 'OFF';
        btn.appendChild(st);
      }

      if (b.blockReason) {
        if (b.blockReason === 'usesDepleted' || b.blockReason === 'alreadyFired') {
          const ov = document.createElement('div');
          ov.className = 'b-btn-block-overlay';
          if (BATTLE_MENU_SPRITES.btnBlockCross) {
            ov.innerHTML = `<img class="b-btn-block-cross" src="${BATTLE_MENU_SPRITES.btnBlockCross}" alt="">`;
          } else {
            ov.innerHTML = `<span class="b-btn-block-mark">${b.blockReason === 'usesDepleted' ? '0' : '✓'}</span>`;
          }
          btn.appendChild(ov);
        } else {
          // BMScreenBattleInterfaceBottom.refreshButton: недоступный шаг/прыжок = showOutOfRangeBlock (sp3756)
          const directSpriteMap = {
            outOfRange: BATTLE_MENU_SPRITES.btnBlockRange,
            blockedMove: BATTLE_MENU_SPRITES.btnBlockRange,
            notEnoughEnergy: BATTLE_MENU_SPRITES.btnBlockEnergy,
            notEnoughHP: BATTLE_MENU_SPRITES.btnBlockHp,
            notEnoughBullets: BATTLE_MENU_SPRITES.btnBlockBullets,
            notEnoughRockets: BATTLE_MENU_SPRITES.btnBlockRockets,
          };
          const fallbackIconMap = {
            outOfRange: STAT_ICONS.range,
            notEnoughEnergy: STAT_ICONS.energy,
            notEnoughHP: STAT_ICONS.backfire,
            blockedMove: STAT_ICONS.walk,
          };
          const lockUrl = directSpriteMap[b.blockReason] || uiUrl(fallbackIconMap[b.blockReason], 1);
          if (lockUrl) {
            const locks = document.createElement('div');
            locks.className = 'b-btn-locks';
            locks.innerHTML = `<img class="b-lock-ico" src="${lockUrl}" alt="">`;
            btn.appendChild(locks);
          }
        }
      }

      btn.addEventListener('pointerenter', (e) => {
        if (hasSkin && !b.disabled && hoverBg && e.pointerType !== 'touch') {
          btn.style.backgroundImage = `url("${hoverBg}")`;
        }
        this.setInfoText(b.label);
        const now = performance.now();
        if (now - this.hoverTick > 90) {
          this.hoverTick = now;
          playSfxSafe(SFX.hover);
        }
        this.applyButtonPreview(b);
      });

      btn.addEventListener('pointerleave', () => {
        if (hasSkin && restBg) { btn.style.backgroundImage = `url("${restBg}")`; }
        if (this.submenu !== 'teleport' && this.submenu !== 'moveToStep') {
          this.setInfoText('');
        }
        this.clearPreviews();
      });

      btn.addEventListener('pointerdown', (e) => {
        if (hasSkin && !b.disabled) { btn.style.backgroundImage = `url("${downBg}")`; }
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
        if (hasSkin && restBg) { btn.style.backgroundImage = `url("${restBg}")`; }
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
