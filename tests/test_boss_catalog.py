"""Check complete captured loadouts and separation from player loot in the compiled APK."""
import base64,json,sys,zlib,zipfile
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()));sys.path.insert(0,str(Path('tools').resolve()))
import offline_bosses as boss
import offline_catalog as c
import local_campaign as game
expected,support=boss.data()
assert len(expected)==60 and len(support)==114 and {'KING CLAW','PUMPKINATOR'}<=expected.keys()
assert 1157 in {r['itemID'] for r in support}
active,map_ids,admin=c.catalog();free,premium,factory=c.drop_pools(active)
ids={r['itemID'] for r in support}
assert not ids & (set(admin)|set(free)|set(premium)|{id for pool in factory[1:] for id in pool})
assert all(r['isDeprecated'] for r in support)
assert 'if (!row.hasOwnProperty(field) || row[field]==null) continue;' in boss.generate()
assert 'row.color==null ? 0' in boss.generate()
actual=None;records=None;native=None
for tag,_,data in game.read_swf(sys.argv[1] if len(sys.argv)>1 else game.OUT_SWF)[2]:
    if tag!=82: continue
    abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=game.parse(abc)
    if 'BMSinglePlayerManager' in classes: native=(abc,names,classes,bodies)
    if 'OfflineBosses' in classes:
        for s in game.string_ids(abc):
            if s.startswith('{"SIMO WHITEDEATH"'): actual=json.loads(s)
            elif len(s)>100 and s.startswith('eN'):
                try:
                    r=c.decode(zlib.decompress(base64.b64decode(s)))
                    if len(r)==len(support): records=r
                except Exception: pass
assert actual==expected and records==support
abc,names,classes,bodies=native
def method(owner,name):
    r=game.Reader(abc,bodies[classes[owner][name][1]][0]); n=r.many(5)[-1];return abc[r.p:r.p+n]
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert b'\x46'+game.enc(admin+4)+b'\x04' in method('BMSinglePlayerManager','getMissionBossData')
assert b'\x46'+game.enc(admin+5)+b'\x01' in method('BMWorldMapBossData','getColor')
print('All 60 boss loadouts, 114 exact enemy-only records, loot separation and APK dispatch passed.')
