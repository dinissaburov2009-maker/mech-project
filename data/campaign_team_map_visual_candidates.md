# Paired team board candidates

Two owner-supplied visual copies of JIYOON's complete team campaign guides:
2v2 (`NNuzNh0RHBg`) and 3v3 (`VeJ2p5u7zOc`). Times in CSV are
zero-based seconds of the visible map, cross-referenced to the historical
paired index. No raw media is stored or distributed here.

The candidate grids independently match visible rows, columns, entry tile,
objects, blocked boundary cells and enemy-group positions in the two guide
frames. Native map object identifiers were mapped by comparing their art to
existing observed grids and the client's native object database. Tile IDs
are one-based row-major. Tall building art can extend beyond its anchor.
SI1 stepped bunkers were cross-checked against the established chapter 2 main 4, chapter 1 side 1, and chapter 5 main 4 registry frames (2v2 t=130, 80, 510 seconds), and enemy element for the three additional boards was cross-checked against the map and HUD observations. The loader validates native code existence, disjoint occupancy, entry and
four-neighbor reachability of enemies and loot. These are reconstructed
candidates, **not server-exported layouts**. Difficulty is not displayed on
these frames; the project uses mode-neutral shared geometry candidates for
regular boards, not a proof of equality across difficulties. This does not
establish enemy counts within groups, stats, equipment, rewards, or loot
probabilities. The stronger existing explicitly scoped maps are retained.

Thirty-four previously uncovered team locations selected. Sixty-eight
story-specific registry rows (each candidate expanded to both team stories);
up to 204 mode/story cases use this geometry rather than a generic fallback.
No solo layouts changed. In all 34 selected boards the typed group sprite
element is corroborated by the unique highest resistance visible in a 3v3
HUD panel. This corroboration does not identify any unshown equipment.

## Evidence-only pair locations

Two indexed paired locations remain unresolved. Visible object geometry in
both guide frames is consistent, but avatar position and actual entry are
not demonstrably the same. Therefore no runtime grid has been added for
either; existing fallback remains intact.

| Location | 2v2 second | 3v3 second | Observed geometry and blocker |
|---|---:|---:|---|
| Chapter 2 side 2 | 190 | 202 | Seven visible columns; top crates and blue cylinders, interleaved energy mech/tank groups, lower stacked bunkers and tall blue structures. Avatar is partly obscured by the lower-right subtitle and appears near a blocked laser span rather than the center gate. The correct native start is not confirmed. Adjacent frames at 189/191 and 201/203 show the same obstruction. |
| Chapter 2 side 3 | 202 | 214 | Seven visible columns; upper stacked bunkers and energy mech groups, middle sandbag rows, lower square structures, crates and energy tank groups. Avatar stands one row above the open bottom gate (center column). The frame may represent movement after entry, so the native start remains uncertain. |

Runtime playthrough and comparison with original difficulty-specific mission
maps remain necessary.
