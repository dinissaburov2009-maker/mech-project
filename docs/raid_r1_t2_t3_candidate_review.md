# Round 1 Tier 2/3 local candidate rosters (Dot 67, source only)

Independent addition on D52's native preview pin. No change to existing Tier5/6 files, exact captures #467/#468, native selector, profile, reward, APK, Main or server. This is a **detached local hypothesis**, not a captured original roster. Uses public-video observations already present in `data/raid_video_observations.json` (Hauer Round1 guide). Source 360p: T2 tank and ordinary resistances were not readable. All groups have one representative HUD; repeated cells share one candidate native group inventory, not separately confirmed original individual equipment.

## Numeric matching

All available observed HUD values match from actual original ItemCache native records with stock positive rounding and a **1.5 difficulty multiplier hypothesis**; no arbitrary HP overrides, no fabricated observed resistances. Actual catalog generator produces local IDs, including reserved vehicle-only IDs. T2 tank vehicle family PR7 and T3 tank family PR20 uniquely fit their role at multiplier 1.5 in the sampled same-PR pairs; alternate non-1.5 vehicle fits exist. T2 ordinary same-PR search at PR1..35 found two fits (PR2 Nightmare/Iron Boots, PR7 Revenant/Sizzling Rollers); choose PR7 to match tank progression. T2 boss same-PR1..35 produced zero matches; mixed PR11–12 Fenrir/Chromium Crushers with five stat modules matches. This mixed-PR candidate is not exact identity and not proof of original server behavior. T3 ordinary same-PR search found six fits, all PR20, including Anubis/Sith with Copper Destroyers/Cyclone Feet and Gumiho with Sizzling Rollers/Dynamic Stompers; choose Gumiho/Dynamic Stompers provisionally. T3 boss one exact same-PR fit at PR20, Ronin/Chromium Crushers with four modules; no uniqueness beyond searched scope. All candidate weights <=1000, combat items same approximate PR and native type-compatible, chosen as plausible game-only filler, **not video-confirmed identities**.

| Stage | Role | Cells | Observed HP / E / H / E-H-P resist | Candidate torso / legs |
|---|---|---|---|---|
|2|Tank|16,20|216/108/119; unknown|TankHeatTorso / TankHeatLeg PR7|
|2|Ordinary|23,27|267/59/113; unknown|Revenant / Sizzling Rollers PR7|
|2|Boss|4|512/197/122; 2/3/3|Fenrir / Chromium Crushers mixed PR11–12|
|3|Tank|15,21,32|335/170/147; 3/2/2|TankEnergyTorso / TankEnergyLeg PR20|
|3|Ordinary|10,12|620/161/155; 2/3/3|Gumiho / Dynamic Stompers PR20|
|3|Boss|18|816/146/146; 3/3/2|Ronin / Chromium Crushers PR20|

Native theme/tile hypothesis: forest2 and blue futuristic SEA3, existing native T/M/B and X1/XX shape codes, not confirmed hidden server layout strings. Visual candidate IDs 1900001021,1900001031, keys `visual-v1:1900001021:c916f584`, `visual-v1:1900001031:f847709d`. Distinct from existing T5/T6 IDs and original captures.

## Reproduce / integration

```
python scripts/raid_r1_t2_t3_candidate_review.py --output /tmp/raid-r1-t2-t3-review.json
python -m unittest discover -s tests -p test_raid_r1_t2_t3_candidate_review.py -v
node tests/test_raid_r1_t2_t3_candidate_preview.js /tmp/raid-r1-t2-t3-review.json
```

Nine Python tests; actual AS3 source-method translation exercised 11 detached native-shaped encounter inventories and refused 66 invalid preview contexts, while caller state and native fallback 1.0 stayed unchanged. **No Flex compile or actual Android target battle yet.** The same `LocalRaidCandidateOpponentPreview` and gate used by D52 can consume these two review objects; source keeps unknown original resistances null outside the numeric local candidate and marks every reviewed weapon unverified. Next: review better visual evidence, include in isolated candidate registry only with explicit provenance and run genuine native HUD/AI/solo battle checks before any release. Do not silently substitute candidate layouts for existing exact captures.
