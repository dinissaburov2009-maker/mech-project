package {

// Offline deterministic rival identities, native item records and native paint.
// No online names, network, player inventory edits or global graphic changes.
public class LocalArenaBots {
    private static const NAMES:Array=["Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite"];
    private static const PAINT:Array=[2,18,6,3,17,4,8,7,11,14,16,19,20,1,5,12,13,15,21,9];
    private static var profileCache:Object={};
    public static var status:String="arena bot idle";
    private static function identity(sequence:uint):int{return int(sequence%NAMES.length);}
    public static function botName(sequence:uint):String{return "BOT: "+NAMES[identity(sequence)];}
    public static function archetype(sequence:uint,slot:int):int{return (identity(sequence)+slot-1)%6;}
    // Local matching policy, not an official server ranking formula. At
    // bottom ranks no arbitrary top-tier items; the highest ranks permit
    // full native Divine gear including drone's original double PR weight.
    public static function caps(rank:int):Array {
        rank=Math.max(1,Math.min(25,rank));
        if(rank>=21)return [20+(25-rank)*7,30+(25-rank)*7,1+(25-rank)*3];
        if(rank>=16)return [55+(20-rank)*6,70+(20-rank)*7,20+(20-rank)*5];
        if(rank>=11)return [85+(15-rank)*6,105+(15-rank)*6,45+(15-rank)*6];
        if(rank>=6)return [115+(10-rank)*6,135+(10-rank)*3,75+(10-rank)*7];
        return [145+(5-rank)*4,151,110+(5-rank)*5];
    }
    private static function paint(dm:Object,sequence:uint,slot:int):int {
        var want:int=PAINT[(identity(sequence)*2+slot-1)%PAINT.length];
        if(dm.colorsDB && dm.colorsDB.hasOwnProperty(want))return want;
        for each(var color:int in PAINT)if(dm.colorsDB && dm.colorsDB.hasOwnProperty(color))return color;
        return 0;
    }
    private static function colored(parts:Array,color:int):Array {
        var result:Array=[];
        for each(var p:Array in parts){
            var visible:Boolean=["torso","leg","sideWeapon","topWeapon","drone"].indexOf(p[1])>=0;
            result.push([p[0],p[1],p[2],visible?color:0]);
        }
        return result;
    }
    private static function profiles(which:int):Array {
        if(!profileCache[which])profileCache[which]=LocalArenaBotData.getProfiles(which);
        return profileCache[which];
    }
    // Same native weighted PR as BMPlayerData, including doubled drone.
    // Validate every exact imported record again against the live game DB.
    // No custom/legacy item can enter a ranked bot's authored inventory.
    private static function validate(dm:Object,parts:Array,budget:Number,cap:int):Boolean {
        if(!parts||parts.length<3||parts.length>24)return false;
        var seen:Object={},weight:Number=0,score:Number=0,hp:Number=0,energy:Number=0,regen:Number=0,heat:Number=0,cooling:Number=0,weapon:Boolean=false,attacks:Array=[];
        for each(var p:Array in parts){
            if(!p||p.length<3)return false;
            var id:Number=Number(p[0]),type:String=String(p[1]),idx:Number=Number(p[2]),key:String=type+":"+idx;
            if(!(id>0)||id!=Math.floor(id)||id>65535||!OfflineCatalog.imported(id)||seen[key])return false;
            var r:Object=dm.itemsDB[id];
            if(!r||r.isDeprecated||r.type!=type||!(r.weight>=0)||!(r.powerRating>=1)||r.powerRating>cap)return false;
            if(type=="sideWeapon"||type=="topWeapon"||type=="module"){
                if(!(idx>=1)||idx!=Math.floor(idx)||idx>dm.maxEquipment[type])return false;
            }else if(idx!=0||["torso","leg","drone","teleport","charge","harpoon"].indexOf(type)<0)return false;
            seen[key]=true;weight+=r.weight;score+=r.powerRating*r.weight*(type=="drone"?2:1);
            if(type=="torso"||type=="leg"||type=="module"){
                hp+=r.HPBase;energy+=r.energyBase;regen+=r.energyAddon;heat+=r.heatBase;cooling+=r.heatAddon;
            }else if(type=="sideWeapon"||type=="topWeapon"||type=="drone"){
                if(type!="drone")weapon=true;
                attacks.push(r);
            }
        }
        if(!seen["torso:0"]||!seen["leg:0"]||!weapon||!(hp>0)||weight>Math.min(1000,dm.weightMax)||Math.ceil(score/1000)>budget)return false;
        for each(r in attacks){
            if(r.costEnergy>energy||r.costHeat>heat||2*r.costEnergy>energy+regen||2*r.costHeat>heat+cooling)return false;
        }
        return true;
    }
    public static function choose(dm:Object,slot:int,sequence:uint,progress:int):Array {
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||slot<1||slot>3)return null;
        var rank:int=dm.getLadderRankByProgress(progress),limit:Array=caps(rank);
        var own:Number=dm.myPlayerData.getMechPowerRating(slot,true),factor:Number=rank<=5?0.98+identity(sequence)*0.02:0.90+identity(sequence)*0.025;
        if(!isFinite(own)||own<=0)own=limit[2];
        var budget:int=int(Math.min(limit[0],Math.max(limit[2],Math.round(own*factor))));
        var color:int=paint(dm,sequence,slot),which:int=archetype(sequence,slot);
        // Prefer stable identity's theme, with other exact archetype profiles
        // only if its DB cannot be resolved. Native bot generation is then a
        // bounded last resort; it is not the common source of builds.
        for(var offset:int=0;offset<6;offset++){
            var rows:Array=profiles((which+offset)%6);
            for(var i:int=rows.length-1;i>=0;i--){
                var row:Array=rows[i];
                if(row[0]<=budget&&row[1]<=limit[1]&&row[2]<=dm.weightMax&&validate(dm,row[3],budget,limit[1])){
                    status=botName(sequence)+" archetype "+((which+offset)%6)+" PR "+row[0]+" paint "+color;
                    return colored(row[3],color);
                }
            }
        }
        for(var attempt:int=0;attempt<6;attempt++){
            var generated:Array=OfflineOpponents.make(dm,Math.max(1,Math.min(150,limit[1],budget-attempt)));
            if(validate(dm,generated,budget,limit[1])){status="native local bot fallback";return colored(generated,color);}
        }
        // Never mirror a player's top-tier loadout into a low-rank bot, and
        // never grant custom/legacy weapons. A missing valid roster is safer
        // than a corrupt opponent. Ghost battles have their separate path.
        status="No valid local bot for rank "+rank;return null;
    }
}
}
