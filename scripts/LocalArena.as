package {
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;

// Offline-only arena prototype. No official lobby or player records.
public class LocalArena {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static function data():Object { return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(); }
    private static function screens():Object { return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance(); }
    public static var status:String="arena lab";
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
        if(s.pending) { s.pending=0; } // restart cancels incomplete matches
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
            for each(var key:String in ["btnChatRoom","btnLeague","btnReplays","btnClan","btnMechBuilds","btn2V2","btn3V3",
              "btnKinShop","mcKinBetPanel","mcKinClaimPanel","txtSeasonTitle","txtSeasonTimeLeft","winningRewardPredicationDisplay","mcTopRanksInfoButton",
              "txtPlayersInLobby","mcArenaShopReminder","mcChatAlertsHolder","txtWinningWall",
              "mcChatAlertBorderTop","mcChatAlertBorderBottom","btnChangeMechsOrder","btn1V1","btnSearchForBattle_withMechsPerBattle"])
                hide(screen,key);
            var container:DisplayObjectContainer=screen as DisplayObjectContainer;
            var old:DisplayObject=container.getChildByName("offlineArenaLabTitle");
            if(old) container.removeChild(old);
            var title:TextField=new TextField();
            title.name="offlineArenaLabTitle";
            title.defaultTextFormat=new TextFormat("_sans",15,0xF5D17A,true);
            title.text="LOCAL 1 VS 1  •  Rank "+dm.getLadderRankByProgress(state.progress)+"  •  "+state.wins+" W / "+state.losses+" L"+"\n"+LocalArenaEconomy.summary(state);
            for(var i:int=state.history.length-1;i>=Math.max(0,state.history.length-2);i--) {
                var h:Object=state.history[i];title.appendText("\n"+(h.result=="win"?"WIN":"LOSS")+"  •  "+(h.opponent||"OFFLINE BOT")+"  •  Rank "+dm.getLadderRankByProgress(h.progress));
            }
            title.multiline=true;title.width=520; title.height=103; title.x=120; title.y=362; title.background=false;
            title.mouseEnabled=false;container.addChild(title);
            try {screen.btnSearchForBattle.visible=true;screen.btnSearchForBattle.text="LOCAL BOT";}catch(labelError:Error) {}
            try {screen.btnShop.visible=true;screen.btnShop.text="PERKS";screen.btnShop.enableMe();}catch(shopError:Error) {}
            try {screen.mcLadderRankDisplay.addRank();}catch(rankError:Error) {hide(screen,"mcLadderRankDisplay");}
            var header:TextField=new TextField();header.name="offlineArenaHeader";
            header.defaultTextFormat=new TextFormat("_sans",16,0x33C9E6,true);
            header.text="OFFLINE ARENA";header.width=190;header.height=27;header.x=180;header.y=23;
            header.background=true;header.backgroundColor=0x17232C;header.mouseEnabled=false;
            var prior:DisplayObject=container.getChildByName(header.name);if(prior)container.removeChild(prior);
            container.addChild(header);
            LocalArenaGhostPanel.install(screen);
            LocalArenaLeague.install(screen);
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
