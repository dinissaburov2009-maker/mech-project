# Local Clan War polish: evidence labels and stale target guard

Source-only descendant of ec768ce8. Dot 67 retains the single native battle
path; this review does not install a second controller or alter common hooks.
Panel and controller remain default-OFF. No APK, no payout, no score formula
or save schema changes.

- `validSummary` checks archived round score/count arrays, cap ranges, ratio
  consistency, owner participation limits, and outcome against actual evidence.
  Malformed archived data fails closed without writing or resetting the save.
- `displayScore` distinguishes absent verified attacks (dash, explained by
  footer) from an observed zero (0%). Combined side with only one observed
  round is PARTIAL with empty bar. Verified results retain their actual ratio.
  Last War preserves UNRESOLVED unless both sides have evidence both rounds.
- Target screen distinguishes not attacked, verified zero and consumed attempt
  without evidence (quit or abandon). It cannot display a fictional zero as
  measured damage. A visible opponent pins week, round, index, ID and frozen
  lineup. At battle click, refresh then reject an outdated/changed target or
  exhausted/used attempt. Refresh overview before selecting targets, including
  across the old round's midnight boundary. This does not bypass the native
  reservation requirement.

Verification: 265 model, 116 cycle/store, 73 roster/controller, 38 native proof,
75 panel linkage/presentation source checks (567 total). Standalone Apache Flex
4.16.1 all seven War helpers compiled; not Android runtime. Tests cover no
result vs zero, partial/observed aggregate, invalid arrays/ratios/outcome,
fail-closed archived save, target rollover and stale selection. Need actual
stock text/clipping, rollover, cold reopen and real combat on the combined
native driver. Exact original loot and score formula still unverified.
