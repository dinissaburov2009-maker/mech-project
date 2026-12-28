# Additional Raid evidence — Round 3, Round 4 and replays

Extends `data/raid_video_observations.json` and `docs/raid_video_review.md` (pin 26767255). Three additional owner-supplied videos, ~32 minutes, reviewed visually; previous five videos ~42 minutes. No media or personal screenshots are included. `data/raid_additional_video_observations.json` gives seven more round/tier records, and `data/raid_public_replay_leaderboard_observations.json` gives the eighth video, repeat ledger fixtures and 44 unique observed rank-prize rows. In total 23 records including corroborations, 15 distinct map geometries. All map cells are nonoverlapping/in bounds. Theme/shape labels are visual, not native codes; exact enemy inventory IDs and hidden rules remain unverified.

## Round 3 Tier 5 (2024)

[Video](https://www.youtube.com/watch?v=hGrfayrK2H8). 2v2 in BATTLE at 24s. Same 5×5 including gate row as Round 1 solo Tier5; start23, groups tank18, ordinary6/10, boss8, orange blocks7/9/12/13/14. Unlike the 7×6 Round5 2v2 board. All eight enemy HUDs verified. HP/E/H; resistance E/H/P:

| Cell | Unit | HUD time s | Stats | E/H/P |
|---|---|---:|---|---|
|18|Tank 1|33|740/356/304|7/5/5|
|18|Tank 2|69|740/356/304|7/5/5|
|6|W4R-DOG 1|91|1380/378/322|26/7/7|
|6|W4R-DOG 2|138|1376/418/322|26/7/7|
|10|R-Age Machine 1|180|1380/378/322|26/7/7|
|10|R-Age Machine 2|225|1376/418/322|26/7/7|
|8|BASE DEFENDER MARK 5 1|257|1432/322/498|7/5/7|
|8|BASE DEFENDER MARK 5 2|317|1980/418/322|5/7/7|

Active HP1849→1705→1561→1417→1231→1087. Four self-costs −144 each (34.5/93/182/317–318) explicitly confirmed from item tooltip/action; hostile hits −121 and −65 at264.3/265, exact total loss762=576 own+186 enemy. Reserve HP not observed. Stable BEST SCORE **6344**, 10550G at358–362, actual gold delta confirmed, token delta zero; first-clear preview 10000G+6T. Score above6000 directly falsifies 6000 as universal T5 cap. 6500 plausible but not proved. Existing estimator remains LOCAL-only, no forced hidden coefficients.

## Round 4 all tiers (2021)

[Video](https://www.youtube.com/watch?v=MCmHl7jq40g). All six boards differ from prior nine geometries. Team sizes 1/1/2/2/3/3, compared with R1 1/1/1/1/1/1 and R5 1/1/1/2/2/3. Last portion after 990s is campaign, not raid. One-based row-major, gate row included where observed. Exact cells and HUD resistance values in JSON.

| Tier | Board rows × cols / start | Groups | Distinct visible HP/E/H profiles | Score | Gold/popup |
|---|---|---|---|---:|---|
|1|5×5 / 23|tank18, ordinary13, boss3|107/45/45,184/30/24,215/73/52|1300 (62.05s)|replay no payout shown|
|2|5×7 / 32|tank23,27; wheeled25; ordinary1,7; boss11|242/108/108,176/72/72,437/78/86,512/197/122|2600 (114.2s)|5275G +2T|
|3|6×7 / 39|tank15,20,32; ordinary9,14; boss3|tank393/147/147; ordinary825/107/117+797/137/117; boss641/194/294+528/117/161|3869 (250.3s)|7385G +4T (251.075s)|
|4|6×5 / 28|tank15,23; ordinary1,3; boss21|tank448/150/150; ordinary853/160/190+921/170/170; boss1008/260/180+923/180/170|5150 (397.3s)|equal replay, no payout|
|5|6×9 / 50|tank40,42; ordinary30,34; boss5|tank884/304/304; ordinary1740/362/342,1804/362/322,1820/342/342; boss1504/478/402,1998/242/516,1824/362/342|6333 (705s)|10550G +6T|
|6|6×7 / 39|six tanks15–20; ordinary6; boss7|tank1192/394/394; ordinary2440/444/444,2440/470/418,2332/444/470; boss2218/418/542,1822/1046/470,3046/514/668|6567 (988.5s)|replay score only|

Map evidence t42/66.5/118/254.5/401/715.7. Repeated sampled team members are not claimed as individually observed at every cell. R4 T6 exact ordinary and boss trio HUD matches R7 3v3 despite different board; useful independent confirmation of roster family. T3 token counter showed 3 during animation, final stable popup 4 at251.075. T5 6333 is independent score above6000. Final R4 current leaderboard t989.5 rank2 week25644, rank1 week26396; score from montage cuts may not sum to later week best because replays can alter earlier wins, so do not fit max/caps from subtracting them.

## Same-week real replay evidence and current leaderboard

[Guided Servant 2023](https://www.youtube.com/watch?v=QT9OZWmMHmk) is the highest-value scoring source because it shows three consecutive **replays** of the same Tier5 and updated rank. Same Round1 geometry and HUD (round not explicitly shown); ordinary displayed name varies per replay despite identical stats. Starting best4318 t39; prior total16556 rank59 t30. Exact:

| Attempt | Result UI / score | Active HP remaining of 2135 | Retained best | Weekly total | Rank | Displayed prize G/T |
|---|---|---:|---:|---:|---:|---|
| prior | current best 4318 | unknown | 4318 | 16556 | 59 | 138000/150 |
|1 t142/147|SCORE4103|1745|4318|16556|59|138000/150|
|2 t247/252|BEST SCORE4686|1866|4686|16924|45|148750/175|
|3 t355/360|BEST SCORE4948|1979|4948|17186|36|157650/175|

All three replays gold/token balances unchanged. Improvement 4686−4318=368 and 4948−4686=262 exactly match weekly total increases. Underlying earlier tier aggregate12238 is all that can be recovered, not individual scores. Changed equipment and actions, no controlled causal score formula. Animated interim number 4111 at t246 is not a settled score. Distinct UI SCORE vs BEST SCORE proven. `tests/test_raid_video_public_replay_ledger.js` executes existing `LocalRaidProgress.as` in translated-runtime test against this independent evidence: 81 assertions PASS, exact recorded totals, lower score does not replace best, firstClear false on all replays, duplicate callback rejected and archive retained. Earlier tier partition artificial and labeled as such. This is a source-only ledger test, not a native Android run or activation.

### Public cross-source weekly ranking

The 2021 Round4/Round5 and 2023 Guided Servant public footage shows identical prize rows at the same rank when overlaps are available (for example ranks2/4/5/7/63). Equal scores in Round4 tier1 leaderboard t63 (all top rows 1300) have distinct rank prizes: unknown exact tie-break, not shared rewards. Current Raid prize previews are not wallet credits. The public community wiki [Raid overview](https://moegirl.uk/Super_Mechs) corroborates six playable days, improve best per tier and sum scores, rank-dependent settlement, but exact anchor, seventh-day length and hidden coefficients are not verified in these public videos. JSON stores 44 distinct rank-prize observations; do not extrapolate exact missing brackets.

## What still genuinely needs evidence (no more general walkthroughs)

- Actual end-of-raid reward/claim popup and wallet delta; final rank and listed reward; full rank table/brackets still incomplete, only collect targeted scroll screenshots if convenient. No need whole-week video. Current screenshots show same rank prizes persisted since 2021; rank-prize estimates between anchors must be visibly local.
- Controlled original Tier1 repeats with same build/start HP: clean run; same HP loss only from own backfire versus enemy; ideally split the same hostile HP loss across one versus multiple hits. Capture exact initial/final HP and settled result; do not make user replay every Tier. [April 2025 community controlled comparison](https://www.reddit.com/r/SuperMechs/comments/1k91p5v/) reports equal56 HP net loss scored1205 enemy vs1288 backfire, and [2023 community discussion](https://www.reddit.com/r/SuperMechs/comments/1265rl7/) reports potentially additional enemy-event penalty. These are independent community observations, not official coefficients. [2024 corroboration](https://www.reddit.com/r/SuperMechs/comments/1gfg0e3/) supports T1 1300 max. Exact higher-tier maxima remain unproved; T5 at least6344, T6 at least6754. No need another full boss walkthrough.
- Native item IDs/slot rosters: map + HUD observations adequate to construct a **versioned visual target catalog**, checking exact original server captures and local equipment database, then native Android testing. Visual evidence is not sufficient to assert identical native item IDs or hidden server data. Preserve captured #467/#468. No main/server/APK changes in this branch.
