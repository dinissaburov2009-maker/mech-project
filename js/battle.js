// ============ Super Mechs Web — js/battle.js (Stage 1: Battle 800x480) ============
// Пошаговая боевая система, верхний HUD, 10-кнопочное подменю BMButtonBattle,
// таймер 30с, настройки боя и интеграция с render.js / ai.js / audio.js.

import {
  ARENA,
  BATTLE,
  ANIM,
  ACTION_ICONS,
  STAT_ICONS,
  BATTLE_UI,
} from './config.js';
import * as Assets from './assets.js';
import * as Items from './items.js';
import * as Audio from './audio.js';
import * as AI from './ai.js';
import { createRenderer } from './render.js';

export const BATTLE_VERIFY = Object.freeze({
  stage: '800x480',
  apFirstTurn: ARENA.AP_FIRST_TURN_FIRST_PLAYER,
  apMax: ARENA.AP_MAX,
  timingsFps: ANIM.FPS,
  source: 'BMScreenBattle.as + BMScreenBattleInterfaceTop/Bottom.as + BMButtonBattle.as',
});

let activeBattle = null;

const clamp = (v, min, max) => Math.max(min, Math.min(max, v));
const randInt = (min, max) => min + Math.floor(Math.random() * (max - min + 1));

function uiUrl(name, frame = 1) {
  if (!name || !Assets.getUiCatalogEntry(name)) { return null; }
  return Assets.resolveAssetUrl('ui', name, frame);
}

function itemUrl(item) {
  return item ? Items.getItemImageUrl(item) : null;
}

function getRangeBounds(st) {
  if (!st || st.range === undefined || st.range === null) { return [0, 99]; }
  if (Array.isArray(st.range)) {
    return [Number(st.range[0]) || 0, Number(st.range[1] ?? st.range[0]) || 99];
  }
  const r = Number(st.range);
  return Number.isFinite(r) ? [r, r] : [0, 99];
}

function rollVal(val) {
  if (!val) { return 0; }
  if (Array.isArray(val)) {
    const a = Math.round(Number(val[0]) || 0);
    const b = Math.round(Number(val[1] ?? a) || 0);
    return randInt(Math.min(a, b), Math.max(a, b));
  }
  return Math.round(Number(val) || 0);
}

function normalizeBattleMech(raw, fallbackName = 'Мех') {
  const stats = (raw && raw.stats) || {};
  const items = (raw && raw.items) || {};
  const weapons = [];

  const pushW = (w, slotLabel) => {
    if (!w) { return; }
    const item = w.item || w;
    const st = w.stats || item.stats || {};
    weapons.push({
      uid: `${slotLabel}_${item.id || item.name}`,
      slot: slotLabel,
      item,
      stats: st,
      usesLeft: st.uses > 0 ? st.uses : -1,
      usesMax: st.uses > 0 ? st.uses : 0,
      usedThisTurn: false,
    });
  };

  if (Array.isArray(raw && raw.top)) { raw.top.forEach((w, i) => pushW(w, `top${i + 1}`)); }
  if (Array.isArray(raw && raw.side)) { raw.side.forEach((w, i) => pushW(w, `side${i + 1}`)); }

  const wrapSpecial = (entry, defUses = 1) => {
    if (!entry) { return null; }
    const item = entry.item || entry;
    const st = entry.stats || item.stats || {};
    const maxU = st.uses > 0 ? st.uses : defUses;
    return { item, stats: st, usesLeft: maxU, usesMax: maxU, usedThisTurn: false, active: false };
  };

  const hpMax = Math.max(1, Math.round(stats.hp || 400));
  const energyMax = Math.max(0, Math.round(stats.energyMax || 0));
  const heatMax = Math.max(1, Math.round(stats.heatMax || 150));

  return {
    name: (raw && raw.name) || fallbackName,
    mech: raw,
    cell: 3,
    hp: hpMax,
    hpMax,
    energy: energyMax,
    energyMax,
    energyRegen: Math.max(1, Math.round(stats.energyRegen || 20)),
    heat: 0,
    heatMax,
    heatCooling: Math.max(1, Math.round(stats.heatCooling || 20)),
    phyRes: Math.round((stats.resist && stats.resist.phy) || 0),
    expRes: Math.round((stats.resist && stats.resist.exp) || 0),
    eleRes: Math.round((stats.resist && stats.resist.ele) || 0),
    walk: Math.max(1, Math.round(stats.walk || 1)),
    jump: Math.max(1, Math.round(stats.jump || 2)),
    ap: 0,
    shutdown: false,
    weapons,
    drone: wrapSpecial(items.drone, -1),
    charge: wrapSpecial(items.charge, 1),
    hook: wrapSpecial(items.hook, 1),
    teleporter: wrapSpecial(items.teleporter, 1),
  };
}

export class Battle {
  constructor(cfg = {}) {
    this.cfg = cfg;
    this.arenaId = cfg.arenaId || 1;
    this.aiLevel = cfg.aiLevel || 3;
    this.onEnd = cfg.onEnd || null;

    const starts = cfg.startPositions || ARENA.START_POSITIONS[1] || [3, 6];
    const p = normalizeBattleMech(cfg.playerMech, cfg.playerName || 'Игрок');
    const e = normalizeBattleMech(cfg.enemyMech, cfg.enemyName || 'Бот');
    p.cell = clamp(starts[0] ?? 3, 0, ARENA.SIZE - 1);
    e.cell = clamp(starts[1] ?? 6, 0, ARENA.SIZE - 1);

    this.state = {
      player: p,
      enemy: e,
      turn: 'player',
      turnNumber: 1,
      over: false,
      winner: null,
      busy: false,
    };

    this.speedRatio = 1;
    this.submenu = 'menu';
    this.pendingMode = null;
    this.turnTimerSec = BATTLE.TURN_TIMER_SECONDS;
    this.timerInterval = null;
    this.timers = new Set();
    this.boundHandlers = [];

    this.canvas = document.getElementById('battle-canvas');
    this.renderer = this.canvas ? createRenderer(this.canvas, { arenaId: this.arenaId }) : null;

    this.dom = {
      bottom: document.getElementById('battle-bottom'),
      buttons: document.getElementById('battle-buttons'),
      infoText: document.getElementById('battle-info-text'),
      banner: document.getElementById('battle-banner'),
      announcer: document.getElementById('battle-announcer'),
      error: document.getElementById('battle-error'),
      turn: document.getElementById('hud-turn'),
      timer: document.getElementById('hud-timer'),
      ap: document.getElementById('hud-ap'),
      btnZoomIn: document.getElementById('btn-zoom-in'),
      btnZoomOut: document.getElementById('btn-zoom-out'),
      btnOptions: document.getElementById('btn-battle-options'),
      btnLeave: document.getElementById('btn-leave-battle'),
      optMusic: document.getElementById('opt-music-toggle'),
      optSfx: document.getElementById('opt-sfx-toggle'),
      optSpeed: document.getElementById('opt-speed-toggle'),
      optSurrender: document.getElementById('opt-surrender'),
      resultModal: document.getElementById('result-modal'),
      resultTitle: document.getElementById('result-title'),
      resultBody: document.getElementById('result-body'),
      resultAgain: document.getElementById('result-again'),
      resultMenu: document.getElementById('result-menu'),
      sides: {
        player: this.collectSideDom('player'),
        enemy: this.collectSideDom('enemy'),
      },
    };
  }

