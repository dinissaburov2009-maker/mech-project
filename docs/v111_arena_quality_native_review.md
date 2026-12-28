# Arena quality follow-up combined native laboratory
Base 8109867, merge cadence 6292f8f6, reaction f8e19b02, price-aware
cosmetics 04931696, Raid pure coordinator 912a67b.

- Real captured item cache shop prices exclude unavailable IDs and native
  power colors as purchasable cosmetics. Low rank roughly 4% painted, top
  rank 54.8% painted/45.2% native level styling; painted top rival samples
  95.02% >=100T and 75.58% >=200T, mean 201.80T. Pattern availability checked
  using original native extension assets, with authentic fallback. 375000
  source projections and exact 18 cached shop records checked.
- Daily bounded aggregate local simulation: 90 days, 1,106,302 practice
  aggregate pairs; max 100 bouts per rival/day; 48,328 representative
  ranked pairs. These are local simulation counters, NOT recorded native
  fights or real online people. 1400 sustained rank-1 guest results,
  stable IDs and no synthetic rank inflation, zero guest wallet effects.
- Local native quick chat: stock localized bubbles; 5000 match ID tests,
  max two reactions/match and >=4 turns apart, stale/scope/mute guards.
- Native replay watched mark previously disappeared when native list was
  rebuilt. LocalArenaReplayWatched now writes ONLY the exact retained
  history row after a real replay battle screen starts. One flush, no
  wallet/equipment/XP fields, refuses pending match. 28 pure assertions
  including persistence, duplicate and failed flush, stale identity.
- Scope+rotation equality added to resume snapshot validation; original
  capture/visual scopes remain separate, no retro-conversion.
- D52 973 source coordinator assertions rerun; not wired into real weekly
  map yet. Native Clan and Raid claim remain opt-in laboratory gates.
- Full Flex compile after fixing explicit unreachable AS3 return in
  cosmetic patternReady; helper SHA256
  5f7aa949db2ceda257d3709872b437fe7097cc5ed87a902b740752d78f34758e,
  post XP/factory/cards/map SWF SHA256
  a3dd9845bd5eede6508bb6619a72d66062ef53962b8a9324b0a0824e6545091d.
  Combined price/preview/cadence/reaction/replay ABI and native team,
  emotes, turn clock, replay, rank/admin, seasons, Raid claim and clan shell
  tests pass. No Android execution of THIS revision.
- Previous 8109867 signed disposable lab APK c334e3b7… did successfully
  install and open native New Player welcome screen in the isolated API25
  x86 emulator, after earlier boot/install blockers. This is not a game
  playthrough and excludes later price/cadence/reaction/watched changes.
No release/APK public distribution, no server or owner data changes.
