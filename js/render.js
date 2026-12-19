// js/render.js — Canvas-рендер арены, мехов (слои по joints/attachment) и эффектов.
// Файл 8 из 13. Зависит от: config.js, assets.js (через namespace-import, отсутствие
// отдельных функций не ломает загрузку). battle.js / hangar.js работают через API внизу.
//
// ПРЕДПОЛОЖЕНИЯ (проверить в браузере, правятся константами ниже):
//  - SPRITES_FACE_RIGHT: спрайты предметов смотрят ВПРАВО (charge engine сзади слева, x≈0.1).
//  - Геометрия как в BMMechView.as: ребёнок.topLeft = торс.joint[key] - ребёнок.attachment{x,y}.
//  - Фон/пол/картинки эффектов берутся из assets.js; размеры файлов в справочниках не указаны,
//    поэтому пол масштабируется по высоте FLOOR_H, фон — «cover» с лёгким параллаксом.

import { ARENA, ANIM, MECH_LAYERS, ARENAS, PATHS } from './config.js';
import * as Assets from './assets.js';
import * as Items from './items.js';

const CELL = ARENA.CELL_PX;
const SIZE = ARENA.SIZE;
const WORLD_W = CELL * SIZE;
const FPS = ANIM.FPS || 30;
const TAU = Math.PI * 2;

const SPRITES_FACE_RIGHT = true;
const GROUND_RATIO = 0.8;      // линия земли (доля высоты канваса)
const FLOOR_H = 150;           // высота полосы пола в мировых px
const FLOOR_TOP = -34;         // верх пола относительно земли
const ZOOM_MIN = 0.45;
const ZOOM_MAX = 1;
const JUMP_HEIGHT = 130;
const MECH_SCALE = 0.6;        // спрайты предметов крупные (торс ~200px, оружие ~300px) — в арене мех уменьшается
const BREATH_PX = (ANIM.BREATHING_AMPLITUDE || 10) / 2; // размах дыхания ±5px
const OFF_PAD = 40;
const SHADOW_NAME = 'mcMechShadow';

const LAYER_KEY = {
  chargeEngine: 'charge', side2: 'side2', side4: 'side4', top2: 'top2', harpoon: 'hook',
  leg2: 'leg2', drone: 'drone', torso: 'torso', top1: 'top1', leg1: 'leg1', side1: 'side1', side3: 'side3',
};
const LEG_KEYS = new Set(['leg1', 'leg2']);

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const cellX = (cell) => (cell + 0.5) * CELL;
const nowMs = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());

// ---------------------------------------------------------------------------
// 1. Загрузка картинок (синхронный доступ + фоновая подгрузка, без спама повторов)
// ---------------------------------------------------------------------------
const own = new Map();
const pending = new Set();
const failedAt = new Map();

function ready(img) {
  if (!img) return false;
  try { if (typeof Assets.isImageReady === 'function') return !!Assets.isImageReady(img); } catch (e) { /* ignore */ }
  return !!(img.complete !== false && (img.naturalWidth || img.width));
}

function cached(key, getSync, loadAsync) {
  const c = own.get(key);
  if (c && ready(c)) return c;
  let s = null;
  try { s = getSync && getSync(); } catch (e) { s = null; }
  if (s && ready(s)) { own.set(key, s); return s; }
  if (pending.has(key)) return null;
  if (nowMs() - (failedAt.get(key) || -1e9) < 5000) return null;
  pending.add(key);
  let p = null;
  try { p = loadAsync && loadAsync(); } catch (e) { p = null; }
  Promise.resolve(p)
    .then((img) => { if (img && ready(img)) own.set(key, img); else failedAt.set(key, nowMs()); })
    .catch(() => failedAt.set(key, nowMs()))
    .finally(() => pending.delete(key));
  return null;
}

// Прямая загрузка картинок предметов (без общего кэша assets.js): <img> + onload.
// Если файла нет (404), показываем иконку «неизвестный предмет», а в консоль пишем путь.
const directImgs = new Map();
function directImg(url) {
  let e = directImgs.get(url);
  if (!e) {
    const img = new Image();
    e = { img, ok: false, fail: false };
    img.onload = () => { e.ok = true; };
    img.onerror = () => { e.fail = true; console.warn('render.js: не загрузилась картинка', url); };
    img.src = url;
    directImgs.set(url, e);
  }
  if (e.ok && e.img.naturalWidth > 0) return e.img;
  if (e.fail && url !== PATHS.unknownItemIcon) return directImg(PATHS.unknownItemIcon);
  return null;
}
const itemImg = (url) => (url ? directImg(url) : null);

