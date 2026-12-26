"""Scope and native hooks for an evidence-calibrated campaign Mix reward."""
import csv,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_catalog import catalog,drop_pools
from campaign_balance_model import rows as balance_rows,validate as validate_balance
model=balance_rows();assert validate_balance(model)
assert sum(r["original_box_available"] for r in model)==663
assert sum(r["local_first_boss_fortune"] for r in model)==63
rows=list(csv.DictReader(open('data/campaign_loot_observations.csv')))
mix=next(r for r in rows if r['box_type']=='MIX')
assert (mix['story'],mix['chapter'],mix['mission'],mix['mode'])==('0','7','5','unknown')
assert abs(float(mix['estimated_drop_rate'])-234/557)<1e-12
assert [float(mix[k]) for k in ('common','rare','epic','legendary')]==[.725,.26,.015,0]
source=Path('scripts/LocalCampaignLoot.as').read_text(); ui=Path('scripts/fix_admin_ui.py').read_text()
assert '[0,1,3].indexOf(story)<0' in source and 'loc.chapterID<1||loc.chapterID>7' in source and 'MechAdmin.campaignValue(8,story,loc.campaignID,mode)!=1' in source
assert 'mixRate(story:int,chapter:int,mode:int,mission:int,main:Boolean)' in source and 'chapter==7&&main&&mission==5' in source
assert 'if(firstBoss)id=FORTUNE' in source and 'FIRST_BOSS_POWER_UNIT:int=11711' in source
assert 'first.firstBoss===true' in source and 'int(first.cards[0])!=FIRST_BOSS_POWER_UNIT' in source
assert 'progress!="c"&&progress!="r"' in source and 'p.missionID!=slot+1' in source
assert 'isRaidInProgress()' in source and 'isTutorialActive()' in source
assert '234/557' in source and 'Math.random()<0.5?2:3' in source
assert 'root.mechCampaignBoxQueue=q' in source and 'dm.myProfile.freePackages.push(earned.id)' in source
assert 'if(!credited[reward])dm.myProfile.addFreePackages(reward.boxes)' in source
assert 'earnedCampaign?int(earnedCampaign[j])' in ui and 'queueBefore===undefined' in ui
assert 'if(earnedCampaign)LocalCampaignLoot.consume(data,id)' in ui
assert 'firstBoss:Boolean=boss&&progress=="c"' in source
assert 'story==0&&chapter==7&&mode==2)return 0.10' in source
assert 'story==1&&chapter==7&&mode==1)return 0.09' in source
assert 'else if(roll<mix)id=MIX' in source
assert '[FORTUNE,5,6,9].indexOf(id)<0||!local(dm)' in source and 'count>dm.myProfile.getFreePackageAmount(id)' in source
assert 'campaignFortunePick' in source and 'campaignFortuneContains' in source
assert '0.26+0.025*(chapter-1)+0.02*mode' in source and '0.06+0.005*(chapter-1)+0.01*mode' in source
world=source[source.index('public static function worldBox'):source.index('public static function beforeCompletion')]
assert 'ladderWins<loc.onlineWinsRequired' in world and 'Your progress is unchanged.' in world
assert 'map[slot]="v"' in world and 'p.freePackages.push(id)' in world and 'dm.saveGuestData("local campaign chapter reward")' in world
assert 'p.freePackages=oldPackages' in world and 'MechAdmin.localCampaignOpenChapterBox(id)' in world
assert 'chapterRewardContains(chapterCard,id==9)' in source and 'chapter<=2?5:chapter<=5?6:9' in world
# Original world-map constructors and both captured gate overrides. The
# old client constants are defaults, not the actual first 3 solo gates.
import re,json,zipfile
manager=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text()
normal=re.findall(r'createWorldMapItemBoxLocationData\(_loc4_,\d+,\d+,_loc5_,(\d+),(\d+)\)',manager)
custom=re.findall(r'createWorldMapCustomItemBoxLocationData\(_loc4_,\d+,\d+,_loc5_,(\d+),(\d+)\)',manager)
assert normal==[('5','2'),('5','5'),('6','10'),('6','20'),('6','30')]
assert custom==[('1','40'),('2','50')]
with zipfile.ZipFile('reports/capture.zip') as archive:
    captured=json.loads(archive.read('original_capture_clean.json'))['initial']['general']['generalSettings']
