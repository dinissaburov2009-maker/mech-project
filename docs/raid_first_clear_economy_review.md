# Weekly first-clear economy proposal (source-only)

Public video base previews for tiers 1–6: 3000/5000/7000/9000/10000/12000
gold and 2/2/4/4/6/8 tokens. Base total: 46,000 gold and 26 tokens.
Several videos show 5.5% extra awarded gold over the preview; source of
that modifier is not verified. Do not blanket-multiply every account's
reward. Keep base, and only add verified native/account reward modifiers
in a separate, versioned transaction after the original mechanic is proven.

The wrapper uses the actual `LocalRaidWeeklyDraft.finish` result, which
requires an exact weekly-local scope, rotation, ticket, full-map native
proof and complete report. A first scored clear of a tier for that week
gets the base reward proposal once. Replays improve score but no additional
first-clear money; losses/aborts/unscored wins pay nothing. A fresh weekly
reset allows a first clear again. A deferred result across a week boundary
credits its original week and preserves that week's archive for settlement.
No LAB/practice/native legacy room can receive a payment merely because it
has the same map key.

`configured` requires all assigned score policies match the bound local
benchmark version exactly (including pending policy ID). The native caller
must create/persist that binding at fresh weekly-ledger initialization
and guarantee the passed scope/proof are from the actual weekly driver.
Unknown maps/policies remain locked. Never retro-tag prior practice records.

The result is a detached wallet + weekly state pair. Native integration must
atomically persist both, including bonus token balance as in original
reward credit. Reject overflow or failed checkpoint and preserve the previous
pair. On successful commit, show reward receipt as display-only; do not
credit again in UI animation. The `raid-first-v1:` receipt is intentionally
distinct from `raid-final-v1:`. Existing LocalRaidPrepaidRewards.arm accepts
only the latter; native integration owner should either expose a separately
validated first-clear binder or reuse the same exact-object row logic with
an explicit first-clear route. Never loosen receipt validation for unrelated
quest/loot/campaign rewards.

`node tests/test_raid_first_clear_economy.js` covers six native-shaped
weekly full-map report transactions, score/currency on first win and replay,
the separate local weekly claim, reset after rollover, old-week terminal,
wrong scope/rotation/ticket/partial proof, loss/abort/unscored win,
immutable inputs, persisted policy mismatch and all three wallet overflow
guards. 175 source assertions passed; no native Android or Flex activation,
no new live hook, no user save/server/APK modification.
