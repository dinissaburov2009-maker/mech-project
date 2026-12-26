"""Exact local-only camera refresh hooks; no native camera/step/state changes.
Usage: python tests/test_camera_reframe.py BASE_V99.swf CANDIDATE.swf
"""
from pathlib import Path
import sys,math
src=Path('tools/local_campaign.py').read_text();g={'__name__':'notmain'};exec(src,g)

def game(path):
 for tag,w,d in g['read_swf'](str(path))[2]:
  if tag!=82:continue
  a=d[d.index(b'\0',4)+1:];names,classes,bodies=g['parse'](a)
  if 'BMScreenBattle' in classes:return a,names,classes,bodies
 raise AssertionError('missing game')
def code(s,m):
 a,names,classes,bodies=s;st,e,h=bodies[classes['BMScreenBattle'][m][1]];r=g['Reader'](a,st);r.many(4);n=r.u();return a[r.p:r.p+n]
assert len(sys.argv)==3
old=game(sys.argv[1]);new=game(sys.argv[2]);names=new[1];assert new[2]==old[2];assert set(new[3])==set(old[3]);assert all(new[1][k]==v for k,v in old[1].items());assert len(new[1])==len(old[1])+1
changed=[]
for m,(st,end,h) in old[3].items():
 ns,ne,nh=new[3][m]
 if old[0][st:end]!=new[0][ns:ne]:changed.append(m)
# Appending the new helper's pool string renumbers subsequent offline
# payload literals in exactly two existing initialize/reconnect methods.
# Prove byte-for-byte identical opcodes and literal values after remapping.
behavior={old[2]['BMScreenBattle'][m][1] for m in ['pushMech','pushAnimEnded','teleportSuccessSub']}
literal_only={old[2]['BMDataManager']['initializeLocalMode'][1],old[2]['BMSocketManager']['reconnect'][1]}
assert set(changed)==behavior|literal_only,changed
old_strings={i:s for s,i in g['string_ids'](old[0]).items()}
new_strings={i:s for s,i in g['string_ids'](new[0]).items()}
remaps=0
for m in literal_only:
 st,en,h=old[3][m];ns,ne,nh=new[3][m];assert h==nh
 a=old[0][st:en];b=new[0][ns:ne];assert len(a)==len(b)
 for i,(v,w) in enumerate(zip(a,b)):
  if v==w:continue
  assert a[i-1]==b[i-1]==0x2c # pushstring only
  r=g['Reader'](a,i);u=r.u();r=g['Reader'](b,i);v=r.u()
  assert old_strings[u]==new_strings[v]
  remaps+=1
assert remaps==27,remaps
# Verify byte-for-byte entire native camera formulas/input, native marker function,
# walk/jump/teleport control path, battle steps, and manual policy unchanged.
for m in ['battleViewHandler','zoomClicked','refreshMechCodeStepMarker','moveMechToStepSuccess','fireLocallyCalculationsSub_pushPull','activateManualZoomOut','teleportCanceled']:
 assert code(old,m)==code(new,m),m

def enc_name(n):
 ids=[i for i,v in names.items() if v[2]==n];assert len(ids)==1;return g['enc'](ids[0])
helper=b'\x60'+enc_name('MechAdmin')+b'\x46'+enc_name('localBattleCameraRefresh')+b'\x00'
qscreen=b'\xd0\x66'+g['enc'](10737)
push_view=bytes.fromhex('d0d066c951d066a353a068c951d024014fab5501d024024fab5501')
view=bytes.fromhex('d0d066c951d066a253a068c951d024014fab5501d024024fab5501')
def guard(body):
 local=helper+g['jump'](len(body),0x12)+body
 return qscreen+g['jump'](len(local),0x12)+local
ret=bytes.fromhex('62136212a248')
push_old=code(old,'pushMech');push_new=code(new,'pushMech');assert push_old.endswith(ret) and push_new.endswith(ret)
assert push_new[:len(push_old)-len(ret)]==push_old[:-len(ret)]
pextra=push_new[len(push_old)-len(ret):-len(ret)]
local=guard(push_view);positive=b'\x62\x13\x24\x00'+g['jump'](len(local),0x0e)+local
assert pextra==b'\x62\x07'+g['jump'](len(positive),0x11)+positive
end_old=code(old,'pushAnimEnded');end_new=code(new,'pushAnimEnded');size=len(end_new)-len(end_old)
eextra=end_new[2:2+size];assert end_new[:2]==end_old[:2] and end_new[2+size:]==end_old[2:]
assert eextra==b'\xd1'+g['jump'](len(guard(view)),0x11)+guard(view)
tele_old=code(old,'teleportSuccessSub');tele_new=code(new,'teleportSuccessSub')
a=tele_old.index(bytes.fromhex('d066865212090000d04fad5500101b0000'))+8
assert tele_new==g['extend_at'](tele_old,a,a+5,guard(view))

