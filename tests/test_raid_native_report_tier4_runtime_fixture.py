"""Recorded real synthetic Android 2v2 report-hook assertions, not a new game run."""
import json
from pathlib import Path
x=json.loads(Path("qa/raid-v111-native-report-tier4-evidence.json").read_text())
assert x["source_commit"]=="38a7cc6514eb89581874d94d63d7a1cff04782a6"
assert x["game_swf_sha256"]=="266f8316d6e8d0d29a7b29414098df0b5d1ebf3dfc205a1554a9475e78e36fc4"
s=x["snapshots"];base=s["report-tier4-resume"];prior=s["tier4-after1"]
for name,r in s.items():
    for k in ["profile_sha256","items_sha256","arena_sha256","item_count","wallet"]:
        assert r[k]==base[k],(name,k)
    assert set(r["changed_root_vs_resume"])<={"mechLocalRaidMapPractice","mechBaseSnapshot","mechBoxState"}
    assert r["sequence"]==2
for name in ["report-tier4-home","report-tier4-menu","report-tier4-resume"]:
    assert s[name]["pending"]==prior["pending"]
assert s["report-tier4-menu"]["raw_sha256"]==base["raw_sha256"]
v=s["report-tier4-victory"];q=v["last"];assert v["pending"] is None and q["outcome"]=="win" and not q["evidence"]["partial"]
e=q["evidence"]["events"];assert len(e)==5 and e[0]==prior["pending"]["evidence"]["events"][0]
expected=[(26,2246,2137,1,1,979,3),(6,2137,1917,4,4,1441,5),(2,1917,1697,4,4,1262,5),(4,1697,1315,58,4,1841,6)]
for a,(cell,h0,h1,enemy,n,player,m) in zip(e[1:],expected):
    assert a["added"]==[cell] and a["before"]==[[h0,2360],[2360,2360]] and a["after"]==[[h1,2360],[2360,2360]]
    r=a["report"];assert r["cell"]==cell and r["result"]=="youWon"
    z=r["summary"];assert z["completeActionStream"] and z["hpAttribution"] is None and z["team"]==2
    assert z["opponent"]["rawPositiveDamage"]==enemy and z["opponent"]["positiveEntries"]==n
    assert z["player"]["rawPositiveDamage"]==player and z["player"]["positiveEntries"]==m
for name,k in [("report-tier4-stable2",2),("report-tier4-check",3),("report-tier4-check2",4),("report-tier4-final",5)]:
    assert s[name]["pending"]["evidence"]["events"]==e[:k]
for name in ["report-tier4-continue","report-tier4-return"]:assert s[name]["pending"] is None and s[name]["last"]==q
print("PASS recorded actual native report hook Tier4 cross-build: 4 new reports, 5 groups, two HP rows, full win, zero profile/item/Arena changes.")
