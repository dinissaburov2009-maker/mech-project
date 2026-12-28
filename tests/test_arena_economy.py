import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
 skills=json.loads(z.read('original_capture_clean.json'))['initial']['general']['playerSkillsDB']['skills']
assert len(skills)==24 and skills[0]['type']=='energyBase' and skills[0]['levels'][0]=={'bonus':1,'cost':2}
assert all(len(s['levels'])>0 and all(r['cost']>0 for r in s['levels']) for s in skills)
r=json.loads(Path('data/local_arena_economy.json').read_text());assert r['daily_win_coins']==2 and r['daily_win_limit']==5
s=Path('scripts/LocalArenaEconomy.as').read_text();assert 'if(remainingWins(s,now)==0)return 0;' in s and 'Math.floor(now/86400000)' in s and 'm.getNextLevelCost(id)' in s and 'dm.saveGuestData("local arena upgrade")' in s and 's.coins=priorCoins' in s
m=Path('scripts/LocalArenaMatch.as').read_text();assert 'coinAward=LocalArenaEconomy.award(state,beforeRank,premiumPaid,completedAt)' in m and 'if(ranked)' in m
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMPlayerSkillsManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']; assert names[admin+12][2]=='upgradeLocalArenaSkill'
 rr=g.Reader(abc,bodies[classes['BMPlayerSkillsManager']['upgradeSkill'][1]][0]);n=rr.many(5)[-1];code=abc[rr.p:rr.p+n]
 assert code==b'\xd0\x30\x60'+g.enc(admin)+b'\xd1\xd2\x4f'+g.enc(admin+12)+b'\x02\x47'
 break
else:raise AssertionError('No native skill manager')
print('24 original perk tables unchanged; local daily coin cap and native skill transaction guarded.')

assert "Number(s.coinDay)<current" in s and "LAB: local coin cap" not in Path("scripts/AdminUI.as").read_text()

# ADMIN adjusts only local arena coins, with an explicit bounded signed
# amount and no mutation of daily win/history/rank, perk levels or inventory.
admin_coins=s[s.index('public static function adjustAdminCoins'):s.index('public static function award')]
assert 'LocalArenaMatch.active||sm.isBattleOpened()' in admin_coins
assert 'Math.max(0,Math.min(2000000000,before+delta))' in admin_coins
assert 'if(s.pending)throw Error' in admin_coins
assert 'dm.myProfile.arenaCoins=uint(next)' in admin_coins and 'dm.myProfile.arenaCoins=priorNative' in admin_coins
assert 'dm.guestSharedObject.flush()!="flushed"' in admin_coins
assert 'if(hadCoins)s.coins=before;else delete s.coins' in admin_coins
assert 'if(old)root.mechLocalArena=old;else delete root.mechLocalArena' in admin_coins
assert all(x not in admin_coins for x in ('s.dailyWins=', 's.progress=', 's.skills=', 'dm.myProfile.gold=', 'dm.myProfile.tokens=', 'LocalArena.settle(', 'award('))
ui=Path('scripts/AdminUI.as').read_text(encoding='utf-8')
assert '"Монеты арены"' in ui and 'arenaCoinButton(-int(amounts[i]))' in ui
assert 'LocalArenaEconomy.adjustAdminCoins(manager("BMDataManager"),delta)' in ui
clamp=lambda before,delta:max(0,min(2000000000,before+delta))
assert clamp(0,1000)==1000 and clamp(12,-100)==0 and clamp(1999999999,100)==2000000000
print('Explicit ADMIN Arena coin plus/minus, bounded balance and rollback; original daily reward and perk transactions unchanged.')
