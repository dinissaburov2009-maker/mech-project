"""Offline expansion design, source transaction guarantees and actual ABC routes.
Behavioral scenarios are reference model checks, not Android execution.
"""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
rules=json.loads(Path('data/local_inventory_expansion.json').read_text())
assert rules['slots']==rules['step_tokens']==5 and rules['initial_tokens']==10 and rules['local_cap']==1000
assert 'Provisional local balance' in rules['provenance']
# Reference model mirrors paid capacity and absolute-size level-up floor.
def buy(state,tokens,live,used=False):
    n,cap=state if state else (0,live)
    cap=max(cap,live)
    cost=rules['initial_tokens']+rules['step_tokens']*n
    if used or cap>rules['local_cap']-rules['slots'] or tokens<cost:return (n,cap),tokens
    return (n+1,cap+rules['slots']),tokens-cost
s,t=buy(None,30,100);assert (s,t)==((1,105),20)
assert buy(s,t,105,True)==(s,t)
s,t=buy(s,t,100);assert (s,t)==((2,110),5) # restart restores 105 then costs 15
assert buy(s,t,110)==(s,t) # insufficient
assert buy((2,110),100,150)==((3,155),80) # larger level-up cap retained, paid count unchanged
assert buy((179,995),10000,995)==((180,1000),9095)
assert buy((180,1000),10000,1000)==((180,1000),10000)
assert buy(None,10000,1200)==((0,1200),10000) # migration no shrink
src=Path('scripts/LocalInventoryExpansion.as').read_text()
assert 'FIRST+STEP*count' in src and 'Math.max(current,int(saved.cap))' in src
assert 'new Dictionary(true)' in src and '!opened(sm,dialog)||consumed[dialog]' in src
assert 'if(s.cap>LIMIT-SLOTS)' in src and 'if(p.tokens<cost)' in src
assert 'p.removeFromTokens(cost);apply(dm,next);root[KEY]=next;' in src
assert 'root.profile.tokens!=p.tokens||root.profile.gold!=old.gold' in src
assert 'root[KEY].count!=next.count||root[KEY].cap!=next.cap' in src
assert 'p.tokens=old.tokens;p.tokens_bonus=old.bonus;p.tokens_supporter=old.support;p.gold=old.gold' in src
assert 'lim.maxSize=old.cap;lim.expansionTokensCost=old.cost;lim.expansionSlotsIncrease=old.slots;' in src
assert 'dm.saveGuestData("local inventory expansion rollback")' in src
assert 'screenWorkshop.onInventorySlotsBought()' in src and 'screenHangerUpgrade.onInventorySlotsBought()' in src
assert all(k not in src for k in ('remoteM','socketM','inventory_buyExpansion','buyTokens','purchaseProduct'))
patch=Path('scripts/fix_admin_ui.py').read_text()
assert 'LocalInventoryExpansion.remember(menu)' in patch and 'LocalInventoryExpansion.restore(menu)' in patch

def native(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes:continue
        def body(owner,name):
            r=g.Reader(abc,bodies[classes[owner][name][1]][0]); n=r.many(5)[-1]
            return abc[r.p:r.p+n]
        return names,body
    raise AssertionError('no game ABC')
if len(sys.argv)>1:
    names,body=native(sys.argv[1]); _,old=native('raw_assets/bmmClientCC.swf')
    admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
    def dispatch(op):return b'\x60'+g.enc(admin)+bytes([0x24,op,0xd0,0x4f])+g.enc(admin+2)+b'\x02'
    for cls in ('BMScreenInventoryExpand','BMScreenInventoryFull'):
        init=old(cls,'initialize')
        assert body(cls,'initialize')==init[:2]+dispatch(118)+init[2:]
        assert body(cls,'onBuyClick')==b'\xd0\x30'+dispatch(119)+b'\x47'
        for method in ('initButton','initTexts','backClicked'):
            assert body(cls,method)==old(cls,method)
    assert body('BMDataManager','inventoryBuyExpansion')==b'\xd0\x30'+dispatch(120)+b'\x47'
    assert dispatch(121) in body('BMLevelUpManager','applyLevelUpData')
print('Inventory: provisional 10T/+5T, 5 slots, local cap, model first/second/restart/insufficient/cap/migration/level-up, source atomic save/rollback and native route audit')
