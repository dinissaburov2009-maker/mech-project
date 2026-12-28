// Disabled integration candidate. The same guest SharedObject holds the
// wallet and frozen weekly ledger. Never use a second store or award via UI.
// Call only from an audited offline weekly controller while idle.
package {
public class LocalRaidDurableWallet {
    private static const MAX:Number=2147483647;
    private static const KEY:String="mechLocalRaidSettlementV1";
    private static var inFlight:Boolean=false;
    private static var quarantined:Boolean=false;
    private static function integral(v:*):Boolean {return typeof v==="number"&&isFinite(v)&&Math.floor(v)===v&&v>=0&&v<=MAX;}
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function wallet(p:Object):Object {
        need(p&&integral(p.gold)&&integral(p.tokens)&&integral(p.tokens_bonus)&&p.tokens_bonus<=p.tokens,"Invalid local Raid wallet");
        return {gold:p.gold,tokens:p.tokens,tokens_bonus:p.tokens_bonus};
    }
    private static function equal(a:Object,b:Object):Boolean {
        return a.gold===b.gold&&a.tokens===b.tokens&&a.tokens_bonus===b.tokens_bonus;
    }
    // Required native save hook: AFTER constructing profile, BEFORE flush.
    // Preserve bonus token provenance rather than crediting any tokens.
    public static function saveBonus(raw:Object,live:Object):void {
        var w:Object=wallet(live);
        need(raw&&raw.gold===w.gold&&raw.tokens===w.tokens,"Native wallet snapshot mismatch");
        raw.tokens_bonus=w.tokens_bonus;
    }
    // Required native load hook: AFTER native token restoration.
    // Legacy profiles have no durable bonus field; keep native default;
    // a corrupt persisted bonus is not silently rewritten.
    public static function restoreBonus(raw:Object,live:Object):Boolean {
        need(raw&&live&&raw.tokens===live.tokens&&integral(raw.tokens),"Native wallet restore mismatch");
        if(!raw.hasOwnProperty("tokens_bonus"))return false;
        need(integral(raw.tokens_bonus)&&raw.tokens_bonus<=raw.tokens,"Invalid saved bonus tokens");
        live.tokens_bonus=raw.tokens_bonus;
        return true;
    }
    // Native weekly coordinator uses this SAME lock/quarantine and exact
    // guest SharedObject. Base must be the current native rebuilt rotation
    // and coordinator proposal, never a UI prize preview.
    public static function commitWeekly(store:Object,live:Object,base:Object,tx:Object,frozen:Object=null):Object {
        need(!inFlight&&!quarantined,"Raid storage needs a clean reload");
        need(store&&store.data&&store.data.profile&&base&&tx&&base.rotation&&
            base.hadSession is Boolean&&base.hadSettlement is Boolean,"Invalid weekly Raid transaction");
        var root:Object=store.data,raw:Object=root.profile,WK:String=LocalRaidWeeklyCoordinator.SESSION_KEY;
        need(raw.missionID==0&&!raw.mission_layout,"Existing campaign save must be preserved");
        need(root.hasOwnProperty(WK)===base.hadSession&&root.hasOwnProperty(KEY)===base.hadSettlement,
            "Weekly Raid save presence changed");
        var oldSession:Object=base.hadSession?root[WK]:base.session,oldLedger:Object=base.hadSettlement?root[KEY]:base.settlement;
        var old:Object=wallet(raw),current:Object=wallet(live);
        need(equal(old,current)&&(!frozen||equal(old,wallet(frozen))),"Save current game before weekly Raid");
        need(LocalRaidWeeklyCoordinator.valid(oldSession,base.rotation)&&LocalRaidSettlementDraft.valid(oldLedger)&&
            LocalRaidWeeklyCoordinator.matchesBase(oldSession,oldLedger,old,tx)&&
            LocalRaidWeeklyCoordinator.valid(tx.session,base.rotation)&&LocalRaidSettlementDraft.valid(tx.settlement)&&
            tx.session.revision===oldSession.revision+1&&tx.session.weekly.anchorMs===oldSession.weekly.anchorMs,
            "Stale or invalid weekly Raid proposal");
        var next:Object=old,putWallet:Boolean=tx.wallet!=null;
        if(putWallet){
            var pending:Object=oldSession.weekly.progress.pending,last:Object=tx.session.weekly.last,result:Object=tx.result;
            need(tx.expectedWallet!==null&&result&&pending&&oldSession.checkpoint&&tx.session.checkpoint===null&&last&&tx.network===false&&
                result.id===pending.id&&result.week===pending.week&&result.tier===pending.tier&&result.mapKey===pending.mapKey&&
                result.id===last.id&&result.week===last.week&&result.tier===last.tier&&result.mapKey===last.mapKey&&
                result.outcome===last.outcome&&result.scored===last.scored&&result.score===last.score&&result.ledger&&last.ledger&&
                result.ledger.firstClear===last.ledger.firstClear,"Unproved weekly Raid terminal");
            next=wallet(tx.wallet);
            if(tx.receipt){
                var r:Object=tx.receipt,b:Object=LocalRaidFirstClearEconomy.basePreview(r.tier);
                need(b&&tx.displayOnly===true&&tx.reward&&r.kind==="local-first-clear"&&r.policy===oldSession.policy&&
                    r.id===result.id&&r.week===result.week&&r.tier===result.tier&&
                    r.key==="raid-first-v1:"+r.week+":"+r.tier+":"+r.id&&
                    r.gold===b.gold&&r.tokens===b.tokens&&tx.reward.gold===b.gold&&tx.reward.tokens===b.tokens&&
                    result.scored===true&&result.outcome==="win"&&result.ledger.firstClear===true&&oldSession.weekly.progress.wonDay[pending.tier]===-1&&
                    next.gold===old.gold+b.gold&&next.tokens===old.tokens+b.tokens&&next.tokens_bonus===old.tokens_bonus+b.tokens,
                    "Invalid weekly Raid first-clear delta");
            }else need(!tx.reward&&tx.displayOnly===false&&equal(old,next)&&!(result.scored===true&&result.ledger.firstClear===true),"Unproved weekly Raid wallet delta");
        }else need(tx.expectedWallet===null&&!tx.reward&&!tx.receipt,"Unexpected weekly Raid reward");
        inFlight=true;
        var committed:Boolean=false,started:Boolean=false;
        try{
            root[WK]=tx.session;root[KEY]=tx.settlement;
            if(putWallet){raw.gold=next.gold;raw.tokens=next.tokens;raw.tokens_bonus=next.tokens_bonus;}
            started=true;
            need(store.flush()==="flushed","Raid save did not synchronously flush");
            committed=true;
            // Update the native driver's frozen pre-map baseline FIRST, so
            // later unbind cannot undo an already durable first-clear credit.
            if(putWallet){
                if(frozen){frozen.gold=next.gold;frozen.tokens=next.tokens;frozen.tokens_bonus=next.tokens_bonus;}
                live.gold=next.gold;live.tokens=next.tokens;live.tokens_bonus=next.tokens_bonus;
                need(equal(wallet(live),next),"Native wallet requires reload");
            }
            return tx;
        }catch(e:Error){
            if(!committed){
                if(base.hadSession)root[WK]=oldSession;else delete root[WK];
                if(base.hadSettlement)root[KEY]=oldLedger;else delete root[KEY];
                if(putWallet){raw.gold=old.gold;raw.tokens=old.tokens;raw.tokens_bonus=old.tokens_bonus;}
            }
            // Even if RAM setter failed AFTER commit, never roll disk back.
            // No second flush/retry or display on uncertain persistence.
            if(started)quarantined=true;
            throw e;
        }finally{inFlight=false;}
        return null;
    }
    // Only the pending record already present on disk may be claimed. A
    // preview, arbitrary rank row or caller-supplied wallet never qualifies.
    public static function pending(store:Object):Object {
        need(store&&store.data&&store.data.hasOwnProperty(KEY),"No durable Raid settlement");
        return LocalRaidSettlementDraft.pending(store.data[KEY]);
    }
    public static function claim(store:Object,live:Object,expectedKey:String):Object {
        need(!inFlight&&!quarantined,"Raid storage needs a clean reload");
        need(store&&store.data&&store.data.profile&&store.data.hasOwnProperty(KEY),"No durable Raid settlement");
        var root:Object=store.data,raw:Object=root.profile,oldState:Object=root[KEY];
        var old:Object=wallet(raw),current:Object=wallet(live);
        need(equal(old,current),"Save current game before Raid claim");
        var tx:Object=LocalRaidSettlementDraft.claim(oldState,old,expectedKey);
        if(!tx)return null;
        // Preflight native wallet shape/provenance before mutating anything.
        wallet(tx.wallet);
        inFlight=true;
        var committed:Boolean=false,started:Boolean=false;
        try {
            raw.gold=tx.wallet.gold;raw.tokens=tx.wallet.tokens;raw.tokens_bonus=tx.wallet.tokens_bonus;
            root[KEY]=tx.state;
            // Do not touch inventory, missions, XP or unrelated save fields.
            // One SharedObject flush commits both sides; no native save call
            // that rebuilds the profile or flushes a partial transaction.
            started=true;
            need(store.flush()==="flushed","Raid save did not synchronously flush");
            committed=true;
            live.gold=tx.wallet.gold;live.tokens=tx.wallet.tokens;live.tokens_bonus=tx.wallet.tokens_bonus;
            need(equal(wallet(live),tx.wallet),"Native wallet requires reload");
            return tx;
        }catch(e:Error){
            if(!committed){
                raw.gold=old.gold;raw.tokens=old.tokens;raw.tokens_bonus=old.tokens_bonus;root[KEY]=oldState;
                // Pending/throw can have uncertain disk status in AIR.
                // Do not auto-retry, grant, or animate. Restore the staged
                // object; require cold reload to reconcile the durable pair.
            }
            if(started)quarantined=true;
            throw e;
        }finally {inFlight=false;}
        return null;
    }
}
}
