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
