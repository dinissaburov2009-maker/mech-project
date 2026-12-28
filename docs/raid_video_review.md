# Original raid evidence — five owner-supplied videos

Scope: visual review of all five gameplay files (640×360; 316.48 + 184.65 + 209.68 + 693.96 + 1108.08 = 2512.85 seconds, about 42 minutes). No audio or media has been copied into this repository. Independent videos corroborate rather than replace exact captured native records #467 and #468. The adjacent JSON is an observation catalog, **not an activatable native map / equipment table**.

## Sources and coverage

* [Round 1, all tiers, Hauer Horatio](https://www.youtube.com/watch?v=k2uKR1tKja0): 6 solo tier boards and scores.
* [Round 1, Tier 5, solo, JIYOON 2024](https://www.youtube.com/watch?v=bptNalCcnVU): full four encounters with HUD, annotated board and score.
* [Round 1, Tier 6, solo physical, 2023](https://www.youtube.com/watch?v=eIRdmRRCTVw): full four encounters with HUD, annotated board and score.
* [Round 7, Tier 6, 3v3 physical, 2024](https://www.youtube.com/watch?v=0zpEvuP81TI): four triple-unit encounters, all 12 individual fresh HUDs and final payout.
* [Round 5, all tiers, Hauer Horatio](https://www.youtube.com/watch?v=bGUkDAvQaK8): 6 boards; T1–3 solo, T4–5 2v2, T6 3v3. Some reward dialogs cut; exact observed frames recorded rather than guessed.

15 record entries covering 13 round/tier appearances (two extra independent confirmation clips); 9 distinct observed board geometries. One-based row-major cell IDs, gate row included where observed or inferred. Visual blocks and gate walls are **not** literal server X1/XX codes. Engine theme/slot/native opponent IDs cannot be extracted solely from HP and art. The visual family label does not override the server type (e.g. original #468 cell15 is native M1 despite tank-like artwork). All rows validated for unique, non-overlapping in-bounds cells. No approximation activated.

## Round 1 baseline, six tiers

| Tier | Board rows × cols / start | Groups (cells) | HP / energy / heat per observed unit | Result | Source seconds |
|---|---|---|---|---:|---|
| 1 | 5×5 / 23 | wheeled18, ordinary15, boss1 | 78/30/30, 184/30/24, 215/73/52 | 1300 | map17.5, HUD19.5/26.5/35, score40.2 |
| 2 | 5×7 / 32 | upper16,20; lower23,27; boss4 | upper216/108/119, lower267/59/113, boss512/197/122 | 2600 | map42.5, HUD46/52/67, score75.4 |
| 3 | 6×7 / 39 | tank15,21,32, ordinary10,12, boss18 | 335/170/147, 620/161/155, 816/146/146 | 3900 | map77.5, HUD78/90.5/110, score120.5 |
| 4 | 5×5 / 23 | tank18, ordinary12,14, boss8 | 448/150/150, 921/170/170, 714/160/250 | 4528 | map122.5, HUD123.5/135/145, score151.1 |
| 5 | 5×5 / 23 | tank18, ordinary6,10, boss8 | 740/356/304, 1376/418/322, 1998/242/516 | 5295 | map153.5, HUD154.5/165/195, score210.5; independent 2024 best5975 |
| 6 | 6×5 / 28 | tank23, ordinary12,14, boss3 | 1192/394/394, 2440/444/444, 1708/522/726 | 4327 (replay; earlier best4986) | map219, HUD221.5/230.5/272.5, score283.7; independent 2023 best6225 |

Round 1 Tier 5: annotated layout at 0–2s and live board t26, Tank t31, Debree t57, Solomon Miner t94, Base Defender Mark 5 t135. Player 4085→3941→3797→3653→3651. Three −144 self-costs verified in Overheated Heat Bomb tooltip; two further HP lost in boss fight. Verdict t182: best5975 / 10550 gold; tokens unchanged. Preview t22: 10000G +6T. Same board and HUD as the 2021 all-tier source. Do not equate 434 net HP loss with enemy damage.

Round 1 Tier 6: annotated map t0 and live t20–21, Tank t24, mechs t54/t117, boss t178. Resistances (electric, heat, physical): tank 10/10/14, mechs 14/14/42, boss 14/10/27. Player 3725→3551→3473→3397→3317. Verdict t207: best6225 / 12660 gold, no token line retained. Preview t18: 12000G+8T. Barricades remain intact at t200. The boss uses heat attacks despite physical raid title.

## Differences in Round 5 / Round 7

Round5 Tier1–3 use same observable geometry as Round1 but **different roster stats**. T1 boss 184HP instead of 215; T2 boss365 instead of512; T3 ordinary566 instead of620, boss797 instead of816, even tank energy/heat values swap (147/170 vs170/147). Consequently one universal tier HP or element multiplier is unsafe. Round5 T4 board (6×5 start28, five groups) differs from Round1 T4 (5×5, four groups). Round5 T5 board (6×7 start39, five groups) differs from Round1 (5×5, four). Round5 T6 is 7×9 start59 with nine groups (4 small wheeled, 3 tracked, 1 ordinary, 1 boss; triple units). Round7/T6 is the same 6×5 geometry as Round1/T6 but four groups ×3, not four single opponents. Exact Round7 triple stats and timestamps are in the JSON.

| Round5 Tier | map t(s) | result t(s) | observed score | gold | note |
|---|---:|---:|---:|---:|---|
| 1 | 59 | 90 | 1300 | not retained | leaderboard Tier1 |
| 2 | 92–93 | 134 | 2600 | 5275 | separate 2T at135 |
| 3 | 139–140 | 231 | 3623 | 7385 | final active HP2378/2432 |
| 4 | 237–238 | 383.4 | 5200 | 9495 | full active HP1849; **direct score**, not leaderboard subtraction |
| 5 | 388 | 586.3 | 6000 | 10550 | separate 6T at586.9 |
| 6 | 616–617 | 1090 | 6709 | no payout shown | replay-like score screen; no fresh reward inferred |

Round7 T6: all three Tank units1192 HP; each ordinary group sequentially 2440,2440,2332HP; boss group2218,1822,3046HP with different E/H/resistance. Player team's last observed HP 80/1951,1969/1969,2957/2959 (1873/6879 net lost, 27.23%); score6754 at690. Preview 12000G+8T t65 and actual +12660G/+8T through balance delta. Both 2024 and 2021 evidence confirms late team variants must not just multiply one solo enemy's HP.

## Rewards and scoring: observed, not invented

| Tier | first-clear gold | first-clear tokens | observed gold payout at +5.5% | highest observed score in supplied clips |
|---|---:|---:|---:|---:|
| 1 | 3000 | 2 | not directly confirmed | 1300 |
| 2 | 5000 | 2 | 5275 | 2600 |
| 3 | 7000 | 4 | 7385 | 3900 |
| 4 | 9000 | 4 | 9495 | 5200 |
| 5 | 10000 | 6 | 10550 | 6000 |
| 6 | 12000 | 8 | 12660 | 6754 |

Base total all six = 46,000G +26T, if every first clear achieved. Observed payout/preview pairs for T2–6 match 1.055 exactly (including separate videos). Modifier source unknown; test whether the original player's gold perk accounts for it before applying it globally. T1 3165 is a mathematical projection, NOT observed. First-clear tokens can appear in separate modal after gold; do not make reward claim reusable. Replays improve best score, not always provide a second payout; the clips do **not** establish exact repeat gold rules. Weekly leaderboard prize is separate from mission rewards. Observed leaderboard prizes include rank1 340000G/500T, rank2 300000G/400T, rank3 260000G/300T, rank4 245200G/250T in Round5 t589, but this is a snapshot, not universal prize formula or actual settlement. No live leaderboard or payout activation.

T1–4 perfect-like observed values 1300/2600/3900/5200; not official caps for every variant. T5 has 5975 with 432 self-cost and only 2 further HP lost vs Round5 6000, T6 solo best6225 vs 3v3 best6754 with 1873 net HP lost. Thus scoring is not simply remaining HP or total HP loss. BEST SCORE may show earlier run, and some values are current replay scores: Round1 T6 displays 4327 after previous4986. Round5 at t385.3 leaderboard cumulative12937 is not direct T4 score; t383.4 explicitly 5200. Avoid fitting exact formula by subtracting cuts across days. Keep direct HP-action journal, separately classify self-cost, opponent actions, complete groups, and only accept greater best score in weekly ledger. Unknown score policy remains gated. [2023 community gameplay explanation of weekly per-tier highest score](https://www.youtube.com/watch?v=QT9OZWmMHmk) is corroboration, not an official server specification.

## Next implementation decision

These are sufficient to produce a video-derived Round1 map catalog from all six boards, with explicit version/round/format/provenance, and independently compare native fixtures against it. They are **not enough to assert exact original server item-slot IDs, actual 2026 rotation, hidden scoring coefficients or weekly rank settlement**. For native activation cross-check known server capture and item database, reconstruct equipment and confirm HUD including fresh native fight stats, reject unknowns; do not silently substitute a different team's roster. Preserve prior key identity, saves, and exact #467/#468. No APK, no main merge, no server changes in this evidence branch.
