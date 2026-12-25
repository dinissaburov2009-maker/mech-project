"""Scope and native hooks for an evidence-calibrated campaign Mix reward."""
import csv,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_catalog import catalog,drop_pools
rows=list(csv.DictReader(open('data/campaign_loot_observations.csv')))
mix=next(r for r in rows if r['box_type']=='MIX')
assert (mix['story'],mix['chapter'],mix['mission'],mix['mode'])==('0','7','5','unknown')
assert abs(float(mix['estimated_drop_rate'])-234/557)<1e-12
assert [float(mix[k]) for k in ('common','rare','epic','legendary')]==[.725,.26,.015,0]
source=Path('scripts/LocalCampaignLoot.as').read_text(); ui=Path('scripts/fix_admin_ui.py').read_text()
assert '(story!=0&&story!=1)' in source and 'loc.chapterID!=7' in source and 'loc.displayNumber==5' in source
assert 'progress!="c"&&progress!="r"' in source and 'p.missionID!=slot+1' in source
assert 'isRaidInProgress()' in source and 'isTutorialActive()' in source
assert '234/557' in source and 'Math.random()<0.5?2:3' in source
assert 'root.mechCampaignBoxQueue=q' in source and 'dm.myProfile.freePackages.push(earned.id)' in source
assert 'if(!credited[reward])dm.myProfile.addFreePackages(reward.boxes)' in source
assert 'earnedCampaign?int(earnedCampaign[j])' in ui and 'queueBefore===undefined' in ui
assert 'if(earnedCampaign)LocalCampaignLoot.consume(data,id)' in ui
assert 'progress=="r"&&loc.isBossMission()&&loc.displayNumber==8' in source
assert 'story==0&&mode==2' in source and 'rate=0.12' in source
assert 'story==1&&mode==1' in source and 'rate=0.09' in source
assert 'id!=FORTUNE||!local(dm)' in source and 'count>dm.myProfile.getFreePackageAmount(id)' in source
assert 'campaignFortunePick' in source and 'campaignFortuneContains' in source
world=source[source.index('public static function worldBox'):source.index('public static function beforeCompletion')]
assert 'ladderWins<loc.onlineWinsRequired' in world and 'Your progress is unchanged.' in world
assert 'updateMissionProgress' not in world and 'freePackages' not in world

catalog_source=Path('scripts/offline_catalog.py').read_text()
assert 'rarityRoll<0.053?COMMON:rarityRoll<0.683?RARE:rarityRoll<0.963?EPIC:LEGENDARY' in catalog_source

catalog_rows,_,_=catalog();free,premium,_=drop_pools(catalog_rows)
status={r['itemID']:r['specialStatus'] for r in catalog_rows}
assert len([i for i in free if status[i]==0])==39
assert len([i for i in free if status[i]==1])==72
assert len([i for i in premium if status[i]==2])==138
assert max(free+premium)<62000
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
 assert code('BMScreenMissionWorldMap','tryToOpenItemBox').startswith(b'\xd0\x30\x60'+cls+b'\xd0'+bytes.fromhex('d066987946af7901')+b'\x46'+sym('localCampaignWorldBox')+b'\x02\x12\x01\x00\x00\x47')
 break
else:raise AssertionError('No game ABC')
print('OD5/OD8 empirical MIX/FORTUNE scope, initial-tier pools, pending card queue, native payout and double-grant guard verified.')
