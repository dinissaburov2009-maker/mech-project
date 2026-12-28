package {
    // Candidate offline clan milestones. Captured reward definitions, local
    // Saturday UTC season boundary (same anchor as LocalArenaSeason).
    // Only durable ranked wins after clan creation count. No ghost contribution,
    // fabricated online records, past-win migration or server connection.
    public class LocalClanRewards {
        public static const WEEK:Number=604800000;
        private static const SATURDAY:Number=172800000;
        private static const KEY:String="mechLocalClanRewards";
        private static const MAX:Number=2147483647;
        private static const RULES:Array=[
            [50,"box",801,"Clan fuel box"],
            [100,"item",11691,"Rare Power Unit"],
            [200,"tokens",10,"10 Tokens"],
            [500,"gold",20000,"20,000 Gold"],
            [1000,"tokens",50,"50 Tokens"],
            [2000,"box",806,"Clan Premium Box"],
            [5000,"tokens",100,"100 Tokens"],
            [10000,"box",806,"Clan Premium Box"],
            [20000,"tokens",100,"100 Tokens"]
        ];
        private static function integral(n:*,lo:Number,hi:Number):Boolean {
            return n is Number && isFinite(Number(n)) && Number(n)==Math.floor(Number(n)) && Number(n)>=lo && Number(n)<=hi;
        }
        public static function startAt(now:Number):Number {
            return SATURDAY+Math.floor((now-SATURDAY)/WEEK)*WEEK;
        }
        public static function rule(index:int):Array {
            if(index<0||index>=RULES.length)throw Error("Unknown clan milestone");
            return RULES[index].concat();
        }
        private static function clone(o:Object):Object {return JSON.parse(JSON.stringify(o));}
        private static function validWeek(v:*):Boolean {
            return integral(v,SATURDAY,8640000000000000) && (Number(v)-SATURDAY)%WEEK==0;
        }
        private static function valid(q:Object,created:Number):Boolean {
            if(!q||typeof q!="object"||q.version!==1||q.created!==created||!validWeek(q.start)||!integral(q.lastMatch,0,4294967295)||!(q.periods is Array)||!q.periods.length)return false;
            var last:Number=-1;
            for each(var p:Object in q.periods) {
                if(!p||typeof p!="object"||!validWeek(p.start)||Number(p.start)<=last||Number(p.start)>Number(q.start)||
                   !integral(p.wins,0,MAX)||!(p.claimed is Array)||p.claimed.length>RULES.length)return false;
                // Old week rows did not record losses. Optional denominator
                // remains a marked lower bound until a fresh tracked week.
                if(p.hasOwnProperty("battles")||p.hasOwnProperty("battlesExact")){
                    if(!integral(p.battles,Number(p.wins),MAX)||!(p.battlesExact is Boolean))return false;
                }
                var seen:Object={};
                for each(var j:* in p.claimed) {
                    if(!integral(j,0,RULES.length-1)||seen[String(j)]||Number(p.wins)<Number(RULES[int(j)][0])||RULES[int(j)][1]=="box")return false;
                    seen[String(j)]=true;
                }
                last=Number(p.start);
            }
            return last==Number(q.start);
        }
        // Pure reducer: old object never mutates; compact inactive periods.
        // New clan creation initializes this exact empty ledger atomically.
        // Old clans without any win ledger may already have lost matches;
        // recordBattle's conservative legacy bootstrap cannot claim 0 losses.
        public static function newLedger(created:Number,now:Number):Object {
            if(!integral(created,1,8640000000000)||!isFinite(now)||now<created*1000||now<SATURDAY)throw Error("Invalid clan creation clock");
            var start:Number=startAt(now);
            return {version:1,created:created,start:start,lastMatch:0,periods:[{start:start,wins:0,claimed:[],battles:0,battlesExact:true}]};
        }
        public static function record(old:Object,created:Number,match:Number,now:Number):Object {
            return recordBattle(old,created,match,now,true);
        }
        public static function recordBattle(old:Object,created:Number,match:Number,now:Number,won:Boolean):Object {
            if(!integral(created,1,8640000000000)||!integral(match,1,4294967295)||!isFinite(now)||now<SATURDAY||now<created*1000)return old;
            var start:Number=startAt(now),q:Object;
            if(old==null){q={version:1,created:created,start:start,lastMatch:0,periods:[{start:start,wins:0,claimed:[],battles:0,battlesExact:false}]};}
            else {
                if(!valid(old,created)||match<=Number(old.lastMatch)||start<Number(old.start))return old;
                q=clone(old);
                if(start>Number(q.start)) {
                    var prior:Object=q.periods[q.periods.length-1];
                    if(Number(prior.wins)<50)q.periods.pop();
                    q.start=start;q.periods.push({start:start,wins:0,claimed:[],battles:0,battlesExact:true});
                }
            }
            var current:Object=q.periods[q.periods.length-1];
            if(!current.hasOwnProperty("battles")){
                current.battles=Number(current.wins);current.battlesExact=false;
            }
            current.battles=Math.min(MAX,Number(current.battles)+1);
            if(won)current.wins=Math.min(MAX,Number(current.wins)+1);
            q.lastMatch=match;
            return q;
        }
        // Count only a finite verified denominator; never infer legacy losses.
        public static function battleLabel(p:Object):String {
            if(!p||!integral(p.wins,0,MAX))return "Weekly wins unavailable";
            if(p.battlesExact!==true||!integral(p.battles,Number(p.wins),MAX))return String(p.wins)+" wins / — battles";
            var percent:int=Number(p.battles)>0?int(Math.ceil(Number(p.wins)*100/Number(p.battles))):0;
            return p.wins+" / "+p.battles+" battles ("+percent+"%)";
        }
        public static function view(old:Object,created:Number,now:Number):Array {
            var start:Number=startAt(now);
            if(old==null)return [{start:start,wins:0,claimed:[],battles:0,battlesExact:false}];
            if(!valid(old,created))throw Error("Local clan rewards storage invalid");
            var out:Array=[];
            for each(var p:Object in old.periods)if(Number(p.wins)>=50||Number(p.start)==Math.max(start,Number(old.start)))out.push(clone(p));
            if(start>Number(old.start))out.push({start:start,wins:0,claimed:[],battles:0,battlesExact:true});
            return out;
        }
        public static function mark(old:Object,created:Number,start:Number,index:int):Object {
            var r:Array=rule(index);
            if(r[1]=="box")throw Error("Original box contents not verified; reward remains pending");
            if(!valid(old,created))throw Error("Local clan rewards storage invalid");
            var q:Object=clone(old);
            for each(var p:Object in q.periods)if(Number(p.start)==start){
                if(Number(p.wins)<Number(r[0]))throw Error("Milestone not reached");
                if(p.claimed.indexOf(index)>=0)throw Error("Reward already claimed");
                p.claimed.push(index); return q;
            }
            throw Error("Unknown local clan week");
        }
        private static function clan(dm:Object):Object {
            if(!dm||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject||!dm.myProfile)return null;
            var c:Object=dm.guestSharedObject.data.mechLocalClan;
            return c&&c.version==1&&c.members is Array&&integral(c.createdAt,1,8640000000000)?c:null;
        }
        public static function backup(dm:Object):* {return dm.guestSharedObject.data[KEY];}
        public static function restore(dm:Object,prior:*):void {
            if(prior===undefined)delete dm.guestSharedObject.data[KEY];else dm.guestSharedObject.data[KEY]=prior;
        }
        // Staged inside existing arena finish transaction. Caller owns flush and
        // rollback; invalid or stale ledger never blocks a legitimate arena win.
        public static function stageWin(dm:Object,id:uint,now:Number):void {stageBattle(dm,id,now,true);}
        public static function stageLoss(dm:Object,id:uint,now:Number):void {stageBattle(dm,id,now,false);}
        private static function stageBattle(dm:Object,id:uint,now:Number,won:Boolean):void {
            try {
                var c:Object=clan(dm);if(!c)return;
                var root:Object=dm.guestSharedObject.data,old:Object=root[KEY];
                var q:Object=recordBattle(old,Number(c.createdAt),id,now,won);
                if(q!==old)root[KEY]=q;
            }catch(e:Error){trace("Local clan milestone staging deferred",e.message);}
        }
        public static function weeks(dm:Object):Array {
            var c:Object=clan(dm);if(!c)return [];
            return view(dm.guestSharedObject.data[KEY],Number(c.createdAt),new Date().time);
        }
        private static function plus(v:*,delta:Number):Number {
            if(!integral(v,0,MAX)||Number(v)+delta>MAX)throw Error("Reward would exceed balance limit; claim later");
            return Number(v)+delta;
        }
        // Atomic manual claim of known exact currency/item. The native item is
        // added only if capacity permits. Boxes 801/806 are not substituted.
        public static function claim(dm:Object,start:Number,index:int):void {
            var c:Object=clan(dm);
            if(!c||LocalArenaMatch.active)throw Error("Clan rewards unavailable in battle");
            var root:Object=dm.guestSharedObject.data,p:Object=dm.myProfile,old:*=root[KEY],r:Array=rule(index);
            var q:Object=mark(old,Number(c.createdAt),start,index),amount:int=int(r[2]);
            var oldGold:Number=p.gold,oldEarned:Number=p.totalGoldGained,oldTokens:Number=p.tokens,oldBonus:Number=p.tokens_bonus;
            var player:Object=dm.myPlayerData,qty:int=player.items.length,counter:uint=player.playerItemIDCounter,newLength:int=p.newItemsPurchased.length;
            var added:uint=0;
            try {
                if(r[1]=="tokens"){
                    p.tokens=plus(p.tokens,amount);p.tokens_bonus=plus(p.tokens_bonus,amount);
                }else if(r[1]=="gold"){
                    p.gold=plus(p.gold,amount);p.totalGoldGained=plus(p.totalGoldGained,amount);
                }else if(r[1]=="item"){
                    if(!OfflineCatalog.imported(amount)||!dm.itemsDB[amount])throw Error("Original item unavailable");
                    if(!LocalPendingBoxes.fits(dm,[amount]))throw Error("Inventory full; reward remains pending");
                    added=dm.addPlayerItemDataToInventory(dm.player1PlayerID,amount,0,0,0,0);
                    var item:Object=dm.getPlayerItemData(dm.player1PlayerID,added);
                    if(!added||!item||int(item.itemID)!=amount||player.items.length!=qty+1)throw Error("Clan item grant mismatch");
                }else throw Error("Unsupported clan reward");
                root[KEY]=q;
                dm.saveGuestData("local clan reward");
                if(dm.guestSharedObject.flush()!="flushed"||root.profile.gold!=p.gold||root.profile.tokens!=p.tokens||
                   root.profile.totalGoldGained!=p.totalGoldGained||root.items.length!=player.items.length||
                   JSON.stringify(root[KEY])!=JSON.stringify(q))throw Error("Clan reward save unavailable");
            }catch(e:Error){
                restore(dm,old);p.gold=oldGold;p.totalGoldGained=oldEarned;p.tokens=oldTokens;p.tokens_bonus=oldBonus;
                player.items.length=qty;player.playerItemIDCounter=counter;player.updateExistingPlayerItemIDs();
                p.newItemsPurchased.length=newLength;
                try{dm.saveGuestData("local clan reward rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
                throw e;
            }
        }
    }
}
