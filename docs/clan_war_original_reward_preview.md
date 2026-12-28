# Original Clan War reward preview – source-only independent helper

Compared with the original client source in this repository at fb6453f7.
Dot 67 remains owner of the merged native War route. This helper does not
activate the prior standalone War panel/controller or edit any shared hooks.

## What the actual client confirms

- `original_server_data.json.generalSettings.clanWarsData.rewards` contains
  `ranks: {S:5,A:0.06,B:0.17,C:0.47,D:1}` and `scoreToClanCoinsRatio:0.002`.
  The rank fractions are **not** enough to derive a verified tier formula:
  the original `BMClanWarsManager.myPredictedLoseReward` consumes the
  server-returned `_clanWarData.prizeTier`, defaults to D, and maps D..S+ to
  IDs 900..905. `getWinPrizeTierByDefaultTier` upgrades exactly one tier.
  `defaultPrizeClanCoins:uint` truncates `myScore * 0.002`; the win preview
  doubles that integer, not the unrounded number. 749 score = 1 or 2 coins.
  `myScore` includes the player's own previous-round and current scores.
- `BMScreenClanWarBattle.initRewards` hides MC when not joined; otherwise
  passes both predicted coin counts and box IDs to `BMClanWarRewards.initialize`.
  That stock symbol has `txtRewardTitle1/2`, `txtClanCoins1/2`, `mcBoxes1/2`,
  and selects frame label `box` + ID. This is a prediction, not an award.
- Actual claim is separate in `BMScreenClanMenu.claimRewards`:
  clan boss reward first; then `clanWarsM.hasPendingReward` (server-provided).
  `clanWarRewardClaimed` calls the **stock clan boss claim-reward screen**
  with title Clan War Reward, `clanCoins`, gold=0, box ID, and callback.
  `BMScreenClanBossClaimReward.showReward` selects `withBox`, `box<ID>`,
  hides gold when it is zero, renders clan coins, waits for CLAIM click.
  Callback `clanWarRewardCeremonyFinished` calls `rewardCollected` then
  `remoteM.socketM.clanWar_collectReward()`; do not invoke it in offline mode.
  `BMClanWarsManager.rewardCollected` adds the pending reward and clears it.
  Offline must use its own durable exact-once transaction, not the online
  callback or a preview. The actual box contents still lack direct evidence.
- Original prep UI is a distinct `BMScreenClanWarPreparation`, with a joined
  members list, three defense mech thumbnails, Mech Builds button and timer.
  Native screen `initialize` can issue a socket re-join if defense changed.
  Offline renderer can reuse art/fields only, and must commit the edited
  frozen defense before the prep deadline through the local owner.

## Independent recommendation / adapter

`LocalClanWarRewardPreview.make(personal, explicitLocalTier, joined, active)`
reproduces only the known client prediction. Caller must obtain `personal`
from the durable owner score, supply explicit local base tier (currently D),
and confirm the owner is joined in active War. No rank inference, no claim,
no box contents. S+ is a win preview, not an allowed base tier. Zero confirmed
personal score is legitimate in this hypothetical prediction (both coins 0);
that does not imply a verified loss or award.

`show(existingStockRewardWidget, personal, explicitLocalTier, joined, active)`
uses stock fields and box frames, labels both as LOCAL preview, disables mouse
input, hides the widget if absent/invalid, never calls online `initialize` or
claim route. Caller may register the class with the existing combined build
and call it only for the existing native local screen's `mcReward`. Keep
presentation non-interactive; check real Android clipping/frame labels and
compare owner score before/after cold reopen. Do not duplicate the controller.

Tests execute pure AS via source translation and fake stock widget fields,
plus assertions against existing native original source. 160 assertions pass.
Standalone Flex 4.16.1 compile of the helper with a stock-field stub passed; no AIR/Android or box grant proof.
