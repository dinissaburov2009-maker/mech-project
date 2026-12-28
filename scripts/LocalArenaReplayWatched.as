// Local watched tick: mark only the exact persisted replay actually opened.
// Never modifies guest economy, match result, rank, gear or replay contents.
package {
public class LocalArenaReplayWatched {
    public static function isWatched(row:Object):Boolean {
        return Boolean(row&&row.replay&&row.replayWatched===true);
    }
    public static function mark(store:Object,row:Object,replay:Object):Boolean {
        if(!store||!store.data||!row||!replay||row.replay!==replay||
           !(row.id is Number)||!(store.data.mechLocalArena)||!(store.data.mechLocalArena.history is Array))return false;
        var state:Object=store.data.mechLocalArena,found:int=0;
        if(state.pending)return false;
        for each(var h:Object in state.history){
            if(h&&h.id===row.id){if(h!==row)return false;found++;}
        }
        if(found!==1)return false;
        if(isWatched(row))return true;
        var had:Boolean=row.hasOwnProperty("replayWatched"),old:*=row.replayWatched;
        try {
            row.replayWatched=true;
            if(store.flush()!=="flushed")throw Error("Replay badge storage unavailable");
            return true;
        }catch(e:Error){
            if(had)row.replayWatched=old;else delete row.replayWatched;
            return false;
        }
        return false;
    }
}
}
