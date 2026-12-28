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
        .replace(/:\s*(?:Object|String|Number|int|uint|Boolean|Function|Array|void)(?=[\s,)=;{])/g,"");
}
const PAINT=JSON.parse(bots.match(/PAINT:Array=(\[[^;]+\])/)[1]);
const {paint,colored,cosmeticChance}=new Function("PAINT","var int=Math.trunc,uint=x=>Math.trunc(x)>>>0;"+
    ["cosmeticRoll","cosmeticChance","paint","colored"].map(x=>extract(bots,x)).join("\n")+
    "return {paint,colored,cosmeticChance};")(PAINT);
const dm={colorsDB:Object.fromEntries(PAINT.map(x=>[x,true])),getItemIDPowerColorID:id=>({1001:0,1002:11,1003:16,1004:21,1005:13,1006:19}[id])};
const parts=[[1001,"torso",0],[1002,"leg",0],[1003,"sideWeapon",1],[1004,"topWeapon",1],[1005,"drone",0],[1006,"module",1]];
const before=JSON.stringify(parts),rates=[];
for(let rank=25;rank>=1;rank--){
    let n=0,partial=0,full=0;const palette=new Set();
    for(let seed=0;seed<5000;seed++)for(let slot=1;slot<=3;slot++){
        const color=paint(dm,seed,slot,rank),rows=colored(dm,parts,color,seed,slot);
        assert.equal(color,paint(dm,seed,slot,rank));
        assert.deepEqual(rows.map(x=>x.slice(0,3)),parts);
        assert.equal(rows[5][3],0);
        if(!color){
            assert.deepEqual(rows.map(x=>x[3]),[0,11,16,21,13,0]);
        }else{
            n++;palette.add(color);assert.ok(PAINT.includes(color));
            assert.equal(rows[0][3],color);
            for(let i=0;i<5;i++)assert.ok(rows[i][3]===color||rows[i][3]===dm.getItemIDPowerColorID(parts[i][0]));
            if(rows.slice(0,5).every(x=>x[3]===color))full++;else partial++;
            assert.equal(paint(dm,seed,slot,1),color); // same cosmetic on promotion
        }
    }
    const rate=n/15000;assert.ok(Math.abs(rate-cosmeticChance(rank)/100)<0.025);
    assert.ok(partial>0&&full>0);assert.equal(palette.size,PAINT.length);
    rates.push({rank,rate,partial,full});
}
assert.equal(JSON.stringify(parts),before);
for(let seed=0;seed<5000;seed++)assert.equal(paint({colorsDB:{}},seed,1,1),0);
assert.ok(rates[0].rate<.10&&rates[24].rate<.8&&rates[24].rate>.60);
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
console.log("PASS 375000 stable rank/identity/slot cosmetic projections; rank25",rates[0],"rank1",rates[24],"; one native shadow rotates staged 1–3 builds; no Android runtime claim.");