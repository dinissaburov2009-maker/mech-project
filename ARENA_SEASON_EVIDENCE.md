# Local weekly Arena season (display + records only)

## Original evidence
- Native `BMScreenLadderSeasonInfo.showStructureAndRules` hardcodes 7 days, and localized `ladderSeasonInfo_rulesInfo` names highest achieved rank. This supports season duration and best-rank tracking. There is no captured season-end reward transaction, rank-reset formula or loot table.
- Dec25 physical original lobby observation at roughly 17:41 UTC+5 showed 12:14:52 left, near Saturday 00:00 UTC. That is one observed endpoint, not proof of universal server cadence.
- `reports/capture.zip` initial `seasonEndRewardsData` and captured `gachaMachinesData`:

| Rank threshold | Group | Native gacha ID | Box visual ID |
|---:|---|---:|---:|
|25|Group 1|500|100|
|20|Group 2|501|101|
|15|Group 3|502|102|
|12|Group 6|506|106|
|10|Group 4|503|103|
|7|Group 7|507|107|
|5|Group 5|504|104|
|3|Group 9|508|108|
|1|Group 8|505|105|

Every machine is not in shop, zero price. Native `BMShopManager.getBoxGrpForVisualID` includes visuals 100..108 and displays authored `mcItemBox_` + ID and reflection. Native `BMLadderSeasonEndRewardView` looks up actual machine image ID, glow and marker; no invented asset. Contents/odds unverified, so no boxes are granted/unlocked/claimed. Clan and ranking-list top-player prizes are not activated in a local simulation.

## Explicit local policy, not server emulation
Local Saturday 00:00 UTC seven-day cycle, account's local clock. First observed current rank is baseline; no retroactive invented seasons. Persisted `mechLocalArena.season` has version, start, deadline, highestProgress, and 12 most recent observed closed seasons. Rank reflects actual saved local progress, including ADMIN rank changes; no reward authority. Preserve the active rank, high-water history and all existing payout/exit paths. One archive on forward rollover, no duplicate on repeated tick or clock rollback, no fabricated missed-week records. An unfinished match crossing boundary is attributed to local completion time; only ranked noncancel settlement updates season inside existing state rollback transaction. League is local lifetime standings, not a purported official weekly leaderboard, with genuine season countdown beside it. Prize list labels reference, rules popup explicit, previous closed best rank available; reopen reference list for fresh marker if it spans rollover. No grant, payments, network or auto format rotation.

## Runtime gate (not yet run here)
Open Arena and League, confirm decreasing countdown, mobile bitmap visible, native scrolling reference boxes and highlighted threshold; click local rules, confirm no grant; check rank/coins/inventory unchanged. Disposable local profile near deadline: rollover once despite repeated opens/ticks/restart; rank stable, last recorded highest visible; missed time and clock rollback cannot duplicate. Test ranked loss/win/cancel and ordinary campaign/raid unaffected. Static SWF tests verify native scroller/timer untouched and local UI routing.
