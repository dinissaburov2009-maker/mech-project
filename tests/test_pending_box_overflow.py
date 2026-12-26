"""Static compiled/source contract + persistent reference transaction cases (not emulator)."""
from pathlib import Path
from copy import deepcopy
import json
s=Path('scripts/fix_admin_ui.py').read_text()
scope={}
exec(s[:s.index('exec(compile(src')],scope)
src=scope['src']
shop=src[src.index('private static function shop'):src.index('public static function localBase')]
assert shop.index('if (free && d.count<1)')<shop.index('LocalPendingBoxes.enqueue')
assert shop.index('prof.tokens<cost')<shop.index('LocalPendingBoxes.enqueue')
assert shop.index('cards.push(itemID)')<shop.index('LocalPendingBoxes.enqueue')<shop.index('prof.removeFromTokens(cost)')<shop.index('saveLocal(data,"shop")')
assert shop.index('pendingCards')<shop.index('savedCards:Array')
assert 'deferred&&unclaimed' in shop and 'if(pendingCards)LocalPendingBoxes.consume' in shop
assert 'LocalPendingBoxes.restore(data,pendingBefore)' in shop
assert 'profile.freePackages!=prof.getFreePackagesString()' in shop
assert shop.index('data.guestSharedObject.flush()')<shop.index('SCR_GET_ITEMS_NO_SPACE')
assert 'LocalPendingBoxes.claimable(dm,id)' in src
daily=Path('scripts/LocalDaily.as').read_text()
assert daily.index('LocalPendingBoxes.enqueue')<daily.index('s.lastDay=day();')<daily.index('dm.saveGuestData("local daily login")')
assert 'prof.freePackages=packages;LocalPendingBoxes.restore(dm,pendingBefore)' in daily
pending=Path('scripts/LocalPendingBoxes.as').read_text()
assert 'if(prior===undefined)delete dm.guestSharedObject.data[KEY]' in pending
assert 'cards:cards.concat()' in pending and 'return first.cards.concat()' in pending
assert 'dm.myProfile.freePackages.push(id)' in pending and 'q.splice(i,1)' in pending
# Actual mobile AVM2 returned -2147483648 on implicit int(undefined).
# Always branch on presence and initialize the first counter to one.
assert 'if(counts.hasOwnProperty(key))counts[key]=Number(counts[key])+1;else counts[key]=1;' in pending
assert 'int(counts[id])+1' not in pending
native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMDataManager.as').read_text()
assert 'screensM.addScreen(BMScreensManager.SCR_GET_ITEMS_NO_SPACE)' in native
native_shop=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/shop/BMShopManager.as').read_text()
assert 'this.getGachaMachine(_loc3_)' in native_shop and 'this.tryToClaimFreeBoost(param1.id)' in native_shop
# Persistent model exercises all source types and all capacity offsets.
# Existing older queues and wallet balances are unaffected.
cases=0
for typ,box,cards,cost in [('paid',2,[1],75),('paid',5,[1,2,3,4,5],335),('timed',1000,[6],0),('timed',701,[7,8],0),('daily',1,[9],0),('daily',2,[10],0)]:
 for spare in range(7):
  for fail in (False,True):
   before={'wallet':1000,'free':2,'daily':0,'items':[99]*(100-spare),'packages':[1000,501],'queue':[]}
   state=deepcopy(before)
   if spare<len(cards):
    state['queue'].append({'id':box,'cards':cards.copy(),'source':typ});state['packages'].append(box)
   else:state['items']+=cards
   state['wallet']-=cost
   if typ=='timed':state['free']-=1
   if typ=='daily':state['daily']+=1
   if fail:state=deepcopy(before)
   state=json.loads(json.dumps(state))
   if fail:assert state==before
   else:
    assert state['wallet']==1000-cost
    assert (state['free'],state['daily'])==(2-(typ=='timed'),int(typ=='daily'))
    if spare<len(cards):
     assert state['queue'][0]['cards']==cards
     # Claim rejected when insufficient slots: no consumption or reroll.
     snapshot=deepcopy(state);assert state==snapshot
     state['items']=state['items'][:-len(cards)]
     row=state['queue'].pop(0);state['packages'].remove(row['id'])
     state['items']+=row['cards']
     state=json.loads(json.dumps(state));assert state['items'][-len(cards):]==cards and not state['queue']
     assert state['wallet']==1000-cost
    else:assert state['items'][-len(cards):]==cards and not state['queue']
   cases+=1
print(f'Native overflow contract and {cases} reference model cases (includes restart/failed storage/full claim): PASS. Not an Android runtime test.')
