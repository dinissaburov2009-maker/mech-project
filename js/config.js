// ============ Super Mechs Web — js/config.js (v3, Stage 1 Battle Sync) ============
// Все настройки, пути к файлам и правила игры в одном месте.
// Источники: gamerules.py, arenashop.py, BMDataManager.as, BMScreenBattle.as,
// BMScreenBattleInterfaceTop.as, BMScreenBattleInterfaceBottom.as, BMButtonBattle.as,
// BMActionRange.as, BMBar.as, BMFlyingNumber.as, BMBattleTimerDisplay.as,
// BMMechView.as, BMBattleManager.as, AI_UI_ASSETS_LIST.txt, data/items.json.
// Пометка "VERIFY" = значение не подтверждено исходниками, проверять перед использованием.

// ---------- Paths ----------
export const PATHS = {
  itemsJson: 'data/items.json',
  itemImages: 'data/item_images/',              // Archimonde.png, BatteryArmor.png ...
  // OPTIONAL: файла может не быть в репозитории. Читать только через try/catch, при 404 игнорировать.
  // Точный регистр имён берётся из ключей spritesMap в data/items.json.
  itemImagesIndexOptional: 'data/item_images_index.json',
  catalog: 'sorted/catalog.json',              // внутренние имена SWF (torso1, drone12A...), для основных предметов НЕ используется
  uiCatalog: 'sorted/ui_catalog.json',         // фоны, UI, эффекты с числом кадров
  backgrounds: 'sorted/backgrounds/',
  ui: 'sorted/ui/',
  effects: 'sorted/effects/',
  music: 'sorted/audio/music/',
  sfx: 'sorted/audio/sfx/',
  unknownItemIcon: 'sorted/ui/icon_unknownItem.png', // fallback, если картинка предмета не найдена
};

// ---------- localStorage keys ----------
export const STORAGE = {
  save: 'smw_save_v1',
  settings: 'smw_settings_v1',
};

// ---------- Build rules (gamerules.py) ----------
export const BUILD = {
  MAX_WEIGHT: 1000,        // максимальный вес без перегруза
  OVERLOAD: 10,            // допустимый перегруз сверху (до 1010 включительно)
  HP_PENALTY_PER_KG: 15,   // штраф к HP за каждый кг сверх 1000
  MIN_HP_AFTER_PENALTY: 1, // если HP после штрафа < 1 — выход в бой запрещён
  SLOTS: {
    TORSO: 1,
    LEGS: 1,
    TOP_WEAPON: 2,         // top1, top2
    SIDE_WEAPON: 4,        // side1..side4
    DRONE: 1,
    MODULE: 8,             // module1..module8
    CHARGE: 1,
    HOOK: 1,
    TELEPORTER: 1,
  },
  // Резисты могут встречаться только на одном модуле меха (EXCLUSIVE_STATS)
  EXCLUSIVE_RESISTS: ['phyRes', 'expRes', 'eleRes'],
  MECH_SLOTS_COUNT: 3,     // сохранённых сборок
};

export const MAX_ALLOWED_WEIGHT = BUILD.MAX_WEIGHT + BUILD.OVERLOAD; // 1010

// ---------- Arena & Camera (BMDataManager.as, BMScreenBattle.as, BMActionRange.as) ----------
export const ARENA = {
  STAGE_WIDTH: 800,                          // BMDataManager.STAGE_WIDTH
  STAGE_HEIGHT: 480,                         // BMDataManager.STAGE_HEIGHT
  SIZE: 10,                                  // клетки 0..9
  CELL_PX: 200,                              // BMScreenBattle.FLOOR_STEP_SIZE
  START_POSITIONS: [[4, 5], [3, 6], [2, 8]], // варианты стартовых клеток (как в gamerules.py)
  AP_MAX: 2,                                 // BMScreenBattle.AP_MAX
  AP_FIRST_TURN_FIRST_PLAYER: 1,             // BMScreenBattle.AP_ONE
  VIEW_SCALE_MINIMUM: 0.771,                 // BMScreenBattle.VIEW_SCALE_MINIMUM
  ZOOM_VIEW_CHANGE_FRAMES: 16,               // BMScreenBattle.ZOOM_VIEW_CHANGE_FRAMES
  MOVING_MAIN_HOLDER_PER_FRAME_RATIO: 0.2,   // BMScreenBattle.MOVING_MAIN_HOLDER_PER_FRAME_RATIO
  MOVING_MAIN_HOLDER_MIN_CHANGE_IN_PIXELS: 0.5,
  DISTANCE_FROM_MECHS_TO_SCREEN_BORDERS_RATIO: 1.7,
  ZOOM_OUT_MAIN_HOLDER_DISTANCE_FROM_BORDER: 35,
  MECH_SIZE_RATIO: 0.7,                      // BMScreenBattle.MECH_SIZE_RATIO
  ACTION_RANGE_LINES_IN_STEP: 5,             // BMActionRange.LINES_IN_STEP
  ACTION_RANGE_ALPHA_PER_FRAME: 0.25,        // BMActionRange.ALPHA_CHANGE_PER_FRAME
  ACTION_RANGE_Y_OFFSET: -9,                 // BMScreenBattle: actionRange.y -= 9
};

