# Private bot world: local transactional prototype

This standalone Python/SQLite lab is the first scheduler/persistence test for a future private 1,000-bot world. It is not connected to the client or to any official service, does not implement synchronous native combat, and does not create player accounts, send network requests, or deploy infrastructure. Every identity is visibly prefixed `BOT:`.

## Run

From the repository root:

```sh
python -m unittest discover -s server_lab -p 'test_*.py' -v
python server_lab/bot_world.py /tmp/local-world-lab.sqlite --start 1798000000 --hours 168 --batches 70
```

The persistent DB holds 1,000 unique bot IDs and names, six catalog-derived archetypes, validated equipment profiles (906 total variants), simulated progression, training credits, win/loss counts, deterministic activity times, revisions and a match ledger. The scheduler processes up to 200 matches per transaction, pairs nearby progression among due bots, advances deterministic activity times, detects clock rollback, and never needs one real-time process per bot. A retry/reopen uses the same durable state, not a fresh population.

The aggregate win/loss estimator and training-credit rules are explicitly local hypotheses, not official combat, reward odds, upgrade costs or server formulas. Training chooses only prevalidated original item profiles; it never changes native item stats, awards in-game gold/tokens, or imports real user data. These tests are not proof that the bots can fight the physical game, improve actual tactics, or maintain a shared real Arena roster.

## Verified local run

One seed from a clean synthetic SQLite database, 168 hours simulated in bounded batches: **1,000/1,000 bots active**, **7,473 matches**, exactly 7,473 wins and losses, rank progression 1..125. Two automated tests passed: deterministic persistence/restart across seven observed days, unique identities, catalog validation, upgrade steps, bounded batches, one settlement per match, same-clock exhaustion and clock rollback.

## Integration still required

- Port this intentionally isolated state model and transactional semantics to the selected private durable store (e.g. D1 with an atomic scheduler), with retention, load testing and a real opponent selection service.
- Establish voluntary authentication and friend invitations with no user SOL or password transfer; server-owned battle rooms and versioned authoritative native-mechanics rules. A deterministic aggregate match is *not* enough for a real PvP result. Native battle events and replay records remain the source of truth for actual local matches.
- Implement the bot inventory and growth economy separately from these abstract credits, shared clans/events/raid identity, and real legal action AI; measure and calibrate before exposing it as live game behavior. Preserve offline game and current 158 local rivals until the new backend is independently verified.
- Confirm connectivity on the owner's and friend's devices before deployment. No service is provisioned or billable in this lab.