const bgImg = (name) => (name ? cached('b:' + name,
  () => Assets.getCachedAssetImage && Assets.getCachedAssetImage('backgrounds', name),
  () => (Assets.loadAssetImage ? Assets.loadAssetImage('backgrounds', name) : Assets.loadBackground && Assets.loadBackground(name))) : null);

const fxCache = new Map();
const fxPending = new Map();
function getEffect(name) {
  let e = fxCache.get(name);
  if (e) return e;
  try { e = Assets.getCachedEffect && Assets.getCachedEffect(name); } catch (err) { e = null; }
  if (e && e.images && e.images.length) { fxCache.set(name, e); return e; }
  if (!fxPending.has(name) && nowMs() - (failedAt.get('fx:' + name) || -1e9) > 5000) {
    let p = null;
    try { p = Assets.loadEffect && Assets.loadEffect(name); } catch (err) { p = null; }
    fxPending.set(name, Promise.resolve(p).then((r) => {
      if (r && r.images && r.images.length) fxCache.set(name, r); else failedAt.set('fx:' + name, nowMs());
      return fxCache.get(name) || null;
    }).catch(() => { failedAt.set('fx:' + name, nowMs()); return null; })
      .finally(() => fxPending.delete(name)));
  }
  return null;
}
function waitEffect(name, timeoutMs = 1500) {
  const e = getEffect(name);
  if (e) return Promise.resolve(e);
  const p = fxPending.get(name);
  if (!p) return Promise.resolve(null);
  return Promise.race([p, new Promise((r) => setTimeout(() => r(null), timeoutMs))]);
}

// ---------------------------------------------------------------------------
// 2. Раскладка меха (joints) — общая для арены и превью ангара
// ---------------------------------------------------------------------------
// ВАЖНО: в боевом мехе item.raw — СЫРАЯ запись items.json (её регистрирует mech.js): в ней нет
// imageUrl и размеров. Картинку, размеры и attachment (в т.ч. синтетические) даёт items.js.
function normItem(it) {
  if (!it) return null;
  try {
    return (Items.getItemById && Items.getItemById(it.id))
      || (Items.getItemByName && it.name && Items.getItemByName(it.name)) || null;
  } catch (e) { return null; }
}

function itemUrl(it) {
  const n = normItem(it);
  return (n && n.imageUrl) || (it && it.imageUrl) || null;
}

function itemAttachment(it) {
  const n = normItem(it);
  return (n && n.attachment) || (it && (it.attachment || (it.raw && it.raw.attachment))) || null;
}

function itemSize(it) {
  const img = itemImg(itemUrl(it));
  if (img) return { w: img.naturalWidth || img.width, h: img.naturalHeight || img.height, real: true };
  const n = normItem(it);
  const r = n || (it && it.raw) || it || {};
  return { w: r.width || 160, h: r.height || 160, real: false };
}

function ownAnchor(it, size) {
  const a = itemAttachment(it);
  if (a && typeof a.x === 'number' && typeof a.y === 'number') return { x: a.x, y: a.y };
  if (a && a.torso && typeof a.torso.x === 'number') return { x: a.torso.x, y: a.torso.y };
  const t = it && it.type;
  if (t === 'LEGS') return { x: size.w * 0.5, y: size.h * 0.1 };
  if (t === 'SIDE_WEAPON') return { x: size.w * 0.3, y: size.h * 0.5 };
  if (t === 'TOP_WEAPON') return { x: size.w * 0.3, y: size.h * 0.8 };
  return { x: size.w * 0.5, y: size.h * 0.5 };
}

