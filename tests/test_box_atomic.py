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
