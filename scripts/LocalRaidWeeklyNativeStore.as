// Explicit opt-in local weekly driver dependencies. Never re-use saved
// practice plans, fake a server rotation, or write a separate wallet store.
package {
public class LocalRaidWeeklyNativeStore {
    public static const ENABLED:Boolean=false;
    public static const SESSION:String="mechLocalRaidWeeklyV1";
    public static const SETTLEMENT:String="mechLocalRaidSettlementV1";
    private static const DAY:Number=86400000;
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function rawIdle(dm:Object):Boolean {
        var r:Object=dm&&dm.guestSharedObject?dm.guestSharedObject.data.profile:null;
        return dm&&dm.myProfile&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&(dm.gameType==1||dm.gameType==2)&&r&&r.missionID==0&&!r.mission_layout;
    }
    public static function practiceClear(dm:Object):Boolean {
        if(!rawIdle(dm))return false;
        var root:Object=dm.guestSharedObject.data,r:Object=root.mechLocalRaidMapPractice;
        if(!root.hasOwnProperty("mechLocalRaidMapPractice"))return true;
        return r&&r.version===1&&r.hasOwnProperty("pending")&&r.pending===null;
    }
    public static function practiceBlockedByWeekly(dm:Object):Boolean {
        var root:Object=dm.guestSharedObject.data;
        if(!root.hasOwnProperty(SESSION))return false;
        var s:Object=root[SESSION];
        return !s||s.version!==1||!s.hasOwnProperty("checkpoint")||s.checkpoint!==null||
            !s.weekly||!s.weekly.progress||s.weekly.progress.pending!==null;
    }
    private static function build(dm:Object):Object {
        // Rebuild every plan from the trusted, native catalog-reviewed
        // sources. A saved JSON map or practice record is never an input.
        var keys:Array=OfflineRaidVisualCandidates.keys();
        need(keys&&keys.length===4,"Missing reviewed local Raid maps");
        var entries:Array=[{plan:LocalRaidMapPlan.build(OfflineRaid468.snapshot()),multiplier:1},
            OfflineRaidVisualCandidates.review(dm,keys[0]),OfflineRaidVisualCandidates.review(dm,keys[1]),
            {plan:LocalRaidMapPlan.build(OfflineRaid.snapshot()),multiplier:1},
            OfflineRaidVisualCandidates.review(dm,keys[2]),OfflineRaidVisualCandidates.review(dm,keys[3])];
        var rotation:Object=LocalRaidWeeklyCoordinator.rotation(entries),plans:Array=[];
        for each(var e:Object in entries)plans.push(e.plan);
        return {rotation:rotation,plans:plans};
    }
    public static function read(dm:Object,now:Number):Object {
        need(ENABLED&&rawIdle(dm)&&practiceClear(dm),"Weekly Raid unavailable or saved practice must finish");
        need(isFinite(now)&&Math.floor(now)===now&&now>=0&&now<=8640000000000000,"Invalid local Raid clock");
        var trusted:Object=build(dm),root:Object=dm.guestSharedObject.data;
        var hadSession:Boolean=root.hasOwnProperty(SESSION),hadSettlement:Boolean=root.hasOwnProperty(SETTLEMENT);
        // Personal local cycle begins on the UTC day of first enrollment;
        // anchor persists forever. Original server weekly reset is unknown.
        var anchor:Number=Math.floor(now/DAY)*DAY,s:Object;
        var ledger:Object=hadSettlement?root[SETTLEMENT]:LocalRaidSettlementDraft.fresh();
        need(LocalRaidSettlementDraft.valid(ledger),"Invalid local Raid settlement; preserve it");
        if(hadSession){
            need(hadSettlement,"Missing local Raid settlement; preserve it");
            s=root[SESSION];
            need(LocalRaidWeeklyCoordinator.valid(s,trusted.rotation)&&s.weekly.anchorMs%DAY===0,
                "Invalid or changed local Raid cycle/rotation; preserve it");
        }else{
            // A prior finalized ledger cannot be assigned a fresh personal
            // epoch; no automatic import, timestamp change or repricing.
            need(ledger.lastFinalized===-1&&ledger.entries.length===0,"Existing settlement has no matching local Raid session; preserve it");
            s=LocalRaidWeeklyCoordinator.fresh(now,anchor,trusted.rotation);
        }
        return {session:s,settlement:ledger,hadSession:hadSession,hadSettlement:hadSettlement,
            rotation:trusted.rotation,plans:trusted.plans};
    }
    public static function commit(dm:Object,base:Object,tx:Object,frozen:Object=null):Object {
        need(ENABLED&&rawIdle(dm)&&practiceClear(dm),"Weekly Raid storage unavailable");
        return LocalRaidDurableWallet.commitWeekly(dm.guestSharedObject,dm.myProfile,base,tx,frozen);
    }
    // Only persist observation when a real logical clock or frozen-ledger
    // change occurs; do not generate one write per menu refresh. Fresh
    // preview without a first reservation creates no saved personal cycle.
    public static function observe(dm:Object,now:Number):Object {
        var base:Object=read(dm,now);
        if(!base.hadSession)return base;
        var tx:Object=LocalRaidWeeklyCoordinator.observe(base.session,base.settlement,base.rotation,now);
        if(JSON.stringify(tx.session.weekly)!==JSON.stringify(base.session.weekly)||
            JSON.stringify(tx.settlement)!==JSON.stringify(base.settlement)){
            commit(dm,base,tx);
            return read(dm,now);
        }
        return base;
    }
    public static function wallet(dm:Object):Object {
        // The atomic wallet transaction independently verifies shape and
        // exact live/raw/frozen equality before any write.
        var p:Object=dm.guestSharedObject.data.profile;
        return {gold:p.gold,tokens:p.tokens,tokens_bonus:p.tokens_bonus};
    }
}
}
