package {
import flash.utils.getDefinitionByName;
import flash.utils.Dictionary;
import flash.utils.getTimer;

// Local only. Original seven-day season and reference prize tiers are captured;
// Saturday 00:00 UTC is an explicit local schedule, not an asserted server reset.
public class LocalArenaSeason {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const WEEK:Number=604800000;
    private static const SATURDAY:Number=172800000; // 1970-01-03T00:00Z
    private static const PRIZES:Array=[
        ["Group 1",25,500,100],["Group 2",20,501,101],["Group 3",15,502,102],
        ["Group 6",12,506,106],["Group 4",10,503,103],["Group 7",7,507,107],
        ["Group 5",5,504,104],["Group 9",3,508,108],["Group 8",1,505,105]
    ];
    private static const ticked:Dictionary=new Dictionary(true);
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function validProgress(v:*):Boolean {
        var n:Number=Number(v);return v!==undefined&&v!==null&&isFinite(n)&&n==Math.floor(n)&&n>=1&&n<=125;
    }
    private static function validStart(v:*):Boolean {
        var n:Number=Number(v);return v!==undefined&&v!==null&&isFinite(n)&&n>=SATURDAY&&(n-SATURDAY)%WEEK==0;
    }
    private static function startAt(now:Number):Number {
        return SATURDAY+Math.floor((now-SATURDAY)/WEEK)*WEEK;
    }
    // Called inside ranked settlement before and after the actual progress
    // change, so the existing save/rollback transaction includes this record.
    // Called elsewhere only for viewing or migration; never grants rewards.
    public static function observe(state:Object,now:Number):Boolean {
        if(!state||!validProgress(state.progress)||!isFinite(now)||now<SATURDAY)return false;
        var start:Number=startAt(now),p:Number=Number(state.progress),q:Object=state.season;
        if(!q||q.version!=1||!validStart(q.start)||Number(q.deadline)!=Number(q.start)+WEEK||
           !validProgress(q.highestProgress)||!(q.closed is Array)){
            // New local ledger starts now. No extrapolation of missing seasons.
            state.season={version:1,start:start,deadline:start+WEEK,highestProgress:p,closed:[]};
            return true;
        }
        if(now>=Number(q.deadline)){
            // Archive only the tracked season, not imaginary missed weeks.
            q.closed.push({start:q.start,deadline:q.deadline,highestProgress:q.highestProgress});
            if(q.closed.length>12)q.closed.shift();
            q.start=start;q.deadline=start+WEEK;q.highestProgress=p;
            return true;
        }
        // A backwards wall clock cannot reopen or close earlier seasons.
        if(p>Number(q.highestProgress)){q.highestProgress=p;return true;}
        return false;
    }
    private static function guest(dm:Object):Boolean {
        return dm&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.guestSharedObject&&dm.myProfile;
    }
    private static function tracked(dm:Object):Object {
        if(!guest(dm))return null;
        var s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s||s.version!=1)return null;
        var old:Object=s.season?JSON.parse(JSON.stringify(s.season)):null;
        if(observe(s,new Date().time)){
            try{if(dm.guestSharedObject.flush()!="flushed")throw Error("Season save failed");}
            catch(e:Error){if(old)s.season=old;else delete s.season;throw e;}
        }
        return s.season;
    }
    private static function seconds(q:Object):Number {
        return Math.max(0,Math.ceil((Number(q.deadline)-new Date().time)/1000));
    }
    private static function timeText(q:Object):String {
        return String(Object(getDefinitionByName("net.battleMechsMulti.utils.TimeUtils")).formatTimeLeftWithDays(seconds(q)));
    }
    public static function refreshLobby(screen:Object):void {
        var q:Object=tracked(data());if(!q)return;
        screen.txtSeasonTitle.text="Local season ends in";
        screen.txtSeasonTimeLeft.text=timeText(q);
    }
    public static function refreshLeague(screen:Object):void {
        if(!screen||!screen.parent)return;
        var now:int=getTimer(),last:*=ticked[screen];
        if(last!==undefined&&now>=Number(last)&&now-Number(last)<1000)return;
        ticked[screen]=now;
        try{
            var dm:Object=data(),q:Object=tracked(dm);if(!q)return;
            var txt:String="Local season ends in "+timeText(q);
            if(screen.txtCountdown.text!=txt){
                screen.txtCountdown.text=txt;
                if(dm.runAsMobile)screens().createMultipleTextsBitmap("rankingList_countdown",[screen.txtCountdown],"",screen);
            }
        }catch(e:Error){trace("Local season countdown",e.message);}
    }
    // The exact captured stock gacha definitions must be loaded. Validate every
    // visual before opening the native reference list; no fallback wrong box.
    public static function openPrizes(screen:Object):void {
        if(LocalArenaMatch.active)return;
        try{
            var dm:Object=data(),q:Object=tracked(dm);if(!q)return;
            var rows:Array=[];
            for each(var r:Array in PRIZES){
                var machine:Object=dm.gachaMachinesDB[r[2]];
                if(!machine||Number(machine.imageID)!=Number(r[3]))throw Error("Original season box visual unavailable");
                rows.push({groupName:r[0],ladderLevelRequired:r[1],rewardGachaMachineIDs:[r[2]]});
            }
            dm.setLadderSeasonEndRewardsData(rows);
            // Used only by the native view's marker selection. Not a reward,
            // not a server profile write; our local ledger owns the season.
            dm.myProfile.currentSeasonHighestLadderProgress=uint(q.highestProgress);
            screens().addScreen("screenLadderSeasonInfo");
            var p:Object=screens().screenLadderSeasonInfo;
            p.txtRanksAndPrizes.text="REFERENCE PRIZES";
            p.txtRules.text="LOCAL RULES";
            refreshPrizes(p);
        }catch(e:Error){screens().screenConfirmation.displayCustomMessage("Local season list unavailable.");}
    }
    public static function refreshPrizes(screen:Object):void {
        try{
            var q:Object=tracked(data());if(!q)return;
            screen.txtSeasonTimeLeft.text=String(Object(getDefinitionByName("net.battleMechsMulti.mobiles.BMCountdownTimerText")).getCountdownTimerText(seconds(q)));
        }catch(e:Error){trace("Local season prize countdown",e.message);}
    }
    public static function rules(screen:Object):void {
        var dm:Object=data(),q:Object=tracked(dm);if(!q)return;
        var text:String="Local week ends Sat 00:00 UTC.<BR>Best rank (incl. admin): "+dm.getLadderRankByProgress(q.highestProgress)+
            ".<BR>Rank stays unchanged.<BR>Boxes are preview only; no rewards.";
        if(q.closed.length){
            var prev:Object=q.closed[q.closed.length-1];
            if(validProgress(prev.highestProgress))text+="<BR>Previous best rank: "+dm.getLadderRankByProgress(prev.highestProgress)+".";
        }
        screens().screenConfirmation.displayCustomMessage(text);
    }
}
}
