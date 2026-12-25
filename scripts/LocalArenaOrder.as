package {
import flash.utils.getDefinitionByName;

public class LocalArenaOrder {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static function manager(n:String):Object{return Object(getDefinitionByName(PKG+n)).getInstance();}
    private static function rebuild(dm:Object,player:Object,original:Array,positions:Array):void {
        for(var i:int=0;i<player.items.length;i++){
            var slot:int=original[i];
            player.items[i].equipped=slot>0&&positions?positions[slot]:slot;
        }
        // Native helper reconstructs actual equipment from playerItemIDs,
        // including all six inventory slots at levels148/149, unlike the
        // old online ack's below-max cap of three structures.
        for(var m:int=1;m<=dm.inventoryMaxMechs;m++){
            dm.updateMechStructure(dm.LOCAL_PLAYER_ID,m);
            player.mechStructures[m].updateEquipmentIndicators();
        }
        player.updateMechsWeight();
    }
    public static function reorder(positions:Array):Boolean {
        var dm:Object=manager("BMDataManager"),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!sm.isScreenOpened(C.SCR_CHANGE_MECHS_ORDER))return false;
        var editor:Object=sm.screenChangeMechsOrder,player:Object=dm.myPlayerData,original:Array=[],changed:Boolean=false;
        try{
            if(LocalArenaMatch.active||LocalCampaignResume.pending(dm)!=null||!editor||!editor.parent||!positions||positions.length!=7||positions[0]!=0)
                throw Error("Invalid local mech order");
            var unlocked:int=LocalArena.unlocked(dm),max:int=dm.inventoryMaxMechs,seen:Object={};
            if(unlocked<2||unlocked>max||max>6)throw Error("Invalid unlocked slots");
            for(var i:int=1;i<=6;i++){
                var n:Number=Number(positions[i]);
                if(!isFinite(n)||n!=Math.floor(n)||n<1||n>6||seen[n]||(i<=unlocked?n>unlocked:n!=i))
                    throw Error("Invalid mech permutation");
                seen[n]=true;
            }
            var equippedKeys:Object={};
            for(i=0;i<player.items.length;i++){
                var p:Object=player.items[i],eq:int=p.equipped;
                if(eq<0||eq>max)throw Error("Invalid equipped slot");
                if(eq>0){
                    var it:Object=dm.itemsDB[p.itemID],key:String=eq+":"+p.equipmentType+":"+p.equipmentID;
                    if(!it||it.type!=p.equipmentType||equippedKeys[key])throw Error("Invalid equipped part");
                    equippedKeys[key]=true;
                }
                original.push(eq);
            }
            changed=true;rebuild(dm,player,original,positions);
            dm.saveGuestData("local arena mech order");
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Unable to save order");
            var saved:Array=dm.guestSharedObject.data.items;
            if(!saved||saved.length!=player.items.length)throw Error("Order inventory mismatch");
            for(i=0;i<saved.length;i++)if(saved[i].playerItemID!=player.items[i].playerItemID||saved[i].equipped!=player.items[i].equipped)
                throw Error("Order save mismatch");
            editor.mechsOrderChangeSuccess();return true;
        }catch(e:Error){
            if(changed)try{
                rebuild(dm,player,original,null);dm.saveGuestData("local arena mech order rollback");dm.guestSharedObject.flush();
            }catch(rollback:Error){}
            try {sm.removeScreen(C.SCR_CONFIRMATION);if(editor&&editor.parent)editor.mechsOrderChangeFailed();}catch(closeError:Error){}
            return true;
        }
        return true;
    }
}
}
