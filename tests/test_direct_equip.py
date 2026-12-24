"""Verify direct native Equip uses local save rather than a pending server reply."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as game
for tag,_,data in game.read_swf(sys.argv[1] if len(sys.argv)>1 else game.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=game.parse(abc)
 if 'BMDataManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 r=game.Reader(abc,bodies[classes['BMDataManager']['equipSpecificItem'][1]][0]);n=r.many(5)[-1];equip=abc[r.p:r.p+n]
 wait=bytes.fromhex('60832b265600d046c8390027d34fa0400560862b66e63c2c98a4024f975b01')
 assert wait not in equip
 assert b'\x60'+game.enc(admin)+b'\x24\x10\xd0\x4f'+game.enc(admin+2)+b'\x02' in equip
 break
else:raise AssertionError('No game ABC')
print('Native recommendation Equip local-save dispatch verified.')
