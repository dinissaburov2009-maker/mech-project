# Morning campaign regressions (2026-12-28)

Base 75027f3c… (R14 final evidence, no owner save). Local source-only review, no new APK or live server.

## Starting balance and original early reward evidence

Two independent owner-supplied visual sources show **130 tokens**, at the first post-tutorial nickname transition to Dry Lands main mission 3, not at level 1:
- JIYOON [2022 30 Days Challenge Part 1](https://youtu.be/T2-E7N-Vzws), 04:27: new name selected, first DL3 map shows 4,000G, 130T, level3 46.7% XP.
- dwightx [2025 10 Day Challenge 1/10](https://youtu.be/5CQRzA8JHq0), 04:52: same 4,000G, 130T, level3 46.7% on first DL3 map post-nickname.
Before this native tutorial hides tokens; Lv2/3 original local `BMTutorialManager.calcLevelUp` gives 1,500G each only, confirmed by original video. Thus not a blanket 130T allocation for existing guests. Dot67 owns verified exact fresh-tutorial transition/guest startup and is informed; do not retroactively grant to existing progress.

JIYOON 2022 at 04:45 (DL3 Normal) actual Buggy 40G/10XP, at 04:48 floating structure +25G, 05:16 mech +100G and left total240G/40XP, at 05:36 pile XP222 and left 595G/277XP, 05:38 mission-complete ledger1100G/499XP. Captured current preview 1000G/500XP. dwightx 2025 04:54 first DL3 final ledger1653G/499XP, gold multiplier/event likely differs; not the same payout table. Owner-supplied 2022 OD5 Insane confirms +75G per structure (see original evidence CSV). 25/50/75 by difficulty is a supported local estimate, not universal exact server formula. Original native local `destroyMapObject` only handles crates and structures, tutorial gold pile and battle rewards are in separate tutorial branches; post-tutorial local path does not allocate core rewards on-map. Keep final payout authority distinct from presentation to avoid double-grant.

## XP display fix

Native `BMScreenTopBar.refreshXPBarHandler` redraws old level interval before incrementing visible level, hence ratio can exceed 1 and text temporarily 101% or larger. At a degenerate interval it can be NaN. Independent post-build `scripts/fix_campaign_hud.py` relocates only the native ratio calculation into a branch-safe bytecode tail, applies finite 0–1 guard (NaN/negative->0, positive overflow->1), retains exact original text renderer, fill, max-level branches, and original level/XP/reward logic. No data changes. Source and exact compiled AVM2 guard tests 40,010 finite/nonfinite inputs; 81 prior build checks PASS. Exact current normal SWF SHA256 9a9cc663e9d58772a1c9e22663deea630a6665635fa1b324391cf2ba7b7457dc. Android level crossing not yet proven. Dot67 can integrate the post-build script and test after his native admin compile without changing shared opcodes.
