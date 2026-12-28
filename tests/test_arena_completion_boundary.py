"""Mechanically translate the touched AS3 transaction/reducers into JS and
execute native-shaped mocks. No AVM2/Android execution is inferred. Exact
captured rank table / current local economy weights; no new reward formula.
"""
from pathlib import Path
import json,re,subprocess,tempfile,sys,zipfile
def source(name): return Path("scripts/"+name+".as").read_text()
def fn(src,name):
    a=re.search(r'(?:public|private|internal) static function '+name+r'\(',src)
    assert a,name
    start=a.start(); j=src.index('{',a.end()); depth=1;k=j+1;quote=None
    # Match the exact AS method body. Skip string/comment braces in source.
    while depth:
        ch=src[k]
        if quote:
            if ch=='\\':k+=2;continue
            if ch==quote:quote=None
        elif src.startswith('//',k):
            k=src.find('\n',k)
            if k<0:raise ValueError(name)
            continue
        elif src.startswith('/*',k):
            k=src.index('*/',k)+2;continue
        elif ch in '"\'':quote=ch
        elif ch=='{':depth+=1
        elif ch=='}':depth-=1
        k+=1
    return src[start:k]
def js(text):
    text=re.sub(r'//[^\n]*','',text)
    text=re.sub(r'(?:private|public|internal) static function ','function ',text)
    text=re.sub(r'for each\(var (\w+):[\w*]+ in ([^)]*)\)',r'for(var \1 of \2)',text)
    text=re.sub(r'\b(\w+):(?:String|Number|Boolean|Object|Array|int|uint|void|\*)(?=[,)=;{]| in )',r'\1',text)
    text=re.sub(r'\)\s*:(?:Boolean|Number|Object|Array|void|int|uint|String|\*)\s*\{','){',text)
    text=re.sub(r'catch\((\w+):Error\)',r'catch(\1)',text)
    text=re.sub(r'\b([\w.]+) is Number',r'(typeof \1==="number")', text)
    text=re.sub(r'\b([\w.]+) is Array',r'Array.isArray(\1)',text)
    assert 'for each(' not in text and ' is Number' not in text and ' is Array' not in text,text
    return text
def functions(s,names):return '\n'.join(js(fn(s,n)) for n in names)
def module(name,s,names,extra='',export=None):
    return 'const '+name+'=(()=>{\n'+extra+'\n'+functions(s,names)+'\nreturn {'+','.join(export or names)+'};\n})();\n'
arena=source('LocalArena');econ=source('LocalArenaEconomy');season=source('LocalArenaSeason');clan=source('LocalClanRewards');daily=source('LocalDailyQuests');match=source('LocalArenaMatch');league=source('LocalArenaLeague')
finish=fn(match,'finishState')
assert finish.count('new Date().time')==3 # one for ranked, two separate unranked histories
assert 'var completedAt:Number=new Date().time;' in finish
for contract in [
 'LocalArenaEconomy.winGold(state,beforeRank,completedAt)',
 'LocalArenaEconomy.winXP(state,beforeRank,completedAt)',
 'LocalArena.settle(state,id,won?"win":"loss",result!="playerQuit",completedAt,teamCount)',
 'LocalClanRewards.stageWin(dm,id,completedAt)',
 'LocalArenaEconomy.remainingWins(state,completedAt)',
 'LocalArenaEconomy.award(state,beforeRank,premiumPaid,completedAt)',
 'LocalArenaLeague.record(state,botName,won,teamCount)',
 'LocalArenaEconomy.sync(dm,completedAt)',
 'JSON.stringify(root.mechLocalArena)!=expectedArena',
 'LocalClanRewards.restore(dm,priorClan)',
 'p.skills=priorSkills',
 'if(state.pending!=id)throw',
]:assert contract in finish,contract
assert 'LocalArenaEconomy.sync(dm,settledAt)' in fn(match,'finishLocally')
assert 'LocalArenaEconomy.sync(' not in finish.split('root.mechLocalArena=state=snapshot;')[1]
assert finish.index('flush(dm);')<finish.index('phase="settled"')<finish.rindex('LocalArenaTurnClock.clear()')
assert 'if(s.pending && !LocalArenaMatch.active) { delete s.pendingOpening;s.pending=0; }' in arena # no reward on cold abandon
assert 'if(now<Number(q.start))return false;' in season
assert 'if(result=="cancel") return true;' in arena
assert 'format:protectionFormat' in arena
assert 'return Number(s.coinDay)==day(now)?DAILY_LIMIT-s.dailyWins:0;' in econ
assert 'stagedClan' in finish and 'savedClan' in finish
with zipfile.ZipFile('reports/capture.zip') as z:
    g=json.loads(z.read('original_capture_clean.json'))['initial']['general']
