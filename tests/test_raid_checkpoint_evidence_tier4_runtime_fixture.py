"""Check actual recorded Android synthetic snapshot summaries, not a new native run."""
import json
from pathlib import Path
x=json.loads(Path("qa/raid-v111-telemetry-tier4-runtime-evidence.json").read_text())
assert x["source_commit"]=="f17417a97f91ecc951ddd1f72f5a24bcb933b421"
assert x["game_swf_sha256"]=="ee677ec1dca807410535797ddc1d64931c6a76a7dd4b96872961bcbd9085aa03"
s=x["snapshots"];start=s["tier4-start"]
for name,r in s.items():
    if name=="tier4-menu4":continue
    for k in ["profile_sha256","items_sha256","arena_sha256","item_count","wallet"]:
        assert r[k]==start[k],(name,k)
    assert set(r["changed_root_vs_start"])<={"mechLocalRaidMapPractice","mechBaseSnapshot","mechBoxState"}
    assert r["sequence"]==2
assert start["pending"]["evidence"]["origin"]==[[2360,2360],[2360,2360]]
assert start["pending"]["evidence"]["events"]==[]
cells=[24,26,6,2,4];hp=[2360,2246,2137,1919,1699,1431]
expected=[{"kind":"stable","before":[[hp[i],2360],[2360,2360]],"after":[[hp[i+1],2360],[2360,2360]],"added":[cell]} for i,cell in enumerate(cells)]
for name,ct in [("tier4-after1",1),("tier4-now",2),("tier4-finalcheck",3)]:
    # finalcheck captured while fourth fight executing/returning, saved three
    # groups; the exact count is determined by the recorded summary.
    e=s[name]["pending"]["evidence"];k=len(e["events"])
    assert k==ct
    assert e["events"]==expected[:k]
v=s["tier4-terminal"];assert v["pending"] is None
q=v["last"];assert q["id"]==2 and q["outcome"]=="win" and not q["evidence"]["partial"]
assert q["evidence"]["events"]==expected
assert q["evidence"]["current"]==[[1431,2360],[2360,2360]]
for name in ["tier4-result","tier4-continued","tier4-returned","tier4-home-return"]:
    assert s[name]["pending"] is None and s[name]["last"]==q
print("PASS recorded actual Android Tier4: all 5 groups, two HP rows, full victory and no inventory, wallet, campaign or Arena changes.")
