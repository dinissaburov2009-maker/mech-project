# Detached native opponent inventory candidate preview

Parent 394f0c69 contains two public-video-derived R1 T5/T6 candidate maps. This source-only bridge calls existing `LocalRaidNativeDraft.inventoryForActiveEncounter` on synthetic preview context after the visual candidate gate, proving the same native-shaped enemy inventory rows can be constructed for each of the 8 public target cells. No actual game state or `LocalRaidMapSession` hooks are entered, no changes to original captured runtime behavior. The existing native draft still returns fallback1.0; only the detached result explicitly reports candidate 2.0 hypothesis, never sets `dm.computerDifficultyMultiplier` or writes user save, wallet, rank or score. Candidate preview requires separate `visual-candidate-preview` ticket scope and pinned visual map key, and the same item DB object; normal capture/weekly ticket cannot pass. All returns non-activatable/not claimable with weapon identity unverified.

```
python scripts/raid_native_candidate_review.py --output /tmp/raid-native-review.json
node tests/test_raid_candidate_opponent_preview.js /tmp/raid-native-review.json
```

PASS all eight public candidate opponent scratch inventories, correct IDs/types/positions and candidate multiplier only in returned object, 48 rejected wrong ticket scope/key, completed cell, wrong subtype, altered item DB or foreign player; existing source default multiplier1 and mock state unchanged. This test translates actual ActionScript method bodies to JS; not Flex or Android validation. No APK, no Main/server change, no native activation. Remaining: explicit local-only candidate registry/selector/resume isolation with original exact captures unchanged, Flex compile and Android established synthetic guest runtime before integration/release.
