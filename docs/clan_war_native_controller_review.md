# Local Clan War native-controller candidate (disabled)

Parent 52a7d079b403e21a7586ce7281a41c537db9938f. Three new source/test files.
No edits to shared native hook, Arena/Titan/Clan shell or actual APK.
`LocalClanWarLocalRoster` builds four explicitly local NPC ally squads and
five explicitly local NPC defender squads, plus the actual owner team.
They are local simulation participants only, NOT real clan members or live
rankings. Existing audited `LocalArenaBots.choose(dm,slot,seed,progress,level)`
is injected by the native owner; current merged meta implementation remains
authoritative. Bounded deterministic candidate choices; no duplicates based
on actual IDs (not cosmetic paint or team order), aggregate cap matching
and fail-closed when no compatible set. Conservative default tier D is
explicit local choice, never the original true clan rank. No NPC battle
scores generated here.

`LocalClanWarNativeController.ENABLED=false`, separate owner/token/ticket
and native battle proof. UI/controller integration owner:

1. Verify main menu, local clan, tutorial finished, no active campaign,
   ranked Arena, ghost, replay, weekly Raid or Titan/pending activity.
   Generate a local NPC war registration explicitly if the user chooses
   LOCAL WAR. Normal Clan roster/milestones untouched. Bind actual roster
   and epoch through LocalClanWarCycle/Store, never online manager.
2. On confirmed target select, call reserve(dm, clanID, target, now,
   independentlyVerifiedIdle). Owner current eligible offense rebuilt
   from actual inventory against frozen defense; persisted War reservation
   before native start. Native common driver then starts regular/mech
   local 3v3 (no real clan-war socket) using existing 3-mech control logic.
3. At native team-count hook, nativeTeamCount returns 3 for exact
   starting owner, otherwise 0 -> original/Arena route.
   At native computer inventory generator, prepareOpponent requires
   same owner, regular/mech, LOCAL_OPPONENT_ID, 1..3 and stages the exact
   scratch enemy inventory (only local opponent, idempotent per-slot).
   On native full battle screen after all 6 mechBattleDatas initialized,
   startProof creates private in-memory proof marker, before first player
   or enemy action. Do not initialize a ranked Arena reservation or
   ordinary ranked result hook.
4. Native saveGuestData PREFIX route before raw writes:
   beforeNativeSave only returns true while explicit War owns that dm,
   restores captured profile counters, then caller suppresses ordinary
   native save for this owned War. Separate War durable store root is
   the only write. Owner must ensure actual inventory/base/Arena/Clan
   unrelated keys are unchanged. Standard native zero-prize visual
   settlement after settle(dm,screen,nativeResult,now) returns frozen
   result, NOT another grant. If missing HP proof on a known terminal,
   consume exact attempt as unscored abandon. Same result cannot double
   commit; unknown scope stays with original path. No score/reward on
   opponent-quit without complete verified result. Actual raw profile
   mismatch blocks before score; do not silently overwrite.
5. Native UI renders LOCAL WAR result score with zero gold, XP, tokens,
   clan coins and no box. After actual native cleanBattle, release the
   owned War route before allowing normal saves or returning to clan.
   Cold restart or explicitly aborted pending exact ticket may consume
   it via confirmed abandonPending; no invented HP. Native start failure
   cancelStarting consumes reserved attempt; no automatic retry.
6. NPC-v-NPC engine/simulation and verified prize loot are still missing;
   retain local unpaid score/practice mode and don't present full online
   clan standings or grant unchecked boxes. No experimental user APK.

`node tests/test_clan_war_native_controller.js`: 71 source assertions using
native-shaped mocked object getters, deterministic roster and diversity,
guarded reserve -> scratch inventory -> full real-shape proof -> one
terminal transaction, zero stock result fields, preserved raw profile
and unrelated keys, repeated result no write, start/cold abandonment.
The test toggles the default-disabled flag in the translator only. Aggregate
399 checks across four suites; actual standalone Flex compile all six new
classes succeeds (harness SHA256
deed9b8975a58c914c0fc3f3ce2c0baade9343708274c391ecdedcbcc2cda2ea).
No actual AVM2/gameplay/SharedObject verification claimed.
