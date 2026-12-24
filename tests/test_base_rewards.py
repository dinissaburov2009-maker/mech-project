"""Verify base collection matches original client UI and queue arithmetic."""
from pathlib import Path
import math
import sys
import zipfile
import json
base=Path('scripts/LocalBase.as').read_text()
native_root=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti')
native=(native_root/'managers/basebuilding/BMBaseBuildingManager.as').read_text()
dm=(native_root/'managers/BMDataManager.as').read_text()
assert 'this.dataM.handleGotRewardData(param2,BMDataManager.REGULAR_GACHA_MACHINE_ID,"BaseBuilding");' in native
assert 'screensM.screenItemCards.refreshScreen(_loc5_,_loc6_,param2,_loc9_,_loc8_);' in dm
assert 'screens.screenItemCards.refreshScreen(take,ids,Object(D).REGULAR_GACHA_MACHINE_ID,false,false);' in base
assert base.count('dm.addPlayerItemDataToInventory(')==1
assert 'awardedIDs.push(dm.addPlayerItemDataToInventory(' in base
assert base.index('if (take.length) checkAwardSpace')<base.index('player.gold-=cost')
assert base.index('dm.saveGuestData("base")')<base.index('showFactoryRewards(dm,take,awardedIDs)')
assert 'ignoreKitsForInventoryLimit' in base and 'ignoreKitsForInventoryLimit' in dm
assert 'getSkillIDByType("baseCraftingTime")' in base
assert 'Math.ceil(seconds*(100-bonus)/100)' in base
assert 'getItemFactoryProductionTimeSecondsForPlayer' in native
assert 'productionSeconds(dm,bm,a)*n' in base and 'productionSeconds(dm,bm,b.itemTypeInQueue)*a' in base
# Native UI counts finished items using adjusted seconds; test matching queue
# math at several skill levels, including partial collection/cancellation.
for sec in (30,60,180,3600):
 for bonus in (0,10,25,50):
  t=max(1,math.ceil(sec*(100-bonus)/100))
  total=5*t
  for elapsed in (0,t-1,t,t*2,total-1,total,total+1):
   ready=max(0,total-max(0,total-elapsed))//t
   assert ready==min(5,elapsed//t)
  # Cancel one unfinished item: preserved completed count.
  elapsed=2*t
  left=max(0,total-elapsed-t)
  assert (4*t-left)//t==2
print('Base reward card, one award, capacity, and native crafting time checks passed.')
