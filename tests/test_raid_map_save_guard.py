"""Compiled native guard before raw profile rewrite; dormant without bound map."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g

def methods(path):
    for tag,_,data in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes:continue
        def body(method):
            at,end,_=bodies[classes['BMDataManager'][method][1]]
            r=g.Reader(abc,at);size=r.many(5)[-1]
            return abc[r.p:r.p+size],abc[r.p+size:end]
        return names,body
    raise AssertionError('No native game ABC')
_,native=methods('raw_assets/bmmClientCC.swf')
names,current=methods(sys.argv[1] if len(sys.argv)>1 else 'out/patched.swf')
old,oldrest=native('saveGuestData');new,rest=current('saveGuestData')
reset=bytes.fromhex('d02cbc3c4fd63a01');at=old.index(reset)
assert old.count(reset)==1 and reset not in new and rest==oldrest
assert new[at]==0x10 and new[at+4]==0x09
end=at+4+int.from_bytes(new[at+1:at+4],'little',signed=True)
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
helper,=[i for i,v in names.items() if v[2]=='localRaidMapSaveGuard']
guard=b'\x60'+g.enc(admin)+b'\xd0\xd1\x46'+g.enc(helper)+b'\x02'+g.jump(1,0x12)+b'\x47'
assert new[end:end+len(guard)]==guard
assert new[end+len(guard):end+len(guard)+len(reset)]==b'\x02'*len(reset)
back=end+len(guard)+len(reset)
assert new[back]==0x10 and back+4+int.from_bytes(new[back+1:back+4],'little',signed=True)==at+4
assert current('loadSharedObjectGuestData')[0].count(b'\x46'+g.enc(helper)+b'\x02')==0
print('PASS native save guard redirects exact pre-write reset call, same exception ranges, early return only if owned, otherwise returns to original native profile write; raw load unchanged.')
