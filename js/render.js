// ============ Super Mechs Web — js/render.js (Stage 1: Battle 800x480 + Exact Joints) ============
import { ARENA, ANIM, MECH_LAYERS, MECH_SHADOW, BATTLE_UI, urlItemImage } from './config.js';
import * as Assets from './assets.js';
import * as Items from './items.js';

const STAGE_W = ARENA.STAGE_WIDTH, STAGE_H = ARENA.STAGE_HEIGHT, CELL_PX = ARENA.CELL_PX;
const WORLD_W = ARENA.SIZE * CELL_PX, GROUND_Y = 372;

export const RENDER_CONSTANTS = Object.freeze({
  STAGE_W, STAGE_H, CELL_PX, WORLD_W, GROUND_Y,
  MECH_SCALE: ARENA.MECH_SIZE_RATIO, DRONE_OFFSET: { x: -80, y: -90 },
});

const SLOT_ORDER_MAP = Object.freeze({
  shadow: 'shadow', chargeEngine: 'charge', side2: 'side2', side4: 'side4', top2: 'top2',
  harpoon: 'hook', leg2: 'legs', drone: 'drone', torso: 'torso', top1: 'top1', leg1: 'legs', side1: 'side1', side3: 'side3',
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
  if (!name || !Assets.getUiCatalogEntry(name)) { return null; }
  const cached = Assets.getCachedAssetImage('ui', name, frame);
  if (cached) { return cached; }
  Assets.loadUi(name, frame);
  return null;
}

function normalizeSlots(mech) {
  if (!mech) { return null; }
  if (mech.items && (mech.top || mech.side)) {
    return {
      torso: mech.items.torso || null, legs: mech.items.legs || null, drone: mech.items.drone || null,
      charge: mech.items.charge || null, hook: mech.items.hook || null,
      top1: (mech.top && mech.top[0]) || null, top2: (mech.top && mech.top[1]) || null,
      side1: (mech.side && mech.side[0]) || null, side2: (mech.side && mech.side[1]) || null,
      side3: (mech.side && mech.side[2]) || null, side4: (mech.side && mech.side[3]) || null,
    };
  }
  const src = mech.slots || mech, out = {};
  for (const k of ['torso', 'legs', 'drone', 'charge', 'hook', 'top1', 'top2', 'side1', 'side2', 'side3', 'side4']) {
    const val = src[k];
    out[k] = !val ? null : (val.item ? val.item : Items.getItemById(val.id || val));
  }
  return out;
}

function getTorsoSocket(torsoItem, slotKey, tw, th) {
  const att = torsoItem && torsoItem.attachment;
  if (att && att[slotKey] && typeof att[slotKey].x === 'number') { return att[slotKey]; }
  const r = {
    leg1: [0.32, 0.85], leg2: [0.68, 0.85], side1: [0.32, 0.66], side2: [0.68, 0.66],
    side3: [0.30, 0.42], side4: [0.68, 0.42], top1: [0.30, 0.20], top2: [0.62, 0.20],
    harpoon: [0.68, 0.72], chargeEngine: [0.18, 0.56],
  }[slotKey] || [0.5, 0.5];
  return { x: tw * r[0], y: th * r[1] };
}

function getPartPivot(item, img, kind) {
  const att = item && item.attachment;
  if (att && typeof att.x === 'number' && typeof att.y === 'number') { return { x: att.x, y: att.y }; }
  const w = Assets.isImageReady(img) ? img.width : 100, h = Assets.isImageReady(img) ? img.height : 100;
  return kind === 'legs' ? { x: w * 0.4, y: Math.min(20, h * 0.1) } : { x: w * 0.25, y: h * 0.5 };
}

function drawSpriteCentered(ctx, img, x, y, rot = 0, scale = 1, alpha = 1) {
  if (!Assets.isImageReady(img)) { return; }
  ctx.save(); ctx.globalAlpha *= alpha; ctx.translate(x, y);
  if (rot) { ctx.rotate(rot); }
  if (scale !== 1) { ctx.scale(scale, scale); }
  ctx.drawImage(img, -img.width * 0.5, -img.height * 0.5); ctx.restore();
}

function drawAttachedPart(ctx, item, sx, sy, rot = 0, kind = 'weapon', bright = 1) {
  if (!item) { return; }
  const img = getItemImg(item);
  if (!Assets.isImageReady(img)) { return; }
  const piv = getPartPivot(item, img, kind);
  ctx.save();
  if (bright !== 1) { ctx.filter = `brightness(${bright})`; }
  ctx.translate(sx, sy);
  if (rot) { ctx.rotate(rot); }
  ctx.drawImage(img, -piv.x, -piv.y);
  ctx.restore();
}

function drawMech(ctx, mechData, opts = {}) {
  const slots = normalizeSlots(mechData);
  if (!slots) { return; }

  const x = opts.x || 0, groundY = opts.y || 0;
  const facing = opts.facing === -1 ? -1 : 1, scale = opts.scale !== undefined ? opts.scale : 1;
  const t = opts.t || 0, motion = opts.motion || {};
  const hpRatio = opts.hpRatio !== undefined ? opts.hpRatio : 1, heatRatio = opts.heatRatio !== undefined ? opts.heatRatio : 0;

  const isLimp = hpRatio > 0 && hpRatio <= ANIM.LIMP_HP_RATIO;
  const isWalk = motion.kind === 'walk', isJump = motion.kind === 'jump' || motion.kind === 'fireJump';
  const isCharge = motion.kind === 'charge', isHit = motion.kind === 'hit', isAtk = motion.kind === 'attack';
  const isShut = !!motion.shutdown, isDead = hpRatio <= 0;

  const breathY = (isShut || isDead) ? 0 : Math.sin((t / (ANIM.BREATHING_FRAMES / ANIM.FPS)) * Math.PI * 2) * (ANIM.BREATHING_AMPLITUDE * 0.45);
  let walkPhase = 0, bodyBob = 0;
  if (isWalk) {
    walkPhase = Math.sin(clamp(motion.progress || 0, 0, 1) * Math.PI * 2 * (isLimp ? 1 : 2));
    bodyBob = -Math.abs(walkPhase) * 8;
  }

  let jumpY = 0, jumpPitch = 0;
  if (isJump) {
    const p = clamp(motion.progress || 0, 0, 1);
    jumpY = -Math.sin(p * Math.PI) * (motion.kind === 'fireJump' ? ANIM.FIRE_JUMP_HEIGHT * 0.65 : 110);
    jumpPitch = Math.cos(p * Math.PI) * 0.08;
  }

  let tilt = isLimp ? 0.07 : 0, pushX = 0;
  if (isHit) { const k = Math.sin(clamp(motion.progress || 0, 0, 1) * Math.PI); tilt -= k * 0.14; pushX = -k * 18; }
  else if (isAtk) { const k = Math.sin(clamp(motion.progress || 0, 0, 1) * Math.PI); tilt -= k * 0.06; pushX = -k * 8; }
  else if (isCharge) { tilt += 0.14; }
  else if (isShut) { tilt += 0.11; }

  const torsoItem = slots.torso ? (slots.torso.item || slots.torso) : null;
  const legItem = slots.legs ? (slots.legs.item || slots.legs) : null;
  const torsoImg = torsoItem ? getItemImg(torsoItem) : null;
  const legImg = legItem ? getItemImg(legItem) : null;
  const tw = Assets.isImageReady(torsoImg) ? torsoImg.width : 110;
  const th = Assets.isImageReady(torsoImg) ? torsoImg.height : 110;
  const lh = Assets.isImageReady(legImg) ? legImg.height : 84;
  const legPiv = getPartPivot(legItem, legImg, 'legs');
  const legReach = legItem ? Math.max(40, lh - legPiv.y) : 14;
  const leg1Sock = getTorsoSocket(torsoItem, 'leg1', tw, th);

  const torsoLeft = -tw * 0.5;
  const torsoTop = -(legReach + leg1Sock.y) + breathY + bodyBob;
  const torsoCenterX = torsoLeft + tw * 0.5;
  const torsoCenterY = torsoTop + th * 0.5;

  // Тень на земле (mcMechShadow)
  const shadowImg = Assets.getCachedAssetImage('backgrounds', MECH_SHADOW) || null;
  if (!shadowImg) { Assets.loadBackground(MECH_SHADOW); }
  const sScale = clamp(1 - Math.abs(jumpY) / 360, 0.45, 1) * scale;
  ctx.save(); ctx.translate(x, groundY + 4); ctx.scale(sScale, sScale * 0.45);
  if (Assets.isImageReady(shadowImg)) { ctx.globalAlpha = 0.65; ctx.drawImage(shadowImg, -shadowImg.width * 0.5, -shadowImg.height * 0.5); }
  else { ctx.fillStyle = 'rgba(0,0,0,0.45)'; ctx.beginPath(); ctx.ellipse(0, 0, 56, 20, 0, 0, Math.PI * 2); ctx.fill(); }
  ctx.restore();

  ctx.save();
  ctx.translate(x + pushX * facing, groundY + jumpY);
  ctx.scale(facing * scale, scale);

  for (const layer of MECH_LAYERS) {
    if (layer === 'shadow') { continue; }
    if (layer === 'chargeEngine') {
      if (!isCharge || !slots.charge) { continue; }
      const s = getTorsoSocket(torsoItem, 'chargeEngine', tw, th);
      drawAttachedPart(ctx, slots.charge.item || slots.charge, torsoLeft + s.x, torsoTop + s.y, tilt, 'weapon');
      continue;
    }
    if (layer === 'drone') {
      if (!slots.drone || opts.hideDrone) { continue; }
      const dx = torsoCenterX + RENDER_CONSTANTS.DRONE_OFFSET.x;
      const dy = torsoCenterY + RENDER_CONSTANTS.DRONE_OFFSET.y + Math.sin(t * 3.4) * 6;
      ctx.save(); ctx.globalAlpha = motion.droneActive ? 1 : 0.75;
      drawAttachedPart(ctx, slots.drone.item || slots.drone, dx, dy, Math.sin(t * 2) * 0.04, 'drone');
      ctx.restore();
      continue;
    }
    if (layer === 'leg1' || layer === 'leg2') {
      if (!legItem) { continue; }
      const s = getTorsoSocket(torsoItem, layer, tw, th), isBack = layer === 'leg2';
      const swing = isWalk ? (isBack ? -walkPhase : walkPhase) * 0.32 : (isJump ? (isBack ? -0.22 : 0.25) : 0);
      const lift = isWalk ? Math.max(0, isBack ? -walkPhase : walkPhase) * -10 : 0;
      drawAttachedPart(ctx, legItem, torsoLeft + s.x, torsoTop + s.y + lift, swing + jumpPitch * 0.5, 'legs', isBack ? 0.78 : 1);
      continue;
    }
    if (layer === 'torso') {
      if (Assets.isImageReady(torsoImg)) {
        ctx.save(); ctx.translate(torsoCenterX, torsoCenterY);
        if (tilt) { ctx.rotate(tilt); }
        ctx.drawImage(torsoImg, -tw * 0.5, -th * 0.5); ctx.restore();
      }
      continue;
    }
    const slotKey = SLOT_ORDER_MAP[layer], entry = slots[slotKey];
    if (!entry) { continue; }
    const item = entry.item || entry, s = getTorsoSocket(torsoItem, layer, tw, th);
    const bright = (layer === 'side2' || layer === 'side4' || layer === 'top2') ? 0.8 : 1;
    drawAttachedPart(ctx, item, torsoLeft + s.x, torsoTop + s.y, tilt, 'weapon', bright);
  }

  if (!isDead && heatRatio >= ANIM.OVERHEAT_EFFECT_RATIO) {
    const oh = Assets.getCachedEffect(BATTLE_UI.overheat) || null;
    if (!oh) { Assets.loadEffect(BATTLE_UI.overheat); }
    else if (oh.images && oh.images.length) { drawSpriteCentered(ctx, oh.images[Math.floor(t * 10) % oh.images.length], torsoCenterX, torsoCenterY - 8, 0, 1, 0.72); }
  }
  ctx.restore();
}

export function drawMechPreview(canvas, mech, opts = {}) {
  if (!canvas) { return; }
  const ctx = canvas.getContext('2d'), w = canvas.width, h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  if (!mech) { return; }
  drawMech(ctx, mech, { x: w * 0.5, y: h * 0.88, facing: opts.facing === -1 ? -1 : 1, scale: Math.min(w / 360, h / 330, 1), t: opts.t || 0 });
}

export function createRenderer(canvas, options = {}) {
  const ctx = canvas.getContext('2d');
  let arenaId = options.arenaId || 1, state = null, hoverCell = null;
  let actionRange = { cells: [], color: 'red', mode: null, alpha: 0, targetAlpha: 0 };
  const cam = { x: WORLD_W * 0.5, y: GROUND_Y, scale: 1, targetScale: 1, zoomMode: 'auto' };
  const motions = { player: { kind: 'idle', progress: 0, shutdown: false, droneActive: false }, enemy: { kind: 'idle', progress: 0, shutdown: false, droneActive: false } };
  const facings = { player: 1, enemy: -1 };
  const effects = [], projectiles = [], floatTexts = [], smokeParticles = [];
  let rafId = 0, lastTs = 0, timeSec = 0, ambientAcc = 0, bgName = '', floorName = '';

  function syncArenaAssets(id) {
    arenaId = clamp(Number(id) || 1, 1, 9); bgName = `Grp_background_${arenaId}`; floorName = `Grp_floor_${arenaId}`;
    Assets.loadBackground(bgName); Assets.loadBackground(floorName); Assets.loadBackground(MECH_SHADOW);
    [BATTLE_UI.rangeLine, BATTLE_UI.rangeBorder, BATTLE_UI.moveArrow].forEach((n) => { Assets.loadUi(n, 1); Assets.loadUi(n, 2); });
    Assets.loadUi(BATTLE_UI.teleportArrow, 1);
  }
  syncArenaAssets(arenaId);

  const getCellX = (cell) => clamp(cell, 0, ARENA.SIZE - 1) * CELL_PX + CELL_PX * 0.5;

  function ensureCanvasSize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), tw = Math.round(STAGE_W * dpr), th = Math.round(STAGE_H * dpr);
    if (canvas.width !== tw || canvas.height !== th) { canvas.width = tw; canvas.height = th; }
    return dpr;
  }

  function updateCamera(dt) {
    const fps = dt * ANIM.FPS, pX = getCellX(state && state.player ? state.player.cell : 3), eX = getCellX(state && state.enemy ? state.enemy.cell : 6);
    let desiredScale = 1, desiredX = (pX + eX) * 0.5;
    if (cam.zoomMode === 'out') { desiredScale = ARENA.VIEW_SCALE_MINIMUM; }
    else if (cam.zoomMode === 'in') { desiredScale = 1; desiredX = (state && state.turn === 'enemy') ? eX : pX; }
    else {
      const span = Math.max(STAGE_W, (Math.max(pX, eX) - Math.min(pX, eX)) + 160 * ARENA.DISTANCE_FROM_MECHS_TO_SCREEN_BORDERS_RATIO);
      desiredScale = clamp(STAGE_W / span, ARENA.VIEW_SCALE_MINIMUM, 1);
    }
    cam.targetScale = desiredScale;
    cam.scale += (cam.targetScale - cam.scale) * clamp(fps / ARENA.ZOOM_VIEW_CHANGE_FRAMES, 0.04, 1);
    const halfW = (STAGE_W * 0.5) / cam.scale;
    const minX = Math.max(0, halfW - ARENA.ZOOM_OUT_MAIN_HOLDER_DISTANCE_FROM_BORDER), maxX = Math.min(WORLD_W, WORLD_W - halfW + ARENA.ZOOM_OUT_MAIN_HOLDER_DISTANCE_FROM_BORDER);
    const targetX = minX < maxX ? clamp(desiredX, minX, maxX) : WORLD_W * 0.5, dx = targetX - cam.x;
    if (Math.abs(dx) >= ARENA.MOVING_MAIN_HOLDER_MIN_CHANGE_IN_PIXELS) { cam.x += dx * clamp(1 - Math.pow(1 - ARENA.MOVING_MAIN_HOLDER_PER_FRAME_RATIO, fps), 0.05, 1); }
  }

  function screenToCell(clientX, clientY) {
    const r = canvas.getBoundingClientRect();
    if (!r.width || !r.height) { return -1; }
    const cell = Math.floor((((clientX - r.left) / r.width) * STAGE_W - STAGE_W * 0.5) / cam.scale + cam.x) / CELL_PX;
    const c = Math.floor(cell);
    return c >= 0 && c < ARENA.SIZE ? c : -1;
  }

  function stepParticles(dt) {
    const fps = dt * ANIM.FPS;
    if (actionRange.alpha < actionRange.targetAlpha) { actionRange.alpha = Math.min(actionRange.targetAlpha, actionRange.alpha + ARENA.ACTION_RANGE_ALPHA_PER_FRAME * fps); }
    else if (actionRange.alpha > actionRange.targetAlpha) { actionRange.alpha = Math.max(actionRange.targetAlpha, actionRange.alpha - ARENA.ACTION_RANGE_ALPHA_PER_FRAME * fps); }

    ambientAcc += dt;
    if (state && ambientAcc >= 0.16) {
      ambientAcc = 0;
      for (const s of ['player', 'enemy']) {
        const m = state[s]; if (!m || m.hp <= 0) { continue; }
        const mx = getCellX(m.cell);
        if (m.hp / m.hpMax <= ANIM.DAMAGED_EFFECT_HP_RATIO && Math.random() < 0.55) {
          smokeParticles.push({ x: mx + (Math.random() - 0.5) * 34, y: GROUND_Y - 75 - Math.random() * 40, vx: (Math.random() - 0.5) * 18, vy: -28 - Math.random() * 24, r: 6 + Math.random() * 7, life: 0, maxLife: 0.7, color: Math.random() < 0.3 ? '#ffb347' : '#3a404a' });
        }
        if (m.heat / m.heatMax >= ANIM.OVERHEAT_EFFECT_RATIO && Math.random() < 0.7) {
          smokeParticles.push({ x: mx + (Math.random() - 0.5) * 30, y: GROUND_Y - 88, vx: (Math.random() - 0.5) * 12, vy: -42 - Math.random() * 20, r: 7 + Math.random() * 8, life: 0, maxLife: 0.65, color: '#ff6e2e' });
        }
      }
    }
    for (let i = smokeParticles.length - 1; i >= 0; i--) { const p = smokeParticles[i]; p.life += dt; p.x += p.vx * dt; p.y += p.vy * dt; p.r += 10 * dt; if (p.life >= p.maxLife) { smokeParticles.splice(i, 1); } }
    for (let i = effects.length - 1; i >= 0; i--) { effects[i].age += dt; if (effects[i].age >= effects[i].duration) { effects.splice(i, 1); } }
    for (let i = projectiles.length - 1; i >= 0; i--) {
      const pr = projectiles[i]; pr.t += dt / pr.duration;
      if (pr.t >= 1) { if (typeof pr.onHit === 'function' && !pr.hitCalled) { pr.hitCalled = true; pr.onHit(); } projectiles.splice(i, 1); }
    }
    for (let i = floatTexts.length - 1; i >= 0; i--) {
      const f = floatTexts[i];
      if (f.delayFrames > 0) { f.delayFrames -= fps; continue; }
      if (!f.started) { f.started = true; f.y = f.startY; }
      if (!f.stopped) { f.y += f.vy * fps; f.vy *= Math.pow(ANIM.FLYING_NUMBER_Y_REDUCE_RATIO, fps); if (Math.abs(f.vy) < ANIM.FLYING_NUMBER_Y_MIN) { f.stopped = true; } }
      else if (f.holdFrames > 0) { f.holdFrames -= fps; }
      else { const sh = Math.pow(0.7, fps); f.scale *= sh; f.alpha *= sh; if (f.alpha < 0.05) { floatTexts.splice(i, 1); } }
    }
  }

  function renderOnce() {
    const dpr = ensureCanvasSize();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, STAGE_W, STAGE_H);

    const bg = Assets.getCachedAssetImage('backgrounds', bgName);
    if (Assets.isImageReady(bg)) {
      const sc = Math.max(STAGE_W / bg.width, STAGE_H / bg.height), dw = bg.width * sc, dh = bg.height * sc;
      ctx.drawImage(bg, (STAGE_W - dw) * 0.5 - ((cam.x - WORLD_W * 0.5) / WORLD_W) * 40, (STAGE_H - dh) * 0.5, dw, dh);
    } else { ctx.fillStyle = '#121a26'; ctx.fillRect(0, 0, STAGE_W, STAGE_H); }

    ctx.save(); ctx.translate(STAGE_W * 0.5, GROUND_Y); ctx.scale(cam.scale, cam.scale); ctx.translate(-cam.x, -GROUND_Y);

    const fl = Assets.getCachedAssetImage('backgrounds', floorName);
    if (Assets.isImageReady(fl)) {
      for (let x = -200; x < WORLD_W + 200; x += fl.width) { ctx.drawImage(fl, x, GROUND_Y - 36, fl.width + 1, Math.max(fl.height, 190)); }
    } else { ctx.fillStyle = '#1d2533'; ctx.fillRect(-200, GROUND_Y, WORLD_W + 400, 180); }

    if (hoverCell !== null && hoverCell >= 0 && hoverCell < ARENA.SIZE) {
      ctx.fillStyle = 'rgba(255,210,90,0.16)'; ctx.fillRect(hoverCell * CELL_PX + 6, GROUND_Y - 10, CELL_PX - 12, 24);
    }

    if (actionRange.alpha > 0.01 && actionRange.cells.length) {
      const isG = actionRange.color === 'green', fIdx = isG ? 2 : 1;
      const lineImg = tryUiImg(BATTLE_UI.rangeLine, fIdx), borderImg = tryUiImg(BATTLE_UI.rangeBorder, fIdx);
      const lCol = isG ? 'rgba(72,235,118,0.55)' : 'rgba(255,78,66,0.55)', fCol = isG ? 'rgba(60,220,110,0.16)' : 'rgba(255,70,58,0.16)';
      const baseY = GROUND_Y + ARENA.ACTION_RANGE_Y_OFFSET, step = CELL_PX / ARENA.ACTION_RANGE_LINES_IN_STEP, set = new Set(actionRange.cells);
      ctx.save(); ctx.globalAlpha = actionRange.alpha;
      for (const c of actionRange.cells) {
        if (c < 0 || c >= ARENA.SIZE) { continue; }
        const x0 = c * CELL_PX; ctx.fillStyle = fCol; ctx.fillRect(x0 + 2, baseY - 6, CELL_PX - 4, 22);
        for (let i = 0; i < ARENA.ACTION_RANGE_LINES_IN_STEP; i++) {
          const lx = x0 + i * step + step * 0.5;
          if (Assets.isImageReady(lineImg)) { ctx.drawImage(lineImg, lx - lineImg.width * 0.5, baseY - lineImg.height); }
          else { ctx.fillStyle = lCol; ctx.fillRect(lx - 2, baseY - 95, 4, 95); }
        }
        if (!set.has(c - 1)) { Assets.isImageReady(borderImg) ? ctx.drawImage(borderImg, x0 - borderImg.width * 0.5, baseY - borderImg.height) : (ctx.fillStyle = lCol, ctx.fillRect(x0, baseY - 115, 4, 115)); }
        if (!set.has(c + 1)) { Assets.isImageReady(borderImg) ? ctx.drawImage(borderImg, x0 + CELL_PX - borderImg.width * 0.5, baseY - borderImg.height) : (ctx.fillStyle = lCol, ctx.fillRect(x0 + CELL_PX - 4, baseY - 115, 4, 115)); }
        if (isG && (actionRange.mode === 'move' || actionRange.mode === 'teleport')) {
          const aImg = tryUiImg(actionRange.mode === 'teleport' ? BATTLE_UI.teleportArrow : BATTLE_UI.moveArrow, 1);
          const ax = x0 + CELL_PX * 0.5, ay = baseY - 62 + Math.sin(timeSec * 6) * 5;
          if (Assets.isImageReady(aImg)) { drawSpriteCentered(ctx, aImg, ax, ay, 0, 0.9, hoverCell === c ? 1 : 0.72); }
        }
      }
      ctx.restore();
    }

    if (state) {
      const actSide = state.turn || 'player', am = state[actSide];
      if (am && am.hp > 0) {
        ctx.save(); ctx.strokeStyle = actSide === 'player' ? 'rgba(92,235,132,0.78)' : 'rgba(255,102,86,0.78)'; ctx.lineWidth = 3;
        const pulse = 0.88 + Math.sin(timeSec * 5) * 0.12;
        ctx.beginPath(); ctx.ellipse(getCellX(am.cell), GROUND_Y + 6, 62 * pulse, 17 * pulse, 0, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
      }
      for (const s of ['player', 'enemy']) {
        const m = state[s]; if (!m) { continue; }
        drawMech(ctx, m.mech, { x: getCellX(m.cell), y: GROUND_Y, facing: facings[s], scale: ARENA.MECH_SIZE_RATIO, t: timeSec, motion: motions[s], hpRatio: m.hpMax > 0 ? m.hp / m.hpMax : 1, heatRatio: m.heatMax > 0 ? m.heat / m.heatMax : 0 });
      }
    }

    for (const p of smokeParticles) { ctx.save(); ctx.globalAlpha = (1 - p.life / p.maxLife) * 0.65; ctx.fillStyle = p.color; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    for (const pr of projectiles) {
      const p = clamp(pr.t, 0, 1);
      if (pr.beam) {
        ctx.save(); ctx.globalAlpha = 1 - p * 0.65; ctx.strokeStyle = pr.color || '#5cf0ff'; ctx.lineWidth = Math.max(2, (1 - p) * 12);
        ctx.beginPath(); ctx.moveTo(pr.fromX, pr.fromY); ctx.lineTo(pr.toX, pr.toY); ctx.stroke(); ctx.restore();
      } else {
        ctx.save(); ctx.fillStyle = pr.color || '#ffbe42'; ctx.beginPath();
        ctx.arc(pr.fromX + (pr.toX - pr.fromX) * p, pr.fromY + (pr.toY - pr.fromY) * p - (pr.arc ? Math.sin(p * Math.PI) * pr.arc : 0), pr.radius || 7, 0, Math.PI * 2);
        ctx.fill(); ctx.restore();
      }
    }
    for (const e of effects) {
      const eff = Assets.getCachedEffect(e.name);
      if (!eff || !eff.images || !eff.images.length) { continue; }
      const img = eff.images[Math.min(eff.images.length - 1, Math.floor((e.age / e.duration) * eff.images.length))];
      drawSpriteCentered(ctx, img, e.x, e.y, 0, e.scale || 1, 1);
    }
    for (const f of floatTexts) {
      if (f.delayFrames > 0) { continue; }
      ctx.save(); ctx.globalAlpha = clamp(f.alpha, 0, 1); ctx.translate(f.x, f.y); ctx.scale(f.scale, f.scale);
      ctx.font = '900 28px "Segoe UI", Arial, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.lineWidth = 6; ctx.strokeStyle = '#090b10'; ctx.strokeText(f.text, 0, 0);
      ctx.fillStyle = f.color || '#ffe259'; ctx.fillText(f.text, 0, 0); ctx.restore();
    }
    ctx.restore();
  }

  function loop(ts) {
    if (!rafId) { return; }
    const dt = lastTs ? Math.min(0.05, (ts - lastTs) / 1000) : 1 / 30;
    lastTs = ts; timeSec += dt; updateCamera(dt); stepParticles(dt); renderOnce();
    rafId = requestAnimationFrame(loop);
  }

  return {
    setArena(id) { syncArenaAssets(id); },
    setState(next) {
      state = next;
      if (next && next.player && next.enemy) {
        const dir = next.player.cell <= next.enemy.cell ? 1 : -1;
        facings.player = dir; facings.enemy = -dir;
        motions.player.shutdown = !!next.player.shutdown; motions.enemy.shutdown = !!next.enemy.shutdown;
        motions.player.droneActive = !!(next.player.drone && next.player.drone.active);
        motions.enemy.droneActive = !!(next.enemy.drone && next.enemy.drone.active);
      }
    },
    setHoverCell(c) { hoverCell = typeof c === 'number' && c >= 0 && c < ARENA.SIZE ? c : null; },
    setHighlight(cells, color = 'red', mode = null) {
      const arr = Array.isArray(cells) ? cells : [];
      actionRange.cells = arr; actionRange.color = color === 'green' || color === '#3fbf6f' ? 'green' : 'red';
      actionRange.mode = mode; actionRange.targetAlpha = arr.length ? 1 : 0;
    },
    clearHighlight() { actionRange.cells = []; actionRange.mode = null; actionRange.targetAlpha = 0; },
    setZoom(m) { if (m === 'in' || m === 'out' || m === 'auto') { cam.zoomMode = m; } },
    zoomIn() { cam.zoomMode = cam.zoomMode === 'out' ? 'auto' : 'in'; return cam.zoomMode; },
    zoomOut() { cam.zoomMode = cam.zoomMode === 'in' ? 'auto' : 'out'; return cam.zoomMode; },
    getZoomMode() { return cam.zoomMode; },
    screenToCell, getCellX, getGroundY: () => GROUND_Y,
    setMechMotion(side, m) { if (motions[side]) { Object.assign(motions[side], m || { kind: 'idle', progress: 0 }); } },
    setMechFacing(side, f) { if (side === 'player' || side === 'enemy') { facings[side] = f === -1 ? -1 : 1; } },
    spawnEffect(name, worldX, worldY, opts = {}) {
      if (!name) { return; }
      const entry = Assets.getUiCatalogEntry(name), frames = (entry && entry.frames) || opts.frames || 10;
      Assets.loadEffect(name);
      effects.push({ name, x: worldX, y: worldY, scale: opts.scale || 1, age: 0, duration: Math.max(0.25, frames / (opts.fps || ANIM.FPS)) });
    },
    spawnProjectile(opts = {}) {
      projectiles.push({
        fromX: opts.fromX !== undefined ? opts.fromX : getCellX(opts.fromCell || 0),
        toX: opts.toX !== undefined ? opts.toX : getCellX(opts.toCell || 0),
        fromY: opts.fromY !== undefined ? opts.fromY : GROUND_Y - 90,
        toY: opts.toY !== undefined ? opts.toY : GROUND_Y - 82,
        color: opts.color || '#ffb84d', radius: opts.radius || 7, arc: opts.arc || 0, beam: !!opts.beam,
        duration: Math.max(0.12, opts.duration || 0.28), t: 0, onHit: opts.onHit || null, hitCalled: false,
      });
    },
    spawnFloatText(cellOrX, text, color = '#ffe259', delayIndex = 0) {
      const x = typeof cellOrX === 'number' && cellOrX < ARENA.SIZE ? getCellX(cellOrX) : Number(cellOrX) || 0;
      const startY = GROUND_Y - 115 + ANIM.FLYING_NUMBER_Y_ADDON;
      floatTexts.push({ x, y: startY, startY, text: String(text), color, vy: ANIM.FLYING_NUMBER_INIT_Y_SPEED, delayFrames: Math.max(0, delayIndex) * ANIM.FLYING_NUMBER_DELAY_FRAMES, holdFrames: ANIM.FLYING_NUMBER_HOLD_FRAMES, started: delayIndex === 0, stopped: false, scale: 1, alpha: 1 });
    },
    renderOnce,
    start() { if (!rafId) { lastTs = 0; rafId = requestAnimationFrame(loop); } },
    stop() { if (rafId) { cancelAnimationFrame(rafId); rafId = 0; } },
    destroy() { this.stop(); effects.length = projectiles.length = floatTexts.length = smokeParticles.length = 0; },
  };
}
