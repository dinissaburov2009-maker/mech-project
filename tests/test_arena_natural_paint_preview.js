// Actual translated source: native cosmetic/default tint and search shadow rotation.
const assert=require("node:assert/strict"),fs=require("node:fs");
const bots=fs.readFileSync("scripts/LocalArenaBots.as","utf8");
const match=fs.readFileSync("scripts/LocalArenaMatch.as","utf8");
function extract(source,name){
    const re=new RegExp("(?:private|public) static function "+name+"\\("),a=source.search(re);
    assert.ok(a>=0,name);
    const b=source.indexOf("{",a);let depth=1,i=b+1;
    while(depth){assert.ok(i<source.length);if(source[i]==="{")depth++;if(source[i]==="}")depth--;i++;}
    return source.slice(a,i).replace(/(?:private|public) static function/g,"function")
        .replace(/:\s*(?:Object|String|Number|int|uint|Boolean|Function|Array|void|Error)(?=[\s,)=;{])/g,"");
}
const arr=name=>JSON.parse(bots.match(new RegExp(name+":Array=(\\[[^;]+\\])"))[1]);
const PAINT=arr("PAINT"),BASIC=arr("BASIC"),MID=arr("MID"),VALUABLE=arr("VALUABLE"),ELITE=arr("ELITE");
const priced=new Map([[1,7],[3,5],[4,7],[5,5],[7,5],[8,20],[9,100],[500,50],[501,50],[502,50],[510,100],[511,100],[520,200],[521,200],[522,200],[530,300],[531,300]]);
assert.deepEqual([...BASIC,...MID,...VALUABLE,...ELITE].sort((a,b)=>a-b),[...priced.keys()].sort((a,b)=>a-b));
let loaded=true,bad=0,calls=0;
const assets={get generalLibraryExtensionLoaded(){return loaded},getAsset(category,id){assert.equal(category,"general");calls++;assert.ok(priced.has(Number(id.slice(12))));return Number(id.slice(12))===bad?{loading:true,width:0,height:0}:{width:64,height:64}}};
const getDefinitionByName=()=>({getInstance:()=>assets});
function harness(){return new Function("BASIC","MID","VALUABLE","ELITE","getDefinitionByName","var int=Math.trunc,uint=x=>Math.trunc(x)>>>0,patternValidated={};"+
    ["cosmeticRoll","cosmeticChance","cosmeticTier","effectivePaintRank","cosmeticPreference","patternReady","paint","colored"].map(x=>extract(bots,x)).join("\n")+
    "return {paint,colored,cosmeticChance,cosmeticTier,cosmeticPreference,effectivePaintRank};")(BASIC,MID,VALUABLE,ELITE,getDefinitionByName)}
