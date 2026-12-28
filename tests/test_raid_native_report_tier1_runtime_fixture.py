"""Recorded real synthetic Android report-hook assertions, not a new game run."""
import json
from pathlib import Path
x=json.loads(Path("qa/raid-v111-native-report-tier1-evidence.json").read_text())
assert x["source_commit"]=="38a7cc6514eb89581874d94d63d7a1cff04782a6"
assert x["game_swf_sha256"]=="266f8316d6e8d0d29a7b29414098df0b5d1ebf3dfc205a1554a9475e78e36fc4"
s=x["snapshots"];base=s["report-resume"];prior=s["raid-stopped"]
for name,r in s.items():
    for k in ["profile_sha256","items_sha256","arena_sha256","item_count","wallet"]:
        assert r[k]==base[k],(name,k)
    assert set(r["changed_root_vs_resume"])<={"mechLocalRaidMapPractice","mechBaseSnapshot","mechBoxState"}
    assert r["sequence"]==1
for name in ["report-cold-home","report-cold-menu","report-resume"]:
    assert s[name]["pending"]==prior["pending"]
assert s["report-cold-menu"]["raw_sha256"]==base["raw_sha256"]
p=s["report-stable2"]["pending"];assert p["progress"]==[18,15]
assert p["evidence"]["events"][0]==prior["pending"]["evidence"]["events"][0]
a=p["evidence"]["events"][1]
assert a["before"]==[[941,941]] and a["after"]==[[888,941]]
r=a["report"];assert r["cell"]==15 and r["result"]=="youWon"
z=r["summary"];assert z["completeActionStream"] and z["opponent"]["positiveEntries"]==0 and z["opponent"]["zeroEntries"]==2
assert z["hpAttribution"]["ownActionLoss"]==53 and z["hpAttribution"]["opponentActionLoss"]==0
assert z["player"]["rawPositiveDamage"]==265 and z["player"]["positiveEntries"]==3
assert s["report-current"]["pending"]==p
b=s["report-terminal"]["pending"];assert b["progress"]==[18,15,1]
c=b["evidence"]["events"][2];assert c["before"]==[[888,941]] and c["after"]==[[884,941]]
r=c["report"];assert r["cell"]==1 and r["result"]=="youWon"
z=r["summary"];assert z["completeActionStream"] and z["opponent"]["positiveEntries"]==1 and z["opponent"]["rawPositiveDamage"]==4
assert z["hpAttribution"]["opponentActionLoss"]==4 and z["hpAttribution"]["ownActionLoss"]==0
assert z["player"]["rawPositiveDamage"]==318 and z["player"]["positiveEntries"]==2
v=s["report-victory"];assert v["pending"] is None and v["last"]["outcome"]=="win" and v["last"]["evidence"]==b["evidence"]
for name in ["report-continue","report-home"]:assert s[name]["pending"] is None and s[name]["last"]==v["last"]
print("PASS recorded actual native report hook Tier1 cross-build: old cell18, cell15 own-action53, boss opponent-action4; full win, zero profile/item/Arena changes.")
