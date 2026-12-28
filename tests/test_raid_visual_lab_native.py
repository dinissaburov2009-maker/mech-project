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
 if 'LocalRaidPanel' in classes:break
else:raise AssertionError('missing compiled Raid panel')
def code(cls,m):
 st,_,_=bodies[classes[cls][m][1]];r=g.Reader(abc,st);r.many(4);n=r.u();return abc[r.p:r.p+n]
def calls(cls,m,target,n):
 ids=[i for i,v in names.items() if v[2]==target];v=code(cls,m)
 return sum(v.count(bytes([op])+g.enc(i)+bytes([n])) for i in ids for op in (0x46,0x4f))
for cls,m,target,n in [('LocalRaidPanel','readPending','pendingVisualKey',3),('LocalRaidPanel','readPending','pendingTier',3),('LocalRaidPanel','prepare','prepareVisual',2),('LocalRaidPanel','prepare','preparePilot',1),('LocalRaidPanel','prepareVisual','review',2),('LocalRaidPanel','prepareVisual','encounter',3),('LocalRaidPanel','practice','openVisual',2),('LocalRaidPanel','practice','open',2),('LocalRaidMapPilot','openInternal','visualIncompatible',4),('LocalRaidMapPilot','openInternal','resumeVisualPractice',4),('LocalRaidMapPilot','openInternal','beginVisualPractice',4),('LocalRaidMapPilot','openInternal','resume',4),('LocalRaidMapPilot','openInternal','begin',4),('LocalRaidMapSession','opponent','review',2)]:
 assert calls(cls,m,target,n)>=1,(cls,m,target)
assert 'OfflineRaidVisualCandidates' in classes and 'LocalRaidVisualCandidateDraft' in classes
p=Path('scripts/LocalRaidPanel.as').read_text();f=Path('scripts/fix_admin_ui.py').read_text()
assert 'VISUAL_PILOT:Boolean=false' in p and 'MECH_RAID_VISUAL_LAB' in f
assert 'if(VISUAL_PILOT&&prepared.visual)' in p and 'selectableTiers().indexOf(tier)<0' in p
assert 'Saved practice belongs to a different scope' in Path('scripts/LocalRaidMapSession.as').read_text()
print('PASS compiled visual LAB selector, two capture fallbacks, pinned registry and explicit visual begin/resume; source opt-in default off. No Android execution.')