// ---------- Battle rules & UI metrics (BMScreenBattleInterfaceBottom.as, BMBar.as, BMBattleTimerDisplay.as) ----------
export const BATTLE = {
  MIN_DAMAGE_AFTER_RESIST: 1,   // max(1, rolled - resist), если урон есть
  MIN_DRAIN_STAT: 1,            // Cap/Regen/Cooling Drain не опускают стат ниже 1
  FORCED_COOL_AP: 1,            // принудительное охлаждение тратит 1 AP
  MANUAL_COOL_AP: 1,            // ручной Cool Down тратит 1 AP
  SHUTDOWN_COOLING_MULT: 2,     // при полном Shutdown heat -= heatCooling * 2
  WEAPON_USES_PER_TURN: 1,      // одно оружие нельзя использовать дважды за ход
  BUTTON_SIZE: 76,              // BMScreenBattleInterfaceBottom.BUTTON_SIZE
  BUTTON_SIZE_SHRINK: 61,       // BMScreenBattleInterfaceBottom.BUTTON_SIZE_SHRINK
  BUTTON_GAP: 6,                // _loc2_ = 6 в refreshScreen()
  INTERFACE_HEIGHT: 90,         // BMScreenBattleInterfaceBottom.INTERFACE_HEIGHT
  INTERFACE_MOTION_RATIO: 0.3,  // BMScreenBattleInterfaceBottom.INTERFACE_MOTION_RATIO
  DISABLED_BUTTON_Y_ADDON: 7,   // BMScreenBattleInterfaceBottom.DISABLED_BUTTON_Y_ADDON
  MAX_BUTTONS_IN_ROW: 10,       // MAX_BUTTONS_IN_ROW_REGULAR
  MAX_BUTTONS_WITH_AUTOPILOT: 8,// MAX_BUTTONS_IN_ROW_REGULAR_WITH_AUTO_PILOT
  ITEM_DISTANCE_FROM_BORDER: 10,// ITEM_DISTANCE_FROM_BORDER
  TURN_TIMER_SECONDS: 30,       // BMBattleTimerDisplay._secondsMax
  BAR_CUBIC_NORMAL: 3,          // BMBar.CUBIC_ANIMATION_MODIFIER_IN_NORAML_SPEED
  BAR_CUBIC_SLOW: 12,           // BMBar.CUBIC_ANIMATION_MODIFIER_IN_SLOW_SPEED
  SFX_VOLUME_RATIO: 0.4,        // BMSoundManager: _loc7_ = 0.4 * param2
};

