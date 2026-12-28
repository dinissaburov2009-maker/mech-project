#!/usr/bin/env python3
"""Route the local guest map's original floating values/WIN LOOT to a deterministic
presentation ledger. Native final payout methods are untouched; separately
MechAdmin field5 includes only the earned structure bonus, not base twice."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

def relocate(code,start,end,tail):
    resume=start+4
    return (code[:start]+g.pad(g.jump(len(code)-resume)+b'\x09',end-start)
        +code[end:]+tail+g.jump(resume-len(code)-len(tail)-4))
def rewrite(names,methods):
    admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
    value,=[i for i,v in names.items() if v[2]=='campaignValue']
    def call(field,coords=False):
        args=b'\x24'+bytes([field])+(b'\xd1\xd2\x24\x00' if coords else b'')
        return b'\x60'+g.enc(admin)+args+b'\x46'+g.enc(value)+bytes([4 if coords else 1])
    d=methods['destroyMapObject']
    anchor=bytes.fromhex('62082c01ab96') # _loc8_ != ""
    assert d.count(anchor)==1
    at=d.index(anchor)
    # Keep native gold assignment if candidate returns -1 (strict scope
    # fallback). Otherwise override with exact/estimated tile gold.
    store=bytes.fromhex('746309')
    extra=call(9,True)+bytes.fromhex('2a2400')+g.jump(len(store)+4,0x15)+store+g.jump(1)+b'\x29'
    extra+=call(10,True)+bytes.fromhex('74630a')
    # Both original branches into this straight-line condition are preserved.
    d=g.extend_at(d,at,at+len(anchor),extra,before=True)
    old=bytes.fromhex('d0620862094fe77002') # original progressAdded(upgrade,gold)
    assert d.count(old)==1 and names[14439][2]=='progressAdded'
    at=d.index(old)
    new=bytes.fromhex('d062086209620a4fe77003')
    d=relocate(d,at,at+len(old),new)
    methods['destroyMapObject']=d
    # Native WIN LOOT text read only. The helper reconstructs from unique
    # persisted map cells, not by crediting or replaying past pickups.
    r=methods['refreshLootGoldAndXp']
    for old,field in [(bytes.fromhex('60852b66f23866b647'),11),(bytes.fromhex('60852b66f23866b747'),12)]:
        assert r.count(old)==2
        for at in reversed([i for i in range(len(r)) if r.startswith(old,i)]):
            r=relocate(r,at,at+len(old),call(field))
    methods['refreshLootGoldAndXp']=r
    # Loot tile native sequence is destroy -> addProgress. Repaint after the
    # save so derived ledger includes the just-collected tile, scoped only.
    a=methods['addProgress'];assert a[-1:]==b'\x47'
    refresh=b'\xd0\x4f'+g.enc(14497)+b'\x00'
    assert names[14497][2]=='refreshLootGoldAndXp'
    methods['addProgress']=a[:-1]+call(13)+g.jump(len(refresh),0x12)+refresh+b'\x47'
    return methods

def patch(abc):
    names,classes,bodies=g.parse(abc);cls=classes['BMScreenMissionBaseMap']
    metas={};methods={}
    for m in ['destroyMapObject','refreshLootGoldAndXp','addProgress']:
        start,end,header=bodies[cls[m][1]];r=g.Reader(abc,start);r.many(4);size=r.u()
        code=abc[r.p:r.p+size];rest=abc[r.p+size:end];assert rest==b'\x00'
        metas[m]=(start,end,header,rest);methods[m]=code
    methods=rewrite(names,methods);edits=[]
    for m,new in methods.items():
        start,end,header,rest=metas[m];header[0]=max(header[0],8)
        edits.append((start,end,b''.join(map(g.enc,header))+g.enc(len(new))+new+rest))
    for start,end,body in sorted(edits,reverse=True):abc=abc[:start]+body+abc[end:]
    g.parse(abc);return abc

def run(path):
    version,head,tags=g.read_swf(str(path));parts=[head];count=0
    for tag,whole,data in tags:
        if tag==82:
            at=data.index(b'\0',4)+1;abc=data[at:]
            if 'BMScreenMissionBaseMap' in g.parse(abc)[1]:
                data=data[:at]+patch(abc);whole=g.struct.pack('<HI',(82<<6)|63,len(data))+data;count+=1
        parts.append(whole)
    assert count==1
    body=b''.join(parts);Path(path).write_bytes(b'CWS'+bytes([version])+g.struct.pack('<I',len(body)+8)+g.zlib.compress(body,9))
    print('Native map floating gold/XP and WIN LOOT: scoped presentation ledger; native terminal unchanged.')
if __name__=='__main__':run(Path(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF))
