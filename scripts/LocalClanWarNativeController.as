// LAB-only War native battle coordinator; default OFF. Native shared hook
// owner supplies explicit start/return UI and idle guard. No rank, wallet,
// loot, Titan, Raid or campaign mutation. No actual activation in this pin.
package {
public class LocalClanWarNativeController {
    public static const ENABLED:Boolean=false;
    private static var owner:Object=null,token:Object=null,ticket:Object=null,screen:Object=null,marker:Object=null,parts:Array=null,prepared:Boolean=false;
    private static var phase:String="",result:Object,profileBaseline:Object,rawProfile:String;
    private static const FIELDS:Array=["battlesVSComputer","winsVSComputer","winningStreakVSComputer","losingStreakVSComputer",
        "wonLastBattleVSComputer","onlineBattles","onlineWins","ladderWins","winLossStreak","totalWins","campaignWins",
        "missionsCompleted","tutorialLevel","level","lastLevel","XP","totalXPGained","gold","totalGoldGained","tokens",
        "tokens_bonus","tokens_supporter","nukes","arenaCoins","clanCoins","battleCredits","ladderProgress","lastLadderProgress",
        "lastBattleResult","lastXPGained","freePackages"];
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function copy(x:Object):Object {return JSON.parse(JSON.stringify(x));}
    public static function active():Boolean {return owner!==null;}
    private static function guest(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.myPlayerData&&dm.itemsDB&&dm.player1PlayerID===dm.LOCAL_PLAYER_ID&&
            (dm.gameType===1||dm.gameType===2)&&dm.guestSharedObject.data.profile&&
            dm.guestSharedObject.data.profile.missionID===0&&!dm.guestSharedObject.data.profile.mission_layout;
    }
    private static function capture(p:Object):Object {
        var b:Object={};
        for each(var k:String in FIELDS)try{var v:*=p[k];b[k]=v is Array?v.concat():v;}catch(e:Error){}
        return b;
    }
    public static function restoreProfile(dm:Object):Boolean {
        if(owner!==dm||!profileBaseline)return false;
        for(var k:String in profileBaseline)try{dm.myProfile[k]=profileBaseline[k] is Array?profileBaseline[k].concat():profileBaseline[k];}catch(e:Error){}
        try{dm.myProfile.updateWinsTotal();}catch(err:Error){}
        return true;
    }
    private static function unchanged(dm:Object):Boolean {
        return guest(dm)&&JSON.stringify(dm.guestSharedObject.data.profile)===rawProfile;
    }
    private static function find(a:Array,id:String):Object {for each(var p:Object in a)if(p.id===id)return p;return null;}
    private static function reset():void {
        owner=null;token=null;ticket=null;screen=null;marker=null;parts=null;prepared=false;
        phase="";result=null;profileBaseline=null;rawProfile=null;
    }
    // User already selected a target on explicit local War screen. The
    // shared owner independently checked no active/pending Arena, Raid,
    // Titan, practice, campaign or tutorial. Supplier NEVER passes true
    // from a generic/online/ranked route.
    public static function reserve(dm:Object,clan:String,target:String,now:Number,idleVerified:Boolean):Object {
        need(ENABLED&&idleVerified&&!active()&&guest(dm)&&!dm.myProfile.missionID&&!dm.myProfile.mission_layout,
            "Finish current activity before local War");
        var state:Object=LocalClanWarDurableStore.current(dm.guestSharedObject);
        need(state&&state.current&&state.current.clan===clan&&LocalClanWarModel.verifyRoster(state.current,dm.itemsDB),
            "No compatible local War roster");
        var opponent:Object=find(state.current.enemies,target);
        need(opponent,"Unknown local War defender");
        var offense:Object=LocalClanWarNativeProof.ownerTeam(dm,state.settings);
        var proposed:Object=LocalClanWarCycle.reserve(state,now,clan,state.owner,target,"native-player",offense);
        need(proposed&&LocalClanWarModel.verifyRoster(proposed.state.current,dm.itemsDB),"War attack unavailable");
        var build:Array=LocalClanWarNativeProof.parts(opponent.team),saved:Object=capture(dm.myProfile),
            raw:String=JSON.stringify(dm.guestSharedObject.data.profile);
        // Durable exact reservation BEFORE native battle start; no award.
        need(LocalClanWarDurableStore.commit(dm.guestSharedObject,proposed),"War reservation changed");
        owner=dm;token={};ticket=proposed.result;parts=build;phase="starting";prepared=false;profileBaseline=saved;rawProfile=raw;
        return copy(ticket);
    }
    // Shared hooks dispatch War ONLY if native ownership matches, before
    // regular-PVE fallback. Return 0 when not owned (don't override Arena).
    public static function nativeTeamCount(dm:Object,type:String,subType:String):int {
        return ENABLED&&owner===dm&&phase==="starting"&&guest(dm)&&type==="regular"&&subType==="mech"?3:0;
    }
    public static function prepareOpponent(dm:Object,pid:Number,mech:int):Boolean {
        if(owner!==dm)return false;
        need(ENABLED&&phase==="starting"&&guest(dm)&&pid===dm.LOCAL_OPPONENT_ID&&
            dm.battleType==="regular"&&dm.battleSubType==="mech"&&mech>=1&&mech<=3&&parts&&parts.length===3,
            "Foreign local War opponent route");
        if(prepared)return true;
        var inv:Object={},counter:String="player"+pid+"playerItemIDCounter",before:Number=dm[counter];
        try{
            dm[counter]=1;
            for(var slot:int=1;slot<=3;slot++)for each(var row:Array in parts[slot-1])
                dm.addInventoryItem(pid,inv,row[0],slot,row[1],row[2],row[3],0);
            dm["playerData"+pid+"Inventory"]=inv;prepared=true;return true;
        }catch(e:Error){dm[counter]=before;throw e;}
        return false;
    }
    public static function startProof(dm:Object,battle:Object):Boolean {
        if(owner!==dm)return false;
        // Native initializeBattleReport also runs after some forced-jump
        // transitions. Never recapture starting HP from a mid-battle report.
        if(phase==="battle"||phase==="settled")return screen===battle;
        need(ENABLED&&phase==="starting"&&prepared&&dm.battleMechsPerPlayer===3&&unchanged(dm),
            "Incomplete local War native start");
        var s:Object=LocalClanWarDurableStore.current(dm.guestSharedObject);
        need(s&&s.current,"Missing persisted War attack");
        marker=LocalClanWarNativeProof.start(dm,battle,s.current,ticket,token);screen=battle;phase="battle";return true;
    }
    // Native saveGuestData prefix skips ALL ordinary result/tutorial/mission
    // writes while this exact owner holds War. The independent War store
    // uses only its root key. Never call this outside the explicit owner.
    public static function beforeNativeSave(dm:Object):Boolean {
        if(!ENABLED||owner!==dm||!phase)return false;
        restoreProfile(dm);return true;
    }
    public static function ownsBattle(dm:Object,battle:Object):Boolean {
        return ENABLED&&owner===dm&&screen===battle&&(phase==="battle"||phase==="settled");
    }
    // Called at the native result boundary BEFORE any generic PVE reward
    // action. Native owner handles display/cleanup with zero stock prizes.
    // Missing all-slot proof cannot invent a score; consume exact attempt
    // as unscored abandon only on known actual terminal event.
    public static function settle(dm:Object,battle:Object,nativeResult:String,now:Number):Object {
        if(!ownsBattle(dm,battle))return null;
        if(phase==="settled")return copy(result);
        need(["youWon","youLost","playerQuit","opponentQuit"].indexOf(nativeResult)>=0&&unchanged(dm),"Foreign local War terminal");
        var s:Object=LocalClanWarDurableStore.current(dm.guestSharedObject),end:Object=LocalClanWarNativeProof.terminal(dm,battle,s.current,ticket,marker,token,nativeResult);
        var p:Object=end?LocalClanWarCycle.finish(s,now,ticket,end):null;
        if(!p)p=LocalClanWarCycle.abandon(s,now,ticket,true);
        need(p&&LocalClanWarDurableStore.commit(dm.guestSharedObject,p),"War terminal not durably saved");
        restoreProfile(dm);need(unchanged(dm),"War native profile requires reload");
        result={local:true,scope:LocalClanWarModel.SCOPE,score:p.result.score,verified:p.result.verified,
            outcome:p.result.outcome,round:p.result.round,actor:p.result.actor,target:p.result.target,
            gold:0,tokens:0,coins:0,xp:0,box:null};
        phase="settled";return copy(result);
    }
    // Explicit confirmed cancellation / cold interrupted battle. Never
    // abandon unknown tickets or mutate an unrelated persisted War.
    public static function abandonPending(dm:Object,expected:Object,now:Number,confirmed:Boolean,idleVerified:Boolean):Boolean {
        if(!ENABLED||!confirmed||!idleVerified||active()||!guest(dm))return false;
        var s:Object=LocalClanWarDurableStore.current(dm.guestSharedObject);
        if(!s||!s.current)return false;
        var p:Object=LocalClanWarCycle.abandon(s,now,expected,true);
        return p&&LocalClanWarDurableStore.commit(dm.guestSharedObject,p);
    }
    // Native owner invokes on explicit start failure/cancel only. The
    // reservation was already consumed, no arbitrary retry or payout.
    public static function cancelStarting(dm:Object,now:Number):Boolean {
        if(owner!==dm||phase!=="starting"||!unchanged(dm))return false;
        var s:Object=LocalClanWarDurableStore.current(dm.guestSharedObject),p:Object=LocalClanWarCycle.abandon(s,now,ticket,true);
        if(!p||!LocalClanWarDurableStore.commit(dm.guestSharedObject,p))return false;
        restoreProfile(dm);reset();return true;
    }
    // Called AFTER actual native cleanBattle, BEFORE allowing normal
    // profile save or opening another mode. Both root and live economy
    // preserved; no stock Arena/rank/Clan weekly contribution routed.
    public static function release(dm:Object):Boolean {
        if(owner!==dm||phase!=="settled")return false;
        need(unchanged(dm),"Native War profile changed; reload without saving");
        restoreProfile(dm);reset();return true;
    }
}
}
