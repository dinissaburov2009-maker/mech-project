"""Normal first-clear PR uses captured zero, not the native provisional .5."""
import json,sys,zipfile,math
from pathlib import Path
sys.path.insert(0,str(Path("tools").resolve()));import local_campaign as g
name="minimalCampaignOpponentPowerRatingRatio"
with zipfile.ZipFile("reports/capture.zip") as z:
 initial=json.loads(z.read("original_capture_clean.json"))["initial"]
general=initial["general"]
sys.path.insert(0,str(Path("scripts").resolve()))
from campaign_event_capture import conservative_native_initial
safe=conservative_native_initial(initial)
assert general[name]==0 and type(general[name]) in (float,int)
src=Path("extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMSocketManager.as").read_text()
assert "dataM."+name+" = 0.5;" in src and "dataM."+name+" = param1.general."+name+";" in src
opp=Path("scripts/OfflineOpponents.as").read_text()
assert "dm.myProfile.currentMissionMode==0" in opp and "minimalCampaignOpponentPowerRatingRatio" in opp and 'dm.battleType!="mission"' in opp
for tag,_,b in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if "BMDataManager" not in classes:continue
 reader=g.Reader(abc,bodies[classes["BMSocketManager"]["reconnect"][1]][0]);n=reader.many(5)[-1];code=abc[reader.p:reader.p+n]
 reads=[i for i,v in names.items() if v[2]==name and b'\x66'+g.enc(i) in code]
 writes=[i for i,v in names.items() if v[2]==name and b'\x75\x61'+g.enc(i) in code]
 assert reads and writes and any(b'\x66'+g.enc(r)+b'\x75\x61'+g.enc(w) in code for r in reads for w in writes)
 payload=next(json.loads(s) for s in g.string_ids(abc) if len(s)>10000 and '"minimalCampaignOpponentPowerRatingRatio":0.0' in s)
 assert payload["general"][name]==0
 assert payload["general"]["dungeonsData"]==general["dungeonsData"]
 assert payload["general"]["campaignMissionsData"]==safe["general"]["campaignMissionsData"]
 assert payload["missionBossData"]==safe["missionBossData"]
 break
else:raise AssertionError("Missing patched native loader")
def scale(base,mult,player,ratio):return max(base,math.ceil(player/mult*ratio))
assert scale(14,1.0,150,0.5)==75 and scale(14,1.0,150,general[name])==14
assert scale(58,1.12,155,0.5)==70 and scale(58,1.12,155,general[name])==58
for story in ("0","1","3"):
 for modes in general["campaignMissionsData"][story].values():
  v=modes[0]
  base=v["enemyPowerRating"] or 0  # native row helper converts null to zero
  assert scale(base,v["difficultyMultiplier"],151,general[name])==base
print("Captured campaign PR multiplier 0.0 is assigned by the native loader; all 486 baseline Normal entries and the new captured event row remain at captured PR.")
