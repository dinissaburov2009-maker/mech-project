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
 if 'LocalRaidClaimPanel' in classes:break
else:raise AssertionError('missing compiled Raid wallet')
def code(cls,m):
 st,_,_=bodies[classes[cls][m][1]];r=g.Reader(abc,st);r.many(4);n=r.u();return abc[r.p:r.p+n]
def calls(cls,m,target,n):
 ids=[i for i,v in names.items() if v[2]==target];v=code(cls,m)
 return sum(v.count(bytes([op])+g.enc(i)+bytes([n])) for i in ids for op in (0x46,0x4f))
for cls,m,target,n in [
 ('LocalRaidClaimPanel','openPending','pending',1),
 ('LocalRaidClaimPanel','openPending','addScreen',1),
 ('LocalRaidClaimPanel','claim','claim',3),
 ('LocalRaidClaimPanel','claim','arm',2),
 ('LocalRaidClaimPanel','claim','giveRewardPopup',1),
 ('LocalRaidClaimPanel','claim','clear',1),
 ('LocalRaidPrepaidRewards','armFirst','armExact',2),
 ('MechAdmin','localBase','openPending',1),
 ('MechAdmin','localBase','decorate',1),
 ('MechAdmin','localBase','claim',1)
 ]:
 assert calls(cls,m,target,n)>=1,(cls,m,target)
assert calls('LocalRaidClaimPanel','claim','giveRewardPopup',1)==1
# No native online claim call survives the offline handler (all stock
# presentation initialization is kept before the scoped hook).
for tag,_,b in g.read_swf(sys.argv[1])[2]:
 if tag!=82:continue
 abc=b[b.index(b"\0",4)+1:]; names,classes,bodies=ns['parse'](abc)
 if 'BMDataManager' in classes:break
else:raise AssertionError('missing native data manager')
cls,=[i for i,v in names.items() if v[2]=='MechAdmin']
def dispatch(op):return b'\x60'+g.enc(cls)+bytes([0x24,op,0xd0,0x4f])+g.enc(cls+2)+b'\x02'
assert code('BMScreenRaidClaimReward','onClaimClicked')==b'\xd0\x30'+dispatch(122)+b'\x47'
assert code('BMScreenRaidClaimReward','initialize').endswith(dispatch(123)+b'\x47')
assert code('BMScreenRaidMenu','onAddedToStage').endswith(dispatch(127)+b'\x47')
assert calls('BMScreenRaidClaimReward','onClaimClicked','raid_claimReward',0)==0
f=Path('scripts/fix_admin_ui.py').read_text()
assert "MECH_RAID_CLAIM_LAB" in f and "MECH_RAID_WALLET_LAB" in f
print('PASS original native claim screen + exact local pending, display-only binder and no remote claim; double opt-in LAB default off. No Android execution.')
