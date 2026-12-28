# War integration map for shared native owner (source review, disabled)

Compared against 0022fd5698fb285fd40c6bbb43040f98b0612035. The eventual
combined branch may differ; re-check exact methods/QNames before edit.
This pin does NOT change fix_admin_ui.py or common LocalArenaMatch, nor
automatically register any War code.

Existing helpers / locations:
- fix_admin_ui.py `tryCampaignOpponent(dm,id,mech)`: add exact War owner
  dispatch before regular Arena/campaign fallback, only when controller
  owns current native start. `prepareOpponent` returns false for non-owner;
  for owned invalid route throws rather than silently generate tutorial
  gear. Keep existing LocalRaidMapSession and Titan dispatch precedence.
- `localArenaTeamCount(dm,type,subType)`: if
  LocalClanWarNativeController.nativeTeamCount returns >0, return that
  value (3) and never use a ranked Arena reservation. Else existing code.
- Existing `BMScreenBattle.initializeBattleReport` hook invokes
  localReplayCaptureStart right before original final call. Native source
  calls this after createMechBattleData for all 3×2 and before
  _screenInitiated/tryToStartFirstTurn. Invoke War.startProof here ONLY
  when active owner. The original also reinitializes report after certain
  forced-jump transitions: fixed controller now returns true for exact
  already bound screen without re-capturing initial HP. Different screen
  false. Do not bind a new marker in the middle of a battle.
- Existing saveGuestData prefix dispatch `localRaidMapSaveGuard` must
  also consult War.beforeNativeSave on same explicit owner before raw
  guest serialization, without altering unrelated save flow. War cycle
  store itself writes only war key. Native regular finish increments
  winning/losing streak and calls savePerUserSharedObjectData (offline
  path only writes language, not guest wallet); the controller baseline
  restore must run before any later normal guest save. Existing original
  player results/quest/XP/factory/clan wins must not be changed.
- Existing `finishArenaLocal(screen,result,report)` wrapper is injected
  at start of BMScreenBattle.finishBattleVSComputerLocally. Check
  War.ownsBattle first on same screen. Call War.settle before stock
  result/cleanup. It persists score once or abandons known unproved
  terminal, and returns all ordinary prizes zero. Use zero
  finishBattleVSComputerSuccess(0,0,0,0,null,priorLadderProgress,null)
  only through a scoped path and restore live baseline afterward.
  Display actual committed local War score on native result card via
  narrow War-owned result hook; do NOT call native online
  clanWarsM.userFinishedBattle/score/result reward or ranked Arena
  settlement. Native finishBattleVSComputerSuccess returns early on
  playerQuit; explicit native close/surrender handler needed for quit.
- `returnArenaLobby(dm)` hook at BMDataManager.battle_afterBattleFunctions
  normally falls through to worldMap or ladder. For War owner only,
  call release after native cleanBattle, reset battleMechsPerPlayer,
  then return main/Clan local panel. Do not route through regular
  LocalArenaMatch.returnLobby or its reward/season/match state.
- BMScreenBattle non-Arena regular local route currently burns no War
  scope until explicit controller reserve. Need native owner start code
  (same audited startBattleVSComputer("regular","mech",...false,0),
  local scratch 3×3, select exact chosen slot IDs and native VS/battle
  transition; original War inspect uses 3 ready offense mechs and
  begins with singlePlayerM.startBattle_phase1, but that path may use
  online opponent/server, so do not simply call native clanWar mode).
  Preserve same original recovery, cancel, camera and user quit controls.
  Existing Arena fullCombat/tactical guards need explicit scoped War
  equivalents or reuse of audited combat behavior; never set ranked=true
  just to get 3v3/AI/timer. Never allow tutorial or legacy fallback.

Stock panel from 4ebb82c uses no live socket or unchecked rewards.
Native test gate: disposable established guest, join local 5×5 NPC mode,
actual 3×3 battle start and all six slots, reordered 2,3,1 vs 1,2,3,
real loss/win/quit, no PVE/XP/currency/rank/quest/weekly clan increment,
one War attack score only, cold pending abandonment, same-target
repeat refusal, two-round rollover and old save. NPC-v-NPC actual
combat and exact War box loot still not supplied: no verified final
prize or win claim. No final APK until joint native gate.

This follow-up adds idempotent startProof and 2 assertions (73 in
native-controller suite; aggregate 470 source assertions in all five
War suites). Standalone Flex all seven classes succeeds, harness
SHA256 9a2cce1b04814a1bb1627948729d5de3ae5d1851945543c3aacbca6ccaf84123.
Not actual runtime or source integration with common hooks.
