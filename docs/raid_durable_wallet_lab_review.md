# Native Raid wallet lab review (no weekly activation)
Base f637833a6113191473bd1eef22f801a0dc3a5d5a.

The original native reward animation credits token total AND bonus tokens;
the local campaign legacy load resets bonus to total. Existing local
campaign op74 is after native guest profile reconstruction, before the
native flush; op75 is after native token initialization. The opt-in
MECH_RAID_WALLET_LAB=1 helper adds raw tokens_bonus during save and restores
it if present, with old saves left at their previous legacy behavior.
This does not activate weekly settlement, change rank/score, or change
ordinary reward grants. Missing or invalid snapshots fail the strict
transaction preflight. The native binder dispatch recognizes only exact
armed reward object and allocated row/owner identities, otherwise retains
the existing daily/quest/ordinary paths.

LocalRaidDurableWallet.claim accepts only the oldest pending key from the
same guest SharedObject already carrying a validated final ledger. It
requires matching saved/live currency, stages wallet and claimed ledger
together, synchronously flushes once, then mirrors durable amounts into
live profile. It returns a display-only receipt. No caller-supplied rank,
arbitrary wallet, second save store, offline practice conversion, or
native grant. A failed/uncertain flush restores staged fields and
quarantines subsequent claim until cold reload; no automatic retry,
animation or a supposed guarantee of disk state. A postcommit RAM setter
failure preserves the durable claimed pair and requires reload.
The live native driver must gate idle/profile ownership, freeze validated
weekly ledger rows oldest-first BEFORE four-row archive compaction and
set policy identity at creation. Native calendar map execution,
first-clear settlement, durable freeze caller, claim UI, and crash
recovery under actual AIR remain separate work. Default wallet LAB false.

Validation:
- 46 source-translated actual helper assertions (matching saved/native,
  one flush, stale key, corrupt ledger and overflow, cold restore, pending
  and thrown disk results, postcommit RAM failure).
- Independent merit policy 309534 and queue/rollover 4665 assertions
  rerun on base; exact prepaid binder 47 assertions.
- Flex harness includes public callable claim/restore/score/row methods
  (9543 bytes, SHA256 a9fc71f61339e5816712274c3972e184eb7087fcc614d0275c66d3993be41825).
- Opt-in wallet+visual LAB compiled native SWF, post XP/factory/map patches
  SHA256 fa399d24263740be4985dfe2079b005d66e7d7a6ed756d1f0adc2b3c5743ab16.
- Compiled wallet ABI, existing op74/75, selector, routing, quit and save guard,
  rank/admin, native emotes, 14 ordered Arena selections, season and daily
  native checks passed. This is native bytecode/source verification, NOT
  Android runtime or a usable weekly Raid. No APK released.
