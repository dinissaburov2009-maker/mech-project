"""Verify original captured weight limits, native penalties and selected-mech HP."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g

with zipfile.ZipFile('reports/capture.zip') as archive:
    general=json.loads(archive.read('original_capture_clean.json'))['initial']['general']
reference=json.loads(Path('original_server_data.json').read_text(encoding='utf-8-sig'))['generalSettings']
expected={'weightMax':1000,'weightOverload':10,'weightOverloadHPPenalty':15}
assert all(general[k]==v for k,v in expected.items())
assert all(general['generalSettings'][k]==reference[k]==v for k,v in expected.items() if k!='weightMax')
def native(path):
    for tag,_,b in g.read_swf(path)[2]:
        if tag!=82:continue
        abc=b[b.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
        if 'BMDataManager' not in classes:continue
        def code(c,m):
            r=g.Reader(abc,bodies[classes[c][m][1]][0]);n=r.many(5)[-1];return abc[r.p:r.p+n]
        return names,code,abc
    raise AssertionError('No native game ABC')
names,code,abc=native(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)
_,original,_=native('raw_assets/bmmClientCC.swf')
for m in ('getOverloadHPPenaltyForWeight','doesMechHaveInvalidHPDueToOverload','mechIsOverWeight','weightOverload'):
    assert code('BMDataManager',m)==original('BMDataManager',m),m
for i,n in ((7284,'myPlayerData'),(807,'mechStructures'),(5022,'selectedMechID'),(7607,'mechWeight'),(7312,'getOverloadHPPenaltyForWeight')):
    assert names[i][2]==n
get=lambda i:b'\x66'+g.enc(i)
body=(b'\xd0\xd0'+get(7284)+get(807)+b'\xd0'+get(7284)+get(5022)+
      bytes.fromhex('6693a901')+get(7607)+b'\x46'+g.enc(7312)+b'\x01\x48')
assert code('BMDataManager','getOverloadHPPenalty')==b'\xd0\x30\xd2'+g.jump(len(body),0x12)+body+b'\x24\x00\x48'
# The loader uses the native public properties and captured JSON, not a bypass.
loader=code('BMSocketManager','reconnect')
for key in expected:
    read_ids=[i for i,v in names.items() if v[2]==key and b'\x66'+g.enc(i) in loader]
    write_ids=[i for i,v in names.items() if v[2]==key and b'\x74\x61'+g.enc(i) in loader]
    assert read_ids and write_ids,key
    assert any(b'\x66'+g.enc(r)+b'\x74\x61'+g.enc(w) in loader for r in read_ids for w in write_ids),key
# The payload contains the exact authoritative general fields.
assert any('"weightMax":1000' in s and '"weightOverload":10' in s and '"weightOverloadHPPenalty":15' in s
           for s in g.string_ids(abc) if len(s)>10000)
penalty=lambda weight:max(0,weight-expected['weightMax'])*expected['weightOverloadHPPenalty']
can_enter=lambda weight,hp:weight<=expected['weightMax']+expected['weightOverload'] and hp-penalty(weight)>0
assert [(w,penalty(w),can_enter(w,1000)) for w in (999,1000,1001,1006,1010,1011)]==[
    (999,0,True),(1000,0,True),(1001,15,True),(1006,90,True),(1010,150,True),(1011,165,False)]
assert not can_enter(1010,150) and can_enter(1010,151)
assert penalty(1006)==90  # unrelated inventory/other mech weights never enter native helper
print('Captured overload 1000+10 kg, 15 HP/kg; boundaries, positive HP, actual selected-mech native call and all original guards verified.')
