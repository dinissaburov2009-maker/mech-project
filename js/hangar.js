// js/hangar.js — Ангар: сборка мехов (файл 11 из 13).
// Подключается из main.js автоматически: init() один раз, onShow() при каждом входе на экран.
//
// Что умеет:
//   - 3 меха (вкладки), переименование, очистка;
//   - анимированное превью меха (render.js -> drawMechPreview);
//   - слоты: торс, ноги, 2 верхних, 4 боковых, дрон, 8 модулей, charge, hook, teleporter;
//   - инвентарь с фильтром по типу (все предметы доступны: системы покупок в исходниках нет);
//   - окно предмета: тир, уровень, статы, «Надеть» / «Применить» / «Убрать»;
//   - статы меха, вес/перегруз, ошибки и предупреждения сборки (validateMech);
//   - переключатель «Песочница» (флаг сохраняется в mech.js; пока на доступность предметов не влияет).

import * as CFG from './config.js';
import * as Mech from './mech.js';
import * as Items from './items.js';
import { drawMechPreview } from './render.js';

const $ = (id) => document.getElementById(id);
const toast = (t) => { if (window.toast) window.toast(t); };

// ---------------------------------------------------------------------------
// подписи
// ---------------------------------------------------------------------------
const SLOT_LABELS = {
  torso: 'Торс', legs: 'Ноги', top1: 'Верх 1', top2: 'Верх 2',
  side1: 'Бок 1', side2: 'Бок 2', side3: 'Бок 3', side4: 'Бок 4',
  drone: 'Дрон', charge: 'Charge', hook: 'Крюк', teleporter: 'Телепорт',
};
for (let i = 1; i <= 8; i++) SLOT_LABELS['module' + i] = 'Мод ' + i;

const STAT_LABELS = {
  health: 'HP', eneCap: 'Энергия', eneReg: 'Реген. энергии', heaCap: 'Тепло', heaCol: 'Охлаждение',
  phyRes: 'Физ. сопр.', expRes: 'Взр. сопр.', eleRes: 'Эл. сопр.',
  phyDmg: 'Физ. урон', expDmg: 'Взр. урон', eleDmg: 'Эл. урон',
  heaDmg: 'Тепл. урон', eneDmg: 'Урон по энергии',
  phyResDmg: 'Сброс физ. сопр.', expResDmg: 'Сброс взр. сопр.', eleResDmg: 'Сброс эл. сопр.',
  eneCapDmg: 'Сброс ёмк. энергии', eneRegDmg: 'Сброс рег. энергии',
  heaCapDmg: 'Сброс ёмк. тепла', heaColDmg: 'Сброс охлаждения',
  push: 'Отталкивание', pull: 'Притягивание', recoil: 'Отдача', retreat: 'Отход', advance: 'Рывок',
  range: 'Дальность', walk: 'Ходьба', jump: 'Прыжок', weight: 'Вес',
  eneCost: 'Расход энергии', heaCost: 'Нагрев', uses: 'Использований', backfire: 'Откат HP',
};
const STAT_ORDER = Object.keys(STAT_LABELS);

const ELEMENT_NAMES = { PHYSICAL: 'Физический', EXPLOSIVE: 'Взрывной', ELECTRIC: 'Электрический', COMBINED: 'Комбинированный' };

// ---------------------------------------------------------------------------
// состояние экрана
// ---------------------------------------------------------------------------
const H = {
  inited: false,
  mech: 0,            // индекс меха 0..2
  slot: 'torso',      // активный слот
  type: 'TORSO',      // фильтр инвентаря
  version: 0,         // растёт при любом изменении сборки
  cache: { key: '', mech: null },
  raf: 0,
  visible: false,
  modal: null,        // { mode:'equip'|'edit', item, slot, tier, level }
};

function build() { return Mech.getMech(H.mech) || { name: '', slots: {} }; }

