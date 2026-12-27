// Test the actual scoped practice recovery function with mocked guest storage.
// Native UI still requires its separate Android smoke.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
let s=fs.readFileSync(path.resolve(__dirname,"../scripts/LocalRaidPanel.as"),"utf8");
s=s.slice(s.indexOf("    private static function recoverPracticeReservation"),s.indexOf("    public static function practice"));
s=s.replace(/private static function recoverPracticeReservation\(dm:Object\):void/,"function recoverPracticeReservation(dm)")
.replace(/\bvar (\w+):(?:\w+|\*)/g,"var $1").replace(/,(\w+):(?:Object|Array|String|Number|int|\*)=/g,",$1=")
.replace(/\b([\w.]+) is Array\b/g,"Array.isArray($1)").replace(/catch\((\w+):Error\)/g,"catch($1)").replace(/\buint\(/g,"Number(");
let active=false,battle=false,cancellations=0;
const recover=vm.runInNewContext(s+"\nrecoverPracticeReservation",{
 LocalArenaMatch:{get active(){return active;}},
 screens:()=>({isBattleOpened:()=>battle}),
 LocalArena:{settle:(s,id,result)=>{assert.strictEqual(result,"cancel");if(s.pending!==id)return false;s.pending=0;cancellations++;return true;}}
});
function dm(pending,flush=()=>"flushed"){
 return {player1PlayerID:1,LOCAL_PLAYER_ID:1,myProfile:{missionID:0,mission_layout:"",gold:10,tokens:20},
 raidData:{isRaidInProgress:()=>false},
 guestSharedObject:{data:{profile:{missionID:0,mission_layout:""},mechLocalArena:{version:1,pending,sequence:2,progress:8,wins:40,losses:0,history:[]}},flush}};
}
for(const pending of [[],2]){
 const d=dm(pending),a=d.guestSharedObject.data.mechLocalArena,saved={...a};
 recover(d);assert.strictEqual(a.pending,0);assert.deepStrictEqual({...a,pending},saved);
}
assert.strictEqual(cancellations,1);
for(const [pending,mutate] of [[2,d=>d.player1PlayerID=4],[2,d=>d.myProfile.missionID=3],[2,d=>d.guestSharedObject.data.profile.mission_layout="stale"],[1,()=>{}],[{},()=>{}],[[1],()=>{}]]){
 const d=dm(pending);mutate(d);assert.throws(()=>recover(d));assert.strictEqual(d.guestSharedObject.data.mechLocalArena.pending,pending);
}
for(const flag of ["active","battle"]){
 const d=dm(2);if(flag==="active")active=true;else battle=true;
 assert.throws(()=>recover(d));assert.strictEqual(d.guestSharedObject.data.mechLocalArena.pending,2);active=battle=false;
}
for(const pending of [[],2]){
 const d=dm(pending,()=>"pending");assert.throws(()=>recover(d));assert.strictEqual(d.guestSharedObject.data.mechLocalArena.pending,pending);
}
console.log("PASS stale empty-array and exact numbered reservation recovery; no history/rank mutation, reject active/foreign/corrupt, storage rollback.");
