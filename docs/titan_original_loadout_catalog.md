# Original Titan templates – complete captured equipment catalog, source-only

Independent evidence for shared native Titan route. Built from the existing
sanitized `original_server_data.json.missionBossData`, exact serialized
`ItemCache-records.zlib`, and original repo `offline_catalog.catalog()` remap.
No player save/capture exported. No activation, reward, item install, loot pool
or shared native hook changes.

## Findings

- 18 actual named templates: 6 physical, 6 heat, 6 energy. 134 occupied
  original slots, 103 distinct IDs, 102 deprecated enemy-only single-record
  entries. Every slot's native type and actual raw item fields verified.
  The three variant-1 templates use an ordinary, nondeprecated **original
  15150 Platinum Grappling Hook**. In the project's active catalog it remaps
  to **40356**, unlike the 102 enemy-only IDs, which are kept exact. Do not
  extend the current `OfflineTitanBoss.validateCatalog` blanket deprecated
  check to these three templates; validate the explicit shared remap, no
  new player item/loot, and use existing enemy installation.
- `OfflineBosses.data()` already projects captured IDs through `catalog()` active
  remap and installs the referenced deprecated support separately. No second
  registration or duplicate IDs should be introduced. Tests independently
  check the 102 enemy-only IDs cannot appear in active/ADMIN/drop pools.
- Suffix 1–6 identifies an equipment template, **not Titan difficulty level**.
  Example: captured `CLAN BOSS ENERGY 3` = SHOGUN MARK III, level 7, 753000
  HP and 3000 tickets, as already pinned by `OfflineTitanBoss`. Other 17
  templates have exact equipment and raw ItemCache stats; `observedPreview`
  deliberately null. Live Titan HP, name, scale, resistances, tickets, paint,
  level, rotation, and prize from server are not inferred from item stats.
- Original `BMPlayerProfile.clanHasEnoughBossTickets` requires total clan
  tickets >= `clanBossData.ticketsRequired`, not a per-attack spend. Existing
  local ticket ledger saturates at the pinned requirement so exact equality
  remains safe for this one boss; any wider rotation must pin required tickets
  rather than assume 3000. Original ticket collection remains active until
  the threshold while Titan is active. Boss HP is `clan_bossHP` for members;
  nonmember preview uses `clanBossData.hpMax`.
- The original Titan leaderboard selects server-provided per-member
  `clanPointsLosePrize` if boss HP >0, `clanPointsWinPrize` otherwise, sorts
  by coins then damage, and displays `ceil(coins * multiplier)` gold. Source
  general settings multiplier = 200. Claim reward has gold and clan coins,
  box ID=0, unlike Clan War. Native `BMPlayerProfile.clan_collectBossCoins`
  clears server pending `clan_bossCoinsToCollect`; the original collection
  uses network. This verifies gold conversion **only**, not clan coin formula.
  No arbitrary coin awards or shared teammate scores.

Files: `scripts/titan_original_loadout_catalog.py`,
`data/original_titan_loadout_catalog.json`, and
`tests/test_titan_original_loadout_catalog.py`. Run from repo root:

```
python scripts/titan_original_loadout_catalog.py --check
python tests/test_titan_original_loadout_catalog.py
```

All 1026 pure evidence/crosswalk checks pass. The catalog is for native owner
review and targeted visual/HP/ticket verification, not auto-launching 18 bosses.
