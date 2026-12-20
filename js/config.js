// ============ Super Mechs Web — js/config.js (v5.0, Stage 1 Exact SWF Assets & Coords) ============
// Все настройки, пути к файлам и правила игры в одном месте.
// Источники: BMDataManager.as, BMScreenBattle.as, BMScreenBattleInterfaceTop.as,
// BMScreenBattleInterfaceBottom.as, BMScreenBattleOptions.as, BMScreenConfirmation.as,
// BMButtonBattle.as, BMAutoplayAndGameSpeedPanel.as, BMMechDrone.as, BMBattleTimerDisplay.as,
// deep_stage1_battle.txt, deep_stage2_mech_fx_bg.txt, ui_v2_extract_report.txt, fonts_report.txt.

// ---------- Paths ----------
export const PATHS = {
  itemsJson: 'data/items.json',
  itemImages: 'data/item_images/',
  itemImagesIndexOptional: 'data/item_images_index.json',
  catalog: 'sorted/catalog.json',
  uiCatalog: 'sorted/ui_catalog.json',
  backgrounds: 'sorted/backgrounds/',
  ui: 'sorted/ui/',
  uiClean: 'sorted/ui_clean/',
  uiCleanV2: 'sorted/ui_clean/v2/',
  fonts: 'sorted/fonts/',
  menuSprites: 'sorted/menu_parts/sprites/',
  menuImages: 'sorted/menu_parts/images/',
  effects: 'sorted/effects/',
  music: 'sorted/audio/music/',
  sfx: 'sorted/audio/sfx/',
  unknownItemIcon: 'sorted/ui/icon_unknownItem.png',
};

// ---------- Extracted Original SWF Fonts (sorted/fonts/) ----------
export const FONTS = {
  amcapWoff2: 'sorted/fonts/bmmClientCC__14_American_Captain_Eternal.woff2',
  amcapTtf: 'sorted/fonts/bmmClientCC__14_American_Captain_Eternal.ttf',
  openSansWoff2: 'sorted/fonts/bmmClientCC__25_Open_Sans_Semibold.woff2',
  arialBoldWoff2: 'sorted/fonts/bmmClientCC__5282_Arial_Bold.woff2',
};

// ---------- localStorage keys ----------
export const STORAGE = {
  save: 'smw_save_v1',
  settings: 'smw_settings_v1',
};

// ---------- Build rules ----------
export const BUILD = {
  MAX_WEIGHT: 1000,
  OVERLOAD: 10,
  HP_PENALTY_PER_KG: 15,
  MIN_HP_AFTER_PENALTY: 1,
  SLOTS: {
    TORSO: 1,
    LEGS: 1,
    TOP_WEAPON: 2,
    SIDE_WEAPON: 4,
    DRONE: 1,
    MODULE: 8,
    CHARGE: 1,
    HOOK: 1,
    TELEPORTER: 1,
  },
  EXCLUSIVE_RESISTS: ['phyRes', 'expRes', 'eleRes'],
  MECH_SLOTS_COUNT: 3,
};

export const MAX_ALLOWED_WEIGHT = BUILD.MAX_WEIGHT + BUILD.OVERLOAD; // 1010

// ---------- Arena & Camera (BMScreenBattle.as & deep_stage1_battle.txt) ----------
export const ARENA = {
  STAGE_WIDTH: 800,
  STAGE_HEIGHT: 480,
  GROUND_Y: 355,                             // deep_stage1_battle.txt: holder_main pos=(0, 355.0)
  BACKGROUNDS_Y: 349.45,                     // deep_stage1_battle.txt: holder_backgrounds pos=(0, 349.45)
  SIZE: 10,                                  // клетки 0..9
  CELL_COUNT: 10,
  CELL_PX: 200,                              // BMScreenBattle.FLOOR_STEP_SIZE
  START_POSITIONS: [[4, 5], [3, 6], [2, 8]],
  AP_MAX: 2,
  AP_FIRST_TURN_FIRST_PLAYER: 1,
  VIEW_SCALE_MINIMUM: 0.771,
  ZOOM_VIEW_CHANGE_FRAMES: 16,
  MOVING_MAIN_HOLDER_PER_FRAME_RATIO: 0.2,
  MOVING_MAIN_HOLDER_MIN_CHANGE_IN_PIXELS: 0.5,
  DISTANCE_FROM_MECHS_TO_SCREEN_BORDERS_RATIO: 1.7,
  ZOOM_OUT_MAIN_HOLDER_DISTANCE_FROM_BORDER: 35,
  MECH_SIZE_RATIO: 0.7,
  ACTION_RANGE_LINES_IN_STEP: 5,
  ACTION_RANGE_ALPHA_PER_FRAME: 0.25,
  ACTION_RANGE_Y_OFFSET: -9,
  STEP_NUMBER_OFFSET_Y: 14,
  DISPLAY_STEP_NUMBERS: false,               // В оригинале (скрин 6) пол без вертикальных линий и цифр
};