function fmt(v) {
  if (Array.isArray(v)) return v[0] === v[1] ? String(v[0]) : `${v[0]}–${v[1]}`;
  if (typeof v === 'number') return String(Math.round(v * 100) / 100);
  return String(v);
}

function itemImgUrl(id) {
  try { return Items.getItemImageUrl(id) || CFG.PATHS.unknownItemIcon; } catch (e) { return CFG.PATHS.unknownItemIcon; }
}

function makeImg(src, cls) {
  const img = document.createElement('img');
  img.alt = '';
  img.loading = 'lazy';
  if (cls) img.className = cls;
  img.src = src;
  img.onerror = () => {
    if (img.dataset.fb) { img.style.visibility = 'hidden'; return; }
    img.dataset.fb = '1';
    img.src = CFG.PATHS.unknownItemIcon;
  };
  return img;
}

function uiIcon(name) {
  const img = document.createElement('img');
  img.alt = '';
  img.src = CFG.urlUi(name);
  img.onerror = () => { img.style.display = 'none'; };
  return img;
}

function slotEmptyIcon(slotId) {
  const type = Mech.slotType(slotId);
  const E = CFG.EMPTY_SLOT_ICONS;
  if (type === 'TOP_WEAPON' && slotId === 'top2') return E.TOP_WEAPON_RIGHT || E.TOP_WEAPON;
  if (type === 'SIDE_WEAPON' && (slotId === 'side2' || slotId === 'side4')) return E.SIDE_WEAPON_RIGHT || E.SIDE_WEAPON;
  return E[type];
}

function injectStyle() {
  if (document.getElementById('hangar-style')) return;
  const st = document.createElement('style');
  st.id = 'hangar-style';
  st.textContent = `
    .slot .slot-label { position:absolute; left:0; right:0; bottom:0; font-size:0.6rem; text-align:center;
      background:rgba(0,0,0,0.55); color:#cfd6df; padding:1px 0; pointer-events:none; }
    .slot .slot-tier { position:absolute; top:2px; right:2px; width:10px; height:10px; border-radius:50%; border:1px solid rgba(0,0,0,0.6); }
    .hangar-tools { display:flex; gap:8px; flex-wrap:wrap; }
    .hangar-msgs { font-size:0.8rem; color:var(--muted); display:flex; flex-direction:column; gap:2px; margin-top:4px; }
    .hangar-msgs .err { color:var(--danger); }
    .hangar-msgs .warn { color:var(--accent); }
    .inventory .card .tier-badge { color:#10151c; font-weight:700; }
    .modal-meta { display:flex; flex-direction:column; gap:4px; }
  `;
  document.head.appendChild(st);
}

// ---------------------------------------------------------------------------
// мех для превью
// ---------------------------------------------------------------------------
function previewMech() {
  const b = build();
  const key = H.mech + ':' + H.version;
  if (H.cache.key === key) return H.cache.mech;
  let m = null;
  if (b.slots && b.slots.torso) {
    try { m = Mech.getBattleMech(b, { force: true }); } catch (e) { m = null; }
  }
  H.cache = { key, mech: m };
  return m;
}

function frame(ts) {
  H.raf = 0;
  if (!H.visible) return;
  const canvas = $('hangar-canvas');
  if (canvas) {
    const m = previewMech();
    try { drawMechPreview(canvas, m, { t: ts / 1000 }); } catch (e) { /* превью не критично */ }
    if (!m) {
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#9aa4b2';
      ctx.font = '20px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('Выбери торс и ноги', canvas.width / 2, canvas.height / 2);
    }
  }
  H.raf = requestAnimationFrame(frame);
}

function startLoop() {
  H.visible = true;
  if (!H.raf) H.raf = requestAnimationFrame(frame);
}

function stopLoop() {
  H.visible = false;
  if (H.raf) { cancelAnimationFrame(H.raf); H.raf = 0; }
}

// ---------------------------------------------------------------------------
// отрисовка частей экрана
// ---------------------------------------------------------------------------
function changed() {
  H.version++;
  renderAll();
}

