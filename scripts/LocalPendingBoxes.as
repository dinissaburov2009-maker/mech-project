package {
    // A native freePackages entry and immutable preselected cards are saved in
    // the same guest transaction. Legacy entries are never fabricated or migrated.
    public class LocalPendingBoxes {
        private static const KEY:String="mechPendingBoxQueue";
        private static function queue(dm:Object):Array {
            var raw:*=dm.guestSharedObject.data[KEY];
            if(raw===undefined)return [];
            if(!(raw is Array))throw Error("Invalid pending box storage");
            return raw;
        }
        public static function backup(dm:Object):* {return dm.guestSharedObject.data[KEY];}
        public static function restore(dm:Object,prior:*):void {
            if(prior===undefined)delete dm.guestSharedObject.data[KEY];else dm.guestSharedObject.data[KEY]=prior;
        }
        public static function fits(dm:Object,cards:Array):Boolean {
            var lim:Object=dm.myProfile.inventorySizeState;
            if(!lim||lim.maxSize<=0||lim.isInGracePeriod())return true;
            var count:int=0,ignore:Boolean=dm.getGeneralSetting("ignoreKitsForInventoryLimit",1)!=0;
            for each(var card:int in cards) {
                if(!dm.itemsDB[card])throw Error("Unknown pending box item");
                if(!ignore||dm.itemsDB[card].type!="kit")count++;
            }
            return dm.getNumOfInventoryItemsForInventorySize()+count<=lim.maxSize;
        }
        private static function valid(dm:Object,id:int,cards:Array,source:String):Boolean {
            if(!cards||!cards.length)return false;
            if(source=="paid") {
                if(id!=2&&id!=5||cards.length!=(id==5?5:1))return false;
            }else if(source=="timed") {
                if(id!=1000&&id!=701||cards.length!=(id==701?2:1))return false;
            }else if(source=="level-epic") {
                if(id!=3||cards.length!=1||!OfflineCatalog.chapterRewardContains(int(cards[0]),false)||OfflineCatalog.chapterRewardContains(int(cards[0]),true))return false;
            }else if(source=="level-premium") {
                if(id!=2||cards.length!=1||!OfflineCatalog.chapterRewardContains(int(cards[0]),false))return false;
            }else if(source=="level-milestone") {
                if(id!=3||cards.length!=1||[11841,13301].indexOf(int(cards[0]))<0)return false;
            }else if(source=="daily") {
                if(id!=1&&id!=2||cards.length!=1)return false;
            }else return false;
            for each(var card:int in cards)if(!OfflineCatalog.imported(card)||!dm.itemsDB[card])return false;
            return true;
        }
        public static function enqueue(dm:Object,id:int,cards:Array,source:String):void {
            if(!valid(dm,id,cards,source))throw Error("Invalid pending box");
            if(id!=1000&&!dm.getGacheMachine(id))throw Error("Missing native box visual");
            var q:Array=queue(dm).concat();
            q.push({id:id,cards:cards.concat(),source:source});
            dm.guestSharedObject.data[KEY]=q;
            dm.myProfile.freePackages.push(id);
        }
        public static function claimable(dm:Object,id:int):Boolean {
            for each(var row:Object in queue(dm))if(row&&int(row.id)==id)return true;
            return false;
        }
        public static function peek(dm:Object,id:int):Array {
            var first:Object=null,count:int=0;
            for each(var row:Object in queue(dm))if(row&&int(row.id)==id) {
                if(!first)first=row;
                count++;
            }
            if(!first)return null;
            if(count>dm.myProfile.getFreePackageAmount(id)||!(first.cards is Array)||!valid(dm,id,first.cards,first.source))throw Error("Invalid pending box claim");
            return first.cards.concat();
        }
        public static function consume(dm:Object,id:int):void {
            var q:Array=queue(dm).concat();
            for(var i:int=0;i<q.length;i++)if(q[i]&&int(q[i].id)==id) {
                q.splice(i,1);dm.guestSharedObject.data[KEY]=q;return;
            }
            throw Error("Missing pending box");
        }
        public static function verify(dm:Object):Boolean {
            var q:Array=queue(dm),counts:Object={};
            for each(var row:Object in q) {
                if(!row||!(row.cards is Array)||!valid(dm,int(row.id),row.cards,row.source))throw Error("Pending row invalid");
                // AVM2 on mobile can convert undefined to the signed sentinel rather than zero.
                var key:String=String(int(row.id));
                if(counts.hasOwnProperty(key))counts[key]=Number(counts[key])+1;else counts[key]=1;
            }
            for(var idKey:String in counts)if(Number(counts[idKey])>dm.myProfile.getFreePackageAmount(int(idKey)))throw Error("Pending count mismatch");
            return true;
        }
    }
}