// ---------- Mech animation & Battle timings (BMMechView.as, BMScreenBattle.as, BMFlyingNumber.as) ----------
export const ANIM = {
  WALKING_FRAMES: 18,             // BMScreenBattle.MECH_WALKING_FRAMES
  JUMPING_FRAMES: 30,             // BMScreenBattle.MECH_JUMPING_FRAMES
  BREATHING_FRAMES: 80,           // BMMechView.BREATHING_FRAMES
  BREATHING_AMPLITUDE: 10,        // BMMechView.BREATHING_MOTION (px)
  LIMP_HP_RATIO: 0.25,            // BMScreenBattle.MECH_LIMP_EFFECT_HP_RATIO
  LIMP_SPEED_MULT: 0.5,           // скорость шага при хромоте
  FPS: 30,                        // frameRate="30" в BMmClientCC (SWF)
  DRONE_OFFSET: { x: -80, y: -90 },
  DELAY_DEFAULT_FRAMES: 10,       // BMScreenBattle.DELAY_NEW_ACTION_FRAMES_DEFAULT
  DELAY_FIRE_FRAMES: 35,          // BMScreenBattle.DELAY_NEW_ACTION_FRAMES_FIRE
  DELAY_DRONE_FRAMES: 40,         // BMScreenBattle.DELAY_NEW_ACTION_FRAMES_DRONE_ACTIVATED
  DELAY_END_TURN_FRAMES: 40,      // BMScreenBattle.DELAY_NEW_ACTION_FRAMES_END_TURN
  ENERGY_REGEN_DELAY_FRAMES: 20,  // BMScreenBattle.ENERGY_REGENERATION_DELAY_FRAMES
  FLYING_NUMBER_Y_ADDON: -30,     // BMScreenBattle.FLYING_NUMBER_Y_ADDON
  FLYING_NUMBER_DELAY_FRAMES: 10, // BMScreenBattle.FLYING_NUMBER_DELAY_FRAMES
  FLYING_NUMBER_INIT_Y_SPEED: -8, // BMFlyingNumber.INITIAL_Y_SPEED
  FLYING_NUMBER_Y_REDUCE_RATIO: 0.9,
  FLYING_NUMBER_Y_MIN: 0.5,
  FLYING_NUMBER_HOLD_FRAMES: 18,  // BMFlyingNumber.DELAY_FRAMES_BEFORE_ALPHA_OUT
  DAMAGED_EFFECT_HP_RATIO: 0.4,   // BMScreenBattle.DAMAGED_EFFECT_HP_RATIO
  OVERHEAT_EFFECT_RATIO: 0.9,     // BMScreenBattle.OVERHEAT_EFFECT_RATIO
  OVERHEAT_WARNING_RATIO_SLOW: 0.75, // BMScreenBattleInterfaceTop.OVERHEAT_WARNING_RATIO_SLOW
  OVERHEAT_WARNING_RATIO_FAST: 1,    // BMScreenBattleInterfaceTop.OVERHEAT_WARNING_RATIO_FAST
  FIRE_JUMP_HEIGHT: 200,          // BMMechView.FIRE_JUMP_HEIGHT
  FIRE_JUMP_JUMP_FRAMES: 20,      // BMMechView.FIRE_JUMP_JUMP_FRAMES
  FIRE_JUMP_LANDING_FRAMES: 20,   // BMMechView.FIRE_JUMP_LANDING_FRAMES
};

// Порядок слоёв меха, снизу вверх (BMMechView.as, раздел 4B)
export const MECH_LAYERS = [
  'shadow',        // mcMechShadow
  'chargeEngine',  // только при рывке
  'side2',
  'side4',
  'top2',
  'harpoon',
  'leg2',          // задняя нога
  'drone',
  'torso',
  'top1',
  'leg1',          // передняя нога
  'side1',
  'side3',
];

// ---------- Tiers ----------
export const TIERS = ['common', 'rare', 'epic', 'legendary', 'mythical', 'divine'];

export const TIER_NAMES = {
  common: 'Common', rare: 'Rare', epic: 'Epic',
  legendary: 'Legendary', mythical: 'Mythical', divine: 'Divine',
};

export const TIER_COLORS = {
  common: '#9aa4b2', rare: '#4a90e2', epic: '#a463d9',
  legendary: '#f0a030', mythical: '#e0483e', divine: '#3fd6c6',
};

// Иконки тиров: sorted/ui/icon_tier0..5 (многокадровые, 2 кадра: см. resolveUi в assets.js)
export const TIER_ICONS = {
  common: 'icon_tier0', rare: 'icon_tier1', epic: 'icon_tier2',
  legendary: 'icon_tier3', mythical: 'icon_tier4', divine: 'icon_tier5',
};

// Максимальный уровень предмета (divine — один уровень)
export const MAX_LEVEL = {
  common: 10, rare: 20, epic: 30, legendary: 40, mythical: 50, divine: 1,
};

// Интерполяция статов между базой тира и max_<тир>:
// value = base + round((max - base) * (level / maxLevel)), level 0-based (0..maxLevel)
export function interpolateStat(base, max, level, maxLevel) {
  if (max === undefined || max === null) { return base; }
  if (!maxLevel) { return base; }
  const lv = Math.max(0, Math.min(level, maxLevel));
  return base + Math.round((max - base) * (lv / maxLevel));
}

