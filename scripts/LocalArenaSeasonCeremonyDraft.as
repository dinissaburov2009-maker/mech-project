package {
    // Read-only view selection over an already durable local weekly ledger.
    // No reroll, reward grant, rank reset, currency or native profile write.
    public class LocalArenaSeasonCeremonyDraft {
        private static const WEEK:Number=604800000;
        private static const SATURDAY:Number=172800000;
        private static const PRIZES:Array=[[25,500],[20,501],[15,502],[12,506],[10,503],[7,507],[5,504],[3,508],[1,505]];
        private static function whole(v:*,lo:Number,hi:Number):Boolean {
            return typeof v=="number"&&isFinite(Number(v))&&Math.floor(Number(v))===Number(v)&&Number(v)>=lo&&Number(v)<=hi;
        }
        private static function validStart(v:*):Boolean {
            return whole(v,SATURDAY,8640000000000000-WEEK)&&(Number(v)-SATURDAY)%WEEK===0;
        }
        private static function boxForRank(rank:int):int {
            var id:int=0;
            for each(var r:Array in PRIZES)if(rank<=int(r[0]))id=int(r[1]);
            return id;
        }
        private static function cardsOK(v:*):Boolean {
            if(!(v is Array)||v.length<3||v.length>4)return false;
            for each(var id:* in v)if(!whole(id,1,2147483647))return false;
            return true;
        }
        public static function same(a:Object,b:Object):Boolean {
            return a&&b&&a.key===b.key&&a.start===b.start&&a.highest===b.highest&&a.closing===b.closing&&
                a.rank===b.rank&&a.closingRank===b.closingRank&&a.box===b.box&&
                JSON.stringify(a.cards)===JSON.stringify(b.cards);
        }
        public static function choose(s:Object,packages:Array,ranks:Array,now:Number,ignored:Object=null):Object {
            if(!s||s.version!==1||!whole(s.progress,1,125)||!(packages is Array)||
                !(ranks is Array)||ranks.length!==126||ranks[0]!==0||ranks[1]!==25||ranks[125]!==1||
                !isFinite(now)||!s.season)return null;
            var q:Object=s.season;
            if(q.version!==1||!validStart(q.start)||q.deadline!==Number(q.start)+WEEK||now<Number(q.start)||
                !(q.closed is Array)||q.closed.length>12||!(q.rewards is Array))return null;
            // Do not infer missing history, create new prizes, or backfill rows.
            // If several complete unseen weeks exist, show newest first. Other
            // queued rewards remain independently claimable via the Shop.
            var result:Object=null;
            for each(var c:Object in q.closed){
                if(!c||!validStart(c.start)||c.deadline!==Number(c.start)+WEEK||Number(c.deadline)>Number(q.start)||
                    Number(c.deadline)>now||c.played!==true||!whole(c.highestProgress,1,125)||
                    !whole(c.closingProgress,1,Number(c.highestProgress))||!whole(c.rewardBox,500,508)||
                    (c.hasOwnProperty("ceremonySeen")&&c.ceremonySeen!==false))continue;
                // Refuse ambiguous archived rows even if one of them is malformed.
                var duplicate:int=0;
                for each(var other:Object in q.closed)if(other&&Number(other.start)===Number(c.start))duplicate++;
                if(duplicate!==1)continue;
                var rank:*=ranks[int(c.highestProgress)],closingRank:*=ranks[int(c.closingProgress)];
                if(!whole(rank,1,25)||!whole(closingRank,int(rank),25)||boxForRank(int(rank))!==int(c.rewardBox))continue;
                var matching:Object=null,count:int=0,credited:int=0;
                for each(var reward:Object in q.rewards)if(reward){
                    if(Number(reward.start)===Number(c.start)){count++;matching=reward;}
                    if(Number(reward.box)===Number(c.rewardBox)&&reward.credited===true)credited++;
                }
                if(count!==1||!matching||matching.start!==c.start||matching.box!==c.rewardBox||
                    matching.credited!==true||!cardsOK(matching.cards))continue;
                // Native freePackages is an Array of numeric IDs, or decimal
                // strings after a cold restore. Require exact count agreement
                // for this box ID across all credited local weekly records.
                var available:int=0;
                for each(var raw:* in packages)if(String(raw)===String(c.rewardBox))available++;
                if(credited<1||available!==credited)continue;
                var key:String=String(c.start)+":"+c.highestProgress+":"+c.closingProgress+":"+c.rewardBox;
                if(ignored&&ignored[key]===true)continue;
                var row:Object={key:key,start:c.start,highest:c.highestProgress,closing:c.closingProgress,
                    rank:rank,closingRank:closingRank,box:c.rewardBox,cards:matching.cards.concat()};
                if(!result||Number(row.start)>Number(result.start))result=row;
            }
            return result;
        }
        // Return only the exact existing row eligible at completion, without
        // changing it. The caller owns a best-effort marker-only flush.
        public static function completionRow(s:Object,packages:Array,ranks:Array,now:Number,shown:Object,ignored:Object=null):Object {
            var current:Object=choose(s,packages,ranks,now,ignored);
            if(!same(current,shown))return null;
            for each(var row:Object in s.season.closed)if(row.start===current.start)return row;
            return null;
        }
        // Acknowledge only presentation; the caller must first use completionRow.
        // On pending/throw, restore the exact previous marker in memory. An
        // uncertain disk result can at most suppress the animation after reload.
        public static function markSeen(row:Object,flush:Function):Boolean {
            if(!row||flush==null||(row.hasOwnProperty("ceremonySeen")&&row.ceremonySeen!==false))return false;
            var had:Boolean=row.hasOwnProperty("ceremonySeen"),old:*=row.ceremonySeen;
            try {
                row.ceremonySeen=true;
                if(flush()!=="flushed")throw Error("Season display marker pending");
                return true;
            }catch(e:Error){
                if(had)row.ceremonySeen=old;else delete row.ceremonySeen;
                return false;
            }
            return false;
        }
    }
}
