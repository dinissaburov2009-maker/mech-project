# Original 2v2 video evidence and paired 2v2/3v3 map index

Source: JIYOON, [Full 2v2 Campaign Guide](https://youtu.be/NNuzNh0RHBg), published 2024-01-24. Owner supplied a 640×360 copy (15:08.908); only visual frames inspected. No video, audio or raw screenshots are included here.

- All 76 mission labels visually verified (7/11/10/11/11/16/10 locations).
- Manually transcribed 276 HUD panels across all 76 missions: 137 paired panels and two individual observations (Lost Valley side3 mech and Overlord's Den main6 tank). No second card was invented for either single observation. Record max HP/E/heat and displayed resistances, not depleted values or exact equipment IDs.
- The selected difficulty is not visible in the montage. Captured Normal PR/multiplier and rounded original vehicle torso+leg give exact HP/E/H for 17 of 58 tank-role frames. Each of the remaining 41 fits a single effective scale at the captured PR, but not the captured Normal scale. These are comparison data, not a basis for overwriting current difficulty settings without more evidence.
- Independently compared the matching 76 boards from the 2v2 and 3v3 2024 guides. Same visible arrangement of walls, structures, loot, enemy group tiles and player entry location at each matching mission. Group members differ (two or three), HUD values and enemy equipment differ. This is a visual correspondence, not byte-identical server layout strings, nor proof that 1v1 shares these maps.
- The prior repository candidate list covered 29 2v2 and 25 3v3 location rows, 40 distinct chapter/path/mission keys. The paired source now indexes all 76 shared geometries (36 with neither prior candidate). Existing candidates must still be checked against full board and native object codes; 36 new geometries need decoding before any runtime changes. A paired index is not proof of 100% map restoration.
- Tests: `python tests/test_original_2v2_video_hud.py`, `python tests/test_original_3v3_video_hud.py`. No gameplay or APK change.
