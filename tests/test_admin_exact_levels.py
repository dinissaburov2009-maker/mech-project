"""ADMIN catalog: exact native statuses and levels; all original Power Unit and relic records."""
from pathlib import Path
from collections import defaultdict, Counter
import sys
sys.path.insert(0,str(Path('scripts').resolve()));import offline_catalog as c
rows,ids,admin=c.catalog()
# Same allowlist as runtime: active imported equipment, plus only the imported power and relic kits.
e=[r for r in rows if r['type'] in c.TYPES.values() or r['type']=='kit' and r['subType'] in ('power','ascension','transform')]
assert len(e)==25261 and len({r['itemID'] for r in e})==len(e)
assert not {r['itemID'] for r in e}&c.native_ids()
assert all(not r['isDeprecated'] for r in e)
chains=defaultdict(list); bylevel={}; maxima={}
for r in e:
    chains[r['chainID']].append(r)
    k=(r['chainID'],r['specialStatus'],r['displayLevel']);assert k not in bylevel; bylevel[k]=r
    k=k[:2]
    if k not in maxima or maxima[k]['displayLevel']<r['displayLevel']:maxima[k]=r
powers=[r for r in e if r['type']=='kit' and r['subType']=='power']
relics=[r for r in e if r['type']=='kit' and r['subType'] in ('ascension','transform')]
assert {(r['itemID'],r['specialStatus'],r['displayLevel'],r['subType']) for r in relics}=={(31861,0,1,'ascension'),(31862,1,1,'ascension'),(31863,2,1,'ascension'),(31864,3,1,'ascension'),(25605,3,1,'transform')}
assert all(r['minPowerToHave']==0 and r['upgradeToItemID']==-1 and r['chainID']==r['itemID'] for r in relics)
# Original relics are not added to any ordinary/standard shop or factory drop.
free,premium,factory=c.drop_pools(rows);assert {r['itemID'] for r in relics}.isdisjoint(set(free)|set(premium)|{i for pool in factory if pool for i in pool})
assert len(powers)==100 and len({r['chainID'] for r in powers})==1
assert Counter(r['specialStatus'] for r in powers)=={0:10,1:20,2:30,3:40}
assert {(r['specialStatus'],r['displayLevel']) for r in powers}=={(t,l) for t,maxl in enumerate([10,20,30,40]) for l in range(1,maxl+1)}
assert len(maxima)==887 and {r['itemID'] for r in maxima.values() if r['type']!='kit'}==admin
assert {r['itemID'] for r in e if r['displayLevel']==25}=={r['itemID'] for r in bylevel.values() if r['displayLevel']==25}
assert all(r['displayLevel']<=50 for r in e)
# Capture names only; supply specimen IDs and minPower for native synthetic APK QA.
for status,level in [(0,1),(1,20),(2,25),(3,40)]:
    r=next(r for r in powers if r['specialStatus']==status and r['displayLevel']==level)
    print('Power Unit',status,level,'ID',r['itemID'],'minPower',r['minPowerToHave'],'material',r['materialPowerContribution'])
ui=Path('scripts/AdminUI.as').read_text();wrapper=Path('scripts/fix_admin_ui.py').read_text()
assert 'OfflineCatalog.imported(d.itemID)&&!TripleEclipse.admin(d.itemID)' in ui
assert 'if(d.type=="kit")return d.subType=="power"||relicType(d);' in ui
assert 'd.type=="kit"&&(d.subType=="ascension"||d.subType=="transform")' in ui
assert 'if(kind==10)return d.type=="kit"&&d.subType=="power";' in ui and 'if(kind==11)return relicType(d);' in ui
assert 'if(kind==12)return d.type=="kit"&&d.subType=="ascension";' in ui and 'if(kind==13)return d.type=="kit"&&d.subType=="transform";' in ui
assert 'btn("Relics"' in ui
for relic in relics: print(relic['fullName'],relic['specialStatus'],relic['displayLevel'],'ID',relic['itemID'])
assert 'd.displayLevel!=levelMode' in ui and 'maxLevels[groupKey(d)]' in ui
assert 'nativeElement(d)!=elementFilter-1' in ui and 'd.getItemElement()' in ui
assert 'ch[0]!=firstTier' in ui and 'ch[1]!=lastTier' in ui
assert 'dm.itemsDB[d.itemID]!==d' in ui and 'LocalArenaMatch.active||LocalArenaReplay.isPlaying()' in ui
assert 'sm.isBattleOpened()||sm.isScreenOpened(C.SCR_BATTLE)' in ui
assert 'dm.addPlayerItemDataToInventory(dm.player1PlayerID,d.itemID,0,0,0,d.minPowerToHave)' in ui
assert 'pd.items.length=oldLength;pd.playerItemIDCounter=oldCounter;p.newItemsPurchased.length=oldNew' in ui
assert 'OfflineCatalog.boxPick' in wrapper and 'OfflineCatalog.factoryPool(recipe)' in wrapper
print('PASS: all 25,261 native grant IDs, 887 max variants, 100 Power Units, 5 relics, model/source filters, native issuance and guarded rollback. Ordinary loot unchanged.')
