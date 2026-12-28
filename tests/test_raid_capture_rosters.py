"""Audit captured RAID data and the exact native preview wire format."""
import json,sys,zipfile,zlib
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import offline_raid as r
import offline_catalog as c
from offline_bosses import data as boss_data
from offline_vehicles import records
capture=json.loads(zipfile.ZipFile('reports/capture.zip').read('original_capture_clean.json'))['initial']['raidData']
q=r.data();assert q['mapLayout']==capture['mapLayout'] and q['reward']==capture['reward']
assert q['mechsPerPlayer']==2 and q['currentLevel']==3
assert {x['type']:x['mapCount'] for x in q['rosters']}=={'JP':0,'TK':2,'ME':2,'BS':1}
rows,mp,_=c.catalog();_,boss=boss_data();vehicle,_,vm=records()
raw={v['itemID']:v for v in c.decode(zlib.decompress(c.SOURCE.read_bytes()))}
byid={v['itemID']:v for v in rows+boss+vehicle}
special=set()
for group in q['rosters']:
    typed=capture['enemies'][group['type']]
    assert len(typed)==len(group['members'])==2
    for original,mapped in zip(typed,group['members']):
        assert len(original)==len(mapped)
        for a,b in zip(original,mapped):
            assert b['original']==a['itemID'] and b['slot']==a['slotName'] and b['color']==(a['colorID'] or 0)
            i=b['original'];j=b['item']
            assert all(raw[i][field]==byid[j][field] for field in raw[i] if field not in {'itemID','chainID','upgradeToItemID'})
            if i not in mp:
                special.add(j);assert byid[j]['isDeprecated'] and not byid[j]['isInShop']
assert special=={62634,62785,63540,63691,1159}
free,premium,factory=c.drop_pools(rows)
groups=factory.values() if isinstance(factory,dict) else factory
assert not special.intersection(free+premium+[x for group in groups if group for x in group])
assert sum(len(x['members']) for x in q['rosters'] if x['mapCount'])==6
p=Path('scripts/LocalRaidPanel.as').read_text()
assert 'rd.layout=row.mapLayout.layout.layout;' in p
assert 'if(roster.mapCount==0)continue;' in p and 'roster.members.length!=row.mechsPerPlayer' in p
assert 'rd.previewEnemiesCount=counts;' in p and 'rd.previewMechStructures=structs;' in p
assert 'rd.mechsPerPlayer=row.mechsPerPlayer;' in p and 'Map Practice' in p
assert 'No raid score or rewards' in p and 'LocalRaidMapPilot.open' in p
assert 'LocalRaidProgress' not in p # no fabricated progress for ghost practice
assert 'raid_create' not in p and 'raid_getData' not in p
print('PASS: 8 exact captured members, 6 displayed, 5 encounter groups, all item stats/colors/slots preserved. 5 enemy-only IDs excluded from all drop pools. No full-map/score/reward claim.')
# Scoped direct touch fallback: neither other panels nor modal/online/tutorial
# screens can route into local practice; detach on tab exit/close.
assert 'inputStage.addEventListener(MouseEvent.CLICK,onPracticeInput,true,10000)' in p
assert 'inputStage.removeEventListener(MouseEvent.CLICK,onPracticeInput,true)' in p
assert 'inputScreen.addEventListener(Event.REMOVED_FROM_STAGE,removed)' in p
assert 'sm.screenRaidBattle!==screen' in p and '!sm.isScreenOpened("screenRaidBattle")' in p
assert 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in p and 'BMTutorialManager' in p
assert 'sm.isScreenOpened("screenConfirmation")||sm.screenBlack.isActive()' in p
assert 'getBounds(inputStage).contains(e.stageX,e.stageY)' in p
assert 'e.stopImmediatePropagation();' in p and 'LocalArenaMatch.active' in p
print('PASS scoped local practice input source guards and cleanup; native test separate.')

assert 'inputScreen.addEventListener(Event.ADDED_TO_STAGE,added)' in p
assert 'inputScreen.removeEventListener(Event.ADDED_TO_STAGE,added)' in p
assert 'if(e.target===inputScreen)bindPracticeStage();' in p
assert 'LocalArena.settle(s,uint(id),"cancel")' in p
assert 'id!=seq' in p and 'screens().isBattleOpened()' in p and 'root.profile.missionID||root.profile.mission_layout' in p
assert 's.pending=oldPending;try{dm.guestSharedObject.flush();}' in p
assert p.index('recoverPracticeReservation(dm);') < p.index('LocalRaidMapPilot.open(screen,')
print('PASS stale reservation recovery cancellation-only guards; native test separate.')

assert 'oldPending is Array&&oldPending.length==0' in p and 'if(emptyLegacy)s.pending=0;' in p
# Explicit two-capture selector does not imply official calendar progression.
assert 'for each(var tier:int in [1,4])' in p
assert 'prepared&&(i===1||i===4)&&(!pending||pending===i)' in p
assert 'if(pending)selected=pending;' in p
assert 'if(live&&live!==selected)throw Error' in p
assert 'if(live){pending=live;notice(' in p
assert 'readPending(dm)!==0)return;' in p
assert 'sm.removeScreen("screenRaidBattle");sm.addScreen("screenRaidBattle");' in p
assert 'rd.currentLevelHighestScore=0;' in p
assert 'rd.lastRaidReward=null;' in p
assert 'LocalArenaMatch.beginRaidPractice' not in p
print('PASS explicit Tier 1/4 selection, pending lock, native panel replacement and no legacy ghost fallback; Android separately required.')
