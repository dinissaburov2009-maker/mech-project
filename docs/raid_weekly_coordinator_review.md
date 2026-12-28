# Pure weekly-local session coordinator (disabled)

Parent: combined native LAB at 8109867ccfc84cb7b495703f56360a0479e3517c.
No edits to MapSession, native hooks, existing practice, actual guest saves,
APK or server. This is the transaction contract the native owner can wire
and compile; tests are translated source, NOT AVM2 or Android.

## Fixed explicit local rotation

Rebuild six entries in tier order **from native trusted sources**, not from
the saved JSON:
- tier index 0: LocalRaidMapPlan.build(OfflineRaid468.snapshot()), multiplier 1
- indices 1, 2: OfflineRaidVisualCandidates.review(dm, corresponding pinned
  key), multiplier 1.5
- index 3: LocalRaidMapPlan.build(OfflineRaid.snapshot()), multiplier 1
- indices 4, 5: OfflineRaidVisualCandidates.review(dm, corresponding pinned
  key), multiplier 2

Call `rotation(entries)` with {plan,multiplier}. It verifies pinned IDs,
visual revision keys, team schedule, scale and semantic shape including
native roster parts and geometry. Existing visual candidates remain local
approximations, not original captures; fixed rotation is not claimed to
recreate all seven changing original rounds. This pure adapter requires
the already validated native catalog builder; never use arbitrary saved or
network-supplied plan inputs. On native version change, mismatch fails
closed, preserve old session. No conversion/activation of historical
practice or legacy weekly saves.

## Integration, exactly one durable write per accepted transaction

- `SESSION_KEY` is **mechLocalRaidWeeklyV1**, distinct from
  mechLocalRaidMapPractice. Use existing mechLocalRaidSettlementV1 for
  frozen awards (compatible with LocalRaidDurableWallet.claim).
  New weekly session via `fresh(now,anchor,trusted)`, plus settlement fresh
  if genuinely absent; persist both at creation. Use fixed versioned local
  epoch as decided by owner. Don't overwrite a prior or invalid settlement.
- Raw campaign must be idle and no in-flight Arena/native practice owner
  or pending other-scope checkpoint. Native owner enforces this, and
  rebuilds trusted rotation on cold load. Native map owner's static
  ticket/plan scope must be weekly-local, never relabel public practice.
  Capture equipment fingerprint via LocalRaidResumeDraft.equipment.
- `prepareReserve(s,ledger,trusted,now)` returns a staged weekly-local
  native ticket including missionID, rotationId, week/day/tier. **No
  persistence yet.** Bind the typed native mission in memory, generate
  LocalRaidResumeDraft.snapshot and fresh complete journal from the native
  map, then call `reserve(s,ledger,trusted,now,snapshot)` over original
  state. Ticket or day changing before commit fails closed; unbind and
  recover original state. This prevents a persisted weekly pending without
  its exact map checkpoint. No practice commit or second flush.
- Each stable native checkpoint invokes `checkpoint` with that exact
  scoped ticket and generated stable journal; enforce original native
  beforeNativeSave HP/progress/row ordering. It preserves old clears,
  equipment and journal prefix; missing/partial history cannot later
  become complete. On cold load `resume` provides exact saved snapshot;
  owner must call actual LocalRaidResumeDraft.restore against freshly
  rebuilt trusted plan, then bind. If equipment changed, independently
  validate LocalRaidResumeDraft.incompatible before exact ticket/revision
  confirmation and `discardIncompatible`. Do not clear unknown/corrupt
  saves. Native manual abort/loss uses terminal with same ticket and no
  reward.
- For final full-map victory, call `finish` with actual live native
  profile and actual enemy total/remaining, same ticket terminal and
  observed final journal. Coordinator calls LocalRaidMapPlan.proof, checks
  journal prefix and final native HP, then LocalRaidFirstClearEconomy.finish.
  Unobserved report -> no score/reward (even if native complete). Only
  weekly-local scope yields proposals. Commit before native result UI;
  first-clear receipt via scoped prepaid display only. Ordinary stage
  victories still zero in native per-battle results. Native unbind restore
  must not overwrite newly durably credited wallet with its old baseline.
- `observe` and `finish` freeze all earlier eligible archives in
  chronological order BEFORE observation/terminal advancement and freeze
  the newly closed/archived week immediately afterward. No archive loss on
  clock jump; pending battle pins old week until terminal. Backlog overflow
  or invalid score throws, preserve both ledgers.
- Every returned tx holds session, settlement, optional wallet/receipt,
  expectedRevision/semantic old session+settlement and optional old wallet.
  Check `matchesBase` against current raw pair and live/raw wallet equality,
  then one synchronous SharedObject flush of all proposed changed fields.
  No native saveGuestData or autonomous retry. Respect existing wallet
  quarantine for pending/uncertain flush; require cold reload to reconcile.
  Stale standalone weekly claim changes settlement and rejects any
  preceding coordinator proposal. Live wallet mutation after successful
  durable flush only. Keep other save keys, inventory and counters intact.

## Verification

`node tests/test_raid_weekly_coordinator.js`: 973 checks / 81 simulated
one-write commits, real public visual registry literals -> MapPlan.build,
two synthetic native-shaped capture IDs (not private capture payloads).
Six full scored tiers, stable checkpoint/cold JSON round-trip after every
hostile, same-day replay zero credit, closed-week exact settlement,
failed proposal leaves root intact, no concurrent stale reward, equipment
confirmation, wrong scope/ticket/remaining hostile, missing report no score,
journal rewind/upgrade rejection, frozen rotation mismatch, pending battle
across a 12-week jump, 4 archived unfinalized weeks frozen before eviction,
AMF semantic property-order checks. Native owner still needs real
LocalRaidResumeDraft/native MapSession integration, Flex and isolated Android
validation; tests do NOT claim real SharedObject atomicity or actual combat.
