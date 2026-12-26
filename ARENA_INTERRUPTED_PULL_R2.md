# Local Arena interrupted movement R2 (review only)

Exact parent v99: 099a577f3ef52fe2cb1e274ec246fc14025f2008.
Owner observed a bot visually leave the board after recoil. Baseline stationary edge Recoiler did not reproduce escape. Native push handler normally adds distance*scaleX for `_pushMeFromBack` pulls; `endCurrentPush()` always subtracts. At x100/scale+1/distance200 expected x300, original forced completion x-100; at x1900/scale-1/distance200 expected x1700, original x2100.

This review changes only the interrupted-final-x arithmetic instruction in native `BMMechBattleData.endCurrentPush`, selecting original normal-completion addition only for fromBack, local Arena, not replay. Other cases subtract exactly as before. No asynchronous reconciliation, no logical clamp, no changes to weapons or stats, push calculation, ordinary movement, current steps, timer cleanup, or callback. No assertion that the owner's exact bug was reproduced.

Full native v99 suite passes. Independent exact compiled branch interpreter executes the actual AVM2 instructions, 864 cases, and compares unchanged related native methods. Candidate SWF SHA256 `66fa1a4b897ce09545a9ef8f10f962c32217c89f7acb4743cca0fd3aa8652f3f`. Actual Android regression and controlled interrupted movement test pending. Not integrated or released.
