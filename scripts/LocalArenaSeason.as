package {
import flash.utils.getDefinitionByName;
import flash.utils.Dictionary;
import flash.utils.getTimer;

// Local only. Original seven-day season and reference prize tiers are captured;
// Owner capture confirms the current boundary Saturday 00:00 UTC and
// the current top format 2v2; future rotation is community corroborated.
public class LocalArenaSeason {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const WEEK:Number=604800000;
    private static const REFERENCE_WEEK:Number=1797638400000; // captured week (2v2)
    private static const SATURDAY:Number=172800000; // 1970-01-03T00:00Z
    private static const PRIZES:Array=[
        ["Group 1",25,500,100],["Group 2",20,501,101],["Group 3",15,502,102],
        ["Group 6",12,506,106],["Group 4",10,503,103],["Group 7",7,507,107],
        ["Group 5",5,504,104],["Group 9",3,508,108],["Group 8",1,505,105]
    ];
    private static const REWARD_TIERS:Array=__SEASON_REWARD_TIERS__;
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
    public static function defaultTopFormat(now:Number=NaN):int {
        if(isNaN(now))now=new Date().time;
        var elapsed:int=int(Math.floor((now-REFERENCE_WEEK)/WEEK));
        return ((1-elapsed%3+3)%3)+1;
    }
    // Called inside ranked settlement before and after the actual progress
    // change, so the existing save/rollback transaction includes this record.
    // Called elsewhere for rollover or migration; one local box per eligible week.
    public static function observe(state:Object,now:Number,completed:Boolean=false):Boolean {
        if(!state||!validProgress(state.progress)||!isFinite(now)||now<SATURDAY)return false;
        var start:Number=startAt(now),p:Number=Number(state.progress),q:Object=state.season;
        if(!q||q.version!=1||!validStart(q.start)||Number(q.deadline)!=Number(q.start)+WEEK||
           !validProgress(q.highestProgress)||!(q.closed is Array)){
            // New local ledger starts now. No extrapolation of missing seasons.
            state.season={version:1,start:start,deadline:start+WEEK,highestProgress:p,closed:[],played:completed,rewards:[]};
            return true;
        }
        // A real win with a backwards wall clock still counts in ranked
        // history, but cannot update or qualify a future tracked season.
        if(now<Number(q.start))return false;
        var changed:Boolean=false;
        if(!(q.rewards is Array)){q.rewards=[];changed=true;}
        if(q.played===undefined){
            // Migration only from an actual saved ranked victory in this week.
            q.played=false;
            if(state.history is Array)for each(var h:Object in state.history){
                if(h&&h.result=="win"&&Number(h.at)*1000>=Number(q.start)&&Number(h.at)*1000<Number(q.deadline))q.played=true;
            }
            changed=true;
        }
        if(now>=Number(q.deadline)){
            // Archive only the tracked season, not imaginary missed weeks.
            // Preserve observed final ladder progress and which local prize
            // was actually generated, even after its queued box is claimed.
            // Original server's newLadderProgress is not in the capture;
            // this local policy retains the player's real rank and stars.
            var closed:Object={start:q.start,deadline:q.deadline,highestProgress:q.highestProgress,
                closingProgress:p,played:q.played===true,rewardBox:0};
            if(q.played===true){
                var reward:Object=makeReward(Number(q.start),int(q.highestProgress));
                q.rewards.push(reward);closed.rewardBox=reward.box;
            }
            q.closed.push(closed);

            if(q.closed.length>12)q.closed.shift();
            // Observed local weeks rotate; persisted manual ADMIN setting stays
            // authoritative. New profiles use capture-anchored local phase.
            var format:int=(state.topFormat==1||state.topFormat==2||state.topFormat==3)?int(state.topFormat):defaultTopFormat(now);
            var elapsed:Number=Math.max(1,Math.floor((start-Number(q.start))/WEEK));
            state.topFormat=((format-1-int(elapsed%3)+3)%3)+1;
            q.start=start;q.deadline=start+WEEK;q.highestProgress=p;q.played=completed;
            return true;
        }
        // A backwards wall clock cannot reopen or close earlier seasons.
        if(p>Number(q.highestProgress)){q.highestProgress=p;changed=true;}
        if(completed&&q.played!==true){q.played=true;changed=true;}
        return changed;
    }
    private static function guest(dm:Object):Boolean {
        return dm&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.guestSharedObject&&dm.myProfile;
    }
    public static function isRewardID(id:int):Boolean {return id>=500&&id<=508;}
    private static function tier(weights:Array,roll:Number):int {
        var total:Number=0;
        for(var i:int=0;i<weights.length;i++){total+=Number(weights[i]);if(roll<total)return i;}
        return weights.length-1;
    }
    private static function makeReward(start:Number,progress:int):Object {
        var rank:int=data().getLadderRankByProgress(progress),rule:Array=REWARD_TIERS[0];
        for each(var r:Array in REWARD_TIERS)if(rank<=int(r[0]))rule=r;
        var ids:Array=[];
        for(var i:int=0;i<3;i++)ids.push(OfflineCatalog.seasonPick(tier(rule[2],Math.random()*100),Math.random()));
        if(Math.random()*100<Number(rule[3]))ids.push(OfflineCatalog.relicPick(tier(rule[4],Math.random()*100)));
        return {start:start,box:int(rule[1]),cards:ids,credited:false};
    }
    // A season closes once in the same guest ledger. Expose one real stock
    // unclaimed box per saved reward, in the same profile/ledger transaction.
    public static function credit(dm:Object,state:Object):Boolean {
        if(!guest(dm)||!state||!state.season||!(state.season.rewards is Array))return false;
        var changed:Boolean=false;
        for each(var r:Object in state.season.rewards){
            if(r.credited===true)continue;
            validate(dm,r);
            dm.myProfile.freePackages.push(int(r.box));r.credited=true;changed=true;
        }
        return changed;
    }
    private static function validate(dm:Object,r:Object):void {
        if(!r||!validStart(r.start)||!isRewardID(int(r.box))||!(r.cards is Array)||r.cards.length<3||r.cards.length>4)throw Error("Invalid local season prize");
        for each(var id:int in r.cards)if(!OfflineCatalog.imported(id)||!dm.itemsDB[id])throw Error("Unknown local season item");
    }
    private static function rewardQueue(dm:Object):Array {
        var s:Object=dm.guestSharedObject.data.mechLocalArena;
        return s&&s.season&&(s.season.rewards is Array)?s.season.rewards:null;
    }
    public static function peekReward(dm:Object,id:int):Array {
        var queue:Array=rewardQueue(dm);
        if(guest(dm)&&queue)for each(var r:Object in queue)if(r.credited===true&&int(r.box)==id){validate(dm,r);return r.cards.concat();}
        throw Error("No saved season box");
    }
    public static function consumeReward(dm:Object,id:int):void {
        var queue:Array=rewardQueue(dm);
        if(queue)for(var i:int=0;i<queue.length;i++)if(queue[i].credited===true&&int(queue[i].box)==id){queue.splice(i,1);return;}
        throw Error("Season box already claimed");
    }
    public static function backupRewards(dm:Object):Array {return rewardQueue(dm).concat();}
    public static function restoreRewards(dm:Object,old:Array):void {dm.guestSharedObject.data.mechLocalArena.season.rewards=old;}
    private static function tracked(dm:Object):Object {
        if(!guest(dm))return null;
        var s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s||s.version!=1)return null;
        if(LocalArenaMatch.active)return s.season;
        var old:Object=s.season?JSON.parse(JSON.stringify(s.season)):null;var oldFormat:*=s.topFormat;
        var packages:Array=dm.myProfile.freePackages.concat();
        try{
            var changed:Boolean=observe(s,new Date().time),credited:Boolean=credit(dm,s);
            if(credited)dm.saveGuestData("local season prize");
            if(changed||credited){
                if(dm.guestSharedObject.flush()!="flushed")throw Error("Season save failed");
                if(credited&&dm.guestSharedObject.data.profile.freePackages!=dm.myProfile.getFreePackagesString())throw Error("Season box save mismatch");
            }
        }catch(e:Error){
            if(old)s.season=old;else delete s.season;s.topFormat=oldFormat;
            dm.myProfile.freePackages=packages;
            try{dm.saveGuestData("local season rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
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
        LocalArenaSeasonCeremony.offer(screen);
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
            // Exact original snapshot also contains these three top-clan items.
            // Only populate the stock read-only rule art, not an extra clan loot award.
            var clan:Array=[13691,18591,11711];
            for each(var item:int in clan)if(!dm.itemsDB[item])throw Error("Original clan preview item unavailable");
            dm.weeklyTopClanRewards=clan;
            // Used only by the native view's marker selection. Not a reward,
            // not a server profile write; our local ledger owns the season.
            dm.myProfile.currentSeasonHighestLadderProgress=uint(q.highestProgress);
            screens().addScreen("screenLadderSeasonInfo");
            var p:Object=screens().screenLadderSeasonInfo;
            p.txtRanksAndPrizes.text="LOCAL PRIZES";
            p.txtRules.text="SEASON RULES";
            refreshPrizes(p);
        }catch(e:Error){screens().screenConfirmation.displayCustomMessage("Local season list unavailable.");}
    }
    public static function refreshPrizes(screen:Object):void {
        try{
            var q:Object=tracked(data());if(!q)return;
            screen.txtSeasonTimeLeft.text=String(Object(getDefinitionByName("net.battleMechsMulti.mobiles.BMCountdownTimerText")).getCountdownTimerText(seconds(q)));
            if(screen.itemsScroller.visible)screen.txtRanksAndPrizes.text="LOCAL PRIZES";
        }catch(e:Error){trace("Local season prize countdown",e.message);}
    }
    public static function rules(screen:Object):void {
        // Called AFTER the stock tab and its original localized rules/art.
        // Facts on display are reference only; the local ledger only pays rank boxes, not
        // leaderboard rewards, and no server connection is implied.
        var dm:Object=data(),q:Object=tracked(dm);if(!q)return;
        screen.txtRules.text="SEASON RULES (REF)";
        screen.txtRulesInfo.htmlText+="<BR>Offline reference only. Best local rank: "+dm.getLadderRankByProgress(q.highestProgress)+". Top player/clan payouts are server-only. Local boxes use estimated odds.";
    }
}
}
