"""Check actual recorded Android synthetic snapshot summaries, not a new native run."""
import json
from pathlib import Path
x=json.loads(Path("qa/raid-v111-telemetry-runtime-evidence.json").read_text())
assert x["source_commit"]=="f17417a97f91ecc951ddd1f72f5a24bcb933b421"
assert x["game_swf_sha256"]=="ee677ec1dca807410535797ddc1d64931c6a76a7dd4b96872961bcbd9085aa03"
s=x["snapshots"];start=s["raid-start"]
for name,r in s.items():
    if name=="raid-menu":continue
    for k in ["profile_sha256","items_sha256","arena_sha256","item_count","wallet"]:
        assert r[k]==start[k],(name,k)
    assert set(r["changed_root_vs_start"])<={"mechLocalRaidMapPractice","mechBaseSnapshot","mechBoxState"}
    assert r["sequence"]==1
assert s["raid-menu"]["profile_sha256"]==start["profile_sha256"]
assert s["raid-menu"]["items_sha256"]==start["items_sha256"]
assert start["pending"]["evidence"]["origin"]==[[941,941]]
assert start["pending"]["evidence"]["events"]==[]
a=s["raid-after1"]
assert a["pending"]["progress"]==[18]
assert a["pending"]["evidence"]["events"]==[{"kind":"stable","before":[[941,941]],"after":[[941,941]],"added":[18]}]
assert s["raid-stopped"]["raw_sha256"]==a["raw_sha256"]
for name in ["raid-cold-home","raid-cold-menu","raid-cold-resume"]:
    assert s[name]["pending"]==a["pending"]
assert s["raid-cold-menu"]["raw_sha256"]==s["raid-cold-resume"]["raw_sha256"]
b=s["raid-mid2"]["pending"];assert b["progress"]==[18,15]
assert b["evidence"]["events"][-1]=={"kind":"stable","before":[[941,941]],"after":[[888,941]],"added":[15]}
assert s["raid-boss"]["pending"]==b
v=s["raid-terminal"];assert v["pending"] is None
q=v["last"];assert q["id"]==1 and q["outcome"]=="win" and not q["evidence"]["partial"]
assert q["evidence"]["events"]==b["evidence"]["events"]+[{"kind":"stable","before":[[888,941]],"after":[[885,941]],"added":[1]}]
assert q["evidence"]["current"]==[[885,941]]
for name in ["raid-result","raid-continued","raid-returned"]:
    assert s[name]["pending"] is None and s[name]["last"]==q
print("PASS recorded actual Android Tier1: 3 real groups, HP 941→941→888→885, exact cold resume, terminal win and zero profile/inventory/Arena changes.")
