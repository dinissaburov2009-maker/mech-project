"""Recorded synthetic Android evidence, not a new game run."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
j=json.loads(Path('qa/raid467-r14-discard-runtime-fixtures.json').read_text())
assert j['r14LabSWFSHA256']=='116389eba6e3860b6ed10ee5674176f99bdde3b2460090db4a058096a5d7d0c2'
def files(j):
 d={}
 for n,r in j['files'].items():
  b=base64.b64decode(r['sol_base64'],validate=True);assert len(b)==r['size'] and hashlib.sha256(b).hexdigest()==r['sha256'];d[n]=parse(b)
 return d
def diff(a,b):return {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
d=files(j);old=files(json.loads(Path('qa/raid467-r13-quit-runtime-fixtures.json').read_text()))['r13-cold-quit-map.sol']
seed=d['seed-mismatch.sol'];assert diff(old,seed)=={'items'}
a=[i for i in old['items'] if i['equipped']==1 and i['equipmentType']=='torso'][0]
assert (a['itemID'],a['power'])==(22504,54112);a['power']=54113;assert old==seed
cold=d['r14-cold-baseline.sol'];assert diff(seed,cold)=={'mechBoxState','mechBaseSnapshot'}
assert cold==d['r14-question.sol']==d['r14-cancel.sol']
assert len({j['files'][n]['sha256'] for n in ('r14-cold-baseline.sol','r14-question.sol','r14-cancel.sol')})==1
c=d['r14-discard.sol'];assert diff(cold,c)=={'mechLocalRaidMapPractice'}
r=c['mechLocalRaidMapPractice'];assert r['pending'] is None and r['sequence']==2 and r['last']=={'id':2,'mapKey':cold['mechLocalRaidMapPractice']['pending']['ticket']['mapKey'],'outcome':'abort'}
f=d['r14-fresh-map.sol'];assert diff(c,f)=={'mechLocalRaidMapPractice'}
q=f['mechLocalRaidMapPractice'];s=q['pending'];assert q['sequence']==3 and q['last']==r['last'] and s['ticket']['id']==3
assert s['progress']==[] and s['position']==39 and [a['hp'] for a in s['stats']]==[1328,970]
assert [a for a in json.loads(s['equipment']) if a[0]==1 and a[1]=='torso']==[[1,'torso',0,22504,0,54113,316]]
assert len(f['items'])==84
print('PASS recorded R14 actual same-map mismatch prompt; Cancel byte exact; YES changes only practice key; explicit fresh ticket3 and new legal equipment fingerprint; no owner data.')

z=d['r14-fresh-cold-map.sol'];assert diff(f,z)=={'mechBoxState','mechBaseSnapshot'}
assert z['mechLocalRaidMapPractice']==f['mechLocalRaidMapPractice']
print('PASS recorded R14 actual matching fresh cold resume; full pending and profile unchanged, only clocks advanced.')
