# Stock local War panel candidate — default OFF

Parent 550b22bd649eaf1b2a747a47dc83c2522e048d2d. The separate
LocalClanWarNativePanel uses original stock linkage classes
BMScreenClanWarJoin, BMScreenClanWarBattle, BMScreenClanWarInspectPlayerOffence
and BMScreenClanWarLastWar, with the original declared buttons/text fields
and score bars. It does NOT run the stock online initialize(), timers,
clanWarsM or socket. Three defender previews are generated from stock
BMMechStructure item-ID rows, manual colors and BMDataManager.createMechIcon,
using original ItemCache/art; if rendering fails, text fallback, never
invent art. Labels explicitly LOCAL / NPC, no real clan standings or
automatic prize. Local UTC Monday epoch is explicit and is not claimed
to be the original global reset. Settings parsed from existing offline
native general settings. Unknown settings stay unavailable.

The native owner who merges the Clan roster/Titan shell should integrate
these three narrow scoped operations only in the Clan War tab:

- `LocalClanWarNativePanel.open(tabHost,dm,clanID,botChoose,startBattle,openBuilds,showNote,confirmAbandon)`
  when selected=Clan War and both local native LAB guards are enabled, in
  place of the unavailable caption. Use immutable current local clan ID
  (createdAt), the merged LocalArenaBots.choose, explicit local War
  start callback, actual local workshop open callback, native notification
  and exact-ticket confirmation/discard callback. If open returns false,
  retain unavailable caption. The botChoose callback must preserve its
  transient generator status if needed; don't alter the real Arena ledger.
- In the existing Clan shell stage capture input route, only for the War
  tab, call handleClick(e) and return if it consumes the stock control.
  Never call stock online HIT handler. Close panel on tab switch and
  parent removal, before restoring parent interactivity.
- startBattle callback integrates LocalClanWarNativeController from prior
  pin with actual guarded 3v3 native owner hooks; reserve only after the
  user clicks target BATTLE. It must close parent only on confirmed
  handoff, handle native start failure, and use zero ordinary battle
  rewards. confirmAbandon presents native explicit exact pending attack
  question and only then, after idle proof, calls abandonPending.
  Defense update source contract exists but this panel does not expose
  a dedicated preparation defense picker yet.

Join action uses existing real owner eligible team + 9 explicit LOCAL NPC
squads (simulation only, NOT actual clan membership), records the local
registration during preparation; target browse shows personal score,
used/remaining attacks, no duplicate, native preview art. Actual battle
enabled only when BOTH controller and UI gate plus launch callback are
present. Even after actual local battles no clan coins/relic prize is
granted by this branch because actual NPC-v-NPC results and box loot remain
unproven. Native score model is explicitly local. On missing driver keep
Clan War labeled unavailable for release.

Additional cold-load correction: identical captured settings may have
reordered AMF fields, so the valid-cycle/preview checks use the exact
semantic validated settings revision rather than JSON property order.
Same-call proposal guards still capture original runtime JSON/revision.
Test checks independent current vs root key ordering.

Verification: 67 stock source linkage/field/route checks; 94 cycle/store
plus other controller tests (aggregate 468 assertions across all five
suites). Actual standalone Flex compile all seven helpers succeeded
(SWF c60734a7574b5705e150f05bdd123e5b06d7f07a0d290a1d5c0d57909ed50eb4).
Not native UI rendering or AIR runtime proof. No edit to ClanNativeShell,
shared hooks, production APK or player save; source candidate only.
