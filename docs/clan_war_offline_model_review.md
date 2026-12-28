# Local Clan War contract and native evidence review — disabled

Base: independent Clan roster review 0a632251bfb210c9fa85403d1c239b05dadbc529.
No edits to its Clan shell, native combat hooks, Arena, Titan, Raid, production
APK or server. This is a separate source candidate, not an activated war.

## Original mechanics from existing project and native 7.628.4

The existing `original_server_data.json` general settings game configuration
contains minMembersForWar 5, numOfAttacksPerPlayer 3, 3 preparation days then
two 2-day rounds, attackerHPScorePart .25, PR-to-score multiplier 100,
itemPROffset 22, minimum XP level 50, scoreToClanCoinsRatio .002. The original
native Clan shell has 24 member capacity. No owner account data is used.
The project already stores the six stock war gacha records 900–905, not their
drop tables. Config is parsed from the existing source, not a fictional
replacement server config. These are captured game rules, not a guarantee
of future live settings.

`BMClanWarsManager.getTeamMaxScore` calculates, **for each mech**,
ceil(sum((item.powerRating + itemPROffset) * item.weight) / multiplier);
the three caps sum. Its getHighestScoreAgainstClan and getMyPreviousRoundsScore
confirm best per defender, not all allied hits summed. Native
BMScreenClanWarInspectPlayer hides the attack button once that attacker
fought the same defender in the current round; it permits selecting current
offensive builds via Mech Builds. Native BMScreenClanWarLastWar divides the
sum of both round scores by twice the opposing clan maximum for final ratios.
Manager previews D/C/B/A/S/S+ boxes 900–905 and winning prize moves up one
tier with 2x floor(personal score * ratio) coins. Default tier comes from the
server; exact selection and box contents are NOT proven.

Public corroboration (community, not official formulas):
- https://community.supermechs.com/topic/2112-explaining-the-clan-war-system/
  describes 3 signup days + 2-day rounds, survival and enemy damage matter;
  stronger opponents award more points. Individual community estimates
  do not prove the exact formula.
- https://zh.moegirl.org.cn/Super_Mechs describes the same 3/2/2 calendar,
  boxes and clan coins, and no free prize for a nonparticipant.

Hidden battle score calculation is server-dependent. The explicit local
hypothesis uses per-defender-mech cap weighted by remaining HP damage and
(.75 + .25 * attacker surviving HP fraction). No damage or quit yields zero;
loss can earn partial damage points. This is **not** an original formula
claim. The model requires all three real HP rows on both sides, not selected
mech replay status, and verifies win/loss against the appropriate destroyed
team. An alleged winner with surviving opposing mechs is rejected.
Native current local war anchor is a frozen labelled UTC epoch; exact
global weekly reset remains unknown.

## Contracts

- LocalClanWarModel: settings version validation; exact native roster
  maximum score; fixed 3-mech defense, optional actual owner offensive
  builds between attacks; all original item IDs/paint, no user item changes;
  preparation minimum level/size and native readiness guard. Two active
  rounds, 3 attacks per actor each, once per defender in each round,
  durable reservation, native player vs explicit local NPC route, and
  same-ticket terminal proof. Recorded HP evidence is re-evaluated to
  reject inconsistent saved scores; native catalog caps are rebuilt on
  load with verifyRoster. Claims never use fabricated online player IDs.
  Unobserved NPC/team combat means an offline war is unresolved, not a
  fake win. Summary requires verified non-quit battles from BOTH sides
  in both rounds before classifying a local winner. No preview for owner
  who did not actually participate. All previews claimable=false; no
  clan coins, relics, boxes, gold, tokens or Arena stats are actually
  credited. Exact stock box contents/real final war grant remain separate
  release blockers. Local default tier is explicit, never live clan rank.
- LocalClanWarNativeProof: adapt existing native bot part rows, owner
  readiness and equipped original items; exact scratch opponent row shape.
  The original BMScreenBattle.mechBattleDatas exposes six keyed data rows
  (playerID_mechID) until cleanBattle. BMMechBattleData.HP and HPMax and
  native BMMechStructure.itemType/playerItemID are directly available.
  At actual native start capture all six reference identities, HP and
  HPMax, resolve item IDs via getPlayerItemData, match exact lineup order
  including reordered 2,3,1, and verify optional earned native paint only
  for unpainted colorable local opponent parts. Duplicate item instances
  across same team rejected. Terminal requires the exact same in-memory
  owner token, screen and six data refs, stable HPMax, valid terminal
  result. HP stored in frozen lineup order, not active mech order.
  Capture before native result/cleanup. Cold restart has no native
  marker, abandon exact pending attempt (no score) rather than fabricate
  proof. Explicit local owner route only; NPC-v-NPC driver is not supplied.
