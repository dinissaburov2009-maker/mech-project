package {
    // Candidate extension only. Native integration anchors are intentionally separate.
    public class LocalDailyQuests {
        public static const VERSION:int=1;
        public static function today(ms:Number):int {return int(Math.floor(ms/86400000));}
        private static function finiteWhole(n:Number,limit:Number=2147483647):Boolean {
            return isFinite(n)&&n>=0&&n<=limit&&Math.floor(n)==n;
        }
        private static function copy(x:Object):Object {return x==null?null:JSON.parse(JSON.stringify(x));}
        private static function restore(root:Object,key:String,old:*):void {
            if(old===undefined)delete root[key];else root[key]=old;
        }
        private static function check(ok:Boolean,why:String):void {if(!ok)throw Error(why);}
        // This read-only migration can establish at most three actual recorded wins.
        // Old history is bounded to 50 records, so do not claim that it is exhaustive.
        public static function arenaWins(s:Object,day:int):int {
            if(!s)return 0;
            if(s.hasOwnProperty("questWinDay")){
                if(!finiteWhole(Number(s.questWinDay))||!finiteWhole(Number(s.questWins),3))return 0;
                if(Number(s.questWinDay)>day)return 0; // clock rollback does not reopen yesterday
                if(Number(s.questWinDay)==day)return int(s.questWins);
                return 0;
            }
            if(!(s.history is Array))return 0;
            var count:int=0,seen:Object={};
            for each(var h:Object in s.history){
                if(!h||h.result!="win"||!finiteWhole(Number(h.id),4294967295)||Number(h.id)==0||
                   !finiteWhole(Number(h.at),9007199254740991)||Math.floor(Number(h.at)/86400)!=day||seen[String(h.id)])continue;
                seen[String(h.id)]=true;if(++count==3)return count;
            }
            return count;
        }
        // Call before appending the new genuine win; LocalArenaMatch already snapshots the
        // entire s object, so this follows exactly the existing rank/reward rollback.
        public static function recordRankedWin(s:Object,ms:Number):void {
            var day:int=today(ms);
            if(s.hasOwnProperty("questWinDay")&&Number(s.questWinDay)>day)return;
            var n:int=arenaWins(s,day);
            s.questWinDay=day;s.questWins=Math.min(3,n+1);
        }
        public static function fusionCount(root:Object,day:int):int {
            var s:Object=root.mechDailyFusion;
            return s&&s.version==VERSION&&Number(s.day)==day&&finiteWhole(Number(s.count),15)?int(s.count):0;
        }
        public static function stageFusion(root:Object,day:int,amount:int):void {
            check(amount>=0&&amount<=1000,"Invalid fusion materials");
            if(amount==0)return;
            var prior:Object=root.mechDailyFusion;
            if(prior&&Number(prior.day)>day)return;
            root.mechDailyFusion={version:VERSION,day:day,count:Math.min(15,fusionCount(root,day)+amount)};
        }
        // Cumulative offset is staged alongside ADMIN inventory changes and MUST roll
        // back with those changes. It excludes direct grants from existing Collector.
        public static function adminOffset(root:Object):Number {
            if(!root.hasOwnProperty("mechDailyAdminOffset"))return 0;
            var raw:*=root.mechDailyAdminOffset,n:Number=Number(raw);
            check(raw is Number&&finiteWhole(n,4294967295),"Invalid admin offset");return n;
        }
        public static function stageAdminGrant(root:Object,delta:Number):void {
            check(finiteWhole(delta,4294967295),"Invalid admin count");
            if(delta==0)return;
            var n:Number=adminOffset(root)+delta;
            check(finiteWhole(n,4294967295),"Admin count overflow");root.mechDailyAdminOffset=n;
        }
        // Native cold loading rebuilds the allocator from the highest
        // surviving inventory ID. Subtract grant DELTAS, not lifetime offset
        // from an allocator that can decrease after consuming/selling items.
        public static function collectorDelta(beforeRaw:Number,nowRaw:Number,beforeAdmin:Number,nowAdmin:Number):Number {
            if(!finiteWhole(beforeRaw,4294967295)||!finiteWhole(nowRaw,4294967295)||
               !finiteWhole(beforeAdmin,4294967295)||!finiteWhole(nowAdmin,4294967295)||
               nowRaw<beforeRaw||nowAdmin<beforeAdmin)return 0;
            return Math.max(0,nowRaw-beforeRaw-(nowAdmin-beforeAdmin));
        }
        // Only authoritative guest claim marks from this UTC day count; native UI state
        // and button clicks do not. Champion is level-8 gated by the captured quest row.
        public static function allFourClaims(root:Object,day:int):int {
            var marks:Object=root.mechQuestClaims,n:int=0;
            if(marks)for each(var id:int in [1,2,3,4])if(marks.hasOwnProperty(String(id))&&Number(marks[id])==day)n++;
            return n;
        }
        private static function persist(dm:Object,label:String):void {
            dm.saveGuestData(label);check(dm.guestSharedObject.flush()=="flushed",label+" flush");
        }
        // Older original low-level login capture exposes #6 at player levels 1–7.
        // Level 8 unlocks Warrior and the high-level #5 row. Keep the two rows
        // mutually exclusive for a given local UTC reward day, including 7→8
        // after a claim. This is a conservative local anti-duplicate policy.
        public static function championID(level:int):int {return level>=8?5:6;}
        public static function allThreeClaims(root:Object,day:int):int {
            var marks:Object=root.mechQuestClaims,n:int=0;
            if(marks)for each(var id:int in [1,3,4])if(marks.hasOwnProperty(String(id))&&Number(marks[id])==day)n++;
            return n;
        }
        public static function championClaims(root:Object,day:int,level:int):int {
            return level>=8?allFourClaims(root,day):allThreeClaims(root,day);
        }
        public static function championPaid(root:Object,day:int):Boolean {
            var marks:Object=root.mechQuestClaims;
            return Boolean(marks&&(Number(marks[5])==day||Number(marks[6])==day));
        }
        // The native mutation callback must ONLY call updateUpgradeChanges, not the
        // success animation, save, or onUpgardeComplete. Call from offline non-tutorial
        // handler with native param3 (boost vs transform); UI only after durable return.
        // Source records are checked before mutation and exact removal after mutation.
        public static function commitFusion(dm:Object,targetID:Number,sourceIDs:Array,isBoost:Boolean,mutation:Function,day:int):int {
            var root:Object=dm.guestSharedObject.data,p:Object=dm.myProfile,holder:Object=dm.myPlayerData;
            check(dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&holder&&holder.items is Array&&sourceIDs&&sourceIDs.length>0&&sourceIDs.length<=1000,"Fusion scope");
            var items:Array=holder.items,oldItems:Array=items.concat(),oldGold:Number=p.gold;
            var target:Object=dm.getPlayerItemData(dm.player1PlayerID,targetID);
            check(target!=null&&isFinite(oldGold)&&oldGold>=0,"Fusion target/gold");
            var itemID:*=target.itemID,power:*=target.power,color:*=target.colorID;
            var seen:Object={},count:int=0,oldCounter:Number=holder.playerItemIDCounter;
            var beforeFusion:*=root.mechDailyFusion;
            for each(var raw:* in sourceIDs){
                var id:Number=Number(raw);
                check(finiteWhole(id,4294967295)&&id>0&&id!=targetID&&!seen[String(id)],"Invalid/duplicate source");
                var row:Object=dm.getPlayerItemData(dm.player1PlayerID,id);
                check(row!=null&&dm.itemsDB[row.itemID]!=null,"Unavailable source");
                seen[String(id)]=true;
                if(isBoost&&!dm.itemsDB[row.itemID].isColorKit&&!dm.itemsDB[row.itemID].isAscensionKit)count++;
            }
            try{
                mutation();
                check(holder.items===items&&items.length==oldItems.length-sourceIDs.length&&holder.playerItemIDCounter==oldCounter,"Fusion removal count");
                for each(raw in sourceIDs)check(dm.getPlayerItemData(dm.player1PlayerID,Number(raw))==null,"Source still present");
                check(dm.getPlayerItemData(dm.player1PlayerID,targetID)===target&&Number(p.gold)>=0&&Number(p.gold)<=oldGold,"Fusion target/gold changed unexpectedly");
                if(count>0)check(target.itemID!=itemID||target.power!=power,"No successful boost");
                holder.updateExistingPlayerItemIDs();
                stageFusion(root,day,count);
                persist(dm,"local fusion quest");
                check(root.profile.gold==p.gold&&root.items.length==items.length,"Fusion saved state mismatch");
                var savedTarget:Object=null;
                for each(var saved:Object in root.items){
                    check(!seen[String(saved.playerItemID)],"Consumed material in saved inventory");
                    if(saved.playerItemID==targetID)savedTarget=saved;
                }
                check(savedTarget!=null&&savedTarget.itemID==target.itemID&&savedTarget.power==target.power&&savedTarget.colorID==target.colorID,"Saved target mismatch");
                return count;
            }catch(e:Error){
                target.itemID=itemID;target.power=power;target.colorID=color;p.gold=oldGold;
                holder.items=items;items.length=0;for each(var old:Object in oldItems)items.push(old);
                holder.playerItemIDCounter=oldCounter;holder.updateExistingPlayerItemIDs();
                restore(root,"mechDailyFusion",beforeFusion);
                // Never report successful progress after rollback/failed flush.
                try{persist(dm,"local fusion quest rollback");}catch(rollback:Error){trace("Fusion rollback not durable",rollback.message);}
                throw e;
            }
            return 0;
        }
        // Called only after q.isReadyToClaim and local readyByID have both validated.
        // The native reward renderer can then animate the exact returned type/amount
        // using the existing prepaidQuest guard instead of crediting a second time.
        public static function claimDaily(dm:Object,id:int,day:int,reward:Object):Object {
            var root:Object=dm.guestSharedObject.data,p:Object=dm.myProfile;
            check(day==today(new Date().time),"Daily rollover");
            var expected:Object={1:["gold",5000],2:["battleCredits",20],3:["gold",4500],4:["gold",5000],5:["tokens",10],6:["tokens",10]};
            check(expected.hasOwnProperty(String(id))&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID,"Daily reward scope");
            var pair:Array=expected[id],kind:String=pair[0],amount:int=pair[1];
            for each(var k:String in ["gold","tokens","battleCredits","xp","nukes","clanCoins","clanBossTickets","arenaCoins","vanityCoins"]){
                var n:Number=Number(reward[k]);check(n==(k==kind?amount:0),"Unexpected reward type/amount");
            }
            check(reward.items!=null&&reward.items.length==0&&reward.boxes!=null&&reward.boxes.length==0&&!reward.hasBoxFragments&&!reward.levelUpData,"Unexpected reward item");
            var prior:*=root.mechQuestClaims,marks:Object=prior?copy(prior):{};
            check(!marks.hasOwnProperty(String(id))||Number(marks[id])<day&&Number(marks[id])!=-1,"Already claimed or future mark");
            if(id==5||id==6){
                var sibling:int=id==5?6:5;
                check(id==championID(int(p.level)), "Champion level gate");
                check(!marks.hasOwnProperty(String(sibling))||Number(marks[sibling])<day&&Number(marks[sibling])!=-1,"Champion already claimed or future mark");
                check(championClaims(root,day,int(p.level))==(id==5?4:3),"Champion locked");
            }
            if(id==2)check(p.level>=8&&arenaWins(root.mechLocalArena,day)==3,"Warrior locked");
            if(id==4)check(fusionCount(root,day)==15,"Engineer locked");
            check(finiteWhole(Number(p[kind]))&&Number(p[kind])+amount<=2147483647,"Reward overflow");
            var old:Number=p[kind],oldBonus:Number=p.tokens_bonus;
            if(kind=="tokens")check(finiteWhole(oldBonus)&&oldBonus+amount<=2147483647,"Bonus overflow");
            try{
                p[kind]+=amount;if(kind=="tokens")p.tokens_bonus+=amount;
                marks[id]=day;root.mechQuestClaims=marks;
                persist(dm,"daily quest reward");
                check(root.profile[kind]==p[kind]&&Number(root.mechQuestClaims[id])==day,"Daily quest saved state mismatch");
            }catch(e:Error){
                p[kind]=old;p.tokens_bonus=oldBonus;restore(root,"mechQuestClaims",prior);
                try{persist(dm,"daily quest rollback");}catch(rollback:Error){trace("Daily rollback not durable",rollback.message);}
                throw e;
            }
            return {type:kind,amount:amount};
        }
    }
}
