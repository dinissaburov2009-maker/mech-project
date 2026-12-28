# Raid visual target catalog + local rank-prize preview (source-only)

Parent 95faeb29 (eight public video evidence). This candidate moves evidence into a reproducible **non-activatable target catalog**, not a new game or active native map table. No owner screenshots, private account data, raw video, game SWF, release, server, Main, Arena, Clan or wallet mutations.

## Target catalog

`python scripts/raid_visual_targets.py data/raid_video_observations.json data/raid_additional_video_observations.json --output /tmp/raid-visual-targets.json`

22 map observations → 20 distinct known-round/team variants and 15 geometry hashes; the additional replay ledger has unknown round and is deliberately not mislabeled as another map. The model canonicalizes dimensions, starting cell, block/entrance and occupied cells, verifies uniqueness and bounds, checks timestamp ranges and consistent repeat evidence. Variant identity includes round, tier, team, geometry SHA-256 and roster SHA-256 (ordered sampled stats, not display names or source timestamps). A changed roster changes variant identity even if geometry is identical. Exact capture native keys remain separate; this is a visual ID only, not a native persistence key. Cross-round and team variants do not collapse based on shared geometry. Two independent R1 T5/T6 recordings corroborate their HUDs; R1 T6 null older resistance stays unknown rather than being overwritten in evidence. Four variants have all groups' individual target HUDs and resistance readings (R1 T5/T6 solo, R3 T5 2v2, R7 T6 3v3). Other variants retain aggregated/incomplete samples, never copy one observed unit across unobserved slots. No inferred native tile or item IDs and `activatable:false` everywhere.

`python -m unittest discover -s tests -p test_raid_visual_targets.py -v` — eight tests PASS, including contradictory repeated data/invalid geometry fail closed, stable order, independent variants, roster identity change, no cloning partial samples. Next: use actual item catalog + source captures to construct and verify candidate inventories for targets; a proof of HUD match alone is not proof of exact original item identities.

## Rank prize preview

`LocalRaidRankPrizePreview.as` returns literal observed public anchors for 44 ranks. Using only rank 4–80 public gold observations, logarithmic fit rounded to nearest50 fits all 41 points exactly: `round((300440 - 39843 * ln(rank))/50)*50`. Ordinary least-squares leave-one-out gives 40/41 exact rounded gold, max error50G; training on ranks4–9 predicts other raw values within68G. This is bounded **empirical local interpolation**, not a verified server formula. Rank1–3 are literal special rows. For unobserved ranks inside4–80, gold interpolation only; tokens null, because exact brackets not verified. Outside the observed interval, preview unavailable. All results return `claimable:false`, never grant or settle. No private screenshot data included; do not extrapolate top-rank curve to lower positions.

`node tests/test_raid_rank_prize_preview.js` — actual AS3 shared method body tested in JavaScript: 44 observed ranks, 36 interpolated ranks, invalid input/unavailable ranges, monotonic bounded gold, no claim authority, fresh result objects. `node tests/test_raid_video_public_replay_ledger.js` again PASS 81 checks. This candidate is source-only; no Flex or Android runtime validation yet.