// ---------- Battle rules & UI metrics ----------
export const BATTLE = {
  MIN_DAMAGE_AFTER_RESIST: 1,
  MIN_DRAIN_STAT: 1,
  FORCED_COOL_AP: 1,
  MANUAL_COOL_AP: 1,
  SHUTDOWN_COOLING_MULT: 2,
  WEAPON_USES_PER_TURN: 1,
  BUTTON_SIZE: 76,
  BUTTON_SIZE_SHRINK: 61,
  BUTTON_GAP: 3.5,
  INTERFACE_HEIGHT: 90,
  INTERFACE_MOTION_RATIO: 0.3,
  DISABLED_BUTTON_Y_ADDON: 7,
  MAX_BUTTONS_IN_ROW: 10,
  MAX_BUTTONS_WITH_AUTOPILOT: 8,
  ITEM_DISTANCE_FROM_BORDER: 10,
  TURN_TIMER_SECONDS: 30,
  BAR_CUBIC_NORMAL: 3,
  BAR_CUBIC_SLOW: 12,
  SFX_VOLUME_RATIO: 0.4,
  MOBILE_TOOLTIP_HOLD_FRAMES: 5,
  TOOLTIP_X_POS: 90,
  HEAT_CRITICAL_ALERT_FRAMES: 65,
  SHUTTING_DOWN_ALERT_FRAMES: 65,
  ZOOM_OUT_BORDER_PX: 35,
};

// ---------- Mech animation & Battle timings (30 FPS) ----------
export const ANIM = {
  WALKING_FRAMES: 18,
  JUMPING_FRAMES: 30,
  BREATHING_FRAMES: 80,
  BREATHING_AMPLITUDE: 10,
  LIMP_HP_RATIO: 0.25,
  LIMP_SPEED_MULT: 0.5,
  FPS: 30,
  DRONE_OFFSET: { x: -80, y: -90 },          // BMMechDrone.as: от центра торса (mcCenter)
  DELAY_DEFAULT_FRAMES: 10,
  DELAY_FIRE_FRAMES: 35,
  DELAY_DRONE_FRAMES: 40,
  DELAY_END_TURN_FRAMES: 40,
  ENERGY_REGEN_DELAY_FRAMES: 20,
  FLYING_NUMBER_Y_ADDON: -30,
  FLYING_NUMBER_DELAY_FRAMES: 10,
  FLYING_NUMBER_INIT_Y_SPEED: -8,
  FLYING_NUMBER_Y_REDUCE_RATIO: 0.9,
  FLYING_NUMBER_Y_MIN: 0.5,
  FLYING_NUMBER_HOLD_FRAMES: 18,
  DAMAGED_EFFECT_HP_RATIO: 0.4,
  OVERHEAT_EFFECT_RATIO: 0.9,
  OVERHEAT_WARNING_RATIO_SLOW: 0.75,
  OVERHEAT_WARNING_RATIO_FAST: 1,
  FIRE_JUMP_HEIGHT: 200,
  FIRE_JUMP_JUMP_FRAMES: 20,
  FIRE_JUMP_LANDING_FRAMES: 20,
};

// Порядок слоёв меха, снизу вверх (BMMechView.as)
export const MECH_LAYERS = [
  'shadow',
  'chargeEngine',
  'side2',
  'side4',
  'top2',
  'harpoon',
  'leg2',
  'drone',
  'torso',
  'top1',
  'leg1',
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

export const TIER_ICONS = {
  common: 'icon_tier0', rare: 'icon_tier1', epic: 'icon_tier2',
  legendary: 'icon_tier3', mythical: 'icon_tier4', divine: 'icon_tier5',
};

export const MAX_LEVEL = {
  common: 10, rare: 20, epic: 30, legendary: 40, mythical: 50, divine: 1,
};

export function interpolateStat(base, max, level, maxLevel) {
  if (max === undefined || max === null) { return base; }
  if (!maxLevel) { return base; }
  const lv = Math.max(0, Math.min(level, maxLevel));
  return base + Math.round((max - base) * (lv / maxLevel));
}

// ---------- Boost / transform costs (VERIFY) ----------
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
  divine: {
    common: { relics: 2, gold: 100000 },
    rare: { relics: 3, gold: 200000 },
    epic: { relics: 4, gold: 500000 },
    legendary: { relics: 5, gold: 1000000 },
  },
};

