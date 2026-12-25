"""Check native local generator dispatch and narrowly scoped fallback."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as game
s=Path('scripts/OfflineOpponents.as').read_text()
assert 'dm.createSpecificMechStructure_ItemBased(range[0],range[1],element)' in s
assert 'opponent!=dm.LOCAL_OPPONENT_ID' in s and 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in s
assert '["mech","tank","jeep"].indexOf(dm.battleSubType)<0' in s and 'isTutorialActive()' in s and 'isRaidInProgress()' in s
assert 'OfflineCatalog.imported(id)' in s and 'record.isDeprecated' in s
assert 'dm[invKey]=staged' in s and 'dm[counterKey]=previous' in s
assert 'attempt<6' in s
assert 'dm.itemsByTypeAndPowerRating=filtered' in s and 'finally { dm.itemsByTypeAndPowerRating=oldPool; }' in s
assert 'OfflineCatalog.imported(id)' in s and 'activeModule(record)' in s
assert 'r.specialStatus<=3' in s and 'Math.abs(r.level-old.level)' in s
assert 'minimalCampaignOpponentPowerRatingRatio' in s and 'didCompleteSlot' in s
assert 'pr=Math.min(150,pr)' in s
for rating,low in [(1,1),(2,2),(3,2),(7,5),(13,10),(20,17),(130,127)]:
 assert rating-(3 if rating>=13 else 2 if rating>=7 else 1 if rating>=3 else 0)==low
for tag,_,data in game.read_swf(sys.argv[1] if len(sys.argv)>1 else game.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=game.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 assert names[admin+7][2]=='tryCampaignOpponent'
 r=game.Reader(abc,bodies[classes['BMDataManager']['createComputerOpponentInventoryLocally'][1]][0]);n=r.many(5)[-1];code=abc[r.p:r.p+n]
 guard=b'\x60'+game.enc(admin)+b'\xd0\xd1\xd2\x46'+game.enc(admin+7)+b'\x03\x12\x01\x00\x00\x47'
 assert code.startswith(b'\xd0\x30'+guard)
 r=game.Reader(abc,bodies[classes['BMDataManager']['equipSpecificItem'][1]][0]);n=r.many(5)[-1];equip=abc[r.p:r.p+n]
 wait=bytes.fromhex('60832b265600d046c8390027d34fa0400560862b66e63c2c98a4024f975b01')
 assert wait not in equip
 assert b'\x60'+game.enc(admin)+b'\x24\x10\xd0\x4f'+game.enc(admin+2)+b'\x02' in equip

 break
else:raise AssertionError('No game ABC')
print('Local campaign generator hook, captured power bounds, validation and legacy fallback verified.')
