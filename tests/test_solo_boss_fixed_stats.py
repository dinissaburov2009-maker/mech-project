"""Exact observed solo maxima using native fixed fields, plus bounded Hard inference."""
import collections,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import offline_bosses as boss
table=boss.solo_fixed_stat_table()
assert collections.Counter(r[8] for r in table.values())=={'observed_first_clear':7,'observed':8,'inferred_from_insane':6}
for k,r in table.items():
    story,slot,mode,name=k.split(':',3)
    assert story=='0' and mode in ('0','1','2') and r[0]>0
    assert len(r)==11 and all(isinstance(n,int) and n>0 for n in r[2:8])
    assert [math.floor(n*r[1]+.5) for n in r[2:5]]==r[10]
    assert max(abs(a-b) for a,b in zip(r[9],r[10]))<=1
    if mode=='0':assert r[9]==r[10] and r[8]=='observed_first_clear'
    if r[8]=='inferred_from_insane':
        other=table[':'.join((story,slot,'2',name))]
        assert r[2:5]==other[2:5]
        assert r[1]==1.5 and other[1]==2
for m,expected in enumerate(([683,125,150],[1707,312,375],[2276,416,500])):
    r=table[f'0:81:{m}:BIGBOY']
    assert r[2:5]==[1138,208,250] and r[9]==r[10]==expected
s=boss.generate()
assert ('private static const SOLO_FIXED:Object='+json.dumps(table,separators=(',',':'))+';') in s
fn=s.split('private static function fixedSolo(',1)[1].split('private static function fixedTeam(')[0]
for guard in ('story!=0','player1PlayerID!=dm.LOCAL_PLAYER_ID','guestSharedObject==null','isRaidInProgress()','battleType!="mission"','battleSubType!="boss"','battleMechsPerPlayer!=1','computerMechStructures!=null','currentMissionSlot!=location','currentMissionMode!=mode','loc.bossID!=name','computerDifficultyMultiplier!=rule[1]','mode==0 && dm.singlePlayerM.didCompleteSlot'):
    assert guard in fn,guard
for i,field in enumerate(('fixed_hp','fixed_energyBase','fixed_heatBase','fixed_resist1','fixed_resist2','fixed_resist3'),2):
    assert f'result.{field}=rule[{i}];' in fn
for field in ('fixed_energyAddon','fixed_heatAddon','fixed_bullets','fixed_rockets','generalDamageRatio','stompDamageRatio'):
    assert field not in fn
native=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/screens/BMScreenBattle.as').read_text()
section=native.split('private function createMechBattleData(',1)[1]
for field in ('fixed_hp','fixed_energyBase','fixed_heatBase','fixed_resist1','fixed_resist2','fixed_resist3'):
    assert section.index('_loc19_.'+field)<section.index('_loc6_.applyDifficultyMutliplier(_loc21_);')
stats=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/mobiles/BMMechBattleData.as').read_text()
fn=stats.split('public function applyDifficultyMutliplier(',1)[1].split('public function crash(',1)[0]
for field in ('HPMax','heatMax','energyMax'):
    assert f'this.{field} = Math.round(this.{field} * ' in fn
assert 'this.generalDamageRatio = _loc3_' in fn
print('PASS: 21 solo boss mode rules (15 observed, 6 inferred); first-clear and nonraid scopes; 43 of 45 directly observed maxima exact, two within 1 point.')