// ---------- Boost / transform costs (VERIFY: данные с вики из прошлого чата) ----------
export const COSTS = {
  boost: {
    epic_1_30: 53901,
    legendary_1_40: 190041,
    legendary_base_1_40: 238780,
    mythical_1_50: 632220,
    legendary_base_mythical_1_50: 790240,
  },
  transform: {
    common_to_rare: { items: 2, gold: 0 },
    rare_to_epic: { items: 3, gold: 0 },
    epic_to_legendary: { items: 4, gold: 50000 },
    legendary_to_mythical: { items: 5, gold: 100000 },
  },
  // VERIFY: Divine-значения не подтверждены исходниками
  divine: {
    common: { relics: 2, gold: 100000 },
    rare: { relics: 3, gold: 200000 },
    epic: { relics: 4, gold: 500000 },
    legendary: { relics: 5, gold: 1000000 },
  },
};

// ---------- Item types (как в data/items.json) ----------
export const ITEM_TYPES = [
  'TORSO', 'LEGS', 'TOP_WEAPON', 'SIDE_WEAPON', 'DRONE', 'MODULE',
  'CHARGE', 'HOOK', 'TELEPORTER',
];

export const ITEM_TYPE_NAMES = {
  TORSO: 'Торсы', LEGS: 'Ноги', TOP_WEAPON: 'Верхнее оружие',
  SIDE_WEAPON: 'Боковое оружие', DRONE: 'Дроны', MODULE: 'Модули',
  CHARGE: 'Charge', HOOK: 'Крюк', TELEPORTER: 'Телепорт',
};

export const ELEMENTS = ['PHYSICAL', 'EXPLOSIVE', 'ELECTRIC', 'COMBINED'];

// ---------- Arena Shop (arenashop.py, BMMechStatsResolver.as) ----------
const TYPICAL = [0, 1, 3, 5, 7, 9, 11, 13, 15, 17, 20];
const DOUBLED = TYPICAL.map((x) => x * 2);
const NEGATIVE = TYPICAL.map((x) => -x);
const HP_ADDON = [0, 10, 30, 60, 90, 120, 150, 180, 220, 260, 300, 350];

// progression[level] = прибавка. absolute=true: value + addon, иначе: ceil/round(value * (1 + addon / 100))
export const ARENA_SHOP = {
  energy_capacity:      { progression: TYPICAL,  absolute: false, stat: 'eneCap' },
  energy_regeneration:  { progression: TYPICAL,  absolute: false, stat: 'eneReg' },
  energy_damage:        { progression: TYPICAL,  absolute: false, stat: 'eneDmg' },
  heat_capacity:        { progression: TYPICAL,  absolute: false, stat: 'heaCap' },
  heat_cooling:         { progression: TYPICAL,  absolute: false, stat: 'heaCol' },
  heat_damage:          { progression: TYPICAL,  absolute: false, stat: 'heaDmg' },
  physical_damage:      { progression: TYPICAL,  absolute: false, stat: 'phyDmg' },
  explosive_damage:     { progression: TYPICAL,  absolute: false, stat: 'expDmg' },
  electric_damage:      { progression: TYPICAL,  absolute: false, stat: 'eleDmg' },
  physical_resistance:  { progression: DOUBLED,  absolute: false, stat: 'phyRes' },
  explosive_resistance: { progression: DOUBLED,  absolute: false, stat: 'expRes' },
  electric_resistance:  { progression: DOUBLED,  absolute: false, stat: 'eleRes' },
  total_hp:             { progression: HP_ADDON, absolute: true,  stat: 'health' },
  backfire_reduction:   { progression: NEGATIVE, absolute: false, stat: 'backfire' },
};

export const ARENA_SHOP_CATEGORIES = Object.keys(ARENA_SHOP);

// Максимальный уровень категории = длина прогрессии - 1
export const ARENA_SHOP_MAX_LEVEL = Object.fromEntries(
  ARENA_SHOP_CATEGORIES.map((c) => [c, ARENA_SHOP[c].progression.length - 1]),
);

