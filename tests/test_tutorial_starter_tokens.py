"""One-time original 130T first post-nickname transition, native bridge + model.
No claim of Android execution; the fixture model tests conservative eligibility.
"""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
P=Path('scripts/LocalTutorialStarter.as').read_text(); H=Path('scripts/fix_admin_ui.py').read_text()
assert 'AMOUNT:int=130' in P and 'KEY:String="mechTutorialStarterV1"' in P
assert 'dm.player1PlayerID!=dm.LOCAL_PLAYER_ID' in P and '(dm.gameType!=1&&dm.gameType!=2)' in P
assert 'root.profile.tutorialLevel!==13 || p.tutorialLevel!==114' in P
assert 'root.profile.level!==3 || p.level!==3' in P
assert 'root.profile.tokens!==0 || p.tokens!==0' in P and 'p.tokens_bonus!==0 || p.tokens_supporter!==0' in P
assert 'root.hasOwnProperty(KEY)' in P and '!/\\S/.test(p.playerName)' in P
assert P.index('p.tokens=AMOUNT;') < P.index('p.tokens_bonus=AMOUNT;') < P.index('root[KEY]=true;')
assert 'p.tokens=0;p.tokens_bonus=0;delete root[KEY]' in P
for s in ('flush(', 'saveGuestData(', 'root.profile.tokens=', '.gold=', '.XP=', '.equipped=', 'addPlayerItemDataToInventory('): assert s not in P,s
assert 'LocalBase.captureTutorial(tutorialData); LocalTutorialStarter.grantAtCompletion(tutorialData); return;' in H
n=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMTutorialManager.as').read_text()
assert 'TUTORIAL_LEVEL_CHOOSE_NAME:uint = 13' in n and 'TUTORIAL_LEVEL_COMPLETED:uint = 14' in n
assert 'dataM.myProfile.playerName = param1;\n         this.setTutorialLevel(BMTutorialManager.TUTORIAL_LEVEL_COMPLETED);' in n
assert 'param1 += 100;' in n and 'dataM.saveGuestData("setTutorialLevel");' in n
swf=Path(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
# The project's parser historically omits class static traits; retain the
# same byte parser and collect static method mappings for this test.
raw_parser="def parse(abc):\n"+Path("scripts/patch_code.py").read_text().split("def parse(abc):\n",1)[1].split("\ndef languages_fix",1)[0]
raw_parser=raw_parser.replace("classes = {}", "classes = {}; class_order=[]")
raw_parser=raw_parser.replace('class_name = names.get(name, (0, 0, ""))[2]', 'class_name = names.get(name, (0, 0, ""))[2]; class_order.append(class_name)')
raw_parser=raw_parser.replace('    for _ in range(count):\n        r.u()\n        r.traits()', '    for class_name in class_order:\n        r.u()\n        classes[class_name].update({names[n][2]:(n,m) for n,m in r.traits()})')
namespace=dict(g.__dict__);exec(raw_parser,namespace);parse_with_static=namespace['parse']
def method(path,cls,name):
 for tag,_,b in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=parse_with_static(abc)
  if cls not in classes or name not in classes[cls]:continue
  r=g.Reader(abc,bodies[classes[cls][name][1]][0]);size=r.many(5)[-1];return names,abc[r.p:r.p+size]
 raise AssertionError((cls,name))
_,native=method(Path('raw_assets/bmmClientCC.swf'),'BMTutorialManager','handleTutorialPlayerNameSelected')
_,compiled=method(swf,'BMTutorialManager','handleTutorialPlayerNameSelected');assert compiled==native
_,orig=method(Path('raw_assets/bmmClientCC.swf'),'BMTutorialManager','setTutorialLevel');names,post=method(swf,'BMTutorialManager','setTutorialLevel')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin'];save=bytes.fromhex('60852b2ca3454fd53a01');at=orig.index(save)
call=b'\x60'+g.enc(admin)+b'\x24\x7c\xd0\x4f'+g.enc(admin+2)+b'\x02';assert post==g.extend_at(orig,at,at+len(save),call,before=True)
# Compiled helper class and the actual dispatch invoking it.
hnames,hcode=method(swf,'LocalTutorialStarter','grantAtCompletion')
assert hcode and any(b'mechTutorialStarterV1' in b for tag,_,b in g.read_swf(swf)[2] if tag==82)
an,ac=method(swf,'MechAdmin','localBase')
callee=[i for i,v in an.items() if v[2]=='grantAtCompletion'];assert callee and any(b'\x46'+g.enc(i)+b'\x01' in ac or b'\x4f'+g.enc(i)+b'\x01' in ac for i in callee)
# Independent model of guard and atomic native-save semantics. Strict numeric
# compare intentionally rejects null, strings and Boolean malformed wallets.
KEY='mechTutorialStarterV1'
def strictnum(v,n):return type(v) in (int,float) and v==n
def stage(root,p,game=1,local=True):
 r=root.get('profile')
 if not local or game not in (1,2) or not r or KEY in root:return False
 if not all(strictnum(x,n) for x,n in [(r.get('tutorialLevel'),13),(p.get('tutorialLevel'),114),(r.get('level'),3),(p.get('level'),3),(r.get('tokens'),0),(p.get('tokens'),0),(p.get('tokens_bonus'),0),(p.get('tokens_supporter'),0)]):return False
 if not isinstance(p.get('playerName'),str) or not p['playerName'].strip():return False
 p['tokens']=p['tokens_bonus']=130;root[KEY]=True;return True
def base():return {'profile':{'tutorialLevel':13,'level':3,'tokens':0,'gold':4000,'XP':340},'items':[1,2,3],'other':{'factory':2}}, {'tutorialLevel':114,'level':3,'tokens':0,'tokens_bonus':0,'tokens_supporter':0,'playerName':'QA Guest','gold':4000,'XP':340}
checks=0
for game in (1,2):
 root,p=base(); before=deepcopy(root); assert stage(root,p,game)
 assert root[KEY] and p['tokens']==p['tokens_bonus']==130 and root['profile']==before['profile']
 # interruption before flush leaves durable old stage13, no grant, and can retry.
 fresh,fp=base();assert stage(fresh,fp,game);assert fp['tokens']==130
 # native single commit writes both stage + wallet alongside root marker.
 root['profile'].update({k:p[k] for k in ('tutorialLevel','level','tokens','gold','XP')})
 assert root['items']==before['items'] and root['other']==before['other']
 # repeated callback same session and reload after spending entirely: no refill.
 assert not stage(root,p,game);root['profile']['tokens']=0;p['tokens']=p['tokens_bonus']=0;assert not stage(root,p,game)
 checks+=2
# Reject each independent wrong stage, level, malformed/missing wallet, marker, name and context.
for side,key,vals in [('raw','tutorialLevel',[0,7,12,14,114,None,'13']),('live','tutorialLevel',[0,8,13,14,None,'114']),('raw','level',[1,2,4,50,None]),('live','level',[1,2,4,50,None]),('raw','tokens',[1,130,-1,'0',False,None]),('live','tokens',[1,130,-1,'0',False,None]),('live','tokens_bonus',[1,130,-1,None]),('live','tokens_supporter',[1,130,-1,None]),('live','playerName',['','   ',None,123])]:
 for value in vals:
  root,p=base();(root['profile'] if side=='raw' else p)[key]=value;before=deepcopy((root,p));assert not stage(root,p) and (root,p)==before;checks+=1
for marker in [None,False,True,'bad',130]:
 root,p=base();root[KEY]=marker;before=deepcopy((root,p));assert not stage(root,p) and (root,p)==before;checks+=1
for game,local in [(0,True),(3,True),(5,True),(1,False),(2,False)]:
 root,p=base();before=deepcopy((root,p));assert not stage(root,p,game,local) and (root,p)==before;checks+=1
print(f'PASS native unchanged nickname callback, exact pre-save op124, compiled helper dispatch, {checks} model tests; no retro or Android-runtime claim.')
