package {
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.Shape;
import flash.display.MovieClip;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;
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
    // The original winning wall template/colors, fed only by completed
    // local matches. No fabricated live wall, names, matches or online count.
    private static function winningWall(screen:Object,dm:Object,state:Object):void {
        screen.txtWinningWall.text="";
        var template:String=stockText("multiplayerChat_winningWallMessage"), history:String="";
        var own:String=String(dm.myProfile.playerName);
        if(template.indexOf("%PLAYER1%")>=0&&template.indexOf("%PLAYER2%")>=0&&own.length){
            for(var i:int=Math.max(0,state.history.length-5);i<state.history.length;i++){
                var h:Object=state.history[i];
                if(!h.opponent)continue;
                var bot:String=String(h.opponent);
                var player1:String=h.result=="win"?own:bot;
                var player2:String=h.result=="win"?bot:own;
                var line:String=dm.replaceStringInText(template,"%PLAYER1%","<FONT COLOR='#FF9900'>"+escapeHTML(player1)+"</FONT>");
                line=dm.replaceStringInText(line,"%PLAYER2%","<FONT COLOR='#FF9900'>"+escapeHTML(player2)+"</FONT>");
                history+=line;
                if(!/<br\s*\/?\s*>$/i.test(line))history+="<BR>";
            }
        }
        screen.txtWinningWall.visible=true;
        if(history)screen.addWinningWallMessage(history);
        else if(dm.runAsMobile)screen.createWinningWallMobileBitmap();
    }
    public static var status:String="arena lab";
    private static const laidOut:Dictionary=new Dictionary(true);
    public static function fresh():Object {
        return {version:1,progress:1,wins:0,losses:0,streak:0,sequence:0,pending:0,history:[]};
    }
    public static function reserve(s:Object):uint {
        if(s.pending) return 0;
        s.pending=++s.sequence;return s.pending;
    }
    public static function settle(s:Object,id:uint,result:String):Boolean {
        if(!id || s.pending!=id || ["win","loss","cancel"].indexOf(result)<0) return false;
        s.pending=0;
        if(result=="cancel") return true;
        if(result=="win") { s.wins++;s.streak=Math.max(0,s.streak)+1;s.progress=Math.min(125,s.progress+1); }
        else { s.losses++;s.streak=Math.min(0,s.streak)-1;s.progress=Math.max(1,s.progress-1); }
        s.history.push({id:id,result:result,progress:s.progress,at:Math.floor(new Date().time/1000)});
        if(s.history.length>50) s.history.shift();
        return true;
    }
    private static function getState(dm:Object):Object {
        var root:Object=dm.guestSharedObject.data;
        var s:Object=root.mechLocalArena;
        if(!s || s.version!=1) { s=fresh();root.mechLocalArena=s; }
        if(s.pending && !LocalArenaMatch.active) { s.pending=0; } // restart cancels incomplete matches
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
    private static function rewardRow(screen:Object,state:Object):void {
        var row:Object=screen.winningRewardPredicationDisplay;
        row.visible=true;row.mouseEnabled=false;row.mouseChildren=false;
        row.mcReward2.visible=false;row.mcReward3.visible=false;
        // Exact native timeline symbol 2348: unnamed MIX sprite 2079
        // is placed at (158.15, 50.65), independent of reward rows.
        // Never show a box when local Arena grants coins only.
        var bonus:DisplayObject=null;
        for(var i:int=0;i<row.numChildren;i++){
            var child:DisplayObject=row.getChildAt(i);
            if(child is MovieClip && Math.abs(child.x-158.15)<0.1 && Math.abs(child.y-50.65)<0.1){bonus=child;break;}
        }
        if(!bonus)throw Error("Native reward timeline changed");
        bonus.visible=false;
        // The small yellow plus is a baked part of the border/background
        // shape 2340; conceal only that glyph with its original flat fill.
        // Preserve the artwork itself, coin icon and native counter.
        var cover:Shape=row.getChildByName("localCoinOnlyCover") as Shape;
        if(!cover){
            cover=new Shape();cover.name="localCoinOnlyCover";
            cover.graphics.beginFill(0x0C2D42);
            cover.graphics.drawRect(98,22,28,38);cover.graphics.endFill();
            row.addChildAt(cover,1);
        }
        row.mcTimer.visible=false;
        row.mcCounter.visible=true;
        row.mcReward1.visible=true;
        row.mcReward1.setIconByType("arenaCoins");
        row.mcReward1.text=String(LocalArenaEconomy.nextCoins(state));
        row.mcCounter.text=String(LocalArenaEconomy.remainingWins(state));
    }
    // Only the actual supported buttons are unlocked during a local search.
    public static function setSearching(screen:Object,search:Boolean):void {
        if(!screen||!screen.parent)return;
        for each(var key:String in ["btnSearchForBattle_withMechsPerBattle","btnBack","btnChatRoom","btnLeague","btnShop"]){
            var b:Object=screen[key];
            if(b) {if(search)b.disableMe();else b.enableMe();}
        }
    }
    public static function enter(screen:Object):void {
        try {
            var dm:Object=data();
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID) throw Error("Local guest required");
            var nativeRank:int=dm.getLadderRankByProgress(1);
            if(nativeRank!=25) throw Error("Original rank table unavailable");
            var state:Object=getState(dm);
            LocalArenaEconomy.sync(dm);
            dm.myProfile.lastSelectedMechsPerBattle=1;
            dm.myProfile.ladderProgress=state.progress;
            dm.myProfile.lastLadderProgress=state.progress;
            try {screen.enterMultiplayerLobbySuccess();}catch(buttonError:Error) {}
            var sm:Object=screens();
            nativeLayout(screen);
            // Capture uses forced rank mode; hide selectors, just as native
            // refreshMechsPerBattleButtons does. Only local 1 vs 1 works.
            for each(var key:String in ["btnClan","btnKinShop","mcKinBetPanel","mcKinClaimPanel","mcTopRanksInfoButton","mcChatAlertsHolder","mcChatAlertBorderTop","mcChatAlertBorderBottom","btnChangeMechsOrder","btnMechBuilds","btnSearchForBattle","btn1V1","btn2V2","btn3V3"])
                hide(screen,key);
            screen.btnSearchForBattle_withMechsPerBattle.visible=true;
            screen.btnSearchForBattle_withMechsPerBattle.subText="1 VS 1";
            try{screen.btnSearchForBattle_withMechsPerBattle.txtTopRanksSubTitle.text="";}catch(e1:Error){}
            screen.btnChatRoom.visible=true;screen.btnChatRoom.text="FRIENDS";
            // The original refreshScreen has already localized LEAGUE/SHOP.
            screen.btnLeague.visible=true;
            screen.btnShop.visible=true;
            // Native Replay disabled/up frames share the same blue artwork.
            // Dim it explicitly, and also prevent direct mouse events.
            screen.btnReplays.visible=true;screen.btnReplays.disableMe();
            screen.btnReplays.alpha=0.5;screen.btnReplays.mouseEnabled=false;
            try {screen.mcArenaShopReminder.visible=dm.playerSkillsManager.canPlayerBuyHighestLevelAvailableSkill();}catch(skillError:Error) {hide(screen,"mcArenaShopReminder");}
            setSearching(screen,LocalArenaMatch.active);
            // Original localized heading with the unobserved online count
            // omitted; no false player counts or season timer. Local balance
            // uses the client's own arena-coins localization.
            var heading:String=stockText("multiplayerLadder_playersInLobby").replace(/%PLAYERS%/g,"").replace(/[:\s]+$/,"");
            screen.txtPlayersInLobby.htmlText=heading;screen.txtPlayersInLobby.visible=true;
            var coinTitle:String=stockText("general_arenaCoins");
            screen.txtSeasonTitle.text=coinTitle;screen.txtSeasonTitle.visible=true;
            screen.txtSeasonTimeLeft.text=coinTitle?String(state.coins):"";screen.txtSeasonTimeLeft.visible=true;
            try {rewardRow(screen,state);}catch(rewardError:Error) {hide(screen,"winningRewardPredicationDisplay");}
            winningWall(screen,dm,state);
            if(dm.runAsMobile){
                sm.createMultipleTextsBitmap("menuMultiPlayerLadder_txtPlayersInLobby",[screen.txtPlayersInLobby],"",screen);
            }
            try {screen.mcLadderRankDisplay.addRank();}catch(rankError:Error) {hide(screen,"mcLadderRankDisplay");}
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
        if(!settle(s,c,"loss") || s.progress!=1 || s.losses!=1 || s.streak!=-1) return "state fail loss";
        return "state PASS win, loss, cancel, duplicate";
    }
}
}
