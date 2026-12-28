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
const methods=["hash","gcd","stride","ready","cloneRow","counter","balancedPair","dailyResults","qualify","refillRank"];
// Exact native captured rankPerLadderProgressList band widths (rank1..25).
const widths=[7,7,7,7,7,6,6,6,6,6,5,5,5,5,5,4,4,4,4,4,3,3,3,3,3];
const map=[0],lo=[],hi=[];
for(let rank=25;rank>=1;rank--){lo[rank]=map.length;for(let i=0;i<widths[rank-1];i++)map.push(rank);hi[rank]=map.length-1}
assert.equal(map.length,126);
const dm={getLadderRankByProgress:p=>map[p],getLadderProgressBaseByRank:r=>lo[r],myProfile:{gold:123,XP:456},LOCAL_PLAYER_ID:0,player1PlayerID:0,gameType:1};
const harness=new Function("dm","var int=Math.trunc,uint=x=>Math.trunc(x)>>>0;function data(){return dm};function trace(){};var DAY=86400000,HOUR=3600000,MAX_DAY=365250;"+
    extract(pop,"dayAt")+methods.map(x=>extract(pop,x)).join("\n")+extract(arena,"progressAfter")+
    ";return {hash,stride,ready,balancedPair,dailyResults,qualify,refillRank,progressAfter};")(dm);
const {hash,stride,ready,dailyResults,refillRank,progressAfter}=harness;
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
let minAvailable=Infinity,maxAvailable=0;
for(let day=startDay;day<startDay+90;day++)for(let hour=0;hour<24;hour++){
    let sum=0;
    for(let rank=1;rank<=25;rank++){
        const count=seeds[rank-1].filter(seed=>ready(seed,rank,(day*24+hour)*3600000)).length;
        assert.ok(count>0);sum+=count;
    }
    minAvailable=Math.min(minAvailable,sum);maxAvailable=Math.max(maxAvailable,sum);
}
assert.ok(minAvailable<maxAvailable);
let simulated=0;
for(const format of [1,2,3]){
    let a={...originals},b={...originals};
    for(let day=startDay;day<startDay+30;day++){
        const before=total(a),prev=JSON.stringify(originals),nr=dailyResults(a,dm,day,format,valid,progressAfter,level);
        assert.equal(nr,dailyResults(b,dm,day,format,valid,progressAfter,level));
        assert.deepEqual(a,b);assert.equal(total(a),before);assert.deepEqual(ranks(a),ranks(originals));
        assert.equal(JSON.stringify(originals),prev);simulated+=nr;
    }
    const idsBefore=Object.keys(a).sort();assert.deepEqual(idsBefore,ids);
    assert.equal(Object.values(a).reduce((s,r)=>s+r.wins-r.losses,0),0);
    const state={progress:125,sequence:104,pending:0,history:[{id:104,result:"win"}],topFormat:format,rivals:{rows:a}};
    const guest=JSON.stringify([dm.myProfile,state.progress,state.sequence,state.history,state.pending]);
    let flushes=0,allow=true;
    dm.guestSharedObject={data:{mechLocalArena:state},flush(){flushes++;return allow?"flushed":"pending"}};
    const wins=format===1?1000:200;let repaired=0;
    const before=total(a);
    for(let i=0;i<wins;i++){
        let pool=Object.entries(state.rivals.rows).filter(([k,r])=>map[r.progress]===1);
        if(!pool.length){
            const oldRows=state.rivals.rows,oldSum=total(oldRows),snapshot=JSON.stringify(oldRows);
            if(repaired===0){
                allow=false;assert.throws(()=>refillRank(state,dm,1,valid,progressAfter,level));allow=true;
                assert.equal(state.rivals.rows,oldRows);assert.equal(JSON.stringify(oldRows),snapshot);
                state.pending=105;assert.equal(refillRank(state,dm,1,valid,progressAfter,level),false);state.pending=0;
            }
            assert.equal(refillRank(state,dm,1,valid,progressAfter,level),true);
            assert.equal(total(state.rivals.rows),oldSum);assert.equal(JSON.stringify(oldRows),snapshot);
            repaired++;
            pool=Object.entries(state.rivals.rows).filter(([k,r])=>map[r.progress]===1);
            assert.ok(pool.length>0);
        }
        const [key,r]=pool[0];
        state.rivals.rows[key]={...r,progress:progressAfter(r.progress,-1,false,format),losses:r.losses+1};
    }
    assert.ok(repaired>0&&flushes>=repaired);
    assert.equal(before-total(state.rivals.rows),wins);
    assert.deepEqual(Object.keys(state.rivals.rows).sort(),ids);
    assert.equal(Object.values(state.rivals.rows).reduce((s,r)=>s+r.losses-r.wins,0),wins);
    assert.equal(JSON.stringify([dm.myProfile,state.progress,state.sequence,state.history,state.pending]),guest);
    console.log("format",format,"guest wins",wins,"qualifying batches",repaired);
}
assert.equal(JSON.stringify(originals),initial);
assert.ok(league.includes("LocalArenaPopulation.refillRank(s,dm,ownRank,validRow,LocalArena.progressAfter,levelFor)"));
assert.ok(league.includes("dm.getLadderRankByProgress(row.progress)==ownRank"));
assert.ok(pop.includes("for(var simulatedDay:int=firstDay;simulatedDay<=today;simulatedDay++)"));
assert.ok(pop.includes("budget.left--"));
assert.ok(pop.includes("s.rivals.rows=oldRows;"));
console.log("PASS",simulated,"daily balanced pairs; scheduled available",minAvailable,maxAvailable,"; 1,400 sustained wins; no stable ID, guest ledger or wallet edits; source translation only.");