// Ключ стата в items.json -> категория Arena Shop (STAT_TO_CATEGORY из AI_FORMULAS_REF.txt)
export const STAT_TO_SHOP_CATEGORY = {
  eneCap: 'energy_capacity',
  eneReg: 'energy_regeneration',
  eneDmg: 'energy_damage',
  heaCap: 'heat_capacity',
  heaCol: 'heat_cooling',
  heaDmg: 'heat_damage',
  phyDmg: 'physical_damage',
  expDmg: 'explosive_damage',
  eleDmg: 'electric_damage',
  phyRes: 'physical_resistance',
  expRes: 'explosive_resistance',
  eleRes: 'electric_resistance',
  health: 'total_hp',
  backfire: 'backfire_reduction',
};

// Цены улучшений Arena Shop: в AS3-клиенте приходят с сервера (BMPlayerSkillsManager.parseData).
// Поле остаётся null до добавления клиентской таблицы цен в Этапе 5.
export const ARENA_SHOP_COSTS = null; // VERIFY

// Применить бафы Arena Shop к одному стату (apply_buffs из stats.py).
// shop: { category: level }. HP по умолчанию пропускается (skipHp = true), как в buff_stats.
export function buffStatValue(statKey, value, shop, skipHp = true) {
  const category = STAT_TO_SHOP_CATEGORY[statKey];
  if (!category) { return value; }
  if (category === 'total_hp' && skipHp) { return value; }
  const data = ARENA_SHOP[category];
  const level = (shop && shop[category]) || 0;
  const addon = Math.trunc(data.progression[level] || 0);
  return data.absolute ? value + addon : Math.round(value * (1 + addon / 100));
}

// ---------- Item images ----------
// Правило: normalize(ключ spritesMap) -> точный ключ + ".png" (GitHub Pages чувствителен к регистру).
// Здесь только исключения. Строка = имя файла в data/item_images/, null = сразу fallback.
export const IMAGE_ALIASES = {
  'Basic Teleporter': 'TeleporterMarkI.png',
  'Flame Battery Armor': null,  // нет в reloaded/png -> PATHS.unknownItemIcon
  'Energy Fortress': null,      // нет в reloaded/png -> PATHS.unknownItemIcon
  'Repulser': null,             // нет в reloaded/png -> PATHS.unknownItemIcon (AdvancedRepulser.png не подтверждён)
};

// ---------- Arenas ----------
export const ARENAS = [
  { id: 1, name: 'Арена 1', background: 'Grp_background_1', floor: 'Grp_floor_1' },
  { id: 2, name: 'Арена 2', background: 'Grp_background_2', floor: 'Grp_floor_2' },
  { id: 3, name: 'Арена 3', background: 'Grp_background_3', floor: 'Grp_floor_3' },
  { id: 4, name: 'Арена 4', background: 'Grp_background_4', floor: 'Grp_floor_4' },
  { id: 5, name: 'Арена 5', background: 'Grp_background_5', floor: 'Grp_floor_5' },
  { id: 6, name: 'Арена 6', background: 'Grp_background_6', floor: 'Grp_floor_6' },
  { id: 7, name: 'Арена 7', background: 'Grp_background_7', floor: 'Grp_floor_7' },
  { id: 8, name: 'Арена 8', background: 'Grp_background_8', floor: 'Grp_floor_8' },
  { id: 9, name: 'Арена 9', background: 'Grp_background_9', floor: 'Grp_floor_9' },
];

// Полы миссий кампании: Grp_missionFloor1 ... Grp_missionFloor9 (+ Grp_missionFloor100)
export const MISSION_FLOORS = [1, 2, 3, 4, 5, 6, 7, 8, 9];

export const MECH_SHADOW = 'mcMechShadow'; // лежит в sorted/backgrounds/

// ---------- Music (sorted/audio/music/) ----------
// Пары "base + loop": сначала играет base, затем loop по кругу.
export const MUSIC = {
  menu: ['music2.mp3'],
  hangar: ['music3.mp3'],
  battle: ['music4.mp3', 'music5.mp3', 'music6.mp3', 'music7.mp3'],
  battleLoops: [
    { base: 'music8_base.mp3', loop: 'music8_loop.mp3' },
    { base: 'music9_base.mp3', loop: 'music9_loop.mp3' },
  ],
  volume: 0.4,
};

