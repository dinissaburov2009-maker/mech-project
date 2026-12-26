# Team campaign parity review (from v98)

Scope: 2v2 and 3v3 enemy progression, team maps, bosses, and durable campaign state. The original captured tables and observed map rows are retained; approximation is not a recovered server layout.

## Team map coherence

- 2v2 has 24 of 76 mission layouts visually reconstructed and 13 slots with mode-aware donor geometry from the corresponding 3v3 mission. 3v3 has 22 visual layouts and 16 corresponding donor slots. These are geometry observations, not exact live server strings; source-qualified entries remain unchanged.
- Nine independently compared same-location maps matched visual geometry. On the v98 base, for 127 location/difficulty pairs with no applicable observed map in either story, the two stories chose different templates solely due to the story salt. The new fallback uses the established 2v2 template index for both stories. It preserves every 2v2 fallback, typed observed map, mode-specific donor map, 1v1 map, and saved active mission layout.
- The 127 pairs are a stable native fallback approximation, not 127 newly recovered maps. Story-specific enemy power, team size, boss profile, difficulty multiplier, fuel, and rewards remain native/captured and unchanged.
- 38 2v2 world-map element labels are directly observed. When an untyped 3v3 tile has no own observed label, use the matching 2v2 label as an explicitly inferred fallback. Own labels and actual typed map tiles take priority; no exact original 3v3 label claim.

## Enemy progression and exact inputs

The original captured team PR ranges are 14–100 (2v2) and 50–130 (3v3). The PR for a specific mission is the same across modes. Normal difficulty multiplier ranges from 0.67 to 1.125 by mission; Hard is 1.5 and Insane 2.0. All distinct team PR windows have active torso, legs, side and top equipment for all three damage elements. Do not invent extra player-dependent HP scaling.

The original captured boss templates and vehicle body/leg records remain unchanged. Exact per-encounter opponent loadouts and unseen server map coordinates remain unknown. The existing native generator and team companion fallback continue to use captured PR and validated item records.

## Verification

The full logical 684 mission/mode matrix covers reachable enemy groups, one boss marker on boss stages, preserved captured reward/cost rows, 130 observed combinations, and 76 inferred same-location donor combinations. It additionally verifies that the 127 unobserved team pairs share legal native geometry and all three element windows remain available. Native Android playthrough and independent review remain separate gates.

## Native Android evidence on the isolated team review

- 3v3 Dry Lands main 2 Normal: v98 preview 3 fuel, 3300 gold, 2500 XP; actual 5×4/start18 with six tank-group tiles. Installation over that active synthetic save left every raw byte intact; cold reopen and resume retained the same map, all three HP values 2314/2024/2024, wallet, 44 inventory records, and fuel52. Confirmed abort and Continue restored the prior victory flag, cleared mission/layout, and awarded zero; one fuel regenerated naturally.
- Fresh replay of the same mission selected expected 5×6/start27 with three mixed groups, same preview and team stats, fuel53→50, no wallet or inventory changes. Saved tank encounter tile22 populated all three opposing slots with the same four native parts. Captured Heat tank body/legs PR52 with HP211+169 gave native HUD 380/380, matching the original Normal multiplier1.0.
- A separate first-clear 1v1 RAMBOY boss test on the economy review got stuck after lethal (negative HP, disabled native controls, no settlement). The recovery candidate adds a bounded mobile-only watchdog at the native FINISH announcement boundary and cancels it when an actual finisher is selected. It only restores the native FINISH interface if its buttons did not open; it does not select an action, alter damage, destroy a mech or grant rewards. Repeat bosses/ordinary encounters, Raid, tutorial, and Arena unchanged. Actual first-boss recovery test remains pending.