  collectSideDom(side) {
    const root = document.getElementById(`hud-${side}`);
    if (!root) { return null; }
    return {
      root,
      name: document.getElementById(`hud-${side}-name`),
      avatarImg: document.getElementById(`hud-${side}-avatar-img`),
      overheat: document.getElementById(`hud-${side}-overheat`),
      ap: document.getElementById(`hud-${side}-ap`),
      resists: document.getElementById(`hud-${side}-resists`),
      hpBox: root.querySelector('.hud-hp'),
      hpFill: root.querySelector('.hud-hp .hud-bar-fill'),
      hpText: root.querySelector('.hud-hp .hud-bar-text'),
      eneBox: root.querySelector('.hud-energy'),
      eneFill: root.querySelector('.hud-energy .hud-bar-fill'),
      eneText: root.querySelector('.hud-energy .hud-bar-text'),
      heatBox: root.querySelector('.hud-heat'),
      heatFill: root.querySelector('.hud-heat .hud-bar-fill'),
      heatText: root.querySelector('.hud-heat .hud-bar-text'),
    };
  }

  framesMs(frames) {
    return Math.max(16, Math.round((frames / ANIM.FPS) * 1000 / this.speedRatio));
  }

  wait(ms) {
    return new Promise((resolve) => {
      const id = setTimeout(() => { this.timers.delete(id); resolve(); }, ms);
      this.timers.add(id);
    });
  }

  waitFrames(frames) { return this.wait(this.framesMs(frames)); }

  clearTimers() {
    for (const id of this.timers) { clearTimeout(id); }
    this.timers.clear();
    clearTimeout(this._bannerTimer);
    clearTimeout(this._annTimer);
    clearTimeout(this._errTimer);
  }

  listen(el, ev, fn) {
    if (!el) { return; }
    el.addEventListener(ev, fn);
    this.boundHandlers.push(() => el.removeEventListener(ev, fn));
  }

  // ---------- Query helpers ----------
  getMech(side) { return this.state[side]; }
  getEnemy(side) { return this.state[side === 'player' ? 'enemy' : 'player']; }
  getDistance() { return Math.abs(this.state.player.cell - this.state.enemy.cell); }

  shiftCell(side, delta) {
    const m = this.getMech(side);
    const e = this.getEnemy(side);
    const dir = delta < 0 ? -1 : 1;
    let c = m.cell;
    for (let i = 0; i < Math.abs(delta); i++) {
      const next = c + dir;
      if (next < 0 || next >= ARENA.SIZE || next === e.cell) { break; }
      c = next;
    }
    return c;
  }

  getWalkTarget(side, dir) {
    const m = this.getMech(side);
    const c = this.shiftCell(side, (dir < 0 ? -1 : 1) * m.walk);
    return c !== m.cell ? c : -1;
  }

  canWalk(side, dir) {
    const m = this.getMech(side);
    return !m.shutdown && m.ap > 0 && this.getWalkTarget(side, dir) !== -1;
  }

  getJumpTarget(side, dir) {
    const m = this.getMech(side);
    const e = this.getEnemy(side);
    const step = dir < 0 ? -1 : 1;
    let target = clamp(m.cell + step * m.jump, 0, ARENA.SIZE - 1);
    if (target === e.cell) {
      const over = target + step;
      target = over >= 0 && over < ARENA.SIZE ? over : target - step;
    }
    return target !== m.cell && target !== e.cell ? target : -1;
  }

  canJump(side, dir) {
    const m = this.getMech(side);
    return !m.shutdown && m.ap > 0 && this.getJumpTarget(side, dir) !== -1;
  }

  getTeleportTargets(side) {
    const m = this.getMech(side);
    const e = this.getEnemy(side);
    const out = [];
    for (let c = 0; c < ARENA.SIZE; c++) {
      if (c !== m.cell && c !== e.cell) { out.push(c); }
    }
    return out;
  }

  getWeaponBlockReasons(side, w) {
    const m = this.getMech(side);
    const st = w.stats || {};
    const reasons = [];
    const dist = this.getDistance();
    const [minR, maxR] = getRangeBounds(st);
    const eneCost = Math.round(st.eneCost || 0);
    const backfire = Math.round(st.backfire || 0);

    if (m.shutdown) { reasons.push('shutdown'); }
    if (w.usesLeft === 0 || w.usedThisTurn) { reasons.push('uses'); }
    if (dist < minR || dist > maxR) { reasons.push('range'); }
    if (eneCost > 0 && m.energy < eneCost) { reasons.push('energy'); }
    if (backfire > 0 && m.hp <= backfire) { reasons.push('hp'); }
    return reasons;
  }

  canUseWeapon(side, w) {
    const m = this.getMech(side);
    return m.ap > 0 && this.getWeaponBlockReasons(side, w).length === 0;
  }

  canUseCharge(side) {
    const m = this.getMech(side);
    if (!m.charge || m.shutdown || m.ap <= 0) { return false; }
    if (m.charge.usesLeft === 0 || m.charge.usedThisTurn || this.getDistance() <= 1) { return false; }
    return m.energy >= Math.round(m.charge.stats.eneCost || 0);
  }

  canUseHook(side) {
    const m = this.getMech(side);
    if (!m.hook || m.shutdown || m.ap <= 0) { return false; }
    if (m.hook.usesLeft === 0 || m.hook.usedThisTurn) { return false; }
    const dist = this.getDistance();
    const [minR, maxR] = getRangeBounds(m.hook.stats);
    if (dist < minR || dist > maxR || dist <= 1) { return false; }
    return m.energy >= Math.round(m.hook.stats.eneCost || 0);
  }

  canUseTeleporter(side, targetCell = null) {
    const m = this.getMech(side);
    if (!m.teleporter || m.shutdown || m.ap <= 0) { return false; }
    if (m.teleporter.usesLeft === 0 || m.teleporter.usedThisTurn) { return false; }
    if (m.energy < Math.round(m.teleporter.stats.eneCost || 0)) { return false; }
    if (targetCell !== null) {
      return targetCell >= 0 && targetCell < ARENA.SIZE && targetCell !== m.cell && targetCell !== this.getEnemy(side).cell;
    }
    return true;
  }

  canToggleDrone(side) {
    const m = this.getMech(side);
    return !!(m.drone && !m.shutdown && m.drone.usesLeft !== 0);
  }

  canCoolDown(side) {
    const m = this.getMech(side);
    return !m.shutdown && m.ap > 0;
  }

  getAvailableActions(side) {
    const acts = [];
    const m = this.getMech(side);
    for (const w of m.weapons) {
      if (this.canUseWeapon(side, w)) { acts.push({ type: 'weapon', weapon: w }); }
    }
    if (this.canWalk(side, -1)) { acts.push({ type: 'walk', dir: -1 }); }
    if (this.canWalk(side, 1)) { acts.push({ type: 'walk', dir: 1 }); }
    if (this.canJump(side, -1)) { acts.push({ type: 'jump', dir: -1, targetCell: this.getJumpTarget(side, -1) }); }
    if (this.canJump(side, 1)) { acts.push({ type: 'jump', dir: 1, targetCell: this.getJumpTarget(side, 1) }); }
    if (this.canUseCharge(side)) { acts.push({ type: 'charge' }); }
    if (this.canUseHook(side)) { acts.push({ type: 'hook' }); }
    if (this.canUseTeleporter(side)) {
      for (const c of this.getTeleportTargets(side)) { acts.push({ type: 'teleport', targetCell: c }); }
    }
    if (this.canToggleDrone(side) && !m.drone.active) { acts.push({ type: 'drone' }); }
    if (this.canCoolDown(side)) { acts.push({ type: 'cooldown' }); }
    acts.push({ type: 'skip' });
    return acts;
  }

