"""Exact v110 six lifetime Arena achievements, source + translated contracts.
The JS run mechanically translates the candidate AS3 helper, preserving the
control flow, against synthetic native-shaped objects. It is not AVM2 or an
Android test. Optional compiled SWF inspection is independent of the model.
"""
import json, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
BASE_IDS=(1,3,1043,1044,1045,1049,1050,1051,1130,1131,1132,1023,1024)+tuple(range(1001,1022))+tuple(range(5001,5043))
ROWS={4001:(1,None,4002,5,None),4002:(3,4001,4003,7,None),4003:(5,4002,None,10,None),1040:(50,None,1041,5,None),1041:(100,1040,1042,10,None),1042:(1000,1041,None,0,11711)}
with zipfile.ZipFile('reports/capture.zip') as f:
    original=json.loads(f.read('original_capture_clean.json'))['initial']['questsData']
assert len(original)==175 and set(ROWS).isdisjoint(BASE_IDS)
for i,t in ROWS.items():
    quest=original[str(i)]; threshold,previous,following,tokens,item=t
    assert (quest['isActive'],quest['type'],quest['subType'],quest['minLevel'],quest['maxLevel'],quest['requiredProgress'],quest['previousQuestID'],quest['nextQuestID'])==(1,2,'ladderWins',-1,-1,threshold,previous,following)
    assert quest['reward']['tokens']==tokens and quest['reward']['items']==([{'itemID':item}] if item else [])
    assert not any(v for k,v in quest['reward'].items() if k not in ('tokens','items'))
# Exact original, self-looped unrelated row remains omitted.
assert original['1102']['previousQuestID']==1102 and 1102 not in ROWS
src=Path('scripts/LocalArenaAchievements.as').read_text()
admin=Path('scripts/fix_admin.py').read_text()
assert 'var lifetimeArenaWins:Number=LocalArenaAchievements.rankedWins(data)' in admin
assert 'ladderWins:LocalDailyQuests.arenaWins(guestRoot.mechLocalArena,day)' in admin
assert 'rule.type==2&&rule.subType=="ladderWins" ? lifetimeArenaWins' in admin
assert 'LocalArenaAchievements.syncPaid(d.paid,confirmed)' in admin
assert admin.index('var arenaReceipt:Object=LocalArenaAchievements.claim(data,claim,reward)')<admin.index('if(arenaReceipt.itemID)')<admin.index('LocalArenaAchievements.reveal(arenaReceipt)')
itembranch=admin.split('if(arenaReceipt.itemID){',1)[1].split('}else {',1)[0]
assert 'player.rewarded=true;' in itembranch and 'q.onQuestDataUpdated();LocalArenaAchievements.reveal(arenaReceipt);' in itembranch
assert not re.search(r'q\.onClaimReward\s*\(',itembranch)
assert 'prepaidQuest={type:"tokens",amount:arenaReceipt.tokens}' in admin
assert 'presentPrepaidQuest(q,claim,reward);' in admin.split('prepaidQuest={type:"tokens",amount:arenaReceipt.tokens}',1)[1].split('questDisk.flush()',1)[0]
assert 'LocalArenaAchievements.as' in Path('scripts/fix_admin_ui.py').read_text()
# Trace genuine, persistent ranked source; no new settlement or admin hook.
arena=Path('scripts/LocalArena.as').read_text()
settle=Path('scripts/LocalArenaMatch.as').read_text().split('private static function finishState',1)[1].split('status=(ranked?',1)[0]
assert 'if(result=="cancel") return true;' in arena and 'if(result=="win") { if(eligible)LocalDailyQuests.recordRankedWin(s,completedAt);s.wins++' in arena
assert 'if(ranked&&!transitionPractice)' in settle
assert 'if(!LocalArena.settle(state,id,won?"win":"loss",result!="playerQuit",completedAt,teamCount))throw Error("Arena result ownership changed");' in settle
assert settle.count('LocalArena.settle(state,id,"cancel")')==2
assert settle.index('var snapshot:Object=JSON.parse(JSON.stringify(state))')<settle.index('LocalArena.settle(state,id,won?')<settle.index('dm.saveGuestData("local arena result")')<settle.index('flush(dm);')<settle.index('root.mechLocalArena=state=snapshot;')
for p in Path('scripts').glob('*Admin*'):
    if p.suffix=='.as': assert not re.search(r'(?:mechLocalArena\s*=|\.wins\s*\+?=|\.wins\+\+)',p.read_text()),p