ranks=g['rankPerLadderProgressList']
assert len(ranks)==126 and ranks[1]==25 and ranks[125]==1
cfg=json.loads(Path('data/local_arena_economy.json').read_text())
tier=json.loads(Path('data/local_arena_season_rewards.json').read_text())['tiers']
thresholds=re.search(r'private static const RULES:Array=(\[.*?\]);',clan,re.S)[1]
prof_fields=re.search(r'private static const PROFILE_FIELDS:Array=(\[.*?\]);',match,re.S)[1]
code=''
code+=module('LocalDailyQuests',daily,['today','finiteWhole','arenaWins','recordRankedWin'])
code+=module('LocalArena',arena,['fresh','reserve','chooseStarter','openingFor','stageOpening','lastHistoryIDValid','settle','progressAfter','formatOf'])
code+=module('LocalArenaEconomy',econ,['day','guest','init','getState','sync','remainingWins','award','winGold','winXP','goldWithPerk','lossGold','premiumAmount','queueMix'],
    'const DAILY_LIMIT='+str(cfg['daily_win_limit'])+';const HIGH_GOLD='+json.dumps(cfg['high_gold_by_rank'])+';const ORDINARY_GOLD='+json.dumps(cfg['ordinary_gold_by_rank'])+';const HIGH_XP='+json.dumps(cfg['high_xp_by_rank'])+';const COINS='+json.dumps(cfg['coins_by_rank'])+';const MIX_CARDS='+json.dumps(cfg['mix_cards_by_rank'])+';const MIX_RARITY='+json.dumps(cfg['mix_rarity_weights'])+';let status="";function premiumActive(){return nativePremium;}',export=['remainingWins','award','winGold','winXP','lossGold','premiumAmount','sync','queueMix','premiumActive'])
code+=module('LocalArenaSeason',season,['validProgress','validStart','startAt','defaultTopFormat','observe','guest','isRewardID','tier','makeReward','validate','credit'],
    'const WEEK=604800000,REFERENCE_WEEK=1797638400000,SATURDAY=172800000,REWARD_TIERS='+json.dumps(tier)+';')
code+=module('LocalClanRewards',clan,['integral','startAt','clone','validWeek','valid','record','clan','backup','restore','stageWin'],
    'const WEEK=604800000,SATURDAY=172800000,MAX=2147483647,KEY="mechLocalClanRewards",RULES='+thresholds+';')
