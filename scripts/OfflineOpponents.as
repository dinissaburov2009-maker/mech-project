package {
import flash.utils.getDefinitionByName;

// Local-only procedural campaign opponent. The original server's full per-battle
// compositions were not captured; use the game's own generator and recorded PR.
// A failed or incompatible generated loadout never replaces the existing fallback.
public class OfflineOpponents {
    private static const PKG:String="net.battleMechsMulti.managers.";
    public static var status:String="waiting";
    private static var poolSource:Object;
    private static var activePool:Object;
    private static var modulePool:Array;
    private static var elementPool:Object={};
    // The local client still contains its old tutorial items and deprecated
    // modules. Build an active-only view of its public generator categories.
    // Swap only for the synchronous native call, always restore afterwards.
    private static function activeCategories(dm:Object):Object {
        if(poolSource===dm.itemsByTypeAndPowerRating && activePool) return activePool;
        poolSource=dm.itemsByTypeAndPowerRating; activePool={}; modulePool=[];elementPool={};
        for(var type:String in poolSource) {
            activePool[type]={};
            for(var rate:String in poolSource[type]) {
                var list:Array=[];
                for each(var id:Number in poolSource[type][rate]) {
                    var r:Object=dm.itemsDB[id];
                    if(r && !r.isDeprecated && OfflineCatalog.imported(id)) {
                        list.push(id);
                        if(type=="module" && r.specialStatus<=3) modulePool.push(r);
                    }
                }
                activePool[type][rate]=list;
            }
        }
        return activePool;
    }
    // The documented type restricts only this local campaign generator call.
    // Cache category views, preserving original modules and utility items.
    private static function withElement(dm:Object,pool:Object,element:int):Object {
        if(element<1||element>3)return pool;
        if(elementPool[element])return elementPool[element];
        var filtered:Object={};
        for(var type:String in pool){
            if(["torso","leg","sideWeapon","topWeapon","drone"].indexOf(type)<0){filtered[type]=pool[type];continue;}
            filtered[type]={};
            for(var rate:String in pool[type]){
                var ids:Array=[];
                for each(var id:Number in pool[type][rate]){
                    var r:Object=dm.itemsDB[id];
                    if(r&&(r.damageType==0||r.damageType==element))ids.push(id);
                }
                filtered[type][rate]=ids;
            }
        }
        elementPool[element]=filtered;return filtered;
    }
    // The native module chooser uses pre-reloaded level tables. If it selects
    // an old module record, use an active module with the same stat category
    // and nearest native item level, rather than importing a legacy module.
    private static function activeModule(old:Object):Number {
        if(!old) return 0;
        var best:Array=[], dist:Number=Infinity;
        for each(var r:Object in modulePool) {
            var match:Boolean=(old.HPBase>0 && r.HPBase>0) ||
              ((old.energyBase>0 || old.energyAddon>0) && (r.energyBase>0 || r.energyAddon>0)) ||
              ((old.heatBase>0 || old.heatAddon>0) && (r.heatBase>0 || r.heatAddon>0)) ||
              ((old.resist1>0 || old.resist2>0 || old.resist3>0) &&
               (r.resist1>0 || r.resist2>0 || r.resist3>0));
            if(!match) continue;
            var d:Number=Math.abs(r.level-old.level);
            if(d<dist) { best=[];dist=d; }
            if(d==dist) best.push(r.itemID);
        }
        return best.length?best[int(Math.random()*best.length)]:0;
    }
    private static const SLOTS:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4",
        "topWeapon1","topWeapon2","drone","shield","teleport","charge","harpoon","perk",
        "module1","module2","module3","module4","module5","module6","module7","module8","kit1","kit2"];
    public static function bounds(rating:Number):Array {
        if (!(rating>=1) || rating>150) return null;
        return [rating-(rating>=13 ? 3 : rating>=7 ? 2 : rating>=3 ? 1 : 0),rating];
    }
    private static function loadout(dm:Object,mech:Object):Array {
        if(!mech || !mech.torso || !mech.leg) { status="missing body"; return null; }
        var result:Array=[];
        for each(var slot:String in SLOTS) {
            var id:Number=Number(mech[slot]);
            if (!(id>0) || id>65535 || id!=Math.floor(id)) continue;
            var record:Object=dm.itemsDB[id];
            if(slot.indexOf("module")==0 && record && !OfflineCatalog.imported(id)) {
                id=activeModule(record); if(!(id>0)) { status="no active module "+slot; return null; }
                record=dm.itemsDB[id];
            }
            // Old tutorial art is not a broadly valid procedural pool. All
            // imported active records use the original modern graphic data.
            if(!record || record.isDeprecated || !OfflineCatalog.imported(id)) { status="nonactive "+slot+" "+id; return null; }
            var m:Array=/^(.*?)(\d+)$/.exec(slot);
            var type:String=m ? m[1] : slot;
            var equipment:int=m ? int(m[2]) : 0;
            if(record.type!=type) { status="type mismatch "+slot+" "+record.type; return null; }
            result.push([id,type,equipment]);
        }
        return result.length>=2 ? result : null;
    }
    // Testable entry for repeated native generation, no inventory mutation.
    public static function make(dm:Object,rating:Number,element:int=0):Array {
        var range:Array=bounds(rating);
        if(!range) return null;
        var oldPool:Object=dm.itemsByTypeAndPowerRating;
        var filtered:Object=withElement(dm,activeCategories(dm),element);
        for(var attempt:int=0;attempt<6;attempt++) {
            try {
                dm.itemsByTypeAndPowerRating=filtered;
                var result:Array=loadout(dm,dm.createSpecificMechStructure_ItemBased(range[0],range[1],element));
                if(result){
                    if(element>0){
                        var hasWeapon:Boolean=false;
                        for each(var part:Array in result)if((part[1]=="sideWeapon"||part[1]=="topWeapon")&&dm.itemsDB[part[0]].damageType==element)hasWeapon=true;
                        if(!hasWeapon)continue;
                    }
                    return result;
                }
            } catch(e:Error) { status="native generator "+e.message; }
            finally { dm.itemsByTypeAndPowerRating=oldPool; }
        }
        return null;
    }
    // Build an enemy-only vehicle using the exact original captured body and
    // leg records at the mission's PR. Keep the native two-weapon template;
    // the original server's exact weapons and element probabilities are unknown.
    private static function vehicleWeapon(dm:Object,pool:Object,type:String,range:Array,element:int):int {
        var options:Array=[];
        if(!pool[type])return 0;
        for(var rate:int=int(range[0]);rate<=int(range[1]);rate++){
            if(!pool[type][rate])continue;
            for each(var id:int in pool[type][rate]){
                var r:Object=dm.itemsDB[id];
                if(r&&r.damageType==element&&String(r.animation).substr(0,5)!="sword")options.push(id);
            }
        }
        return options.length?int(options[int(Math.random()*options.length)]):0;
    }
    private static function vehicle(dm:Object,pr:int,element:int):Array {
        var range:Array=bounds(pr);if(!range)return null;
        var allowed:Array=[1,2,3], sp:Object=dm.singlePlayerM;
        if(dm.myProfile.currentStoryID==0){
            if(dm.myProfile.mapProgress.length-2<sp.getBossSlotForChapter(0,1))allowed=[1];
            else if(dm.myProfile.mapProgress.length-2<sp.getBossSlotForChapter(0,2))allowed=[1,2];
        }
        if(element<1||element>3||allowed.indexOf(element)<0)element=allowed[int(Math.random()*allowed.length)];
        var parts:Array=OfflineVehicles.body(dm,dm.battleSubType,element,pr);
        if(!parts)return null;
        var pool:Object=activeCategories(dm), first:int=vehicleWeapon(dm,pool,"sideWeapon",range,element);
        if(!first)return null;
        var secondType:String=Math.random()<0.5?"sideWeapon":"topWeapon";
        var second:int=vehicleWeapon(dm,pool,secondType,range,element);
        if(!second){secondType="sideWeapon";second=vehicleWeapon(dm,pool,secondType,range,element);}
        if(!second)return null;
        parts.push([first,"sideWeapon",1],[second,secondType,2]);
        return parts;
    }
    public static function prepare(dm:Object,opponent:Number,mechNo:int):Boolean {
        // Normal local mech and vehicle encounters only. Bosses, raid and
        // tutorials keep their established paths; no player inventory is mutated.
        try {
            var T:Class=getDefinitionByName(PKG+"BMTutorialManager") as Class;
            if(Object(T).gi().isTutorialActive() || dm.player1PlayerID!=dm.LOCAL_PLAYER_ID ||
                opponent!=dm.LOCAL_OPPONENT_ID || dm.battleType!="mission" || ["mech","tank","jeep"].indexOf(dm.battleSubType)<0 ||
                dm.raidData.isRaidInProgress() || dm.computerMechStructures!=null || mechNo<1 || mechNo>3) return false;
            var mission:Object=dm.myProfile.getCurrentMission();
            var pr:Number=MechAdmin.campaignValue(6,dm.myProfile.currentStoryID,mission.campaignID,dm.myProfile.currentMissionMode);
            // Retain the original first-clear adjustment by the player's actual
            // rating; it applies only on normal difficulty and uncompleted slots.
            if(dm.myProfile.currentMissionMode==0 && !Object(getDefinitionByName(PKG+"singlePlayer.BMSinglePlayerManager")).gi().didCompleteSlot(dm.myProfile.currentStoryID,dm.myProfile.currentMissionSlot,0)) {
                var player:Object=dm.playersData[dm.player1PlayerID];
                var mult:Number=dm.campaignMissionRewardsRepository.getMissionDifficultyMultiplier(dm.myProfile.currentStoryID,mission.campaignID,dm.myProfile.currentMissionMode,dm.myProfile.mission_difficulty);
                if(mult>0 && player) pr=Math.max(pr,Math.ceil(player.getMechPowerRating(1,true)/mult*dm.minimalCampaignOpponentPowerRatingRatio));
            }
            pr=Math.min(150,pr);
            var story:int=dm.myProfile.currentStoryID;
            var element:int=LocalCampaignTeam.observedElement(dm.myProfile.currentStoryID,mission);
            var tile:int=LocalCampaignTeam.tileElement(dm);if(tile>0)element=tile;
            // Only an inferred same-location team label, not a recovered
            // 3v3 observation. Explicit typed tiles and own labels take priority.
            else if(story==3&&element==0)element=LocalCampaignTeam.observedElement(1,mission);
            var parts:Array;
            if(dm.battleSubType=="mech"){parts=make(dm,pr,element);if(!parts&&element>0)parts=make(dm,pr);}
            else {if(mechNo!=1)return false;parts=vehicle(dm,int(pr),element);}
            if(!parts) { status="fallback PR "+pr; return false; }
            // Stage only opponent inventory; commit it after every validated
            // item is successfully added through the native inventory method.
            var invKey:String="playerData"+opponent+"Inventory", counterKey:String="player"+opponent+"playerItemIDCounter";
            var staged:Object={}, previous:Number=dm[counterKey];
            if(mechNo>1) for(var key:String in dm[invKey]) staged[key]=dm[invKey][key];
            if(mechNo==1) dm[counterKey]=1;
            var color:Number=dm.myProfile.mission_colorID;
            try {
                for each(var part:Array in parts) {
                    var colored:Boolean=["torso","leg","sideWeapon","topWeapon","drone"].indexOf(part[1])>=0;
                    dm.addInventoryItem(opponent,staged,part[0],mechNo,part[1],part[2],colored?color:0,0);
                }
                dm[invKey]=staged;
            } catch(failure:Error) { dm[counterKey]=previous; throw failure; }
            status="native PR "+pr+", "+parts.length+" parts";
            return true;
        } catch(e:Error) { status="campaign fallback "+e.message; }
        return false;
    }
}
}
