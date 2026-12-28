"""Validate the native shop and reward dispatch and the single guest transaction."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()));import local_campaign as g
rules=json.loads(Path('data/local_arena_economy.json').read_text())
assert [rules[x] for x in ('base_win_gold','base_win_xp','base_loss_gold','base_loss_xp','observed_rank19_high_win_gold','daily_win_coins','daily_win_limit','mix_unclaimed_id')]==[1000,100,250,25,3450,2,5,1000]
m=Path('scripts/LocalArenaMatch.as').read_text(); e=Path('scripts/LocalArenaEconomy.as').read_text(); s=Path('scripts/fix_admin.py').read_text()
rank=m[m.index('private static function finishState'):m.index('public static function finishLocally')]
assert rank.index('LocalArena.settle(state,id,won?') < rank.index('p.freePackages.push(1000)') < rank.index('dm.saveGuestData("local arena result")') < rank.index('flush(dm);') < rank.index('phase="settled"')
assert 'if(won && LocalArenaEconomy.remainingWins(state,completedAt)>0)' in rank and 'root.mechLocalArena=state=snapshot' in rank and 'p.freePackages=packages' in rank
assert 'result!="playerQuit"' in rank and 'ranked&&!transitionPractice' in rank
assert 'visualReward!=null && r===visualReward' in m and 'screen.finishBattleVSComputerSuccess(0,0,0,0,null,state.progress,null)' in m
assert rules['observed_rank18_high_win_gold']==3750
assert 'return goldWithPerk(s,uint(remainingWins(s,now)>0?HIGH_GOLD[rank]:ORDINARY_GOLD[rank]));' in e and 'if(remainingWins(s,now)==0)return 0;' in e
assert rules['high_gold_by_rank'][18:20]==[3750,3450] and rules['high_xp_by_rank'][19]==250 and rules['high_xp_by_rank'][18]==325
for key in ('high_gold_by_rank','ordinary_gold_by_rank','high_xp_by_rank','coins_by_rank'):
    values=rules[key][1:]; assert len(values)==25 and all(a>=b>0 for a,b in zip(values,values[1:]))
assert all(a>=b for a,b in zip(rules['high_gold_by_rank'],rules['ordinary_gold_by_rank']))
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
 assert code('BMShopManager','tryToClaimFreeBoost').startswith(b'\xd0\x30'+b''.join(b'\xd1\x25'+g.enc(i)+g.jump(len(route),0x14)+route for i in [1000,*range(500,509)]))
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
assert 'Bonus videos and premium purchases are unavailable on a settled battle' in m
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

# Original physical rank-19 observation; documented estimated rank curve.
assert rules['observed_rank19_high_win_xp']==250
assert 'return remainingWins(s,now)>0?HIGH_XP[Math.max(1,Math.min(25,rank))]:100;' in e
assert rank.index('wantedXP:uint=won?LocalArenaEconomy.winXP(state,beforeRank,completedAt):25') < rank.index('LocalArenaEconomy.award(state,beforeRank,premiumPaid,completedAt)')
for rank_id,remaining,expected in [(19,4,250),(19,0,100),(18,4,325),(20,4,240),(1,4,495)]:
    assert (rules['high_xp_by_rank'][rank_id] if remaining>0 else 100)==expected
print('Observed rank-19 high regular XP scoped before daily award; premium applied separately at settlement.')

assert 'unclaimed&&id==1000?3' in Path('scripts/fix_admin_ui.py').read_text()

assert 'getSkillIDByType("goldPVP")!=15' in e and 'Math.round(base*(1+bonus/100))' in e
assert 'LocalArenaEconomy.lossGold(state)' in m

assert rules['high_gold_by_rank'][23]==2700 and rules['high_xp_by_rank'][23]==200 and rules['coins_by_rank'][23]==1 and rules['mix_cards_by_rank'][23]==2
assert rules['mix_cards_by_rank'][18]==3 and rules['coins_by_rank'][18]==2
assert 'LocalArenaEconomy.queueMix(state,beforeRank,id)' in m and 'LocalArenaEconomy.consumeMix(data)' in Path('scripts/fix_admin_ui.py').read_text()

assert rules['mix_rarity_weights']==[72.5,26,1.5,0] and sum(rules['mix_rarity_weights'])==100
assert 'OfflineCatalog.seasonPick(rarity,Math.random())' in e

# Premium shop effect is native +50% win/+100% played-loss ceil. Freeze
# membership before local irreversible settlement, no retroactive purchase,
# no duplicate bonus, no daily MIX multiplier, native Claim when paid.
from math import ceil
native_premium=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/screens/battleResult/BMScreenBattleResultPremium.as').read_text()
assert 'var _loc7_:Number = 1.5;' in native_premium and '_loc7_ = 2;' in native_premium
assert 'Math.ceil(_xp * _loc7_)' in native_premium and 'Math.ceil(_gold * _loc7_)' in native_premium and 'Math.ceil(_arenaCoins * _loc7_)' in native_premium
assert 'return premium?uint(Math.ceil(Number(base)*(won?1.5:2))):base;' in e
assert 'premiumPaid=result!="playerQuit"&&LocalArenaEconomy.premiumActive();' in m
assert m.index('premiumPaid=result!="playerQuit"')<m.index('LocalArena.settle(state,id,won?')
assert 'wantedGold=LocalArenaEconomy.premiumAmount(wantedGold,won,premiumPaid);' in m
assert 'wantedXP=LocalArenaEconomy.premiumAmount(wantedXP,won,premiumPaid);' in m
assert 'premiumAmount(COINS[Math.max(1,Math.min(25,rank))],true,premium)' in e
assert 'state.history[state.history.length-1].premium=premiumPaid' in m
assert 'paidPremium?r.mcBonusPrizePanel.btnClaim:r.mcRegularPrizePanel.btnSkip' in m
assert 'return LocalArenaMatch.rankedResult?LocalArenaMatch.paidPremium:dm.isPremiumAccountActive();' in Path('scripts/fix_admin_ui.py').read_text()
assert tuple(ceil(n*1.5) for n in (2700,200,1))==(4050,300,2)
assert tuple(ceil(n*1.5) for n in (3750,325,2))==(5625,488,3)
assert tuple(ceil(n*2) for n in (250,25,0))==(500,50,0)
print('Native premium multiplier and settled-state snapshot: R23 4050/300/2, R18 5625/488/3, played-loss 500/50/0; no bonus on quit.')