function buildLayout(mech) {
  const items = (mech && mech.items) || {};
  const torso = items.torso;
  const parts = {};
  let sig = 0;
  if (!torso) return { empty: true, parts, sig, rect: { l: -80, t: -160, r: 80, b: 0 }, ax: 0, bottom: 0 };

  const ts = itemSize(torso);
  sig += ts.real ? 1 : 0;
  parts.torso = { item: torso, x: 0, y: 0, w: ts.w, h: ts.h };
  const ta = itemAttachment(torso) || {};

  const place = (key, item, joint, fallback) => {
    if (!item) return;
    const j = joint || fallback;
    if (!j) return;
    const s = itemSize(item);
    sig += s.real ? 1 : 0;
    const a = ownAnchor(item, s);
    parts[key] = { item, x: j.x - a.x, y: j.y - a.y, w: s.w, h: s.h };
  };

  place('leg1', items.legs, ta.leg1, { x: ts.w * 0.4, y: ts.h * 0.9 });
  place('leg2', items.legs, ta.leg2, { x: ts.w * 0.8, y: ts.h * 0.9 });
  (mech.side || []).forEach((it, i) => place('side' + (i + 1), it, ta['side' + (i + 1)]));
  (mech.top || []).forEach((it, i) => place('top' + (i + 1), it, ta['top' + (i + 1)]));
  place('charge', items.charge, ta.charge, { x: ts.w * 0.1, y: ts.h * 0.5 });
  place('hook', items.hook, ta.side2 || ta.charge, { x: ts.w * 0.5, y: ts.h * 0.5 });

  let droneBox = null;
  if (items.drone) {
    const s = itemSize(items.drone);
    sig += s.real ? 1 : 0;
    const off = ANIM.DRONE_OFFSET || { x: -80, y: -90 };
    const cx = ts.w / 2 + off.x;
    const cy = ts.h / 2 + off.y;
    parts.drone = { item: items.drone, x: cx - s.w / 2, y: cy - s.h / 2, w: s.w, h: s.h, drone: true };
    droneBox = parts.drone;
  }

  // якорь: центр по X между торсом и ногами, «земля» — низ ног (или торса)
  let minX = parts.torso.x;
  let maxX = parts.torso.x + parts.torso.w;
  let bottom = parts.torso.y + parts.torso.h;
  for (const k of ['leg1', 'leg2']) {
    const p = parts[k];
    if (!p) continue;
    minX = Math.min(minX, p.x);
    maxX = Math.max(maxX, p.x + p.w);
    bottom = Math.max(bottom, p.y + p.h);
  }
  const ax = (minX + maxX) / 2;

  let l = Infinity; let t = Infinity; let r = -Infinity; let b = -Infinity;
  for (const p of Object.values(parts)) {
    l = Math.min(l, p.x); t = Math.min(t, p.y); r = Math.max(r, p.x + p.w); b = Math.max(b, p.y + p.h);
  }
  void droneBox;
  return { empty: false, parts, sig, ax, bottom, rect: { l: l - ax, t: t - bottom, r: r - ax, b: b - bottom } };
}

// ---------------------------------------------------------------------------
// 3. Вид меха: оффскрин-холст + анимационное состояние
// ---------------------------------------------------------------------------
function makeCanvas(w, h) {
  if (typeof document !== 'undefined') {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    return c;
  }
  return new OffscreenCanvas(w, h);
}

function createView(mech, cell = 0) {
  const v = {
    mech, cell, x: cellX(cell), facing: 1, lift: 0, alpha: 1, sink: 0,
    flash: 0, shakeT: 0, walkF: 0, walking: false, jumpU: -1, hpRatio: 1,
    charging: false, shutdown: false, dead: false, recoil: {}, breathF: Math.random() * ANIM.BREATHING_FRAMES,
    layout: null, off: null, offCtx: null, ox: 0, oy: 0, sig: -1,
  };
  syncLayout(v, true);
  return v;
}

function syncLayout(v, force = false) {
  const lay = buildLayout(v.mech);
  if (!force && lay.sig === v.sig && v.layout) return;
  v.sig = lay.sig;
  v.layout = lay;
  const half = Math.ceil(Math.max(-lay.rect.l, lay.rect.r)) + OFF_PAD;
  const oy = Math.ceil(-lay.rect.t) + OFF_PAD;
  const w = half * 2;
  const h = oy + Math.ceil(Math.max(lay.rect.b, 0)) + OFF_PAD;
  if (!v.off || v.off.width !== w || v.off.height !== h) {
    v.off = makeCanvas(w, h);
    v.offCtx = v.off.getContext('2d');
  }
  v.ox = half; v.oy = oy;
}

function facingSign(v) { return SPRITES_FACE_RIGHT ? v.facing : -v.facing; }

function partOffset(v, key) {
  let dx = 0; let dy = 0;
  const isLeg = LEG_KEYS.has(key);
  const phase = (v.walkF / ANIM.WALKING_FRAMES) * TAU;
  const limp = v.hpRatio <= ANIM.LIMP_HP_RATIO;

  if (!isLeg && !(key === 'drone')) {
    if (!v.shutdown && !v.dead) dy += Math.sin(TAU * v.breathF / ANIM.BREATHING_FRAMES) * BREATH_PX;
    if (v.walking) dy -= Math.abs(Math.sin(phase)) * 5;
    if (limp) dy += 6;
    if (v.shutdown) dy += 10;
  }
  if (key === 'drone') dy += Math.sin(TAU * v.breathF / (ANIM.BREATHING_FRAMES * 0.6)) * 6;

  if (isLeg) {
    const sgn = key === 'leg1' ? 1 : -1;
    if (v.walking) {
      dx += Math.sin(phase) * 16 * sgn;
      dy -= Math.max(0, Math.cos(phase) * sgn) * 10;
    }
    if (v.jumpU >= 0) {
      const s = Math.sin(Math.PI * v.jumpU);
      dy -= s * 18; dx += s * 8 * sgn;
    }
    if (v.shutdown) dx += sgn > 0 ? -10 : 10;
    if (limp && key === 'leg2') dx -= 6;
  }
  if (key.startsWith('side') || key.startsWith('top')) dx -= (v.recoil[key] || 0) * 10;
  return { dx, dy };
}