assert 'LocalArenaAchievements' not in arena+settle
# Exact source catalog row/min power/material contribution and remap.
sys.path.insert(0,str(Path('scripts').resolve()))
from offline_catalog import catalog
records,mapping,_=catalog()
item=next(r for r in records if r['itemID']==11711)
assert mapping[11711]==11711 and (item['type'],item['specialStatus'],item['displayLevel'],item['minPowerToHave'],item['materialPowerContribution'])==('kit',2,1,0,13000)
# Mechanical AS3-to-JS translation of this narrowly scoped helper only.
# Types/casts/for-each and class qualifiers are changed; no rewritten logic.
js=src[src.index('public class LocalArenaAchievements {')+len('public class LocalArenaAchievements {'):].rstrip()
assert js.endswith('}\n}');js=js[:-3]
# Ignore comments during translation; preserve string contents below.
js=re.sub(r'//[^\n]*','',js)
js=re.sub(r'(?:private|public) static const ', 'const ',js)
js=re.sub(r'(?:private|public) static var ', 'let ',js)
js=re.sub(r'(?:private|public) static function ', 'function ',js)
# For-each blocks must be converted before removing typed declarations.
js=re.sub(r'for each\(var (\w+):\w+ in ([\w.]+)\)',r'for(var \1 of \2)',js)
# Only recognized AS type annotations in declarations/signatures.
js=re.sub(r'\b(\w+):(?:String|Number|Boolean|Object|Array|int|uint|void|\*)(?=[,)=;{])',r'\1',js)
js=re.sub(r'\)\s*:(?:Boolean|Number|Object|void)\s*\{','){',js)
js=re.sub(r'catch\((\w+):Error\)',r'catch(\1)',js)
for a,b in {
    'n is Number':'typeof n==="number"',
    's.history is Array':'Array.isArray(s.history)',
    'mark is Array':'Array.isArray(mark)',
    'prior is Array':'Array.isArray(prior)',
    'player.items is Array':'Array.isArray(player.items)',
    'p.newItemsPurchased is Array':'Array.isArray(p.newItemsPurchased)',
    'root.items is Array':'Array.isArray(root.items)',
}.items():
    assert a in js,a
    js=js.replace(a,b)
