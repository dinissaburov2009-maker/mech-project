# Owner evidence integration candidate (review only, 2026-12-27)

This branch combines independent, additive candidates on the common base d6c530444eb35b92521ea44312a088518194363d:

* 97b83ed8b4249e59f08e18629e79cf4d88373a35 — numeric-only owner video evidence and ledger cross-checks, including earlier f097c0b5578b14d2edcd77ea1e23c663821498d5.
* a4d1fcaea023282c09a812885e0918861266552f — source-scoped boss stat-item power selection (15 confirmed cases only). No global +2 removal, BIGBOY raw HP discrepancy unchanged, weapon/drone/specials unchanged.
* a301f81ef762dedb29f182a89f9e1d43d649c4bf — 34 paired team layouts (68 story-specific rows), both source videos corroborate geometry, difficulty not proven across all modes. Existing stronger mode-specific candidates take precedence; 2 uncertain gates excluded.
* 077fbc9441b43ed306db98d6e743c57811b14109 — six solo Insane boss boards evidence only (OD8 corroborated), plus OD5 solo Insane mode-2-only exact native visual map with corroborated heat enemy roles.

The overlapping map-registry parser changes merge without conflict. The combined matrix count assertion was updated additively: 139 original observed selections + 204 paired-team selections + 1 OD5 selection = 344, not 100% original coverage. Coverage registry 128 total (1 exact capture, 127 visual; 100 locations lacking direct original geometry). Both-team unobserved shared fallback pairs now 20 vs 122 previously; scoped single-team observations and other fallback rows remain. Existing saved map and economy tables unchanged.

Directly tested on a clean sparse workspace with exact pinned original capture and catalog/native sources (each fetched blob hash checked):
- test_campaign_matrix.py: PASS, all 684 logical combinations legal, reachable mandatory enemy/loot, exact captured economy rows, 344 observed, 6 native tutorial, 253 native fallback, 3 roster-constrained fallback, 78 inferred team fallback.
- test_campaign_team_map_visual_candidates.py, test_original_od5_insane_map.py, test_original_1v1_insane_boss_geometry.py: PASS.
- test_boss_stat_calibration_candidate.py: PASS with full original catalog, 60 boss records and 114 enemy-only items, not a stub.
- Both team video HUD tests, 2025 first-clear and additional boss HUD tests, 21 Insane boss HUD test, 2022 independent F2P ledger, Insane gold-pile test: PASS.
- Build script shell syntax and changed Python sources parse/compile. Standalone regression cases added to build test list.

Not tested: full native SWF build, APK installation, actual Android gameplay and save/reopen, first-clear/Normal replay behavior, all teammate switching, loot payouts, exact loadout/attack damage. Review the 34 map visual transcriptions independently before promotion. 1v1 regular geometry and all exact per-encounter stats, as well as two unresolved team entry maps, remain incomplete. No raw owner files published. No main changes and no APK delivery.