// ---------- Item types ----------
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

// ---------- Arena Shop ----------
const TYPICAL = [0, 1, 3, 5, 7, 9, 11, 13, 15, 17, 20];
const DOUBLED = TYPICAL.map((x) => x * 2);
const NEGATIVE = TYPICAL.map((x) => -x);
const HP_ADDON = [0, 10, 30, 60, 90, 120, 150, 180, 220, 260, 300, 350];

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

export const ARENA_SHOP_MAX_LEVEL = Object.fromEntries(
  ARENA_SHOP_CATEGORIES.map((c) => [c, ARENA_SHOP[c].progression.length - 1]),
);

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

export const ARENA_SHOP_COSTS = null; // VERIFY (Этап 5)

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
export const IMAGE_ALIASES = {
  'Basic Teleporter': 'TeleporterMarkI.png',
  'Flame Battery Armor': null,
  'Energy Fortress': null,
  'Repulser': null,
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

export const MISSION_FLOORS = [1, 2, 3, 4, 5, 6, 7, 8, 9];

export const MECH_SHADOW = 'mcMechShadow';

// ---------- Music (sorted/audio/music/) ----------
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
  clockTick: 'clockTick.mp3',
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
  skipTurn: 'action_shutDown',
  skipEngineBooster: 'action_skipEngineBooster',
  specials: 'action_specials',
  stomp: 'action_stomp',
  switchMech: 'action_switchMech',
  teleport: 'action_teleport',
  walkLeft: 'action_walkLeft',
  walkRight: 'action_walkRight',
  weapons: 'action_weapons',
};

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

// ---------- Battle HUD & Arena UI asset keys (verified in sorted/ui_catalog.json) ----------
export const BATTLE_UI = {
  apPoint: 'mcActionPoint_111',
  barFill: 'mcBarFill_19',
  resistanceFlag: 'screenBattleInterfaceTop_resistanceFlag',
  clockNumber: 'clockNumber_151',
  rangeLine: 'mcActionRangeLine',
  rangeBorder: 'mcActionRangeBorder',
  moveArrow: 'mcActionMoveArrow',
  teleportArrow: 'mcActionTeleportArrow',
  guideArrow: 'mcGuideArrowHollow',
  zoomIn: 'interface_zoomIn',
  zoomOut: 'interface_zoomOut',
  quit: 'interface_quit',
  options: 'interface_options',
  pause: 'interface_pause',
  play: 'interface_play',
  minus: 'interface_minus',
  plus: 'interface_plus',
  cancel: 'interface_cancel',
  topBtnBg: 'BMButton_pictureI',
  topBtnQuitBg: 'BMButton_pictureC',
  blankButton: 'mcBlankBattleButton',
  autopilotOn: 'BMUserAutopilotOnButton',
  autopilotOff: 'BMUserAutopilotOffButton',
  speed1x: 'BMGameX1SpeedButton',
  speed2x: 'BMGameX2SpeedButton',
  autoplayPanel2: 'BMAutoplayAndGameSpeedPanel2',
  clockHousing: 'mcClock',
  clockAlert: 'mcClockAlertAnim_152',
  turnOwnerBg: 'mcTurnOwnerMessageBackground_808',
  actionErrorBg: 'mcActionErrorMessageBackground_805',
  equipMarker: 'mcMechEquipmentMarker',
  noAmmo: 'mcMechEquipmentNotEnoughAmmo',
  tooltipBg: 'mcToolTipBackground',
  turnMarker1: 'generalLibraryExt_mcMechTurnMarker1',
  turnMarker2: 'generalLibraryExt_mcMechTurnMarker2',
  turnMarker1Alt: 'mcMechTurnMarker1',
  turnMarker2Alt: 'mcMechTurnMarker2',
  overheat: 'mcOverheat_800',
  glowOrange: 'glowOrange',
  mapBorder: 'mcMapBorder',
  stepNumberLine: 'mcStepNumberLine',
};