function renderTabs() {
  const tabs = $('mech-tabs');
  if (!tabs) return;
  tabs.innerHTML = '';
  for (let i = 0; i < Mech.getMechCount(); i++) {
    const b = Mech.getMech(i) || {};
    const t = document.createElement('button');
    t.type = 'button';
    t.className = 'tab' + (i === H.mech ? ' active' : '');
    t.dataset.mech = String(i);
    t.textContent = b.name || `Мех ${i + 1}`;
    tabs.appendChild(t);
  }
}

function renderTools() {
  let box = $('hangar-tools');
  const side = document.querySelector('.hangar-side');
  if (!side) return;
  if (!box) {
    box = document.createElement('div');
    box.id = 'hangar-tools';
    box.className = 'hangar-tools';
    side.insertBefore(box, side.firstChild);
    const rename = document.createElement('button');
    rename.type = 'button'; rename.className = 'btn btn-small'; rename.textContent = 'Переименовать';
    rename.onclick = () => {
      const cur = build().name || `Мех ${H.mech + 1}`;
      const name = window.prompt('Название меха', cur);
      if (name == null) return;
      Mech.renameMech(H.mech, name.trim().slice(0, 24) || cur);
      renderTabs();
    };
    const clear = document.createElement('button');
    clear.type = 'button'; clear.className = 'btn btn-small'; clear.textContent = 'Очистить мех';
    clear.onclick = () => {
      if (!window.confirm('Снять все предметы с этого меха?')) return;
      Mech.clearMech(H.mech);
      H.slot = 'torso'; H.type = 'TORSO';
      changed();
    };
    box.append(rename, clear);
  }
}

function renderSlots() {
  const box = $('hangar-slots');
  if (!box) return;
  const b = build();
  box.innerHTML = '';
  for (const def of Mech.SLOT_DEFS) {
    const ref = b.slots && b.slots[def.id];
    const el = document.createElement('div');
    el.className = 'slot ' + (ref ? 'filled' : 'empty') + (def.id === H.slot ? ' active' : '');
    el.dataset.slot = def.id;
    if (ref) {
      el.appendChild(makeImg(itemImgUrl(ref.id)));
      const dot = document.createElement('span');
      dot.className = 'slot-tier';
      dot.style.background = CFG.TIER_COLORS[ref.tier] || '#999';
      el.appendChild(dot);
    } else {
      el.appendChild(uiIcon(slotEmptyIcon(def.id) || 'icon_unknownItem'));
    }
    const lab = document.createElement('span');
    lab.className = 'slot-label';
    lab.textContent = SLOT_LABELS[def.id] || def.id;
    el.appendChild(lab);
    box.appendChild(el);
  }
}

function renderStats() {
  const box = $('hangar-stats');
  if (!box) return;
  const st = Mech.getMechStats(H.mech);
  box.innerHTML = '';
  if (!st) return;
  const rows = [
    ['health', 'HP', st.hp, st.hpPenalty > 0 ? 'down' : ''],
    ['energy', 'Энергия', st.energyMax],
    ['energyRegen', 'Реген. энергии', st.energyRegen],
    ['heat', 'Тепло', st.heatMax],
    ['heatCooling', 'Охлаждение', st.heatCooling],
    ['phyRes', 'Физ. сопр.', st.resist.phy],
    ['expRes', 'Взр. сопр.', st.resist.exp],
    ['eleRes', 'Эл. сопр.', st.resist.ele],
    ['walk', 'Ходьба', st.walk],
    ['jump', 'Прыжок', st.jump],
  ];
  for (const [icon, name, value, cls] of rows) {
    const row = document.createElement('div');
    row.className = 'stat-row';
    const n = document.createElement('span');
    n.className = 'stat-name';
    n.append(uiIcon(CFG.STAT_ICONS[icon] || 'icon_unknownItem'), document.createTextNode(name));
    const v = document.createElement('span');
    v.className = 'stat-value' + (cls ? ' ' + cls : '');
    v.textContent = fmt(value);
    row.append(n, v);
    box.appendChild(row);
  }
}

