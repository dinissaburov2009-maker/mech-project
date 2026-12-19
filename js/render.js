// ============ Super Mechs Web — js/render.js (Stage 1: Battle 800x480) ============
// Камера/зум (BMScreenBattle), BMActionRange, BMFlyingNumber, слои меха (BMMechView)
// и превью для ангара (drawMechPreview).

import {
  ARENA,
  ANIM,
  MECH_LAYERS,
  MECH_SHADOW,
  BATTLE_UI,
  urlItemImage,
} from './config.js';
import * as Assets from './assets.js';
import * as Items from './items.js';
import * as Mech from './mech.js';

const STAGE_W = ARENA.STAGE_WIDTH;   // 800
const STAGE_H = ARENA.STAGE_HEIGHT;  // 480
const CELL_PX = ARENA.CELL_PX;       // 200
const WORLD_W = ARENA.SIZE * CELL_PX;// 2000
const GROUND_Y = 362;                // линия пола над 90px нижней панелью (y=390..480)

export const RENDER_CONSTANTS = Object.freeze({
  STAGE_W,
  STAGE_H,
  CELL_PX,
  WORLD_W,
  GROUND_Y,
  MECH_SCALE: ARENA.MECH_SIZE_RATIO, // 0.7
  DRONE_OFFSET: { x: -80, y: -90 },
  FALLBACK_JOINTS: {
    leg1: { x: -12, y: 24 },
    leg2: { x: 14, y: 24 },
    top1: { x: -8, y: -42 },
    top2: { x: 12, y: -42 },
    side1: { x: 18, y: -8 },
    side2: { x: -18, y: -8 },
    side3: { x: 24, y: 6 },
    side4: { x: -24, y: 6 },
    harpoon: { x: 26, y: 12 },
    chargeEngine: { x: -28, y: 8 },
  },
});

const SLOT_ORDER_MAP = Object.freeze({
  shadow: 'shadow',
  chargeEngine: 'charge',
  side2: 'side2',
  side4: 'side4',
  top2: 'top2',
  harpoon: 'hook',
  leg2: 'legs',
  drone: 'drone',
  torso: 'torso',
  top1: 'top1',
  leg1: 'legs',
  side1: 'side1',
  side3: 'side3',
});

const clamp = (v, min, max) => Math.max(min, Math.min(max, v));

function getItemImg(itemOrId) {
  const item = typeof itemOrId === 'object' ? itemOrId : Items.getItemById(itemOrId);
  if (!item) { return null; }
  const url = Items.getItemImageUrl(item) || urlItemImage(`${item.name}.png`);
  if (!url) { return null; }
  const cached = Assets.getCachedImage(url);
  if (cached) { return cached; }
  Assets.loadItemImage(url);
  return null;
}

function tryUiImg(name, frame = 1) {
  if (!name) { return null; }
  const entry = Assets.getUiCatalogEntry(name);
  if (!entry) { return null; }
  const cached = Assets.getCachedAssetImage('ui', name, frame);
  if (cached) { return cached; }
  Assets.loadUi(name, frame);
  return null;
}

function normalizeSlots(mech) {
  if (!mech) { return null; }
  if (mech.items && (mech.top || mech.side)) {
    return {
      torso: mech.items.torso || null,
      legs: mech.items.legs || null,
      drone: mech.items.drone || null,
      charge: mech.items.charge || null,
      hook: mech.items.hook || null,
      top1: (mech.top && mech.top[0]) || null,
      top2: (mech.top && mech.top[1]) || null,
      side1: (mech.side && mech.side[0]) || null,
      side2: (mech.side && mech.side[1]) || null,
      side3: (mech.side && mech.side[2]) || null,
      side4: (mech.side && mech.side[3]) || null,
    };
  }
  const src = mech.slots || mech;
  const out = {};
  for (const k of ['torso', 'legs', 'drone', 'charge', 'hook', 'top1', 'top2', 'side1', 'side2', 'side3', 'side4']) {
    const val = src[k];
    if (!val) { out[k] = null; continue; }
    out[k] = val.item ? val.item : Items.getItemById(val.id || val);
  }
  return out;
}

function getAttachPoint(torsoItem, slotKey) {
  const att = torsoItem && torsoItem.attachment;
  if (att && att[slotKey] && typeof att[slotKey].x === 'number') {
    return att[slotKey];
  }
  return RENDER_CONSTANTS.FALLBACK_JOINTS[slotKey] || { x: 0, y: 0 };
}

function getPartPivot(item) {
  const att = item && item.attachment;
  if (att && typeof att.x === 'number' && typeof att.y === 'number') {
    return { x: att.x, y: att.y };
  }
  return { x: 0, y: 0 };
}

function drawSpriteCentered(ctx, img, x, y, rot = 0, scale = 1, alpha = 1) {
  if (!Assets.isImageReady(img)) { return; }
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.translate(x, y);
  if (rot) { ctx.rotate(rot); }
  if (scale !== 1) { ctx.scale(scale, scale); }
  ctx.drawImage(img, -img.width * 0.5, -img.height * 0.5);
  ctx.restore();
}