function drawPart(c, v, key) {
  const p = v.layout.parts[key];
  if (!p) return;
  const { dx, dy } = partOffset(v, key);
  const x = p.x - v.layout.ax + dx;
  const y = p.y - v.layout.bottom + dy;
  const img = itemImg(itemUrl(p.item));
  if (img) {
    c.drawImage(img, x, y, p.w, p.h);
  } else {
    c.save();
    c.globalAlpha = 0.35;
    c.fillStyle = '#6aa0ff';
    c.fillRect(x, y, p.w, p.h);
    c.restore();
  }
}

function renderViewOff(v) {
  const c = v.offCtx;
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.globalAlpha = 1;
  c.globalCompositeOperation = 'source-over';
  c.clearRect(0, 0, v.off.width, v.off.height);
  if (v.layout.empty) return;
  c.translate(v.ox, v.oy);
  if (facingSign(v) < 0) c.scale(-1, 1);
  for (const name of MECH_LAYERS) {
    const key = LAYER_KEY[name];
    if (!key) continue;                       // 'shadow' рисуется на мировом уровне
    if (key === 'charge' && !v.charging) continue;
    drawPart(c, v, key);
  }
  // тонировка: вспышка попадания / отключение (shutdown)
  let tint = null;
  if (v.flash > 0) tint = { color: '#ff3b3b', a: clamp(v.flash, 0, 1) * 0.65 };
  else if (v.shutdown) tint = { color: '#000814', a: 0.4 };
  if (tint) {
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.globalCompositeOperation = 'source-atop';
    c.globalAlpha = tint.a;
    c.fillStyle = tint.color;
    c.fillRect(0, 0, v.off.width, v.off.height);
    c.globalAlpha = 1;
    c.globalCompositeOperation = 'source-over';
  }
}

function partWorldPos(v, key) {
  const p = v.layout.parts[key] || v.layout.parts.torso;
  if (!p) return { x: v.x, y: -v.lift - 80 };
  const lx = (p.x + p.w / 2 - v.layout.ax) * MECH_SCALE;
  const ly = (p.y + p.h / 2 - v.layout.bottom) * MECH_SCALE;
  return { x: v.x + facingSign(v) * lx, y: -v.lift + ly };
}

// ---------------------------------------------------------------------------
// 4. Рендерер арены
// ---------------------------------------------------------------------------
const ELEMENT_FX = {
  PHYSICAL: 'effect_getHit_phys1', EXPLOSIVE: 'effect_explosionMedium1',
  ELECTRIC: 'effect_electricity2', HEAT: 'effect_getHit_heat1', ENERGY: 'effect_getHit_energy1',
};
const ELEMENT_COLOR = {
  PHYSICAL: '#ffd27a', EXPLOSIVE: '#ff8a3d', ELECTRIC: '#7fd4ff', HEAT: '#ff5a3a', ENERGY: '#b98cff',
};

