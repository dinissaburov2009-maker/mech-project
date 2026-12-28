# R1 Tier 5 and 6 public-video-derived native candidates (source-only)

Parent 879a0efe. Public-only evidence/derivation; no captured account data, private audit or screenshot-derived figures. No native session changes, wallet/score/prize, Main, server, APK or active map selector. Both candidate IDs are reserved synthetic, `activatable:false`, `captureEquivalent:false`. The original exact #467/#468 map keys and roster behavior remain unmodified. Native Android runtime verification is still required.

## Candidate rosters

Two complete solo visual targets from the public 2024 [Round1 Tier5](https://www.youtube.com/watch?v=bptNalCcnVU) and 2023 [Round1 Tier6](https://www.youtube.com/watch?v=eIRdmRRCTVw) guides. The same geometry was independently established from the other Round1 guide. Same-PR hypothesis 50 and 70 respectively, native difficulty multiplier hypothesis 2.0. Matching body/leg/module sums, not claiming actual hidden item IDs. Each cell has six observed HUD values HP / energy / heat / electric / heat / physical; exact arithmetic under the tested hypothesis:

| Variant | Cell / group | Observed projected HUD | Candidate torso / legs |
|---|---|---|---|
| T5 solo | 18 Tank | 740/356/304, 7/5/5 | TankEnergyTorso / TankEnergyLeg |
| T5 solo | 6 + 10 ordinary | 1376/418/322, 26/7/7 | Gumiho / Dynamic Stompers |
| T5 solo | 8 boss | 1998/242/516, 5/8/5 | Zarkares / Devouring Paws |
| T6 solo | 23 Tank | 1192/394/394, 10/10/14 | TankPhysTorso / TankPhysLeg |
| T6 solo | 12 + 14 ordinary | 2440/444/444, 14/14/42 | Ronin / Power Bottoms |
| T6 solo | 3 boss | 1708/522/726, 14/10/27 | Molten Platinum Vest / Scorching Feet |

Same-level positive-stat module searches found two ordinary and two boss fits at PR50, two ordinary and twenty boss fits at PR70. Rejected wheels for visibly walking T5 ordinary; T6 Power Bottoms vs equal-stat Iron Boots is provisional, boss leg/module alternatives preserved. Searches cover same-PR and <=8 nonzero stat module slots only, not global uniqueness; zero-stat modules and unobserved parts cannot be proven. Some weapon candidates have strong exact PR damage/cost/other tooltip signatures (e.g. Malice Beam, Grim Cobra, Heat Bomb, Sikanda, FireStorm, Spartan Carnage, Mercy, Burning Shower, Chaos Bringer), others inferred from appearance or partial drone signature. Candidate actual slot indices, all unseen weapons, AI, ranges/attack selection, paints, and exact original multiplier remain unconfirmed. No weapon identity promoted to exact. Full source IDs, actual installed/remapped IDs, slot candidates, observed signatures, target and raw sums in `data/raid_native_candidate_public.json`. All active mappings independently generated with `offline_catalog.catalog`, not guessed; vehicle IDs use original protected chain ordering and reserved ranges. In the exact pinned repository checked all 12 chosen visible body/leg art classes in itemsLibrary1 and 11 selected weapon/drone art classes in itemsLibrary1/2. Hidden module icon classes and actual mounted visual runtime not verified.

## Detached native-shaped plans and gates

`raid_native_candidate_review.py` uses original 36,269 item records via BMItemData and exact active/offline crosswalk (25,261 records); uses six original vehicle chain pairs, checks 1,812 reserved vehicle IDs and rejects collision. It independently asserts public video target by cell, 2.0 hypothesis, native item type/slot compatibility, raw sums, projected maxima/resistance, same-role roster agreement, map occupancy from evidence, known native token definitions, distinct reserved identity and one type-token per group (original BMRaidData counts first matching subtype). Native source confirms themes LAVA=5/WASTELAND=6, Raid map team count overrides story mode, tier colors, boss map color21, native stat aggregation and multiplier rounds HP/E/H/cooling/regen and scales damage while leaving resistances unchanged. Native mission opponent branch uses explicit computerDifficultyMultiplier, Raid boss skips campaign fixed overrides. Early wins/level overrides exist: must verify real native HUD on established synthetic profile; no original server multiplier or native encounter damage proof is inferred from this static test.

Native layout token candidates are chosen by visual color/family (T3/M3/B3 for T5 and T1/M1/B1 for T6), X1 and XX inferred from observed map geometry, not claimed exact hidden layout code. Same-role shared roster matches direct observations and preserves one common per-type inventory. Both layouts reachable. Candidate preview uses independent compact review identity `visual-v1:1900001051:f8ee49f9` / `visual-v1:1900001061:29dbec22`; detached plan key is this pinned candidate revision, native shape key separate, no collision with real raid IDs. Revision fingerprint is noncryptographic and a trusted expected key is still required. `LocalRaidVisualCandidateDraft.as` validates complete native rows and projections and rejects foreign/altered/incompatible input; returns no activation/claim permission. It does NOT register candidate in `LocalRaidMapSession`, `LocalRaidNativeDraft`, live selector, resume, ledger, or save. Current native draft remains capture-only multiplier1 fallback. Next integration requires atomic candidate registry+selector+resume, verified explicit choice of hypothesis, actual battle report and real native tests; no silent captured ID substitution.

## Reproduction and tests

From the full public repository checkout:

```
python scripts/raid_native_candidate_review.py --output /tmp/raid-native-review.json
python -m unittest discover -s tests -p test_raid_native_candidate_review.py -v
node tests/test_raid_visual_candidate_draft.js
node tests/test_raid_native_public_candidates.js /tmp/raid-native-review.json
```

All pass in isolated public-catalog checkout: 10 Python tests, 34+ synthetic JS guard mutations, actual R1 T5/T6 detached plans via actual translated AS3 gate: 8 exact six-value HUD projections, native-shaped inventory rows, distinct keys, no writes. No Flex/AIR/AVM2 compile or Android run in this session. No release. Existing staged visual catalog, weekly ledger and rank preview untouched.
