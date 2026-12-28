package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;
import flash.utils.Dictionary;

// Original thresholds are supplied by the captured native XP table.
// Currency formula has independent video anchors; intermediate box/slot
// frequency is a conservative reconstruction, not recovered server data.
public class LocalLevelRewards {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const DATA:String="net.battleMechsMulti.data.";
    private static const KEY:String="mechLevelRewards";
    private static const PLATING:int=11841,PROTECTOR:int=13301;
    private static var visual:Object, visualProfile:Object;
    private static var issued:Dictionary=new Dictionary(true);
    private static var scheduled:Boolean=false;
    private static var busy:Boolean=false;
    private static function local(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    public static function goldFor(level:int):int {return 3500+500*level;}
    public static function slotsFor(level:int):int {
        if(level==22||level==100)return 10;
        if(level==4||level==8||level==12||level==16||level==20||level>=25&&level%5==0)return 5;
        return 0;
    }
    public static function boxFor(level:int):int {
        if(level==200||level==250)return 3;
        if(level>=110&&level%10==0)return 2;
        if((level>=7&&level<=42&&level%7==0)||(level>=50&&level<=100&&level%10==0))return 3;
        return 0;
    }
    private static function state(dm:Object):Object {
        var raw:*=dm.guestSharedObject.data[KEY];
        if(raw===undefined)return null;
        if(!raw||raw.v!=1||!(raw.pending is Array)||!isFinite(Number(raw.high))||
           int(raw.high)<3||int(raw.high)>250||Number(raw.high)!=int(raw.high))throw Error("Invalid level rewards save");
        var prev:int=3;
        for each(var r:Object in raw.pending){
            if(!r||int(r.level)<=prev||int(r.level)>int(raw.high)||int(r.level)!=Number(r.level)||
               (boxFor(int(r.level))!=0)!=Boolean(r.card))throw Error("Invalid pending level reward");
            if(r.card&&(!dm.itemsDB[int(r.card)]||!OfflineCatalog.imported(int(r.card))||
                (int(r.level)==200?int(r.card)!=PLATING:int(r.level)==250?int(r.card)!=PROTECTOR:
                 !OfflineCatalog.chapterRewardContains(int(r.card),false))))throw Error("Invalid level reward card");
            prev=int(r.level);
        }
        return raw;
    }
    public static function stage(dm:Object,oldXP:Number,oldLevel:int):void {
        if(!local(dm)||oldLevel<3||oldLevel>=250||!isFinite(oldXP)||oldXP<0)return;
        var p:Object=dm.myProfile,newXP:Number=Number(p.XP);
        if(!isFinite(newXP)||newXP<=oldXP||int(dm.getLevelForXp(int(oldXP),1))!=oldLevel)return;
        var next:int=int(dm.getLevelForXp(int(newXP),oldLevel));
        if(next<=oldLevel)return;
        var old:Object=state(dm),high:int=old?Math.max(oldLevel,int(old.high)):oldLevel;
        if(next<=high)return;
        dm.guestSharedObject.data[KEY]=queueThrough(dm,old,high,next);
        // Actual earned XP settlement persists this immutable queue together
        // with XP and fuel. It is still the only automatic gameplay route.
        schedule(dm);
    }
    private static function queueThrough(dm:Object,old:Object,high:int,next:int):Object {
        var q:Array=old?old.pending.concat():[];
        for(var l:int=high+1;l<=next;l++){
            var box:int=boxFor(l),card:int=0;
            if(box){
                card=l==200?PLATING:l==250?PROTECTOR:OfflineCatalog.boxPick(false,false,box==3?0.999:Math.random(),Math.random());
                if(!dm.itemsDB[card]||!OfflineCatalog.imported(card)||!dm.getGacheMachine(box))throw Error("Missing level prize");
            }
            q.push({level:l,card:card});
        }
        return {v:1,high:Math.max(high,next),pending:q};
    }
    // Explicit ADMIN action only. Existing or migrated levels are a high-water
    // floor, never a request to reconstruct historical rewards. A decrease
    // does not erase pending notifications or make old levels pay again.
    public static function adminSetLevel(dm:Object,next:int,newXP:Number):int {
        if(!local(dm))throw Error("Finish the tutorial before changing the test level");
        if(busy||dm.myProfile.hasPandingLevelUp)throw Error("Claim the open level reward first");
        if(next<1||next>250||!isFinite(newXP)||newXP<0||newXP!=int(newXP)||
           newXP!=dm.getXpForLevel(next)||dm.getLevelForXp(int(newXP),1)!=next)throw Error("Invalid test level");
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,
            old:Object=state(dm),prior:*=root[KEY],oldXP:Number=p.XP,oldLevel:int=p.level,oldLast:int=p.lastLevel,
            oldFuel:int=p.battleCredits,oldFuelStamp:Number=dm.lastBattleCreditAddon;
        if(!isFinite(oldXP)||oldXP<0||oldXP!=int(oldXP)||oldLevel<1||oldLevel>250)throw Error("Invalid saved test level");
        // Preserve observed level AND XP-derived level if an old ADMIN ever
        // left mismatched counters. No unearned retroactive backlog.
        var high:int=Math.max(3,oldLevel,int(dm.getLevelForXp(int(oldXP),1)),old?int(old.high):3);
        var staged:Object=queueThrough(dm,old,high,next);
        var expected:String=JSON.stringify(staged);
        try{
            root[KEY]=staged;p.XP=int(newXP);p.level=next;p.lastLevel=next;
            // Exactly the normal local level-up fuel refill, once for a
            // genuinely new ADMIN high-water crossing, not on re-raising.
            if(next>high)LocalCampaignLoot.refillForEarnedXP(dm,Number(dm.getXpForLevel(high)),high);
            dm.saveGuestData("admin level");
            if(dm.guestSharedObject.flush()!="flushed"||root.profile.XP!=p.XP||
               root.profile.level!=p.level||root.profile.battleCredits!=p.battleCredits||
               root.profile.lastBattleCreditAddon!=dm.lastBattleCreditAddon||JSON.stringify(root[KEY])!=expected)throw Error("Test level save failed");
        }catch(e:Error){
            p.XP=oldXP;p.level=oldLevel;p.lastLevel=oldLast;p.battleCredits=oldFuel;dm.lastBattleCreditAddon=oldFuelStamp;
            if(prior===undefined)delete root[KEY];else root[KEY]=prior;
            try{dm.saveGuestData("admin level rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
        // Present only after durable save. Same native popups/claim path as
        // earned level-ups; no special direct ADMIN wallet/item grant.
        var due:int=0;
        for each(var row:Object in staged.pending)if(int(row.level)<=next)due++;
        restore(dm);
        return due;
    }
    // Restore after profile loading and from the Arena's rollback.
    public static function restore(dm:Object):void {
        if(!local(dm))return;
        try{
            if(visualProfile===dm.myProfile&&dm.myProfile.levelUpData===visual)dm.myProfile.levelUpData=null;
            visual=null;visualProfile=null;
            if(state(dm)&&state(dm).pending.length)schedule(dm);
        }catch(e:Error){trace("Level reward restore",e.message);}
    }
    private static function schedule(dm:Object):void {
        if(scheduled)return;
        scheduled=true;
        setTimeout(function():void {
            scheduled=false;
            try{
                if(!local(dm))return;
                var st:Object=state(dm);
                if(!st||!st.pending.length)return;
                var p:Object=dm.myProfile,sm:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
                var targets:Array=sm.getTargetScreens(),top:String=String(sm.getTopMostScreenName());
                var safe:Boolean=["screenMainMenu","screenMissionWorldMap","screenCampaignsMenu","screenMultiPlayerLadder"].indexOf(top)>=0||
                    (["screenTopBar","screenSpecialOffers"].indexOf(top)>=0&&(targets.indexOf("screenMainMenu")>=0||targets.indexOf("screenMissionWorldMap")>=0||targets.indexOf("screenMultiPlayerLadder")>=0));
                if(p.level<int(st.pending[0].level)||sm.screensDirector.hasTasks()||
                   !safe||
                   sm.isBattleOpened()||sm.screenBlack.isActive()) {schedule(dm);return;}
                if(p.hasPandingLevelUp&&p.levelUpData!==visual){schedule(dm);return;}
                var row:Object=st.pending[0],level:int=int(row.level),box:int=boxFor(level);
                if(!visual||visualProfile!==p||int(visual.newLevel)!=level){
                    var Reward:Class=getDefinitionByName(DATA+"BMRewardData") as Class;
                    var Level:Class=getDefinitionByName(DATA+"BMLevelUpData") as Class;
                    visual=new Level(new Reward({gold:goldFor(level),tokens:2,boxes:box?[box]:[]}),
                        dm.battleCreditsMax,p.inventorySizeState.maxSize+slotsFor(level),level);
                    visualProfile=p;issued[visual]=true;
                }
                p.levelUpData=visual;
                Object(getDefinitionByName(PKG+"BMLevelUpManager")).gi().displayLevelUpPopUp();
                // Retry only when a director task postponed opening or after
                // another modal. The claim itself starts the next queued row.
                if(!sm.isScreenOpened("screenLevelUpNew"))schedule(dm);
            }catch(e:Error){trace("Level reward presentation",e.message);}
        },600);
    }
    public static function claim(dm:Object,data:Object):Boolean {
        // Preserve all native/tutorial/online level-up data.
        if(!data||!issued[data])return false;
        if(data!==visual||!local(dm)||visualProfile!==dm.myProfile)return true;
        if(busy)return true;
        busy=true;
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,prior:*=root[KEY],
            oldBox:*=LocalPendingBoxes.backup(dm),oldInv:*=root.mechLocalInventoryExpansion,
            packages:Array=p.freePackages.concat(),oldGold:Number=p.gold,oldTokens:Number=p.tokens,
            oldBonus:Number=p.tokens_bonus,oldCap:int=p.inventorySizeState.maxSize;
        try{
            var st:Object=state(dm),row:Object=st&&st.pending.length?st.pending[0]:null;
            if(!row||int(row.level)!=int(data.newLevel)||p.level<int(row.level))throw Error("Level reward changed");
            var l:int=int(row.level),box:int=boxFor(l);
            p.gold=Math.min(2147483647,oldGold+goldFor(l));
            p.tokens=Math.min(2147483647,oldTokens+2);
            p.tokens_bonus=Math.min(2147483647,oldBonus+(p.tokens-oldTokens));
            p.inventorySizeState.maxSize=oldCap+slotsFor(l);
            if(box)LocalPendingBoxes.enqueue(dm,box,[int(row.card)],l==200||l==250?"level-milestone":box==2?"level-premium":"level-epic");
            var q:Array=st.pending.concat();q.shift();
            root[KEY]={v:1,high:st.high,pending:q};
            // Refill was already saved in the actual XP settlement. Never
            // refill again when a queued notification is reopened.
            dm.saveGuestData("local level reward");
            if(dm.guestSharedObject.flush()!="flushed"||root.profile.gold!=p.gold||
               root.profile.tokens!=p.tokens||root.profile.freePackages!=p.getFreePackagesString()||
               root[KEY].pending.length!=q.length)throw Error("Level reward storage unavailable");
        }catch(e:Error){
            p.gold=oldGold;p.tokens=oldTokens;p.tokens_bonus=oldBonus;p.freePackages=packages;
            p.inventorySizeState.maxSize=oldCap;
            if(oldInv===undefined)delete root.mechLocalInventoryExpansion;else root.mechLocalInventoryExpansion=oldInv;
            if(prior===undefined)delete root[KEY];else root[KEY]=prior;
            LocalPendingBoxes.restore(dm,oldBox);
            try{dm.saveGuestData("local level reward rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
            trace("Level reward rollback",e.message);
        }finally{
            busy=false;data.reset();p.levelUpData=null;visual=null;visualProfile=null;
        }
        try{
            var sm:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
            if(sm.screenTopBar)sm.screenTopBar.refreshScreen(false,true);
            if(box&&p.freePackages.length>packages.length){
                if(LocalPendingBoxes.fits(dm,[int(row.card)]))MechAdmin.localCampaignOpenChapterBox(box);
                else sm.addScreen("screenGetItemsNoSpace");
            }
        }catch(ui:Error){trace("Level reward UI",ui.message);}
        schedule(dm);
        return true;
    }
}
}
