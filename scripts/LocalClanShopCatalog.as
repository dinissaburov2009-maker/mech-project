package {
    // Exact captured reference, not a local fake currency wallet.
    // The client must use an earned, authoritative clan coin source before spending.
    public final class LocalClanShopCatalog {
        public static function rows():Array {
            return [
                {id:1,type:2,sourceId:1,coins:300,name:"50,000 Gold",amount:50000},
                {id:2,type:4,sourceId:11740,coins:800,name:"Power Unit",rarity:"Epic",level:30,minPower:82270},
                {id:3,type:3,sourceId:7,coins:5000,name:"Lumberjack",starterPack:7002},
                {id:5,type:6,sourceId:3,coins:500,name:"Premium",hours:72},
                {id:6,type:1,sourceId:5,coins:2000,name:"Premium Pack",cards:5},
                {id:7,type:4,sourceId:11810,coins:50,name:"Iron Plating",rarity:"Rare",level:20,minPower:25840}
            ];
        }
        public static function kinRows():Array {
            return [
                {id:8,type:0,sourceId:2,kin:20,name:"2 Tokens",amount:2},
                {id:9,type:2,sourceId:1,kin:150,name:"50,000 Gold",amount:50000},
                {id:10,type:0,sourceId:10,kin:500,name:"10 Tokens",amount:10}
            ];
        }
        public static function find(id:int):Object {
            for each(var r:Object in rows())if(r.id==id)return r;
            return null;
        }
        public static function lumberjack():Object {
            return {packID:7002,mechColorID:7,torso:21011,leg:10411,
                sideWeapon1:0,sideWeapon2:16511,sideWeapon3:16061,sideWeapon4:18351,
                topWeapon1:19301,topWeapon2:0,drone:14381,charge:13391,harpoon:15031,teleport:10031,
                module1:11811,module2:12711,module3:12261,module4:12851,module5:0,module6:0,module7:0,module8:0};
        }
        // Display-only until a real validated clan wallet AND delivery path exist.
        public static function quote(id:int,earned:Number,walletReady:Boolean,deliveryReady:Boolean):Object {
            var r:Object=find(id);
            if(!r)return {allowed:false,reason:"Unknown clan shop item"};
            if(!walletReady)return {allowed:false,reason:"Clan coins are not available in this offline version",item:r};
            if(!deliveryReady)return {allowed:false,reason:"Reward delivery is not available",item:r};
            if(isNaN(earned)||!isFinite(earned)||earned<0||earned!=Math.floor(earned)||earned>2147483647)
                return {allowed:false,reason:"Invalid clan wallet",item:r};
            if(earned<r.coins)return {allowed:false,reason:"Not enough clan coins",item:r};
            return {allowed:true,item:r,cost:r.coins};
        }
    }
}