function drawPart(ctx, item, anchorX, anchorY, rot = 0, flipX = false, scale = 1) {
  if (!item) { return; }
  const img = getItemImg(item);
  if (!Assets.isImageReady(img)) { return; }
  const piv = getPartPivot(item);
  ctx.save();
  ctx.translate(anchorX, anchorY);
  if (flipX) { ctx.scale(-1, 1); }
  if (rot) { ctx.rotate(rot); }
  if (scale !== 1) { ctx.scale(scale, scale); }
  ctx.drawImage(img, -img.width * 0.5 - piv.x, -img.height * 0.5 - piv.y);
  ctx.restore();
}

// ---------- Mech Drawing (BMMechView layer order & animations) ----------
function drawMech(ctx, mechData, opts = {}) {
  const slots = normalizeSlots(mechData);
  if (!slots) { return; }

  const x = opts.x || 0;
  const groundY = opts.y || 0;
  const facing = opts.facing === -1 ? -1 : 1;
  const scale = opts.scale !== undefined ? opts.scale : 1;
  const t = opts.t || 0;
  const motion = opts.motion || {};
  const hpRatio = opts.hpRatio !== undefined ? opts.hpRatio : 1;
  const heatRatio = opts.heatRatio !== undefined ? opts.heatRatio : 0;

  const isLimp = hpRatio > 0 && hpRatio <= ANIM.LIMP_HP_RATIO;
  const isWalking = motion.kind === 'walk';
  const isJumping = motion.kind === 'jump' || motion.kind === 'fireJump';
  const isCharging = motion.kind === 'charge';
  const isHit = motion.kind === 'hit';
  const isAttack = motion.kind === 'attack';
  const isShutdown = !!motion.shutdown;
  const isDead = hpRatio <= 0;

  // Дыхание: 80 кадров @ 30fps = 2.667с (BMMechView.BREATHING_FRAMES = 80)
  const breathPeriod = ANIM.BREATHING_FRAMES / ANIM.FPS;
  const breathAmp = isShutdown || isDead ? 0 : ANIM.BREATHING_AMPLITUDE * 0.45;
  const breathY = Math.sin((t / breathPeriod) * Math.PI * 2) * breathAmp;

  let walkPhase = 0;
  let bodyBob = 0;
  if (isWalking) {
    const prog = clamp(motion.progress || 0, 0, 1);
    const cycles = isLimp ? 1 : 2;
    walkPhase = Math.sin(prog * Math.PI * 2 * cycles);
    bodyBob = -Math.abs(walkPhase) * 6;
  }

  let jumpY = 0;
  let jumpPitch = 0;
  if (isJumping) {
    const prog = clamp(motion.progress || 0, 0, 1);
    const maxH = motion.kind === 'fireJump' ? ANIM.FIRE_JUMP_HEIGHT * 0.65 : 105;
    jumpY = -Math.sin(prog * Math.PI) * maxH;
    jumpPitch = Math.cos(prog * Math.PI) * 0.08;
  }

  let tilt = isLimp ? 0.07 : 0;
  let pushX = 0;
  if (isHit) {
    const k = Math.sin(clamp(motion.progress || 0, 0, 1) * Math.PI);
    tilt -= k * 0.14;
    pushX = -k * 16;
  } else if (isAttack) {
    const k = Math.sin(clamp(motion.progress || 0, 0, 1) * Math.PI);
    tilt -= k * 0.06;
    pushX = -k * 8;
  } else if (isCharging) {
    tilt += 0.14;
  } else if (isShutdown) {
    tilt += 0.11;
  }

  const torsoImg = slots.torso ? getItemImg(slots.torso) : null;
  const legImg = slots.legs ? getItemImg(slots.legs) : null;
  const legH = Assets.isImageReady(legImg) ? legImg.height : 74;
  const torsoH = Assets.isImageReady(torsoImg) ? torsoImg.height : 84;
  const hipOffset = slots.legs ? Math.max(44, legH * 0.72 + torsoH * 0.28) : torsoH * 0.55;

  // Тень на земле (mcMechShadow из sorted/backgrounds)
  const shadowImg = Assets.getCachedAssetImage('backgrounds', MECH_SHADOW) || null;
  if (!shadowImg) { Assets.loadBackground(MECH_SHADOW); }
  const shadowScale = clamp(1 - Math.abs(jumpY) / 360, 0.45, 1) * scale;
  ctx.save();
  ctx.translate(x, groundY + 4);
  ctx.scale(shadowScale, shadowScale * 0.45);
  if (Assets.isImageReady(shadowImg)) {
    ctx.globalAlpha = 0.65;
    ctx.drawImage(shadowImg, -shadowImg.width * 0.5, -shadowImg.height * 0.5);
  } else {
    ctx.fillStyle = 'rgba(0, 0, 0, 0.45)';
    ctx.beginPath();
    ctx.ellipse(0, 0, 56, 20, 0, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();

  ctx.save();
  ctx.translate(x + pushX * facing, groundY + jumpY);
  ctx.scale(facing * scale, scale);

  const torsoCenterY = -hipOffset + breathY + bodyBob;
  const legBaseY = -hipOffset + 22 + bodyBob * 0.35;

  for (const layer of MECH_LAYERS) {
    if (layer === 'shadow') { continue; }
    if (layer === 'chargeEngine') {
      if (!isCharging || !slots.charge) { continue; }
      const pt = getAttachPoint(slots.torso, 'chargeEngine');
      drawPart(ctx, slots.charge, pt.x, torsoCenterY + pt.y, tilt);
      continue;
    }

    if (layer === 'drone') {
      if (!slots.drone || opts.hideDrone) { continue; }
      const hoverY = Math.sin(t * 3.4) * 6;
      const dx = RENDER_CONSTANTS.DRONE_OFFSET.x;
      const dy = torsoCenterY + RENDER_CONSTANTS.DRONE_OFFSET.y + hoverY;
      const droneAlpha = motion.droneActive ? 1 : 0.72;
      ctx.save();
      ctx.globalAlpha = droneAlpha;
      drawPart(ctx, slots.drone, dx, dy, Math.sin(t * 2) * 0.04);
      ctx.restore();
      continue;
    }

    if (layer === 'leg1' || layer === 'leg2') {
      if (!slots.legs) { continue; }
      const pt = getAttachPoint(slots.torso, layer);
      const isBack = layer === 'leg2';
      const swing = isWalking ? (isBack ? -walkPhase : walkPhase) * 0.32 : (isJumping ? (isBack ? -0.22 : 0.25) : 0);
      const lift = isWalking ? Math.max(0, isBack ? -walkPhase : walkPhase) * -10 : 0;
      ctx.save();
      if (isBack) { ctx.filter = 'brightness(0.76)'; }
      drawPart(ctx, slots.legs, pt.x, legBaseY + lift, swing + jumpPitch * 0.5);
      ctx.restore();
      continue;
    }

    if (layer === 'torso') {
      if (slots.torso) {
        drawPart(ctx, slots.torso, 0, torsoCenterY, tilt);
      }
      continue;
    }

    const slotKey = SLOT_ORDER_MAP[layer];
    const item = slots[slotKey];
    if (!item) { continue; }
    const pt = getAttachPoint(slots.torso, layer);
    const isBackSide = layer === 'side2' || layer === 'side4' || layer === 'top2';
    ctx.save();
    if (isBackSide) { ctx.filter = 'brightness(0.8)'; }
    drawPart(ctx, item, pt.x, torsoCenterY + pt.y, tilt);
    ctx.restore();
  }

  // Наложение перегрева mcOverheat_800 (sorted/effects) при высоком нагреве
  if (!isDead && heatRatio >= ANIM.OVERHEAT_EFFECT_RATIO) {
    const ohEff = Assets.getCachedEffect(BATTLE_UI.overheat) || null;
    if (!ohEff) { Assets.loadEffect(BATTLE_UI.overheat); }
    else if (ohEff.images && ohEff.images.length) {
      const idx = Math.floor(t * 10) % ohEff.images.length;
      drawSpriteCentered(ctx, ohEff.images[idx], 0, torsoCenterY - 8, 0, 1, 0.72);
    }
  }

  ctx.restore();
}

export function drawMechPreview(canvas, mech, opts = {}) {
  if (!canvas) { return; }
  const ctx = canvas.getContext('2d');
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  if (!mech) { return; }

  const facing = opts.facing === -1 ? -1 : 1;
  const t = opts.t || 0;
  const scale = Math.min(w / 320, h / 290);
  drawMech(ctx, mech, {
    x: w * 0.5,
    y: h * 0.84,
    facing,
    scale,
    t,
  });
}

// ---------- Renderer ----------
export function createRenderer(canvas, options = {}) {
  const ctx = canvas.getContext('2d');
  let arenaId = options.arenaId || 1;
  let state = null;
  let hoverCell = null;

  // BMActionRange state
  let actionRange = {
    cells: [],
    color: 'red', // 'red' | 'green'
    mode: null,   // 'move' | 'teleport' | 'attack' | null
    alpha: 0,
    targetAlpha: 0,
  };

  // Камера (BMScreenBattle.battleViewHandler)
  const cam = {
    x: WORLD_W * 0.5,
    y: GROUND_Y,
    scale: 1,
    targetScale: 1,
    zoomMode: 'auto', // 'auto' | 'in' | 'out'
    manualFocusSide: null,
  };

  const motions = {
    player: { kind: 'idle', progress: 0, shutdown: false, droneActive: false },
    enemy: { kind: 'idle', progress: 0, shutdown: false, droneActive: false },
  };
  const facings = { player: 1, enemy: -1 };

  const effects = [];
  const projectiles = [];
  const floatTexts = [];
  const smokeParticles = [];

  let rafId = 0;
  let lastTs = 0;
  let timeSec = 0;
  let ambientAcc = 0;
  let bgName = `Grp_background_${arenaId}`;
  let floorName = `Grp_floor_${arenaId}`;

  function syncArenaAssets(id) {
    arenaId = clamp(Number(id) || 1, 1, 9);
    bgName = `Grp_background_${arenaId}`;
    floorName = `Grp_floor_${arenaId}`;
    Assets.loadBackground(bgName);
    Assets.loadBackground(floorName);
    Assets.loadBackground(MECH_SHADOW);
    Assets.loadUi(BATTLE_UI.rangeLine, 1);
    Assets.loadUi(BATTLE_UI.rangeLine, 2);
    Assets.loadUi(BATTLE_UI.rangeBorder, 1);
    Assets.loadUi(BATTLE_UI.rangeBorder, 2);
    Assets.loadUi(BATTLE_UI.moveArrow, 1);
    Assets.loadUi(BATTLE_UI.moveArrow, 2);
    Assets.loadUi(BATTLE_UI.teleportArrow, 1);
  }
  syncArenaAssets(arenaId);

  const getCellX = (cell) => clamp(cell, 0, ARENA.SIZE - 1) * CELL_PX + CELL_PX * 0.5;

  function ensureCanvasSize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const targetW = Math.round(STAGE_W * dpr);
    const targetH = Math.round(STAGE_H * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }
    return dpr;
  }

  function updateCamera(dt) {
    const fpsSteps = dt * ANIM.FPS;
    const pCell = state && state.player ? state.player.cell : 3;
    const eCell = state && state.enemy ? state.enemy.cell : 6;
    const pX = getCellX(pCell);
    const eX = getCellX(eCell);
    const minX = Math.min(pX, eX);
    const maxX = Math.max(pX, eX);

    let desiredScale = 1;
    let desiredX = (pX + eX) * 0.5;

    if (cam.zoomMode === 'out') {
      desiredScale = ARENA.VIEW_SCALE_MINIMUM;
    } else if (cam.zoomMode === 'in') {
      desiredScale = 1;
      const activeSide = (state && state.turn) || 'player';
      desiredX = activeSide === 'enemy' ? eX : pX;
    } else {
      // Автозум по BMScreenBattle.battleViewHandler
      const pad = 160 * ARENA.DISTANCE_FROM_MECHS_TO_SCREEN_BORDERS_RATIO;
      const span = Math.max(STAGE_W, (maxX - minX) + pad);
      desiredScale = clamp(STAGE_W / span, ARENA.VIEW_SCALE_MINIMUM, 1);
    }

    cam.targetScale = desiredScale;
    const scaleStep = clamp(fpsSteps / ARENA.ZOOM_VIEW_CHANGE_FRAMES, 0.04, 1);
    cam.scale += (cam.targetScale - cam.scale) * scaleStep;

    const halfViewW = (STAGE_W * 0.5) / cam.scale;
    const minCamX = Math.max(0, halfViewW - ARENA.ZOOM_OUT_MAIN_HOLDER_DISTANCE_FROM_BORDER);
    const maxCamX = Math.min(WORLD_W, WORLD_W - halfViewW + ARENA.ZOOM_OUT_MAIN_HOLDER_DISTANCE_FROM_BORDER);
    const clampedTargetX = minCamX < maxCamX ? clamp(desiredX, minCamX, maxCamX) : WORLD_W * 0.5;

    const dx = clampedTargetX - cam.x;
    if (Math.abs(dx) >= ARENA.MOVING_MAIN_HOLDER_MIN_CHANGE_IN_PIXELS) {
      const moveFactor = 1 - Math.pow(1 - ARENA.MOVING_MAIN_HOLDER_PER_FRAME_RATIO, fpsSteps);
      cam.x += dx * clamp(moveFactor, 0.05, 1);
    }
  }

  function screenToCell(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) { return -1; }
    const stageX = ((clientX - rect.left) / rect.width) * STAGE_W;
    const worldX = (stageX - STAGE_W * 0.5) / cam.scale + cam.x;
    const cell = Math.floor(worldX / CELL_PX);
    return cell >= 0 && cell < ARENA.SIZE ? cell : -1;
  }

  function updateAmbientSmoke(dt) {
    if (!state) { return; }
    ambientAcc += dt;
    if (ambientAcc < 0.16) { return; }
    ambientAcc = 0;

    for (const side of ['player', 'enemy']) {
      const m = state[side];
      if (!m || m.hp <= 0) { continue; }
      const hpRatio = m.hpMax > 0 ? m.hp / m.hpMax : 1;
      const heatRatio = m.heatMax > 0 ? m.heat / m.heatMax : 0;
      const mx = getCellX(m.cell);

      if (hpRatio <= ANIM.DAMAGED_EFFECT_HP_RATIO && Math.random() < 0.55) {
        smokeParticles.push({
          x: mx + (Math.random() - 0.5) * 34,
          y: GROUND_Y - 75 - Math.random() * 40,
          vx: (Math.random() - 0.5) * 18,
          vy: -28 - Math.random() * 24,
          r: 6 + Math.random() * 7,
          life: 0,
          maxLife: 0.7,
          color: Math.random() < 0.3 ? '#ffb347' : '#3a404a',
        });
      }
      if (heatRatio >= ANIM.OVERHEAT_EFFECT_RATIO && Math.random() < 0.7) {
        smokeParticles.push({
          x: mx + (Math.random() - 0.5) * 30,
          y: GROUND_Y - 88,
          vx: (Math.random() - 0.5) * 12,
          vy: -42 - Math.random() * 20,
          r: 7 + Math.random() * 8,
          life: 0,
          maxLife: 0.65,
          color: '#ff6e2e',
        });
      }
    }
  }

  function stepParticles(dt) {
    const fpsSteps = dt * ANIM.FPS;

    // BMActionRange alpha
    if (actionRange.alpha < actionRange.targetAlpha) {
      actionRange.alpha = Math.min(actionRange.targetAlpha, actionRange.alpha + ARENA.ACTION_RANGE_ALPHA_PER_FRAME * fpsSteps);
    } else if (actionRange.alpha > actionRange.targetAlpha) {
      actionRange.alpha = Math.max(actionRange.targetAlpha, actionRange.alpha - ARENA.ACTION_RANGE_ALPHA_PER_FRAME * fpsSteps);
    }

    for (let i = smokeParticles.length - 1; i >= 0; i--) {
      const p = smokeParticles[i];
      p.life += dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.r += 10 * dt;
      if (p.life >= p.maxLife) { smokeParticles.splice(i, 1); }
    }

    for (let i = effects.length - 1; i >= 0; i--) {
      const e = effects[i];
      e.age += dt;
      if (e.age >= e.duration) { effects.splice(i, 1); }
    }

    for (let i = projectiles.length - 1; i >= 0; i--) {
      const pr = projectiles[i];
      pr.t += dt / pr.duration;
      if (pr.t >= 1) {
        if (typeof pr.onHit === 'function' && !pr.hitCalled) {
          pr.hitCalled = true;
          pr.onHit();
        }
        projectiles.splice(i, 1);
      }
    }

    // BMFlyingNumber.as physics
    for (let i = floatTexts.length - 1; i >= 0; i--) {
      const f = floatTexts[i];
      if (f.delayFrames > 0) {
        f.delayFrames -= fpsSteps;
        continue;
      }
      if (!f.started) {
        f.started = true;
        f.y = f.startY;
      }
      if (!f.stopped) {
        f.y += f.vy * fpsSteps;
        f.vy *= Math.pow(ANIM.FLYING_NUMBER_Y_REDUCE_RATIO, fpsSteps);
        if (Math.abs(f.vy) < ANIM.FLYING_NUMBER_Y_MIN) { f.stopped = true; }
      } else if (f.holdFrames > 0) {
        f.holdFrames -= fpsSteps;
      } else {
        const shrink = Math.pow(0.7, fpsSteps);
        f.scale *= shrink;
        f.alpha *= shrink;
        if (f.alpha < 0.05) { floatTexts.splice(i, 1); }
      }
    }
  }

  function drawBackground() {
    const bg = Assets.getCachedAssetImage('backgrounds', bgName);
    if (Assets.isImageReady(bg)) {
      const scale = Math.max(STAGE_W / bg.width, STAGE_H / bg.height);
      const dw = bg.width * scale;
      const dh = bg.height * scale;
      const parallax = ((cam.x - WORLD_W * 0.5) / WORLD_W) * 40;
      ctx.drawImage(bg, (STAGE_W - dw) * 0.5 - parallax, (STAGE_H - dh) * 0.5, dw, dh);
    } else {
      const g = ctx.createLinearGradient(0, 0, 0, STAGE_H);
      g.addColorStop(0, '#121a26');
      g.addColorStop(0.7, '#1c2533');
      g.addColorStop(1, '#090c12');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, STAGE_W, STAGE_H);
    }
  }

  function drawFloorWorld() {
    const fl = Assets.getCachedAssetImage('backgrounds', floorName);
    if (Assets.isImageReady(fl)) {
      const tileW = fl.width;
      const drawY = GROUND_Y - 36;
      const drawH = Math.max(fl.height, 190);
      for (let x = -200; x < WORLD_W + 200; x += tileW) {
        ctx.drawImage(fl, x, drawY, tileW + 1, drawH);
      }
    } else {
      const fg = ctx.createLinearGradient(0, GROUND_Y, 0, GROUND_Y + 180);
      fg.addColorStop(0, '#2c3647');
      fg.addColorStop(1, '#121720');
      ctx.fillStyle = fg;
      ctx.fillRect(-200, GROUND_Y, WORLD_W + 400, 180);
    }

    // Деления клеток 0..9 (шаг 200px)
    ctx.save();
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.08)';
    ctx.lineWidth = 2;
    for (let i = 0; i <= ARENA.SIZE; i++) {
      const gx = i * CELL_PX;
      ctx.beginPath();
      ctx.moveTo(gx, GROUND_Y - 6);
      ctx.lineTo(gx, GROUND_Y + 18);
      ctx.stroke();
    }

    // Подсветка клетки при наведении
    if (hoverCell !== null && hoverCell >= 0 && hoverCell < ARENA.SIZE) {
      const hx = hoverCell * CELL_PX;
      ctx.fillStyle = 'rgba(255, 210, 90, 0.14)';
      ctx.fillRect(hx + 6, GROUND_Y - 10, CELL_PX - 12, 24);
      ctx.strokeStyle = 'rgba(255, 210, 90, 0.7)';
      ctx.lineWidth = 2;
      ctx.strokeRect(hx + 6, GROUND_Y - 10, CELL_PX - 12, 24);
    }
    ctx.restore();
  }

  function drawActionRangeWorld() {
    if (actionRange.alpha <= 0.01 || !actionRange.cells.length) { return; }

    const isGreen = actionRange.color === 'green';
    const frameIdx = isGreen ? 2 : 1;
    const lineImg = tryUiImg(BATTLE_UI.rangeLine, frameIdx);
    const borderImg = tryUiImg(BATTLE_UI.rangeBorder, frameIdx);
    const lineColor = isGreen ? 'rgba(72, 235, 118, 0.55)' : 'rgba(255, 78, 66, 0.55)';
    const fillColor = isGreen ? 'rgba(60, 220, 110, 0.16)' : 'rgba(255, 70, 58, 0.16)';

    const baseY = GROUND_Y + ARENA.ACTION_RANGE_Y_OFFSET;
    const lineStep = CELL_PX / ARENA.ACTION_RANGE_LINES_IN_STEP; // 40px
    const cellSet = new Set(actionRange.cells);

    ctx.save();
    ctx.globalAlpha = actionRange.alpha;

    for (const c of actionRange.cells) {
      if (c < 0 || c >= ARENA.SIZE) { continue; }
      const x0 = c * CELL_PX;

      // Полоса по полу
      ctx.fillStyle = fillColor;
      ctx.fillRect(x0 + 2, baseY - 6, CELL_PX - 4, 22);

      // 5 вертикальных линий на клетку (BMActionRange.LINES_IN_STEP)
      for (let i = 0; i < ARENA.ACTION_RANGE_LINES_IN_STEP; i++) {
        const lx = x0 + i * lineStep + lineStep * 0.5;
        if (Assets.isImageReady(lineImg)) {
          ctx.drawImage(lineImg, lx - lineImg.width * 0.5, baseY - lineImg.height);
        } else {
          const g = ctx.createLinearGradient(0, baseY - 95, 0, baseY);
          g.addColorStop(0, 'rgba(0,0,0,0)');
          g.addColorStop(1, lineColor);
          ctx.fillStyle = g;
          ctx.fillRect(lx - 2, baseY - 95, 4, 95);
        }
      }

      // Границы диапазона на краях
      if (!cellSet.has(c - 1)) {
        if (Assets.isImageReady(borderImg)) {
          ctx.drawImage(borderImg, x0 - borderImg.width * 0.5, baseY - borderImg.height);
        } else {
          ctx.fillStyle = lineColor;
          ctx.fillRect(x0, baseY - 115, 4, 115);
        }
      }
      if (!cellSet.has(c + 1)) {
        if (Assets.isImageReady(borderImg)) {
          ctx.drawImage(borderImg, x0 + CELL_PX - borderImg.width * 0.5, baseY - borderImg.height);
        } else {
          ctx.fillStyle = lineColor;
          ctx.fillRect(x0 + CELL_PX - 4, baseY - 115, 4, 115);
        }
      }

      // Стрелка выбора клетки для прыжка / телепорта
      if (isGreen && (actionRange.mode === 'move' || actionRange.mode === 'teleport')) {
        const arrowName = actionRange.mode === 'teleport' ? BATTLE_UI.teleportArrow : BATTLE_UI.moveArrow;
        const arrowImg = tryUiImg(arrowName, 1);
        const bob = Math.sin(timeSec * 6) * 5;
        const ax = x0 + CELL_PX * 0.5;
        const ay = baseY - 62 + bob;
        if (Assets.isImageReady(arrowImg)) {
          drawSpriteCentered(ctx, arrowImg, ax, ay, 0, 0.9, hoverCell === c ? 1 : 0.72);
        } else {
          ctx.fillStyle = hoverCell === c ? '#8bffa8' : 'rgba(110, 245, 145, 0.7)';
          ctx.beginPath();
          ctx.moveTo(ax, ay + 16);
          ctx.lineTo(ax - 12, ay - 6);
          ctx.lineTo(ax + 12, ay - 6);
          ctx.closePath();
          ctx.fill();
        }
      }
    }

    ctx.restore();
  }

  function drawTurnMarkerWorld(mechState, isPlayer) {
    if (!mechState || mechState.hp <= 0) { return; }
    const mx = getCellX(mechState.cell);
    const pulse = 0.85 + Math.sin(timeSec * 5) * 0.15;
    const markerName = isPlayer ? BATTLE_UI.turnMarker1 : BATTLE_UI.turnMarker2;
    const markerImg = tryUiImg(markerName, 1);

    ctx.save();
    ctx.translate(mx, GROUND_Y + 6);
    if (Assets.isImageReady(markerImg)) {
      ctx.globalAlpha = 0.85 * pulse;
      ctx.drawImage(markerImg, -markerImg.width * 0.5, -markerImg.height * 0.5);
    } else {
      ctx.strokeStyle = isPlayer ? 'rgba(92, 235, 132, 0.75)' : 'rgba(255, 102, 86, 0.75)';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.ellipse(0, 0, 64 * pulse, 18 * pulse, 0, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawParticlesWorld() {
    // Дым/искры повреждений и перегрева
    for (const p of smokeParticles) {
      const a = 1 - p.life / p.maxLife;
      ctx.save();
      ctx.globalAlpha = a * 0.65;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Снаряды и лучи
    for (const pr of projectiles) {
      const p = clamp(pr.t, 0, 1);
      if (pr.beam) {
        ctx.save();
        ctx.globalAlpha = 1 - p * 0.65;
        ctx.strokeStyle = pr.color || '#5cf0ff';
        ctx.lineWidth = Math.max(2, (1 - p) * 12);
        ctx.beginPath();
        ctx.moveTo(pr.fromX, pr.fromY);
        ctx.lineTo(pr.toX, pr.toY);
        ctx.stroke();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = Math.max(1, (1 - p) * 4);
        ctx.stroke();
        ctx.restore();
      } else {
        const px = pr.fromX + (pr.toX - pr.fromX) * p;
        const arcY = pr.arc ? -Math.sin(p * Math.PI) * pr.arc : 0;
        const py = pr.fromY + (pr.toY - pr.fromY) * p + arcY;
        ctx.save();
        ctx.fillStyle = pr.color || '#ffbe42';
        ctx.shadowColor = pr.color || '#ffbe42';
        ctx.shadowBlur = 10;
        ctx.beginPath();
        ctx.arc(px, py, pr.radius || 7, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }

    // Покадровые эффекты из sorted/effects/
    for (const e of effects) {
      const eff = Assets.getCachedEffect(e.name);
      if (!eff || !eff.images || !eff.images.length) { continue; }
      const idx = Math.min(eff.images.length - 1, Math.floor((e.age / e.duration) * eff.images.length));
      const img = eff.images[idx];
      if (!Assets.isImageReady(img)) { continue; }
      ctx.save();
      ctx.translate(e.x, e.y);
      ctx.scale((e.flipX ? -1 : 1) * (e.scale || 1), e.scale || 1);
      ctx.drawImage(img, -img.width * 0.5, -img.height * 0.5);
      ctx.restore();
    }

    // Летающие цифры урона (BMFlyingNumber)
    for (const f of floatTexts) {
      if (f.delayFrames > 0) { continue; }
      ctx.save();
      ctx.globalAlpha = clamp(f.alpha, 0, 1);
      ctx.translate(f.x, f.y);
      ctx.scale(f.scale, f.scale);
      ctx.font = '900 28px "Segoe UI", Arial, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.lineWidth = 6;
      ctx.strokeStyle = '#090b10';
      ctx.strokeText(f.text, 0, 0);
      ctx.fillStyle = f.color || '#ffe259';
      ctx.fillText(f.text, 0, 0);
      ctx.restore();
    }
  }

  function renderOnce() {
    const dpr = ensureCanvasSize();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, STAGE_W, STAGE_H);

    drawBackground();

    ctx.save();
    ctx.translate(STAGE_W * 0.5, GROUND_Y);
    ctx.scale(cam.scale, cam.scale);
    ctx.translate(-cam.x, -GROUND_Y);

    drawFloorWorld();
    drawActionRangeWorld();

    if (state) {
      const activeSide = state.turn || 'player';
      if (state[activeSide]) {
        drawTurnMarkerWorld(state[activeSide], activeSide === 'player');
      }

      if (state.player) {
        drawMech(ctx, state.player.mech, {
          x: getCellX(state.player.cell),
          y: GROUND_Y,
          facing: facings.player,
          scale: ARENA.MECH_SIZE_RATIO,
          t: timeSec,
          motion: motions.player,
          hpRatio: state.player.hpMax > 0 ? state.player.hp / state.player.hpMax : 1,
          heatRatio: state.player.heatMax > 0 ? state.player.heat / state.player.heatMax : 0,
        });
      }

      if (state.enemy) {
        drawMech(ctx, state.enemy.mech, {
          x: getCellX(state.enemy.cell),
          y: GROUND_Y,
          facing: facings.enemy,
          scale: ARENA.MECH_SIZE_RATIO,
          t: timeSec,
          motion: motions.enemy,
          hpRatio: state.enemy.hpMax > 0 ? state.enemy.hp / state.enemy.hpMax : 1,
          heatRatio: state.enemy.heatMax > 0 ? state.enemy.heat / state.enemy.heatMax : 0,
        });
      }
    }

    drawParticlesWorld();
    ctx.restore();
  }

  function loop(ts) {
    if (!rafId) { return; }
    const dt = lastTs ? Math.min(0.05, (ts - lastTs) / 1000) : 1 / 30;
    lastTs = ts;
    timeSec += dt;

    updateCamera(dt);
    updateAmbientSmoke(dt);
    stepParticles(dt);
    renderOnce();
    rafId = requestAnimationFrame(loop);
  }

  return {
    setArena(id) { syncArenaAssets(id); },

    setState(next) {
      state = next;
      if (next && next.player && next.enemy) {
        const autoDir = next.player.cell <= next.enemy.cell ? 1 : -1;
        facings.player = autoDir;
        facings.enemy = -autoDir;
        motions.player.shutdown = !!next.player.shutdown;
        motions.enemy.shutdown = !!next.enemy.shutdown;
        motions.player.droneActive = !!next.player.droneActive;
        motions.enemy.droneActive = !!next.enemy.droneActive;
      }
    },

    setHoverCell(cell) {
      hoverCell = typeof cell === 'number' && cell >= 0 && cell < ARENA.SIZE ? cell : null;
    },

    setHighlight(cells, color = 'red', mode = null) {
      const arr = Array.isArray(cells) ? cells : [];
      actionRange.cells = arr;
      actionRange.color = color === 'green' || color === '#3fbf6f' ? 'green' : 'red';
      actionRange.mode = mode;
      actionRange.targetAlpha = arr.length ? 1 : 0;
    },

    clearHighlight() {
      actionRange.cells = [];
      actionRange.mode = null;
      actionRange.targetAlpha = 0;
    },

    setZoom(mode) {
      if (mode === 'in' || mode === 'out' || mode === 'auto') {
        cam.zoomMode = mode;
      }
    },

    zoomIn() {
      cam.zoomMode = cam.zoomMode === 'out' ? 'auto' : 'in';
      return cam.zoomMode;
    },

    zoomOut() {
      cam.zoomMode = cam.zoomMode === 'in' ? 'auto' : 'out';
      return cam.zoomMode;
    },

    getZoomMode() { return cam.zoomMode; },

    screenToCell,
    getCellX,
    getGroundY: () => GROUND_Y,

    setMechMotion(side, motion) {
      const m = motions[side];
      if (!m) { return; }
      Object.assign(m, motion || { kind: 'idle', progress: 0 });
    },

    setMechFacing(side, facing) {
      if (side === 'player' || side === 'enemy') {
        facings[side] = facing === -1 ? -1 : 1;
      }
    },

    spawnEffect(name, worldX, worldY, opts = {}) {
      if (!name) { return; }
      const entry = Assets.getUiCatalogEntry(name);
      const frames = (entry && entry.frames) || opts.frames || 10;
      const fps = opts.fps || ANIM.FPS;
      Assets.loadEffect(name);
      effects.push({
        name,
        x: worldX,
        y: worldY,
        scale: opts.scale || 1,
        flipX: !!opts.flipX,
        age: 0,
        duration: Math.max(0.25, frames / fps),
      });
    },

    spawnProjectile(opts = {}) {
      const fromX = opts.fromX !== undefined ? opts.fromX : getCellX(opts.fromCell || 0);
      const toX = opts.toX !== undefined ? opts.toX : getCellX(opts.toCell || 0);
      const fromY = opts.fromY !== undefined ? opts.fromY : GROUND_Y - 90;
      const toY = opts.toY !== undefined ? opts.toY : GROUND_Y - 82;
      projectiles.push({
        fromX,
        fromY,
        toX,
        toY,
        color: opts.color || '#ffb84d',
        radius: opts.radius || 7,
        arc: opts.arc || 0,
        beam: !!opts.beam,
        duration: Math.max(0.12, opts.duration || 0.28),
        t: 0,
        onHit: opts.onHit || null,
        hitCalled: false,
      });
    },

    spawnFloatText(cellOrX, text, color = '#ffe259', delayIndex = 0) {
      const x = typeof cellOrX === 'number' && cellOrX < ARENA.SIZE ? getCellX(cellOrX) : Number(cellOrX) || 0;
      const startY = GROUND_Y - 115 + ANIM.FLYING_NUMBER_Y_ADDON;
      floatTexts.push({
        x,
        y: startY,
        startY,
        text: String(text),
        color,
        vy: ANIM.FLYING_NUMBER_INIT_Y_SPEED,
        delayFrames: Math.max(0, delayIndex) * ANIM.FLYING_NUMBER_DELAY_FRAMES,
        holdFrames: ANIM.FLYING_NUMBER_HOLD_FRAMES,
        started: delayIndex === 0,
        stopped: false,
        scale: 1,
        alpha: 1,
      });
    },

    renderOnce,

    start() {
      if (rafId) { return; }
      lastTs = 0;
      rafId = requestAnimationFrame(loop);
    },

    stop() {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
    },

    destroy() {
      this.stop();
      effects.length = 0;
      projectiles.length = 0;
      floatTexts.length = 0;
      smokeParticles.length = 0;
    },
  };
}