assert ' is ' not in js and 'for each' not in js
suite=r'''
const assert=require('node:assert/strict');let cases=0;
function eq(a,b){assert.deepStrictEqual(a,b);cases++}
function reject(f){assert.throws(f);cases++}
const int=n=>n|0;
const LocalArenaMatch={active:false};
const OfflineCatalog={imported:n=>n===11711};
const LocalPendingBoxes={fits:(d,cards)=>d.fit};
const screen={open:false, calls:[], isScreenOpened:()=>screen.open, addScreen:s=>screen.calls.push(s),screenItemCards:{refreshScreen:(...args)=>screen.calls.push(args)}};
function getDefinitionByName(s){return {getInstance:()=>screen}}
function dMock(wins=0,losses=0,mark=undefined,options={}){
 const p={tokens:10,tokens_bonus:10,gold:1000,XP:500,newItemsPurchased:[]};
 const player={items:[{itemID:2000,playerItemID:1,power:4,equipped:1}],playerItemIDCounter:2,existingItemsIDs:{2000:true},updateExistingPlayerItemIDs(){this.existingItemsIDs=Object.fromEntries(this.items.map(x=>[x.itemID,true]));}};
 const root={mechLocalArena:{version:1,wins,losses,sequence:wins+losses,history:[]},profile:{tokens:p.tokens,gold:p.gold,XP:p.XP},items:structuredClone(player.items)};
 if(mark!==undefined)root.mechQuestClaims=structuredClone(mark);
 let flushes=0,saves=0,committed=structuredClone(root);
 const share={data:root,flush(){flushes++;if(options.flushFail&&flushes===1)return 'pending';committed=structuredClone(root);return 'flushed'}};
 const d={LOCAL_PLAYER_ID:1,player1PlayerID:1,myProfile:p,myPlayerData:player,guestSharedObject:share,fit:options.fit!==false,
  itemsDB:{11711:{type:'kit',specialStatus:2,minPowerToHave:0}},
  getPlayerItemData(id,id2){return player.items.find(x=>x.playerItemID===id2)||null},
  addPlayerItemDataToInventory(pid,id){const ID=player.playerItemIDCounter++;player.items.push({itemID:id,playerItemID:ID,power:0,equipped:0});p.newItemsPurchased.push(ID);player.updateExistingPlayerItemIDs();if(options.addFail)throw Error('injected grant failure');return ID},
  saveGuestData(reason){saves++;root.profile={tokens:p.tokens,gold:p.gold,XP:p.XP};root.items=structuredClone(player.items);if(options.corrupt&&saves===1&&root.items.length>1)root.items.at(-1).itemID=12;if(options.saveFail&&saves===1)throw Error('injected save failure');},
  committed:()=>structuredClone(committed),calls:()=>({flushes,saves})};
 return d;
}
const ids=[4001,4002,4003,1040,1041,1042],req=[1,3,5,50,100,1000],prev=[0,4001,4002,0,1040,1041],toks=[5,7,10,5,10,0];
function reward(i){return {tokens:toks[i],gold:0,xp:0,arenaCoins:0,clanCoins:0,clanBossTickets:0,nukes:0,vanityCoins:0,battleCredits:0,items:i===5?[{itemID:11711}]:[],boxes:[],hasBoxFragments:false,levelUpData:null}}
const marks=i=>prev[i]?{[prev[i]]:-1}:{};
for(let i=0;i<ids.length;i++){
 let d=dMock(req[i]-1,0,marks(i));reject(()=>claim(d,ids[i],reward(i)));eq(d.calls(),{flushes:0,saves:0});
 if(prev[i]){d=dMock(req[i],0,{});reject(()=>claim(d,ids[i],reward(i)));eq(d.calls(),{flushes:0,saves:0});}
 d=dMock(req[i],0,marks(i));let r=claim(d,ids[i],reward(i));eq(d.myProfile.tokens,10+toks[i]);eq(d.guestSharedObject.data.mechQuestClaims[ids[i]],-1);eq(d.committed().mechQuestClaims[ids[i]],-1);
 eq(d.myPlayerData.items.length,i===5?2:1);eq(d.myProfile.gold,1000);eq(d.myProfile.XP,500);
 if(i===5){eq(r.itemID,11711);eq(r.playerItemID,2);eq(d.myPlayerData.items.at(-1),{itemID:11711,playerItemID:2,power:0,equipped:0});reveal(r);eq(screen.calls.slice(-2),['screenItemCards',[[11711],[2],1001]]);}
 reject(()=>claim(d,ids[i],reward(i)));eq(d.calls(),{flushes:1,saves:1});
 // Cold guest reload: same authoritative marker, no second grant.
 const cold=dMock(req[i],0,d.committed().mechQuestClaims);let mirror={...Object.fromEntries(ids.map(k=>[k,true])),1001:true};syncPaid(mirror,cold.guestSharedObject.data.mechQuestClaims);eq(mirror[ids[i]],true);eq(mirror[1001],true);reject(()=>claim(cold,ids[i],reward(i)));
 // Wrong prize/type/multiple prizes fail closed, no mutation.
 d=dMock(req[i],0,marks(i));let bad=reward(i);bad.gold=99;reject(()=>claim(d,ids[i],bad));eq(d.calls(),{flushes:0,saves:0});
 // Save rejection rolls back actual helper state and marker, then retryable.
 for(const fault of ['flushFail','saveFail',...(i===5?['addFail','corrupt']:[])]){
  d=dMock(req[i],0,marks(i),{[fault]:true});let b=structuredClone(d.guestSharedObject.data);let ip=structuredClone(d.myPlayerData.items);reject(()=>claim(d,ids[i],reward(i)));eq(d.guestSharedObject.data,b);eq(d.committed(),b);eq(d.myPlayerData.items,ip);eq(d.myPlayerData.playerItemIDCounter,2);eq(d.myProfile.newItemsPurchased,[]);eq(d.myProfile.tokens,10);eq(d.myProfile.tokens_bonus,10);eq(d.myPlayerData.existingItemsIDs,{2000:true});
 }
}
// Chain can be claimed all at once once genuine historical threshold reached;
// predecessor controls unlock, no grant based on admin inventory or rank.
let d=dMock(1000,5,{1001:-1});let paid={};for(const i of [0,1,2,3,4,5])claim(d,ids[i],reward(i));syncPaid(paid,d.guestSharedObject.data.mechQuestClaims);eq(paid,Object.fromEntries(ids.map(id=>[id,true])));eq(d.myProfile.tokens,47);eq(d.guestSharedObject.data.mechQuestClaims[1001],-1);eq(d.myPlayerData.items.length,2);
let stale={1042:true,4001:true,3:true};syncPaid(stale,{});eq(stale,{3:true});
d=dMock(1000,0,{1041:-1},{fit:false});reject(()=>claim(d,1042,reward(5)));eq(d.calls(),{flushes:0,saves:0});eq(d.myPlayerData.items.length,1);
// Capacity path: ignored kits can legally fit a full inventory; adapter
// uses the real LocalPendingBoxes.fits rather than hardcoding item count.
d=dMock(1000,0,{1041:-1},{fit:true});eq(claim(d,1042,reward(5)).itemID,11711);
// Reject invalid/forged or non-local source state, active battle/modal.
for(let invalid of [null,{}, {version:2}, {version:1,wins:1000,losses:0,sequence:999,history:[]}, {version:1,wins:'1000',losses:0,sequence:1000,history:[]}, {version:1,wins:1000,losses:0,sequence:1000,history:[{id:1,result:'cancel'}]}, {version:1,wins:1000,losses:0,sequence:1000,history:[{id:2,result:'win'},{id:1,result:'win'}]}, {version:1,wins:1000,losses:0,sequence:1000,history:[{id:1,result:'loss'}]}]){
 d=dMock(1000,0,{1041:-1});d.guestSharedObject.data.mechLocalArena=invalid;eq(rankedWins(d),0);reject(()=>claim(d,1042,reward(5)));}
d=dMock(0);d.myPlayerData.items.push({itemID:11711,playerItemID:123});d.guestSharedObject.data.mechLocalArena.progress=125;d.guestSharedObject.data.mechLocalArena.ghostHistory=[{result:'win'}];d.guestSharedObject.data.mechLocalArena.raidPracticeHistory=[{result:'win'}];eq(rankedWins(d),0);reject(()=>claim(d,4001,reward(0)));
d=dMock(1000,0,{1041:-1});d.player1PlayerID=2;eq(rankedWins(d),0);reject(()=>claim(d,1042,reward(5)));
d=dMock(1000,0,{1041:-1});LocalArenaMatch.active=true;reject(()=>claim(d,1042,reward(5)));LocalArenaMatch.active=false;screen.open=true;reject(()=>claim(d,1042,reward(5)));screen.open=false;
d=dMock(1);d.myProfile.tokens=2147483647;reject(()=>claim(d,4001,reward(0)));eq(d.myProfile.tokens,2147483647);
console.log(`PASS ${cases} mechanically translated AS3 state/contract assertions (not AVM2/Android)`);
'''
with tempfile.TemporaryDirectory() as work:
    path=Path(work)/'native.js';path.write_text(js+'\n'+suite)
    subprocess.run(['node',str(path)],check=True)
if len(sys.argv)>1:
    sys.path.insert(0,str(Path('tools').resolve()))
    import local_campaign as game
    found=[]
    for tag,_,data in game.read_swf(sys.argv[1])[2]:
        if tag!=82:continue
        abc=data[data.index(b'\0',4)+1:]
        _,classes,_=game.parse(abc)
        for name in ('LocalArenaAchievements',):
            if name in classes: found.append(name)
    assert found==['LocalArenaAchievements']
    print('PASS compiled native SWF contains exactly one LocalArenaAchievements class')
