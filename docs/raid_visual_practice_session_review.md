# Optional pinned visual practice: source review only

Base: Dot 67's detached Round 1 T2/T3 candidates (4639aec), plus Dot 52 T5/T6.
Four registry identities: 1900001021/c916f584, 1900001031/f847709d,
1900001051/f8ee49f9, 1900001061/29dbec22. The generated registry has
only literal reviewed candidate objects, rebuilds detached plans against live
native item and tile catalogs, rejects unknown keys, and uses 1.5 (T2/T3) or
2.0 (T5/T6) only as explicit local hypotheses. The original captured
map IDs 467/468 and fallback 1.0 remain separate.

Internal LAB entry points (not wired into an installed client):
beginVisualPractice, pendingVisualKey, resumeVisualPractice,
visualIncompatible, discardVisualIncompatible. Existing capture selector
rejects a candidate checkpoint rather than interpreting it as capture.
One pending map across both scopes. Native opponent hook rechecks immutable
candidate registry prior to installing native inventory and multiplier; baseline
multiplier restored on visual scope release. No ranked progress, wallet,
fuel, score, or prize. Existing finish result hooks and fix_admin_ui.py
unchanged. A future explicit driver must use existing guest/screen/Arena/map
guards from the exact entry and wire candidate-specific pending recovery.
Never ship this branch alone: existing capture-only UI cannot resume a
candidate checkpoint. Compile and actual Android synthetic established guest
check required.

Reproduce with full repository checkout (both candidate generators):
```
python scripts/raid_r1_t2_t3_candidate_review.py --output /tmp/raid23.json
python scripts/raid_native_candidate_review.py --output /tmp/raid56.json
python scripts/raid_visual_practice_registry.py /tmp/raid23.json /tmp/raid56.json --output /tmp/registry.as
cmp /tmp/registry.as scripts/OfflineRaidVisualCandidates.as
node tests/test_raid_visual_practice_session.js /tmp/raid23.json /tmp/raid56.json
```

Actual AS-method JS translation: 19 candidate opponent scratch inventories,
199 source-only lifecycle checks, cold resume HP/position stable, scope
separation, zero reward route, stale/mismatched recovery blocked, raw
profile/items/Arena unchanged and baseline multiplier restored. Two synthetic
capture-shaped maps exercise legacy selector/resume/opponent fallback 1;
real exact capture regression must be run by combined build owner with
existing test_raid_map_session.js + all existing native/raid tests.
Not a Flex compile or Android proof.
