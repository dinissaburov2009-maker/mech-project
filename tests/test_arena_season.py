"""Captured native season prize references; actual persisted local clock only."""
import json,re,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path("tools").resolve()));import local_campaign as g
source=Path("scripts/LocalArenaSeason.as").read_text()
arena=Path("scripts/LocalArena.as").read_text()
league=Path("scripts/LocalArenaLeague.as").read_text()
capture=json.loads(zipfile.ZipFile("reports/capture.zip").read("original_capture_clean.json"))
def find(o,key):
    if isinstance(o,dict):
        if key in o:yield o[key]
        for x in o.values():yield from find(x,key)
    elif isinstance(o,list):
        for x in o:yield from find(x,key)
rows=next(find(capture,"seasonEndRewardsData"))
gachas={x["gachaMachineID"]:x for x in json.loads(Path("original_server_data.json").read_text())["gachaMachinesData"]}
observed=[(x["groupName"],x["ladderLevelRequired"],x["rewardGachaMachineIDs"][0],gachas[x["rewardGachaMachineIDs"][0]]["imageNumber"]) for x in rows]
parsed=[(n,int(r),int(gid),int(v)) for n,r,gid,v in re.findall(r'\["(Group \d+)",(\d+),(\d+),(\d+)\]',source)]
assert parsed==observed and len(parsed)==9
assert all(not gachas[r[2]]["isInShop"] and gachas[r[2]]["costGold"]==gachas[r[2]]["costTokens"]==0 for r in observed)
assert "Number(machine.imageID)!=Number(r[3])" in source and "dm.setLadderSeasonEndRewardsData(rows)" in source
assert "LocalArenaSeason.observe(s,completedAt);" in arena and arena.count("LocalArenaSeason.observe(s,completedAt);")==2
assert arena.index("LocalArenaSeason.observe(s,completedAt);")<arena.index('if(result=="win")')
assert "if(result==\"cancel\") return true;" in arena
assert "if(now>=Number(q.deadline))" in source and "q.closed.push({start:q.start,deadline:q.deadline,highestProgress:q.highestProgress})" in source
assert "if(p>Number(q.highestProgress))" in source and "Number(q.deadline)!=Number(q.start)+WEEK" in source
assert "state.progress=" not in source and "freePackages" not in source and "award(" not in source
assert "save failed" in source and "if(old)s.season=old;else delete s.season" in source
assert "Local season ends in" in source and "Boxes are preview only; no rewards" in source
assert "screen.btnPrizeList.visible=true;screen.txtPrizeList.visible=true" in league
# Deterministic reference policy oracle: Saturday UTC, first forward rollover
# archives once, repeated and backwards ticks never duplicate, missed weeks
# are not imagined, current rank never reset by weekly state.
WEEK=604800000;SAT=172800000
def observe(s,now):
    start=SAT+(now-SAT)//WEEK*WEEK;p=s["progress"]
    if "season" not in s:s["season"]=dict(start=start,deadline=start+WEEK,highestProgress=p,closed=[])
    q=s["season"]
    if now>=q["deadline"]:
        q["closed"].append({k:q[k] for k in ("start","deadline","highestProgress")})
        q["closed"]=q["closed"][-12:]
        q.update(start=start,deadline=start+WEEK,highestProgress=p)
    q["highestProgress"]=max(q["highestProgress"],p)
s={"progress":26};start=SAT+100*WEEK;observe(s,start)
assert s["season"]["deadline"]==start+WEEK
s["progress"]=32;observe(s,start+WEEK-1)
s["progress"]=31;observe(s,start+WEEK-1)
assert s["season"]["highestProgress"]==32
observe(s,start+WEEK);observe(s,start+WEEK);observe(s,start)
assert s["progress"]==31 and s["season"]["highestProgress"]==31 and len(s["season"]["closed"])==1
assert s["season"]["closed"][0]["highestProgress"]==32
observe(s,start+4*WEEK);observe(s,start+4*WEEK)
assert len(s["season"]["closed"])==2 and s["season"]["start"]==start+4*WEEK
def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if "BMScreenMainMenu" not in classes:continue
        def code(c,n):
            rr=g.Reader(abc,bodies[classes[c][n][1]][0]);nn=rr.many(5)[-1];return abc[rr.p:rr.p+nn]
        return names,code
    raise AssertionError("No game ABC")
_,old=methods("raw_assets/bmmClientCC.swf");names,new=methods(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
admin,=[i for i,v in names.items() if v[2]=="MechAdmin"]
def route(op):return b'\x60'+g.enc(admin)+bytes([0x24,op])+b'\xd0\x4f'+g.enc(admin+2)+b'\x02'
for c,n,op in [("BMScreenRankingList","onPrizeListClick",96),("BMScreenLadderSeasonInfo","refreshTournamentCountdown",97),("BMScreenLadderSeasonInfo","tab2Clicked",98)]:
    assert new(c,n)==b'\xd0\x30'+route(op)+b'\x47',(c,n)
c,n="BMScreenRankingList","onEnterFrameTrigger";o=old(c,n)
assert new(c,n)==o[:2]+route(95)+o[2:]
for c,n in [("BMScreenLadderSeasonInfo","showRanksAndPrizes"),("BMScreenLadderSeasonInfo","initTournamentCountdown"),("BMLadderSeasonEndRewardView","setData"),("BMDataManager","setLadderSeasonEndRewardsData"),("BMDataManager","getSecondsLeftToLeagueEnding")]:
    assert new(c,n)==old(c,n),(c,n)
print("Local season idempotent rollover, nine captured prize visuals, and native display-only routes verified.")
