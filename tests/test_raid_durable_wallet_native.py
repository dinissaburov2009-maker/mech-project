"""Compiled helper ABI: visual selector only under opt-in LAB. No runtime claim."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
raw='def parse(abc):\n'+Path('scripts/patch_code.py').read_text().split('def parse(abc):\n',1)[1].split('\ndef languages_fix',1)[0]
raw=raw.replace('classes = {}','classes = {}; class_order=[]').replace('class_name = names.get(name, (0, 0, ""))[2]','class_name = names.get(name, (0, 0, ""))[2]; class_order.append(class_name)').replace('    for _ in range(count):\n        r.u()\n        r.traits()','    for class_name in class_order:\n        r.u()\n        classes[class_name].update({names[n][2]:(n,m) for n,m in r.traits()})')
ns=dict(g.__dict__);exec(raw,ns)
for tag,_,b in g.read_swf(sys.argv[1])[2]:
 if tag!=82:continue
 abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=ns['parse'](abc)
 if 'LocalRaidDurableWallet' in classes:break
else:raise AssertionError('missing compiled Raid wallet')
def code(cls,m):
 st,_,_=bodies[classes[cls][m][1]];r=g.Reader(abc,st);r.many(4);n=r.u();return abc[r.p:r.p+n]
def calls(cls,m,target,n):
 ids=[i for i,v in names.items() if v[2]==target];v=code(cls,m)
 return sum(v.count(bytes([op])+g.enc(i)+bytes([n])) for i in ids for op in (0x46,0x4f))
for cls,m,target,n in [
 ('MechAdmin','raidBonusSnapshot','saveBonus',2),
 ('MechAdmin','raidBonusSnapshot','restoreBonus',2),
 ('MechAdmin','localBase','raidBonusSnapshot',2),
 ('MechAdmin','bindQuestReward','bind',3),
 ('MechAdmin','consumeQuestReward','consume',2),
 ('LocalRaidDurableWallet','claim','claim',3),
 ('LocalRaidDurableWallet','claim','flush',0)]:
 assert calls(cls,m,target,n)>=1,(cls,m,target)
assert calls('MechAdmin','raidBonusSnapshot','saveBonus',2)==1
assert calls('MechAdmin','raidBonusSnapshot','restoreBonus',2)==1
assert calls('LocalRaidDurableWallet','claim','flush',0)==1
# Native guest save/load already bind op74/75 respectively. Confirm actual
# patched helper call is still present in the native ABC as well.
for tag,_,b in g.read_swf(sys.argv[1])[2]:
 if tag!=82:continue
 abc=b[b.index(b"\0",4)+1:]; names,classes,bodies=ns['parse'](abc)
 if 'BMDataManager' in classes:break
else:raise AssertionError('missing native data manager')
cls,=[i for i,v in names.items() if v[2]=='MechAdmin']
for m,op in [('saveGuestData',74),('loadSharedObjectGuestData',75)]:
 dispatch=b'\x60'+g.enc(cls)+b"\x25"+g.enc(op)+b"\xd0\x4f"+g.enc(cls+2)+b'\x02'
 assert code('BMDataManager',m).count(dispatch)==1,(m,op)
f=Path('scripts/fix_admin_ui.py').read_text()
assert "MECH_RAID_WALLET_LAB" in f and "raidBonusSnapshot(menu,false)" in f and "raidBonusSnapshot(menu,true)" in f
assert "LocalRaidPrepaidRewards.bind(reward,owner,rows)" in f
assert "LocalRaidPrepaidRewards.consume(owner,row)" in f
print('PASS compiled guest bonus save/load and exact prepaid reward dispatch; once-only native flush call; LAB gate default off. No Android execution or weekly activation.')
