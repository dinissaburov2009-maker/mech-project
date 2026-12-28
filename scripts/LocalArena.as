package {
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.Shape;
import flash.display.MovieClip;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;
import flash.utils.getTimer;
import flash.utils.Dictionary;

// Offline-only arena prototype. No official lobby or player records.
public class LocalArena {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static function data():Object { return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(); }
    private static function screens():Object { return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance(); }
    public static function stockText(key:String):String {
        var language:Object=Object(getDefinitionByName(PKG+"BMLanguageManager")).getInstance();
        return String(language.getText(key));
    }
    private static function escapeHTML(value:String):String {
        return value.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
    }
    // Original winning-wall template: completed guest matches plus at most
    // two committed representative LOCAL league results. No native replay or
    // real-player claim is made for those background pair settlements.
    private static var winningWallScreen:Object,winningWallState:Object,winningWallKey:String="";
    private static function wallLine(dm:Object,template:String,player1:String,player2:String):String {
        var line:String=dm.replaceStringInText(template,"%PLAYER1%","<FONT COLOR='#FF9900'>"+escapeHTML(player1)+"</FONT>");
        line=dm.replaceStringInText(line,"%PLAYER2%","<FONT COLOR='#FF9900'>"+escapeHTML(player2)+"</FONT>");
        return line+(/<br\s*\/?\s*>$/i.test(line)?"":"<BR>");
    }
    private static function winningWall(screen:Object,dm:Object,state:Object,force:Boolean=false):void {
        if(!screen||!dm||!state||state.pending||LocalArenaMatch.active)return;
        var now:Number=new Date().time,key:String=String(Math.floor(now/3600000))+":"+state.sequence+":"+(state.population?String(state.population.day):"");
        if(!force&&winningWallScreen===screen&&winningWallState===state&&winningWallKey==key)return;
        screen.txtWinningWall.text="";
        var template:String=stockText("multiplayerChat_winningWallMessage"), history:String="";
        var own:String=String(dm.myProfile.playerName);
        if(template.indexOf("%PLAYER1%")>=0&&template.indexOf("%PLAYER2%")>=0&&own.length){
            var ambient:Array=LocalArenaPopulation.ambientPairs(state,now),guests:Array=[];
            var limit:int=5-ambient.length;
            // Keep at least the three newest completed guest results; skip
            // aborted/no-op rows and never change or reclassify their ledger.
            if(state.history is Array)for(var i:int=state.history.length-1;i>=0&&guests.length<limit;i--){
                var h:Object=state.history[i];
                if(!h||!h.opponent||(h.result!="win"&&h.result!="loss"))continue;
                guests.unshift(h);
            }
            for(i=0;i<ambient.length;i++){
                var pair:Object=ambient[i];
                if(i==0)history+="<FONT COLOR='#AAAAAA'>Local league (simulated): </FONT>";
                history+=wallLine(dm,template,LocalArenaLeague.displayNick("BOT: "+pair.winner),LocalArenaLeague.displayNick("BOT: "+pair.loser));
            }
            for each(h in guests){
                var bot:String=LocalArenaLeague.displayNick(String(h.opponent));
                history+=wallLine(dm,template,h.result=="win"?own:bot,h.result=="win"?bot:own);
            }
        }
        screen.txtWinningWall.visible=true;
        if(history)screen.addWinningWallMessage(history);
        else if(dm.runAsMobile)screen.createWinningWallMobileBitmap();
        winningWallScreen=screen;winningWallState=state;winningWallKey=key;
    }
    public static var status:String="arena lab";
    private static const laidOut:Dictionary=new Dictionary(true);
    public static function fresh():Object {
        return {version:1,progress:1,wins:0,losses:0,streak:0,sequence:0,pending:0,history:[],topFormat:LocalArenaSeason.defaultTopFormat()};
    }
    public static function reserve(s:Object):uint {
        // Preserve the saved high-water mark; an invalid/wrapped sequence
        // cannot own a native result or accidentally recycle an older match ID.
        if(!s||s.pending!==0||!(s.sequence is Number)||!isFinite(Number(s.sequence))||
           Number(s.sequence)!=Math.floor(Number(s.sequence))||Number(s.sequence)<0||Number(s.sequence)>=4294967295||
           !(s.history is Array))return 0;
        if(s.history.length&&(!lastHistoryIDValid(s,Number(s.sequence))))return 0;
        delete s.pendingOpening;s.pending=++s.sequence;return s.pending;
    }
    public static function chooseStarter(ownRank:int,rivalRank:int,tieRoll:Number):int {
        if(ownRank<1||ownRank>25||rivalRank<1||rivalRank>25)return 0;
        if(ownRank!=rivalRank)return ownRank>rivalRank?1:2;
        if(!isFinite(tieRoll)||tieRoll<0||tieRoll>=1)return 0;
        return tieRoll<0.5?1:2;
    }
    public static function openingFor(s:Object,id:uint):int {
        if(!s||!id||s.pending!==id||s.sequence!==id)return 0;
        var o:Object=s.pendingOpening;
        if(!o||o.id!==id||(o.startingPlayer!==1&&o.startingPlayer!==2)||
           !(o.ownRank is Number)||!(o.rivalRank is Number)||
           o.ownRank!=Math.floor(o.ownRank)||o.rivalRank!=Math.floor(o.rivalRank)||
           o.ownRank<1||o.ownRank>25||o.rivalRank<1||o.rivalRank>25)return 0;
        var side:int=chooseStarter(int(o.ownRank),int(o.rivalRank),o.startingPlayer==1?0:0.5);
        return side==o.startingPlayer?side:0;
    }
    public static function stageOpening(s:Object,id:uint,ownRank:int,rivalRank:int,tieRoll:Number):int {
        if(!s||!id||s.pending!==id||s.sequence!==id)return 0;
        if(s.hasOwnProperty("pendingOpening"))return openingFor(s,id);
        var side:int=chooseStarter(ownRank,rivalRank,tieRoll);
        if(side)s.pendingOpening={id:id,startingPlayer:side,ownRank:ownRank,rivalRank:rivalRank};
        return side;
    }
    private static function lastHistoryIDValid(s:Object,limit:Number):Boolean {
        var row:Object=s.history[s.history.length-1];
        return Boolean(row&&row.id is Number&&isFinite(Number(row.id))&&Number(row.id)==Math.floor(Number(row.id))&&Number(row.id)>=1&&Number(row.id)<=limit);
    }
    public static function settle(s:Object,id:uint,result:String,eligible:Boolean=true,completedAt:Number=NaN,playedFormat:int=0):Boolean {
        if(!s || !id || s.pending!=id || ["win","loss","cancel"].indexOf(result)<0 || (result=="win"&&!eligible)) return false;
        if(result!="cancel"){
            // A stale/duplicate native callback cannot reuse a committed ID,
            // even if an interrupted or malformed reservation says otherwise.
            if(s.sequence!==id||!(s.history is Array)||(s.history.length&&!lastHistoryIDValid(s,Number(id)-1)))return false;
            if(isNaN(completedAt))completedAt=new Date().time;
            if(!isFinite(completedAt)||completedAt<0||completedAt>8640000000000000)return false;
        }
        var starter:int=openingFor(s,id);
        delete s.pendingOpening;s.pending=0;
        if(result=="cancel") return true;
        // A battle begun before a weekly boundary still played its reserved
        // format. Rollover is attributed to completion time, not match start.
        var protectionFormat:int=(playedFormat==1||playedFormat==2||playedFormat==3)?playedFormat:formatOf(s);
        LocalArenaSeason.observe(s,completedAt);
        if(result=="win") { if(eligible)LocalDailyQuests.recordRankedWin(s,completedAt);s.wins++;s.streak=Math.max(0,s.streak)+1; }
        else { s.losses++;s.streak=Math.min(0,s.streak)-1; }
        s.progress=progressAfter(int(s.progress),int(s.streak),result=="win",protectionFormat);
        LocalArenaSeason.observe(s,completedAt,eligible);
        var historyRow:Object={id:id,result:result,progress:s.progress,format:protectionFormat,at:Math.floor(completedAt/1000)};
        if(starter)historyRow.startingPlayer=starter;
        s.history.push(historyRow);
        if(s.history.length>50) s.history.shift();
        return true;
    }
    // Community-corroborated local ladder policy (not a captured server API).
    // Native status screen already animates exact multi-star differences.
    public static function progressAfter(before:int,streak:int,won:Boolean,format:int):int {
        var dm:Object=data(),rank:int=dm.getLadderRankByProgress(before);
        if(won)return Math.min(125,before+(streak>=3?2:1));
        if(rank>=20)return before; // protected beginner league, loss still counts
        if(rank<=5&&format!=2)return Math.max(dm.getLadderProgressBaseByRank(5),before-1);
        return Math.max(1,before-1);
    }
    private static function formatOf(s:Object):int {return s&&(s.topFormat==1||s.topFormat==2||s.topFormat==3)?int(s.topFormat):LocalArenaSeason.defaultTopFormat();}
    private static function getState(dm:Object):Object {
        var root:Object=dm.guestSharedObject.data;
        var s:Object=root.mechLocalArena;
        if(!s || s.version!=1) { s=fresh();root.mechLocalArena=s; }
        if(s.topFormat!=1 && s.topFormat!=2 && s.topFormat!=3)s.topFormat=LocalArenaSeason.defaultTopFormat();
        if(s.pending && !LocalArenaMatch.active) { delete s.pendingOpening;s.pending=0; } // restart cancels incomplete matches
        if(dm.guestSharedObject.flush()!="flushed") throw Error("Arena storage unavailable");
        return s;
    }
    private static function hide(screen:Object,key:String):void {
        try {
            var v:Object=screen[key];
            if(v) {
                if(v.hasOwnProperty("disableMe")) v.disableMe();
                v.visible=false;
            }
        } catch(e:Error) {}
    }
    // Native forced-mode Arena layout from capture: reward row (+21 px)
    // and mode subtitle (+13 px). Do not advertise 2v2 or 3v3 before the
    // local battle engine supports them, even at their original unlock rank.
    private static function nativeLayout(screen:Object):void {
        if(laidOut[screen])return;
        laidOut[screen]=true;
        screen.btnSearchForBattle.y+=21;
        screen.btnSearchForBattle_withMechsPerBattle.y+=34;
        screen.btnChangeMechsOrder.y+=34;
        screen.btnMechBuilds.y+=34;
        screen.mcTopRanksInfoButton.y+=21;
        screen.btn1V1.y+=18;screen.btn2V2.y+=18;screen.btn3V3.y+=18;
        screen.winningRewardPredicationDisplay.y+=13;
    }
    private static var dailyRowScreen:Object;
    private static var dailyRowKey:String="";
    private static var lastDailyCheck:int=-10000;
    // Native frame callback checks the local clock at most once a second.
    // This also handles a midnight rollover while unused high wins remain.
    public static function refreshDailyLobby(screen:Object):void {
        if(!screen||!screen.parent)return;
        var now:int=getTimer();
        if(dailyRowScreen===screen&&now-lastDailyCheck<1000&&now>=lastDailyCheck)return;
        lastDailyCheck=now;
        try{
            var s:Object=LocalArenaEconomy.dailyState(data());
            if(!s)return;
            LocalArenaLeague.refreshPopulationLobby(screen,data(),s);
            LocalArenaSeason.refreshLobby(screen);
            winningWall(screen,data(),s);
            var key:String=s.coinDay+":"+LocalArenaEconomy.remainingWins(s)+":"+s.progress+":"+formatOf(s);
            if(dailyRowScreen!==screen||dailyRowKey!=key){refreshFormat(screen,data(),s);rewardRow(screen,s);}
        }catch(e:Error){trace("Local arena daily row",e.message);}
    }
    private static function rewardRow(screen:Object,state:Object):void {
        var row:Object=screen.winningRewardPredicationDisplay;
        row.visible=true;row.mouseEnabled=false;row.mouseChildren=false;
        var remaining:uint=LocalArenaEconomy.remainingWins(state);
        var high:Boolean=remaining>0;
        dailyRowScreen=screen;dailyRowKey=state.coinDay+":"+remaining+":"+state.progress+":"+formatOf(state);
        var rank:int=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance().getLadderRankByProgress(state.progress);
        row.mcReward3.visible=false;
        // Original timeline contains the native MIX sprite and plus glyph.
        var bonus:DisplayObject=null;
        for(var i:int=0;i<row.numChildren;i++){
            var child:DisplayObject=row.getChildAt(i);
            if(child is MovieClip && Math.abs(child.x-158.15)<0.1 && Math.abs(child.y-50.65)<0.1){bonus=child;break;}
        }
        if(!bonus)throw Error("Native reward timeline changed");
        bonus.visible=high;
        var cover:Shape=row.getChildByName("localCoinOnlyCover") as Shape;
        if(!cover){
            cover=new Shape();cover.name="localCoinOnlyCover";
            cover.graphics.beginFill(0x0C2D42);
            cover.graphics.drawRect(98,22,28,38);cover.graphics.endFill();
            row.addChildAt(cover,1);
        }
        cover.visible=!high;
        row.mcTimer.visible=!high;
        row.mcCounter.visible=high;
        row.mcReward1.visible=high;
        row.mcReward2.visible=high;
        if(!high){
            // Capture the exhausted cycle deadline once. Calling init() from
            // the timer provider would restart at 24h and never reach zero.
            var deadline:Number=LocalArenaEconomy.cycleDeadline(state);
            row.mcTimer.initialize(function():Number{return LocalArenaEconomy.secondsUntilDeadline(deadline);},
                function():void {refreshDailyLobby(screen);},0);
            row.mcTimer.setTitle(stockText("multiplayerLadder_betterRewardsIn"));
            return;
        }
        row.mcReward1.setIconByType(high?"arenaCoins":"gold");
        var premium:Boolean=LocalArenaEconomy.premiumActive();
        row.mcReward1.text=String(high?LocalArenaEconomy.nextCoins(state,rank,premium):LocalArenaEconomy.premiumAmount(LocalArenaEconomy.winGold(state,rank),true,premium));
        row.mcReward2.setIconByType("gold");
        row.mcReward2.text=String(LocalArenaEconomy.premiumAmount(LocalArenaEconomy.winGold(state,rank),true,premium));
        row.mcCounter.text=String(remaining);
    }
    // Only the actual supported buttons are unlocked during a local search.
    public static function setSearching(screen:Object,search:Boolean):void {
        if(!screen||!screen.parent)return;
        for each(var key:String in ["btnSearchForBattle_withMechsPerBattle","btnBack","btnChangeMechsOrder","btnLeague","btnShop","btnReplays","btnChatRoom"]){
            var b:Object=screen[key];
            if(b) {if(search)b.disableMe();else b.enableMe();}
        }
    }
    // Original top ranks rotate formats weekly. The one captured server
    // format is 2v2; retain that original setting as evidence and use a
    // separate persisted local top-rank format, anchored to the observed 2v2 week.
    // Local weekly format rotates 3→2→1 and never asserts a live server state.
    public static function localTopFormat(dm:Object):int {
        var s:Object=dm.guestSharedObject.data.mechLocalArena;
        return formatOf(s);
    }
    // Local configuration entry for a future Admin control; no new lobby
    // controls or fabricated live-season setting in this mechanics stage.
    public static function setLocalTopFormat(dm:Object,format:int):Boolean {
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||LocalArenaMatch.active||(format!=1&&format!=2&&format!=3))return false;
        var s:Object=getState(dm);s.topFormat=format;
        if(dm.guestSharedObject.flush()!="flushed")throw Error("Arena storage unavailable");
        return true;
    }
    // Explicit ADMIN-only local rank jump. No win, reward, streak or inventory
    // changes; both display baselines are synchronized so no fake win ceremony.
    public static function localRank(dm:Object):int {return dm.getLadderRankByProgress(getState(dm).progress);}
    public static function setLocalRank(dm:Object,rank:int):Boolean {
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||LocalArenaMatch.active||screens().isBattleOpened()||rank<1||rank>25)return false;
        if(!(dm.rankPerLadderProgressList is Array)||dm.rankPerLadderProgressList.length!=126)return false;
        var target:uint=dm.getLadderProgressBaseByRank(rank);
        if(target<1||target>125||dm.getLadderRankByProgress(target)!=rank)return false;
        var s:Object=getState(dm),p:Object=dm.myProfile;
        var old:int=s.progress, before:Number=p.ladderProgress, last:Number=p.lastLadderProgress;
        s.progress=target;p.ladderProgress=target;p.lastLadderProgress=target;
        try {
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Arena rank storage unavailable");
            return true;
        }catch(e:Error){
            s.progress=old;p.ladderProgress=before;p.lastLadderProgress=last;
            try{dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
        return false;
    }
    // Admin-only, in-memory local format selection. No mutation of the
    // normal season format or persistent profile, and no unlock bypass.
    private static var testFormat:int=0;
    private static var testFormatOwner:Object=null;
    public static function adminFormat(dm:Object):int {
        return dm&&dm.myProfile&&dm.myProfile===testFormatOwner&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            (dm.gameType==1||dm.gameType==2)?testFormat:0;
    }
    public static function setAdminFormat(dm:Object,format:int):Boolean {
        if(!dm||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||(dm.gameType!=1&&dm.gameType!=2)||
           LocalArenaMatch.active||screens().isBattleOpened()||format<0||format>3||
           (format>0&&firstUnavailable(dm,format)>0))return false;
        testFormatOwner=dm.myProfile;testFormat=format;return true;
    }
    public static function teamForRank(dm:Object,progress:int):int {
        var manualFormat:int=adminFormat(dm);
        if(manualFormat>0)return manualFormat;
        var rank:int=dm.getLadderRankByProgress(progress);
        var transition:int=dm.get1v1to2v2TransitionRank();
        if(rank<=dm.getTopRankBattlesMinimumRank())return localTopFormat(dm);
        return transition>0 && rank<=transition?2:1;
    }
    public static function unlocked(dm:Object):int {
        return int(Object(getDefinitionByName("net.battleMechsMulti.mobiles.unlockedMechSlotsResolver.BMUnlockedMechSlotsResolver")).getNumberOfMechsUnlocked());
    }
    public static function pairReady(dm:Object):Boolean {
        return unlocked(dm)>=2 && dm.isMechReadyForBattle(2,dm.player1PlayerID);
    }
    public static function firstUnavailable(dm:Object,count:int):int {
        var n:int=unlocked(dm);
        for(var slot:int=1;slot<=count;slot++)
            if(slot>n||!dm.isMechReadyForBattle(slot,dm.player1PlayerID))return slot;
        return 0;
    }
    private static function refreshFormat(screen:Object,dm:Object,state:Object):void {
        var team:int=teamForRank(dm,state.progress);
        screen.btnSearchForBattle_withMechsPerBattle.visible=true;
        var mode:String=team==3?"3 VS 3":team==2?"2 VS 2":"1 VS 1";
        var top:Boolean=dm.getLadderRankByProgress(state.progress)<=dm.getTopRankBattlesMinimumRank();
        var fight:Object=screen.btnSearchForBattle_withMechsPerBattle;
        fight.mcBattleTypeBackground.gotoAndStop(top?"topRanks":"default");
        fight.subText=top?"":(adminFormat(dm)>0?"Local test: ":"")+mode;
        fight.txtTopRanksSubTitle.htmlText=top?(adminFormat(dm)>0?"Local test:<BR>":"Top ranks:<BR>")+mode:"";
        screen.mcTopRanksInfoButton.visible=top;
        screen.mcTopRanksInfoButton.removeEventListener(MouseEvent.CLICK,topInfo);
        if(top)screen.mcTopRanksInfoButton.addEventListener(MouseEvent.CLICK,topInfo,false,0,true);
    }
    private static function topInfo(e:MouseEvent):void {
        if(LocalArenaMatch.active)return;
        var dm:Object=data();
        screens().screenConfirmation.displayCustomMessage(adminFormat(dm)>0?"Local test format. Regular local rank and rewards; reset in ADMIN to AUTO.":"Competitive Seasons<BR>Top ranks use local "+localTopFormat(dm)+" VS "+localTopFormat(dm)+". Local weekly ledger only; no online reset.");
    }
    // With no eligible captured active offer, the stock lobby instead uses
    // its original SuperMechs TV artwork. Keep only the authored inactive
    // frame: no replay thumbnails, external links, ad price or countdown.
    private static function inactiveBottomArt(screen:Object):void {
        if(screen.getChildByName("localInactiveSMTV"))return;
        try{
            var assets:Object=Object(getDefinitionByName(PKG+"BMExternalAssetsManager")).getInstance();
            var art:MovieClip=assets.getAsset("general","newInterfaceSMTV2",0,0,false,false) as MovieClip;
            if(!art)return;
            art.name="localInactiveSMTV";art.mouseEnabled=false;art.mouseChildren=false;
            art.x=screen.mcSizer_SMTV.x;art.y=screen.mcSizer_SMTV.y;
            art.width=screen.mcSizer_SMTV.width;art.height=screen.mcSizer_SMTV.height;
            if(art.mcMouseEffect)art.mcMouseEffect.alpha=0;
            if(art.mcHitAreaGeneral)art.mcHitAreaGeneral.visible=false;
            if(art.mcScreens)art.mcScreens.gotoAndStop("vsBattles");
            if(art.mcMechsHolder)art.mcMechsHolder.visible=false;
            screen.addChild(art);
        }catch(e:Error){}
    }
    public static function enter(screen:Object):void {
        try {
            var dm:Object=data();
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID) throw Error("Local guest required");
            // The native getter returns 25 when its table is absent, so
            // checking only rank(1) silently accepted a missing table.
            if(!(dm.rankPerLadderProgressList is Array)||dm.rankPerLadderProgressList.length!=126||
                dm.getLadderRankByProgress(1)!=25||dm.getLadderRankByProgress(36)!=15||
                dm.getLadderRankByProgress(91)!=5||dm.getLadderRankByProgress(125)!=1||
                dm.getLadderProgressBaseByRank(15)!=36||dm.getLadderProgressBaseByRank(5)!=91||
                dm.getLadderProgressMaxByRank(15)!=40||dm.get1v1to2v2TransitionRank()!=15||
                dm.getTopRankBattlesMinimumRank()!=5||dm.getTopRankBattlesMechsPerPlayer()!=2)
                throw Error("Original rank table unavailable");
            var state:Object=getState(dm);
            LocalArenaSeason.refreshLobby(screen); // reconcile the weekly format before display
            LocalArenaEconomy.sync(dm);
            var team:int=teamForRank(dm,state.progress);
            dm.myProfile.lastSelectedMechsPerBattle=team;
            dm.myProfile.ladderProgress=state.progress;
            dm.myProfile.lastLadderProgress=state.progress;
            try {screen.enterMultiplayerLobbySuccess();}catch(buttonError:Error) {}
            var sm:Object=screens();
            nativeLayout(screen);
            // Capture uses forced rank mode; hide selectors, just as native
            // refreshMechsPerBattleButtons does. Native rank-gated 1v1/2v2/local top format.
            for each(var key:String in ["btnClan","btnKinShop","mcKinBetPanel","mcKinClaimPanel","mcChatAlertsHolder","mcChatAlertBorderTop","mcChatAlertBorderBottom","btnMechBuilds","btnSearchForBattle","btn1V1","btn2V2","btn3V3"])
                hide(screen,key);
            refreshFormat(screen,dm,state);
            // Stock CHAT opens its original read-only offline screen.
            // Private ghost exchange is available via the ADMIN resources tab.
            screen.btnChatRoom.visible=true;screen.btnChatRoom.text=stockText("multiplayerLadder_chat");
            screen.btnChatRoom.enableMe();screen.btnChatRoom.mouseEnabled=true;
            screen.btnChangeMechsOrder.visible=unlocked(dm)>=2;
            if(!screen.btnChangeMechsOrder.visible)screen.btnChangeMechsOrder.disableMe();
            // The original refreshScreen has already localized LEAGUE/SHOP.
            screen.btnLeague.visible=true;
            screen.btnShop.visible=true;
            // Original Replay list opens even when it is empty; it contains
            // only genuine validated local recordings, never legacy/fake rows.
            screen.btnReplays.visible=true;screen.btnReplays.enableMe();
            screen.btnReplays.alpha=1;screen.btnReplays.mouseEnabled=true;
            try {screen.mcArenaShopReminder.visible=dm.playerSkillsManager.canPlayerBuyHighestLevelAvailableSkill();}catch(skillError:Error) {hide(screen,"mcArenaShopReminder");}
            setSearching(screen,LocalArenaMatch.active);
            if(!screen.btnChangeMechsOrder.visible)screen.btnChangeMechsOrder.disableMe();
            // A count of actual offline identity catalog entries, not live
            // human users, sessions or a remote server lobby count. The
            // original-looking native heading previously omitted the count.
            LocalArenaLeague.refreshPopulationLobby(screen,dm,state,true);
            screen.txtSeasonTitle.text=stockText("multiplayerLadder_seasonEndsIn");screen.txtSeasonTitle.visible=true;
            screen.txtSeasonTimeLeft.text="";screen.txtSeasonTimeLeft.visible=true;
            LocalArenaSeason.refreshLobby(screen);
            inactiveBottomArt(screen);
            try {rewardRow(screen,state);}catch(rewardError:Error) {hide(screen,"winningRewardPredicationDisplay");}
            winningWall(screen,dm,state,true);
            try {
                screen.mcLadderRankDisplay.addRank();
                // Original authored star stripe slides out from the rank badge.
                screen.mcLadderRankDisplay.showRankInfo();
            }catch(rankError:Error) {status="arena rank display "+rankError.message;}
            status="native rank "+dm.getLadderRankByProgress(state.progress)+" / 126";
        } catch(e:Error) { status="arena enter "+e.message; }
    }
    // LAB preview only. This never awards gold, modifies the official record,
    // or starts a fake online battle. The tested state machine is independent.
    public static function preview(screen:Object):void {
        try {
            var dm:Object=data();
            if(!dm.isMechReadyForBattle(1)) { screens().screenConfirmation.displayQuestionOrNotification("mechIsNotReady",1);return; }
            if(dm.mechIsOverWeight([1])>0) { screens().screenConfirmation.displayQuestionOrNotification("weightBlock",1);return; }
            var pr:Number=Math.max(1,Math.min(150,dm.myPlayerData.getMechPowerRating(1,true)));
            var parts:Array=OfflineOpponents.make(dm,pr);
            if(!parts) throw Error("No suitable local bot");
            screens().screenConfirmation.displayCustomMessage("OFFLINE BOT preview: rating "+pr+", "+parts.length+" equipped parts. Match engine under test.");
        } catch(e:Error) { screens().screenConfirmation.displayCustomMessage("Local arena LAB: "+e.message); }
    }
    public static function testState():String {
        var s:Object=fresh();
        var a:uint=reserve(s);
        if(!a || reserve(s)!=0 || !settle(s,a,"win") || settle(s,a,"win") || s.progress!=2 || s.wins!=1) return "state fail win";
        var b:uint=reserve(s);
        if(!settle(s,b,"cancel") || s.progress!=2 || s.history.length!=1) return "state fail cancel";
        var c:uint=reserve(s);
        if(!settle(s,c,"loss") || s.progress!=2 || s.losses!=1 || s.streak!=-1) return "state fail loss";
        return "state PASS win, loss, cancel, duplicate";
    }
}
}