# Execute the actual inserted branch/control-flow bytes with a toy interpreter
# covering only the restricted camera ops. No model of battles, AP or damage.
# Direct camera writes are budget field only; calls are native marker refresh.
def run(buf,refresh,amount,screen,scope):
 pc=0;stack=[];frames=0;markers=[];steps=0
 def u():
  nonlocal pc
  v=0;sh=0
  while True:
   b=buf[pc];pc+=1;v|=(b&127)<<sh;sh+=7
   if not b&128:return v
 def name(x):return names[x][2]
 while pc<len(buf):
  steps+=1;assert steps<100
  op=buf[pc];pc+=1
  if op==0xd0:stack.append('this')
  elif op==0xd1:stack.append(refresh)
  elif op==0x62:
   i=u();assert i in (7,19);stack.append(refresh if i==7 else amount)
  elif op==0x24:
   v=buf[pc];pc+=1;stack.append(v)
  elif op==0x66:
   n=name(u());assert stack.pop()=='this'
   assert n in ('_screenInitiated','_refreshBattleView_low_frames','BATTLE_VIEW_LOW_QUALITY_FRAMES_PUSH','BATTLE_VIEW_LOW_QUALITY_FRAMES')
   stack.append({'_screenInitiated':screen,'_refreshBattleView_low_frames':frames,'BATTLE_VIEW_LOW_QUALITY_FRAMES_PUSH':40,'BATTLE_VIEW_LOW_QUALITY_FRAMES':16}[n])
  elif op==0x60:
   assert name(u())=='MechAdmin';stack.append('admin')
  elif op==0x46:
   assert name(u())=='localBattleCameraRefresh' and u()==0 and stack.pop()=='admin';stack.append(scope)
  elif op in (0x11,0x12,0x0e):
   j=int.from_bytes(buf[pc:pc+3],'little',signed=True);pc+=3
   if op==0x0e:
    b=stack.pop();a=stack.pop();take=not a>b
   else:take=bool(stack.pop())==(op==0x11)
   if take:pc+=j
   assert 0<=pc<=len(buf)
  elif op==0xa0:
   b=stack.pop();a=stack.pop();stack.append(a+b)
  elif op==0x68:
   assert name(u())=='_refreshBattleView_low_frames';frames=stack.pop();assert stack.pop()=='this'
  elif op==0x4f:
   assert name(u())=='refreshMechCodeStepMarker' and u()==1;markers.append(stack.pop());assert stack.pop()=='this'
  else:raise AssertionError((pc,hex(op)))
 assert not stack
 return frames,markers
n=0
for refresh in (False,True):
 for amount in (-2,-1,0,1,2,4,float('nan')):
  for screen in (False,True):
   for scope in (False,True):
    exp=not refresh and amount>0 and screen and scope
    assert run(pextra,refresh,amount,screen,scope)==((40,[1,2]) if exp else (0,[]));n+=1
    exp=not refresh and screen and scope
    assert run(eextra,refresh,amount,screen,scope)==((16,[1,2]) if exp else (0,[]));n+=1
    exp=screen and scope
    assert run(guard(view),refresh,amount,screen,scope)==((16,[1,2]) if exp else (0,[]));n+=1
source=Path('scripts/fix_admin_ui.py').read_text();scope=source.split('public static function localBattleCameraRefresh():Boolean {',1)[1].split('    }',1)[0]
assert 'LocalArenaReplay.isPlaying()' in scope and 'LocalArenaMatch.battleRunning&&LocalArenaMatch.fullCombat(dm)' in scope
assert 'dm.player1PlayerID==dm.LOCAL_PLAYER_ID' in scope and 'dm.player2PlayerID==dm.LOCAL_OPPONENT_ID' in scope and 'dm.battleType=="mission"' in scope
assert '!dm.raidData.isRaidInProgress()' in scope and '!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()' in scope
print('PASS: native ABC method bodies',len(old[3]),'3 behavioral camera hooks, 2 literal-only methods (27 equal-value renumberings); actual inserted AVM2 branch cases',n,'with unchanged regular native refresh branches, automatic formulas, manual zoom and push/move state.')
