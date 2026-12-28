// A native raid claim's exact reward object -> exact presentation-only rows.
// This helper NEVER credits currency, creates a settlement or performs a save.
// Call arm() only after an independently durable claim. Not a public selector.
package {
import flash.utils.Dictionary;
public class LocalRaidPrepaidRewards {
    private static var pending:Object=null;
    private static const rows:Dictionary=new Dictionary(true);
    private static const owners:Dictionary=new Dictionary(true);
    private static var nextOwner:Number=0;
    private static function amount(v:*):Boolean {return typeof v=="number"&&isFinite(v)&&Math.floor(v)===v&&v>=0&&v<=2147483647;}
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    // Receipt is the durable LocalRaidSettlementDraft.claim result. Its
    // identity-bound display object is separate from the numeric receipt.
    public static function arm(reward:Object,receipt:Object):void {
        need(receipt&&receipt.receipt&&receipt.receipt.key is String&&
            receipt.receipt.key.indexOf("raid-final-v1:")===0&&receipt.receipt.key.length>14,"Invalid weekly Raid display receipt");
        armExact(reward,receipt);
    }
    // A separate first-clear route accepts only the native weekly terminal
    // transaction receipt, not a local practice or an arbitrary prize preview.
    public static function armFirst(reward:Object,receipt:Object):void {
        need(receipt&&receipt.receipt&&receipt.result,"Invalid first-clear Raid receipt");
        var r:Object=receipt.receipt,result:Object=receipt.result;
        need(r.kind==="local-first-clear"&&r.policy==="raid-local-merit-v1"&&
            amount(r.week)&&amount(r.tier)&&r.tier<=5&&amount(r.id)&&r.id>0&&
            r.key==="raid-first-v1:"+r.week+":"+r.tier+":"+r.id&&
            r.gold===[3000,5000,7000,9000,10000,12000][r.tier]&&r.tokens===[2,2,4,4,6,8][r.tier]&&
            result.id===r.id&&result.week===r.week&&result.tier===r.tier&&
            result.scored===true&&result.outcome==="win"&&result.ledger&&result.ledger.firstClear===true,
            "Invalid first-clear Raid receipt");
        armExact(reward,receipt);
    }
    private static function armExact(reward:Object,receipt:Object):void {
        need(pending===null,"Another Raid display is armed");
        need(reward&&receipt&&receipt.displayOnly===true&&receipt.network===false&&receipt.reward&&receipt.receipt&&
            amount(receipt.reward.gold)&&amount(receipt.reward.tokens)&&receipt.reward.gold+receipt.reward.tokens>0&&
            reward.gold===receipt.reward.gold&&reward.tokens===receipt.reward.tokens&&
            receipt.receipt.gold===reward.gold&&receipt.receipt.tokens===reward.tokens,"Invalid prepaid Raid display receipt");
        need(!reward.xp&&!reward.clanCoins&&!reward.battleCredits&&!reward.arenaCoins&&!reward.clanBossTickets&&
            !reward.vanityCoins&&!reward.nukes&&(!reward.items||reward.items.length===0)&&
            (!reward.boxes||reward.boxes.length===0)&&!reward.hasBoxFragments&&!reward.levelUpData,"Unsupported Raid display contents");
        pending={reward:reward,expected:[]};
        if(reward.gold>0)pending.expected.push({type:"gold",amount:reward.gold});
        if(reward.tokens>0)pending.expected.push({type:"tokens",amount:reward.tokens});
    }
    public static function clear(reward:Object):void {if(pending&&pending.reward===reward)pending=null;}
    // Called at the same native allocation boundary as the existing prepaid
    // quest binder, before screenDisplayReward.refreshScreen. Never binds an
    // equal-valued but different native BMRewardData or screen.
    public static function bind(reward:Object,owner:Object,allocated:Array):Boolean {
        if(!pending||pending.reward!==reward)return false;
        need(owner&&allocated&&allocated.length===pending.expected.length,"Unexpected native Raid reward rows");
        var seen:Dictionary=new Dictionary(true);
        for(var i:int=0;i<allocated.length;i++){
            var row:Object=allocated[i],expect:Object=pending.expected[i];
            need(row&&row.type===expect.type&&row.amount===expect.amount&&!seen[row]&&!rows[row],"Unexpected or duplicate Raid reward row");
            seen[row]=true;
        }
        if(!owners[owner])owners[owner]=++nextOwner;
        for each(var r:Object in allocated)rows[r]=owners[owner];
        // Clear armed context after successful binding; weak owner/row marks
        // remain so repeated native animation callbacks cannot credit again.
        pending=null;
        return true;
    }
    public static function consume(owner:Object,row:Object):Boolean {
        return Boolean(owner&&row&&owners[owner]&&rows[row]===owners[owner]);
    }
}
}