  // ---------- Lifecycle ----------
  async start() {
    Assets.preloadBattleCore(this.arenaId);
    this.setupStaticIcons();
    this.bindEvents();
    if (this.renderer) {
      this.renderer.setArena(this.arenaId);
      this.renderer.setState(this.state);
      this.renderer.start();
    }
    Audio.playMusic('battle');
    Audio.playSfx('horn');
    await this.beginTurn('player', true);
  }

  setupStaticIcons() {
    const setBtn = (btn, uiName, txt) => {
      if (!btn) { return; }
      const url = uiUrl(uiName);
      if (url) { btn.innerHTML = `<img src="${url}" alt="">`; }
      else { btn.textContent = txt; }
    };
    setBtn(this.dom.btnZoomIn, BATTLE_UI.zoomIn, '+');
    setBtn(this.dom.btnZoomOut, BATTLE_UI.zoomOut, '−');
    setBtn(this.dom.btnOptions, BATTLE_UI.options, '⚙');
    setBtn(this.dom.btnLeave, BATTLE_UI.quit, '✕');

    for (const side of ['player', 'enemy']) {
      const m = this.state[side];
      const sd = this.dom.sides[side];
      if (!sd) { continue; }
      if (sd.name) { sd.name.textContent = m.name; }
      if (sd.avatarImg) {
        const torso = m.mech && m.mech.items && m.mech.items.torso;
        const url = torso ? itemUrl(torso.item || torso) : null;
        if (url) { sd.avatarImg.src = url; }
      }
      if (sd.overheat) {
        const ohUrl = Assets.getUiCatalogEntry(BATTLE_UI.overheat)
          ? Assets.resolveAssetUrl('effects', BATTLE_UI.overheat, 1)
          : uiUrl(STAT_ICONS.heat);
        if (ohUrl) { sd.overheat.style.backgroundImage = `url("${ohUrl}")`; }
      }
    }
    this.syncOptionsModal();
  }

  bindEvents() {
    this.listen(this.dom.btnZoomIn, 'click', () => { Audio.playSfx('click'); this.renderer && this.renderer.zoomIn(); });
    this.listen(this.dom.btnZoomOut, 'click', () => { Audio.playSfx('click'); this.renderer && this.renderer.zoomOut(); });
    this.listen(this.dom.btnOptions, 'click', () => {
      Audio.playSfx('click');
      this.syncOptionsModal();
      window.openModal && window.openModal('battle-options-modal');
    });
    this.listen(this.dom.btnLeave, 'click', () => { Audio.playSfx('click'); this.abortToMenu(); });

    this.listen(this.dom.optMusic, 'click', () => { Audio.playSfx('click'); Audio.toggleMusic(); this.syncOptionsModal(); });
    this.listen(this.dom.optSfx, 'click', () => {
      Audio.toggleSfx();
      if (Audio.isSfxEnabled()) { Audio.playSfx('click'); }
      this.syncOptionsModal();
    });
    this.listen(this.dom.optSpeed, 'click', () => {
      Audio.playSfx('click');
      this.speedRatio = this.speedRatio === 1 ? 2 : 1;
      this.syncOptionsModal();
    });
    this.listen(this.dom.optSurrender, 'click', () => {
      Audio.playSfx('click');
      window.closeModal && window.closeModal('battle-options-modal');
      this.abortToMenu();
    });

    if (this.canvas) {
      this.listen(this.canvas, 'pointermove', (e) => {
        if (!this.renderer || this.state.over || this.state.busy || this.state.turn !== 'player') { return; }
        this.renderer.setHoverCell(this.renderer.screenToCell(e.clientX, e.clientY));
      });
      this.listen(this.canvas, 'pointerleave', () => { this.renderer && this.renderer.setHoverCell(null); });
      this.listen(this.canvas, 'click', (e) => {
        if (!this.renderer || this.state.over || this.state.busy || this.state.turn !== 'player') { return; }
        const cell = this.renderer.screenToCell(e.clientX, e.clientY);
        if (cell === -1 || this.pendingMode !== 'teleport') { return; }
        if (this.canUseTeleporter('player', cell)) {
          this.pendingMode = null;
          this.submenu = 'menu';
          this.renderer.clearHighlight();
          this.executeAction('player', { type: 'teleport', targetCell: cell });
        } else {
          this.showBattleError('Нельзя телепортироваться на эту клетку');
        }
      });
    }
  }

  syncOptionsModal() {
    if (this.dom.optMusic) { this.dom.optMusic.textContent = `Музыка: ${Audio.isMusicEnabled() ? 'вкл' : 'выкл'}`; }
    if (this.dom.optSfx) { this.dom.optSfx.textContent = `Звуки: ${Audio.isSfxEnabled() ? 'вкл' : 'выкл'}`; }
    if (this.dom.optSpeed) { this.dom.optSpeed.textContent = `Скорость боя: ${this.speedRatio}x`; }
  }

  abortToMenu() {
    this.destroy();
    window.showScreen && window.showScreen('menu');
  }

  destroy() {
    this.state.over = true;
    this.stopTurnTimer();
    this.clearTimers();
    for (const unbind of this.boundHandlers) { unbind(); }
    this.boundHandlers.length = 0;
    if (this.renderer) { this.renderer.destroy(); this.renderer = null; }
    Audio.playMusic('menu');
    if (activeBattle === this) { activeBattle = null; }
  }

  // ---------- HUD & Bottom 10-slot Bar ----------
  updateHud() {
    for (const side of ['player', 'enemy']) {
      const m = this.state[side];
      const sd = this.dom.sides[side];
      if (!sd) { continue; }

      const hpPct = m.hpMax > 0 ? clamp((m.hp / m.hpMax) * 100, 0, 100) : 0;
      if (sd.hpFill) { sd.hpFill.style.width = `${hpPct}%`; }
      if (sd.hpText) { sd.hpText.textContent = `${Math.max(0, m.hp)} / ${m.hpMax}`; }
      if (sd.hpBox) {
        sd.hpBox.classList.toggle('low', m.hp / m.hpMax <= ANIM.LIMP_HP_RATIO);
        sd.hpBox.classList.toggle('neg', m.hp <= 0);
      }

      if (sd.eneBox) { sd.eneBox.hidden = m.energyMax <= 0; }
      const enePct = m.energyMax > 0 ? clamp((m.energy / m.energyMax) * 100, 0, 100) : 0;
      if (sd.eneFill) { sd.eneFill.style.width = `${enePct}%`; }
      if (sd.eneText) { sd.eneText.textContent = `${m.energy} / ${m.energyMax}`; }

      const heatRatio = m.heatMax > 0 ? m.heat / m.heatMax : 0;
      if (sd.heatFill) { sd.heatFill.style.width = `${clamp(heatRatio * 100, 0, 100)}%`; }
      if (sd.heatText) { sd.heatText.textContent = `${m.heat} / ${m.heatMax}`; }
      if (sd.heatBox) { sd.heatBox.classList.toggle('over', heatRatio >= 1); }

      if (sd.overheat) {
        const slow = heatRatio >= ANIM.OVERHEAT_WARNING_RATIO_SLOW && heatRatio < ANIM.OVERHEAT_WARNING_RATIO_FAST;
        const fast = heatRatio >= ANIM.OVERHEAT_WARNING_RATIO_FAST;
        sd.overheat.hidden = !(slow || fast);
        sd.overheat.classList.toggle('slow', slow);
        sd.overheat.classList.toggle('fast', fast);
      }

      if (sd.ap) { this.renderApRow(sd.ap, m.ap, ARENA.AP_MAX, true); }
      if (sd.resists) {
        const flags = [
          { icon: STAT_ICONS.phyRes, val: m.phyRes },
          { icon: STAT_ICONS.expRes, val: m.expRes },
          { icon: STAT_ICONS.eleRes, val: m.eleRes },
        ];
        sd.resists.innerHTML = flags.map((f) => {
          const ico = uiUrl(f.icon);
          return `<span class="hud-res-flag${f.val < 0 ? ' neg' : ''}">${ico ? `<img src="${ico}" alt="">` : ''}${f.val}</span>`;
        }).join('');
      }
    }

    if (this.dom.turn) {
      this.dom.turn.textContent = this.state.turn === 'player'
        ? `Ход ${this.state.turnNumber} · Вы`
        : `Ход ${this.state.turnNumber} · Бот`;
    }
    if (this.dom.ap) {
      this.renderApRow(this.dom.ap, this.getMech(this.state.turn).ap, ARENA.AP_MAX, false);
    }
    if (this.renderer) { this.renderer.setState(this.state); }
    this.renderBottomBar();
  }

