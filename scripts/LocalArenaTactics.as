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
    // Context is a small adjustment to native legal scoring, not a second
    // combat calculator. Only return original candidate object identities.
    // Approximate raw item pressure is used for choices, never damage writes.
    public static function preferWeapon(dm:Object,battle:Object,pid:Number,weapons:Array,seed:uint,rank:int,resolver:Object):Object {
        if(rank<1||rank>10||!dm||!battle||!weapons||!weapons.length||!resolver||
           pid!==dm.LOCAL_OPPONENT_ID||battle.currentPlayerID!==pid||
           battle.opponentPlayerID!==dm.LOCAL_PLAYER_ID||battle.isFinishMoveActive||
           dm.computerActions!=null||dm.getInterfacePlayerID(pid)!==2||
           dm.getInterfacePlayerID(dm.LOCAL_PLAYER_ID)!==1||
           !whole(battle.currentTurn,1,2147483647))return null;
        var own:Object=dm.playersData[pid],foe:Object=dm.playersData[dm.LOCAL_PLAYER_ID],bt:Object=battle.getBattleTurnData();
        if(!own||!foe||!bt||!whole(own.selectedMechID,1,3)||!whole(foe.selectedMechID,1,3)||
           own.selectedMechID!==bt.get_selectedMechID(2)||foe.selectedMechID!==bt.get_selectedMechID(1))return null;
        var a:Object=row(dm,battle,bt,pid,2,int(own.selectedMechID));
        var b:Object=row(dm,battle,bt,dm.LOCAL_PLAYER_ID,1,int(foe.selectedMechID));
        if(!a||!b||a.heat>a.heatMax||!isFinite(a.generalDamageRatio)||a.generalDamageRatio<=0||a.generalDamageRatio>10)return null;
        var best:Object=null,bestScore:Number=-1e30,seen:Object={};
        for(var i:int=0;i<weapons.length;i++){
            var c:Object=weapons[i];
            if(!c||(c.type!="sideWeapon"&&c.type!="topWeapon")||!whole(c.equipmentID,1,8)||
               !(typeof c.damage=="number"&&isFinite(c.damage)&&c.damage>=0&&c.damage<=2147483647))return null;
            var key:String=c.type+c.equipmentID;
            if(seen[key])continue;
            var it:Object=itemAt(dm,pid,a,key);
            if(!it||!whole(it.damageBase,0,2147483647)||!whole(it.damageAddon,0,2147483647)||
               !whole(it.damageHeat,0,2147483647)||!whole(it.damageEnergy,0,2147483647)||
               !whole(it.damageType,1,3)||!whole(it.costEnergy,0,2147483647)||
               !whole(it.costHeat,0,2147483647)||!whole(it.HPAddon,-2147483647,2147483647))return null;
            var resist:Number=Number(b["resist"+it.damageType]);
            if(!isFinite(resist)||resist!=Math.floor(resist))return null;
            // Same native perk resolver and live damage ratio as stock shot.
            // Direct HP damage is separate from energy/heat pressure; shielded
            // enemy or zero base does not qualify as a likely guaranteed kill.
            var base:Number=Number(it.damageBase>0?resolver.getDamage(it.damageType,it.damageBase,pid):0);
            var addon:Number=Number(it.damageAddon>0?resolver.getDamage(it.damageType,it.damageAddon,pid):0);
            var heat:Number=Math.round(Number(resolver.getHeatDamage(it.damageHeat,pid))*a.generalDamageRatio);
            var energy:Number=Math.round(Number(resolver.getEnergyDamage(it.damageEnergy,pid))*a.generalDamageRatio);
            var hpCost:Number=Number(it.HPAddon<0?resolver.getHPCost(it.HPAddon,pid):0);
            if(!whole(base,0,2147483647)||!whole(addon,0,2147483647)||!whole(heat,0,2147483647)||
               !whole(energy,0,2147483647)||!whole(hpCost,-2147483647,0))return null;
            seen[key]=true;
            var score:Number=c.damage,minHP:Number=base>0?Math.max(1,Math.ceil(base*a.generalDamageRatio)-resist):0;
            if(b.shieldActive===false&&minHP>=b.HP)score+=100000; // likely direct finish
            else if(b.shieldActive===false&&base>0&&Math.ceil((base+addon/2)*a.generalDamageRatio)-resist>=b.HP)
                score+=Math.min(120,c.damage*0.25);
            // Forced shutdown and energy break are pressure bonuses only.
            // Native engine still determines actual effects and randomness.
            if(heat>0&&b.heat<=b.heatMax&&b.heat+heat>b.heatMax)
                score+=Math.min(160,20+c.damage*0.25);
            if(energy>0&&b.energy>0&&energy>=b.energy)
                score+=Math.min(160,20+c.damage*0.25);
            // Spend resources deliberately; a near-empty reserve or near
            // self-overheat can make a slightly weaker safe shot preferable.
            if(it.costHeat>0&&(a.heat+it.costHeat)/a.heatMax>=0.9)
                score-=Math.min(75,c.damage*0.12+it.costHeat*0.12);
            if(it.costEnergy>0&&a.energyMax>0&&(a.energy-it.costEnergy)/a.energyMax<=0.20)
                score-=Math.min(75,c.damage*0.12+it.costEnergy*0.12);
            if(hpCost<0)score-=Math.min(100,-hpCost*(a.HP/a.HPMax<0.30?0.60:0.20));
            // No Math.random calls. Stable small rank-dependent near-tie
            // preference so competent rivals do not all fire identical shots.
            var hash:uint=uint(seed)^uint(battle.currentTurn*2654435761)^uint(c.equipmentID*3266489917)^(c.type=="topWeapon"?1234567:7654321);
            hash^=hash>>>16;hash=uint(Number(hash)*2246822519);hash^=hash>>>13;
            score+=(Number(hash%1000)/1000-0.5)*c.damage*(rank<=3?0.005:0.025);
            if(score>bestScore){bestScore=score;best=c;}
        }
        return best;
    }
    // Team preview exposes visible chassis and attached equipment, not private
    // modules, perks, selected order or battle resources. The bot may infer a
    // matchup, but cannot know which rival mech is being picked.
    private static function previewMech():Object {
        return {hp:0,en:0,regen:0,heat:0,cool:0,res:[0,0,0,0],attacks:[]};
    }
    private static function stat(v:*):Number {
        var n:Number=Number(v);
        return isFinite(n)&&n>=0&&n<=1000000?n:0;
    }
    private static function addPreview(out:Object,it:Object,t:String):void {
        if(!it||it.type!==t)return;
        if(t=="torso"||t=="leg"||t=="module"){
            out.hp+=stat(it.HPBase);out.en+=stat(it.energyBase);out.regen+=stat(it.energyAddon);
            out.heat+=stat(it.heatBase);out.cool+=stat(it.heatAddon);
            for(var k:int=1;k<=3;k++)out.res[k]+=stat(it["resist"+k]);
        }else if(t=="sideWeapon"||t=="topWeapon"||t=="drone"){
            if(!whole(it.damageType,1,3))return;
            var base:Number=stat(it.damageBase)+stat(it.damageAddon)*0.5;
            out.attacks.push({kind:it.damageType,damage:base,drain:stat(it.damageEnergy),
                burn:stat(it.damageHeat),costE:stat(it.costEnergy),costH:stat(it.costHeat),
                range:stat(it.rangeAddon),weight:t=="drone"?0.55:1});
        }
    }
    // Read exactly the cards that were shown in the native picker. Do not
    // read the rival's modules, perks, selectedMechID or chosenMechIDs.
    private static function visiblePreview(dm:Object,slot:int):Object {
        var m:Object=dm.myPlayerData.mechStructures[slot];
        if(!m)return null;
        var out:Object=previewMech(),keys:Array=["torso","leg","sideWeapon1","sideWeapon2",
            "sideWeapon3","sideWeapon4","topWeapon1","topWeapon2"];
        for(var i:int=0;i<keys.length;i++){
            var key:String=keys[i];
            var ref:Number=Number(m[key]);
            if(!whole(ref,1,2147483647))continue;
            var item:Object=dm.getPlayerItemData(dm.LOCAL_PLAYER_ID,ref);
            var t:String=key.replace(/[0-9]+$/,"");
            if(item)addPreview(out,dm.itemsDB[item.itemID],t);
        }
        // Concealed modules remain an estimate, never read. Broad modest
        // allowance avoids treating every visible chassis as a naked mech.
        out.hp+=Math.max(150,out.hp*.22);
        out.en+=120;out.regen+=60;out.heat+=120;out.cool+=60;
        return out.attacks.length?out:null;
    }
    private static function ownPreview(dm:Object,parts:Array):Object {
        if(!parts)return null;
        var out:Object=previewMech();
        for(var i:int=0;i<parts.length;i++){
            var p:Array=parts[i];if(p&&p.length>=3)addPreview(out,dm.itemsDB[p[0]],String(p[1]));
        }
        return out.attacks.length?out:null;
    }
    // Opening pressure is a conservative preference, not damage simulation.
    // Energy-free/low-cost attackers are less susceptible to draining;
    // high cooling, capacity and resistance reduce the opposing pressure.
    private static function pressure(a:Object,b:Object):Number {
        var best:Number=0,second:Number=0,energyThreat:Number=0,heatThreat:Number=0;
        for(var i:int=0;i<b.attacks.length;i++){
            var w:Object=b.attacks[i];
            energyThreat=Math.max(energyThreat,w.drain);
            heatThreat=Math.max(heatThreat,w.burn);
        }
        var eStress:Number=Math.min(2,energyThreat/Math.max(40,a.regen+a.en*.20));
        var hStress:Number=Math.min(2,heatThreat/Math.max(40,a.cool+a.heat*.20));
        for(var k:int=0;k<a.attacks.length;k++){
            w=a.attacks[k];
            var effective:Number=w.damage>0?Math.max(1,w.damage-b.res[w.kind]):0;
            var score:Number=effective/Math.max(300,b.hp)
                +.38*Math.min(2,w.drain/Math.max(40,b.regen+b.en*.22))
                +.38*Math.min(2,w.burn/Math.max(40,b.cool+b.heat*.22));
            score*=Math.min(1,.76+w.range*.055)*w.weight;
            score-=.14*eStress*Math.min(1,w.costE/Math.max(30,a.regen+a.en*.16));
            score-=.14*hStress*Math.min(1,w.costH/Math.max(30,a.cool+a.heat*.16));
            score=Math.max(0,score);
            if(score>best){second=best;best=score;}else if(score>second)second=score;
        }
        return best*.72+second*.28;
    }
    private static function matchup(a:Object,b:Object):Number {
        return pressure(a,b)-pressure(b,a)*.88;
    }
    private static function openingRoll(seed:uint,matchID:uint,salt:int):Number {
        var n:uint=uint((Number(seed)*48271+Number(matchID)*196613+Number(salt)*104729+1)%2147483647);
        n^=n<<13;n^=n>>>17;n^=n<<5;
        n=uint(Number(n>>>0)*1664525+1013904223);
        n^=n<<13;n^=n>>>17;n^=n<<5;
        return Number(n>>>0)/4294967296;
    }
    // Rank/identity-dependent selection across every legal ordered lineup.
    // Skilled rivals usually choose well; weaker rivals are noisier, and
    // a small minority at every rank may commit a plausible preference error.
    public static function chooseOpening(dm:Object,seenSlots:Array,eligible:Array,
        builds:Array,team:int,rank:int,seed:uint,matchID:uint):Array {
        var fallback:Array=eligible?eligible.slice(0,team):[];
        if(!dm||!seenSlots||!eligible||!builds||!matchID||rank<1||rank>25||
            (team!=2&&team!=3)||seenSlots.length<team||seenSlots.length>3||
            eligible.length<team||eligible.length>3)return fallback;
        try{
            var foes:Array=[],bots:Object={},seen:Object={},slot:int;
            for(var f:int=0;f<seenSlots.length;f++){
                slot=seenSlots[f];
                if(!whole(slot,1,3)||seen[slot])return fallback;
                seen[slot]=true;
                var foe:Object=visiblePreview(dm,slot);if(!foe)return fallback;
                foes.push(foe);
            }
            seen={};
            for(var eidx:int=0;eidx<eligible.length;eidx++){
                slot=eligible[eidx];
                if(!whole(slot,1,3)||seen[slot])return fallback;
                seen[slot]=true;
                var bot:Object=ownPreview(dm,builds[slot-1]);if(!bot)return fallback;
                bots[slot]=bot;
            }
            var matrix:Object={};
            for(var bi:int=0;bi<eligible.length;bi++){
                slot=eligible[bi];var results:Array=[];
                for(var fi:int=0;fi<foes.length;fi++)results.push(matchup(bots[slot],foes[fi]));
                matrix[slot]=results;
            }
            var leadNoise:Number=rank<=5?.035:rank<=10?.11:rank<=15?.19:.36;
            var errorRate:Number=rank<=5?.10:rank<=10?.16:rank<=15?.23:.36;
            var ignoreMatchup:Boolean=openingRoll(seed,matchID,71)<errorRate;
            var best:Number=-1e30,bestOrder:Array=fallback;
            for(var i:int=0;i<eligible.length;i++)for(var k:int=0;k<eligible.length;k++){
                var first:int=eligible[i],second:int=eligible[k];
                if(first==second)continue;
                for(var q:int=0;q<eligible.length;q++){
                    var third:int=eligible[q];
                    if(team==3&&(third==first||third==second))continue;
                    if(team==2&&third!=eligible[0])continue;
                    var lead:Array=matrix[first],reserve:Array=matrix[second];
                    var leadMean:Number=0,leadWorst:Number=1e30,backup:Number=0,tail:Number=0;
                    for(var j:int=0;j<foes.length;j++){
                        leadMean+=lead[j];leadWorst=Math.min(leadWorst,lead[j]);
                        backup+=Math.max(lead[j],reserve[j],team==3?matrix[third][j]:-1e30);
                        tail+=reserve[j]*(team==3?.7:1)+(team==3?matrix[third][j]*.3:0);
                    }
                    // Robust lead, complementary backup, small preference for
                    // a strong second over third. No oracle of the first human.
                    var rating:Number=.52*leadMean/foes.length+.16*leadWorst
                        +.24*backup/foes.length+.08*tail/foes.length;
                    var salt:int=1000+first*100+second*10+(team==3?third:0);
                    var chance:Number=openingRoll(seed,matchID,salt);
                    var score:Number=ignoreMatchup?chance:rating+(chance-.5)*leadNoise;
                    if(score>best){
                        best=score;bestOrder=team==3?[first,second,third]:[first,second];
                    }
                }
            }
            return bestOrder;
        }catch(e:Error){trace("Local ranked team preview",e.message);return fallback;}
        return fallback;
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
        try{battle.switchMechLocally(dest);}catch(queueError:Error){trace("Local ranked switch queue",queueError.message);return false;}
        lastTurn=turn;pendingFrom=selected;pendingTo=dest;count++;
        return true;
    }
}
}
