"""Contract checks and compiled native hook; not an emulator claim."""
from pathlib import Path
import json,sys,zipfile
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
    xp={int(k):int(v) for k,v in json.loads(z.read('original_capture_clean.json'))['initial']['experience'].items()}
assert sorted(xp)==list(range(1,251)) and xp[250]==300_000_000
def level(x):return max(i for i,t in xp.items() if x>=t)
def gold(l):return 3500+500*l
def slots(l):return 10 if l in (22,100) else 5 if l in (4,8,12,16,20) or l>=25 and l%5==0 else 0
def box(l):return 3 if l in (200,250) else 2 if l>=110 and l%10==0 else 3 if (7<=l<=42 and l%7==0 or 50<=l<=100 and l%10==0) else 0
def stage(old,new,l,prior=None):
    if l<3 or l>=250 or new<=old or level(old)!=l or level(new)<=l:return prior
    high=max(l,prior[0]) if prior else l
    next=level(new)
    if next<=high:return prior
    return next,(prior[1] if prior else [])+list(range(high+1,next+1))
for l,gold_observed in {4:5500,20:13500,21:14000,22:14500,23:15000,24:15500,26:16500,28:17500,55:31000,70:38500,100:53500}.items():
    assert gold(l)==gold_observed
assert [box(l) for l in (21,28,70,100,110,200,250)]==[3,3,3,3,2,3,3]
assert [slots(l) for l in (4,22,70,100)]==[5,10,5,10]
assert stage(xp[2],xp[3],2) is None
for i in range(3,250):
    for j in range(i+1,251):
        q=stage(xp[i],xp[j],i)
        assert q==(j,list(range(i+1,j+1)))
        assert stage(xp[i],xp[j],i,q)==q
        assert stage(xp[j],xp[j],j,q)==q
        assert stage(xp[i],xp[j],i-1,q)==q
        # A claim removes only first due row, no reissue at same earned crossing.
        done=(q[0],q[1][1:])
        assert stage(xp[i],xp[j],i,done)==done
assert stage(xp[250],xp[250]+100,250) is None
assert 'pendingCards&&id==3?1001:id' in Path('scripts/fix_admin_ui.py').read_text()
src=Path('scripts/LocalLevelRewards.as').read_text()
for term in ('3500+500*level','PLATING:int=11841,PROTECTOR:int=13301','q.push({level:l,card:card})','old.pending.concat()','q.shift()','dm.saveGuestData("local level reward")','LocalPendingBoxes.restore(dm,oldBox)','p.tokens_bonus','p.level<int(row.level)','data!==visual','!local(dm)','state(dm).pending.length','oldCap+slotsFor(l)'):
    assert term in src,term
assert 'setBattleCreditsToMax' not in src # settlement already refills
# Verify actual original level-1 IDs, not the ADMIN remapped max-tier variants.
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_catalog import catalog,drop_pools
rows,_,_=catalog();by_id={r['itemID']:r for r in rows};premium=drop_pools(rows)[1]
for item in (11841,13301):
    assert item in premium and by_id[item]['chainID']==item and by_id[item]['specialStatus']==3 and by_id[item]['level']==80
asrc=Path('scripts/LocalArenaMatch.as').read_text()
assert asrc.index('LocalLevelRewards.stage(dm,Number(before.XP)')<asrc.index('dm.saveGuestData("local arena result")')
assert 'if(priorLevels===undefined)delete root.mechLevelRewards;else root.mechLevelRewards=priorLevels;' in asrc
for tag,_,b in g.read_swf(sys.argv[1])[2]:
    if tag!=82:continue
    abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
    if 'BMLevelUpManager' not in classes:continue
    st,e,h=bodies[classes['BMLevelUpManager']['applyLevelUpData'][1]]
    r=g.Reader(abc,st);r.many(4);n=r.u();code=abc[r.p:r.p+n]
    claim=[i for i,v in names.items() if v[2]=='localLevelRewardClaim'];assert len(claim)==1
    assert b'\x46'+g.enc(claim[0])+b'\x01\x12\x01\x00\x00\x47' in code
    break
else:raise AssertionError('missing native level claim hook')
print('PASS all 30,628 earned level-crossing and idempotence combinations; native claim branch, observed gold/slot/box anchors and guaranteed milestones.')
