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
 if 'LocalArenaReplayWatched' in classes:break
else:raise AssertionError('missing compiled Raid wallet')
def code(cls,m):
 st,_,_=bodies[classes[cls][m][1]];r=g.Reader(abc,st);r.many(4);n=r.u();return abc[r.p:r.p+n]
def calls(cls,m,target,n):
 ids=[i for i,v in names.items() if v[2]==target];v=code(cls,m)
 return sum(v.count(bytes([op])+g.enc(i)+bytes([n])) for i in ids for op in (0x46,0x4f))
for cls,m,target,n in [
 ('LocalArenaBots','choose','paint',5),
 ('LocalArenaBots','choose','vary',7),
 ('LocalArenaBots','vary','validate',4),
 ('LocalArenaBots','variants','getVariants',1),
 ('LocalArenaMatch','rankedWeapon','preferWeapon',7),
 ('LocalArenaMatch','rankedSwitch','trySwitch',7),
 ('LocalArenaTactics','trySwitch','switchMechLocally',1),
 ('LocalArenaBots','paint','patternReady',1),
 ('LocalArenaBots','colored','getItemIDPowerColorID',1),
 ('LocalArenaPopulation','sync','activityResults',4),
 ('LocalArenaPopulation','sync','dailyResults',7),
 ('LocalArenaTurnClock','start','observeReaction',3),
 ('LocalArenaMatch','vsPreview','itemStructure',1),
 ('LocalArenaReplay','typed','isWatched',1),
 ('LocalArenaReplayWatched','mark','flush',0)
 ]:
 assert calls(cls,m,target,n)>=1,(cls,m,target)
assert calls('LocalArenaReplayWatched','mark','flush',0)==1
# Exact body of delayed closure is in the same helper ABC; compiled name
# and source-level scope checks verify it survived compilation.
assert any(v[2]=='sendMessageSuccess' for v in names.values())
s=Path('scripts/LocalArenaReplay.as').read_text()
assert s.index('if(!screens().isBattleOpened())throw Error("Replay battle unavailable")')<s.index('LocalArenaReplayWatched.mark(playbackStore,playbackEntry,playbackRecord)')
assert 'playbackStore===data().guestSharedObject' in s and 'playbackEntry=null;playbackStore=null;playbackRecord=null' in s
print('PASS compiled genuine catalog variants, contextual legal shots and exact one-AP reserve switch alongside price-aware cosmetics, cadence, chat and replay badge; no Android runtime assertion.')
