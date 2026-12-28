// Source-level regression: actual translated AS methods, not AVM2/Android.
const assert=require("node:assert/strict"),fs=require("node:fs");
const pop=fs.readFileSync("scripts/LocalArenaPopulation.as","utf8");
const league=fs.readFileSync("scripts/LocalArenaLeague.as","utf8");
const arena=fs.readFileSync("scripts/LocalArena.as","utf8");
function extract(source,name){
    const re=new RegExp("(?:private|public) static function "+name+"\\("),a=source.search(re);
    assert.ok(a>=0,name);
    const b=source.indexOf("{",a);let depth=1,i=b+1;
    while(depth){assert.ok(i<source.length);if(source[i]==="{")depth++;if(source[i]==="}")depth--;i++;}
    return source.slice(a,i).replace(/(?:private|public) static function/g,"function")
        .replace(/:\s*(?:Object|String|Number|int|uint|Boolean|Function|Array|void|Error)(?=[\s,)=;{])/g,"");
}
const methods=["hash","gcd","stride","ready","cloneRow","counter","activityBudget","activityResults","balancedPair","dailyResults","qualify","refillRank"];
// Exact native captured rankPerLadderProgressList band widths (rank1..25).
const widths=[7,7,7,7,7,6,6,6,6,6,5,5,5,5,5,4,4,4,4,4,3,3,3,3,3];
const map=[0],lo=[],hi=[];
for(let rank=25;rank>=1;rank--){lo[rank]=map.length;for(let i=0;i<widths[rank-1];i++)map.push(rank);hi[rank]=map.length-1}
assert.equal(map.length,126);
const dm={getLadderRankByProgress:p=>map[p],getLadderProgressBaseByRank:r=>lo[r],myProfile:{gold:123,XP:456},LOCAL_PLAYER_ID:0,player1PlayerID:0,gameType:1};
const harness=new Function("dm","var int=Math.trunc,uint=x=>Math.trunc(x)>>>0;function data(){return dm};function trace(){};var DAY=86400000,HOUR=3600000,MAX_DAY=365250;"+
    extract(pop,"dayAt")+methods.map(x=>extract(pop,x)).join("\n")+extract(arena,"progressAfter")+
    ";return {hash,stride,ready,activityBudget,activityResults,balancedPair,dailyResults,qualify,refillRank,progressAfter};")(dm);