- LocalClanWarCycle + LocalClanWarDurableStore: independent root key
  mechLocalClanWarV1; versioned local epoch, owner ID and one registration
  per logical week. Defense update only during preparation in same
  clan, no rerolling opponent. Monotonic time, pending old round survives
  rollover; no midwar leave/rejoin reset, even after clan name change
  (use immutable clan identity). Preserves previous closed war summary
  when next week registered. State proposals detached, revision and old
  JSON stale guard. Existing raw campaign must be idle. One synchronous
  SharedObject flush updates only war key. Failed/uncertain flush restores
  memory and quarantines, no automatic retry until cold reload. Existing
  Clan/Arena/Raid/Titan/profile/inventory/wallet remain untouched.

## Native integration gap / safe next action

Native Clan War entry uses BMScreenClanWarInspectPlayer.onBattleClicked,
sets battleMechsPerPlayer=3, then singlePlayerM.startBattle_phase1 with
BATTLE_TYPE_CLAN_WAR and a server opponent ID. Do NOT invoke this server
path as a local clan or populate online manager with fake members.
Create an explicit **LOCAL WAR** native route using the existing audited
offline 3v3 scratch-inventory and team-picker controller; non-ranked,
separate War ticket. This is not Arena ghost or Raid practice. Native
owner must refuse coexistence with active/pending Arena, Raid, Titan,
campaign and practice. Use the actual registered local clan/ghost/AI
rosters with transparent NPC labels, compatible teams, no fabricated
clan/global rankings. No changes to stock online path.

1. Rebuild validated native catalog roster, choose local epoch and
   explicit simulated matchup (not live); register/cold-resume via
   LocalClanWarCycle/Store. Owner may update defense during prep, offense
   per attack as freshly validated via proof.ownerTeam.
2. Stage reserve proposal, persist before native start. Native route
   must inject ONLY opponent scratch inventory, three stock slots,
   preserve owner equipped inventory and native campaign raw save.
3. On actual BMScreenBattle initialization after all six mech data rows
   exist, call LocalClanWarNativeProof.start with private driver owner
   token and exact saved pending ticket. Native phase remains local
   regular mech, not rank. Call proof.terminal before stock result
   and cleanup; proof returns exact six-slot evidence. A failed
   verification cannot produce score. Call cycle.finish/Store.commit
   first; native display uses this frozen score only and zero stock
   generic Arena/campaign reward. Never stage Arena/weekly Clan win.
   Mark abort/quit appropriately; exact ticket cannot be consumed twice.
4. Provide stock native Clan War UI with explicit LOCAL status and
   actual scores. No claim until full NPC-v-NPC genuine simulation,
   default tier model, box contents and atomic coin+box settlement are
   agreed and tested. If not implemented keep War labeled unavailable
   in release. No fake awards or "full parity" claim.

## Validation

Source tests:
- node tests/test_clan_war_model.js — 198 assertions, actual checked-in
  general settings, stock formula and native-shaped synthetic items;
  two rounds, best/attempt caps, alternate offense, tampering, missed
  days, no duplicate, unresolved/win/loss/tie preview.
- node tests/test_clan_war_native_proof.js — 38 assertions, native-shaped
  synthetic references and original public names, full six HP rows,
  reorder, optional paint, stale/changed/foreign proof and cold abandon.
- node tests/test_clan_war_cycle_store.js — 92 assertions, same-week
  rejoin blocked, defense update, one root writes simulated, stale
  proposal, persisted cold reload, missed weeks, active campaign guard,
  uncertain flush quarantine, original unrelated state untouched.

All 328 checks PASS; actual standalone Flex mxmlc compile of all four
classes succeeded (harness SHA256
e91603ca77e4bc68b3997a22424d1277a6ee952ef7f677a8e7c73fe2141fddf4).
This is a compiler check, not AVM2 execution or native Android success.
No actual release, no native hook activation, no player save touched.
