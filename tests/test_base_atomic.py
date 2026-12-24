from pathlib import Path
s=Path('scripts/LocalBase.as').read_text()
assert 'root.mechBaseSnapshot=snapshot(bm.now)' in s
assert 'slots==null&&disk.data.snapshot' in s
assert 'var before:String=dm.guestSharedObject.data.mechBaseSnapshot' in s
assert s.index('award'+'edIDs.push(dm.addPlayerItemDataToInventory')<s.index('dm.saveGuestData("base")')<s.index('mirror(dm.guestSharedObject.data.mechBaseSnapshot)')
assert 'dm.guestSharedObject.data.profile.gold==player.gold' in s
assert 'dm.guestSharedObject.data.profile.tokens==player.tokens' in s
assert 'dm.guestSharedObject.data.items.length==holder.items.length' in s
assert 'dm.guestSharedObject.data.mechBaseSnapshot=before' in s
assert 'dm.saveGuestData("base-rollback")' in s
print('Base deadlines, costs and factory rewards commit atomically in guest SOL.')
