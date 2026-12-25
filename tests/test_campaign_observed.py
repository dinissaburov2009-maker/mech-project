"""Visually verified mission elements and one reconstructed map, never alter saves."""
import csv,json,re,zipfile,sys
from pathlib import Path
sys.path.insert(0,str(Path("tools").resolve()));import local_campaign as g
rows=list(csv.DictReader(Path("data/campaign_element_observations.csv").open()))
key=lambda r:(int(r["story"]),int(r["chapter"]),r["path"],int(r["mission"]))
assert len(rows)==len(set(map(key,rows)))==38
assert all(r["source"]=="NNuzNh0RHBg" and int(r["damage_type"]) in (1,2,3) and int(r["source_seconds"]) in (10,340,470,610) for r in rows)
team=Path("scripts/LocalCampaignTeam.as").read_text();opp=Path("scripts/OfflineOpponents.as").read_text()
assert 'if(!loc||loc.bossID||loc.subType!=1)return 0;' in team
assert 'story==1&&loc.chapterID==5&&loc.mainPath&&loc.displayNumber==5&&loc.subType==1&&!loc.bossID' in team
match=re.search(r'return \{rows:(\d+),columns:(\d+),startLocation:(\d+),layout:"([^"]+)"\}',team)
r,c,start=map(int,match.groups()[:3]);layout=match.group(4);assert (r,c,start)==(7,9,59)
groups={x[0]:list(map(int,x[1:])) for x in (v.split("_") for v in layout.split("|"))}
assert len(groups["SI1"])==24 and set(groups)=={"SI1","T2","M2","L1"}
coords=[p for arr in groups.values() for p in arr]
assert len(coords)==len(set(coords)) and all(1<=i<=r*c for i in coords) and start not in coords
expected={(row-1)*c+col for row in (1,2,5,6) for col in range(3,8)}|{(row-1)*c+col for row in (3,4) for col in (3,7)}
assert set(groups["SI1"])==expected and len(groups["T2"])==2 and len(groups["M2"])==1 and len(groups["L1"])==3
assert 'if(!layout)layout=layouts[int(Math.random()*layouts.length)];' in team
assert team.index('var layout:Object=observedLayout')<team.index('p.updateMissionData(mission)')<team.index('dm.saveGuestData("local campaign team create")')
assert 'observedLayout' not in Path("scripts/LocalCampaignResume.as").read_text()
assert 'LocalCampaignTeam.observedElement(dm.myProfile.currentStoryID,mission)' in opp and 'if(!parts&&element>0)parts=make(dm,pr);' in opp
assert 'if(element<1||element>3)return pool;' in opp and 'finally { dm.itemsByTypeAndPowerRating=oldPool; }' in opp
with zipfile.ZipFile("reports/capture.zip") as z:
 capture=json.loads(z.read("original_capture_clean.json"))["initial"]["general"]["campaignMissionsData"]
v=capture["1"]["50"][0];assert v["battleCreditsCost"]==4
v=capture["1"]["81"][1];assert (v["battleCreditsCost"],v["min"]["gold"],v["min"]["xp"],v["clanBossTickets"])==(12,21000,15000,7)
v=capture["0"]["81"][2];assert (v["battleCreditsCost"],v["min"]["gold"],v["min"]["xp"],v["clanBossTickets"])==(14,20650,20000,0)
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:];names,classes,bodies=g.parse(abc)
 if "LocalCampaignTeam" not in classes:continue
 strings=g.string_ids(abc)
 assert all(f"{story}:{chapter}:{path}:{mission}" in strings for story,chapter,path,mission in map(key,rows))
 assert layout in strings
 break
else:raise AssertionError("Missing compiled campaign evidence")
print("38 observed native mission elements; Lost Valley 2v2 mission 5 visual 24-structure topology; captured reward corroboration; no saved map rewrite.")
