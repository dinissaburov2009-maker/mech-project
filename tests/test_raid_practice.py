import sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()));import offline_raid
row=offline_raid.data()
assert row['raidID']==467 and row['mapLayout']['layout']['startLocation']==39 and len(row['practice']['parts'])==13
s=Path('scripts/LocalArenaMatch.as').read_text()
assert 'beginRaidPractice' in s and 'state.raidPracticeHistory' in s and 'ranked=ghost==null;raidPractice=raid&&!ranked' in s
assert 'if(wasRaid)screens().screenTransitionsManager.mainMenu(true)' in s
assert 'No ranked or coin rewards' in s
assert 'No raid score or rewards' in Path('scripts/LocalRaidPanel.as').read_text()
assert 'previewMechStructures=[mech]' in Path('scripts/LocalRaidPanel.as').read_text()
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 r=g.Reader(abc,bodies[classes['BMScreenTransitionsManager']['raidMenuClicked'][1]][0]);n=r.many(5)[-1];code=abc[r.p:r.p+n]
 assert code==b'\xd0\x30\x60'+g.enc(admin)+b'\x24\x1e\xd0\x4f'+g.enc(admin+2)+b'\x02\xd0\x4f'+g.enc(16362)+b'\x00\x47'
 assert names[16362][2]=='openRaidMenuSub'
 r=g.Reader(abc,bodies[classes['BMScreenRaidMenu']['tab3Clicked'][1]][0]);n=r.many(5)[-1];code=abc[r.p:r.p+n]
 assert code==bytes.fromhex('d030d04fe67e00')+b'\x60'+g.enc(admin)+b'\x24\x2c\xd0\x4f'+g.enc(admin+2)+b'\x02\x47'
 assert names[16230][2]=='selectRulesTab'
 assert 'OFFLINE RULES REFERENCE' in Path('scripts/LocalRaidPanel.as').read_text()
 assert 'field.replaceText(0,end,label)' in Path('scripts/LocalRaidPanel.as').read_text()

 r=g.Reader(abc,bodies[classes['BMScreenRaidBattle']['battleClicked'][1]][0]);n=r.many(5)[-1];code=abc[r.p:r.p+n]
 assert code==b'\xd0\x30\x60'+g.enc(admin)+b'\x24\x2a\xd0\x4f'+g.enc(admin+2)+b'\x02\x47'
 break
else:raise AssertionError('No native game ABC')
print('Captured raid snapshot and isolated native practice dispatch, no live raid or server reward.')

assert 'unfinishedCampaign(dm)' in s and 'LocalCampaignResume.pending(dm)!=null' in s
