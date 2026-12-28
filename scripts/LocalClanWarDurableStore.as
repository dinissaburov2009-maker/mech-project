// Disabled one-root SharedObject persistence helper. No wallet, prize or
// network operations. Native owner enforces raw idle campaign and explicit
// War scope; no public UI activation here. No retry after uncertain flush.
package {
public class LocalClanWarDurableStore {
    private static var inFlight:Boolean=false;
    private static var quarantined:Boolean=false;
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function rawIdle(store:Object):Boolean {
        return store&&store.data&&store.data.profile&&store.data.profile.missionID===0&&!store.data.profile.mission_layout;
    }
    public static function current(store:Object):Object {
        need(store&&store.data,"Invalid local War store");
        var s:Object=store.data[LocalClanWarCycle.KEY];
        if(!store.data.hasOwnProperty(LocalClanWarCycle.KEY))return null;
        need(LocalClanWarCycle.valid(s),"Invalid saved War state; preserve it");
        // Read-only by convention: model emits detached proposals, never edit
        // this object and never pass it to the native online war manager.
        return s;
    }
    private static function write(store:Object,next:Object):void {
        need(!inFlight&&!quarantined&&rawIdle(store)&&LocalClanWarCycle.valid(next),"War storage blocked; preserve save");
        var root:Object=store.data,key:String=LocalClanWarCycle.KEY,had:Boolean=root.hasOwnProperty(key),old:Object=root[key];
        inFlight=true;var started:Boolean=false;
        try{
            root[key]=next;started=true;
            need(store.flush()==="flushed","War save did not synchronously flush");
        }catch(e:Error){
            if(had)root[key]=old;else delete root[key];
            // AIR pending/exception may mean uncertain disk state. Do not
            // retry or display a battle/result on the stale memory snapshot;
            // require cold reload to reconcile exactly one durable root.
            if(started)quarantined=true;
            throw e;
        }finally{inFlight=false;}
    }
    public static function initialize(store:Object,s:Object):Boolean {
        need(rawIdle(store),"Finish the active campaign before War");
        if(store.data.hasOwnProperty(LocalClanWarCycle.KEY))return false;
        if(!LocalClanWarCycle.valid(s)||s.revision!==0||s.current!==null)return false;
        write(store,JSON.parse(JSON.stringify(s)));return true;
    }
    public static function commit(store:Object,proposal:Object):Boolean {
        need(rawIdle(store),"Finish the active campaign before War");
        var old:Object=current(store);
        if(!old||!LocalClanWarCycle.matchesBase(old,proposal))return false;
        write(store,JSON.parse(JSON.stringify(proposal.state)));return true;
    }
}
}