// ---------- SFX (sorted/audio/sfx/) ----------
export const SFX = {
  click: 'buttonClick.mp3',
  hover: 'buttonRollover.mp3',
  step: 'footStep.mp3',
  equip: 'itemEquipped.mp3',
  bought: 'itemBought.mp3',
  levelUp: 'levelUp.mp3',
  missionComplete: 'missionComplete.mp3',
  matchFound: 'matchFound.mp3',
  horn: ['horn1.mp3', 'horn2.mp3'],
  hit: ['getHit1.mp3', 'getHit2.mp3', 'getHit3.mp3'],
  explosion: { small: 'explosionSmall.mp3', medium: 'explosionMedium.mp3', big: 'explosionBig.mp3' },
  fire: {
    bullet: ['fireBullet1.mp3', 'fireBullet2.mp3'],
    charge: ['fireCharge1.mp3', 'fireCharge2.mp3', 'fireCharge3.mp3'],
    grenade: ['fireGrenade1.mp3'],
    laser: ['fireLaser1.mp3', 'fireLaser2.mp3', 'fireLaser3.mp3'],
    machineGun: ['fireMachineGun1.mp3', 'fireMachineGun2.mp3', 'fireMachineGun3.mp3'],
    rocket: ['fireRocket1.mp3', 'fireRocket2.mp3'],
    shotgun: ['fireShotgun1.mp3'],
    flame: ['flameThrower.mp3'],
  },
  heatBomb: 'heatBombBlast.mp3',
  charge: 'charge.mp3',
  chargeEnergy: 'chargeEnergy.mp3',
  shieldOn: 'shieldOn.mp3',
  shieldOff: 'shieldOff.mp3',
  shutDown: 'shutDown.mp3',
  droneOn: 'droneOn.mp3',
  droneOff: 'droneOff.mp3',
  droneRepair: 'droneRepair.mp3',
  teleportAppear: 'teleportAppear.mp3',
  teleportDisappear: 'teleportDisappear.mp3',
  kitUsed: 'kitUsed.mp3',
  openBox: 'openBox.mp3',
};

// ---------- Battle action icons (sorted/ui/) ----------
export const ACTION_ICONS = {
  back: 'action_back',
  cancel: 'action_cancel',
  charge: 'action_charge',
  drone: 'action_drone',
  hook: 'action_harpoon',
  jumpLeft: 'action_jumpLeft',
  jumpRight: 'action_jumpRight',
  kits: 'action_kits',
  movement: 'action_movement',
  shield: 'action_shield',
  shutDown: 'action_shutDown',
  skipTurn: 'action_shutDown',   // исправлено: action_finish* — это иконки добивания
  skipEngineBooster: 'action_skipEngineBooster',
  specials: 'action_specials',
  stomp: 'action_stomp',
  switchMech: 'action_switchMech',
  teleport: 'action_teleport',
  walkLeft: 'action_walkLeft',
  walkRight: 'action_walkRight',
  weapons: 'action_weapons',
};

// Иконки добивания (finish moves)
export const FINISH_ICONS = [
  'action_finish1', 'action_finish2', 'action_finish3', 'action_finish4',
  'action_finish5', 'action_finish6', 'action_finish7', 'action_finish8',
];

// ---------- Stat icons (sorted/ui/) ----------
export const STAT_ICONS = {
  health: 'icon_HP',
  energy: 'icon_energy',
  energyRegen: 'icon_energyRegeneration',
  heat: 'icon_heat',
  heatCooling: 'icon_heatCooling',
  range: 'icon_range',
  push: 'icon_push',
  pull: 'icon_pull',
  recoil: 'icon_pushSelf',
  retreat: 'icon_pushSelf',
  advance: 'icon_pullSelf',
  phyRes: 'icon_resist_physical',
  expRes: 'icon_resist_explosive',
  eleRes: 'icon_resist_electric',
  phyDmg: 'icon_damageType_physical',
  expDmg: 'icon_damageType_explosive',
  eleDmg: 'icon_damageType_electric',
  phyResDmg: 'icon_damageResist_physical',
  expResDmg: 'icon_damageResist_explosive',
  eleResDmg: 'icon_damageResist_electric',
  heaDmg: 'icon_damageType_explosivePlus',
  heaCapDmg: 'icon_damageHeatBase',
  heaColDmg: 'icon_damageHeatAddon',
  eneDmg: 'icon_damageType_electricPlus',
  eneCapDmg: 'icon_damageEnergyBase',
  eneRegDmg: 'icon_damageEnergyAddon',
  walk: 'icon_movement_walk',
  jump: 'icon_movement_jump',
  weight: 'icon_weight',
  uses: 'icon_uses',
  backfire: 'icon_hpCost',
  ap: 'icon_actionPoint',
  gold: 'icon_gold',
  unknownItem: 'icon_unknownItem',
};

