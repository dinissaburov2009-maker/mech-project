# Shop verification — Premium Account and preset mechs, 26 December 2026

Base review-only combined `bd460deeaa6e4f57bebbf68cdfcc0419407a648d` was independently built to byte-identical SWF `a6218f3299ec4359baad2cd3cd4105be763fcc3a1d547b5c02cc707520dda0dd`. Work is split with Arena/Shop maintainer Dot 67; no main or rolling release.

## Premium Account

The sanitized original capture `initial.general.premiumPackages` contains five exact records, and owner-supplied original screenshots verified by Dot 67 (Issue #2, comment 8074652315) corroborate each price and banner: 30d/1250 T (most popular), 7d/300 T (best value), 3d/140 T, 1d/50 T, 8h/22 T. Native `BMPremiumPackageData.parse` and original `BMShopManager.showPremium` supply labels, icon symbols, ordering, and information card. The local loader skipped the original online profile parser; initialise its typed vector using the original bytecode and exact capture, reusing native selection/confirmation. No real-money or ad interaction.

Native `BMShopPremiumInfoCard` and owner screenshot agree: +50% Arena coins/Gold/XP, +20% campaign HP, ad-free gameplay. Native `BMScreenMissionBaseMap.createMechDefaultStats` calculates ceil(hpMax * 1.2) after overload and excludes raid through `BMDataManager.hasHpBonus`. On new local regular campaign creation, apply same ceil to actual starting HP (solo and 2/3 rows) before native save, not to an existing damaged map; native calculates matching maximum. Native timestamp predicate `premiumAccountTime > currentTime` and `BMPremiumTimer` retained. Native guest save/load already persist premiumAccountTime. Client purchase is an in-game token-only two-field serialized transaction (tokens, expiry), with exact same native in-memory token deduction and a guarded one-time confirmation; no full-profile write/flush before validation, no inventory grant, no third-party service. Native purchase result receives server-computed absolute expiry, so stacking remaining time plus purchased duration is a reasonable **local assumption**, not verified original server extension policy. Existing native timer and event retained; Arena bonus/settlement is being implemented independently by Dot 67, no retroactive or duplicate payout. Premium does not make exclusive Legendary items drop or alter loot odds. Actual Android validation of purchase, insufficient funds, exact expiry/restart, and campaign HP still required before marking complete.

## Mechs shop

Owner's current original screenshots (game-only transcription in Issue #2 comment 8074652315) confirm nine cards in this order; the native flags useShopIconTabs/useMechsShop are both 1, but `initial.mechShopData` and full starter pack compositions do not occur in the supplied sanitized capture. Native `BMShopManager.getMechShopItemViewData` requires packageID/starterPackID and `dataM.starterPackData` to obtain actual mech structure, item IDs, colors/levels and count of Legendary items. Native buy route requires server package settlement and pending redeem. No fabricated item composition, package IDs, resale or purchase.

| Current visible original name | Tokens | Legendary badge on screenshot |
|---|---:|---:|
| Rock Demolisher | 700 | — |
| Angry Blacksmith | 950 | — |
| Lumberjack | 1450 | 2 |
| Gushing Flame | 700 | — |
| Heating Master | 1150 | 1 |
| Molten Lava | 1900 | 2 |
| Lightning Slicer | 650 | — |
| Power Shortage | 800 | — |
| Fierce Plasma | 1400 | 1 |

Additional player reports: [March 2026 red mech 700 tokens](https://community.supermechs.com/topic/12335-i-returned-to-the-game/), [2023 Molten Lava 1900, Crimson Rapture and Heating Master part references](https://community.supermechs.com/topic/6636-what-is-your-favoritedream-weaponmech-parts/). They corroborate price/presence but do not establish complete equipment. Nine-card names/order/prices are confirmed; exact loadouts/native purchase/redeem are not, so the module is not marked 100%. Need sanitized game-only mechShopData + starterPacksData (no owner profile/session data), or detailed item previews with each item and level/slot before enabling purchase.