function renderWeight() {
  const box = $('hangar-weight');
  if (!box) return;
  const st = Mech.getMechStats(H.mech);
  const v = Mech.validateMech(H.mech);
  box.className = 'weight' + (st && st.overweight ? ' over' : (st && st.overloadKg > 0 ? ' warn' : ''));
  box.innerHTML = '';
  if (!st) return;
  const main = document.createElement('div');
  main.textContent = `Вес: ${st.weight} / ${Mech.RULES.MAX_WEIGHT} кг`;
  box.appendChild(main);
  const msgs = document.createElement('div');
  msgs.className = 'hangar-msgs';
  if (v) {
    for (const e of v.errors) {
      const d = document.createElement('div'); d.className = 'err'; d.textContent = '✕ ' + e.message; msgs.appendChild(d);
    }
    for (const w of v.warnings) {
      const d = document.createElement('div'); d.className = 'warn'; d.textContent = '! ' + w.message; msgs.appendChild(d);
    }
    if (v.ok && !v.warnings.length) {
      const d = document.createElement('div'); d.textContent = 'Мех готов к бою'; msgs.appendChild(d);
    }
  }
  box.appendChild(msgs);
}

function renderFilters() {
  const box = $('hangar-filters');
  if (!box) return;
  box.innerHTML = '';
  for (const type of CFG.ITEM_TYPES) {
    const c = document.createElement('button');
    c.type = 'button';
    c.className = 'chip' + (type === H.type ? ' active' : '');
    c.dataset.type = type;
    c.textContent = CFG.ITEM_TYPE_NAMES[type] || type;
    box.appendChild(c);
  }
}

function renderInventory() {
  const box = $('hangar-inventory');
  if (!box) return;
  box.innerHTML = '';
  const list = Mech.getItemsByType(H.type).slice().sort((a, b) => a.name.localeCompare(b.name));
  for (const it of list) {
    const tiers = Mech.itemTiers(it);
    const last = tiers[tiers.length - 1];
    const card = document.createElement('div');
    card.className = 'card';
    card.dataset.id = String(it.id);
    card.appendChild(makeImg(itemImgUrl(it.id)));
    const t = document.createElement('div');
    t.className = 'card-title';
    t.textContent = it.name;
    const badge = document.createElement('span');
    badge.className = 'tier-badge';
    badge.style.background = CFG.TIER_COLORS[last] || '#999';
    badge.textContent = (CFG.TIER_NAMES[last] || last || '').charAt(0);
    card.append(t, badge);
    box.appendChild(card);
  }
}

function renderAll() {
  renderTabs();
  renderSlots();
  renderStats();
  renderWeight();
  renderFilters();
  renderInventory();
}

// ---------------------------------------------------------------------------
// окно предмета
// ---------------------------------------------------------------------------
function modalRef() {
  const m = H.modal;
  return { id: m.item.id, tier: m.tier, level: m.level };
}

