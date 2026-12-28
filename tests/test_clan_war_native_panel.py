from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
src=(root/'scripts/LocalClanWarNativePanel.as').read_text(encoding='utf-8')
native=root/'extracted/bmmClientCC/scripts/net/battleMechsMulti/screens/clan'
checks=0
def check(v):
    global checks
    assert v
    checks+=1
# Exact stock linkage classes and declared stock fields, no online initialize.
spec={
 'BMScreenClanWarJoin':['txtTitle','txtTimeLeft','txtRules','btnJoin','btnLastWar','mcTimer','mcMechsHolder1','mcMechsHolder2','mcMechsHolder3'],
 'BMScreenClanWarBattle':['txtRound','txtScore1','txtScore2','mcClanOverview1','mcClanOverview2','mcScoreBar1','mcScoreBar2','btnInspectDefence','btnInspectOffence','btnBattle','mcReward'],
 'BMScreenClanWarInspectPlayer':['txtName','txtInfo','txtScore','txtMyBestAttack','mcMechThumb0','mcMechThumb1','mcMechThumb2','mcScoreBar','btnBattle','btnClose','btnMechBuilds'],
 'BMScreenClanWarLastWar':['txtTitle','txtRound1','txtRound2','txtFinalScore','txtResult','mcClanOverview1','mcClanOverview2','mcResultLight']+
 ['txtScore%d_%d'%(a,b) for a in [1,2] for b in [1,2,3]]+
 ['mcScoreBar%d_%d'%(a,b) for a in [1,2] for b in [1,2,3]]
}
for symbol,fields in spec.items():
    text=(native/(symbol+'.as')).read_text(encoding='utf-8')
    linkage=symbol if symbol!='BMScreenClanWarInspectPlayer' else 'BMScreenClanWarInspectPlayerOffence'
    check(f'newView("{linkage}")' in src)
    for field in fields:check(re.search(r'public var '+field+r':',text))
check('public static const ENABLED:Boolean=false;' in src)
check('public static const ENABLED:Boolean=false;' in (root/'scripts/LocalClanWarNativeController.as').read_text())
check('remoteM.' not in src and 'socketM.' not in src and '.initialize()' not in src)
check('LocalClanWarDurableStore.initialize' in src)
check('LocalClanWarDurableStore.commit' in src)
check('LocalClanWarLocalRoster.build' in src)
check('LocalClanWarNativeController.ENABLED&&launch!=null' in src)
check('usedTarget(w,rival.id)' in src and 'attacksUsed(w)<w.settings.attacks' in src)
check('createMechIcon(0,slot,structure,colors' in src and 'new C("itemID")' in src)
check('getBounds(pane.stage).contains(e.stageX,e.stageY)' in src)
check('launch(clan,selected.id)' in src and 'abandon(current.pending)' in src)
check('LOCAL' in src and 'NO AUTOMATIC PRIZES' in src)
# All native score fields use evidence-aware labels/fill; target abandonment
# or quit stays visually distinct from a genuinely observed zero.
check('LocalClanWarModel.displayScore(s,0,r)' in src and 'LocalClanWarModel.displayScore(s,1,r)' in src)
check('LocalClanWarModel.displayScore(r,side-1,row)' in src)
check('setFill(own.fill,false)' in src and 'setFill(enemy.fill,false)' in src and 'bar.setFill(display.fill,false)' in src)
check('observed?percent(best/cap):"—"' in src and 'ATTACK USED • NO RESULT' in src)
check('— = not played' in src and '— = NOT PLAYED' in src)
check('LocalClanWarModel.selectionValid(w,clan,selected)' in src)
check('current.week!==prior.week||round(current)!==round(prior)' in src)
check('signature:rival.team.signature' in src and 'round:round(w)' in src)
print(f'PASS {checks} stock Clan War UI source checks: native linkage/fields, explicit local labels, untouched online path, disabled controller gate; no actual visual runtime.')
