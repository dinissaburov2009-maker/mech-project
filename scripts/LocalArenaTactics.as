package {

// Conservative local ranked opponent tactics. Native combat/replay owns
// every effect; this helper selects a reserve slot and queues exactly the
// existing one-AP switchMech action. Nothing is written to the save or HP.
public class LocalArenaTactics {
    private static var owner:Object;
    private static var ownerID:uint=0;
    private static var lastTurn:Number=-100;
    private static var count:int=0;
    private static var pendingFrom:int=0;
    private static var pendingTo:int=0;

    public static function reset():void {
        owner=null;ownerID=0;lastTurn=-100;count=0;pendingFrom=0;pendingTo=0;
    }

    private static function whole(v:*,lo:Number,hi:Number):Boolean {
        return typeof v=="number"&&isFinite(v)&&v==Math.floor(v)&&v>=lo&&v<=hi;
    }
    private static function row(dm:Object,battle:Object,bt:Object,pid:Number,iface:int,slot:int):Object {
        var r:Object=battle.mechBattleDatas[battle.getMechSlot(pid,slot)];
        if(!r||r.playerID!==pid||r.mechID!==slot||
           !whole(r.HP,1,2147483647)||!whole(r.HPMax,r.HP,2147483647)||
           !whole(r.energy,0,2147483647)||!whole(r.energyMax,0,2147483647)||
           !whole(r.heat,0,2147483647)||!whole(r.heatMax,1,2147483647)||
           !whole(r.bullets,0,2147483647)||!whole(r.rockets,0,2147483647)||
           r.HP!==bt.get_HP(iface,slot)||r.energy!==bt.get_energy(iface,slot)||
           r.heat!==bt.get_heat(iface,slot)||!r.mechStructure)return null;
        return r;
    }
    private static function itemAt(dm:Object,pid:Number,r:Object,key:String):Object {
        var ref:Number=Number(r.mechStructure[key]);
        if(!whole(ref,1,2147483647))return null;
        var pd:Object=dm.getPlayerItemData(pid,ref);
        return pd?dm.itemsDB[pd.itemID]:null;
    }
    // A likely useful reserve after it spawns on the current square, NOT a
    // declaration of legal firing. Only native AI will choose/fire the next
    // action. Native range counts intervening cells (adjacent == zero).
    private static function readyStrength(dm:Object,pid:Number,r:Object,gap:int):Number {
        var best:Number=0;
        if(!dm.maxEquipment||!r.usesMax||!r.uses)return 0;
        for(var kind:int=0;kind<2;kind++){
            var type:String=kind==0?"sideWeapon":"topWeapon";
            var cap:Number=Number(dm.maxEquipment[type]);
            if(!whole(cap,0,8))return 0;
            for(var k:int=1;k<=cap;k++){
                var key:String=type+k,it:Object=itemAt(dm,pid,r,key);
                if(!it||!whole(it.rangeBase,0,100)||!whole(it.rangeAddon,1,100)||
                   gap<it.rangeBase||gap>=it.rangeBase+it.rangeAddon||
                   !whole(it.costEnergy,0,2147483647)||!whole(it.costHeat,0,2147483647)||
                   !whole(it.bullets,0,2147483647)||!whole(it.rockets,0,2147483647)||
                   !whole(it.damageBase,0,2147483647)||!whole(it.damageAddon,0,2147483647)||
                   !whole(it.damageHeat,0,2147483647)||!whole(it.damageEnergy,0,2147483647)||
                   !whole(it.HPAddon,0,2147483647)||
                   r.energy<it.costEnergy||r.heat+it.costHeat>r.heatMax||
                   r.bullets<it.bullets||r.rockets<it.rockets)continue;
                var max:Number=Number(r.usesMax[key]),used:Number=Number(r.uses[key]);
                if(!whole(max,0,2147483647)||!whole(used,0,2147483647)||(max>0&&used>=max))continue;
                best=Math.max(best,it.damageBase+it.damageAddon/2+it.damageHeat+it.damageEnergy);
            }
        }
        return best;
    }
    private static function canLikelyFinish(dm:Object,pid:Number,r:Object,enemy:Object,candidates:Array):Boolean {
        for(var j:int=0;j<candidates.length;j++){
            var c:Object=candidates[j];
            if(!c||(c.type!="sideWeapon"&&c.type!="topWeapon")||!whole(c.equipmentID,1,8))continue;
            var it:Object=itemAt(dm,pid,r,c.type+c.equipmentID);
            if(!it||!whole(it.damageBase,0,2147483647)||!whole(it.damageType,1,3))continue;
            var resist:Number=Number(enemy["resist"+it.damageType]);
            if(isFinite(resist)&&resist==Math.floor(resist)&&Math.max(1,it.damageBase-resist)>=enemy.HP)return true;
        }
        return false;
    }
    // Pure decision. Health retreat needs an appreciably healthier reserve;
    // a pressure retreat also needs an affordable in-range reserve weapon.
    public static function choose(dm:Object,battle:Object,bt:Object,pid:Number,selected:int,team:int,rank:int):int {
        var active:Object=row(dm,battle,bt,pid,2,selected);
        var foeID:Number=dm.LOCAL_PLAYER_ID,foeSlot:Number=Number(dm.playersData[foeID].selectedMechID);
        if(!whole(foeSlot,1,team))return 0;
        var enemy:Object=row(dm,battle,bt,foeID,1,int(foeSlot));
        if(!active||!enemy||active.heat>active.heatMax||active.currentStepCode!==active.currentStepVisual||
           enemy.currentStepCode!==enemy.currentStepVisual||
           !dm.battleData||!dm.battleData.map||!whole(dm.battleData.map.stepsTotal,2,100)||
           !whole(active.currentStepCode,0,dm.battleData.map.stepsTotal-1)||
           !whole(enemy.currentStepCode,0,dm.battleData.map.stepsTotal-1)||
           active.currentStepCode===enemy.currentStepCode)return 0;
        var current:Array=battle.getWeaponsUnfired(pid,true,true,true,true,true);
        if(!current||canLikelyFinish(dm,pid,active,enemy,current))return 0;
        var wounded:Boolean=active.HP/active.HPMax<=(rank<=10?0.30:0.22);
        var energyLocked:Boolean=active.energyMax>0&&active.energy/active.energyMax<=0.15;
        var hot:Boolean=active.heat>=active.heatMax*0.90;
        var pressure:Boolean=rank<=10&&current.length==0&&(energyLocked||hot);
        if(!wounded&&!pressure)return 0;
        var gap:int=int(Math.abs(active.currentStepCode-enemy.currentStepCode)-1);
        var best:int=0,bestScore:Number=-1;
        for(var slot:int=1;slot<=team;slot++){
            if(slot==selected)continue;
            var r:Object=row(dm,battle,bt,pid,2,slot);
            if(!r||r.HP/r.HPMax<0.55||r.heat>r.heatMax)continue;
            var strength:Number=readyStrength(dm,pid,r,gap);
            var hpAdvantage:Boolean=r.HP>=active.HP*1.40&&r.HP-active.HP>=Math.max(50,active.HPMax*0.12);
            var recovered:Boolean=(!energyLocked||(r.energyMax>0&&r.energy/r.energyMax>=0.50))&&
                (!hot||r.heat/r.heatMax<=0.50);
            if(!(wounded&&hpAdvantage)&&!(pressure&&recovered&&strength>0&&r.HP>=active.HP*0.85))continue;
            // Keep a wounded reserve only if it can immediately act or if
            // the active mech is critically fragile. No loop racing on HP.
            if(strength<=0&&active.HP/active.HPMax>0.15)continue;
            var score:Number=r.HP+strength*2+(r.heatMax-r.heat)*0.20+r.energy*0.10;
            if(score>bestScore){bestScore=score;best=slot;}
        }
        return best;
    }
    public static function trySwitch(dm:Object,battle:Object,pid:Number,rank:int,matchID:uint,team:int,caller:String):Boolean {
        // The native caller is after the prior action/spawn has completed.
        // Match wrapper additionally proves active ranked local ownership.
        if(!matchID||rank<1||rank>15||(team!=2&&team!=3)||
           caller!="startNewActionSub"||!dm||!battle||!battle.parent||
           pid!==dm.LOCAL_OPPONENT_ID||dm.battleMechsPerPlayer!==team||
           battle.currentPlayerID!==pid||battle.opponentPlayerID!==dm.LOCAL_PLAYER_ID||
           battle.isFinishMoveActive||battle.isWaitingForFinishMove()||
           dm.computerActions!=null||dm.getInterfacePlayerID(pid)!==2||
           dm.getInterfacePlayerID(dm.LOCAL_PLAYER_ID)!==1||
           !whole(battle.currentTurn,3,2147483647))return false;
        var p:Object=dm.playersData[pid],bt:Object=battle.getBattleTurnData();
        if(!p||!bt||p.AP!==2||p.APMax!==2||bt.get_AP(2)!==2||!whole(p.selectedMechID,1,team)||
           p.selectedMechID!==bt.get_selectedMechID(2)||!dm.playersData[dm.LOCAL_PLAYER_ID]||
           dm.playersData[dm.LOCAL_PLAYER_ID].selectedMechID!==bt.get_selectedMechID(1))return false;
        if(owner!==battle||ownerID!==matchID){reset();owner=battle;ownerID=matchID;}
        var turn:Number=battle.currentTurn,selected:int=int(p.selectedMechID);
        // If a duplicate entry occurs before the already queued switch
        // spends AP, suppress a second native action, not the next AP.
        if(turn===lastTurn)return selected===pendingFrom&&pendingTo!==selected;
        if(count>=2||turn-lastTurn<4)return false;
        var dest:int=0;
        try{dest=choose(dm,battle,bt,pid,selected,team,rank);}catch(e:Error){trace("Local ranked switch preflight",e.message);return false;}
        if(!dest||dest===selected)return false;
        // Only native queue call: original switch consumes AP, records replay
        // and spawns the intact selected reserve. No call to remoteM.
        battle.switchMechLocally(dest);
        lastTurn=turn;pendingFrom=selected;pendingTo=dest;count++;
        return true;
    }
}
}
