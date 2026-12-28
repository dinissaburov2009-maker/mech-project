package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;

// Experimental native offline Titan adapter. Default OFF. Exact local
// reservations and result proof only; no official clan ID, socket, teammate,
// loot, wallet, rank or XP transaction. Preserve raw owner save byte-for-byte
// outside the one dedicated sidecar (native guest-save guard required).
public class LocalTitanCombatBridge {
    public static const ENABLED:Boolean=false;
    private static const KEY:String="mechLocalTitanFight";
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var session:Object;
    private static const FIELDS:Array=["battlesVSComputer","winsVSComputer","winningStreakVSComputer","losingStreakVSComputer",
        "wonLastBattleVSComputer","onlineBattles","onlineWins","ladderWins","winLossStreak","totalWins","winsTotal","campaignWins",
        "missionsCompleted","tutorialLevel","level","lastLevel","levelByItems","levelUpData","XP","totalXPGained","gold","totalGoldGained",
        "tokens","tokens_bonus","tokens_supporter","nukes","arenaCoins","ladderProgress","lastLadderProgress","overallRank",
        "lastBattleResult","lastGoldGained","lastXPGained","lastNukesGained","lastArenaCoinsGained"];
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function clock():Object {return LocalTitanTicketBridge.clockAt(Math.floor(new Date().time/1000));}
    private static function clanID(dm:Object):String {
        if(!dm||!dm.myProfile||!dm.guestSharedObject||!dm.guestSharedObject.data||dm.myProfile.clanID!==0)return null;
        var c:Object=dm.guestSharedObject.data.mechLocalClan;
        return LocalClanPanel.validState(c)?"local:"+String(c.createdAt):null;
    }
    private static function localIdle(dm:Object):Boolean {
        return ENABLED&&dm&&dm.myProfile&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&(dm.gameType===1||dm.gameType===2)&&
            !session&&!LocalArenaMatch.active&&!LocalArenaReplay.isPlaying()&&!screens().isBattleOpened()&&dm.raidData&&
            !dm.raidData.isRaidInProgress()&&!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()&&
            dm.myProfile.missionID===0&&dm.guestSharedObject&&dm.guestSharedObject.data.profile&&
            dm.guestSharedObject.data.profile.missionID===0&&dm.guestSharedObject.data.profile.mission_layout==="";
    }
    private static function stateAt(dm:Object,id:String,t:Object):Object {
        if(!id||!LocalTitanAttemptLedger.clockOK(t))return null;
        var root:Object=dm.guestSharedObject.data,s:Object=root[KEY];
        if(!root.hasOwnProperty(KEY))return LocalTitanAttemptLedger.create(id,t);
        // Preview performs only a detached recovery projection. A reservation
        // commits any cold-abandoned attempt with the next new attempt.
        return LocalTitanAttemptLedger.recover(s,id,t);
    }
    public static function preview(dm:Object):Object {
        if(!ENABLED||session)return null;
        try {
            var id:String=clanID(dm),t:Object=clock(),s:Object=stateAt(dm,id,t);
            if(!s)return null;
            var tickets:int=LocalTitanTicketBridge.balance(dm),p:Object=OfflineTitanBoss.preview();
            return {boss:p,hp:s.hp,totalDamage:s.damage,tickets:tickets,day:t.phase,used:s.used,
                available:localIdle(dm)&&t.phase<=2&&s.hp>0&&s.used<OfflineTitanBoss.MAX_DAILY&&tickets===OfflineTitanBoss.TICKETS&&OfflineTitanBoss.validateCatalog(dm)};
        }catch(e:Error){return null;}
        return null;
    }
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function snapshot(dm:Object):Object {
        var p:Object=dm.myProfile,out:Object={};
        for(var i:int=0;i<FIELDS.length;i++)try{out[FIELDS[i]]=p[FIELDS[i]];}catch(fieldError:Error){}
        return {fields:out,packages:p.freePackages.concat(),clanBossData:p.clanBossData,clanDamage:p.clan_bossDamageDealtInLastBattle,
            type:dm.battleType,subType:dm.battleSubType,team:dm.battleMechsPerPlayer,
            rawProfile:JSON.stringify(dm.guestSharedObject.data.profile),rawItems:JSON.stringify(dm.guestSharedObject.data.items),
            tickets:JSON.stringify(dm.guestSharedObject.data.mechLocalTitanTicketProgress)};
    }
    private static function restoreProfile(dm:Object,all:Boolean=false):void {
        if(!session||session.owner!==dm||dm.myProfile!==session.profile)return;
        var p:Object=dm.myProfile,s:Object=session.snapshot;
        for(var key:String in s.fields)try{p[key]=s.fields[key];}catch(fieldError:Error){}
        p.freePackages=s.packages.concat();
        p.updateWinsTotal();
        if(all){p.clanBossData=s.clanBossData;p.clan_bossDamageDealtInLastBattle=s.clanDamage;
            dm.battleType=s.type;dm.battleSubType=s.subType;dm.battleMechsPerPlayer=s.team;}
    }
    private static function rawSame(dm:Object):Boolean {
        return session&&session.owner===dm&&session.profile===dm.myProfile&&
            JSON.stringify(dm.guestSharedObject.data.profile)===session.snapshot.rawProfile&&
            JSON.stringify(dm.guestSharedObject.data.items)===session.snapshot.rawItems&&
            JSON.stringify(dm.guestSharedObject.data.mechLocalTitanTicketProgress)===session.snapshot.tickets;
    }
    private static function save(dm:Object,old:*,next:Object):void {
        var root:Object=dm.guestSharedObject.data,had:Boolean=root.hasOwnProperty(KEY),prior:*=root[KEY];
        need(rawSame(dm)&&prior===old&&LocalTitanAttemptLedger.valid(next),"Titan save ownership changed");
        try {
            root[KEY]=next;
            need(dm.guestSharedObject.flush()==="flushed"&&root[KEY]===next&&rawSame(dm),"Titan save unavailable");
        }catch(e:Error){
            if(had)root[KEY]=prior;else delete root[KEY];
            try{dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
    }
    public static function owns(dm:Object):Boolean {
        return ENABLED&&session&&session.owner===dm&&session.profile===dm.myProfile&&dm.gameType===2&&
            dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.player2PlayerID==dm.LOCAL_OPPONENT_ID&&
            dm.battleType==="clanBoss"&&dm.battleSubType==="clanBoss"&&dm.battleMechsPerPlayer===1;
    }
    // Called at the existing pre-native raw guest-save guard. No ordinary
    // profile write may persist temporary Titan counters/profile projection.
    public static function beforeNativeSave(dm:Object):Boolean {
        return Boolean(ENABLED&&session&&session.owner===dm&&session.profile===dm.myProfile);
    }
    // Dedicated scoped native BMPlayerProfile.clanBossHP getter override.
    // Do not fake a clanID just to make the original getter return local HP.
    public static function startingHP(profile:Object):Object {
        return session&&session.profile===profile&&owns(session.owner)&&
            (session.phase==="starting"||session.phase==="battle")?session.startHP:null;
    }
    public static function opponent(dm:Object,pid:Number,slot:int):Boolean {
        if(!session||session.owner!==dm)return false;
        need(owns(dm)&&session.phase==="starting"&&pid==dm.LOCAL_OPPONENT_ID&&slot===1&&OfflineTitanBoss.validateCatalog(dm),"Foreign Titan opponent");
        if(session.prepared)return true;
        var inv:Object={},counter:String="player"+pid+"playerItemIDCounter",old:Number=dm[counter];
        try {
            dm[counter]=1;
            var rows:Array=OfflineTitanBoss.parts();
            for(var i:int=0;i<rows.length;i++){
                var p:Array=rows[i];dm.addInventoryItem(pid,inv,p[0],1,p[1],p[2],21,0);
            }
            dm["playerData"+pid+"Inventory"]=inv;
            dm.computerDifficultyMultiplier=1;session.prepared=true;
            return true;
        }catch(e:Error){dm[counter]=old;throw e;}
        return false;
    }
    public static function launch(view:Object):Boolean {
        var dm:Object=data(),sm:Object=screens(),t:Object=clock(),id:String=clanID(dm);
        if(!localIdle(dm)||!view||!view.parent||view!==sm.screenMainMenu||!id)return false;
        try {
            var blocked:String=dm.myPlayerData.isBlockedFromPlayingInCompetitveBattles(1);
            if(blocked){sm.screenConfirmation.displayQuestionOrNotification(blocked);return false;}
            need(dm.areMechsReadyForBattle(1)&&dm.mechIsOverWeight([1])===0,"Prepare a legal first mech");
            need(OfflineTitanBoss.validateCatalog(dm),"Original Titan enemy catalog unavailable");
            var root:Object=dm.guestSharedObject.data,old:*=root[KEY],s:Object=stateAt(dm,id,t);
            var proposed:Object=LocalTitanAttemptLedger.reserve(s,id,t,LocalTitanTicketBridge.balance(dm));
            need(proposed!=null,"Local Titan requires 3,000 tickets and an unused active-day attempt");
            session={owner:dm,profile:dm.myProfile,snapshot:snapshot(dm),clan:id,attempt:proposed.serial,
                startHP:proposed.hp,phase:"reserved",prepared:false,view:view,vs:null};
            save(dm,old,proposed);
            var nonce:int=session.attempt;
            dm.myProfile.initClanBossData(OfflineTitanBoss.preview());
            session.phase="starting";
            dm.userAutopilot=false;dm.setGeneralSpeedRatioAsNormal(false);
            // The guest engine is type1/2, so the exact native initializer
            // selects TUTORIAL_PVE and invokes native phase2 locally (no socket).
            dm.startBattleVSComputer("clanBoss","clanBoss",-1,-1,-1,function(ok:Boolean):void {
                if(!session||session.attempt!==nonce||session.phase!=="starting")return;
                try {
                    need(ok&&owns(dm)&&session.prepared&&rawSame(dm),"Native Titan preparation failed");
                    restoreProfile(dm);
                    sm.addScreen("screenVS",true,null,[false]);session.vs=sm.screenVS;
                    var vs:Object=session.vs;
                    vs.addStartPVEBattleFunction(function():void {
                        if(!session||session.attempt!==nonce||session.phase!=="starting"||session.vs!==vs)return;
                        try{
                            var current:Object=root[KEY],started:Object=LocalTitanAttemptLedger.start(current,id,clock(),nonce);
                            need(started!=null,"Titan day changed before combat");
                            save(dm,current,started);session.phase="battle";
                            if(sm.isScreenOpened("screenMainMenu"))sm.removeScreen("screenMainMenu");
                            if(sm.isScreenOpened("screenTopBar"))sm.removeScreen("screenTopBar");
                            sm.addBattleScreens();
                        }catch(e:Error){failLaunch(dm,e.message);}
                    });
                    vs.activateScreen();
                    vs.battleStarted(dm.playersData[dm.LOCAL_OPPONENT_ID].mechStructures[1]);
                    setTimeout(function():void{
                        if(session&&session.attempt===nonce&&session.phase==="starting")failLaunch(dm,"Native Titan VS timed out");
                    },25000);
                }catch(e:Error){failLaunch(dm,e.message);}
            },false,0);
            if(session&&session.attempt===nonce)restoreProfile(dm);
            return true;
        }catch(e:Error){
            if(session&&session.owner===dm)failLaunch(dm,e.message);
            else sm.screenConfirmation.displayCustomMessage(e.message);
            return false;
        }
        return false;
    }
    private static function failLaunch(dm:Object,reason:String):void {
        if(!session||session.owner!==dm)return;
        var sm:Object=screens(),root:Object=dm.guestSharedObject.data,s:Object=root[KEY],t:Object=clock(),n:Object;
        try{
            if(s&&s.active&&s.active.id===session.attempt){
                // Refund only a native preparation failure before combat
                // began, never an actual started/interrupted attempt.
                n=s.active.stage==="reserved"?LocalTitanAttemptLedger.cancelLaunch(s,session.clan,t,session.attempt):
                    LocalTitanAttemptLedger.finish(s,session.clan,t,session.attempt,"unverified");
                if(n)save(dm,s,n);
            }
        }catch(e:Error){trace("Titan launch recovery",e.message);}
        if(sm.isBattleOpened()){
            session.phase="settled";
            try{sm.screenBattle.closeScreen();}catch(closeError:Error){}
        }else{
            if(session.vs&&sm.screenVS===session.vs)try{sm.removeScreen("screenVS");}catch(vsError:Error){}
            restoreProfile(dm,true);session=null;
            dm.setGameTypeAndPlayers(1,0,"local Titan launch recovery");
            sm.screenTransitionsManager.mainMenu(true);
        }
        sm.screenConfirmation.displayCustomMessage("Local Titan: "+reason);
    }
    public static function showQuit():void {
        if(owns(data())&&session.phase==="battle")try{screens().screenBattleInterfaceTop.btnQuit.visible=true;}catch(e:Error){}
    }
    public static function terminal(dm:Object,screen:Object,result:String,report:Object):Boolean {
        if(!session||session.owner!==dm)return false;
        // Never allow native regular PvE rewards to fall through on a
        // duplicate, failed or unexpected owned Titan callback.
        if(session.phase==="settled")return true;
        try{
            need(owns(dm)&&session.phase==="battle"&&screen===screens().screenBattle,"Foreign Titan result");
            var s:Object=dm.guestSharedObject.data[KEY],t:Object=clock();
            need(s&&s.active&&s.active.id===session.attempt,"Titan attempt not reserved");
            var evidence:Object=null,kind:String="unverified";
            if(result==="playerQuit")kind="quit";
            else {
                var live:Object=screen.getBattleTurnData();
                if(live)evidence=LocalTitanBattleProof.observe(report,session.startHP,Number(live.get_HP(2,1)),result);
                if(evidence)kind=evidence.result;
            }
            var n:Object=LocalTitanAttemptLedger.finish(s,session.clan,t,session.attempt,kind,evidence?Number(evidence.endHP):NaN);
            need(n!=null,"Titan terminal proof rejected");
            restoreProfile(dm);save(dm,s,n);session.phase="settled";session.result=n.last;
            var sm:Object=screens();
            if(result==="playerQuit"){
                var nonce:int=session.attempt;
                setTimeout(function():void{if(session&&session.attempt===nonce&&session.phase==="settled")screen.closeScreen();},0);
                return true;
            }
            // Native Titan result card uses the captured owner damage field.
            // clanID is still zero, so native real-player leaderboard is
            // empty. No rewards passed to native settlement; restore the
            // ordinary native battle counter mutations immediately.
            dm.myProfile.clan_bossDamageDealtInLastBattle=n.last.damage;
            screen.finishBattleVSComputerSuccess(0,0,0,0,null,dm.myProfile.ladderProgress,null);
            restoreProfile(dm);
            try{
                var resultScreen:Object=sm.screenBattleResult;
                if(resultScreen){
                    resultScreen.mcTitle.text="LOCAL TITAN";
                    resultScreen.mcTotalDamage.text="TOTAL LOCAL DAMAGE: "+String(n.damage);
                    resultScreen.txtTopDamageDealers.visible=false;
                    resultScreen.mcTileListHolder.visible=false;
                    if(n.last.result!=="win"&&n.last.result!=="loss")resultScreen.mcDamage.text="Unverified / expired damage: 0";
                }
            }catch(ui:Error){trace("Titan result presentation",ui.message);}
            return true;
        }catch(e:Error){
            trace("Local Titan terminal held",e.message);
            // No fallback into native currency settlement. If storage is
            // unavailable, cold recovery abandons the reserved attempt.
            try{restoreProfile(dm);if(session.phase==="settled"){screen.closeScreen();}else screens().screenConfirmation.displayCustomMessage("Titan result not saved. Restart to recover the attempt.");}catch(uiError:Error){}
        }
        return true;
    }
    public static function surrender(screen:Object):Boolean {
        if(!session||session.owner!==data())return false;
        return terminal(data(),screen,"playerQuit",null);
    }
    public static function returnLobby(dm:Object):Boolean {
        if(!session||session.owner!==dm)return false;
        if(session.phase!=="settled")try{
            var prior:Object=dm.guestSharedObject.data[KEY],next:Object=LocalTitanAttemptLedger.recover(prior,session.clan,clock());
            if(next)save(dm,prior,next);
        }catch(e:Error){trace("Titan interrupted recovery",e.message);}
        restoreProfile(dm,true);session=null;
        dm.userAutopilot=false;dm.setGeneralSpeedRatioAsNormal(false);
        screens().screenTransitionsManager.mainMenu(true);
        return true;
    }
}
}