code+=module('LocalArenaLeague',league,['applyResult','record'],'function keyFor(s,n){return n.slice(5)};function lookup(s,d,k){return s.rivals.rows[k]};function validRow(r){return Boolean(r)};function levelFor(r){return r.level};function ensure(s){}')
code+='\nconst PROFILE_FIELDS='+prof_fields+';\n'+functions(match,['capture','restore','flush','finishState'])
pre=r'''
const assert=require("node:assert/strict"); let assertions=0;
function eq(a,b){assert.deepStrictEqual(a,b);assertions++}
function reject(f){assert.throws(f);assertions++}
const int=x=>Number(x)|0,uint=x=>Number(x)>>>0;
const DAY=86400000,WEEK=604800000,SAT=172800000;
const boundary=1798243200000; // 2026-12-26 00:00 UTC Saturday (check below)
function trace(...args){}
let dm,state,saved,id,phase,settledResult,settledAt,ranked,raidPractice,transitionPractice,teamCount,rankBefore,botName,ghostNick,status,closing,closeTransitionStarted,coinAward,goldAward,xpAward,mixAward,premiumPaid,nativePremium;
let wall=boundary,after=boundary+DAY*8,reads=0,visualFault=false;
class Date {constructor(){this.time=reads++===0?wall:after}}
function data(){return dm;}
function detachExitInput(){if(visualFault)throw Error("input");}
const LocalArenaTurnClock={clear(){if(visualFault)throw Error("clock")}};
const LocalBattleRecovery={stop(){if(visualFault)throw Error("recovery")}};
const LocalArenaReplay={attach(dm,s,id,result){s.history.at(-1).replay={id,result}}};
const LocalLevelRewards={stage(dm,xp,level){dm.guestSharedObject.data.mechLevelRewards={version:1,test:dm.myProfile.XP}},restore(){}};
const LocalCampaignLoot={refillForEarnedXP(){}};
const OfflineCatalog={seasonPick:(r,n)=>12345,relicPick:n=>11691,imported:id=>id===12345||id===11691};
'''
suite=r'''
function mk(opts={}){
  wall=opts.wall??boundary;after=opts.after??wall+DAY*8;reads=0;visualFault=!!opts.visualFault;nativePremium=!!opts.premium;
  let rank=opts.rank??23,progress=opts.progress??ranks.indexOf(rank), oldFormat=opts.format??2;
  let prev=opts.coinDay??Math.floor(wall/DAY), start=opts.start??LocalArenaSeason.startAt(wall);
  state={version:1,progress,wins:4,losses:1,sequence:6,pending:0,streak:1,history:[{id:5,result:"loss",progress,at:Math.floor((wall-10000)/1000)}],topFormat:oldFormat,coins:20,coinDay:prev,dailyWins:opts.dailyWins??4,skills:Array(24).fill(0),questWins:opts.questWins??1,questWinDay:opts.questDay??prev,
    rivals:{version:2,rows:{X:{progress,wins:0,losses:0,streak:0,level:100}}},season:{version:1,start,deadline:start+WEEK,highestProgress:progress,closed:[],rewards:[],played:!!opts.played}};
  id=LocalArena.reserve(state);eq(id,7);eq(LocalArena.stageOpening(state,id,rank,rank,0.75),2);
  const p={freePackages:[],getFreePackagesString(){return this.freePackages.join(",")},ladderProgress:progress,lastLadderProgress:progress,skills:Array(24).fill(0),battleCredits:55,updateWinsTotal(){}};
  for(let key of PROFILE_FIELDS)p[key]=0;
  Object.assign(p,{gold:1000,XP:1000,totalGoldGained:1000,totalXPGained:1000,level:5,lastLevel:5,arenaCoins:20});
  const profile=()=>({gold:p.gold,XP:p.XP,battleCredits:p.battleCredits,arenaCoins:p.arenaCoins,skills:p.skills?.slice(),freePackages:p.getFreePackagesString()});
  const root={mechLocalArena:state,profile:profile()};
  const createdAt=Math.floor((wall-DAY*20)/1000);
  if(opts.clan!==false){
    root.mechLocalClan={version:1,members:[],createdAt};
    if(opts.clanWins!==undefined)root.mechLocalClanRewards={version:1,created:createdAt,start,lastMatch:5,periods:[{start,wins:opts.clanWins,claimed:[]}]};
  }
  let persisted=structuredClone(root), saves=0,flushes=0;
  const share={data:root,flush(){flushes++;if(opts.flushFail&&flushes===1)return "pending";persisted=structuredClone(root);return "flushed"}};
  dm={LOCAL_PLAYER_ID:1,player1PlayerID:1,guestSharedObject:share,myProfile:p,lastBattleCreditAddon:12345,
      playerSkillsManager:{arePlayerSkillsEnabled:true,skillsData:Array(24).fill({levelsTotal:10}),getSkillIDByType:()=>15},
      itemsDB:{12345:{},11691:{}},getLadderRankByProgress:progress=>ranks[progress],getLadderProgressBaseByRank:r=>ranks.indexOf(r),
      getLevelForXp:(xp,level)=>level,battleCreditsManager:{setBattleCredits:f=>p.battleCredits=f},
      saveGuestData(reason){saves++;root.profile=profile();if(opts.saveFail&&saves===1)throw Error("native save");if(opts.mismatch&&saves===1)root.mechLocalArena={...state,pending:999};},
      persisted:()=>structuredClone(persisted),calls:()=>({saves,flushes})};
  phase="battle";ranked=opts.ranked!==false;raidPractice=!!opts.raid;transitionPractice=!!opts.transition;teamCount=oldFormat;botName="BOT: X";ghostNick="fixture";settledResult="";settledAt=NaN;saved=capture(p);coinAward=goldAward=xpAward=mixAward=0;premiumPaid=false;closing=false;closeTransitionStarted=false;
  return {root,p,before:structuredClone(root)};
}
function assertWin(f,expectedRank,expectedCoins,expectedGold,expectedXP,expectedDay,expectedSeason,expectedClan){
  eq(f.root.mechLocalArena.pending,0);eq(f.root.mechLocalArena.wins,5);eq(f.root.mechLocalArena.losses,1);
  eq(f.root.mechLocalArena.coinDay,expectedDay);eq(f.root.mechLocalArena.coins,20+expectedCoins);eq(f.p.gold,1000+expectedGold);eq(f.p.XP,1000+expectedXP);
  eq(f.root.mechLocalArena.history.at(-1).at,Math.floor(wall/1000));eq(f.root.mechLocalArena.history.at(-1).format,teamCount);
  eq(f.root.mechLocalArena.history.at(-1).coins,expectedCoins);eq(f.root.mechLocalArena.history.at(-1).gold,expectedGold);eq(f.root.mechLocalArena.history.at(-1).xp,expectedXP);
  eq(f.root.mechLocalArena.season.start,expectedSeason);
  if(expectedClan!==null){eq(f.root.mechLocalClanRewards.periods.at(-1).wins,expectedClan);eq(f.root.mechLocalClanRewards.lastMatch,7);eq(f.root.mechLocalClanRewards.start,expectedSeason);}
  eq(f.root.mechLocalArena.history.filter(h=>h.id===7).length,1);eq(f.root.mechLocalArena.history.at(-1).replay.id,7);
  eq(dm.persisted(),f.root);eq(reads,1);eq(dm.calls(),{saves:1,flushes:1});
  eq(phase,"settled");eq(settledAt,wall);eq(coinAward,expectedCoins);eq(goldAward,expectedGold);eq(xpAward,expectedXP);
  let snapshot=structuredClone(f.root);eq(finishState("youWon"),true);eq(f.root,snapshot);eq(dm.calls(),{saves:1,flushes:1});
}
eq(LocalArenaSeason.startAt(boundary),boundary);
const prevDay=Math.floor(boundary/DAY)-1;
const prevWeek=boundary-WEEK;
// Before boundary, old daily limit exhausted. Wall jumps after first read;
// old implementation's separately sampled economy clock would disagree.
let f=mk({wall:boundary-1,after:boundary,coinDay:prevDay,dailyWins:5,start:prevWeek,clanWins:49,played:false});
eq(finishState("youWon"),true);
assertWin(f,23,0,1000,100,prevDay,prevWeek,50);
eq(f.root.mechLocalArena.dailyWins,5);eq(f.root.mechLocalArena.questWins,2);eq(f.root.mechLocalArena.questWinDay,prevDay);
eq(f.root.mechLocalArena.mixClaims,undefined);eq(f.p.freePackages,[]);eq(f.root.mechLocalArena.season.closed.length,0);
// At exact midnight, old exhausted quota restarts; only one genuine win counts
// in new day/week, eligible old season receives its existing preselected box.
f=mk({wall:boundary,after:boundary+WEEK*9,coinDay:prevDay,dailyWins:5,start:prevWeek,clanWins:50,played:true});
eq(finishState("youWon"),true);
assertWin(f,23,1,2700,200,prevDay+1,boundary,1);
eq(f.root.mechLocalArena.questWins,1);eq(f.root.mechLocalArena.questWinDay,prevDay+1);
eq(f.root.mechLocalArena.dailyWins,1);eq(f.root.mechLocalArena.mixClaims.length,1);eq(f.root.mechLocalArena.mixClaims[0].match,7);
eq(f.root.mechLocalArena.season.closed.length,1);eq(f.root.mechLocalArena.season.rewards.length,1);eq(f.root.mechLocalArena.season.rewards[0].credited,true);
eq(f.p.freePackages,[500,1000]);eq(f.root.mechLocalClanRewards.periods.length,2);
// Premium amount stays the existing ceil policy; no additional MIX or clan.
f=mk({wall:boundary,coinDay:prevDay,dailyWins:5,start:prevWeek,clanWins:49,premium:true});
eq(finishState("youWon"),true);assertWin(f,23,2,4050,300,prevDay+1,boundary,1);eq(f.p.freePackages,[1000]);eq(f.root.mechLocalClanRewards.periods.length,1);
// Backwards wall clock before an already tracked week/day: retain honest
// lifetime rank history and ordinary payout; no future day/season/clan credit.
f=mk({wall:boundary-1000,coinDay:prevDay+1,dailyWins:1,start:boundary,clanWins:10,questDay:prevDay+1,questWins:1,played:false});
const oldClan=structuredClone(f.root.mechLocalClanRewards),oldSeason=structuredClone(f.root.mechLocalArena.season);
eq(finishState("youWon"),true);assertWin(f,23,0,1000,100,prevDay+1,boundary,null);
eq(f.root.mechLocalClanRewards,oldClan);eq(f.root.mechLocalArena.season,oldSeason);eq(f.root.mechLocalArena.questWins,1);eq(f.root.mechLocalArena.dailyWins,1);eq(f.p.freePackages,[]);
// All protected and ordinary rank effects use the actual played format, not
// the newly rotated top format. Both the guest and the actual rival get it.
for(const format of [1,2,3]){
  f=mk({rank:5,format,wall:boundary,start:prevWeek,coinDay:prevDay+1,dailyWins:0,clanWins:50,played:false});
  const before=f.p.ladderProgress;eq(finishState("playerQuit"),true);eq(f.root.mechLocalArena.losses,2);eq(f.root.mechLocalArena.wins,4);
  eq(f.root.mechLocalArena.progress,format===2?before-1:before);eq(f.root.mechLocalArena.history.at(-1).format,format);
  eq(f.root.mechLocalArena.history.at(-1).gold,0);eq(f.root.mechLocalArena.history.at(-1).xp,0);eq(f.root.mechLocalArena.history.at(-1).coins,0);
  eq(f.root.mechLocalArena.season.played,false);eq(f.root.mechLocalArena.season.rewards,[]);
  eq(f.root.mechLocalClanRewards.periods.at(-1).wins,50);eq(f.p.gold,1000);eq(f.p.XP,1000);eq(f.p.freePackages,[]);eq(reads,1);
  eq(f.root.mechLocalArena.rivals.rows.X.wins,1);
  f=mk({rank:5,format,wall:boundary,start:prevWeek,coinDay:prevDay+1,dailyWins:0,clanWins:50,played:false});
  const rivalBefore=f.root.mechLocalArena.rivals.rows.X.progress;eq(finishState("youWon"),true);
  eq(f.root.mechLocalArena.rivals.rows.X.progress,format===2?rivalBefore-1:rivalBefore);eq(f.root.mechLocalArena.rivals.rows.X.losses,1);
}
for(const opt of ['flushFail','saveFail','mismatch']){
  f=mk({wall:boundary,start:prevWeek,coinDay:prevDay,dailyWins:5,clanWins:50,played:true,[opt]:true});
  reject(()=>finishState("youWon"));eq(f.root,f.before);eq(dm.persisted(),f.before);eq(f.p.gold,1000);eq(f.p.XP,1000);eq(f.p.skills,Array(24).fill(0));
  eq(phase,"battle");eq(f.root.mechLocalArena.pending,7);eq(f.p.freePackages,[]);
  eq(coinAward,0);eq(goldAward,0);eq(xpAward,0);eq(mixAward,0);
  // A retry can commit one genuine win; never credit twice.
  reads=0;eq(finishState("youWon"),true);eq(f.root.mechLocalArena.wins,5);eq(f.root.mechLocalArena.dailyWins,1);eq(f.root.mechLocalClanRewards.periods.at(-1).wins,1);eq(f.root.mechLocalArena.mixClaims.length,1);eq(f.p.freePackages,[500,1000]);
}
f=mk({wall:boundary,start:prevWeek,coinDay:prevDay,dailyWins:5,clanWins:50,played:true,visualFault:true});
eq(finishState("youWon"),true);assertWin(f,23,1,2700,200,prevDay+1,boundary,1);
eq(dm.calls(),{saves:1,flushes:1});eq(phase,"settled");
// Ghost / transition demo reservations cancel without ranked history or clan.
for(const opts of [{ranked:false},{transition:true},{ranked:false,raid:true}]){
 f=mk({wall:boundary,clanWins:49,...opts});eq(finishState("youWon"),true);
 eq(f.root.mechLocalArena.wins,4);eq(f.root.mechLocalArena.history.length,1);eq(f.root.mechLocalArena.pending,0);eq(f.root.mechLocalClanRewards.periods.at(-1).wins,49);eq(f.p.gold,1000);eq(f.p.XP,1000);eq(f.p.freePackages,[]);
}
// Cold pending reservation is canceled without rank/wallet change; a later
// result with the old reservation ID cannot reuse it. New IDs are monotonic.
f=mk();const old=structuredClone(f.root.mechLocalArena);eq(LocalArena.settle(state,id,"cancel"),true);eq(state.history,old.history);eq(state.wins,old.wins);
eq(LocalArena.settle(state,id,"win",true,boundary,2),false);eq(LocalArena.reserve(state),8);
const pending=structuredClone(state);eq(LocalArena.settle(state,8,"win",false,boundary,2),false);eq(state,pending);
const invalid={...state,sequence:4294967295,pending:0};eq(LocalArena.reserve(invalid),0);
const dup={...state,sequence:8,pending:8,history:[{id:8,result:"win"}]};eq(LocalArena.settle(dup,8,"win",true,boundary,2),false);eq(dup.pending,8);
const stale={...state,sequence:6,pending:0,history:[{id:8,result:"win"}]};eq(LocalArena.reserve(stale),0);
eq(LocalArena.settle(state,7,"win",true,boundary,2),false);
// Exact daily quota and both clock directions, no randomized awards.
for(const rank of [1,5,18,19,23,25])for(const offset of [-1,0,1])for(let n=0;n<=5;n++){
 const d=Math.floor(boundary/DAY),s={coins:20,coinDay:d+offset,dailyWins:n,skills:[]};
 const count=offset<0?5:offset>0?0:5-n;
 eq(LocalArenaEconomy.remainingWins(s,boundary),count);
 eq(LocalArenaEconomy.award(s,rank,false,boundary),count?cfg.coins_by_rank[rank]:0);
 eq(LocalArenaEconomy.remainingWins(s,boundary),Math.max(0,count-1));
}
// All displayed-rank pairs, both ties, and immutable reservation / no re-roll.
for(let a=1;a<=25;a++)for(let b=1;b<=25;b++)for(const r of [0,.499999,.5,.999999]){
  const expected=a>b?1:a<b?2:r<.5?1:2;
  eq(LocalArena.chooseStarter(a,b,r),expected);
  const x=LocalArena.fresh(),i=LocalArena.reserve(x);
  eq(LocalArena.stageOpening(x,i,a,b,r),expected);
  eq(LocalArena.stageOpening(x,i,a,b,1-r),expected);
  eq(LocalArena.openingFor(JSON.parse(JSON.stringify(x)),i),expected);
  eq(LocalArena.settle(x,i,"cancel"),true);eq(x.pendingOpening,undefined);
}
for (const v of [[0,25,.5],[1,26,.1],[10,10,-1],[10,10,1],[10,10,NaN]])eq(LocalArena.chooseStarter(...v),0);
for (const format of [1,2,3]){
  f=mk({format,played:true,wall:boundary,start:prevWeek});
  eq(finishState("youWon"),true);
  eq(f.root.mechLocalArena.history.at(-1).startingPlayer,2);
  eq(f.root.mechLocalArena.pendingOpening,undefined);
  const closed=f.root.mechLocalArena.season.closed.at(-1);
  eq(closed.closingProgress,f.before.mechLocalArena.progress);
  eq(closed.played,true);eq(closed.rewardBox,500);
}
for (const v of [null,{id:999,startingPlayer:1,ownRank:23,rivalRank:23},{id:7,startingPlayer:2,ownRank:25,rivalRank:1}]){
  f=mk();state.pendingOpening=v;const snapshot=structuredClone(state);
  reject(()=>finishState("youWon"));eq(state,snapshot);
}
const seasonState=LocalArena.fresh();
for(let i=0;i<15;i++){
  const t=boundary+i*WEEK;
  LocalArenaSeason.observe(seasonState,t);
  LocalArenaSeason.observe(seasonState,t,true);
  LocalArenaSeason.observe(seasonState,t);
}
eq(seasonState.season.closed.length,12);eq(seasonState.season.rewards.length,14);
eq(seasonState.season.closed[0].start,boundary+2*WEEK);
eq(seasonState.progress,1);eq(seasonState.season.closed.at(-1).closingProgress,1);
console.log("PASS",assertions,"actual-source mechanically translated boundary/rollback/duplicate assertions; not Android/AVM2");
'''
# 2026-12-26 00:00 UTC = 1798243200000. Explicitly cross-check with capture anchor.
from datetime import datetime,timezone
assert int(datetime(2026,12,26,tzinfo=timezone.utc).timestamp()*1000)==1798243200000
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'boundary.js';p.write_text(pre+'\nconst ranks='+json.dumps(ranks)+'; const cfg='+json.dumps(cfg)+';\n'+code+'\n'+suite)
 subprocess.run(['node',str(p)],check=True)
# Verify compiled helper classes exist and native route remains through entrypoint.
if len(sys.argv)>1:
 sys.path.insert(0,str(Path('tools').resolve()))
 import local_campaign as g
 classesall=[]
 for tag,_,data in g.read_swf(sys.argv[1])[2]:
  if tag!=82:continue
  abc=data[data.index(b'\0',4)+1:]; names,classes,bodies=g.parse(abc);classesall.extend(classes)
  if 'BMScreenBattle' in classes:
   admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
   n='finishBattleVSComputerLocally';off=bodies[classes['BMScreenBattle'][n][1]][0];r=g.Reader(abc,off);size=r.many(5)[-1];body=abc[r.p:r.p+size]
   assert b'\x46'+g.enc(admin+9)+b'\x02' in body
 assert all(classesall.count(n)==1 for n in ['LocalArena','LocalArenaEconomy','LocalArenaLeague','LocalArenaMatch','LocalArenaSeason','LocalClanRewards'])
print("Compiled native Arena terminal dispatch and exact helper copies present; Android runtime not asserted.")
