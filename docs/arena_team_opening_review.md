# Local Arena: team opening prediction
Source-only branch derived exactly from 33c67d5fc9f568ca8e6d4990c75f676aa733ce99.
The old picker always chose the ordered 3v3 lineup 1/2/3 and one of three fixed
2v2 subsets by match ID. The new choice evaluates every legal ordered lineup
for the existing native bot roster. Player 1's actual selected order and
hidden modules/perks are never inspected. Only the visible torso, legs and
six visible side/top weapon positions of the whole picker roster are read.
The opponent can use its own equipment; unknown player modules are estimated
with a modest generic allowance. Direct damage/resistance, pressure on energy
and heat, regeneration/cooling, energy-free weapons and range flexibility
affect a qualitative matchup preference, not the native combat calculation.
The chosen lead is robust across possible visible opponents, and the reserve
lineup is evaluated for complementary coverage. Rank-dependent noise and
occasional imperfect preference create variety without changing native battle
stats, rewards, inventory, replay, or starting player. Native pick cards and
chosenMechIDs retain ownership; no save state is modified here.

## Proof
Actual source-translated deterministic helper tests: 138150 assertions across
6000 2v2/3v3 selections, with all six ordered lineups observed for each tested
rank cohort and legal two-slot fallback. Anti-energy counter selected as lead
405/500 rank-1 2v2 and 385/500 rank-1 3v3. Thermal near-tie selected preferred
lead 312/500; physical resistance preference confirmed. Older source tests:
8890 tactical-switch assertions, 40240 contextual legal-shot assertions.
Tests trap accesses to hidden modules/perks/current or chosen order and keep
original bot parts unchanged. No Android execution: integrated native picker,
actual first chosen mech, reserve cycling, replay and first-player must be
tested in the merged APK. Source changes are only LocalArenaTactics.as, two
confirmPick hunks in LocalArenaMatch.as (for parallel merge), plus test updates.
