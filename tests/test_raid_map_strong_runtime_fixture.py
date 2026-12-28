"""Recorded synthetic native Android evidence, not a new game run."""
import base64,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path('qa').resolve()));from read_raid_lab_sol import parse
j=json.loads(Path('qa/raid467-r14-strong-runtime-fixtures.json').read_text())
assert j['r14LabSWFSHA256']=='116389eba6e3860b6ed10ee5674176f99bdde3b2460090db4a058096a5d7d0c2'
d={}
for n,r in j['files'].items():
 b=base64.b64decode(r['sol_base64'],validate=True);assert len(b)==r['size'] and hashlib.sha256(b).hexdigest()==r['sha256'];d[n]=parse(b)
def diff(a,b):return {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
seed=d['seed-strong.sol'];assert len(seed['items'])==28
h=d['r14-strong-home.sol'];assert diff(seed,h)=={'mechBoxState','mechBaseSnapshot'}
b=d['r14-strong-map.sol'];assert diff(h,b)=={'mechLocalRaidMapPractice'}
r=b['mechLocalRaidMapPractice'];s=r['pending'];assert r['sequence']==2 and r['last']==h['mechLocalRaidMapPractice']['last']
assert s['position']==39 and s['progress']==[] and [(a['hp'],a['energy'],a['energyRegeneration'],a['heat'],a['heatCooling']) for a in s['stats']]==[(2360,558,302,460,270),(2360,484,270,534,302)]
for name,progress,position,hp in [('r14-strong-auto2.sol',[24],31,2133),('r14-strong-auto3.sol',[24,26],33,2024),('r14-strong-auto4.sol',[24,26,6],13,1806),('r14-strong-boss-start.sol',[24,26,6,2],9,1586)]:
 c=d[name];assert diff(b,c)=={'mechLocalRaidMapPractice'}
 q=c['mechLocalRaidMapPractice'];z=q['pending'];assert q['sequence']==2 and q['last']==r['last'] and z['ticket']==s['ticket']
 assert z['progress']==progress and z['position']==position and [a['hp'] for a in z['stats']]==[hp,2360]
 assert [p[0] for p in z['startPairs']]==sorted(progress)
print('PASS recorded R14 separate strong native map, first four groups actually cleared, all28 items/profile/Arena unchanged. Not earned-rate or new run.')

allclear=d['r14-strong-final-result.sol'];assert diff(b,allclear)=={'mechLocalRaidMapPractice'}
q=allclear['mechLocalRaidMapPractice'];z=q['pending']
assert q['sequence']==2 and q['last']==r['last'] and z['ticket']==s['ticket']
assert z['progress']==[24,26,6,2,4] and z['position']==3 and [a['hp'] for a in z['stats']]==[1178,2360]
assert z['startPairs']==[[2,2,7],[4,4,5],[6,2,7],[24,4,5],[26,2,7]]
v=d['r14-strong-victory.sol'];assert diff(b,v)=={'mechLocalRaidMapPractice'}
w=v['mechLocalRaidMapPractice'];assert w['pending'] is None and w['sequence']==2 and w['last']=={'id':2,'mapKey':s['ticket']['mapKey'],'outcome':'win'}
home=d['r14-strong-win-home.sol'];assert diff(v,home)=={'mechBoxState'}
print('PASS recorded R14 all five hostile cells (including actual two-boss battle), terminal win and Continue/home; only independent key/clock, no campaign/arena/reward changes.')

cold=d['r14-strong-win-cold-home.sol'];assert diff(home,cold)=={'mechBoxState','mechBaseSnapshot'}
assert cold['mechLocalRaidMapPractice']==home['mechLocalRaidMapPractice']
print('PASS recorded R14 full native Tier4 victory cold terminal, all raw data exact except clocks.')

precold=d['r14-preterminal-cold-home.sol'];assert diff(allclear,precold)=={'mechBoxState','mechBaseSnapshot'}
assert precold['mechLocalRaidMapPractice']==allclear['mechLocalRaidMapPractice']
rec=d['r14-preterminal-recovered.sol'];assert diff(precold,rec)=={'mechLocalRaidMapPractice'}
assert rec['mechLocalRaidMapPractice']==v['mechLocalRaidMapPractice']
rec_home=d['r14-preterminal-home.sol'];assert diff(rec,rec_home)=={'mechBoxState'}
print('PASS recorded R14 actual preterminal interruption recovery VICTORY/Continue/home with same terminal and no replays or reward changes.')

assert j['r14NormalSWFSHA256']=='adbcf8dddf3ff45bf015aa6eeb167a4fbd0ac2f6e3f9d2fc9afefd40caa0816b'
normal=d['r14-normal-home.sol'];assert diff(rec_home,normal)=={'mechBoxState','mechBaseSnapshot'}
smoke=d['r14-normal-smoke.sol'];assert diff(normal,smoke)=={'mechBoxState','mechLocalArena'}
assert diff(normal['mechLocalArena'],smoke['mechLocalArena'])=={'pending','season'}
assert normal['mechLocalArena']['pending']==[] and smoke['mechLocalArena']['pending']==0
assert smoke['mechLocalArena']['season']['rewards']==[] and smoke['mechLocalArena']['season']['played'] is False
assert smoke['mechLocalRaidMapPractice']==v['mechLocalRaidMapPractice']
print('PASS recorded R14 normal cold terminal and UI smoke; no campaign profile, rank, inventory, wallet or practice changes; legacy Arena metadata normalized.')
