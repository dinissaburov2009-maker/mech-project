// ============ Super Mechs Web — js/audio.js ============
// Music player (single tracks + base/loop pairs) and SFX engine (Web Audio API + HTMLAudio fallback).
// Uses real assets from sorted/audio/music/ and sorted/audio/sfx/ defined in config.js.

import { MUSIC, SFX, STORAGE, urlMusic, urlSfx } from './config.js';

const DEFAULT_SETTINGS = {
  musicEnabled: true,
  sfxEnabled: true,
  musicVolume: MUSIC.volume ?? 0.4,
  sfxVolume: 0.55,
};

let settings = loadSettings();
let audioCtx = null;
let unlocked = false;

const sfxBuffers = new Map();       // url -> AudioBuffer
const sfxLoading = new Map();       // url -> Promise<AudioBuffer | null>
const activeHtmlSfx = new Set();    // fallback HTMLAudioElement pool

let musicEl = null;
let musicToken = 0;
let currentContext = null;          // 'menu' | 'hangar' | 'battle' | custom
let currentTrackSpec = null;        // string | { base, loop }
let lastBattleIndex = -1;
let pausedByVisibility = false;

// ---------- Settings persistence ----------
function clamp01(v) {
  const n = Number(v);
  if (Number.isNaN(n)) { return 0; }
  return Math.max(0, Math.min(1, n));
}

function loadSettings() {
  try {
    const raw = localStorage.getItem(STORAGE.settings);
    if (!raw) { return { ...DEFAULT_SETTINGS }; }
    const parsed = JSON.parse(raw);
    return {
      musicEnabled: typeof parsed.musicEnabled === 'boolean' ? parsed.musicEnabled : DEFAULT_SETTINGS.musicEnabled,
      sfxEnabled: typeof parsed.sfxEnabled === 'boolean' ? parsed.sfxEnabled : DEFAULT_SETTINGS.sfxEnabled,
      musicVolume: clamp01(parsed.musicVolume ?? DEFAULT_SETTINGS.musicVolume),
      sfxVolume: clamp01(parsed.sfxVolume ?? DEFAULT_SETTINGS.sfxVolume),
    };
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

function saveSettings() {
  try {
    localStorage.setItem(STORAGE.settings, JSON.stringify(settings));
  } catch {
    // Ignore storage quota or private-mode errors
  }
}

// ---------- Web Audio API & mobile unlock ----------
function ensureContext() {
  if (audioCtx) { return audioCtx; }
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) { return null; }
  try {
    audioCtx = new Ctx();
  } catch {
    audioCtx = null;
  }
  return audioCtx;
}

export function unlock() {
  unlocked = true;
  const ctx = ensureContext();
  if (ctx) {
    if (ctx.state === 'suspended') {
      ctx.resume().catch(() => {});
    }
    try {
      // Play silent 1-sample buffer to unlock iOS/Android WebAudio
      const buf = ctx.createBuffer(1, 1, 22050);
      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.connect(ctx.destination);
      src.start(0);
    } catch {
      // Ignore if context is not ready yet
    }
  }

  // Resume pending music if requested before user gesture
  if (settings.musicEnabled && currentTrackSpec && (!musicEl || musicEl.paused)) {
    startTrack(currentTrackSpec);
  }
}

// Pause/resume music when tab/app goes background (matches BMSoundManager.as)
if (typeof document !== 'undefined') {
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      if (musicEl && !musicEl.paused) {
        pausedByVisibility = true;
        musicEl.pause();
      }
    } else if (pausedByVisibility) {
      pausedByVisibility = false;
      if (settings.musicEnabled && musicEl && musicEl.paused) {
        musicEl.play().catch(() => {});
      }
    }
  });
}