  renderApRow(container, currentAp, maxAp, compact) {
    const activeUrl = uiUrl(BATTLE_UI.apPoint, 1);
    const usedUrl = uiUrl(BATTLE_UI.apPoint, 2);
    container.innerHTML = '';
    for (let i = 0; i < maxAp; i++) {
      const used = i >= currentAp;
      if (activeUrl) {
        const img = document.createElement('img');
        img.className = compact ? 'hud-ap-icon' : `ap-pip has-img${used ? ' used' : ''}`;
        img.src = used && usedUrl ? usedUrl : activeUrl;
        img.alt = '';
        container.appendChild(img);
      } else {
        const pip = document.createElement('span');
        pip.className = `ap-pip${used ? ' used' : ''}`;
        container.appendChild(pip);
      }
    }
  }

  setInfoText(txt) {
    if (!this.dom.infoText) { return; }
    this.dom.infoText.hidden = !txt;
    this.dom.infoText.textContent = txt || '';
  }

  showBanner(text, danger = false, ms = 1100) {
    if (!this.dom.banner) { return; }
    this.dom.banner.textContent = text;
    this.dom.banner.classList.toggle('danger', !!danger);
    this.dom.banner.hidden = false;
    clearTimeout(this._bannerTimer);
    this._bannerTimer = setTimeout(() => { if (this.dom.banner) { this.dom.banner.hidden = true; } }, ms);
  }

  showAnnouncer(text, ms = 1100) {
    if (!this.dom.announcer) { return; }
    this.dom.announcer.textContent = text;
    this.dom.announcer.hidden = false;
    clearTimeout(this._annTimer);
    this._annTimer = setTimeout(() => { if (this.dom.announcer) { this.dom.announcer.hidden = true; } }, ms);
  }

  showBattleError(text, ms = 1400) {
    Audio.playSfx('click');
    if (!this.dom.error) { return; }
    this.dom.error.textContent = text;
    this.dom.error.hidden = false;
    clearTimeout(this._errTimer);
    this._errTimer = setTimeout(() => { if (this.dom.error) { this.dom.error.hidden = true; } }, ms);
  }