function renderModal() {
  const m = H.modal;
  if (!m) return;
  const it = m.item;
  const tiers = Mech.itemTiers(it);
  const maxLv = Mech.itemMaxLevel(it, m.tier);
  m.level = Math.max(0, Math.min(maxLv, m.level));

  $('item-modal-title').textContent = it.name;
  const img = $('item-modal-img');
  img.onerror = () => { img.onerror = null; img.src = CFG.PATHS.unknownItemIcon; };
  img.src = itemImgUrl(it.id);

  const meta = $('item-modal-meta');
  meta.innerHTML = '';
  const types = document.createElement('div');
  types.textContent = CFG.ITEM_TYPE_NAMES[it.type] || it.type;
  const el = document.createElement('div');
  el.textContent = ELEMENT_NAMES[it.element] || it.element || '';
  meta.append(types, el);

  const tbox = $('item-modal-tiers');
  tbox.innerHTML = '';
  for (const t of tiers) {
    const c = document.createElement('button');
    c.type = 'button';
    c.className = `chip t-${t}` + (t === m.tier ? ' active' : '');
    c.dataset.tier = t;
    c.textContent = CFG.TIER_NAMES[t] || t;
    tbox.appendChild(c);
  }

  const range = $('item-level-range');
  range.min = '0';
  range.max = String(maxLv);
  range.value = String(m.level);
  range.disabled = maxLv === 0;
  $('item-level-minus').disabled = m.level <= 0;
  $('item-level-plus').disabled = m.level >= maxLv;
  $('item-level-text').textContent = Mech.itemDisplayLevel(modalRef());

  const sbox = $('item-modal-stats');
  sbox.innerHTML = '';
  const stats = Mech.getItemStats(it, m.tier, m.level);
  const keys = STAT_ORDER.filter((k) => stats[k] !== undefined && stats[k] !== null && !(typeof stats[k] === 'number' && stats[k] === 0));
  for (const k of keys) {
    const row = document.createElement('div');
    row.className = 'stat-row';
    const n = document.createElement('span');
    n.className = 'stat-name';
    const iconName = CFG.STAT_ICONS[k]
      || (k === 'eneCap' ? CFG.STAT_ICONS.energy : k === 'eneReg' ? CFG.STAT_ICONS.energyRegen
        : k === 'heaCap' ? CFG.STAT_ICONS.heat : k === 'heaCol' ? CFG.STAT_ICONS.heatCooling : null);
    if (iconName) n.appendChild(uiIcon(iconName));
    n.appendChild(document.createTextNode(STAT_LABELS[k]));
    const v = document.createElement('span');
    v.className = 'stat-value';
    v.textContent = fmt(stats[k]);
    row.append(n, v);
    sbox.appendChild(row);
  }

  const act = $('item-modal-action');
  const sec = $('item-modal-secondary');
  act.textContent = m.mode === 'edit' ? 'Применить' : 'Надеть';
  sec.hidden = m.mode !== 'edit';
  sec.textContent = 'Убрать';
}

function openModal(modal) {
  H.modal = modal;
  renderModal();
  if (window.openModal) window.openModal('item-modal');
}

function closeModal() {
  H.modal = null; // index.html также закрывает окно по [data-modal-close]; H.modal при этом перезаписывается при следующем открытии
  if (window.closeModal) window.closeModal('item-modal');
}

function targetSlotFor(item) {
  const b = build();
  if (Mech.slotType(H.slot) === item.type) return H.slot;
  const free = Mech.findFreeSlot(b, item.type);
  if (free) return free;
  return Mech.slotsForType(item.type)[0];
}

function openEquipModal(item) {
  const ref = Mech.makeMaxedRef(item.id);
  openModal({ mode: 'equip', item, slot: targetSlotFor(item), tier: ref.tier, level: ref.level });
}

function openEditModal(slotId) {
  const ref = build().slots[slotId];
  if (!ref) return;
  const item = Mech.getItemById(ref.id);
  if (!item) return;
  openModal({ mode: 'edit', item, slot: slotId, tier: ref.tier, level: ref.level });
}

