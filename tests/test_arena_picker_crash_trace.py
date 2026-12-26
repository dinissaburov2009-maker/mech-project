"""Release crash diagnostics preserve native method bodies and exact error."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

def methods(path):
 for tag,_,data in g.read_swf(path)[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
  if 'BMScreenVS' not in classes:continue
  def body(c,n):
   r=g.Reader(abc,bodies[classes[c][n][1]][0]); size=r.many(5)[-1];return abc[r.p:r.p+size]
  return names,body
 raise AssertionError('No game ABC')
_,original=methods('raw_assets/bmmClientCC.swf')
names,current=methods(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
trace,=[i for i,v in names.items() if v[2]=='localArenaPickerTrace']
for m,step,details in [('createRestOfPickMechsSub',1,b'\xd1\x21'),('moveMechToPickMechInterfaceCompleted',2,b'\xd1\xd2'),('pickMechsReadyClickedSub',3,b'\x21\x21'),('onPickMechsTimerTrigger',4,b'\x21\x21')]:
 old=original('BMScreenVS',m)
 probe=b'\x60'+g.enc(admin)+b'\xd0\x24'+bytes([step])+details+b'\x4f'+g.enc(trace)+b'\x04'
 assert current('BMScreenVS',m)==old[:2]+probe+old[2:]
s=Path('scripts/LocalArenaMatch.as').read_text();e=Path('scripts/AdminErrors.as').read_text()
assert 'if(pickTrace.length>16)pickTrace.shift()' in s and 'if(step==4){pickLastTick=' in s
assert 'if(vs!==searchVS||(phase!="pick"&&phase!="battle"))return;' in s
assert 'cardHolders=' in s and 'chosen=' in s and 'clock=' in s and ' ready=' in s
for key in ('readyTap','confirmEnter','confirmValid','chosenStored','confirmCloseDone','pickTimeout','pickFlowDone','battleScreensDone'):assert 'pickerPoint("'+key+'")' in s
assert 'var original:Error=err as Error;' in e and 'original.errorID' in e and 'original.getStackTrace()' in e and 'if(pick)s+="\\n"+pick' in e
assert 'errors.push(s.substr(0,1200))' in e and 'if(errors.length>20)errors.shift()' in e and 'st.addChild(toast)' in e
assert 'e.preventDefault' not in e and 'e.stopImmediatePropagation' not in e
# Verify actual compiled handler does not invoke Error(1) and uses astype
# on the original event object. This was the reason the v100 stack pointed
# at MechAdmin/onCrash instead of the true failing callback.
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')[2]:
 if tag not in (72,82):continue
 abc=data[data.index(b'\0',4)+1:] if tag==82 else data
 names,classes,bodies=g.parse(abc)
 if 'MechAdmin' not in classes:continue
 rr=g.Reader(abc,bodies[classes['MechAdmin']['onCrash'][1]][0]);size=rr.many(5)[-1];code=abc[rr.p:rr.p+size]
 error,=[i for i,v in names.items() if v[2]=='Error']
 assert b'\x60'+g.enc(error)+b'\x87' in code # astypelate, not Error() invocation
 assert b'\x46'+g.enc(error)+b'\x01' not in code
 break
else:raise AssertionError('No compiled MechAdmin crash handler')
print('Native callback milestone probes preserve complete original bodies; error ID, stack, bounded picker context and red overlay remain active.')
