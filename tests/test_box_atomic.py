from pathlib import Path
s=Path('scripts/fix_admin.py').read_text()
stock=s[s.index('private static function stock'):s.index('private static function catalog')]
assert 'root.mechBoxState=d' in stock and 'bought:dm.myProfile.itemBoxesBought_guest' in stock
assert 'boxDisk.data' in stock and 'dm.guestSharedObject.flush()' in stock
buy=s[s.index('private static function shop'):s.index('public static function localBase')]
assert 'd:Object=data.guestSharedObject.data.mechBoxState' in buy
assert buy.index('data.addPlayerItemDataToInventory')<buy.index('saveLocal(data,"shop")')<buy.index('mirrorBoxStock(d)')
assert 'data.guestSharedObject.data.profile.tokens!=prof.tokens' in buy
assert 'data.guestSharedObject.data.items.length!=player.items.length' in buy
assert 'saveLocal(data,"shop-rollback")' in buy
assert 'boxDisk.flush()' not in buy
print('Box stock, inventory, currency and paid counter share one guest transaction; legacy mirror after commit.')

assert "screens.screenItemCards.refreshScreen(cards,ids,id);" in buy and "free ? 1 : id" not in buy

# Native timed Fortune skill threshold and atomic free-only progress.
assert 'getSkillIDByType("fortuneBox")' in s and 'getSkillCurrentLevelBonus' in s
assert 'dm.myProfile.fortuneBoxFreeBoxCount=threshold>0?Math.min(threshold,d.fortuneCount):0' in stock
assert 'var timedFortune:Boolean=free&&threshold>0&&int(d.fortuneCount)>=threshold;' in buy
assert 'if(timedFortune)num=2' in buy and 'd.fortuneCount=timedFortune?0:Math.min(threshold,int(d.fortuneCount)+1)' in buy
assert 'data.guestSharedObject.data.mechBoxState.fortuneCount!=d.fortuneCount' in buy and 'd.fortuneCount=before[6];prof.fortuneBoxFreeBoxCount=before[7]' in buy
assert 'setNextTimedBoxToBeFortuneBox()' in buy and 'timedFortune?OfflineCatalog.campaignFortunePick' in Path('scripts/fix_admin_ui.py').read_text()
print('Timed Fortune: native skill threshold, free-only atomic progress/reset, two cards, original visual flag.')
