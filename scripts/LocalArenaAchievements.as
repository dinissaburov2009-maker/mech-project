package {
    import flash.utils.getDefinitionByName;

    // Six original, lifetime Arena-win achievements. Progress comes only
    // from the durable v110 ranked settlement ledger; no inventory/admin,
    // campaign, practice, ghost, raid, bot-roster or session extrapolation.
    public class LocalArenaAchievements {
        private static const KEY:String="mechQuestClaims";
        private static const PKG:String="net.battleMechsMulti.managers.";
        private static const MAX:Number=2147483647;
        private static const IDS:Array=[4001,4002,4003,1040,1041,1042];
        private static const THRESHOLDS:Array=[1,3,5,50,100,1000];
        private static const PREVIOUS:Array=[0,4001,4002,0,1040,1041];
        private static const TOKENS:Array=[5,7,10,5,10,0];
        private static const FIXED_ITEM:int=11711;
        private static var busy:Boolean=false;
        private static function integral(n:*,lo:Number,hi:Number):Boolean {
            return n is Number && isFinite(Number(n)) && Number(n)==Math.floor(Number(n)) && Number(n)>=lo && Number(n)<=hi;
        }
        public static function supported(id:int):Boolean {return IDS.indexOf(id)>=0;}
        public static function rankedWins(dm:Object):Number {
            if(!dm||!dm.guestSharedObject||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)return 0;
            var s:Object=dm.guestSharedObject.data.mechLocalArena;
            if(!s||s.version!==1||!integral(s.wins,0,MAX)||!integral(s.losses,0,MAX)||
               !integral(s.sequence,0,4294967295)||Number(s.wins)+Number(s.losses)>Number(s.sequence)||
               !(s.history is Array)||s.history.length>50)return 0;
            var previous:Number=0,won:int=0,lost:int=0;
            for each(var h:Object in s.history){
                if(!h||!integral(h.id,1,Number(s.sequence))||Number(h.id)<=previous||
                   ["win","loss"].indexOf(h.result)<0)return 0;
                previous=Number(h.id);
                if(h.result=="win")won++;else lost++;
            }
            if(won>Number(s.wins)||lost>Number(s.losses))return 0;
            return Number(s.wins);
        }
        private static function earned(mark:*,id:int):Boolean {
            return mark!=null&&typeof mark=="object"&&!(mark is Array)&&mark[String(id)]===-1;
        }
        // Unlike the legacy quest mirror, these six use ONLY the same-save
        // claim marker as the source of truth. A stale separate quest SOL
        // cannot mark them rewarded after guest reset or failed commit.
        public static function syncPaid(paid:Object,mark:*):void {
            for each(var id:int in IDS){
                if(earned(mark,id))paid[id]=true;else delete paid[id];
            }
        }
        private static function rewardContract(index:int,reward:Object):Boolean {
            if(!reward||!reward.items||!reward.boxes||reward.boxes.length||reward.gold||reward.xp||
                reward.arenaCoins||reward.clanCoins||reward.clanBossTickets||reward.nukes||reward.vanityCoins||
                reward.battleCredits||reward.hasBoxFragments||reward.levelUpData)return false;
            if(index==5)return reward.tokens===0&&reward.items.length==1&&reward.items[0].itemID==FIXED_ITEM;
            return reward.tokens===TOKENS[index]&&reward.items.length==0;
        }
        private static function nextBalance(old:*,delta:Number):Number {
            if(!integral(old,0,MAX)||Number(old)+delta>MAX)throw Error("Reward exceeds balance limit");
            return Number(old)+delta;
        }
        // Claims only from the six verified rows. Native currency popup's
        // existing prepaid guard is used by the caller; fixed item card is
        // rendered separately and cannot call native inventory grant again.
        public static function claim(dm:Object,id:int,reward:Object):Object {
            var index:int=IDS.indexOf(id);
            if(index<0||busy||LocalArenaMatch.active||!dm||!dm.guestSharedObject||!dm.myProfile||
               dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)throw Error("Arena achievement unavailable");
            var screens:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
            if(screens.isScreenOpened("screenDisplayReward")||screens.isScreenOpened("screenItemCards"))throw Error("Finish the previous reward first");
            var root:Object=dm.guestSharedObject.data,p:Object=dm.myProfile,player:Object=dm.myPlayerData,prior:*=root[KEY];
            if(prior!=null&&(typeof prior!="object"||prior is Array))throw Error("Invalid achievement claims");
            if(earned(prior,id)||rankedWins(dm)<Number(THRESHOLDS[index])||
                (PREVIOUS[index]&&!earned(prior,int(PREVIOUS[index])))||!rewardContract(index,reward))throw Error("Arena achievement not ready");
            if(!player||!(player.items is Array)||!(p.newItemsPurchased is Array))throw Error("Inventory unavailable");
            var oldTokens:Number=p.tokens,oldBonus:Number=p.tokens_bonus,oldGold:Number=p.gold,oldXP:Number=p.XP,
                oldCount:int=player.items.length,counter:uint=player.playerItemIDCounter,oldNew:int=p.newItemsPurchased.length;
            var tok:int=int(TOKENS[index]),mark:Object=prior!=null?JSON.parse(JSON.stringify(prior)):{},added:uint=0;
            if(index==5) {
                var kit:Object=dm.itemsDB[FIXED_ITEM];
                if(!OfflineCatalog.imported(FIXED_ITEM)||!kit||kit.type!="kit"||kit.specialStatus!=2||kit.minPowerToHave!=0)
                    throw Error("Missing exact Epic Power Unit");
                if(!LocalPendingBoxes.fits(dm,[FIXED_ITEM]))throw Error("Inventory full; achievement remains claimable");
                if(!counter||counter>=4294967295||dm.getPlayerItemData(dm.player1PlayerID,counter))throw Error("Invalid item counter");
            }
            busy=true;
            try {
                if(tok){
                    p.tokens=nextBalance(oldTokens,tok);p.tokens_bonus=nextBalance(oldBonus,tok);
                }else {
                    added=dm.addPlayerItemDataToInventory(dm.player1PlayerID,FIXED_ITEM,0,0,0,0);
                    var nativeItem:Object=dm.getPlayerItemData(dm.player1PlayerID,added);
                    if(added!=counter||!nativeItem||nativeItem.itemID!=FIXED_ITEM||nativeItem.power!=0||nativeItem.equipped!=0||player.items.length!=oldCount+1)
                        throw Error("Exact achievement item grant mismatch");
                }
                mark[String(id)]=-1;root[KEY]=mark;
                dm.saveGuestData("local Arena achievement");
                if(dm.guestSharedObject.flush()!="flushed"||!root.profile||root.profile.tokens!=p.tokens||
                    root.profile.gold!=oldGold||root.profile.XP!=oldXP||!(root.items is Array)||root.items.length!=player.items.length||
                    !earned(root[KEY],id)||JSON.stringify(root[KEY])!=JSON.stringify(mark))throw Error("Arena achievement storage unavailable");
                if(added){
                    var savedItem:Object=root.items[oldCount];
                    if(!savedItem||savedItem.playerItemID!=added||savedItem.itemID!=FIXED_ITEM||savedItem.power!=0||savedItem.equipped!=0)
                        throw Error("Saved achievement item mismatch");
                }
                return {tokens:tok,itemID:added?FIXED_ITEM:0,playerItemID:added};
            }catch(e:Error){
                if(prior===undefined)delete root[KEY];else root[KEY]=prior;
                p.tokens=oldTokens;p.tokens_bonus=oldBonus;
                player.items.length=oldCount;player.playerItemIDCounter=counter;
                player.updateExistingPlayerItemIDs();p.newItemsPurchased.length=oldNew;
                try{dm.saveGuestData("local Arena achievement rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
                throw e;
            }finally{busy=false;}
            throw Error("Arena achievement unreachable");
        }
        public static function reveal(receipt:Object):void {
            if(!receipt||receipt.itemID!=FIXED_ITEM||!receipt.playerItemID)return;
            var sm:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
            // Exactly the same native card-reveal path used for fixed daily
            // and level-up cards; CUSTOM_ITEMS_BOX_ID=1001. Data is prepaid.
            sm.addScreen("screenItemCards");
            sm.screenItemCards.refreshScreen([FIXED_ITEM],[receipt.playerItemID],1001);
        }
    }
}
