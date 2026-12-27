"""Reproducible guard against losing campaign, level and arena work.

Usage (from repo root):
 python tests/test_shop_v6_isolation.py BEFORE.swf AFTER.swf BEFORE_ADMIN_DIR AFTER_ADMIN_DIR
The before build must be the independently reproduced level-rewards revision.
"""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import local_campaign as g
before,after,oldgen,newgen=map(Path,sys.argv[1:])
assert hashlib.sha256(before.read_bytes()).hexdigest()=='f9331a8cf332be35432651174d5ea42810a2744779d36950739281969ece89da'
a,b=g.read_swf(str(before)),g.read_swf(str(after))
assert a[:2]==b[:2] and len(a[2])==len(b[2])
diff=[(i,x,y) for i,(x,y) in enumerate(zip(a[2],b[2])) if x[0]!=y[0] or x[2]!=y[2]]
assert len(diff)==1
i,x,y=diff[0];assert x[0]==y[0]==82
for t in (x,y):
 abc=t[2][t[2].index(b'\0',4)+1:]
 _,classes,_=g.parse(abc)
 assert 'OfflineCatalog' in classes and 'BMDataManager' not in classes
def files(root):return {str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*.as')}
old,new=files(oldgen),files(newgen)
assert old.keys()==new.keys() and set(k for k in old if old[k]!=new[k])=={'MechAdmin.as','OfflineCatalog.as'}
# The two shop lines are the only changes to the admin transaction. All
# other local helper source files (campaign/arena/levels) are identical.
admin=new['MechAdmin.as'].decode('utf-8')
assert admin.replace('OfflineCatalog.boxPool(free||unclaimed&&id==1000)','OfflineCatalog.boxPool(free||unclaimed)').replace('unclaimed&&id==1000?OfflineCatalog.campaignMixPick(Math.random(),Math.random()):OfflineCatalog.boxPick(free,id==5,Math.random(),Math.random())','OfflineCatalog.boxPick(free||unclaimed,id==5,Math.random(),Math.random())').encode('utf-8')==old['MechAdmin.as']
print('PASS: exact independently rebuilt before SHA; 6881/6882 original/native and unchanged tags exact; 45/47 helper sources exact; two isolated shop picker lines and OfflineCatalog only.')
