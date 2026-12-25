# Campaign restoration: candidate v75 (25.12.2026)

This branch is campaign-only. Main and the published APK remain v74 pending runtime verification. Do not publish a second APK concurrently with the Arena work.

## Verified baseline and fixes
- v74 starts the three native story types and persists team stats, mission state, and fuel. Owner confirmed a resumed mission and completion on a physical device; active-mech selection and Arena-like transition after a battle need a reproduction.
- The v74 team path selects regular native layouts and never called LocalBossMap.prepare. The old guard accepted story 0 only, leaving team boss missions without the boss tile. Native story IDs are 0 (1v1), 1 (2v2), 3 (3v3), 2 (Raid).
- New candidate runs the captured-data boss map adaptation once before persisting a freshly created team mission. Existing/resumed maps are not rewritten. This is a local layout adaptation, not recovered server map geometry.
- The sanitized capture contains 58 boss profiles, including all 21 named campaign bosses. The expanded test checks 29 original regular templates, exactly one hostile tile changed to BS, all tile coordinates preserved, idempotency, and the fresh-map persistence order. Local test PASS.
- Compiled locally using the same ActionScript patch chain as the repository. All pre-APK regression tests in scripts/apk_build.sh passed, including campaign table (1458 original rows), team, revive, boss, quest, native renderer comparison and Arena tests. Candidate APK built using owner-provided v74 as a base, same signing certificate, version 7.628.4-75, unique AIR cache metadata, no INTERNET permission; 6880 non-code SWF tags, five graphic libraries, 113 original enemy-only graphics, and 18 native libraries compared unchanged. Not yet verified through team boss gameplay.

## Balance evidence, not guesses
- The original client records and sanitized server capture take priority. Standard mech encounters use the native procedural generator and mission PR; tank/jeep/boss team companions currently reuse the first template. That is a fallback, not proof of original team compositions. Do not silently change boss stats or invent precise drop rates.
- [Full 2v2 campaign guide](https://www.youtube.com/watch?v=NNuzNh0RHBg) (JIYOON, January 2024) and [full 3v3 guide](https://www.youtube.com/watch?v=VeJ2p5u7zOc) (January 2024) index all seven chapters by timestamp and describe map layouts and enemy/boss stats. Their descriptions are verified; individual stat frames are not yet extracted/verified.
- [3v3 Insane progression, January 2025, SuperMechs Community](https://community.supermechs.com/topic/10375-campaign-3v3-insane-starting-at-frozen-abyss/) documents player difficulty progression; qualitative only.
- [July 2026 player discussion](https://www.reddit.com/r/SuperMechs/comments/1v0k0cf) describes 3v3 Hard/Insane and revive difficulty; not quantitative server evidence.
- [September 2025 quest discussion](https://www.reddit.com/r/SuperMechs/comments/1nskdhk) and [community discussion](https://community.supermechs.com/topic/2972-can-someone-point-out-hottest-city-for-most-ennemis/) corroborate that a team encounter can count as a single enemy for the special quest; check native quest behavior before modifying.
- [January 2025 campaign guide](https://community.supermechs.com/topic/10441-an-in-depth-introduction-to-supermechs/) corroborates higher difficulty rewards and Fortune Box farming; exact probabilities are not established. Do not import data from modernized fan games.

## Next verification
1. Android LAB: establish test-only guest profile, check upgrade v74 → candidate v75 preserves saved data; load a new 2v2 and 3v3 boss slot and verify the actual native boss, opponents, victory/defeat, resume, currency and reward settlement.
2. Compare per-chapter/mode enemy loadouts, PR, HP, resistance and actual map layout with original captures and visual guides; where unsupported, document the local fallback and collect more evidence before changing balance.
3. Check native map selection vs. the owner's observation after switching an active mech, and reproduce the transition seen after resume. Keep Arena untouched.
4. Only after regression and runtime verification, coordinate the main merge, CI and release.
