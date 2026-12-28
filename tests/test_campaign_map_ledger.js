// Test translated production planning and scope on observed and synthetic maps.
// Native Android is a separate gate; no actual payout changes.
const fs=require('fs'),assert=require('assert'),vm=require('vm');
let s=fs.readFileSync('scripts/LocalCampaignMapLedger.as','utf8');
s=s.replace(/package\s*\{\s*import flash.utils.getDefinitionByName;\s*public class LocalCampaignMapLedger\s*\{/,'').replace(/\}\s*\}\s*$/,'');
s=s.replace(/\b(?:public|private) static function (\w+)\(([^)]*)\):\w+/g,(_,n,a)=>'function '+n+'('+a.replace(/:(?:\w+|\*)/g,'')+')');
s=s.replace(/for each\(var (\w+):(?:\w+|\*) in ([^)]+)\)/g,'for(var $1 of $2)').replace(/for each\((\w+) in ([^)]+)\)/g,'for($1 of $2)');
s=s.replace(/\bvar (\w+):(?:\w+|\*)/g,'var $1').replace(/,(\w+):(?:Object|Array|String|Number|int|Boolean)(?=[=;,])/g,',$1');
s=s.replace(/catch\((\w+):Error\)/g,'catch($1)').replace(/\b([\w.]+) is Array\b/g,'Array.isArray($1)').replace(/\bint\(/g,'Math.trunc(').replace(/\.sortOn\("pos",Array.NUMERIC\)/g,'.sort((a,b)=>a.pos-b.pos)');
let dm=null, tutorial=false;
const context={getDefinitionByName:(name)=>name.endsWith('BMDataManager')?{getInstance:()=>dm}:{gi:()=>({isTutorialActive:()=>tutorial})},MechAdmin:{campaignValue:n=>n===1?1000:500},trace:()=>{}};
const api=vm.runInNewContext(s+'\n({plan,sum,value})',context),json=x=>JSON.parse(JSON.stringify(x));
const layout='L1_1_4|ME_2|TK_3|SA1_5_8_9_12|JP_14|CA1_13_16|XX_17_18_20';
const p=api.plan(layout,5,4,0,1000,500,true);
assert.deepEqual(json(p[14]),{pos:14,kind:'J',w:1,l:0,gold:40,xp:10,structure:0});
assert.equal(p[2].gold,100);assert.equal(p[2].xp,30);assert.equal(p[3].gold,50);assert.equal(p[3].xp,15);
assert.equal(p[1].gold,405);assert.equal(p[4].gold,405);assert.equal(p[5].gold,25);
assert.deepEqual(json(api.sum(p,[1,2,3,4,5,8,9,12,14,14])),{gold:1100,xp:500,structure:100});
assert.deepEqual(json(api.sum(p,[14,5,14,1])),{gold:470,xp:232,structure:25});
let n=0;
for(let mode=0;mode<3;mode++)for(let g=0;g<=12000;g+=127)for(let xp=0;xp<=5000;xp+=151){
  for(const l of [layout,'ME_1|TK_2|JP_3|B3_4|S1_5','L1_1|L2_2|L3_3|S1_5']){
    const t=api.plan(l,5,4,mode,g,xp,false);
    const total=api.sum(t,Object.keys(t).map(Number));
    assert.equal(total.gold-total.structure,g);assert.equal(total.xp,xp);
    assert(Object.values(t).every(v=>v.gold>=0&&v.xp>=0));
    n++;
  }
}
assert.equal(api.plan('JP_1|L1_1',3,3,0,1000,100,false),null);
assert.equal(api.plan('L1_0',3,3,0,1000,100,false),null);
assert.equal(api.plan('XX_1',3,3,0,1000,100,false),null);
// Active independent local guest / post-tutorial only. All other paths retain
// exactly the native gold/xp and original structure behavior.
const profile={missionID:5,currentStoryID:0,currentMissionMode:0,mission_layout:layout,mission_rows:5,mission_columns:4,mission_progress:[14,5],mission_gold:875,mission_xp:27};
dm={myProfile:profile,guestSharedObject:{},player1PlayerID:1,LOCAL_PLAYER_ID:1,gameType:2,raidData:{isRaidInProgress:()=>false},singlePlayerM:{currentMissionDB:{campaignID:2}}};
assert.equal(api.value(9,4,2),40);assert.equal(api.value(10,4,2),10);assert.equal(api.value(11,0,0),65);assert.equal(api.value(12,0,0),10);assert.equal(api.value(13,0,0),1);assert.equal(api.value(14,0,0),25);
tutorial=true;assert.equal(api.value(9,4,2),-1);assert.equal(api.value(10,4,2),0);assert.equal(api.value(11,0,0),875);assert.equal(api.value(12,0,0),27);assert.equal(api.value(13,0,0),0);assert.equal(api.value(14,0,0),0);
tutorial=false;dm.raidData.isRaidInProgress=()=>true;assert.equal(api.value(9,1,1),-1);assert.equal(api.value(13,0,0),0);
dm.raidData.isRaidInProgress=()=>false;dm.gameType=6;assert.equal(api.value(9,1,1),-1);
console.log('PASS '+n+' deterministic plan cases, exact observed DL3 gold allocation and 500XP preview, duplicate progress, guest/tutorial/Raid exclusion. No direct payout; only deduplicated structure bonus returned to the existing terminal.');
