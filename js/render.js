// ============ Super Mechs Web — js/render.js (Stage 1: 800x480 Exact Arena Sync) ============
// 2D Canvas renderer for BMScreenBattle, BMMechView layers, BMActionRange,
// BMFlyingNumber, hologram preview, glowOrange target highlight, turn markers,
// map borders, step numbers, camera zoom/follow, earthQuake & 30 FPS timings.

import * as Assets from './assets.js';
import * as Items from './items.js';
import {
  ANIM,
  ARENA,
  ARENAS,
  BATTLE,
  BATTLE_UI,
  MECH_LAYERS,
  MECH_SHADOW,
  MULTI_FRAME_UI,
  PATHS,
} from './config.js';

export const RENDER_CONSTANTS = {
  STAGE_W: ARENA.STAGE_WIDTH,
  STAGE_H: ARENA.STAGE_HEIGHT,
  CELL_COUNT: ARENA.CELL_COUNT,
  CELL_PX: ARENA.CELL_PX,
  FLOOR_WIDTH: ARENA.CELL_COUNT * ARENA.CELL_PX, // 2000
  GROUND_Y: ARENA.GROUND_Y,                      // 344 (above 90px bottom bar)
  MECH_SCALE: ARENA.MECH_SIZE_RATIO,             // 0.7
  MIN_SCALE: ARENA.VIEW_SCALE_MINIMUM,           // 0.771 (max auto-zoom scale)
  ZOOM_OUT_SCALE: (ARENA.STAGE_WIDTH - (BATTLE.ZOOM_OUT_BORDER_PX || 35) * 2) / (ARENA.CELL_COUNT * ARENA.CELL_PX), // 0.365
  FRAME_MS: 1000 / ANIM.FPS,                     // 33.333ms @ 30 FPS
};

const imgCache = new Map();
const uiFrameCache = new Map();
let glowFramesCache = null;
let glowLoadStarted = false;

// ---------- Image & Sprite Helpers ----------
function getCachedImg(url) {
  if (!url) { return null; }
  if (imgCache.has(url)) {
    const rec = imgCache.get(url);
    return rec.ok ? rec.img : null;
  }
  const rec = { img: new Image(), ok: false, failed: false };
  rec.img.onload = () => { rec.ok = true; };
  rec.img.onerror = () => { rec.failed = true; };
  rec.img.src = url;
  imgCache.set(url, rec);
  return null;
}

function getItemImg(item) {
  if (!item) { return null; }
  const url = Items.getItemImageUrl(item);
  if (!url || url === PATHS.unknownItemIcon) { return null; }
  return getCachedImg(url);
}

function getUiSprite(name, frame = 1) {
  if (!name) { return null; }
  const key = `${name}:${frame}`;
  if (uiFrameCache.has(key)) {
    const rec = uiFrameCache.get(key);
    return rec.ok ? rec.img : null;
  }
  const entry = Assets.getUiCatalogEntry(name);
  if (!entry) { return null; }
  const frames = entry.frames || MULTI_FRAME_UI[name] || 1;
  const f = Math.max(1, Math.min(frame, frames));
  const url = Assets.resolveAssetUrl('ui', name, f);
  const rec = { img: new Image(), ok: false };
  rec.img.onload = () => { rec.ok = true; };
  rec.img.onerror = () => { rec.ok = false; };
  rec.img.src = url;
  uiFrameCache.set(key, rec);
  return null;
}

function getGlowOrangeFrames() {
  if (glowFramesCache) { return glowFramesCache; }
  if (!glowLoadStarted) {
    glowLoadStarted = true;
    Assets.loadEffect(BATTLE_UI.glowOrange || 'glowOrange')
      .then((res) => {
        const imgs = Array.isArray(res) ? res : res?.images;
        if (imgs && imgs.length) { glowFramesCache = imgs; }
      })
      .catch(() => {});
  }
  return null;
}

function getPartData(mech, slot) {
  if (!mech) { return null; }
  const items = mech.items || {};
  if (slot === 'torso') { return items.torso || mech.torso || null; }
  if (slot === 'legs') { return items.legs || mech.legs || null; }
  if (slot === 'drone') { return items.drone || mech.drone || null; }
  if (slot === 'charge') { return items.charge || mech.charge || null; }
  if (slot === 'hook') { return items.hook || mech.hook || null; }
  if (slot === 'top1') { return mech.top?.[0] || items.top1 || null; }
  if (slot === 'top2') { return mech.top?.[1] || items.top2 || null; }
  if (slot === 'side1') { return mech.side?.[0] || items.side1 || null; }
  if (slot === 'side2') { return mech.side?.[1] || items.side2 || null; }
  if (slot === 'side3') { return mech.side?.[2] || items.side3 || null; }
  if (slot === 'side4') { return mech.side?.[3] || items.side4 || null; }
  return null;
}

function getTorsoSocket(torsoItem, key, imgW, imgH) {
  const att = torsoItem ? (Items.getItemAttachments(torsoItem) || torsoItem.attachment) : null;
  if (att && att[key]) { return att[key]; }
  const w = imgW || torsoItem?.width || 160;
  const h = imgH || torsoItem?.height || 160;
  const fallbacks = {
    leg1:   { x: w * 0.40, y: h * 0.90 },
    leg2:   { x: w * 0.80, y: h * 0.90 },
    side1:  { x: w * 0.25, y: h * 0.60 },
    side3:  { x: w * 0.20, y: h * 0.30 },
    side2:  { x: w * 0.75, y: h * 0.60 },
    side4:  { x: w * 0.80, y: h * 0.30 },
    top1:   { x: w * 0.25, y: h * 0.10 },
    top2:   { x: w * 0.75, y: h * 0.10 },
    charge: { x: w * 0.10, y: h * 0.50 },
  };
  return fallbacks[key] || { x: w * 0.5, y: h * 0.5 };
}

