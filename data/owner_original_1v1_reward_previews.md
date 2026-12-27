# Original 1v1 mission reward preview cross-check

Owner provided seven chapter archives on 2026-12-27, containing 228 original-game
screenshots (21, 33, 30, 33, 33, 48, 30). Numbers were read from the reward
panel; mission titles, selected Normal/Hard/Insane tab, reward glyphs and
Battle/Locked buttons were independently classified and visually checked.
All 76 unique mission locations have all three difficulties. No original
image or player/account information is included in this repository.

Comparison against both captured tables at base commit
`7213239f6b72a62f98fe71bc3f50b0d565bdd693`:

- 228/228 base gold, XP, and displayed Mix box range match.
- 101/101 visible first-clear tokens match; 127 are not displayed, generally
  when already cleared. Owner separately confirmed 1/2/3 ordinary,
  2/3/4 side, 5/10/15 boss first-clear tokens in 1v1.
- 153/153 visible fuel costs match, 75 Locked buttons don't show a cost.
- 219 previews show possible 0–1 Mix box; nine show no Mix box:
  chapter 1 main missions 1/2 and chapter 2 side mission 1 (all difficulties).
- Preview range is eligibility, not exact probability or box contents.
- Additional map-object coins, actual settlement, progression, internal
  mission layouts and 2v2/3v3 are outside this evidence.

The build generator reads captured rows in scripts/fix_admin.py;
tools/local_campaign.py exposes the generated values in the native preview.
No reward adjustment is justified by these screenshots. Regression:
`python tests/test_owner_original_1v1_reward_previews.py`.