// ---------- Battle HUD & Arena UI asset keys (BMScreenBattleInterfaceTop/Bottom.as, BMActionRange.as) ----------
// Перед загрузкой проверять наличие в sorted/ui_catalog.json через Assets.getUiCatalogEntry(name).
export const BATTLE_UI = {
  apPoint: 'mcActionPoint_111',
  barFill: 'mcBarFill_19',
  rangeLine: 'mcActionRangeLine',
  rangeBorder: 'mcActionRangeBorder',
  moveArrow: 'mcActionMoveArrow',
  teleportArrow: 'mcActionTeleportArrow',
  zoomIn: 'interface_zoomIn',
  zoomOut: 'interface_zoomOut',
  quit: 'interface_quit',
  options: 'interface_options',
  pause: 'interface_pause',
  play: 'interface_play',
  blankButton: 'mcBlankBattleButton',
  turnMarker1: 'mcMechTurnMarker1',
  turnMarker2: 'mcMechTurnMarker2',
  overheat: 'mcOverheat_800',
};

// ---------- Empty slot icons (sorted/ui/) ----------
export const EMPTY_SLOT_ICONS = {
  TORSO: 'emptyItem_torso',
  LEGS: 'emptyItem_leg',
  TOP_WEAPON: 'emptyItem_topWeaponLeft',
  TOP_WEAPON_RIGHT: 'emptyItem_topWeaponRight',
  SIDE_WEAPON: 'emptyItem_sideWeaponLeft',
  SIDE_WEAPON_RIGHT: 'emptyItem_sideWeaponRight',
  DRONE: 'emptyItem_drone',
  MODULE: 'emptyItem_module',
  CHARGE: 'emptyItem_charge',
  HOOK: 'emptyItem_harpoon',
  TELEPORTER: 'emptyItem_teleport',
};

// ---------- Multi-frame UI assets (sorted/ui/<name>/1.png ...) ----------
// Справочно: реальное число кадров читается из sorted/ui_catalog.json через assets.js.
export const MULTI_FRAME_UI = {
  mcActionPoint_111: 2,
  mcBarFill_19: 7,
  mcActionRangeLine: 2,
  mcActionRangeBorder: 2,
  mcActionMoveArrow: 2,
  mcActionTeleportArrow: 3,
  icon_tier0: 2, icon_tier1: 2, icon_tier2: 2, icon_tier3: 2, icon_tier4: 2, icon_tier5: 2,
};

// ---------- Start values ----------
export const START = {
  gold: 0,
  arenaCoins: 0,
  sandbox: false, // "Песочница": все предметы открыты
};

// ---------- URL helpers ----------
// Универсальное правило путей (ui_catalog.json):
//   frames === 1 -> sorted/<category>/<name>.png
//   frames  >  1 -> sorted/<category>/<name>/<frame>.png  (frame с 1)
// category: 'backgrounds' | 'ui' | 'effects'
export function urlAsset(category, name, frames = 1, frame = 1) {
  const base = PATHS[category];
  if (!base) { throw new Error('Unknown asset category: ' + category); }
  return frames > 1 ? `${base}${name}/${frame}.png` : `${base}${name}.png`;
}

export const urlBackground = (name) => urlAsset('backgrounds', name);
// urlUi: для однокадровых ассетов. Для многокадровых передавай frames и frame
// (число кадров бери из ui_catalog.json через assets.js).
export const urlUi = (name, frames = 1, frame = 1) => urlAsset('ui', name, frames, frame);
export const urlEffectFrame = (name, frame = 1, frames = 2) => urlAsset('effects', name, frames, frame);
export const urlMusic = (file) => `${PATHS.music}${file}`;
export const urlSfx = (file) => `${PATHS.sfx}${file}`;
export const urlItemImage = (file) => `${PATHS.itemImages}${file}`;

// Нормализация имени предмета для сопоставления с ключами spritesMap:
// без пробелов и спецсимволов, без учёта регистра.
export const normalizeName = (s) => String(s).toLowerCase().replace(/[^a-z0-9]/g, '');
