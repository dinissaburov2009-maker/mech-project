"use strict";
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
// Usage from isolated workdir: node test_raid_rank_prize_preview.js
// Repo integration: node tests/test_raid_rank_prize_preview.js <AS path> <public JSON path>
const sourcePath = process.argv[2] || path.join(__dirname, "../scripts/LocalRaidRankPrizePreview.as");
const fixturePath = process.argv[3] || path.join(__dirname, "../data/raid_public_replay_leaderboard_observations.json");
const source = fs.readFileSync(sourcePath, "utf8");
const fixture = JSON.parse(fs.readFileSync(fixturePath, "utf8"));
const expected = new Map();
for (const group of fixture.prize_preview_rows) for (const row of group.rows) {
    const [rank, gold, tokens] = row;
    assert(Number.isInteger(rank) && Number.isInteger(gold) && Number.isInteger(tokens));
    const old = expected.get(rank);
    if (old) assert.deepEqual(old, [gold, tokens], "public row disagreement");
    expected.set(rank, [gold, tokens]);
}
assert.equal(expected.size, 44);
const anchorMatch = source.match(/private static const ANCHORS:Array\s*=\s*(\[.*\]);/);
assert(anchorMatch, "literal public anchors required");
const anchors = JSON.parse(anchorMatch[1]);
assert.equal(anchors.length, expected.size);
assert.equal(new Set(anchors.map(row=>row[0])).size, anchors.length);
for (const [rank,gold,tokens] of anchors) assert.deepEqual([gold,tokens], expected.get(rank));
assert.equal(anchors.filter(row=>row[0]>=4).length,41);
for (const [rank,gold] of anchors) if (rank >=4) {
    assert.equal(Math.round((300440-39843*Math.log(rank))/50)*50,gold);
}
// Exercise the actual AS method body in its shared JS-compatible subset, not
// a separately rewritten model. No AIR/AVM2 invocation in this source-only test.
assert.deepEqual([...source.matchAll(/public static function\s+(\w+)\(/g)].map(x=>x[1]), ["preview"]);
assert(!/\b(?:import|extends|implements)\b/.test(source), "preview must have no external dependency");
const bodyMatch=source.match(/public static function preview\(rank:\*\):Object \{([\s\S]*?)\n        \}/);
assert(bodyMatch, "method shape changed; update the source-level test");
const body=bodyMatch[1].replace(/\bvar (\w+):(?:Array|int|Number)/g,"let $1");
const preview=new Function("ANCHORS","rank", '"use strict";\n'+body).bind(null,anchors);
function unavailable(result) {
    assert.equal(result.evidence,"unavailable");
    assert.equal(result.gold,null);
    assert.equal(result.tokens,null);
    assert.equal(result.claimable,false);
}
for (const bad of [undefined,null,NaN,Infinity,-Infinity,0,-1,1.1,4.1,80.001,"4",true,{},[],new Number(4)]) {
    const result=preview(bad);
    unavailable(result);
    assert.equal(result.rank,null);
}
for (const rank of [81,82,101,1000,Number.MAX_SAFE_INTEGER]) {
    const result=preview(rank);
    unavailable(result);
    assert.equal(result.rank,rank);
}
let prior=Infinity, interpolated=0;
for(let rank=1; rank<=80; ++rank) {
    const actual=preview(rank);
    assert.equal(actual.rank,rank);
    assert.equal(actual.claimable,false);
    assert(actual.gold <= prior,"gold must never increase as rank decreases");
    prior=actual.gold;
    if(expected.has(rank)) {
        assert.deepEqual(actual,{rank,gold:expected.get(rank)[0],tokens:expected.get(rank)[1],evidence:"observed-public",claimable:false});
    } else {
        assert(rank>=4);
        assert.deepEqual(actual,{rank,gold:Math.round((300440-39843*Math.log(rank))/50)*50,tokens:null,evidence:"local-interpolation",claimable:false});
        const nearestAbove=Math.max(...[...expected.keys()].filter(x=>x<rank));
        const nearestBelow=Math.min(...[...expected.keys()].filter(x=>x>rank));
        assert(actual.gold<=expected.get(nearestAbove)[0]&&actual.gold>=expected.get(nearestBelow)[0],"outside observed brackets");
        interpolated++;
    }
}
assert.equal(interpolated,36);
const first=preview(1); first.claimable=true; first.gold=-1;
assert.deepEqual(preview(1),{rank:1,gold:340000,tokens:500,evidence:"observed-public",claimable:false},"no mutable shared prize result");
console.log("Raid prize preview source test: 44 public anchors, 36 bounded interpolations, invalid/out-of-range ranks and no claim authorization PASS");
