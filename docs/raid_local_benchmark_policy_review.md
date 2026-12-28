# Local weekly Raid benchmark review (v1; not activated)

**Decision:** an offline guest has no genuine original/server competitor
population. Use a fixed, transparent merit bracket only for an explicitly
local competition, rather than inventing player names or treating a scrolling
prize preview as settlement. Native menu/claim/last-week header must visibly
identify the placement as local (e.g. LOCAL RAID / LOCAL PLACEMENT).
The future real server must use its own standings, tie-break and reward
settlement, not these local anchors.

## Scoring

The public gameplay samples have perfect or undamaged scores 1300, 2600,
3900 and 5200 for tiers 1–4. Observed 6344 (T5) and 6754 (T6) rule out a
universal 6000 cap. Local ceilings 6500/7800 extrapolate 1300 increments;
they are not proved official maxima. The tentative common policy uses
the existing validated LocalRaidScoreEstimator with cap times normalized
HP loss (own-action 0.69, hostile-action 1, unattributed 1), rounded upward,
plus 48 points per positive opponent report entry. It does NOT treat hit
report count as known from video. This preserves a larger penalty for
enemy damage and avoids a pure net-HP scoring shortcut; the rule intentionally
fails closed on incomplete battle reports.

- A one-positive-entry hypothesis on the observed 2073→2072 T2 case
  predicts 2550 (observed 2550).
- The same hypothesis on T3 1907→1896 predicts 3829 (observed 3831).
- For solo T5 4085→3651, 432 own-action HP cost plus 2 other HP lost,
  one positive opponent entry predicts 5974 (observed 5975). Unknown
  event counts mean these are calibration examples, not held-out predictions
  or evidence of an exact formula.
- Public 2025 community controlled comparison of 56 HP damage reports
  1205 vs 1288 points, enemy vs backfire; max HP and report absent.
  No claim these coefficients reproduce that exact delta.
- Team report lacks reliable actor-by-slot attribution; conservative
  full-team net loss denominator and unknownWeight=1 remain approximations.
  Team footage does not establish exact score cap or event penalty.
- Repeat results replace only a lower prior best (existing ledger).
  Practice, incomplete terminal, an incompatible prior policy ledger,
  invalid tier or missing complete report must never settle weekly currency.

Other public cases do not have the full report needed for quantitative
validation. Record new native regression data before adjusting coefficients;
do not infer official score formula from close results on three hypotheses.

## Weekly settlement and economy

The local candidate spends no currency and cannot grant anything by itself.
The integer merit thresholds are chosen **locally**, not inferred original
rank cutoffs. The original public video prize amounts are used literally
for a handful of higher benchmark placements (1, 2, 3, 4, 9, 36, 59, 80).
Rank116 uses the historical 2018 observed award 111,050 / 150 solely as a
local price anchor, not a 2026 verification. Lower bracket prices are
design estimates. A public January 2026 community account of about 35 weekly
tokens after four stages and January 2024 account of 100–150 for most/all
stages inform conservative mid-table bounds, not exact rank economics.
Top prize requires at least 27,200 out of the modeled perfect-week 27,300.
Four perfect tiers total 13,000 (local placement 500; 50T); ordinary
four-stage results 9,000–12,999 get 35T. A perfect five-stage total
19,500 receives 150T at the high end; weak six-stage totals may rank lower
than a strong partial week. Amounts are candidates to tune against actual
progression and economy, not promises of identical original rewards.

Native integration:
1. Bind the policy ID durably at **new weekly ledger creation**; never
   retro-label old LAB practice, legacy or arbitrary saved scores.
2. Select LocalRaidBenchmarkPolicy.scorePolicy for proven full-map weekly
   result, not visual LAB. Only trust native audited full-map driver.
3. Preview uses local-merit-preview provenance, claimable=false; it cannot
   be consumed by LocalRaidSettlementDraft.freeze.
4. settlementRow only for a closed current logical week or immutable archived
   week; requires correct policy ID, sequential tier scores, integral caps,
   nonempty week. Freeze through LocalRaidSettlementDraft and persist before
   showing reward screen. For compatibility across upgrades, keep per-week
   historical policy IDs (including archive), do not reprice pending award.
   Freeze archived unfinalized weeks in ascending order before dropping or
   compacting history; the settlement watermark rejects older finalized
   weeks, so never process newer rows ahead of still-unsettled earlier rows.
5. Native UI label local and do not manufacture third-party leaderboard
   accounts. Final badge uses local benchmark place and original badge
   buckets. Actual claim must atomically save ledger + wallet (including
   tokens_bonus), then use the exact-object prepaid display binder. No
   native activation until combined Flex + Android verification.

## Tests

`node tests/test_raid_benchmark_policy.js` runs actual translated pure AS
methods: all 27,300 attainable integer totals (monotonic rank/gold/tokens
and exact threshold), public price fixtures, historical row, six cap
examples, damage and repeat-proof behavior, invalid inputs, active vs closed
week, archive after rollover, malformed archive, preview refusal, no-claim
empty week, wallet+settlement contract and duplicate after restart.
This is source-only; Flash VM compilation and Android UI/runtime are a
separate test by the native integration owner. No change to prior shared
hooks, native default flags, APK, server or production saves.
