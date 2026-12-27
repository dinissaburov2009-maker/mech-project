# Additional original boss balance references (2025 and 2020)

Sources provided by owner: dwightx, [F2P episode 2](https://youtu.be/HZSWPf1TDYI) (17:59.967), [F2P episode 6](https://youtu.be/CLaEOz4bOp8) (19:59.967), WindForge, [2v2 Overlord's Den Hard](https://youtu.be/lC4cuHAgXtM) (9:10.867, 2020-07-30). Only visual streams were inspected; no owner file or raw images are published.

New clean starting boss HUDs: 3 solo Normal, 2 team Normal, 1 solo Hard, 1 historic team Hard. Together with the preceding 2025 episode and the 2024 Insane table we now have Normal/Insane for all 7 solo bosses.

## What the actual figures establish
- BIGBOY: Normal 683/125/150, Hard 1707/312/375, Insane 2276/416/500. Exactly round(1138/208/250 × 0.6/1.5/2.0) per stat. The 2025 episode 6 text overlay incorrectly says 2v2, but the boss is named BIGBOY, the map has solo STATS, title description states 1v1, and achievement confirms Hard. The captured zero-offset raw HP base is 1032, not the observed 1138 (106 difference), although E/H agree. Do not blanket-update all HP to that base.
- SABERTOOTH: observed Normal 317/102/85 and Insane 1220/392/326 exactly fit the zero-offset model at captured multipliers 0.52 and 2. SENIOR QUADS: 570/149/103 and 1840/480/332 likewise fit 0.62 and 2, both without +2. This is cross-difficulty evidence, stronger than the previous single-mode diagnostic.
- MEGA BREAKER: 2025 first-clear Normal 722/154/117, Insane 1580/336/256 (raw zero-offset candidate). The Normal tuple fits one effective multiplier roughly 0.914 in the zero-offset model, not captured 0.70. META BLASTER: Normal 636/126/119, Insane 1632/324/306, first-clear effective scale approximately 0.78 instead of captured 0.67. Both 2024 guide HUDs are substantially higher, and no selected difficulty is shown there. The first-clear vs replay distinction may matter; do not overwrite captured values based on an unproven cause.
- MADBOY Hard **2020** 2220/425/540, vs 2024 Insane 3222/566/720. The energy and heat fit a shared base; HP and physical resistance differ across years/modes. Current Hard HP cannot be declared exactly from an old video.

## Map and economy
- 2v2 OD8 at 00:44 (2020 Hard) clearly matches the previously recorded Insane team geometry: 8 rows including entrance, 9 columns, start cell 68, 2 mech groups, 2 tank groups, one boss tile, same visible crates, loot and structures. Colors differ (orange in Hard). This independently validates that board in both modes, not all campaign maps.
- Episode 2 and 6 use edited/time-skipped gameplay; many solo map views show destroyed enemies or after-battle footprints. No claim to full map coverage. 2v2 Silent Waters main 7 at 12:35 of episode 6 explicitly selects Normal and shows first-clear 5 tokens, 3,600 gold, 7,200 XP, 0–1 box, 9 fuel. Compare to the captured economy, not to the subsequent on-map partial reward animation.
- No game/APK changes. Next step: isolate exact calibrated boss stats and verify the actual native battle behavior; use the known base-model fit only where backed by evidence.
