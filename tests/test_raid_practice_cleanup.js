// Production-source guard and native single cleanup callback model.
const fs=require("fs"),assert=require("assert"),vm=require("vm"),path=require("path");
const src=fs.readFileSync(path.resolve(__dirname,"../scripts/LocalArenaMatch.as"),"utf8");
const predicate=src.match(/private static function raidPracticeCleanupAllowed\(dm:Object\):Boolean \{([\s\S]*?)\n    \}/)[1];
const close=src.match(/public static function closeSettledBattle\(screen:Object\):Boolean \{([\s\S]*?)\n    \}/)[1];
const result=src.match(/public static function get raidPracticeResult\(\):Boolean \{([^}]+)\}/)[1].trim().replace(/^return /,"").replace(/;$/,"");
const setup=(phase="settled",raidPractice=true,ranked=false,transitionPractice=false)=>{
 const dm={gameType:2,battleType:"regular",battleSubType:"mech",player1PlayerID:1,player2PlayerID:2,
  LOCAL_PLAYER_ID:1,LOCAL_OPPONENT_ID:2,myProfile:{missionID:0},raidData:{isRaidInProgress:()=>false}};
 let ctx={phase,raidPractice,ranked,transitionPractice},allowed=vm.runInNewContext(
  "function raidPracticeCleanupAllowed(dm){const raidPracticeResult="+result+";"+predicate+"} raidPracticeCleanupAllowed",ctx);
 return [allowed,dm];
};
let [allow,dm]=setup();assert(allow(dm));
for(const [p,r,k,t] of [["battle",true,false,false],["settled",false,false,false],["settled",true,true,false],["settled",true,false,true]]){
 const [fn,obj]=setup(p,r,k,t);assert(!fn(obj));
}
for(const mutate of [x=>x.gameType=7,x=>x.battleType="mission",x=>x.battleSubType="boss",
 x=>x.player1PlayerID=3,x=>x.player2PlayerID=4,x=>x.myProfile=null,x=>x.myProfile.missionID=123,
 x=>x.raidData=null,x=>x.raidData.isRaidInProgress=()=>true]){
 const [fn,obj]=setup();mutate(obj);assert(!fn(obj));
}
assert(close.includes('if(phase!="settled"||screens().screenBattle!==screen)return false;'));
assert(close.includes('if(raidPractice&&!raidPracticeCleanupAllowed(data()))return false;'));
assert(close.includes('if(closeTransitionStarted)return true;'));
assert(close.includes('if(called||phase!="settled"||id!=match)return;'));
assert(close.includes('screen.cleanBattle(false)'));
assert(close.includes('if(!called&&phase=="settled"&&id==match)'));
assert(src.includes('if(wasRaid)screens().screenTransitionsManager.mainMenu(true);'));
console.log("PASS exact settled local RAID practice cleanup guard, native single callback/watchdog, and existing regular/actual-Raid isolation.");
