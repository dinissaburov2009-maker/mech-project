package {
import flash.display.Sprite;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;

// A local simulated ranking table, never an official leaderboard.
// Rival records are based only on matches against this local guest.
public class LocalArenaLeague {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const NAMES:Array=["Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite"];
    private static var panel:Sprite;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function bound(v:Number):int {return Math.max(1,Math.min(125,int(v)));}
    public static function ensure(s:Object):void {
        if(s.rivals && s.rivals.version==1)return;
        var rows:Object={};
        for(var i:int=0;i<NAMES.length;i++)rows[NAMES[i]]={progress:bound(s.progress+2*(i-3)),wins:0,losses:0};
        s.rivals={version:1,rows:rows};
        if(s.history is Array)for each(var h:Object in s.history) {
            if(h && (h.result=="win"||h.result=="loss"))applyResult(s,String(h.opponent),h.result=="win");
        }
    }
    // Stable local rival roster; never copy the guest's rank to a bot.
    public static function rivalProgress(s:Object,opponent:String):uint {
        ensure(s);
        var name:String=opponent.substr(5),rows:Object=s.rivals.rows;
        if(opponent.indexOf("BOT: ")!=0||NAMES.indexOf(name)<0||!rows||!rows[name])return 0;
        var progress:Number=Number(rows[name].progress);
        if(!isFinite(progress)||progress!=Math.floor(progress)||progress<1||progress>125)return 0;
        return uint(progress);
    }
    private static function applyResult(s:Object,opponent:String,playerWon:Boolean):void {
        var match:Array=/^BOT: ([A-Za-z]+)(?: \d+)?$/.exec(opponent);
        if(!match || NAMES.indexOf(match[1])<0)return;
        var r:Object=s.rivals.rows[match[1]];
        if(playerWon){r.losses++;r.progress=bound(r.progress-1);}
        else {r.wins++;r.progress=bound(r.progress+1);}
    }
    // Called after the existing high-water match ID guard, before guest save.
    public static function record(s:Object,opponent:String,playerWon:Boolean):void {
        // Initial migration includes the new last history row, so do not
        // count it again when this is the first result after an upgrade.
        if(!s.rivals||s.rivals.version!=1){ensure(s);return;}
        applyResult(s,opponent,playerWon);
    }
    private static var localRows:Object={};
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    public static function open(screen:Object):void {
        if(LocalArenaMatch.active)return;
        var dm:Object=data(),s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s)return;
        ensure(s);dm.guestSharedObject.flush();
        var rows:Array=[{nick:"YOU",progress:int(s.progress),wins:int(s.wins),losses:int(s.losses),local:true}];
        for each(var name:String in NAMES) {
            var r:Object=s.rivals.rows[name];rows.push({nick:"BOT: "+name,progress:int(r.progress),wins:int(r.wins),losses:int(r.losses),local:false});
        }
        rows.sort(function(a:Object,b:Object):Number {
            if(a.progress!=b.progress)return b.progress-a.progress;
            return a.nick<b.nick?-1:a.nick>b.nick?1:0;
        });
        // Native leaderboard renderer expects typed rows, in-memory only.
        var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMPlayerRankingListData") as Class;
        var list:Object={};localRows={};
        for(var i:int=0;i<rows.length;i++){
            var row:Object=rows[i],item:Object=new C(),id:Number=row.local?dm.userID:91000+i;
            item.playerID=id;item.playerName=row.nick;item.overallRank=i+1;
            item.ladderProgress=row.progress;item.arenaPoints=row.progress;
            item.level=row.local?dm.myProfile.level:0;item.isOnline=false;
            list[id]=item;localRows[id]=row;
        }
        dm.rankingList_weekly=list;
        dm.rankingList_online={};
        screens().screenTransitionsManager.communityRankingListClicked(true,false);
    }
    public static function decorate(screen:Object):void {
        // Native titleWeekly is already localized. No actual season timer.
        screen.txtCountdown.text="";
        screen.btnClans.disableMe();screen.mcShowOnline.visible=false;
        screen.btnPrizeList.visible=false;screen.txtPrizeList.visible=false;
        if(data().runAsMobile){
            var sm:Object=screens();
            sm.createMultipleTextsBitmap("rankingList_title",[screen.txtTitle],"",screen);
            sm.createMultipleTextsBitmap("rankingList_countdown",[screen.txtCountdown],"",screen);
        }
    }
    public static function inspect(id:Number):void {
        var r:Object=localRows[id];if(!r)return;
        screens().screenConfirmation.displayCustomMessage(r.nick+"<BR>Rank "+data().getLadderRankByProgress(r.progress)+" • Progress "+r.progress+"/125<BR>"+r.wins+" W / "+r.losses+" L<BR>Local simulated records only.");
    }
}
}