const {hash,stride,ready,activityBudget,activityResults,dailyResults,refillRank,progressAfter}=harness;
const valid=r=>!!r&&r.seed>=0&&r.seed<5000&&r.progress>=1&&r.progress<=125;
const level=r=>Math.max(1,Math.min(250,1+Math.floor(r.progress*1.9)+r.seed%7));
const counts=JSON.parse(league.match(/VIRTUAL_COUNTS:Array=(\[[^;]+\])/)[1]);
const seeds=Array.from({length:25},(_,q)=>Array.from({length:6},(_,j)=>8+q*6+j));
seeds[24].push(...Array.from({length:8},(_,j)=>j));
let prefix=0,first=158;
for(let rank=1;rank<=25;rank++){
    const c=counts[rank-1],quota=Math.floor((prefix+c)*2342/4842)-Math.floor(prefix*2342/4842),step=stride(c),offset=hash(rank,0,9)%c;
    for(let i=0;i<quota;i++)seeds[rank-1].push(first+(offset+i*step)%c);
    first+=c;prefix+=c;
}
function fresh(){
    const rows={};
    for(let rank=1;rank<=25;rank++)for(const seed of seeds[rank-1]){
        const p=seed<8?1:seed<158?lo[rank]+Math.round((hi[rank]-lo[rank])*((seed-8)%6)/5):lo[rank]+(seed*13+17)%(hi[rank]-lo[rank]+1);
        rows["id"+seed]={seed,progress:p,wins:0,losses:0,streak:0,level:level({seed,progress:p})};
    }
    return rows;
}
const total=rows=>Object.values(rows).reduce((a,r)=>a+r.progress,0);
const ranks=rows=>{const out=Array(25).fill(0);for(const row of Object.values(rows))out[map[row.progress]-1]++;return out};
const originals=fresh(),initial=JSON.stringify(originals),ids=Object.keys(originals).sort();
assert.equal(ids.length,2500);
assert.equal(new Set(Object.values(originals).map(r=>r.seed)).size,2500);
assert.equal(ranks(originals)[0],12);
assert.equal(Object.values(originals).filter(r=>map[r.progress]===1).reduce((a,r)=>a+r.progress-lo[1]+1,0),48);
const startDay=Math.floor(Date.parse("2026-12-28T00:00:00Z")/86400000);
let practice=0,ranked=0,maxDaily=0,minDaily=Infinity,maxBot=0,grinderDays=0,offExamples=0;
const a={...originals},b={...originals},guest=JSON.stringify(dm.myProfile);
for(let day=startDay;day<startDay+90;day++){
    const starMass=total(a),beforeRanks=ranks(a),pre=JSON.stringify(originals);
    const r=dailyResults(a,dm,day,1,valid,progressAfter,level);
    assert.equal(r,dailyResults(b,dm,day,1,valid,progressAfter,level));
    const n=activityResults(a,dm,day,valid);
    assert.equal(n,activityResults(b,dm,day,valid));assert.deepEqual(a,b);
    assert.equal(total(a),starMass);assert.deepEqual(ranks(a),beforeRanks);
    assert.equal(JSON.stringify(originals),pre);
    practice+=n;ranked+=r;maxDaily=Math.max(maxDaily,n);minDaily=Math.min(minDaily,n);
    let thisDay=0;
    for(const row of Object.values(a)){
        if(row.simulatedActivityDay!==day){offExamples++;continue}
        const c=row.simulatedPracticeToday;
        assert.ok(c>0&&c<=100&&c<=activityBudget(row.seed,map[row.progress],day));
        thisDay+=c;maxBot=Math.max(maxBot,c);if(c>=60)grinderDays++;
    }
    assert.equal(thisDay,n*2);
    // Existing already-matched rows cannot gain twice from an accidental same-day
    // repeat. The population ledger separately rejects rewound days.
    const committed=JSON.stringify(a);
    assert.equal(activityResults(a,dm,day,valid),0);
    assert.equal(JSON.stringify(a),committed);
}
let aw=0,al=0,rw=0,rl=0;
for(const row of Object.values(a)){
    aw+=row.simulatedPracticeWins||0;al+=row.simulatedPracticeLosses||0;
    rw+=row.simulatedRankedWins||0;rl+=row.simulatedRankedLosses||0;
}
assert.equal(aw,practice);assert.equal(al,practice);assert.equal(rw,ranked);assert.equal(rl,ranked);
assert.equal(Object.values(a).reduce((s,r)=>s+r.wins,0),ranked);assert.equal(Object.values(a).reduce((s,r)=>s+r.losses,0),ranked);
assert.deepEqual(Object.keys(a).sort(),ids);assert.equal(JSON.stringify(dm.myProfile),guest);
assert.ok(maxDaily>minDaily&&maxBot>=60&&maxBot<=100&&grinderDays>0&&offExamples>0);
assert.ok(pop.includes("activityResults(rows,dm,simulatedDay,valid);"));
assert.ok(pop.includes("var firstDay:int=Math.max(int(prior.day)+1,today-6);"));
assert.ok(pop.includes("today<=Number(prior.day)"));
assert.ok(league.includes("Local records; aggregate simulation: "));
console.log("PASS",practice,"aggregate practice pairs",ranked,"representative balanced ranked pairs; daily",minDaily,maxDaily,"max bot",maxBot,"grinder-days",grinderDays,"off-days",offExamples,"; unchanged guest and stars; source only.");
