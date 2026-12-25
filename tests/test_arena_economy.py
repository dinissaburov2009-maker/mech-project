import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
with zipfile.ZipFile('reports/capture.zip') as z:
 skills=json.loads(z.read('original_capture_clean.json'))['initial']['general']['playerSkillsDB']['skills']
assert len(skills)==24 and skills[0]['type']=='energyBase' and skills[0]['levels'][0]=={'bonus':1,'cost':2}
assert all(len(s['levels'])>0 and all(r['cost']>0 for r in s['levels']) for s in skills)
r=json.loads(Path('data/local_arena_economy.json').read_text());assert r['daily_win_coins']==2 and r['daily_win_limit']==5
s=Path('scripts/LocalArenaEconomy.as').read_text();assert 's.dailyWins>=DAILY_LIMIT' in s and 'int(new Date().time/86400000)' in s and 'm.getNextLevelCost(id)' in s and 'dm.saveGuestData("local arena upgrade")' in s and 's.coins=priorCoins' in s
m=Path('scripts/LocalArenaMatch.as').read_text();assert 'if(won)coinAward=LocalArenaEconomy.award(state)' in m and 'if(ranked)' in m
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

assert "Number(s.coinDay)<day()" in s and "LAB: local coin cap" not in Path("scripts/AdminUI.as").read_text()