// ---------- Exact sub-sprites from sorted/menu_parts/ (verified on sheet_01 & sheet_02) ----------
export const BATTLE_MENU_SPRITES = {
  topCenterBezel: 'sorted/menu_parts/sprites/bmmClientCC_sprite_3720.png',
  topHudLeft: 'sorted/menu_parts/sprites/bmmClientCC_sprite_3736.png',
  topHudRight: 'sorted/menu_parts/sprites/bmmClientCC_sprite_3737.png',
  resistShieldPhy: 'sorted/menu_parts/images/bmmClientCC_3727.png',
  resistShieldExp: 'sorted/menu_parts/images/bmmClientCC_3731.png',
  resistShieldEle: 'sorted/menu_parts/images/bmmClientCC_3733.png',
  bottomTray: 'sorted/menu_parts/sprites/bmmClientCC_sprite_3805.png',
  btnUp: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5280.png',
  btnDown: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5272.png',
  btnHover: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5276.png',
  btnBlockedBg: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5284.png',
  btnActivateArrow: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5286.png',
  btnDeactivateArrow: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5288.png',
  btnBlockBullets: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5289.png',
  btnBlockHp: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5290.png',
  btnBlockEnergy: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5291.png',
  btnBlockRockets: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5292.png',
  btnBlockCross: 'sorted/menu_parts/sprites/bmmClientCC_sprite_5294.png',
  btnBlockRange: 'sorted/menu_parts/sprites/bmmClientCC_sprite_3756.png',
};

// ---------- Clean stripped UI frames from sorted/ui_clean/ ----------
export const CLEAN_UI = {
  battleTopHud: 'sorted/ui_clean/battle_top_hud_clean.png',
  battleHudLeft: 'sorted/ui_clean/battle_hud_left_clean.png',
  battleHudRight: 'sorted/ui_clean/battle_hud_right_clean.png',
  battleHudCenter: 'sorted/ui_clean/battle_hud_center_clean.png',
  battleClockHousing: 'sorted/ui_clean/battle_clock_housing_clean.png',
  battleBottom: 'sorted/ui_clean/battle_bottom_clean.png',
  battleBtnClean: 'sorted/ui_clean/battle_btn_clean.png',
  battleOptionsBg: 'sorted/ui_clean/battle_options_bg_clean.png',
  battleOptionsLines: 'sorted/ui_clean/battle_options_lines.png',
  battleTooltipClean: 'sorted/ui_clean/battle_tooltip_clean.png',
  btnPictureE: 'sorted/ui_clean/btn_pictureE_states.png',
  btnPictureC: 'sorted/ui_clean/btn_pictureC_states.png',
  btnPictureI: 'sorted/ui_clean/btn_pictureI_states.png',
  confirmationPopup: 'sorted/ui_clean/confirmation_popup_clean.png',
};