function getPartPivot(item, type, imgW, imgH) {
  const att = item ? (Items.getItemAttachments(item) || item.attachment) : null;
  if (att && typeof att.x === 'number' && typeof att.y === 'number') {
    return att;
  }
  const w = imgW || item?.width || 100;
  const h = imgH || item?.height || 100;
  if (type === 'LEGS') { return { x: w * 0.50, y: h * 0.10 }; }
  if (type === 'TOP_WEAPON') { return { x: w * 0.30, y: h * 0.80 }; }
  if (type === 'SIDE_WEAPON') { return { x: w * 0.30, y: h * 0.50 }; }
  return { x: w * 0.5, y: h * 0.5 };
}

// ---------- Mech Drawing (BMMechView layer order) ----------
function drawMechAt(ctx, mech, x, groundY, opts = {}) {
  const facing = opts.facing ?? 1;
  const scale = opts.scale ?? RENDER_CONSTANTS.MECH_SCALE;
  const frameTime = opts.timeFrames ?? 0;
  const isOverheated = opts.overheated || false;
  const isShutdown = opts.shutdown || false;
  const isWalking = opts.walking || false;
  const isJumping = opts.jumping || false;
  const isDamaged = opts.damaged || false;
  const isHologram = opts.hologram || false;
  const isTargetGlow = opts.targetGlow || false;
  const breathingEnabled = opts.breathing !== false;
  const droneActive = opts.droneActive !== false;
  const shadowImg = opts.shadowImg || null;

  const torso = getPartData(mech, 'torso');
  const legs = getPartData(mech, 'legs');
  const torsoImg = getItemImg(torso);
  const legsImg = getItemImg(legs);

  const tW = torsoImg?.naturalWidth || torso?.width || 120;
  const tH = torsoImg?.naturalHeight || torso?.height || 120;
  const lW = legsImg?.naturalWidth || legs?.width || 90;
  const lH = legsImg?.naturalHeight || legs?.height || 100;
  const legPivot = getPartPivot(legs, 'LEGS', lW, lH);

  let breathY = 0;
  if (breathingEnabled && !isShutdown && !isJumping && !isHologram) {
    const phase = (frameTime % ANIM.BREATHING_FRAMES) / ANIM.BREATHING_FRAMES;
    const limpMult = isDamaged ? 0.5 : 1;
    breathY = Math.sin(phase * Math.PI * 2) * (ANIM.BREATHING_AMPLITUDE * 0.5) * limpMult;
  }
  const shutdownY = isShutdown ? 14 : 0;

  let leg1Angle = 0;
  let leg2Angle = 0;
  let walkBob = 0;
  if (isWalking) {
    const wp = (frameTime % ANIM.WALKING_FRAMES) / ANIM.WALKING_FRAMES;
    leg1Angle = Math.sin(wp * Math.PI * 2) * 0.34;
    leg2Angle = -leg1Angle;
    walkBob = -Math.abs(Math.sin(wp * Math.PI * 2)) * 8;
  } else if (isJumping) {
    leg1Angle = -0.25;
    leg2Angle = 0.28;
  }

  const hipHeight = Math.max(48, (lH - legPivot.y) * 0.92);
  const leg1Sock = getTorsoSocket(torso, 'leg1', tW, tH);
  const leg2Sock = getTorsoSocket(torso, 'leg2', tW, tH);
  const avgLegSockY = (leg1Sock.y + leg2Sock.y) * 0.5;
  const avgLegSockX = (leg1Sock.x + leg2Sock.x) * 0.5;

  const torsoDrawX = -avgLegSockX;
  const torsoDrawY = -(hipHeight + avgLegSockY) + breathY + shutdownY + walkBob;

  ctx.save();
  ctx.translate(x, groundY);
  ctx.scale(facing * scale, scale);

  if (isHologram) {
    ctx.globalAlpha = 0.42;
    ctx.filter = 'hue-rotate(120deg) saturate(1.8) brightness(1.25)';
  }

  // Pulsing orange glow behind targeted mech when in weapon range
  if (isTargetGlow && !isHologram) {
    const glowFrames = getGlowOrangeFrames();
    const gIdx = Math.floor(frameTime * 0.5);
    const pulse = 0.55 + Math.sin(frameTime * 0.35) * 0.25;
    ctx.save();
    ctx.globalAlpha = pulse;
    if (glowFrames && glowFrames.length) {
      const gf = glowFrames[gIdx % glowFrames.length];
      if (gf) { ctx.drawImage(gf, -135, -(hipHeight + tH + 65), 270, 270); }
    } else {
      const grad = ctx.createRadialGradient(0, -hipHeight, 12, 0, -hipHeight, 120);
      grad.addColorStop(0, 'rgba(255, 130, 30, 0.55)');
      grad.addColorStop(1, 'rgba(255, 80, 0, 0)');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(0, -hipHeight, 120, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  if (isOverheated && !isHologram) {
    ctx.filter = 'sepia(0.35) saturate(1.8) hue-rotate(-18deg)';
  }

  const drawAttached = (part, socketKey, type, extra = {}) => {
    if (!part) { return; }
    const img = getItemImg(part);
    if (!img) { return; }
    const sock = getTorsoSocket(torso, socketKey, tW, tH);
    const pW = img.naturalWidth || part.width || 80;
    const pH = img.naturalHeight || part.height || 80;
    const pivot = getPartPivot(part, type, pW, pH);
    ctx.save();
    ctx.translate(torsoDrawX + sock.x, torsoDrawY + sock.y);
    if (extra.angle) { ctx.rotate(extra.angle); }
    ctx.drawImage(img, -pivot.x, -pivot.y, pW, pH);
    ctx.restore();
  };

  for (const layer of MECH_LAYERS) {
    if (layer === 'shadow') {
      if (isHologram) { continue; }
      ctx.save();
      ctx.globalAlpha = isJumping ? 0.28 : 0.62;
      if (shadowImg) {
        ctx.drawImage(shadowImg, -90, -18, 180, 36);
      } else {
        ctx.fillStyle = 'rgba(0, 0, 0, 0.5)';
        ctx.beginPath();
        ctx.ellipse(0, 0, 74, 14, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (layer === 'chargeEngine') {
      drawAttached(getPartData(mech, 'charge'), 'charge', 'CHARGE');
    } else if (layer === 'side2') {
      drawAttached(getPartData(mech, 'side2'), 'side2', 'SIDE_WEAPON');
    } else if (layer === 'side4') {
      drawAttached(getPartData(mech, 'side4'), 'side4', 'SIDE_WEAPON');
    } else if (layer === 'top2') {
      drawAttached(getPartData(mech, 'top2'), 'top2', 'TOP_WEAPON');
    } else if (layer === 'harpoon') {
      drawAttached(getPartData(mech, 'hook'), 'side1', 'HOOK');
    } else if (layer === 'leg2') {
      if (legsImg) {
        ctx.save();
        ctx.translate(torsoDrawX + leg2Sock.x, torsoDrawY + leg2Sock.y);
        ctx.rotate(leg2Angle);
        ctx.filter = `${ctx.filter !== 'none' ? ctx.filter + ' ' : ''}brightness(0.84)`;
        ctx.drawImage(legsImg, -legPivot.x, -legPivot.y, lW, lH);
        ctx.restore();
      }
    } else if (layer === 'drone') {
      if (isHologram) { continue; }
      const drone = getPartData(mech, 'drone');
      const dImg = getItemImg(drone);
      if (dImg && droneActive) {
        const hoverY = Math.sin(frameTime * 0.14) * 9;
        const dW = dImg.naturalWidth || 72;
        const dH = dImg.naturalHeight || 72;
        ctx.save();
        ctx.translate(torsoDrawX + ANIM.DRONE_OFFSET.x, torsoDrawY + ANIM.DRONE_OFFSET.y + hoverY);
        ctx.drawImage(dImg, -dW * 0.5, -dH * 0.5, dW, dH);
        ctx.restore();
      }
    } else if (layer === 'torso') {
      if (torsoImg) {
        ctx.drawImage(torsoImg, torsoDrawX, torsoDrawY, tW, tH);
      } else {
        ctx.fillStyle = isHologram ? '#4de8ff' : '#3a4a63';
        ctx.fillRect(torsoDrawX, torsoDrawY, 96, 96);
      }
    } else if (layer === 'top1') {
      drawAttached(getPartData(mech, 'top1'), 'top1', 'TOP_WEAPON');
    } else if (layer === 'leg1') {
      if (legsImg) {
        ctx.save();
        ctx.translate(torsoDrawX + leg1Sock.x, torsoDrawY + leg1Sock.y);
        ctx.rotate(leg1Angle);
        ctx.drawImage(legsImg, -legPivot.x, -legPivot.y, lW, lH);
        ctx.restore();
      }
    } else if (layer === 'side1') {
      drawAttached(getPartData(mech, 'side1'), 'side1', 'SIDE_WEAPON');
    } else if (layer === 'side3') {
      drawAttached(getPartData(mech, 'side3'), 'side3', 'SIDE_WEAPON');
    }
  }

  ctx.restore();
}

export function drawMechPreview(canvas, mech, opts = {}) {
  if (!canvas) { return; }
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const scale = opts.scale ?? Math.min(canvas.width / 260, canvas.height / 240);
  drawMechAt(ctx, mech, canvas.width * 0.5, canvas.height * 0.85, {
    facing: 1,
    scale,
    timeFrames: opts.timeFrames || 0,
    breathing: opts.breathing !== false,
    droneActive: true,
  });
}

// ---------- Main Battle Renderer ----------
export function createRenderer(canvas, options = {}) {
  const ctx = canvas.getContext('2d');
  let arenaId = options.arenaId || 1;
  let state = null;
  let bgImg = null;
  let floorImg = null;
  let shadowImg = null;

  let renderOptions = {
    breathing: options.breathing !== false,
    particles: options.particles ?? 3,
  };

  let hoverCell = null;
  let highlight = { cells: [], color: 'green', mode: 'move' };
  let hologram = { side: null, cell: null };
  let targetGlow = { player: false, enemy: false };
  let finishDarkness = 0;

  let rafId = null;
  let lastTickMs = 0;
  let frameClock = 0;

  // Camera state in 800x480 logical space (anchored vertically at GROUND_Y like BMScreenBattle)
  let zoomMode = 'auto'; // 'auto' | 'in' | 'out'
  const cam = {
    x: RENDER_CONSTANTS.FLOOR_WIDTH * 0.5,
    scale: RENDER_CONSTANTS.MIN_SCALE,
    targetX: RENDER_CONSTANTS.FLOOR_WIDTH * 0.5,
    targetScale: RENDER_CONSTANTS.MIN_SCALE,
  };
  const shakeState = { frames: 0, maxFrames: 0, power: 0 };

  const actionRangeAnim = { alpha: 0, targetAlpha: 0, key: '' };

  const mechAnim = {
    player: { fromX: null, toX: null, startF: 0, durF: 0, type: 'idle', arcH: 0, facing: 1 },
    enemy:  { fromX: null, toX: null, startF: 0, durF: 0, type: 'idle', arcH: 0, facing: -1 },
  };

  const projectiles = [];
  const effects = [];
  const floatTexts = [];

  function cellToX(cell) {
    return (cell + 0.5) * RENDER_CONSTANTS.CELL_PX;
  }

  function loadArenaAssets(id) {
    arenaId = id;
    const info = ARENAS.find((a) => a.id === id) || ARENAS[0];
    Assets.loadBackground(info.background).then((i) => { bgImg = i; }).catch(() => {});
    Assets.loadBackground(info.floor).then((i) => { floorImg = i; }).catch(() => {});
    Assets.loadBackground(MECH_SHADOW).then((i) => { shadowImg = i; }).catch(() => {});
  }

  loadArenaAssets(arenaId);

  function getMechX(side) {
    const m = state?.[side];
    if (!m) { return side === 'player' ? cellToX(4) : cellToX(5); }
    const anim = mechAnim[side];
    if (anim.durF > 0 && anim.fromX !== null && anim.toX !== null) {
      const t = Math.min(1, (frameClock - anim.startF) / anim.durF);
      const ease = anim.type === 'jump'
        ? t
        : (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
      if (t >= 1) { anim.durF = 0; }
      return anim.fromX + (anim.toX - anim.fromX) * ease;
    }
    return cellToX(m.cell);
  }

  function getMechYOffset(side) {
    const anim = mechAnim[side];
    if (anim.durF > 0 && anim.type === 'jump') {
      const t = Math.min(1, (frameClock - anim.startF) / anim.durF);
      const arc = anim.arcH > 0 ? anim.arcH : 115;
      return -Math.sin(t * Math.PI) * arc;
    }
    return 0;
  }

  function updateCamera(dtFrames) {
    const W = RENDER_CONSTANTS.STAGE_W;
    const FL = RENDER_CONSTANTS.FLOOR_WIDTH;
    const halfStage = W * 0.5; // 400
    const px = getMechX('player');
    const ex = getMechX('enemy');
    const span = Math.abs(px - ex);
    const midX = (px + ex) * 0.5;

    let desiredScale;
    let desiredCenterX = midX;

    if (zoomMode === 'out') {
      desiredScale = RENDER_CONSTANTS.ZOOM_OUT_SCALE; // 0.365 -> entire 2000px floor + 35px borders
      desiredCenterX = FL * 0.5;
    } else if (zoomMode === 'in') {
      desiredScale = 0.88;
      if (state?.turn && state[state.turn]) {
        desiredCenterX = getMechX(state.turn);
      }
    } else {
      // Exact BMScreenBattle.battleViewHandler formula
      desiredScale = 1;
      if (span > halfStage) {
        desiredScale = 1 / (1 + (span - halfStage) / halfStage / ARENA.DISTANCE_FROM_MECHS_TO_SCREEN_BORDERS_RATIO);
      }
      if (desiredScale > RENDER_CONSTANTS.MIN_SCALE) {
        desiredScale = RENDER_CONSTANTS.MIN_SCALE;
      }
      desiredScale = Math.max(RENDER_CONSTANTS.ZOOM_OUT_SCALE, desiredScale);
    }

    if (zoomMode !== 'out') {
      const halfVis = halfStage / desiredScale;
      const minCenter = Math.max(halfVis - 80, 0);
      const maxCenter = Math.min(FL - halfVis + 80, FL);
      desiredCenterX = minCenter <= maxCenter
        ? Math.max(minCenter, Math.min(maxCenter, desiredCenterX))
        : FL * 0.5;
    }

    cam.targetScale = desiredScale;
    cam.targetX = desiredCenterX;

    const zoomSpeed = Math.min(1, (dtFrames / ARENA.ZOOM_VIEW_CHANGE_FRAMES) * 3.0);
    const moveSpeed = Math.min(1, ARENA.MOVING_MAIN_HOLDER_PER_FRAME_RATIO * dtFrames);
    cam.scale += (cam.targetScale - cam.scale) * zoomSpeed;
    const dx = cam.targetX - cam.x;
    if (Math.abs(dx) > ARENA.MOVING_MAIN_HOLDER_MIN_CHANGE_IN_PIXELS || Math.abs(dx) < 0.01) {
      cam.x += dx * moveSpeed;
    }

    if (shakeState.frames > 0) {
      shakeState.frames = Math.max(0, shakeState.frames - dtFrames);
    }
  }

  function drawBackground() {
    const W = RENDER_CONSTANTS.STAGE_W;
    const H = RENDER_CONSTANTS.STAGE_HEIGHT ?? RENDER_CONSTANTS.STAGE_H;
    if (bgImg) {
      const ratio = Math.max(W / bgImg.naturalWidth, H / bgImg.naturalHeight);
      const dw = bgImg.naturalWidth * ratio;
      const dh = bgImg.naturalHeight * ratio;
      const parX = -(cam.x - RENDER_CONSTANTS.FLOOR_WIDTH * 0.5) * 0.03;
      ctx.drawImage(bgImg, (W - dw) * 0.5 + parX, (H - dh) * 0.45, dw, dh);
    } else {
      const g = ctx.createLinearGradient(0, 0, 0, H);
      g.addColorStop(0, '#182230');
      g.addColorStop(1, '#090d14');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);
    }

    if (finishDarkness > 0) {
      ctx.save();
      ctx.fillStyle = `rgba(0, 0, 0, ${Math.min(0.75, finishDarkness)})`;
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
    }
  }

  function drawFloorAndBorders() {
    const gY = RENDER_CONSTANTS.GROUND_Y;
    const FL = RENDER_CONSTANTS.FLOOR_WIDTH;

    // Seamless ground fill beneath floor sprite for wide zoom-out (0.365)
    const subGrad = ctx.createLinearGradient(0, gY - 8, 0, gY + 380);
    subGrad.addColorStop(0, '#1b222d');
    subGrad.addColorStop(1, '#06080d');
    ctx.fillStyle = subGrad;
    ctx.fillRect(-350, gY - 8, FL + 700, 420);

    if (floorImg) {
      const fw = FL;
      const fh = Math.max(floorImg.naturalHeight || 160, 175);
      ctx.drawImage(floorImg, 0, gY - 34, fw, fh);
    } else {
      const g = ctx.createLinearGradient(0, gY - 12, 0, gY + 140);
      g.addColorStop(0, '#2a3340');
      g.addColorStop(1, '#0c1017');
      ctx.fillStyle = g;
      ctx.fillRect(-100, gY - 6, FL + 200, 160);
    }

    const stepLineSprite = getUiSprite(BATTLE_UI.stepNumberLine, 1);
    ctx.save();
    for (let c = 0; c < RENDER_CONSTANTS.CELL_COUNT; c++) {
      const cx = cellToX(c);
      const borderX = c * RENDER_CONSTANTS.CELL_PX;
      if (c > 0) {
        if (stepLineSprite) {
          ctx.globalAlpha = 0.5;
          ctx.drawImage(stepLineSprite, borderX - stepLineSprite.naturalWidth * 0.5, gY - 4);
        } else {
          ctx.strokeStyle = 'rgba(255, 255, 255, 0.14)';
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.moveTo(borderX, gY - 4);
          ctx.lineTo(borderX, gY + 16);
          ctx.stroke();
        }
      }

      if (ARENA.DISPLAY_STEP_NUMBERS) {
        ctx.globalAlpha = 0.62;
        ctx.fillStyle = '#d7e1ef';
        ctx.font = 'bold 12px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(String(c + 1), cx, gY + ARENA.STEP_NUMBER_OFFSET_Y + 6);
      }
    }
    ctx.restore();

    const mapBorderSprite = getUiSprite(BATTLE_UI.mapBorder, 1);
    for (const [bx, flip] of [[-25, false], [FL + 25, true]]) {
      ctx.save();
      if (mapBorderSprite) {
        const bw = mapBorderSprite.naturalWidth || 40;
        const bh = mapBorderSprite.naturalHeight || 220;
        ctx.translate(bx, gY + 12);
        if (flip) { ctx.scale(-1, 1); }
        ctx.drawImage(mapBorderSprite, -bw * 0.5, -bh, bw, bh);
      } else {
        const grad = ctx.createLinearGradient(0, gY - 220, 0, gY + 10);
        grad.addColorStop(0, 'rgba(255, 72, 48, 0)');
        grad.addColorStop(0.5, 'rgba(255, 72, 48, 0.55)');
        grad.addColorStop(1, 'rgba(255, 72, 48, 0.9)');
        ctx.fillStyle = grad;
        ctx.fillRect(bx - 4, gY - 220, 8, 230);
      }
      ctx.restore();
    }
  }

  function drawTurnMarker() {
    if (!state || state.over) { return; }
    const activeSide = state.turn;
    const m = state[activeSide];
    if (!m) { return; }
    const cx = getMechX(activeSide);
    const gY = RENDER_CONSTANTS.GROUND_Y;
    const spriteName = activeSide === 'player' ? BATTLE_UI.turnMarker1 : BATTLE_UI.turnMarker2;
    const altName = activeSide === 'player' ? BATTLE_UI.turnMarker1Alt : BATTLE_UI.turnMarker2Alt;
    const markerImg = getUiSprite(spriteName, 1) || getUiSprite(altName, 1);
    const pulse = 0.8 + Math.sin(frameClock * 0.25) * 0.16;

    ctx.save();
    ctx.globalAlpha = pulse;
    if (markerImg) {
      const mw = 150;
      const aspect = markerImg.naturalWidth ? (markerImg.naturalHeight / markerImg.naturalWidth) : 0.24;
      const mh = mw * aspect;
      ctx.drawImage(markerImg, cx - mw * 0.5, gY - mh * 0.45, mw, mh);
    } else {
      ctx.strokeStyle = activeSide === 'player' ? '#49e06f' : '#ff5247';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.ellipse(cx, gY + 2, 66, 12, 0, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawActionRange(dtFrames) {
    const activeCells = highlight.cells || [];
    const key = `${highlight.color}:${highlight.mode}:${activeCells.join(',')}`;
    if (key !== actionRangeAnim.key) {
      actionRangeAnim.key = key;
      if (activeCells.length > 0 && actionRangeAnim.alpha < 0.05) {
        actionRangeAnim.alpha = 0.05;
      }
    }
    actionRangeAnim.targetAlpha = activeCells.length > 0 ? 1 : 0;

    if (actionRangeAnim.alpha < actionRangeAnim.targetAlpha) {
      actionRangeAnim.alpha = Math.min(1, actionRangeAnim.alpha + ARENA.ACTION_RANGE_ALPHA_PER_FRAME * dtFrames);
    } else if (actionRangeAnim.alpha > actionRangeAnim.targetAlpha) {
      actionRangeAnim.alpha = Math.max(0, actionRangeAnim.alpha - ARENA.ACTION_RANGE_ALPHA_PER_FRAME * dtFrames);
    }

    if (actionRangeAnim.alpha <= 0.01 || activeCells.length === 0) { return; }

    const isRed = highlight.color === 'red';
    const frameIdx = isRed ? 1 : 2;
    const lineImg = getUiSprite(BATTLE_UI.rangeLine, frameIdx);
    const borderImg = getUiSprite(BATTLE_UI.rangeBorder, frameIdx);
    const guideArrowImg = getUiSprite(BATTLE_UI.guideArrow, 1);
    const moveArrowImg = getUiSprite(BATTLE_UI.moveArrow, isRed ? 2 : 1);
    const tpArrowImg = getUiSprite(BATTLE_UI.teleportArrow, 1);

    const gY = RENDER_CONSTANTS.GROUND_Y + ARENA.ACTION_RANGE_Y_OFFSET;
    const sorted = [...activeCells].sort((a, b) => a - b);
    const linesPerStep = ARENA.ACTION_RANGE_LINES_IN_STEP;
    const step = RENDER_CONSTANTS.CELL_PX;
    const subStep = step / linesPerStep;

    ctx.save();
    ctx.globalAlpha = actionRangeAnim.alpha;

    for (const c of sorted) {
      const startX = c * step;

      if (c === hoverCell) {
        ctx.fillStyle = isRed ? 'rgba(255, 72, 56, 0.20)' : 'rgba(65, 224, 110, 0.22)';
        ctx.fillRect(startX + 4, gY - 12, step - 8, 28);
      }

      if (lineImg) {
        for (let k = 0; k < linesPerStep; k++) {
          const lx = startX + (k + 0.5) * subStep - lineImg.naturalWidth * 0.5;
          ctx.drawImage(lineImg, lx, gY - lineImg.naturalHeight * 0.5);
        }
      } else {
        ctx.fillStyle = isRed ? 'rgba(255, 75, 58, 0.48)' : 'rgba(72, 232, 118, 0.48)';
        ctx.fillRect(startX + 6, gY - 4, step - 12, 12);
      }

      if (!isRed && (highlight.mode === 'move' || highlight.mode === 'jump' || highlight.mode === 'teleport')) {
        const cx = cellToX(c);
        const bob = Math.sin(frameClock * 0.25) * 4;
        if (highlight.mode === 'teleport' && tpArrowImg) {
          ctx.drawImage(tpArrowImg, cx - tpArrowImg.naturalWidth * 0.5, gY - 78 - tpArrowImg.naturalHeight * 0.5 + bob);
        } else if (guideArrowImg) {
          const gw = guideArrowImg.naturalWidth || 44;
          const gh = guideArrowImg.naturalHeight || 54;
          ctx.drawImage(guideArrowImg, cx - gw * 0.5, gY - 50 - gh * 0.5 + bob, gw, gh);
        } else if (moveArrowImg && c === hoverCell) {
          ctx.drawImage(moveArrowImg, cx - moveArrowImg.naturalWidth * 0.5, gY - 90 + bob);
        } else {
          ctx.save();
          ctx.strokeStyle = '#6dff8f';
          ctx.fillStyle = 'rgba(40, 190, 82, 0.35)';
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.moveTo(cx, gY - 42 + bob);
          ctx.lineTo(cx - 16, gY - 64 + bob);
          ctx.lineTo(cx - 6, gY - 64 + bob);
          ctx.lineTo(cx - 6, gY - 82 + bob);
          ctx.lineTo(cx + 6, gY - 82 + bob);
          ctx.lineTo(cx + 6, gY - 64 + bob);
          ctx.lineTo(cx + 16, gY - 64 + bob);
          ctx.closePath();
          ctx.fill();
          ctx.stroke();
          ctx.restore();
        }
      }
    }

    for (let i = 0; i < sorted.length; i++) {
      const c = sorted[i];
      const hasPrev = i > 0 && sorted[i - 1] === c - 1;
      const hasNext = i < sorted.length - 1 && sorted[i + 1] === c + 1;
      if (!hasPrev) {
        const bx = c * step;
        if (borderImg) {
          ctx.drawImage(borderImg, bx - borderImg.naturalWidth * 0.5, gY - borderImg.naturalHeight * 0.5);
        } else {
          ctx.fillStyle = isRed ? '#ff4a3d' : '#4ee874';
          ctx.fillRect(bx, gY - 12, 4, 24);
        }
      }
      if (!hasNext) {
        const bx = (c + 1) * step;
        if (borderImg) {
          ctx.save();
          ctx.translate(bx, gY);
          ctx.scale(-1, 1);
          ctx.drawImage(borderImg, -borderImg.naturalWidth * 0.5, -borderImg.naturalHeight * 0.5);
          ctx.restore();
        } else {
          ctx.fillStyle = isRed ? '#ff4a3d' : '#4ee874';
          ctx.fillRect(bx - 4, gY - 12, 4, 24);
        }
      }
    }

    ctx.restore();
  }

  function drawHologram() {
    if (!state || !hologram.side || hologram.cell === null || hologram.cell === undefined) { return; }
    const m = state[hologram.side];
    if (!m || m.hp <= 0) { return; }
    const cx = cellToX(hologram.cell);
    const oSide = hologram.side === 'player' ? 'enemy' : 'player';
    const ox = getMechX(oSide);
    const facing = cx <= ox ? 1 : -1;

    drawMechAt(ctx, m.mech || m, cx, RENDER_CONSTANTS.GROUND_Y, {
      facing,
      timeFrames: frameClock,
      hologram: true,
      breathing: false,
      droneActive: false,
    });
  }

  function drawProjectilesAndEffects(dtFrames) {
    for (let i = projectiles.length - 1; i >= 0; i--) {
      const p = projectiles[i];
      p.age += dtFrames;
      const t = Math.min(1, p.age / Math.max(1, p.frames));
      const x = p.fromX + (p.toX - p.fromX) * t;
      const y = p.fromY + (p.toY - p.fromY) * t - (p.arc ? Math.sin(t * Math.PI) * p.arc : 0);

      ctx.save();
      if (p.kind === 'beam' || p.kind === 'laser') {
        ctx.strokeStyle = p.color || '#6ec6ff';
        ctx.lineWidth = p.width || 6;
        ctx.shadowColor = p.color || '#6ec6ff';
        ctx.shadowBlur = 12;
        ctx.beginPath();
        ctx.moveTo(p.fromX, p.fromY);
        ctx.lineTo(x, y);
        ctx.stroke();
      } else {
        ctx.fillStyle = p.color || '#ffba42';
        ctx.shadowColor = p.color || '#ffba42';
        ctx.shadowBlur = 10;
        ctx.beginPath();
        ctx.arc(x, y, p.radius || 7, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      if (t >= 1) { projectiles.splice(i, 1); }
    }

    for (let i = effects.length - 1; i >= 0; i--) {
      const e = effects[i];
      e.age += dtFrames;
      const fIdx = Math.floor(e.age * (e.fpsScale || 1));
      if (fIdx >= e.frames.length) {
        effects.splice(i, 1);
        continue;
      }
      const img = e.frames[fIdx];
      if (img) {
        const w = (img.naturalWidth || 120) * (e.scale || 1);
        const h = (img.naturalHeight || 120) * (e.scale || 1);
        ctx.drawImage(img, e.x - w * 0.5, e.y - h * 0.5, w, h);
      }
    }
  }

  function drawFloatTexts(dtFrames) {
    for (let i = floatTexts.length - 1; i >= 0; i--) {
      const ft = floatTexts[i];
      ft.age += dtFrames;
      if (ft.age < ANIM.FLYING_NUMBER_DELAY_FRAMES) { continue; }

      if (ft.phase === 'bounce') {
        ft.y += ft.vy * dtFrames;
        ft.vy *= Math.pow(ANIM.FLYING_NUMBER_Y_REDUCE_RATIO, dtFrames);
        if (Math.abs(ft.vy) <= ANIM.FLYING_NUMBER_Y_MIN) {
          ft.phase = 'hold';
          ft.holdAge = 0;
        }
      } else if (ft.phase === 'hold') {
        ft.holdAge += dtFrames;
        if (ft.holdAge >= ANIM.FLYING_NUMBER_HOLD_FRAMES) {
          ft.phase = 'fade';
        }
      } else {
        ft.scaleY = Math.max(0, ft.scaleY - 0.14 * dtFrames);
        ft.alpha = Math.max(0, ft.alpha - 0.14 * dtFrames);
        if (ft.alpha <= 0.02) {
          floatTexts.splice(i, 1);
          continue;
        }
      }

      ctx.save();
      ctx.globalAlpha = ft.alpha;
      ctx.translate(ft.x, ft.y);
      ctx.scale(0.7, 0.7 * ft.scaleY);
      ctx.font = '900 32px sans-serif';
      ctx.textAlign = 'center';
      ctx.lineWidth = 6;
      ctx.strokeStyle = '#07090e';
      ctx.strokeText(ft.text, 0, 0);
      ctx.fillStyle = ft.color || '#ffffff';
      ctx.fillText(ft.text, 0, 0);
      ctx.restore();
    }
  }

  function renderFrame(dtFrames) {
    const W = RENDER_CONSTANTS.STAGE_W;
    const H = RENDER_CONSTANTS.STAGE_H;
    const gY = RENDER_CONSTANTS.GROUND_Y;

    updateCamera(dtFrames);
    ctx.clearRect(0, 0, W, H);
    drawBackground();

    let shakeX = 0;
    let shakeY = 0;
    if (shakeState.frames > 0 && shakeState.maxFrames > 0) {
      const k = shakeState.frames / shakeState.maxFrames;
      const p = shakeState.power * k;
      shakeX = (Math.random() * 2 - 1) * p;
      shakeY = (Math.random() * 2 - 1) * p;
    }

    ctx.save();
    ctx.translate(W * 0.5 + shakeX, gY + shakeY);
    ctx.scale(cam.scale, cam.scale);
    ctx.translate(-cam.x, -gY);

    drawFloorAndBorders();
    drawTurnMarker();
    drawActionRange(dtFrames);
    drawHologram();

    if (state) {
      const pX = getMechX('player');
      const eX = getMechX('enemy');
      const pY = gY + getMechYOffset('player');
      const eY = gY + getMechYOffset('enemy');

      for (const side of ['enemy', 'player']) {
        const m = state[side];
        if (!m) { continue; }
        const anim = mechAnim[side];
        const x = side === 'player' ? pX : eX;
        const y = side === 'player' ? pY : eY;
        const otherX = side === 'player' ? eX : pX;
        const facing = anim.durF > 0 ? anim.facing : (x <= otherX ? 1 : -1);
        const hpRatio = m.hpMax > 0 ? m.hp / m.hpMax : 1;
        const heatRatio = m.heatMax > 0 ? m.heat / m.heatMax : 0;

        drawMechAt(ctx, m.mech || m, x, y, {
          facing,
          timeFrames: frameClock,
          breathing: renderOptions.breathing,
          walking: anim.durF > 0 && anim.type === 'walk',
          jumping: anim.durF > 0 && anim.type === 'jump',
          damaged: hpRatio <= ANIM.DAMAGED_EFFECT_HP_RATIO,
          overheated: heatRatio >= ANIM.OVERHEAT_EFFECT_RATIO,
          shutdown: Boolean(m.shutdown || m.hp <= 0),
          droneActive: m.drone ? m.drone.active !== false : false,
          targetGlow: Boolean(targetGlow[side]),
          shadowImg,
        });
      }
    }

    drawProjectilesAndEffects(dtFrames);
    drawFloatTexts(dtFrames);
    ctx.restore();
  }

  function loop(nowMs) {
    if (!lastTickMs) { lastTickMs = nowMs; }
    const dtMs = Math.min(80, Math.max(0, nowMs - lastTickMs));
    lastTickMs = nowMs;
    const dtFrames = dtMs / RENDER_CONSTANTS.FRAME_MS;
    frameClock += dtFrames;
    renderFrame(dtFrames);
    rafId = requestAnimationFrame(loop);
  }

  return {
    setArena: loadArenaAssets,
    setState: (s) => { state = s; },
    setOptions: (opts = {}) => {
      if (typeof opts.breathing === 'boolean') { renderOptions.breathing = opts.breathing; }
      if (typeof opts.particles === 'number') { renderOptions.particles = opts.particles; }
    },
    setHoverCell: (c) => { hoverCell = c; },
    setHighlight: (cells, color = 'green', mode = 'move') => {
      highlight = { cells: Array.isArray(cells) ? cells : [], color, mode };
    },
    clearHighlight: () => { highlight = { cells: [], color: 'green', mode: 'move' }; },
    setHologram: (side, cell) => {
      hologram = { side: side || null, cell: typeof cell === 'number' ? cell : null };
    },
    setTargetGlow: (side, active) => {
      if (side === 'player' || side === 'enemy') {
        targetGlow[side] = Boolean(active);
      }
    },
    setFinishDarkness: (ratio) => {
      finishDarkness = Math.max(0, Math.min(1, Number(ratio) || 0));
    },
    shake: (power = 8, frames = 12) => {
      shakeState.power = power;
      shakeState.frames = frames;
      shakeState.maxFrames = frames;
    },
    setZoom: (mode) => { zoomMode = mode; },
    zoomIn: () => { zoomMode = zoomMode === 'out' ? 'auto' : 'in'; return zoomMode; },
    zoomOut: () => { zoomMode = zoomMode === 'in' ? 'auto' : 'out'; return zoomMode; },
    getZoomMode: () => zoomMode,
    getCellX: cellToX,
    getGroundY: () => RENDER_CONSTANTS.GROUND_Y,
    screenToCell: (clientX) => {
      const rect = canvas.getBoundingClientRect();
      if (!rect.width) { return null; }
      const stageX = ((clientX - rect.left) / rect.width) * RENDER_CONSTANTS.STAGE_W;
      const worldX = cam.x + (stageX - RENDER_CONSTANTS.STAGE_W * 0.5) / cam.scale;
      const cell = Math.floor(worldX / RENDER_CONSTANTS.CELL_PX);
      return cell >= 0 && cell < RENDER_CONSTANTS.CELL_COUNT ? cell : null;
    },
    setMechMotion: (side, motion) => {
      const a = mechAnim[side];
      if (!a) { return; }
      if (!motion || motion.type === 'idle') { a.durF = 0; return; }
      a.fromX = cellToX(motion.fromCell);
      a.toX = cellToX(motion.toCell);
      a.startF = frameClock;
      a.durF = motion.frames || 18;
      a.type = motion.type || 'walk';
      a.arcH = motion.arcHeight || 0;
      a.facing = motion.toCell >= motion.fromCell ? 1 : -1;
    },
    setMechFacing: (side, dir) => {
      if (mechAnim[side]) { mechAnim[side].facing = dir >= 0 ? 1 : -1; }
    },
    spawnEffect: async (name, x, y, opts = {}) => {
      if (renderOptions.particles <= 0) { return; }
      try {
        const res = await Assets.loadEffect(name);
        const frames = Array.isArray(res) ? res : res?.images;
        if (frames && frames.length) {
          const pScale = renderOptions.particles === 1 ? 0.72 : (renderOptions.particles === 2 ? 0.88 : 1);
          effects.push({
            frames,
            x,
            y,
            scale: (opts.scale || 1) * pScale,
            fpsScale: opts.fpsScale || 1,
            age: 0,
          });
        }
      } catch {}
    },
    spawnProjectile: (opts = {}) => {
      projectiles.push({
        fromX: opts.fromX ?? 0,
        fromY: opts.fromY ?? RENDER_CONSTANTS.GROUND_Y - 80,
        toX: opts.toX ?? 0,
        toY: opts.toY ?? RENDER_CONSTANTS.GROUND_Y - 80,
        frames: opts.frames || 10,
        color: opts.color || '#ffba42',
        kind: opts.kind || 'shot',
        radius: opts.radius || 7,
        width: opts.width || 6,
        arc: opts.arc || 0,
        age: 0,
      });
    },
    spawnFloatText: (x, y, text, color = '#ffffff', yOffset = ANIM.FLYING_NUMBER_Y_ADDON) => {
      floatTexts.push({
        x,
        y: y + yOffset,
        text: String(text),
        color,
        vy: ANIM.FLYING_NUMBER_INIT_Y_SPEED,
        phase: 'bounce',
        age: 0,
        holdAge: 0,
        scaleY: 1,
        alpha: 1,
      });
    },
    renderOnce: () => renderFrame(0),
    start: () => {
      if (rafId !== null) { return; }
      lastTickMs = performance.now();
      rafId = requestAnimationFrame(loop);
    },
    stop: () => {
      if (rafId !== null) { cancelAnimationFrame(rafId); rafId = null; }
    },
    destroy: () => {
      if (rafId !== null) { cancelAnimationFrame(rafId); rafId = null; }
    },
  };
}
