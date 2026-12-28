"""Recorded synthetic Android evidence, not a new game run."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
j=json.loads(Path('qa/raid467-r13-quit-runtime-fixtures.json').read_text())
assert j['r13LabSWFSHA256']=='d992eddd901493610256a3585abb339843862796c77558562374dd87ca1592c5'
def files(j):
 d={}
 for n,r in j['files'].items():
  b=base64.b64decode(r['sol_base64'],validate=True);assert len(b)==r['size'] and hashlib.sha256(b).hexdigest()==r['sha256'];d[n]=parse(b)
 return d
def diff(a,b):return {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
d=files(j);old=files(json.loads(Path('qa/raid467-r11-runtime-fixtures.json').read_text()))['r11-team-loss-home.sol']
cold=d['r13-cold-loss-home.sol'];assert diff(old,cold)=={'mechBoxState','mechBaseSnapshot','mechLocalArena'}
assert diff(old['mechLocalArena'],cold['mechLocalArena'])=={'coinDay'}
assert cold['mechLocalRaidMapPractice']==old['mechLocalRaidMapPractice']
a=d['r13-baseline.sol'];assert diff(cold,a)=={'mechDailyLogin','items','profile'}
assert len(a['items'])==84 and a['items'][:81]==cold['items'];assert diff(cold['profile'],a['profile'])=={'lastBattleCreditAddon'}
b=d['r13-new-map.sol'];assert diff(a,b)=={'mechLocalRaidMapPractice'}
r=b['mechLocalRaidMapPractice'];s=r['pending'];assert r['sequence']==2 and r['last']==old['mechLocalRaidMapPractice']['last']
assert s['progress']==[] and s['position']==39 and [x['hp'] for x in s['stats']]==[1328,970]
c=d['r13-quit-map.sol'];assert diff(b,c)=={'mechLocalRaidMapPractice'}
r2=c['mechLocalRaidMapPractice'];z=r2['pending'];assert r2['sequence']==2 and r2['last']==r['last'] and z['ticket']==s['ticket']
assert z['progress']==[] and z['position']==31 and z['activeMech']==1 and z['startPairs']==[[24,4,5]]
assert [(x['hp'],x['hpMax']) for x in z['stats']]==[(1140,1328),(970,970)]
assert len(c['items'])==84
print('PASS recorded R13 actual native combat quit after damage, exact pending HP/position/no clear, 84 items/profile/Arena unchanged; cold R11 terminal and new repeat.')

f=d['r13-cold-quit-map.sol'];assert diff(c,f)=={'mechBoxState','mechBaseSnapshot'}
assert f['mechLocalRaidMapPractice']==c['mechLocalRaidMapPractice']
print('PASS recorded R13 actual cold damaged return: entire checkpoint HP/location/enemies unchanged; only clocks advanced.')