// ---------- Exact V2 Clean Assets & generalLibrary Icons (verified on sheet_06 & ui_v2_extract_report.txt) ----------
export const CLEAN_UI_V2 = {
  confirmationBg: 'sorted/ui_clean/v2/confirmation_bg_clean.png',
  battleOptionsBgOnly: 'sorted/ui_clean/v2/battle_options_bg_only.png',
  battleOptionsLines: 'sorted/ui_clean/v2/battle_options_lines_v2.png',
  battleOptionsMarker: 'sorted/ui_clean/v2/battle_options_marker.png',
  battleBottomTray: 'sorted/ui_clean/v2/battle_bottom_tray_clean.png',
  battleTopBackBridges: 'sorted/ui_clean/v2/battle_top_back_bridges.png',
  battleTopFrontFrames: 'sorted/ui_clean/v2/battle_top_front_frames.png',
  btnRegularGray: 'sorted/ui_clean/v2/btn_regular_all/02_gray.png',
  btnRegularRed: 'sorted/ui_clean/v2/btn_regular_all/03_red.png',
  btnRegularGreen: 'sorted/ui_clean/v2/btn_regular_all/04_green.png',
  btnRegularPurple: 'sorted/ui_clean/v2/btn_regular_all/05_purple.png',
  btnRegularBlue: 'sorted/ui_clean/v2/btn_regular_all/06_blue.png',
  btnRegularDarkGreen: 'sorted/ui_clean/v2/btn_regular_all/07_darkGreen.png',
  btnRegularOrange: 'sorted/ui_clean/v2/btn_regular_all/08_orange.png',
  btnPictureA: 'sorted/ui_clean/v2/btn_pictureA/01.png',
  btnPictureB: 'sorted/ui_clean/v2/btn_pictureB/01.png',
  btnPictureC: 'sorted/ui_clean/v2/btn_pictureC/01.png',
  btnPictureD: 'sorted/ui_clean/v2/btn_pictureD/01.png',
  btnPictureE: 'sorted/ui_clean/v2/btn_pictureE/01.png',
  btnPictureF: 'sorted/ui_clean/v2/btn_pictureF/01.png',
  btnPictureI: 'sorted/ui_clean/v2/btn_pictureI/01.png',
  iconCheck: 'sorted/ui_clean/v2/general_icons/interface_V.png',
  iconCancel: 'sorted/ui_clean/v2/general_icons/interface_cancel.png',
  iconMinus: 'sorted/ui_clean/v2/general_icons/interface_minus.png',
  iconPlus: 'sorted/ui_clean/v2/general_icons/interface_plus.png',
  iconOptions: 'sorted/ui_clean/v2/general_icons/interface_options.png',
  iconQuit: 'sorted/ui_clean/v2/general_icons/interface_quit.png',
  iconZoomIn: 'sorted/ui_clean/v2/general_icons/interface_zoomIn.png',
  iconZoomOut: 'sorted/ui_clean/v2/general_icons/interface_zoomOut.png',
  barFillRed: 'sorted/ui_clean/v2/battle_hud_bar_fill/02_red.png',
  barFillOrange: 'sorted/ui_clean/v2/battle_hud_bar_fill/03_orange.png',
  barFillGreen: 'sorted/ui_clean/v2/battle_hud_bar_fill/04_green.png',
  barFillBlue: 'sorted/ui_clean/v2/battle_hud_bar_fill/05_blue.png',
  barFillYellow: 'sorted/ui_clean/v2/battle_hud_bar_fill/06_yellow.png',
  barFillOrange2: 'sorted/ui_clean/v2/battle_hud_bar_fill/07_orange2.png',
  barFrame: 'sorted/ui_clean/v2/battle_hud_bar_frame/01.png',
  apDot: 'sorted/ui_clean/v2/battle_ap_dot/01.png',
  clockGray8: 'sorted/ui/clockNumber_151/32.png',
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

// ---------- Multi-frame UI assets ----------
export const MULTI_FRAME_UI = {
  mcActionPoint_111: 2,
  mcBarFill_19: 7,
  screenBattleInterfaceTop_resistanceFlag: 5,
  clockNumber_151: 32,
  mcActionRangeLine: 2,
  mcActionRangeBorder: 2,
  mcActionMoveArrow: 2,
  mcActionTeleportArrow: 3,
  mcTurnOwnerMessageBackground_808: 2,
  mcActionErrorMessageBackground_805: 12,
  mcMechEquipmentNotEnoughAmmo: 3,
  BMUserAutopilotOnButton: 4,
  BMUserAutopilotOffButton: 4,
  BMGameX1SpeedButton: 4,
  BMGameX2SpeedButton: 4,
  icon_tier0: 2, icon_tier1: 2, icon_tier2: 2, icon_tier3: 2, icon_tier4: 2, icon_tier5: 2,
};

// ---------- Start values ----------
export const START = {
  gold: 0,
  arenaCoins: 0,
  sandbox: false,
};

// ---------- URL helpers ----------
export function urlAsset(category, name, frames = 1, frame = 1) {
  const base = PATHS[category];
  if (!base) { throw new Error('Unknown asset category: ' + category); }
  return frames > 1 ? `${base}${name}/${frame}.png` : `${base}${name}.png`;
}

export const urlBackground = (name) => urlAsset('backgrounds', name);
export const urlUi = (name, frames = 1, frame = 1) => urlAsset('ui', name, frames, frame);
export const urlEffectFrame = (name, frame = 1, frames = 2) => urlAsset('effects', name, frames, frame);
export const urlMusic = (file) => `${PATHS.music}${file}`;
export const urlSfx = (file) => `${PATHS.sfx}${file}`;
export const urlItemImage = (file) => `${PATHS.itemImages}${file}`;

export const normalizeName = (s) => String(s).toLowerCase().replace(/[^a-z0-9]/g, '');
