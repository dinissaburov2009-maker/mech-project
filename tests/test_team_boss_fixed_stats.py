"""Team boss HUD capacity evidence and guarded native application."""
import collections,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import offline_bosses as boss
table=boss.team_fixed_stat_table()
assert collections.Counter(r[8] for r in table.values())=={'observed_insane':14,'inferred_from_insane':14,'observed_first_clear':2,'inferred_normal_from_insane':12}
assert collections.Counter(k.split(':')[0] for k in table)=={'1':21,'3':21}
for k,r in table.items():
    story,slot,mode,name=k.split(':',3)
    assert story in ('1','3') and mode in ('0','1','2')
    assert all(isinstance(n,int) and n>0 for n in r[2:8])
    assert [math.floor(n*r[1]+.5) for n in r[2:5]]==r[10]
    assert max(abs(a-b) for a,b in zip(r[9],r[10]))<=1
    if mode=='0':
        assert r[9]==r[10] and r[8] in ('observed_first_clear','inferred_normal_from_insane')
        if r[8]=='observed_first_clear':assert story=='1'
    if r[8]=='inferred_from_insane':
        other=table[':'.join((story,slot,'2',name))]
        assert r[2:5]==other[2:5] and r[1]==1.5 and other[1]==2
    if r[8]=='inferred_normal_from_insane':
        other=table[':'.join((story,slot,'2',name))]
        assert [math.floor(n*r[1]+.5) for n in other[2:5]]==r[9]
assert table['1:18:0:MEGA BREAKER'][9:]==[[722,154,117],[722,154,117]]
assert table['1:29:0:META BLASTER'][9:]==[[636,126,119],[636,126,119]]
assert table['3:81:2:HELL GATE'][10]==[2478,856,1160]
source=boss.generate()
assert ('private static const TEAM_FIXED:Object='+json.dumps(table,separators=(',',':'))+';') in source
fn=source.split('private static function fixedTeam(',1)[1].split('// Use real captured roles')[0]
for guard in ('story!=1 && story!=3','player1PlayerID!=dm.LOCAL_PLAYER_ID','guestSharedObject==null','isRaidInProgress()','battleType!="mission"','battleSubType!="boss"','battleMechsPerPlayer!=(story==1?2:3)','computerMechStructures!=null','currentMissionSlot!=location','currentMissionMode!=mode','loc.bossID!=name','computerDifficultyMultiplier!=rule[1]','mode==0 && dm.singlePlayerM.didCompleteSlot'):
    assert guard in fn,guard
for i,field in enumerate(('fixed_hp','fixed_energyBase','fixed_heatBase','fixed_resist1','fixed_resist2','fixed_resist3'),2):
    assert f'result.{field}=rule[{i}];' in fn
for field in ('fixed_energyAddon','fixed_heatAddon','fixed_bullets','fixed_rockets','generalDamageRatio','stompDamageRatio'):
    assert field not in fn
# The existing native boss-group template copies gear from slot one; the
# guide pair comparison is mandatory in team_fixed_stat_table().
team=Path('scripts/LocalCampaignTeam.as').read_text()
assert 'for(var slot:int=2;slot<=dm.battleMechsPerPlayer;slot++)copyExtra(dm,id,slot)' in team
print('PASS: 42 scoped team boss mode rules, 16 observed, 14 Hard and 12 Normal inferred; 46/48 direct observed maxima exact; two within 1 HP/heat.')
