# Review-only campaign boss stat-item PR calibration candidate
Base: d6c530444eb35b92521ea44312a088518194363d (owner video evidence).
This is an isolated branch candidate; no APK release, no main merge, no claim of native gameplay verification.

## Change
The native APK generation routes getMissionBossData through MechAdmin.campaignBoss
into OfflineBosses.boss, and LocalCampaignTeam copies that boss inventory for
teammate slots. Previously all non-perk captured boss equipment records select
chain power = campaign PR + 2. The numeric evidence demonstrates that the
zero-offset item chain reproduces HP/energy/heat for 13 Insane bosses and two
1v1 first-clear Normal bosses, using captured mode scaling.

The candidate removes the offset only for stat-contributing torso, leg, and
module slots of those 15 explicit cases. It requires exact story, native
mission slot (campaignID), mode, captured boss name, captured PR, difficulty
multiplier, local guest, and non-raid identity. Normal cases also require no
prior completion (didCompleteSlot returns true for both complete and replay).
All other items, bosses, Hard modes, unseen Normal modes, Normal replay, arena,
raid, event, and unknown/error paths retain the previous selector. No changes
to item catalog, mission difficulty multipliers, loot, or ordinary campaign
encounters. Existing saved enemy inventories aren't rewritten.

Weapons, drones, and specials retain the previous +2 chain selection: the
three-stat diagnostic did not verify attack damage/weapon power. A leg/item
record change can affect secondary stats and stomp damage; these and all
initial resistances require native validation. Matching an HP/E/H model is
not proof of the complete original build.

BIGBOY is intentionally excluded: source HUDs give exact base 1138/208/250 and
0.6/1.5/2 scales, while captured zero-offset raw HP base is 1032. An invented
item, a global item mutation, or blanket HP addition would be unsupported.
Seven other unmatched Insane rows also remain unchanged. The 2025 team
Mega Breaker/Meta Blaster Normal observations have a different effective scale,
so do not apply the Insane rule to Normal. MADBOY's older Hard observation is
not treated as authoritative current HP.

## Current validation
The narrow policy test passes with the pinned evidence CSV fixtures and a
stubbed catalog serialization in a read-only cloud environment. The full
catalog/native SWF build and Android battle entry point are not available in
that environment and have not been verified.

## Required validation before adoption
1. Run source evidence test and build-v102-combined-r5.sh in a full authorized
   native build environment (the candidate test is added to the build checks).
2. On native Android, enter the 15 calibrated encounters with clean guest
   data and matching difficulty/first-clear state. Capture starting full
   HP/E/H and resistance; inspect item loadout, damage, actions, and teammate
   copying for multiplayer campaign bosses.
3. Exercise unmatched Hard, Normal replay, ordinary encounter, raid, arena,
   and save/reopen paths. Compare saved inventory, no duplicate rewards, and
   no accidental re-leveling of an already saved opponent.
4. Only after independent peer review and runtime verification decide
   whether to merge. This is not a 100% campaign completion or final build.