  renderBottomBar() {
    if (!this.dom.buttons || !this.dom.bottom) { return; }
    const isPlayerTurn = !this.state.over && this.state.turn === 'player' && !this.state.busy && !this.state.player.shutdown;
    this.dom.bottom.classList.toggle('is-hidden', this.state.over || this.state.turn !== 'player');
    this.dom.buttons.innerHTML = '';

    const p = this.state.player;
    const slots = [];

    if (this.submenu === 'cancel') {
      slots.push({
        icon: uiUrl(ACTION_ICONS.cancel),
        label: 'Отмена выбора клетки',
        cls: 'is-cancel',
        disabled: !isPlayerTurn,
        onClick: () => {
          this.pendingMode = null;
          this.submenu = 'specials';
          this.renderer && this.renderer.clearHighlight();
          this.setInfoText('');
          this.renderBottomBar();
        },
      });
    } else if (this.submenu === 'weapons') {
      slots.push(this.makeBackSlot());
      for (const w of p.weapons) {
        const reasons = this.getWeaponBlockReasons('player', w);
        const [minR, maxR] = getRangeBounds(w.stats);
        const eneCost = Math.round(w.stats.eneCost || 0);
        slots.push({
          icon: itemUrl(w.item),
          label: `${w.item.name} · Дал ${minR}-${maxR}${eneCost ? ` · EN ${eneCost}` : ''}`,
          disabled: !isPlayerTurn || reasons.length > 0,
          reasons,
          usesLeft: w.usesLeft,
          usesMax: w.usesMax,
          costText: eneCost > 0 ? `${eneCost}` : '',
          onHover: () => this.previewWeaponRange(w),
          onLeave: () => this.clearRangePreview(),
          onClick: () => {
            if (!isPlayerTurn) { return; }
            if (reasons.length) {
              this.previewWeaponRange(w);
              this.showBattleError(this.describeLockReason(reasons[0]));
              return;
            }
            this.clearRangePreview();
            this.executeAction('player', { type: 'weapon', weapon: w });
          },
        });
      }
    } else if (this.submenu === 'movement') {
      slots.push(this.makeBackSlot());
      const addMove = (iconKey, label, enabled, target, act) => {
        slots.push({
          icon: uiUrl(iconKey),
          label,
          disabled: !isPlayerTurn || !enabled,
          reasons: !enabled ? ['move'] : [],
          onHover: () => this.previewCell(target, 'green'),
          onLeave: () => this.clearRangePreview(),
          onClick: () => { this.clearRangePreview(); this.executeAction('player', act); },
        });
      };
      addMove(ACTION_ICONS.walkLeft, `Шаг влево (${p.walk})`, this.canWalk('player', -1), this.getWalkTarget('player', -1), { type: 'walk', dir: -1 });
      addMove(ACTION_ICONS.walkRight, `Шаг вправо (${p.walk})`, this.canWalk('player', 1), this.getWalkTarget('player', 1), { type: 'walk', dir: 1 });
      addMove(ACTION_ICONS.jumpLeft, `Прыжок влево (${p.jump})`, this.canJump('player', -1), this.getJumpTarget('player', -1), { type: 'jump', dir: -1, targetCell: this.getJumpTarget('player', -1) });
      addMove(ACTION_ICONS.jumpRight, `Прыжок вправо (${p.jump})`, this.canJump('player', 1), this.getJumpTarget('player', 1), { type: 'jump', dir: 1, targetCell: this.getJumpTarget('player', 1) });
    } else if (this.submenu === 'specials') {
      slots.push(this.makeBackSlot());
      if (p.drone) {
        slots.push({
          icon: itemUrl(p.drone.item),
          label: `Дрон: ${p.drone.item.name} (${p.drone.active ? 'ВКЛ' : 'ВЫКЛ'})`,
          disabled: !isPlayerTurn || !this.canToggleDrone('player'),
          stateBadge: p.drone.active ? 'ON' : 'OFF',
          usesLeft: p.drone.usesLeft,
          usesMax: p.drone.usesMax,
          onClick: () => this.executeAction('player', { type: 'drone' }),
        });
      }
      if (p.charge) {
        slots.push({
          icon: itemUrl(p.charge.item),
          label: `Рывок: ${p.charge.item.name}`,
          disabled: !isPlayerTurn || !this.canUseCharge('player'),
          usesLeft: p.charge.usesLeft,
          usesMax: p.charge.usesMax,
          onClick: () => this.executeAction('player', { type: 'charge' }),
        });
      }
      if (p.hook) {
        slots.push({
          icon: itemUrl(p.hook.item),
          label: `Крюк: ${p.hook.item.name}`,
          disabled: !isPlayerTurn || !this.canUseHook('player'),
          usesLeft: p.hook.usesLeft,
          usesMax: p.hook.usesMax,
          onClick: () => this.executeAction('player', { type: 'hook' }),
        });
      }
      if (p.teleporter) {
        slots.push({
          icon: itemUrl(p.teleporter.item),
          label: `Телепорт: ${p.teleporter.item.name}`,
          disabled: !isPlayerTurn || !this.canUseTeleporter('player'),
          usesLeft: p.teleporter.usesLeft,
          usesMax: p.teleporter.usesMax,
          onClick: () => {
            if (!isPlayerTurn || !this.canUseTeleporter('player')) { return; }
            Audio.playSfx('click');
            this.pendingMode = 'teleport';
            this.submenu = 'cancel';
            this.setInfoText('Нажмите на подсвеченную клетку арены для телепорта');
            this.renderer && this.renderer.setHighlight(this.getTeleportTargets('player'), 'green', 'teleport');
            this.renderBottomBar();
          },
        });
      }
    } else {
      const hasAnyWeapon = p.weapons.length > 0;
      const hasAnySpecial = !!(p.drone || p.charge || p.hook || p.teleporter);
      slots.push({
        icon: uiUrl(ACTION_ICONS.weapons),
        label: 'Оружие',
        disabled: !isPlayerTurn || !hasAnyWeapon,
        onClick: () => { Audio.playSfx('click'); this.submenu = 'weapons'; this.setInfoText(''); this.renderBottomBar(); },
      });
      slots.push({
        icon: uiUrl(ACTION_ICONS.movement),
        label: 'Перемещение',
        disabled: !isPlayerTurn,
        onClick: () => { Audio.playSfx('click'); this.submenu = 'movement'; this.setInfoText(''); this.renderBottomBar(); },
      });
      slots.push({
        icon: uiUrl(ACTION_ICONS.specials),
        label: 'Спецспособности',
        disabled: !isPlayerTurn || !hasAnySpecial,
        onClick: () => { Audio.playSfx('click'); this.submenu = 'specials'; this.setInfoText(''); this.renderBottomBar(); },
      });
      slots.push({
        icon: uiUrl(ACTION_ICONS.shutDown),
        label: `Охладиться (−${p.heatCooling} тепла, 1 AP)`,
        disabled: !isPlayerTurn || !this.canCoolDown('player'),
        onClick: () => this.executeAction('player', { type: 'cooldown' }),
      });
    }

    while (slots.length < 7) { slots.push({ blank: true }); }
    const blankUrl = uiUrl(BATTLE_UI.blankButton);

    for (const sl of slots.slice(0, BATTLE.MAX_BUTTONS_IN_ROW)) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'b-btn';
      if (sl.blank) {
        btn.classList.add('is-blank');
        if (blankUrl) { btn.innerHTML = `<img src="${blankUrl}" alt="">`; }
        this.dom.buttons.appendChild(btn);
        continue;
      }
      if (sl.cls) { btn.classList.add(sl.cls); }
      if (sl.disabled) { btn.classList.add('is-disabled'); }

      if (sl.icon) {
        const img = document.createElement('img');
        img.className = 'b-btn-icon';
        img.src = sl.icon;
        img.alt = sl.label || '';
        btn.appendChild(img);
      }
      if (sl.stateBadge) {
        const stEl = document.createElement('span');
        stEl.className = `b-btn-state ${sl.stateBadge === 'ON' ? 'on' : 'off'}`;
        stEl.textContent = sl.stateBadge;
        btn.appendChild(stEl);
      }
      if (sl.costText) {
        const costEl = document.createElement('span');
        costEl.className = 'b-btn-cost';
        costEl.textContent = sl.costText;
        btn.appendChild(costEl);
      }
      if (sl.usesMax > 0) {
        const usesEl = document.createElement('div');
        usesEl.className = 'b-btn-uses';
        for (let i = 0; i < Math.min(4, sl.usesMax); i++) {
          const pip = document.createElement('span');
          pip.className = `b-use-pip${i >= sl.usesLeft ? ' used' : ''}`;
          usesEl.appendChild(pip);
        }
        btn.appendChild(usesEl);
      }
      if (sl.disabled && sl.reasons && sl.reasons.length) {
        const locksEl = document.createElement('div');
        locksEl.className = 'b-btn-locks';
        for (const r of sl.reasons.slice(0, 3)) {
          const icoUrl = uiUrl(this.reasonToIconName(r));
          if (icoUrl) {
            const li = document.createElement('img');
            li.className = 'b-lock-ico';
            li.src = icoUrl;
            li.alt = '';
            locksEl.appendChild(li);
          }
        }
        btn.appendChild(locksEl);
      }

      btn.addEventListener('pointerenter', () => {
        if (sl.label) { this.setInfoText(sl.label); }
        sl.onHover && sl.onHover();
      });
      btn.addEventListener('pointerleave', () => {
        if (this.pendingMode !== 'teleport') { this.setInfoText(''); }
        sl.onLeave && sl.onLeave();
      });
      btn.addEventListener('click', () => { sl.onClick && sl.onClick(); });
      this.dom.buttons.appendChild(btn);
    }
  }

  makeBackSlot() {
    return {
      icon: uiUrl(ACTION_ICONS.back),
      label: 'Назад',
      cls: 'is-back',
      disabled: false,
      onClick: () => {
        Audio.playSfx('click');
        this.pendingMode = null;
        this.submenu = 'menu';
        this.clearRangePreview();
        this.setInfoText('');
        this.renderBottomBar();
      },
    };
  }

  reasonToIconName(reason) {
    if (reason === 'range') { return STAT_ICONS.range; }
    if (reason === 'energy') { return STAT_ICONS.energy; }
    if (reason === 'hp') { return STAT_ICONS.backfire; }
    if (reason === 'move') { return STAT_ICONS.walk; }
    return STAT_ICONS.uses;
  }

  describeLockReason(reason) {
    if (reason === 'range') { return 'Цель вне дальности оружия'; }
    if (reason === 'energy') { return 'Недостаточно энергии'; }
    if (reason === 'hp') { return 'Слишком мало HP для отдачи'; }
    if (reason === 'uses') { return 'Оружие уже использовано или нет зарядов'; }
    if (reason === 'shutdown') { return 'Мех в отключке (Shutdown)'; }
    return 'Действие недоступно';
  }

  previewWeaponRange(w) {
    if (!this.renderer || this.pendingMode === 'teleport') { return; }
    const [minR, maxR] = getRangeBounds(w.stats);
    const pCell = this.state.player.cell;
    const cells = [];
    for (let c = 0; c < ARENA.SIZE; c++) {
      const d = Math.abs(c - pCell);
      if (d >= minR && d <= maxR) { cells.push(c); }
    }
    this.renderer.setHighlight(cells, 'red', 'attack');
  }

  previewCell(cell, color = 'green') {
    if (!this.renderer || this.pendingMode === 'teleport') { return; }
    if (cell >= 0 && cell < ARENA.SIZE) { this.renderer.setHighlight([cell], color, 'move'); }
  }

  clearRangePreview() {
    if (this.renderer && this.pendingMode !== 'teleport') { this.renderer.clearHighlight(); }
  }

  // ---------- Turn Timer ----------
  startTurnTimer() {
    this.stopTurnTimer();
    this.turnTimerSec = BATTLE.TURN_TIMER_SECONDS;
    this.updateTimerDom();
    this.timerInterval = setInterval(() => {
      if (this.state.over || this.state.turn !== 'player' || this.state.busy) { return; }
      const opt = document.getElementById('battle-options-modal');
      if (opt && !opt.hidden) { return; }
      this.turnTimerSec = Math.max(0, this.turnTimerSec - 1);
      this.updateTimerDom();
      if (this.turnTimerSec <= 0) {
        this.stopTurnTimer();
        this.endTurn();
      }
    }, 1000);
  }

  stopTurnTimer() {
    if (this.timerInterval) { clearInterval(this.timerInterval); this.timerInterval = null; }
    if (this.dom.timer) { this.dom.timer.hidden = true; }
  }

  updateTimerDom() {
    if (!this.dom.timer) { return; }
    if (this.state.turn !== 'player' || this.state.over) { this.dom.timer.hidden = true; return; }
    this.dom.timer.hidden = false;
    this.dom.timer.textContent = String(this.turnTimerSec);
    this.dom.timer.classList.toggle('warn', this.turnTimerSec <= 15 && this.turnTimerSec > 7);
    this.dom.timer.classList.toggle('danger', this.turnTimerSec <= 7);
  }

  // ---------- Turn Flow ----------
  async beginTurn(side, isFirstTurn = false) {
    if (this.state.over) { return; }
    this.state.turn = side;
    this.state.busy = true;
    this.submenu = 'menu';
    this.pendingMode = null;

    const m = this.getMech(side);
    m.shutdown = false;
    for (const w of m.weapons) { w.usedThisTurn = false; }
    if (m.charge) { m.charge.usedThisTurn = false; }
    if (m.hook) { m.hook.usedThisTurn = false; }
    if (m.teleporter) { m.teleporter.usedThisTurn = false; }
    m.ap = isFirstTurn ? ARENA.AP_FIRST_TURN_FIRST_PLAYER : ARENA.AP_MAX;

    this.showBanner(side === 'player' ? 'Ваш ход' : 'Ход противника', false, 950);
    this.updateHud();
    await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
    if (this.state.over) { return; }

    if (m.heat > m.heatMax) {
      if (m.heat - m.heatCooling > m.heatMax) {
        m.shutdown = true;
        m.ap = 0;
        m.heat = Math.max(0, m.heat - m.heatCooling * BATTLE.SHUTDOWN_COOLING_MULT);
        Audio.playSfx('shutDown');
        this.showBanner('SHUTDOWN!', true, 1200);
        if (this.renderer) {
          this.renderer.setMechMotion(side, { kind: 'idle', shutdown: true });
          this.renderer.spawnEffect('shutDownAnim_fast', this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 80);
          this.renderer.spawnFloatText(m.cell, 'SHUTDOWN', '#ff5b4f', 0);
        }
        this.updateHud();
        await this.waitFrames(ANIM.DELAY_END_TURN_FRAMES);
        await this.endTurn();
        return;
      }
      m.ap = Math.max(0, m.ap - BATTLE.FORCED_COOL_AP);
      m.heat = Math.max(0, m.heat - m.heatCooling);
      Audio.playSfx('shutDown');
      this.showAnnouncer('Принудительное охлаждение (−1 AP)');
      this.renderer && this.renderer.spawnFloatText(m.cell, `-${m.heatCooling} HEAT`, '#66d9ff', 0);
      this.updateHud();
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
    }

    this.state.busy = false;
    this.updateHud();

    if (m.ap <= 0) { await this.endTurn(); return; }
    if (side === 'player') { this.startTurnTimer(); }
    else { await this.runBotTurn(); }
  }

  async runBotTurn() {
    while (!this.state.over && this.state.turn === 'enemy' && this.state.enemy.ap > 0) {
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
      if (this.state.over || this.state.turn !== 'enemy') { return; }
      const act = AI.nextAction(this, 'enemy', this.aiLevel);
      if (!act || act.type === 'skip') { break; }
      await this.executeAction('enemy', act);
    }
    if (!this.state.over && this.state.turn === 'enemy') { await this.endTurn(); }
  }

  async endTurn() {
    if (this.state.over) { return; }
    this.stopTurnTimer();
    this.state.busy = true;
    const side = this.state.turn;
    const m = this.getMech(side);

    if (m.drone && m.drone.active && m.drone.usesLeft !== 0 && !m.shutdown) {
      const targetSide = side === 'player' ? 'enemy' : 'player';
      const dist = this.getDistance();
      const [minR, maxR] = getRangeBounds(m.drone.stats);
      const eneCost = Math.round(m.drone.stats.eneCost || 0);
      const backfire = Math.round(m.drone.stats.backfire || 0);
      if (dist >= minR && dist <= maxR && m.energy >= eneCost && m.hp > backfire) {
        if (eneCost > 0) { m.energy -= eneCost; }
        if (m.drone.usesLeft > 0) { m.drone.usesLeft--; }
        Audio.playSfx('droneOn');
        await this.fireAttack(side, targetSide, m.drone.stats, 'DRONE');
        this.updateHud();
        await this.waitFrames(ANIM.DELAY_DRONE_FRAMES);
        if (this.checkGameOver()) { return; }
      }
    }

    await this.waitFrames(ANIM.ENERGY_REGEN_DELAY_FRAMES);
    if (this.state.over) { return; }

    if (m.energyMax > 0 && m.energy < m.energyMax && m.energyRegen > 0) {
      const gained = Math.min(m.energyMax - m.energy, m.energyRegen);
      m.energy += gained;
      if (this.renderer && gained > 0) {
        this.renderer.spawnFloatText(m.cell, `+${gained} EN`, '#52b8ff', 0);
      }
    }

    this.updateHud();
    await this.waitFrames(ANIM.DELAY_END_TURN_FRAMES);
    if (this.state.over) { return; }

    const nextSide = side === 'player' ? 'enemy' : 'player';
    if (nextSide === 'player') { this.state.turnNumber++; }
    await this.beginTurn(nextSide, false);
  }

  // ---------- Action Execution ----------
  async executeAction(side, action) {
    if (this.state.over || !action) { return; }
    if (side === 'player' && this.state.busy) { return; }

    this.stopTurnTimer();
    this.state.busy = true;
    this.pendingMode = null;
    this.renderer && this.renderer.clearHighlight();

    const m = this.getMech(side);
    const enemySide = side === 'player' ? 'enemy' : 'player';

    if (action.type === 'walk') {
      const target = this.getWalkTarget(side, action.dir < 0 ? -1 : 1);
      if (target !== -1) {
        m.ap = Math.max(0, m.ap - 1);
        await this.animateMove(side, target, 'walk', ANIM.WALKING_FRAMES);
      }
    } else if (action.type === 'jump') {
      const target = action.targetCell !== undefined ? action.targetCell : this.getJumpTarget(side, action.dir || 1);
      if (target !== -1 && target !== this.getMech(enemySide).cell) {
        m.ap = Math.max(0, m.ap - 1);
        await this.animateMove(side, target, 'jump', ANIM.JUMPING_FRAMES);
      }
    } else if (action.type === 'weapon' && action.weapon) {
      const w = action.weapon;
      if (this.canUseWeapon(side, w)) {
        m.ap = Math.max(0, m.ap - 1);
        w.usedThisTurn = true;
        if (w.usesLeft > 0) { w.usesLeft--; }
        const eneCost = Math.round(w.stats.eneCost || 0);
        if (eneCost > 0) { m.energy = Math.max(0, m.energy - eneCost); }
        const heaCost = Math.round(w.stats.heaCost || 0);
        if (heaCost > 0) { m.heat += heaCost; }
        await this.fireAttack(side, enemySide, w.stats, w.item.element || 'PHYSICAL');
        await this.waitFrames(ANIM.DELAY_FIRE_FRAMES);
      }
    } else if (action.type === 'charge' && this.canUseCharge(side)) {
      m.ap = Math.max(0, m.ap - 1);
      m.charge.usedThisTurn = true;
      if (m.charge.usesLeft > 0) { m.charge.usesLeft--; }
      const eneCost = Math.round(m.charge.stats.eneCost || 0);
      if (eneCost > 0) { m.energy = Math.max(0, m.energy - eneCost); }
      const eCell = this.getMech(enemySide).cell;
      const toCell = m.cell < eCell ? eCell - 1 : eCell + 1;
      Audio.playSfx('charge');
      await this.animateMove(side, toCell, 'charge', 16);
      await this.fireAttack(side, enemySide, m.charge.stats, 'PHYSICAL');
      await this.waitFrames(ANIM.DELAY_FIRE_FRAMES);
    } else if (action.type === 'hook' && this.canUseHook(side)) {
      m.ap = Math.max(0, m.ap - 1);
      m.hook.usedThisTurn = true;
      if (m.hook.usesLeft > 0) { m.hook.usesLeft--; }
      const eneCost = Math.round(m.hook.stats.eneCost || 0);
      if (eneCost > 0) { m.energy = Math.max(0, m.energy - eneCost); }
      const e = this.getMech(enemySide);
      const pullTo = e.cell < m.cell ? m.cell - 1 : m.cell + 1;
      await this.fireAttack(side, enemySide, m.hook.stats, 'PHYSICAL');
      if (pullTo >= 0 && pullTo < ARENA.SIZE && pullTo !== m.cell) {
        await this.animateMove(enemySide, pullTo, 'hit', 14);
      }
      await this.waitFrames(ANIM.DELAY_FIRE_FRAMES);
    } else if (action.type === 'teleport' && this.canUseTeleporter(side, action.targetCell)) {
      m.ap = Math.max(0, m.ap - 1);
      m.teleporter.usedThisTurn = true;
      if (m.teleporter.usesLeft > 0) { m.teleporter.usesLeft--; }
      const eneCost = Math.round(m.teleporter.stats.eneCost || 0);
      if (eneCost > 0) { m.energy = Math.max(0, m.energy - eneCost); }
      Audio.playSfx('teleportDisappear');
      this.renderer && this.renderer.spawnEffect('effect_teleport', this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 80);
      await this.waitFrames(8);
      m.cell = action.targetCell;
      Audio.playSfx('teleportAppear');
      if (this.renderer) {
        this.renderer.setState(this.state);
        this.renderer.spawnEffect('effect_teleport', this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 80);
      }
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
    } else if (action.type === 'drone' && this.canToggleDrone(side)) {
      m.drone.active = !m.drone.active;
      Audio.playSfx(m.drone.active ? 'droneOn' : 'droneOff');
      this.showAnnouncer(m.drone.active ? 'Дрон активирован' : 'Дрон отключён', 900);
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
    } else if (action.type === 'cooldown' && this.canCoolDown(side)) {
      m.ap = Math.max(0, m.ap - BATTLE.MANUAL_COOL_AP);
      m.heat = Math.max(0, m.heat - m.heatCooling);
      Audio.playSfx('shieldOn');
      this.renderer && this.renderer.spawnFloatText(m.cell, `-${m.heatCooling} HEAT`, '#66d9ff', 0);
      await this.waitFrames(ANIM.DELAY_DEFAULT_FRAMES);
    }

    if (this.checkGameOver()) { return; }
    this.submenu = 'menu';
    this.state.busy = false;
    this.updateHud();

    if (m.ap <= 0) {
      await this.endTurn();
    } else if (side === 'player') {
      this.startTurnTimer();
    }
  }

  async animateMove(side, targetCell, kind, frames) {
    const m = this.getMech(side);
    const limpMult = m.hp / m.hpMax <= ANIM.LIMP_HP_RATIO && kind === 'walk' ? 1 / ANIM.LIMP_SPEED_MULT : 1;
    const totalMs = this.framesMs(Math.round(frames * limpMult));
    const steps = Math.max(4, Math.round((totalMs / 1000) * 30));

    if (kind === 'walk') { Audio.playSfx('step'); }
    if (kind === 'jump' && this.renderer) {
      this.renderer.spawnEffect('jumpJetAnim_fast', this.renderer.getCellX(m.cell), this.renderer.getGroundY() - 28);
    }

    for (let i = 1; i <= steps; i++) {
      if (this.state.over) { return; }
      this.renderer && this.renderer.setMechMotion(side, { kind, progress: i / steps });
      await this.wait(totalMs / steps);
    }
    m.cell = clamp(targetCell, 0, ARENA.SIZE - 1);
    if (this.renderer) {
      this.renderer.setMechMotion(side, { kind: 'idle', progress: 0 });
      this.renderer.setState(this.state);
    }
  }

  async fireAttack(attackerSide, targetSide, st, element) {
    const atk = this.getMech(attackerSide);
    const tgt = this.getMech(targetSide);
    if (!st) { return; }

    this.renderer && this.renderer.setMechMotion(attackerSide, { kind: 'attack', progress: 0.4 });

    const sfxCat = element === 'ELECTRIC' ? 'laser' : element === 'EXPLOSIVE' ? 'rocket' : 'bullet';
    Audio.playSfx(sfxCat);

    const projColor = element === 'ELECTRIC' ? '#4cc3ff' : element === 'EXPLOSIVE' ? '#ff7426' : '#ffd24d';
    const isBeam = element === 'ELECTRIC';

    await new Promise((resolve) => {
      if (!this.renderer) { resolve(); return; }
      this.renderer.spawnProjectile({
        fromCell: atk.cell,
        toCell: tgt.cell,
        color: projColor,
        beam: isBeam,
        arc: element === 'EXPLOSIVE' ? 55 : 0,
        duration: isBeam ? 0.22 : 0.26,
        onHit: resolve,
      });
    });

    if (this.state.over) { return; }
    this.renderer && this.renderer.setMechMotion(attackerSide, { kind: 'idle', progress: 0 });
    this.renderer && this.renderer.setMechMotion(targetSide, { kind: 'hit', progress: 0.5 });

    let floatIdx = 0;
    let totalHpDmg = 0;

    // Урон HP по типам: phyDmg / expDmg / eleDmg
    const dmgTypes = [
      { key: 'phyDmg', resKey: 'phyRes', color: '#ffe259', fx: 'effect_getHit_phys1' },
      { key: 'expDmg', resKey: 'expRes', color: '#ff8533', fx: 'effect_getHit_heat1' },
      { key: 'eleDmg', resKey: 'eleRes', color: '#5ce1ff', fx: 'effect_getHit_energy1' },
    ];

    for (const dt of dmgTypes) {
      const rolled = rollVal(st[dt.key]);
      if (rolled > 0) {
        const net = Math.max(BATTLE.MIN_DAMAGE_AFTER_RESIST, rolled - (tgt[dt.resKey] || 0));
        totalHpDmg += net;
        tgt.hp -= net;
        this.renderer && this.renderer.spawnFloatText(tgt.cell, `-${net}`, dt.color, floatIdx++);
        this.renderer && this.renderer.spawnEffect(dt.fx, this.renderer.getCellX(tgt.cell), this.renderer.getGroundY() - 90);
      }
    }

    if (totalHpDmg > 0) { Audio.playSfx('hit'); }

    // Тепловой урон
    const heaDmg = rollVal(st.heaDmg);
    if (heaDmg > 0) {
      tgt.heat += heaDmg;
      this.renderer && this.renderer.spawnFloatText(tgt.cell, `+${heaDmg} HEAT`, '#ff7a26', floatIdx++);
    }

    // Энергетический урон и Energy Break
    const eneDmg = rollVal(st.eneDmg);
    if (eneDmg > 0) {
      if (tgt.energy >= eneDmg) {
        tgt.energy -= eneDmg;
        this.renderer && this.renderer.spawnFloatText(tgt.cell, `-${eneDmg} EN`, '#4cc3ff', floatIdx++);
      } else {
        const overflow = eneDmg - tgt.energy;
        tgt.energy = 0;
        if (overflow > 0) {
          tgt.hp -= overflow;
          this.showAnnouncer('ENERGY BREAK!');
          this.renderer && this.renderer.spawnEffect('effect_electricity2', this.renderer.getCellX(tgt.cell), this.renderer.getGroundY() - 80);
          this.renderer && this.renderer.spawnFloatText(tgt.cell, `-${overflow} BREAK`, '#4cc3ff', floatIdx++);
        }
      }
    }

    // Дренажи резистов и статов
    if (st.phyResDmg) { tgt.phyRes -= rollVal(st.phyResDmg); }
    if (st.expResDmg) { tgt.expRes -= rollVal(st.expResDmg); }
    if (st.eleResDmg) { tgt.eleRes -= rollVal(st.eleResDmg); }
    if (st.heaCapDmg) { tgt.heatMax = Math.max(BATTLE.MIN_DRAIN_STAT, tgt.heatMax - rollVal(st.heaCapDmg)); }
    if (st.heaColDmg) { tgt.heatCooling = Math.max(BATTLE.MIN_DRAIN_STAT, tgt.heatCooling - rollVal(st.heaColDmg)); }
    if (st.eneCapDmg) {
      tgt.energyMax = Math.max(BATTLE.MIN_DRAIN_STAT, tgt.energyMax - rollVal(st.eneCapDmg));
      tgt.energy = Math.min(tgt.energy, tgt.energyMax);
    }
    if (st.eneRegDmg) { tgt.energyRegen = Math.max(BATTLE.MIN_DRAIN_STAT, tgt.energyRegen - rollVal(st.eneRegDmg)); }

    // Отдача по атакующему (backfire)
    const backfire = Math.round(st.backfire || 0);
    if (backfire > 0) {
      atk.hp = Math.max(1, atk.hp - backfire);
      this.renderer && this.renderer.spawnFloatText(atk.cell, `-${backfire}`, '#ff5c52', 0);
    }

    // Сдвиги (push / pull / recoil / retreat / advance)
    const dirToTarget = tgt.cell >= atk.cell ? 1 : -1;
    if (st.push) { tgt.cell = this.shiftCell(targetSide, dirToTarget * Math.round(st.push)); }
    if (st.pull) { tgt.cell = this.shiftCell(targetSide, -dirToTarget * Math.round(st.pull)); }
    if (st.recoil) { atk.cell = this.shiftCell(attackerSide, -dirToTarget * Math.round(st.recoil)); }
    if (st.retreat) { atk.cell = this.shiftCell(attackerSide, -dirToTarget * Math.round(st.retreat)); }
    if (st.advance) { atk.cell = this.shiftCell(attackerSide, dirToTarget * Math.round(st.advance)); }

    this.updateHud();
    await this.waitFrames(8);
    this.renderer && this.renderer.setMechMotion(targetSide, { kind: 'idle', progress: 0 });
  }

  checkGameOver() {
    if (this.state.over) { return true; }
    const pDead = this.state.player.hp <= 0;
    const eDead = this.state.enemy.hp <= 0;
    if (!pDead && !eDead) { return false; }

    this.state.over = true;
    this.stopTurnTimer();
    const winner = eDead && !pDead ? 'player' : 'enemy';
    this.state.winner = winner;

    const loser = winner === 'player' ? this.state.enemy : this.state.player;
    Audio.playSfx(winner === 'player' ? 'missionComplete' : 'explosion.big');
    if (this.renderer) {
      this.renderer.spawnEffect('effect_explosionBig1', this.renderer.getCellX(loser.cell), this.renderer.getGroundY() - 85);
    }
    this.updateHud();

    setTimeout(() => this.showResult(winner), 750);
    return true;
  }

  showResult(winner) {
    const win = winner === 'player';
    const summary = {
      winner,
      turns: this.state.turnNumber,
      playerHp: Math.max(0, this.state.player.hp),
      playerHpMax: this.state.player.hpMax,
      enemyHp: Math.max(0, this.state.enemy.hp),
      enemyHpMax: this.state.enemy.hpMax,
    };

    if (typeof this.onEnd === 'function') {
      this.onEnd(summary);
    }

    if (this.dom.resultModal) {
      const card = this.dom.resultModal.querySelector('.modal-result');
      if (card) {
        card.classList.toggle('win', win);
        card.classList.toggle('lose', !win);
      }
      if (this.dom.resultTitle) { this.dom.resultTitle.textContent = win ? 'Победа!' : 'Поражение'; }
      if (this.dom.resultBody) {
        this.dom.resultBody.textContent = `Ходов: ${summary.turns} · Ваше HP: ${summary.playerHp} / ${summary.playerHpMax}`;
      }
      if (this.dom.resultAgain) {
        this.dom.resultAgain.onclick = () => {
          window.closeModal && window.closeModal('result-modal');
          startBattle(this.cfg);
        };
      }
      if (this.dom.resultMenu) {
        this.dom.resultMenu.onclick = () => {
          window.closeModal && window.closeModal('result-modal');
          this.abortToMenu();
        };
      }
      window.openModal && window.openModal('result-modal');
    }
  }
}

export function startBattle(cfg = {}) {
  stopBattle();
  activeBattle = new Battle(cfg);
  activeBattle.start();
  return activeBattle;
}

export function stopBattle() {
  if (activeBattle) {
    activeBattle.destroy();
    activeBattle = null;
  }
}

export function isActive() {
  return !!(activeBattle && !activeBattle.state.over);
}
