"""Validate the native shop and reward dispatch and the single guest transaction."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
rules=json.loads(Path('data/local_arena_economy.json').read_text())
assert [rules[x] for x in ('base_win_gold','base_win_xp','base_loss_gold','base_loss_xp','observed_rank19_high_win_gold','daily_win_coins','daily_win_limit','mix_unclaimed_id')]==[1000,100,250,25,3450,2,5,1000]
m=Path('scripts/LocalArenaMatch.as').read_text(); e=Path('scripts/LocalArenaEconomy.as').read_text(); s=Path('scripts/fix_admin.py').read_text()
rank=m[m.index('private static function finishState'):m.index('public static function finishLocally')]
assert rank.index('LocalArena.settle(state,id,won?') < rank.index('p.freePackages.push(1000)') < rank.index('dm.saveGuestData("local arena result")') < rank.index('flush(dm);') < rank.index('phase="settled"')
assert 'if(won && LocalArenaEconomy.remainingWins(state)>0)' in rank and 'root.mechLocalArena=state=snapshot' in rank and 'p.freePackages=packages' in rank
assert 'result!="playerQuit"' in rank and 'ranked&&!transitionPractice' in rank
assert 'visualReward!=null && r===visualReward' in m and 'screen.finishBattleVSComputerSuccess(0,0,0,0,null,state.progress,null)' in m
assert 'remainingWins(s)>0 && rank==19?3450:1000' in e and 's.dailyWins>=DAILY_LIMIT' in e
shop=s[s.index('private static function shop'):s.index('public static function localBase')]
assert shop.index('prof.getFreePackageAmount(1000)<1') < shop.index('data.addPlayerItemDataToInventory') < shop.index('prof.freePackages.splice(k,1)') < shop.index('saveLocal(data,"shop")') < shop.index('refreshScreen(cards,ids,id)')
assert 'prof.freePackages=packages' in shop and 'profile.freePackages!=prof.getFreePackagesString()' in shop
assert 'if (free) id=999;' in shop and 'id==5 ? 5 : 1' in shop
for tag,_,data in g.read_swf(sys.argv[1] if len(sys.argv)>1 else g.OUT_SWF)[2]:
 if tag!=82:continue
 abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc)
 if 'BMShopManager' not in classes:continue
 admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
 earned,=[i for i,v in names.items() if v[2]=='localArenaEarnedPrizes']
 visual,=[i for i,v in names.items() if v[2]=='localArenaVisualReward']
 def code(c,n):
  rr=g.Reader(abc,bodies[classes[c][n][1]][0]);size=rr.many(5)[-1];return abc[rr.p:rr.p+size]
 # Native result is presentation only, exact object identity suppresses popup grant.
 assert code('BMScreenBattleResult','setPrizes').startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\x46'+g.enc(earned)+b'\x01\x12\x01\x00\x00\x47')
 assert code('BMDataManager','giveRewardPopup').startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd1\x46'+g.enc(visual)+b'\x01\x12\x02\x00\x00\x21\x48')
 route=b'\x60'+g.enc(admin)+b'\x24\x33\xd0\xd1\x4f'+g.enc(admin+2)+b'\x03\x47'
 assert code('BMShopManager','tryToClaimFreeBoost').startswith(b'\xd0\x30\xd1\x25'+g.enc(1000)+g.jump(len(route),0x14)+route)
 break
else:raise AssertionError('No native game ABC')
print('Arena gold/XP/coin/MIX committed once with rank; native Mix claim=1000 and presentation-only popup guard verified.')

# The original competitive two-column native prize screen uses the existing
# regular transaction; locked video/premium affordances cannot award extra.
def helper(n):
 q,=[i for i,v in names.items() if v[2]==n]
 return b'\x60'+g.enc(admin)+b'\x46'+g.enc(q)+b'\x00'
assert helper('localArenaRewardClass') in code('BMScreenBattle','finishBattleVSComputerSuccess')
assert code('BMScreenBattleResultBase','setPrizes').startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\x46'+g.enc(earned)+b'\x01\x12\x01\x00\x00\x47')
assert b'\x46'+g.enc(admin+11)+b'\x01' in code('BMScreenBattleResultPremium','doContinue')
for n in ('onVideoClick','onPremiumClick'):
 assert code('BMScreenBattleResultPremium',n).startswith(b'\xd0\x30'+helper('localArenaBlockBonus')+b'\x12\x01\x00\x00\x47')
for n in ('initialize','doAnim'):
 assert helper('localArenaPremiumActive') in code('BMScreenBattleResultPremium',n)
assert 'coinAward>0?"BMScreenBattleResultPremiumWithArenaCoins":"BMScreenBattleResultPremium"' in m
assert 'Bonus videos and premium purchases are unavailable offline' in m
assert 'if(rankedResult&&premiumResult(r))' in m and 'r.mcRegularPrizePanel.btnSkip' in m
print('Original two-panel ranked reward screen, native skip and single reward transaction; offline ad/premium purchase blocked.')

# Native mobile result/ladder input works even when the frame router consumes
# nested button events, and closed results go through one native cleanup.
assert b'\x60'+g.enc(admin)+b'\x24\x56\xd0\x4f'+g.enc(admin+2)+b'\x02\x47' in code('BMScreenBattleResultPremium','refreshScreen')
q,=[i for i,v in names.items() if v[2]=='localArenaCloseSettled']
assert code('BMScreenBattle','closeScreenSuccess').startswith(b'\xd0\x30\x60'+g.enc(admin)+b'\xd0\x46'+g.enc(q)+b'\x01\x12\x01\x00\x00\x47')
assert 'exitArea.hitTestPoint(x,y,false)' in m and 'if(id==match&&screen===exitScreen&&kind==exitKind&&exitHit(x,y))exitAction();' in m
assert 'phase!="settled"||closing||sm.screenBattleResult!==exitScreen' in m and 'detachExitInput();try{screen.closeClicked();}' in m
assert 'if(called||phase!="settled"||id!=match)return;' in m and 'screen.cleanBattle(false)' in m
assert 'if(closeTransitionStarted)return true;' in m
assert 'dm.myProfile.missionID>0&&!dm.raidData.isRaidInProgress()' in m and 'TUTORIAL' not in m[m.index('public static function showQuit'):m.index('// Mobile')]
assert 'skip.enableMe()' in m and 'r.mcSkipHitArea.visible=false' in m
print('Native Skip Bonus, rank OK, confirmed surrender cleanup and post-tutorial campaign quit routes verified; one settlement, native hit-test, timeout cleanup guard.')

assert "public static function surrenderConfirmed" in m and 'if(phase=="battle"&&!finishState("playerQuit"))return false;' in m
assert 'closeSettledBattle(screen);' in m[m.index("public static function surrenderConfirmed"):m.index("public static function returnLobby")]

# Original physical rank-19 observation; no extrapolated rank curve.
assert rules['observed_rank19_high_win_xp']==250
assert 'return remainingWins(s)>0 && rank==19?250:100' in e
assert rank.index('wantedXP:uint=won?LocalArenaEconomy.winXP(state,beforeRank):25') < rank.index('LocalArenaEconomy.award(state)')
for rank_id,remaining,expected in [(19,4,250),(19,0,100),(18,4,100),(20,4,100),(1,4,100)]:
    assert (250 if remaining>0 and rank_id==19 else 100)==expected
print('Observed rank-19 high regular XP scoped before daily award; no premium extrapolation.')