const {paint,colored,cosmeticChance,cosmeticTier,cosmeticPreference,effectivePaintRank}=harness();
const widths=[7,7,7,7,7,6,6,6,6,6,5,5,5,5,5,4,4,4,4,4,3,3,3,3,3],map=[0],lo=[],hi=[];
for(let rank=25;rank>=1;rank--){lo[rank]=map.length;for(let i=0;i<widths[rank-1];i++)map.push(rank);hi[rank]=map.length-1}
const dm={getLadderRankByProgress:p=>map[p],colorsDB:Object.fromEntries(PAINT.map(x=>[x,true])),getItemIDPowerColorID:id=>({1001:0,1002:11,1003:16,1004:21,1005:13,1006:19}[id])};
const parts=[[1001,"torso",0],[1002,"leg",0],[1003,"sideWeapon",1],[1004,"topWeapon",1],[1005,"drone",0],[1006,"module",1]];
const before=JSON.stringify(parts),rates=[],prior=new Map();
for(let rank=25;rank>=1;rank--){
    let n=0,partial=0,full=0,expensive=0,elite=0,priceSum=0;const palette=new Set();
    for(let seed=0;seed<5000;seed++)for(let slot=1;slot<=3;slot++){
        const level=1+Math.floor(hi[rank]*1.9)+seed%7;
        assert.equal(effectivePaintRank(dm,rank,seed,hi[rank],level),rank);
        const color=paint(dm,seed,slot,rank,level),rows=colored(dm,parts,color,seed,slot),key=seed+":"+slot;
        const price=priced.get(color)||0;
        assert.ok(price>=(prior.get(key)||0));prior.set(key,price);
        assert.equal(color,paint(dm,seed,slot,rank,level));
        assert.deepEqual(rows.map(x=>x.slice(0,3)),parts);
        assert.equal(rows[5][3],0);
        if(!color){
            assert.deepEqual(rows.map(x=>x[3]),[0,11,16,21,13,0]);
        }else{
            n++;palette.add(color);assert.ok(priced.has(color));priceSum+=price;
            if(price>=100)expensive++;if(price>=200)elite++;
            assert.equal(rows[0][3],color);
            for(let i=0;i<5;i++)assert.ok(rows[i][3]===color||rows[i][3]===dm.getItemIDPowerColorID(parts[i][0]));
            if(rows.slice(0,5).every(x=>x[3]===color))full++;else partial++;
            // A high earned profile keeps its paint preference after losing rank.
            assert.equal(effectivePaintRank(dm,25,seed,1,level),rank);
            assert.equal(paint(dm,seed,slot,effectivePaintRank(dm,25,seed,1,level),level),color);
        }
    }
    const rate=n/15000;const baseLevel=1+Math.floor(hi[rank]*1.9);
    assert.ok(Math.abs(rate-cosmeticChance(rank,baseLevel)/100)<0.035);
    assert.ok(partial>0&&full>0);
    rates.push({rank,rate,expensive:expensive/n,elite:elite/n,meanCost:priceSum/n,palette:palette.size});
}
assert.equal(JSON.stringify(parts),before);
assert.deepEqual(colored({...dm,getItemIDPowerColorID:()=>21},parts,0,1,1).map(x=>x[3]),[21,21,21,21,21,0]);
assert.ok(rates[0].rate<.10&&rates[24].rate>.50&&rates[24].rate<.59);
assert.equal(rates[0].expensive,0);assert.ok(rates[24].expensive>.90&&rates[24].elite>.70);
assert.ok(rates[24].meanCost>rates[0].meanCost*8);
assert.equal(rates[24].palette,17);
assert.ok(calls<=10); // each native pattern probed once, no per-part probe
const wantedSeed=Array.from({length:5000},(_,i)=>i).find(i=>ELITE.includes(cosmeticPreference(i,1,1,240)));
assert.ok(wantedSeed!==undefined);
const want=cosmeticPreference(wantedSeed,1,1,240);
let fresh=harness(),beforeCalls=calls;loaded=false;
assert.equal(fresh.paint(dm,wantedSeed,1,1,240),9);assert.equal(calls,beforeCalls);
loaded=true;bad=want;
assert.equal(fresh.paint(dm,wantedSeed,1,1,240),9);
bad=0;assert.equal(fresh.paint(dm,wantedSeed,1,1,240),want);
loaded=false;assert.equal(fresh.paint(dm,wantedSeed,1,1,240),9);fresh=harness();assert.equal(fresh.paint({...dm,colorsDB:{}},wantedSeed,1,1,240),0);loaded=true;
const vs=new Function("var phase,ranked,raidPractice,parts,teamParts,previewIndex;function itemStructure(p){return p};"+
    extract(match,"vsPreview")+
    "return {vsPreview,set:function(p,r,raid,team){phase=p;ranked=r;raidPractice=raid;teamParts=team;parts=team[0];previewIndex=0}};")();
const fallback={createSpecificMechStructure_ItemBased:(a,b)=>"native:"+a+":"+b};
for(let count=1;count<=3;count++){
    const team=Array.from({length:count},(_,i)=>["build"+i]);
    vs.set("search",true,false,team);
    for(let i=0;i<9;i++)assert.equal(vs.vsPreview(fallback,1,2),team[i%count]);
    vs.set("starting",true,false,team);assert.equal(vs.vsPreview(fallback,1,2),team[0]);
    vs.set("battle",true,false,team);assert.equal(vs.vsPreview(fallback,1,2),team[0]);
    vs.set("search",false,false,team);for(let i=0;i<3;i++)assert.equal(vs.vsPreview(fallback,1,2),team[0]);
    vs.set("search",false,true,team);assert.equal(vs.vsPreview(fallback,1,2),"native:1:2");
}
assert.ok(match.includes("nativeVSOpening=true;previewIndex=0;"));
assert.ok(match.includes("previews.push(itemStructure(teamParts[slot-1]))"));
assert.ok(match.includes("if(previews.length==2)previews.push(null);"));
assert.ok(match.includes("sm.screenVS.startPickMechFlow(previews)"));
console.log("PASS 375000 price-aware stable cosmetic projections; rank25",rates[0],"rank1",rates[24],"; native asset guard, rank-loss persistence, shadow rotation; Android pending.");