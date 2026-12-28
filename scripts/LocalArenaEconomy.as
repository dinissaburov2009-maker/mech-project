package {
import flash.utils.getDefinitionByName;
import flash.utils.getTimer;

// Explicit local arena currency. The native skill table is captured from the
// original initial response; only the earned daily coin amount is an estimate.
public class LocalArenaEconomy {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const DAILY_COINS:uint=__DAILY_COINS__;
    private static const DAILY_LIMIT:uint=__DAILY_LIMIT__;
    private static const HIGH_GOLD:Array=__HIGH_GOLD__;
    private static const ORDINARY_GOLD:Array=__ORDINARY_GOLD__;
    private static const HIGH_XP:Array=__HIGH_XP__;
    private static const COINS:Array=__COINS_BY_RANK__;
    private static const MIX_CARDS:Array=__MIX_CARDS_BY_RANK__;
    private static const MIX_RARITY:Array=__MIX_RARITY__;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function day(now:Number=NaN):int {
        if(isNaN(now))now=new Date().time;
        return int(Math.floor(now/86400000));
    }
    public static var status:String="local perks idle";
    private static function guest(dm:Object):Boolean {return dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.guestSharedObject && dm.myProfile;}
    private static var workshopPreviewDepth:uint=0;
    // Native addScreen calls initialize/showCurrentMechData BEFORE marking
    // Workshop open. The only approved preview caller wraps its existing
    // native panel invocation here; try/finally never leaks into campaign.
    public static function showWorkshopMech(panel:Object,structure:Object):void {
        var authorized:Boolean=false;
        try {
            var dm:Object=data(),C:Object=getDefinitionByName(PKG+"BMScreensManager"),sm:Object=C.getInstance();
            if(guest(dm)&&!LocalArenaMatch.active&&(dm.gameType==1||dm.gameType==2)&&
               sm.screenWorkshop!=null&&sm.screenBattle==null&&
               !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()) {
                // Native post-login/Arena sync already owns paid levels.
                // The resolver validates the sidecar/profile without mutation.
                authorized=true;
            }
        }catch(e:Error){}
        if(authorized)workshopPreviewDepth++;
        try {panel.showMech(structure);}
        finally {if(authorized)workshopPreviewDepth--;}
    }
    private static function paidLevels(dm:Object):Array {
        var s:Object=dm.guestSharedObject.data.mechLocalArena,m:Object=dm.playerSkillsManager;
        if(!s||s.version!=1||!(s.skills is Array)||s.skills.length!=24||
           !m||!m.arePlayerSkillsEnabled||!m.skillsData||m.skillsData.length!=24)return null;
        var levels:Array=[],any:Boolean=false;
        for(var i:int=0;i<24;i++) {
            if(s.skills[i]===null||s.skills[i]===undefined)return null;
            var v:Number=Number(s.skills[i]);
            if(!isFinite(v)||v<0||v!=Math.floor(v)||v>m.skillsData[i].levelsTotal)return null;
            levels.push(v);if(v>0)any=true;
        }
        return any?levels:null;
    }
    // Admit the guest owner to the original native skill resolver only in
    // independent Arena combat or the exact native Workshop preview call.
    // Map snapshots have pre-perk HP/origin semantics; do not change campaign.
    public static function allowedPlayerID(pid:uint):uint {
        var dm:Object=data(),fallback:uint=uint(dm.ONLINE_PLAYER_ID);
        if(pid!=dm.LOCAL_PLAYER_ID || !guest(dm))return fallback;
        try {
            if(Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return fallback;
            if(!LocalArenaMatch.fullCombat(dm)) {
                if(workshopPreviewDepth==0||LocalArenaMatch.active||(dm.gameType!=1&&dm.gameType!=2))return fallback;
            }
            // Read only: a paid, synchronized guest level is the authority.
            var paid:Array=paidLevels(dm),levels:Array=dm.myProfile.skills as Array;
            if(!paid||!levels||levels.length!=24)return fallback;
            for(var i:int=0;i<24;i++) {
                if(levels[i]===null||levels[i]===undefined||Number(levels[i])!=paid[i])return fallback;
            }
            return pid;
        }catch(e:Error){return fallback;}
        return fallback;
    }
    // Fuel is a player economy skill, not a combat stat. Read only the
    // validated paid guest sidecar and captured table. The native tutorial
    // and existing offline base 55/300 must not change.
    public static function fuelValue(field:int):uint {
        var base:uint=field==0?55:300;
        if(field!=0&&field!=1)return base;
        try {
            var dm:Object=data();
            if(!guest(dm)||
               Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return base;
            var paid:Array=paidLevels(dm),m:Object=dm.playerSkillsManager;
            var id:int=field==0?12:13,kind:String=field==0?"battleCreditsMax":"battleCreditsRegen";
            if(!paid||m.getSkillIDByType(kind)!=id||paid[id]==0)return base;
            var bonus:Number=Number(m.skillsData[id].levelBonus[int(paid[id])-1]);
            if(!isFinite(bonus)||bonus<0||bonus>(field==0?11:23))return base;
            return field==0?uint(base+bonus):uint(Math.ceil(base*(100-bonus)/100));
        }catch(e:Error){return base;}
        return base;
    }
    private static function init(s:Object,now:Number=NaN):void {
        var current:int=day(now);
        if(!s.hasOwnProperty("coins")||!isFinite(Number(s.coins))||s.coins<0)s.coins=0;
        s.coins=Math.min(2000000000,Math.floor(s.coins));
        if(!s.hasOwnProperty("coinDay")||!isFinite(Number(s.coinDay))||Number(s.coinDay)<current) {s.coinDay=current;s.dailyWins=0;}
        if(!s.hasOwnProperty("dailyWins")||!isFinite(Number(s.dailyWins)))s.dailyWins=0;
        s.dailyWins=Math.max(0,Math.min(DAILY_LIMIT,int(s.dailyWins)));
        if(!(s.skills is Array))s.skills=[];
    }
    public static function getState(dm:Object,now:Number=NaN):Object {
        if(!guest(dm))return null;
        var root:Object=dm.guestSharedObject.data,s:Object=root.mechLocalArena;
        if(!s||s.version!=1) {s=LocalArena.fresh();root.mechLocalArena=s;}
        init(s,now);return s;
    }
    public static function sync(dm:Object,now:Number=NaN):Boolean {
        try {
            var s:Object=getState(dm,now),m:Object=dm.playerSkillsManager;
            if(!s || !m || !m.arePlayerSkillsEnabled || !m.skillsData || m.skillsData.length!=24)return false;
            var levels:Array=[];
            for(var i:int=0;i<24;i++) {
                var v:Number=i<s.skills.length?Number(s.skills[i]):0;
                if(!isFinite(v)||v<0||v!=Math.floor(v))v=0;
                levels.push(Math.min(v,int(m.skillsData[i].levelsTotal)));
            }
            s.skills=levels;dm.myProfile.skills=levels.concat();dm.myProfile.arenaCoins=uint(s.coins);
            status="local perks "+s.coins+" coins";return true;
        }catch(e:Error){status="local perks "+e.message;return false;}
        return false;
    }
    // An explicit ADMIN action changes only the local shop currency. No
    // earned-win counters, rank, perks, gold, tokens or inventory are changed.
    public static function adminBalance(dm:Object):Number {
        if(!guest(dm))return NaN;
        var s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s)return 0;
        if(s.version!=1)return NaN;
        var coins:Number=s.hasOwnProperty("coins")?Number(s.coins):0;
        return isFinite(coins)&&coins>=0&&coins<=2000000000&&coins==Math.floor(coins)?coins:NaN;
    }
    public static function adjustAdminCoins(dm:Object,delta:int):uint {
        var sm:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
        if(!guest(dm)||LocalArenaMatch.active||sm.isBattleOpened())throw Error("Finish the battle first.");
        var root:Object=dm.guestSharedObject.data,old:Object=root.mechLocalArena,s:Object=old;
        var before:Number=adminBalance(dm);
        if(!isFinite(before)||Math.abs(delta)>1000000000)throw Error("Local arena balance unavailable.");
        if(!s)s=LocalArena.fresh();
        if(s.pending)throw Error("Open Arena to clear an unfinished match first.");
        var hadCoins:Boolean=s.hasOwnProperty("coins"),priorNative:uint=dm.myProfile.arenaCoins;
        var next:Number=Math.max(0,Math.min(2000000000,before+delta));
        if(next==before)return uint(before);
        try {
            root.mechLocalArena=s;s.coins=next;dm.myProfile.arenaCoins=uint(next);
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Local arena storage unavailable.");
            status="ADMIN local arena coins "+next;
            return uint(next);
        }catch(e:Error) {
            if(hadCoins)s.coins=before;else delete s.coins;
            if(old)root.mechLocalArena=old;else delete root.mechLocalArena;
            dm.myProfile.arenaCoins=priorNative;
            try{dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
        return uint(before);
    }
    // Exact native result card uses ceil, +50% for wins and +100%
    // for played losses. Premium is snapshotted at settlement; surrender
    // remains unpaid, and the MIX item count is not multiplied.
    public static function premiumAmount(base:uint,won:Boolean,premium:Boolean):uint {
        return premium?uint(Math.ceil(Number(base)*(won?1.5:2))):base;
    }
    public static function premiumActive():Boolean {
        try { var dm:Object=data(); return guest(dm)&&dm.isPremiumAccountActive(); }
        catch(e:Error){ return false; }
        return false;
    }
    public static function award(s:Object,rank:int,premium:Boolean=false,now:Number=NaN):uint {
        // Award only against the same UTC day used for the high-win quote.
        // Clock rollback keeps the later counter but never opens it early.
        if(remainingWins(s,now)==0)return 0;
        var before:Number=s.coins;
        s.dailyWins++;s.coins=Math.min(2000000000,Number(s.coins)+premiumAmount(COINS[Math.max(1,Math.min(25,rank))],true,premium));
        return uint(s.coins-before);
    }
    // Captured base PvP win/loss and original rank-19 result, rank-18 preview.
    // Other ranks use a conservative configurable reconstruction, not server odds.
    // One local MIX per first five wins is an explicit offline estimate.
    public static function winGold(s:Object,rank:int,now:Number=NaN):uint {
        rank=Math.max(1,Math.min(25,rank));
        return goldWithPerk(s,uint(remainingWins(s,now)>0?HIGH_GOLD[rank]:ORDINARY_GOLD[rank]));
    }
    // Native captured goldPVP skill is a percentage increase (1..23%).
    // Only the validated local paid level affects this own ranked payout.
    private static function goldWithPerk(s:Object,base:uint):uint {
        try {
            var dm:Object=data(),m:Object=dm.playerSkillsManager;
            if(!guest(dm)||m.getSkillIDByType("goldPVP")!=15)return base;
            if(!s||!(s.skills is Array)||s.skills.length<=15)return base;
            var level:Number=Number(s.skills[15]),skill:Object=m.skillsData[15];
            if(!isFinite(level)||level<1||level!=Math.floor(level)||level>skill.levelsTotal)return base;
            var bonus:Number=Number(skill.levelBonus[int(level)-1]);
            if(!isFinite(bonus)||bonus<0||bonus>23)return base;
            return uint(Math.round(base*(1+bonus/100)));
        }catch(e:Error){return base;}
        return base;
    }
    public static function lossGold(s:Object):uint {return goldWithPerk(s,250);}
    // Physically observed original rank-19 high win: 250 regular XP.
    // Other ranks are local balancing estimates; this is the regular base.
    public static function winXP(s:Object,rank:int,now:Number=NaN):uint {
        return remainingWins(s,now)>0?HIGH_XP[Math.max(1,Math.min(25,rank))]:100;
    }
    // Actual prediction samples: R23 two items, R18 three. Freeze local
    // item IDs in the same ranked settlement as the one visible MIX box.
    public static function queueMix(s:Object,rank:int,id:uint):void {
        if(!(s.mixClaims is Array))s.mixClaims=[];
        var count:int=int(MIX_CARDS[Math.max(1,Math.min(25,rank))]),cards:Array=[];
        for(var i:int=0;i<count;i++){
            // Rarity-first MIX emphasizes common items, unlike the free
            // pool's uniform IDs. The weight estimate is tunable.
            var roll:Number=Math.random()*100;
            var rarity:int=roll<MIX_RARITY[0]?0:roll<Number(MIX_RARITY[0])+Number(MIX_RARITY[1])?1:2;
            cards.push(OfflineCatalog.seasonPick(rarity,Math.random()));
        }
        s.mixClaims.push({match:id,cards:cards});
    }
    private static function mixQueue(dm:Object):Array {
        var s:Object=dm.guestSharedObject.data.mechLocalArena;
        return s&&s.mixClaims is Array?s.mixClaims:null;
    }
    public static function peekMix(dm:Object):Array {
        if(!guest(dm))return null;
        var q:Array=mixQueue(dm);if(!q||!q.length)return null;
        var row:Object=q[0];if(!row||!(row.cards is Array)||row.cards.length<2||row.cards.length>3)throw Error("Invalid local MIX reward");
        for each(var id:int in row.cards)if(!OfflineCatalog.imported(id)||!dm.itemsDB[id])throw Error("Unknown local MIX item");
        return row.cards.concat();
    }
    public static function backupMix(dm:Object):Array {return mixQueue(dm).concat();}
    public static function consumeMix(dm:Object):void {var q:Array=mixQueue(dm);if(!q||!q.length)throw Error("No saved MIX reward");q.shift();}
    public static function restoreMix(dm:Object,old:Array):void {dm.guestSharedObject.data.mechLocalArena.mixClaims=old;}
    public static function remainingWins(s:Object,now:Number=NaN):uint {
        if(isNaN(now))now=new Date().time;
        init(s,now);
        return Number(s.coinDay)==day(now)?DAILY_LIMIT-s.dailyWins:0;
    }
    public static function nextCoins(s:Object,rank:int,premium:Boolean=false):uint {return remainingWins(s)>0?Math.min(premiumAmount(COINS[Math.max(1,Math.min(25,rank))],true,premium),2000000000-Number(s.coins)):0;}
    // Presentation reads the exact local UTC cycle. No server time, odds or
    // reward values are manufactured here; midnight only resets daily wins.
    public static function dailyState(dm:Object):Object {
        if(!guest(dm))return null;
        var previous:Object=dm.guestSharedObject.data.mechLocalArena;
        var priorDay:Number=previous&&previous.hasOwnProperty("coinDay")?Number(previous.coinDay):-1;
        var s:Object=getState(dm);
        if(s && Number(s.coinDay)!=priorDay)dm.guestSharedObject.flush();
        return s;
    }
    public static function cycleDeadline(s:Object):Number {init(s);return (Number(s.coinDay)+1)*86400000;}
    public static function secondsUntilDeadline(deadline:Number):Number {
        return Math.max(0,Math.ceil((deadline-new Date().time)/1000));
    }
    private static var badgeOwner:Object;
    private static var lastBadgeCheck:int=-10000;
    public static function refreshMainBadge(menu:Object,force:Boolean=false):void {
        if(!menu||(!force&&!menu.parent))return;
        var now:int=getTimer();
        if(!force&&badgeOwner===menu&&now-lastBadgeCheck<1000&&now>=lastBadgeCheck)return;
        badgeOwner=menu;lastBadgeCheck=now;
        try {
            var dm:Object=data(), badge:Object=menu.mcPVPHighRewardsCounter;
            if(!badge)return;
            badge.visible=false;
            if(!guest(dm)||Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return;
            // Original 25 Dec capture explicitly supplies level 10. Respect
            // configured value; fallback to the captured threshold.
            var minimum:int=dm.getGeneralSetting("minPlayerLevelForPvPRewardsCounterInMainMenu",10);
            if(minimum>=0&&dm.myProfile.level<minimum)return;
            var s:Object=dailyState(dm);
            var count:uint=s?remainingWins(s):0;
            if(count>0){badge.text=String(count);badge.visible=true;}
        }catch(e:Error){trace("Local arena badge",e.message);}
    }
    public static function summary(s:Object):String {
        init(s);return "LOCAL COINS "+s.coins+" • DAILY WINS "+s.dailyWins+"/"+DAILY_LIMIT;
    }
    // Native UI callback is invoked after one durable local transaction.
    public static function upgrade(id:uint,callback:Function):void {
        var dm:Object=data(),s:Object,m:Object,priorCoins:Number,priorLevels:Array;
        var changed:Boolean=false,ok:Boolean=false,error:String="";
        try {
            if(LocalArenaMatch.active||!sync(dm))throw Error("Local skill shop unavailable");
            s=getState(dm);m=dm.playerSkillsManager;
            if(id>=m.skillsData.length||!m.skillsData[id].isEnabled||m.isSkillMaxed(id))throw Error("Skill unavailable or maxed");
            var cost:uint=m.getNextLevelCost(id);
            if(cost==0||cost>s.coins)throw Error("Not enough local arena coins");
            priorCoins=s.coins;priorLevels=s.skills.concat();
            s.coins-=cost;s.skills[id]=uint(s.skills[id])+1;changed=true;
            if(!sync(dm))throw Error("Local skill data unavailable");
            dm.saveGuestData("local arena upgrade");
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Local skill storage unavailable");
            ok=true;status="local skill "+id+" level "+s.skills[id]+"; cost "+cost;
        }catch(e:Error){
            error=e.message;
            if(changed)try{s.coins=priorCoins;s.skills=priorLevels;sync(dm);dm.saveGuestData("local arena rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
            status="local skill "+error;
        }
        if(callback!=null)callback(id,ok,error);
    }

}
}