// ---------- SFX resolution & playback ----------
function pickRandom(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

export function resolveSfxFile(keyOrFile) {
  if (!keyOrFile) { return null; }
  const raw = String(keyOrFile);

  // Direct filename (e.g. "clockTick.mp3", "-1.wav")
  if (/\.(mp3|wav|ogg)$/i.test(raw)) {
    return raw;
  }

  // Dotted or flat lookup in config.SFX (e.g. "click", "hit", "fire.laser", "explosion.big")
  const parts = raw.split('.');
  let node = SFX;
  for (let i = 0; i < parts.length; i++) {
    if (node && typeof node === 'object' && parts[i] in node) {
      node = node[parts[i]];
    } else {
      node = null;
      break;
    }
  }

  if (typeof node === 'string') { return node; }
  if (Array.isArray(node) && node.length > 0) { return pickRandom(node); }

  // Fallback for direct basename in sorted/audio/sfx/ (e.g. "godModeAngry1", "xpDing")
  return `${raw}.mp3`;
}

async function loadSfxBuffer(url) {
  if (sfxBuffers.has(url)) { return sfxBuffers.get(url); }
  if (sfxLoading.has(url)) { return sfxLoading.get(url); }

  const ctx = ensureContext();
  if (!ctx) { return null; }

  const promise = (async () => {
    try {
      const res = await fetch(url);
      if (!res.ok) { return null; }
      const arrayBuf = await res.arrayBuffer();
      const decoded = await ctx.decodeAudioData(arrayBuf);
      sfxBuffers.set(url, decoded);
      return decoded;
    } catch {
      return null;
    } finally {
      sfxLoading.delete(url);
    }
  })();

  sfxLoading.set(url, promise);
  return promise;
}

function playHtmlSfx(url, gainValue) {
  try {
    if (activeHtmlSfx.size > 12) { return; }
    const el = new Audio(url);
    el.volume = clamp01(gainValue);
    activeHtmlSfx.add(el);
    const cleanup = () => {
      activeHtmlSfx.delete(el);
      el.removeEventListener('ended', cleanup);
      el.removeEventListener('error', cleanup);
    };
    el.addEventListener('ended', cleanup);
    el.addEventListener('error', cleanup);
    el.play().catch(cleanup);
  } catch {
    // Ignore playback errors
  }
}

function playBuffer(buffer, gainValue) {
  const ctx = ensureContext();
  if (!ctx) { return false; }
  try {
    if (ctx.state === 'suspended') {
      ctx.resume().catch(() => {});
    }
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    const gain = ctx.createGain();
    gain.gain.value = clamp01(gainValue);
    src.connect(gain);
    gain.connect(ctx.destination);
    src.start(0);
    return true;
  } catch {
    return false;
  }
}

export function playSfx(keyOrFile, volumeScale = 1) {
  if (!settings.sfxEnabled) { return; }
  const file = resolveSfxFile(keyOrFile);
  if (!file) { return; }

  const url = urlSfx(file);
  const gainValue = clamp01(settings.sfxVolume * volumeScale);
  if (gainValue <= 0) { return; }

  const cached = sfxBuffers.get(url);
  if (cached) {
    if (playBuffer(cached, gainValue)) { return; }
  }

  const ctx = ensureContext();
  if (ctx && unlocked) {
    loadSfxBuffer(url).then((buf) => {
      if (buf && settings.sfxEnabled) {
        playBuffer(buf, gainValue);
      } else if (settings.sfxEnabled) {
        playHtmlSfx(url, gainValue);
      }
    });
    return;
  }

  playHtmlSfx(url, gainValue);
}

export function preloadSfx(keys = []) {
  const list = Array.isArray(keys) ? keys : [keys];
  for (const key of list) {
    const file = resolveSfxFile(key);
    if (file) {
      loadSfxBuffer(urlSfx(file));
    }
  }
}

export function preloadCommonSfx() {
  preloadSfx([
    'click',
    'step',
    'equip',
    'hit',
    'explosion.small',
    'explosion.medium',
    'explosion.big',
    'fire.bullet',
    'fire.laser',
    'fire.rocket',
    'shutDown',
    'shieldOn',
    'shieldOff',
  ]);
}

// ---------- Music player ----------
function teardownMusicElement() {
  if (!musicEl) { return; }
  try {
    musicEl.pause();
    musicEl.onended = null;
    musicEl.onerror = null;
    musicEl.removeAttribute('src');
    musicEl.load();
  } catch {
    // Ignore cleanup errors
  }
  musicEl = null;
}

function playSingleAudioFile(file, loop, onEnded) {
  const token = ++musicToken;
  teardownMusicElement();

  const el = new Audio(urlMusic(file));
  el.loop = loop;
  el.volume = clamp01(settings.musicVolume);
  el.preload = 'auto';

  if (onEnded && !loop) {
    el.onended = () => {
      if (token === musicToken && settings.musicEnabled) {
        onEnded();
      }
    };
  }
  el.onerror = () => {
    // Ignore missing/blocked track gracefully
  };

  musicEl = el;
  if (settings.musicEnabled && !pausedByVisibility) {
    el.play().catch(() => {
      // Autoplay blocked before gesture; unlock() will retry
    });
  }
}

function startTrack(spec) {
  if (!spec) { return; }
  if (typeof spec === 'string') {
    playSingleAudioFile(spec, true, null);
    return;
  }
  if (typeof spec === 'object' && spec.base && spec.loop) {
    playSingleAudioFile(spec.base, false, () => {
      playSingleAudioFile(spec.loop, true, null);
    });
  }
}

function pickBattleTrack() {
  const pool = [...MUSIC.battle, ...MUSIC.battleLoops];
  if (pool.length === 0) { return null; }
  if (pool.length === 1) { return pool[0]; }
  let idx = Math.floor(Math.random() * pool.length);
  if (idx === lastBattleIndex) {
    idx = (idx + 1) % pool.length;
  }
  lastBattleIndex = idx;
  return pool[idx];
}

export function playMusic(contextOrSpec) {
  if (!contextOrSpec) { return; }

  // Direct track file or { base, loop } object
  if (typeof contextOrSpec === 'object' || /\.(mp3|wav|ogg)$/i.test(String(contextOrSpec))) {
    currentContext = 'custom';
    currentTrackSpec = contextOrSpec;
    if (settings.musicEnabled) { startTrack(currentTrackSpec); }
    return;
  }

  const ctxName = String(contextOrSpec);
  // Do not restart menu/hangar music if already playing for the same context
  if (ctxName === currentContext && ctxName !== 'battle' && musicEl && !musicEl.paused) {
    return;
  }

  let spec = null;
  if (ctxName === 'menu') {
    spec = MUSIC.menu[0] || null;
  } else if (ctxName === 'hangar') {
    spec = MUSIC.hangar[0] || null;
  } else if (ctxName === 'battle') {
    spec = pickBattleTrack();
  }

  if (!spec) { return; }
  currentContext = ctxName;
  currentTrackSpec = spec;

  if (settings.musicEnabled) {
    startTrack(spec);
  }
}

export function stopMusic() {
  musicToken++;
  pausedByVisibility = false;
  teardownMusicElement();
}

// ---------- Controls & getters ----------
export function setMusicEnabled(enabled) {
  settings.musicEnabled = Boolean(enabled);
  saveSettings();

  if (!settings.musicEnabled) {
    stopMusic();
  } else if (currentTrackSpec) {
    startTrack(currentTrackSpec);
  } else if (currentContext) {
    playMusic(currentContext);
  }
  return settings.musicEnabled;
}

export function toggleMusic() {
  return setMusicEnabled(!settings.musicEnabled);
}

export function setSfxEnabled(enabled) {
  settings.sfxEnabled = Boolean(enabled);
  saveSettings();
  return settings.sfxEnabled;
}

export function toggleSfx() {
  return setSfxEnabled(!settings.sfxEnabled);
}

export function setMusicVolume(vol) {
  settings.musicVolume = clamp01(vol);
  saveSettings();
  if (musicEl) {
    musicEl.volume = settings.musicVolume;
  }
  return settings.musicVolume;
}

export function setSfxVolume(vol) {
  settings.sfxVolume = clamp01(vol);
  saveSettings();
  return settings.sfxVolume;
}

export function isMusicEnabled() {
  return settings.musicEnabled;
}

export function isSfxEnabled() {
  return settings.sfxEnabled;
}

export function getSettings() {
  return { ...settings };
}