older=json.load(open('original_server_data.json'))['generalSettings']
assert {k:v for k,v in captured.items() if k.startswith('PvPWinsRequired')}=={k:v for k,v in older.items() if k.startswith('PvPWinsRequired')}=={'PvPWinsRequiredSlot7':1,'PvPWinsRequiredSlot19':2,'PvPWinsRequiredSlot30':3}
assert 'ledger.wins' in world and 'dm.myProfile.ladderWins=Math.max' in world


catalog_source=Path('scripts/offline_catalog.py').read_text()
assert 'rarityRoll<0.053?COMMON:rarityRoll<0.683?RARE:rarityRoll<0.963?EPIC:LEGENDARY' in catalog_source

catalog_rows,_,_=catalog();free,premium,_=drop_pools(catalog_rows)
status={r['itemID']:r['specialStatus'] for r in catalog_rows}
assert len([i for i in free if status[i]==0])==39
assert len([i for i in free if status[i]==1])==72
assert len([i for i in premium if status[i]==2])==138
assert max(free+premium)<62000
assert status[25656]==2 and 25656 in premium
assert 'specialRoll<0.03' in catalog_source and 'chapterRewardPick(id,Math.random(),Math.random(),Math.random())' in source

for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMDataManager' not in classes:continue
 def sym(n):
  q,=[i for i,v in names.items() if v[2]==n];return g.enc(q)
 def code(c,n):
  rr=g.Reader(abc,bodies[classes[c][n][1]][0]);size=rr.many(5)[-1];return abc[rr.p:rr.p+size]
 cls=sym('MechAdmin')
 assert code('BMDataManager','missionCompletedSuccess').startswith(b'\xd0\x30\x60'+cls+b'\xd0\xd1\xd2\x4f'+sym('localCampaignLootBefore')+b'\x03')
 assert b'\x60'+cls+b'\x62\x05\x4f'+sym('localCampaignLootStage')+b'\x01' in code('BMScreenBattleResult','setPrizes')
 grant=b'\x60'+cls+b'\xd0\xd1\x4f'+sym('localCampaignLootVisual')+b'\x02'
 assert code('BMDataManager','giveRewardPopup').count(grant)==1
 assert bytes.fromhex('d066f238d16682044f8e4801') not in code('BMDataManager','giveRewardPopup')
 assert code('BMDataManager','giveRewardPopup').startswith(b'\xd0\x30\x60'+cls+b'\xd1\x46'+sym('localArenaVisualReward'))
 assert b'\x60'+cls+b'\xd1\x46'+sym('localCampaignLootClaimable')+b'\x01' in code('BMShopManager','tryToClaimFreeBoost')
 world_code=code('BMScreenMissionWorldMap','tryToOpenItemBox')
 loc=bytes.fromhex('d066987946af7901')
 prefix=b'\x60'+cls+b'\xd0\xd0'+loc+b'\x46'+sym('localCampaignWorldBox')+b'\x02'
 clear=b'\xd0\xd0\x66'+sym('_clickedItemBoxSlot')+b'\x4f'+sym('removeMissionOverallView')+b'\x01'
 handled=b'\x60'+cls+b'\xd0\xd0'+loc+b'\x46'+sym('localCampaignChapterClaimed')+b'\x02'+g.jump(len(clear),0x12)+clear+b'\x47'
 assert world_code.startswith(b'\xd0\x30'+prefix+g.jump(len(handled),0x12)+handled)
 break
else:raise AssertionError('No game ABC')
print('All captured eligible core modes: empirical/approximate MIX/Fortune progression, first boss kit, pending queue and native double-grant guard verified.')
