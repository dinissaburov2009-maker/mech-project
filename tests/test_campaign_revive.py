"""Exact first map and native local-only paid revive transaction."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
 j=json.loads(z.read('original_capture_clean.json'))
 assert j['initial']['general']['missionReviveTokensCost']==10
 observed=[e['msg']['missionData'] for e in j['events'] if e['dir']=='<' and e['msg']['cmd']=='BMM_MISSION_CREATE']
 assert len(observed)==2
 assert all([x['rows'],x['columns'],x['playerPosition'],x['layout'],x['storyID'],x['mode'],x['difficulty'],x['themeID']]==[3,3,8,'M1_5|L1_1_3',0,0,1,1] for x in observed)
source=Path('scripts/LocalBossMap.as').read_text();revive=Path('scripts/LocalCampaignRevive.as').read_text()
for x in ['isTutorialActive()','p.currentMissionSlot==0&&p.currentMissionMode==0&&p.missionID==1','p.mission_rows==3&&p.mission_columns==3','p.mission_progress.length==0&&p.mission_layout=="ME_5|L1_1_3"','p.mission_layout="M1_5|L1_1_3"']:
 assert x in source,x
assert 'COST:uint=10' in revive and 'p.tokens<COST' in revive and 'map!==armedMap' in revive and 'p.missionMechsAlive()!=0' in revive
assert 'if(actualTutorial()){map.reviveSuccessful();return;}' in revive
assert 'team.rows[slot][field]!=p.mission_mechStats[slot][field]' in revive
for x in ['p.removeFromTokens(COST);restore(p);','dm.saveGuestData("local campaign revive")','dm.guestSharedObject.flush()!="flushed"','committed=true;clear();','if(committed)try{map.reviveSuccessful();}']:
 assert x in revive,x
assert revive.index('p.removeFromTokens(COST);restore(p);')<revive.index('dm.saveGuestData("local campaign revive")')<revive.index('committed=true;clear();')<revive.index('if(committed)try{map.reviveSuccessful();}')
assert 'p.tokens=old[0];p.tokens_bonus=old[1];p.tokens_supporter=old[2];restore(p,before)' in revive
assert 'dialog===armedDialog' in revive and 'notice("Not enough tokens to revive.");return;' in revive
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMScreenMissionBaseMap' not in classes:continue
 a,=[i for i,v in names.items() if v[2]=='MechAdmin']
 def code(c,n):
  rr=g.Reader(abc,bodies[classes[c][n][1]][0]);size=rr.many(5)[-1];return abc[rr.p:rr.p+size]
 def route(op):return b'\x60'+g.enc(a)+bytes([0x24,op,0xd0])+b'\x4f'+g.enc(a+2)+b'\x02'
 assert code('BMScreenMissionBaseMap','reviveClicked')==bytes.fromhex('d030d066f86f12060000d02668a57047')+route(80)+b'\x47'
 assert code('BMScreenMissionBaseMap','openReviveDialog').endswith(bytes.fromhex('4fbc5109')+route(81)+b'\x47')
 insufficient=route(82)+b'\x47'
 assert code('BMScreenBuyConfirmation','buyClicked')==bytes.fromhex('d030d046fe5900d066f459')+g.jump(len(insufficient),0x0c)+insufficient+bytes.fromhex('d04ff55900d04fff590047')
 break
else:raise AssertionError('No game ABC')
print('Exact twice captured first map, guarded post-tutorial 10-token paid revive, full team persistence/rollback and native confirmation route verified.')
