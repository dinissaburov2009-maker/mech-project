# Original 1v1 Insane boss board geometry — visual evidence

Source: owner-supplied 2024 video `Cywnzaxvo9Q`, full pre-action board frames indexed in `original_1v1_insane_boss_board_index.csv`. No source photographs or video are redistributed. Coordinates are one-based row-major, from the top left; final gate row included.

Six boards (chapters 2–7) were visually transcribed from the unobstructed near-entry frame. The immediately following gate frame independently places the arriving player on the center opening. Two overlapping tank/mech pairs at SC7 and FA7 are counted as separate cells (upper tank, lower mech), not as a team: the first SC encounter at 81s shows a Tank, and the first FA encounter at 281s shows the central Buggy. Chapter 1 is excluded: the montage overlays the left side.

This is geometry evidence, not an exact original server string or a new runtime override. `ME` (mech), `TK` (tank), `JP` (buggy), and `BS` (boss) indicate native generic encounter roles, not element variants; the red Insane map appearance alone cannot establish element. `BUNKER`, `ROUND`, `CYLINDER`, `SQUARE`, `TRIANGLE`, `RAMP`, `TOWER3`, `WINGS` are descriptive structure silhouettes, deliberately not asserted as native symbol IDs. `L1/2/3`, `CA2/3`, `CB1`, `X1`, and `XX` are visually distinguishable loot/crate/block groups and gate blocks.

OD8 at 766s independently corroborates all occupied cells and roles of the existing 830s candidate including the four lower structures and two outer tanks, previously read after some destruction. The test compares generic roles and silhouettes to the existing native map: B1→BS, M2→ME, T2→TK, SI1→BUNKER, SB1→WINGS. It does not assert new exact typed elements or alter the existing candidate.

Validation: each board has one boss and one start, no overlapping occupants, valid coordinate ranges, confirmed center gate, and all mandatory encounters are four-neighbor reachable through clear or destroyable cells while X1/XX remain blocked. The runtime adapter and APK remain unchanged pending native asset/element reconciliation.