function bindModal() {
  const tiers = $('item-modal-tiers');
  if (tiers) {
    tiers.addEventListener('click', (e) => {
      const chip = e.target.closest('.chip');
      if (!chip || !H.modal) return;
      H.modal.tier = chip.dataset.tier;
      H.modal.level = Mech.itemMaxLevel(H.modal.item, H.modal.tier);   // при смене тира берём максимум
      renderModal();
    });
  }
  const range = $('item-level-range');
  if (range) range.addEventListener('input', () => { if (H.modal) { H.modal.level = Number(range.value) || 0; renderModal(); } });
  const minus = $('item-level-minus');
  if (minus) minus.addEventListener('click', () => { if (H.modal) { H.modal.level -= 1; renderModal(); } });
  const plus = $('item-level-plus');
  if (plus) plus.addEventListener('click', () => { if (H.modal) { H.modal.level += 1; renderModal(); } });

  const act = $('item-modal-action');
  if (act) {
    act.addEventListener('click', () => {
      const m = H.modal;
      if (!m) return;
      const res = m.mode === 'edit'
        ? Mech.updateEquipped(H.mech, m.slot, { tier: m.tier, level: m.level })
        : Mech.equip(H.mech, m.slot, modalRef());
      if (!res || !res.ok) { toast((res && res.message) || 'Нельзя надеть этот предмет'); return; }
      H.slot = m.slot;
      closeModal();
      changed();
    });
  }
  const sec = $('item-modal-secondary');
  if (sec) {
    sec.addEventListener('click', () => {
      const m = H.modal;
      if (!m) return;
      Mech.unequip(H.mech, m.slot);
      closeModal();
      changed();
    });
  }
}

// ---------------------------------------------------------------------------
// события экрана
// ---------------------------------------------------------------------------
function selectMech(i) {
  H.mech = Math.max(0, Math.min(Mech.getMechCount() - 1, i));
  try { Mech.setSelectedMech(H.mech); } catch (e) { /* ignore */ }
  H.slot = 'torso';
  H.type = 'TORSO';
  H.version++;
  renderAll();
}

function bindScreen() {
  const tabs = $('mech-tabs');
  if (tabs) {
    tabs.addEventListener('click', (e) => {
      const tab = e.target.closest('.tab');
      if (tab) selectMech(Number(tab.dataset.mech) || 0);
    });
  }
  const slots = $('hangar-slots');
  if (slots) {
    slots.addEventListener('click', (e) => {
      const el = e.target.closest('.slot');
      if (!el) return;
      const id = el.dataset.slot;
      H.slot = id;
      H.type = Mech.slotType(id) || H.type;
      renderSlots();
      renderFilters();
      renderInventory();
      if (build().slots[id]) openEditModal(id);
    });
  }
  const filters = $('hangar-filters');
  if (filters) {
    filters.addEventListener('click', (e) => {
      const chip = e.target.closest('.chip');
      if (!chip) return;
      H.type = chip.dataset.type;
      const first = Mech.slotsForType(H.type)[0];
      if (Mech.slotType(H.slot) !== H.type && first) H.slot = first;
      renderSlots();
      renderFilters();
      renderInventory();
    });
  }
  const inv = $('hangar-inventory');
  if (inv) {
    inv.addEventListener('click', (e) => {
      const card = e.target.closest('.card');
      if (!card) return;
      const item = Mech.getItemById(Number(card.dataset.id));
      if (item) openEquipModal(item);
    });
  }
  const sb = $('sandbox-toggle');
  if (sb) {
    sb.checked = Mech.isSandbox();
    sb.addEventListener('change', () => { Mech.setSandbox(sb.checked); });
  }
  window.addEventListener('screenchange', (e) => {
    const name = e && e.detail && e.detail.screen;
    if (name !== 'hangar') stopLoop();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stopLoop();
    else if (window.getScreen && window.getScreen() === 'hangar') startLoop();
  });
}

// ---------------------------------------------------------------------------
// публичный API для main.js
// ---------------------------------------------------------------------------
export function init() {
  if (H.inited) return;
  H.inited = true;
  injectStyle();
  let sel = 0;
  try { sel = Number(Mech.getSelectedMech()) || 0; } catch (e) { sel = 0; }
  H.mech = Math.max(0, Math.min(Mech.getMechCount() - 1, sel));
  bindScreen();
  bindModal();
  renderTools();
  renderAll();
}

export function onShow() {
  if (!H.inited) init();
  const sb = $('sandbox-toggle');
  if (sb) sb.checked = Mech.isSandbox();
  H.version++;
  renderAll();
  startLoop();
}

export function getCurrentMechIndex() { return H.mech; }