export function createRenderer(canvas, options = {}) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;
  const groundY = Math.round(H * GROUND_RATIO);
  const views = [];
  const cam = { x: WORLD_W / 2, z: 0.7, shake: 0 };
  const tweens = [];
  const fx = [];
  const texts = [];
  const shots = [];
  let arena = { background: null, floor: null };
  let highlights = [];
  let hlColor = '#37e6ff';
  let time = 0;
  let raf = 0;
  let last = 0;
  let running = false;

  // --- арена ---
  function setArena(arg) {
    if (arg && typeof arg === 'object') {
      arena = { background: arg.background || null, floor: arg.floor || null };
    } else {
      const a = ARENAS.find((x) => x.id === arg) || ARENAS[0];
      arena = { background: a.background, floor: a.floor };
    }
    bgImg(arena.background); bgImg(arena.floor); bgImg(SHADOW_NAME);
  }

  // --- мехи ---
  function setMechs(mechs, cells) {
    views.length = 0;
    const start = cells || (ARENA.START_POSITIONS && ARENA.START_POSITIONS[0]) || [4, 5];
    mechs.forEach((m, i) => {
      const v = createView(m, start[i] != null ? start[i] : i * 3 + 2);
      views.push(v);
    });
    views.forEach((v, i) => {
      const o = views[1 - i];
      if (o) v.facing = o.x >= v.x ? 1 : -1;
    });
    snapCamera();
  }
  const getView = (i) => views[i];

  function tween(dur, fn) {
    return new Promise((resolve) => {
      if (dur <= 0) { fn(1); resolve(); return; }
      tweens.push({ t: 0, dur, fn, resolve });
    });
  }

  // --- API действий (все возвращают Promise, завершающийся по окончании анимации) ---
  function setHpRatio(i, r) { if (views[i]) views[i].hpRatio = clamp(r, 0, 1); }
  function setShutdown(i, on) { if (views[i]) views[i].shutdown = !!on; }
  function setCell(i, cell) { const v = views[i]; if (v) { v.cell = cell; v.x = cellX(cell); } }

  /** mode: 'walk' | 'jump' | 'slide' (push/pull/recoil/retreat/advance) | 'charge' | 'teleport' */
  function moveMech(i, toCell, opts = {}) {
    const v = views[i];
    if (!v) return Promise.resolve();
    const mode = opts.mode || 'walk';
    const from = v.x;
    const to = cellX(toCell);
    const cells = Math.abs(toCell - v.cell);
    v.cell = toCell;
    if (cells === 0 && mode !== 'teleport') return Promise.resolve();

    if (mode === 'teleport') {
      playEffect('effect_teleport', { x: from, y: -v.lift - 90 });
      return tween(0.3, (p) => { v.alpha = 1 - p; }).then(() => {
        v.x = to;
        playEffect('effect_teleport', { x: to, y: -90 });
        return tween(0.3, (p) => { v.alpha = p; });
      });
    }
    if (mode === 'jump') {
      const dur = ANIM.JUMPING_FRAMES / FPS;
      const h = JUMP_HEIGHT + cells * 10;
      return tween(dur, (p) => {
        v.x = lerp(from, to, p); v.jumpU = p; v.lift = 4 * p * (1 - p) * h;
        if (p >= 1) { v.jumpU = -1; v.lift = 0; }
      });
    }
    if (mode === 'charge') {
      v.charging = true;
      return tween(0.35 + cells * 0.03, (p) => { v.x = lerp(from, to, p * p); })
        .then(() => { v.charging = false; });
    }
    if (mode === 'slide') {
      return tween(0.18 + cells * 0.08, (p) => { v.x = lerp(from, to, 1 - (1 - p) * (1 - p)); });
    }
    const speed = v.hpRatio <= ANIM.LIMP_HP_RATIO ? ANIM.LIMP_SPEED_MULT : 1;
    const dur = (cells * ANIM.WALKING_FRAMES) / (FPS * speed);
    v.walking = true;
    return tween(dur, (p) => {
      v.x = lerp(from, to, p);
      if (p >= 1) v.walking = false;
    });
  }

  function hitMech(i, o = {}) {
    const v = views[i];
    if (!v) return Promise.resolve();
    v.flash = 1; v.shakeT = 0.3; cam.shake = Math.max(cam.shake, o.big ? 10 : 5);
    const el = o.element || 'PHYSICAL';
    const pos = partWorldPos(v, 'torso');
    const done = playEffect(o.effect || ELEMENT_FX[el] || ELEMENT_FX.PHYSICAL, { x: pos.x, y: pos.y });
    if (o.text != null || o.damage != null) {
      addText(pos.x, pos.y - 60, o.text != null ? o.text : '-' + o.damage, { color: o.color || ELEMENT_COLOR[el] || '#fff', size: o.big ? 40 : 30 });
    }
    return done;
  }

  /** Отдача оружия без снаряда (ближний бой, дрон и т.п.). */
  function fireWeapon(i, key) { const v = views[i]; if (v) v.recoil[key] = 1; }

  /** kind: 'bullet' | 'beam' | 'lob' | 'chain'. weaponKey: 'side1'..'side4' | 'top1' | 'top2' | 'drone' | 'hook' */
  function shoot(from, to, o = {}) {
    const a = views[from]; const b = views[to];
    if (!a || !b) return Promise.resolve();
    const key = o.weaponKey || 'side1';
    a.recoil[key] = 1;
    const p0 = partWorldPos(a, key);
    const p1 = partWorldPos(b, 'torso');
    return new Promise((resolve) => {
      shots.push({
        kind: o.kind || 'bullet', p0, p1, color: o.color || ELEMENT_COLOR[o.element] || '#ffe08a',
        t: 0, dur: o.duration || (o.kind === 'lob' ? 0.6 : o.kind === 'beam' ? 0.3 : 0.25), resolve,
      });
    });
  }

  function playEffect(name, o = {}) {
    return waitEffect(name).then((e) => new Promise((resolve) => {
      if (!e) { resolve(); return; }
      const v = o.mech != null ? views[o.mech] : null;
      const pos = v ? partWorldPos(v, o.part || 'torso') : { x: o.x != null ? o.x : (o.cell != null ? cellX(o.cell) : WORLD_W / 2), y: o.y != null ? o.y : -90 };
      fx.push({ e, x: pos.x, y: pos.y, f: 0, scale: o.scale || 1, flip: o.flip ? -1 : 1, speed: o.speed || 1, resolve });
    }));
  }

  function addText(x, y, text, o = {}) {
    texts.push({ x, y, text: String(text), life: 0, dur: o.dur || 1.1, color: o.color || '#fff', size: o.size || 28 });
  }

  function killMech(i) {
    const v = views[i];
    if (!v) return Promise.resolve();
    v.dead = true; cam.shake = 14;
    playEffect('effect_explosionBig1', { mech: i });
    return tween(1.2, (p) => { v.alpha = 1 - p; v.sink = p * 30; });
  }

  function setHighlights(cells, color) { highlights = cells || []; if (color) hlColor = color; }
  function cellAtScreen(clientX, clientY) {
    const r = canvas.getBoundingClientRect();
    const sx = (clientX - r.left) * (W / r.width);
    void clientY;
    const wx = (sx - W / 2) / cam.z + cam.x;
    const c = Math.floor(wx / CELL);
    return c >= 0 && c < SIZE ? c : -1;
  }

  // --- камера ---
  function targetCam() {
    const act = views.filter((v) => !v.dead || v.alpha > 0.2);
    if (!act.length) return { x: WORLD_W / 2, z: ZOOM_MIN };
    const xs = act.map((v) => v.x);
    const mn = Math.min(...xs); const mx = Math.max(...xs);
    const z = clamp((W * 0.78) / (mx - mn + 460), ZOOM_MIN, ZOOM_MAX);
    return { x: (mn + mx) / 2, z };
  }
  function clampCamX(x, z) {
    const half = W / (2 * z);
    const lo = half - 80; const hi = WORLD_W - half + 80;
    return lo > hi ? WORLD_W / 2 : clamp(x, lo, hi);
  }
  function snapCamera() { const t = targetCam(); cam.z = t.z; cam.x = clampCamX(t.x, t.z); }

  // --- update ---
  function update(dt) {
    dt = Math.min(dt, 0.1);
    time += dt;
    for (let i = tweens.length - 1; i >= 0; i--) {
      const t = tweens[i];
      t.t += dt;
      const p = clamp(t.t / t.dur, 0, 1);
      t.fn(p);
      if (p >= 1) { tweens.splice(i, 1); t.resolve(); }
    }
    for (const v of views) {
      v.breathF += dt * FPS;
      if (v.walking) v.walkF += dt * FPS * (v.hpRatio <= ANIM.LIMP_HP_RATIO ? ANIM.LIMP_SPEED_MULT : 1);
      else v.walkF = 0;
      v.flash = Math.max(0, v.flash - dt * 4);
      v.shakeT = Math.max(0, v.shakeT - dt);
      for (const k of Object.keys(v.recoil)) v.recoil[k] = Math.max(0, v.recoil[k] - dt * 4);
      syncLayout(v);
    }
    if (views.length === 2) {
      const [a, b] = views;
      if (Math.abs(a.x - b.x) > 1) { a.facing = b.x > a.x ? 1 : -1; b.facing = -a.facing; }
    }
    for (let i = fx.length - 1; i >= 0; i--) {
      const f = fx[i];
      f.f += dt * FPS * f.speed;
      if (f.f >= f.e.images.length) { fx.splice(i, 1); f.resolve(); }
    }
    for (let i = shots.length - 1; i >= 0; i--) {
      const s = shots[i];
      s.t += dt;
      if (s.t >= s.dur) { shots.splice(i, 1); s.resolve(); }
    }
    for (let i = texts.length - 1; i >= 0; i--) {
      texts[i].life += dt;
      if (texts[i].life >= texts[i].dur) texts.splice(i, 1);
    }
    const tc = targetCam();
    const k = 1 - Math.exp(-dt * 6);
    cam.z = lerp(cam.z, tc.z, k);
    cam.x = clampCamX(lerp(cam.x, tc.x, k), cam.z);
    cam.shake = Math.max(0, cam.shake - dt * 30);
  }

  // --- draw ---
  function drawBackground() {
    ctx.fillStyle = '#05070c';
    ctx.fillRect(0, 0, W, H);
    const bg = bgImg(arena.background);
    if (bg) {
      const iw = bg.naturalWidth || bg.width; const ih = bg.naturalHeight || bg.height;
      const s = Math.max(W / iw, H / ih) * 1.06;
      const px = -(cam.x - WORLD_W / 2) * 0.03;
      ctx.drawImage(bg, (W - iw * s) / 2 + px, (H - ih * s) / 2, iw * s, ih * s);
    }
  }

  function drawFloor() {
    const half = W / (2 * cam.z);
    const left = cam.x - half; const right = cam.x + half;
    const fl = bgImg(arena.floor);
    if (fl) {
      const iw = fl.naturalWidth || fl.width; const ih = fl.naturalHeight || fl.height;
      const tw = Math.max(64, Math.round(iw * (FLOOR_H / ih)));
      for (let x = Math.floor((left - tw) / tw) * tw; x < right + tw; x += tw) ctx.drawImage(fl, x, FLOOR_TOP, tw + 1, FLOOR_H);
    } else {
      const g = ctx.createLinearGradient(0, FLOOR_TOP, 0, FLOOR_TOP + FLOOR_H);
      g.addColorStop(0, '#2a3140'); g.addColorStop(1, '#0d1118');
      ctx.fillStyle = g;
      ctx.fillRect(left - 10, FLOOR_TOP, right - left + 20, FLOOR_H);
    }
    ctx.fillStyle = '#0b0f14';
    ctx.fillRect(left - 10, FLOOR_TOP + FLOOR_H - 1, right - left + 20, 600);
    // сетка клеток
    ctx.strokeStyle = 'rgba(255,255,255,0.12)'; ctx.lineWidth = 2;
    ctx.beginPath();
    for (let c = 0; c <= SIZE; c++) { ctx.moveTo(c * CELL, -4); ctx.lineTo(c * CELL, 10); }
    ctx.stroke();
    if (highlights.length) {
      ctx.save();
      ctx.globalAlpha = 0.35 + Math.sin(time * 6) * 0.15;
      ctx.fillStyle = hlColor;
      for (const c of highlights) if (c >= 0 && c < SIZE) ctx.fillRect(c * CELL + 8, -8, CELL - 16, 14);
      ctx.restore();
    }
  }

  function drawShadow(v) {
    if (v.layout.empty) return;
    const w = Math.max(120, (v.layout.rect.r - v.layout.rect.l) * 0.9 * MECH_SCALE) * (1 - clamp(v.lift / 400, 0, 0.5));
    const sh = bgImg(SHADOW_NAME);
    ctx.save();
    ctx.globalAlpha = 0.55 * v.alpha;
    if (sh) {
      const iw = sh.naturalWidth || sh.width; const ih = sh.naturalHeight || sh.height;
      const h = ih * (w / iw);
      ctx.drawImage(sh, v.x - w / 2, -h / 2 + 4, w, h);
    } else {
      ctx.fillStyle = '#000';
      ctx.beginPath(); ctx.ellipse(v.x, 4, w / 2, 12, 0, 0, TAU); ctx.fill();
    }
    ctx.restore();
  }

  function drawMechWorld(v) {
    drawShadow(v);
    if (v.layout.empty) return;
    renderViewOff(v);
    const sx = v.shakeT > 0 ? Math.sin(time * 90) * 6 * (v.shakeT / 0.3) : 0;
    ctx.save();
    ctx.globalAlpha = v.alpha;
    ctx.drawImage(v.off, v.x - v.ox * MECH_SCALE + sx, -v.lift + v.sink - v.oy * MECH_SCALE, v.off.width * MECH_SCALE, v.off.height * MECH_SCALE);
    ctx.restore();
  }

  function drawShots() {
    for (const s of shots) {
      const p = clamp(s.t / s.dur, 0, 1);
      ctx.save();
      ctx.strokeStyle = s.color; ctx.fillStyle = s.color; ctx.lineCap = 'round';
      if (s.kind === 'beam') {
        ctx.globalAlpha = 1 - p; ctx.lineWidth = 10 * (1 - p) + 2;
        ctx.shadowColor = s.color; ctx.shadowBlur = 20;
        ctx.beginPath(); ctx.moveTo(s.p0.x, s.p0.y); ctx.lineTo(s.p1.x, s.p1.y); ctx.stroke();
      } else if (s.kind === 'chain') {
        const e = p < 0.5 ? p * 2 : 1;
        ctx.lineWidth = 4; ctx.setLineDash([10, 6]);
        ctx.beginPath(); ctx.moveTo(s.p0.x, s.p0.y);
        ctx.lineTo(lerp(s.p0.x, s.p1.x, e), lerp(s.p0.y, s.p1.y, e)); ctx.stroke();
      } else if (s.kind === 'lob') {
        const x = lerp(s.p0.x, s.p1.x, p);
        const y = lerp(s.p0.y, s.p1.y, p) - Math.sin(Math.PI * p) * 160;
        ctx.beginPath(); ctx.arc(x, y, 10, 0, TAU); ctx.fill();
      } else {
        for (let k = 0; k < 4; k++) {
          const q = clamp(p - k * 0.06, 0, 1);
          ctx.globalAlpha = 1 - k * 0.22;
          ctx.beginPath();
          ctx.arc(lerp(s.p0.x, s.p1.x, q), lerp(s.p0.y, s.p1.y, q), 7 - k, 0, TAU);
          ctx.fill();
        }
      }
      ctx.restore();
    }
  }

  function drawFx() {
    for (const f of fx) {
      const img = f.e.images[Math.min(Math.floor(f.f), f.e.images.length - 1)];
      if (!img || !ready(img)) continue;
      const iw = img.naturalWidth || img.width; const ih = img.naturalHeight || img.height;
      ctx.save();
      ctx.translate(f.x, f.y);
      ctx.scale(f.flip * f.scale, f.scale);
      ctx.drawImage(img, -iw / 2, -ih / 2, iw, ih);
      ctx.restore();
    }
    ctx.textAlign = 'center'; ctx.lineJoin = 'round';
    for (const t of texts) {
      const p = t.life / t.dur;
      ctx.save();
      ctx.globalAlpha = 1 - clamp((p - 0.6) / 0.4, 0, 1);
      ctx.font = `bold ${t.size}px sans-serif`;
      ctx.lineWidth = 5; ctx.strokeStyle = '#000';
      const y = t.y - p * 70;
      ctx.strokeText(t.text, t.x, y);
      ctx.fillStyle = t.color; ctx.fillText(t.text, t.x, y);
      ctx.restore();
    }
  }

  function draw() {
    drawBackground();
    ctx.save();
    const sx = cam.shake ? (Math.random() - 0.5) * cam.shake : 0;
    const sy = cam.shake ? (Math.random() - 0.5) * cam.shake : 0;
    ctx.translate(W / 2 + sx, groundY + sy);
    ctx.scale(cam.z, cam.z);
    ctx.translate(-cam.x, 0);
    drawFloor();
    for (const v of views) drawMechWorld(v);
    drawShots();
    drawFx();
    ctx.restore();
  }

  function frame(ts) {
    if (!running) return;
    const dt = last ? (ts - last) / 1000 : 0;
    last = ts;
    update(dt);
    draw();
    raf = requestAnimationFrame(frame);
  }
  function start() { if (running) return; running = true; last = 0; raf = requestAnimationFrame(frame); }
  function stop() { running = false; if (raf) cancelAnimationFrame(raf); raf = 0; }
  function destroy() { stop(); views.length = 0; tweens.length = 0; fx.length = 0; texts.length = 0; shots.length = 0; }

  setArena(options.arena || 1);
  return {
    setArena, setMechs, getView, setCell, setHpRatio, setShutdown,
    moveMech, hitMech, fireWeapon, shoot, playEffect, addText, killMech,
    setHighlights, cellAtScreen, partWorldPos: (i, key) => (views[i] ? partWorldPos(views[i], key) : null),
    update, draw, start, stop, destroy, tween,
  };
}

// ---------------------------------------------------------------------------
// 5. Превью меха для Ангара (#hangar-canvas 480x420). Вызывать каждый кадр с t в секундах.
// ---------------------------------------------------------------------------
const previewViews = new WeakMap();
export function drawMechPreview(canvas, mech, opts = {}) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width; const H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  if (!mech) return;
  let v = previewViews.get(mech);
  if (!v) { v = createView(mech, 0); previewViews.set(mech, v); }
  v.facing = opts.facing || 1;
  v.breathF = (opts.t || 0) * FPS;
  syncLayout(v);
  if (v.layout.empty) return;
  renderViewOff(v);
  const s = Math.min((W * 0.94) / v.off.width, (H * 0.94) / v.off.height, 1.4);
  const dw = v.off.width * s; const dh = v.off.height * s;
  ctx.drawImage(v.off, (W - dw) / 2, H - dh - H * 0.03, dw, dh);
}

export const RENDER_CONSTANTS = Object.freeze({ CELL, SIZE, WORLD_W, SPRITES_FACE_RIGHT });
