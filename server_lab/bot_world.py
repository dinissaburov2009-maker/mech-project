"""Private-world scheduling prototype, no network or player accounts.

This is a bounded *local aggregate simulation*, not the native combat engine,
not the official server, and not connected to the game.  Item builds come from
verified original catalog profiles; virtual training credits/scheduling and
outcomes are deliberately local hypotheses.  SQLite provides an executable
transactional reference for a later D1-backed service.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from offline_arena_bots import ARCHETYPES, profiles, review  # noqa: E402

NAMES = ("Raven", "Atlas", "Copper", "Echo", "Nova", "Valkyrie", "Circuit", "Granite")
POPULATION = 1000
MAX_BATCH = 200
MAX_PROGRESS = 125
TRAINING_COST = 5  # virtual aggregate-simulation currency; not game gold
SCHEMA = """
CREATE TABLE IF NOT EXISTS world_meta (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1), seed TEXT NOT NULL,
  population INTEGER NOT NULL, seq INTEGER NOT NULL DEFAULT 0,
  last_clock INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS bots (
  id INTEGER PRIMARY KEY, nickname TEXT NOT NULL UNIQUE,
  archetype INTEGER NOT NULL CHECK(archetype BETWEEN 0 AND 5),
  progress INTEGER NOT NULL CHECK(progress BETWEEN 1 AND 125),
  experience INTEGER NOT NULL CHECK(experience>=0),
  skill INTEGER NOT NULL CHECK(skill BETWEEN 0 AND 100),
  build_index INTEGER NOT NULL CHECK(build_index>=0),
  training_credits INTEGER NOT NULL CHECK(training_credits>=0),
  wins INTEGER NOT NULL CHECK(wins>=0), losses INTEGER NOT NULL CHECK(losses>=0),
  next_active INTEGER NOT NULL, revision INTEGER NOT NULL CHECK(revision>=0)
);
CREATE INDEX IF NOT EXISTS bots_activity ON bots(next_active,id);
CREATE INDEX IF NOT EXISTS bots_progress ON bots(progress,next_active,id);
CREATE TABLE IF NOT EXISTS world_matches (
  id INTEGER PRIMARY KEY, played_at INTEGER NOT NULL,
  a INTEGER NOT NULL REFERENCES bots(id), b INTEGER NOT NULL REFERENCES bots(id),
  winner INTEGER NOT NULL REFERENCES bots(id),
  a_progress INTEGER NOT NULL, b_progress INTEGER NOT NULL,
  a_build INTEGER NOT NULL, b_build INTEGER NOT NULL,
  CHECK(a<>b), CHECK(winner=a OR winner=b)
);
"""


def number(seed: str, *parts: object) -> int:
    data = json.dumps([seed, *parts], separators=(",", ":"), ensure_ascii=True).encode()
    return int.from_bytes(hashlib.sha256(data).digest()[:8], "big")


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def next_interval(seed: str, bot_id: int, seq: int) -> int:
    # 3–18 simulated hours, independent of how often the scheduler runs.
    return (3 * 3600 + number(seed, "interval", bot_id, seq) % (15 * 3600 + 1))


def nickname(bot_id: int) -> str:
    return f"BOT: {NAMES[(bot_id-1)%len(NAMES)]}-W{bot_id:04d}"


def rank_caps(progress: int) -> int:
    # Local prototype uses monotonic PR budget, never modifies item stats.
    return clamp(round(5 + (progress-1) * 145 / 124), 5, 150)


def initial_build(archetype: int, progress: int) -> int:
    rows = profiles()[archetype]
    return max(i for i, row in enumerate(rows) if row[0] <= rank_caps(progress))


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(path, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(SCHEMA)
    return con


def initialize(con: sqlite3.Connection, seed: str, start: int, population: int = POPULATION) -> None:
    if not seed or len(seed)>128 or not 2 <= population <= POPULATION or start < 0:
        raise ValueError("Invalid world parameters")
    con.execute("BEGIN IMMEDIATE")
    try:
        existing=con.execute("SELECT * FROM world_meta WHERE singleton=1").fetchone()
        if existing:
            if existing["seed"]!=seed or existing["population"]!=population:
                raise ValueError("Existing world identity differs; refusing reseed")
            if con.execute("SELECT COUNT(*) FROM bots").fetchone()[0]!=population:
                raise ValueError("Incomplete bot population; refusing reseed")
            con.commit(); return
        con.execute("INSERT INTO world_meta VALUES (1,?,?,0,?)", (seed,population,start))
        rows=[]
        for bot_id in range(1,population+1):
            archetype=number(seed,"archetype",bot_id)%6
            progress=1+(bot_id-1)*124//max(1,population-1)
            skill=number(seed,"skill",bot_id)%101
            ix=initial_build(archetype,progress)
            due=start+number(seed,"initial-activity",bot_id)%(18*3600+1)
            rows.append((bot_id,nickname(bot_id),archetype,progress,0,skill,ix,0,0,0,due,0))
        con.executemany("INSERT INTO bots VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",rows)
        con.commit()
    except BaseException:
        con.rollback();raise


def opponent(con: sqlite3.Connection, actor: sqlite3.Row, event_at: int) -> sqlite3.Row | None:
    # Nearby progression first. A bot can enter a simulated private match only
    # if its scheduled activity is within the next three hours. No real-time
    # online status is inferred or claimed.
    return con.execute("""SELECT * FROM bots WHERE id<>? AND next_active<=?
      AND abs(progress-?)<=8 ORDER BY abs(progress-?), next_active,id LIMIT 1""",
      (actor["id"],event_at+3*3600,actor["progress"],actor["progress"])).fetchone()


def model_score(bot: sqlite3.Row, other: sqlite3.Row) -> int:
    # Aggregate match outcome only; these are neither HP/damage bonuses nor an
    # assertion of true game combat. Native combat will replace this estimator.
    power=profiles()[bot["archetype"]][bot["build_index"]][0]
    other_power=profiles()[other["archetype"]][other["build_index"]][0]
    style=4 if (bot["archetype"]//2-other["archetype"]//2)%3==1 else 0
    return 3*(power-other_power)+bot["skill"]-other["skill"]+style


def update_bot(con: sqlite3.Connection, bot: sqlite3.Row, win: bool, seed: str, seq: int, at: int) -> None:
    progress=clamp(bot["progress"]+(1 if win else -1),1,MAX_PROGRESS)
    credits=bot["training_credits"]+(2 if win else 1)
    index=bot["build_index"]
    rows=profiles()[bot["archetype"]]
    # Training progression steps only through existing validated catalog
    # profiles, and only when its new rank budget permits the next profile.
    # Inventory/loot and real game currencies are deliberately untouched.
    if credits>=TRAINING_COST and index+1<len(rows) and rows[index+1][0]<=rank_caps(progress):
        index+=1;credits-=TRAINING_COST
    con.execute("""UPDATE bots SET progress=?, experience=experience+?, build_index=?,
      training_credits=?,wins=wins+?,losses=losses+?,next_active=?,revision=revision+1
      WHERE id=? AND revision=?""",(progress,2 if win else 1,index,credits,int(win),int(not win),
           at+next_interval(seed,bot["id"],seq),bot["id"],bot["revision"]))


def advance(con: sqlite3.Connection, now: int, max_matches: int=MAX_BATCH) -> dict:
    if now<0 or not 1<=max_matches<=MAX_BATCH:
        raise ValueError("Invalid simulation clock or batch size")
    con.execute("BEGIN IMMEDIATE")
    try:
        world=con.execute("SELECT * FROM world_meta WHERE singleton=1").fetchone()
        if not world:raise ValueError("World not initialized")
        if now<world["last_clock"]:
            con.rollback();return {"matches":0,"deferred":0,"clock_rollback":True}
        seed,seq=world["seed"],world["seq"]
        played=deferred=0
        # Bound both matches and no-op scheduling attempts. A long idle gap
        # becomes incremental batches, never thousands of resident processes.
        for _ in range(max_matches*2):
            if played>=max_matches:break
            a=con.execute("SELECT * FROM bots WHERE next_active<=? ORDER BY next_active,id LIMIT 1",(now,)).fetchone()
            if not a:break
            at=a["next_active"]
            b=opponent(con,a,at)
            if not b:
                con.execute("UPDATE bots SET next_active=?,revision=revision+1 WHERE id=?",(at+3600,a["id"]))
                deferred+=1;continue
            # Event time is the later scheduled activation (not future relative
            # to the observation clock). If a nearby bot is not yet due, wait.
            event_at=max(at,b["next_active"])
            if event_at>now:
                con.execute("UPDATE bots SET next_active=?,revision=revision+1 WHERE id=?",(event_at,a["id"]))
                deferred+=1;continue
            seq+=1
            chance=clamp(50+model_score(a,b)//4,10,90)
            win=number(seed,"match",seq,a["id"],b["id"])%100<chance
            con.execute("INSERT INTO world_matches VALUES (?,?,?,?,?,?,?,?,?)",(seq,event_at,a["id"],b["id"],
                a["id"] if win else b["id"],a["progress"],b["progress"],a["build_index"],b["build_index"]))
            update_bot(con,a,win,seed,seq,event_at);update_bot(con,b,not win,seed,seq,event_at);played+=1
        con.execute("UPDATE world_meta SET seq=?,last_clock=? WHERE singleton=1",(seq,now))
        con.commit();return {"matches":played,"deferred":deferred,"clock_rollback":False}
    except BaseException:
        con.rollback();raise


def summary(con: sqlite3.Connection) -> dict:
    row=con.execute("SELECT COUNT(*) n,sum(wins) wins,sum(losses) losses,min(progress) lo,max(progress) hi,sum(experience) xp FROM bots").fetchone()
    return dict(row)|{"matches":con.execute("SELECT COUNT(*) FROM world_matches").fetchone()[0],"kind":"local aggregate bot simulation, not native combat"}


def validate_catalog(con: sqlite3.Connection) -> None:
    for bot in con.execute("SELECT * FROM bots"):
        row=profiles()[bot["archetype"]][bot["build_index"]]
        if review(row[3],ARCHETYPES[bot["archetype"]][1])!=row:
            raise AssertionError(f"Invalid native-catalog build for bot {bot['id']}")


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db",type=Path);parser.add_argument("--seed",default="local-world-lab-v1")
    parser.add_argument("--start",type=int,required=True,help="Unix seconds for deterministic initial world")
    parser.add_argument("--hours",type=int,default=24);parser.add_argument("--batches",type=int,default=10)
    args=parser.parse_args()
    if args.hours<0 or not 1<=args.batches<=100:parser.error("Invalid bounded run")
    # Native catalog paths are repository-relative.
    import os;os.chdir(ROOT)
    con=connect(args.db);initialize(con,args.seed,args.start)
    for _ in range(args.batches):
        result=advance(con,args.start+args.hours*3600)
        if not result["matches"] and not result["deferred"]:break
    validate_catalog(con);print(json.dumps(summary(con),sort_keys=True));con.close()

if __name__=="__main__":main()
