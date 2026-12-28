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
    public static function archetype(sequence:uint,slot:int):int{return int((sequence+slot-1)%6);}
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
    // Optional cosmetics are rank-dependent but stable by identity + mech
    // slot. Zero is NO optional paint; native level/tier color then applies.
    // These are local design weights, not inferred original server purchase rates.
    private static function cosmeticRoll(seed:uint,slot:int,salt:int):int {
        var x:uint=uint((Number(seed)+1)*2654435761+Number(slot)*2246822519+Number(salt)*3266489917);
        x^=x<<13;x^=x>>>17;x^=x<<5;
        return int(x&0x7fffffff);
    }
    private static function cosmeticChance(rank:int):int {
        rank=Math.max(1,Math.min(25,rank));
        if(rank>=21)return 5+(25-rank)*2;
        if(rank>=16)return 15+(20-rank)*3;
        if(rank>=11)return 30+(15-rank)*3;
        if(rank>=6)return 45+(10-rank)*3;
        return 60+(5-rank)*3;
    }
    private static function paint(dm:Object,sequence:uint,slot:int,rank:int):int {
        if(cosmeticRoll(sequence,slot,1)%100>=cosmeticChance(rank))return 0;
        var want:int=PAINT[cosmeticRoll(sequence,slot,2)%PAINT.length];
        return dm.colorsDB&&dm.colorsDB.hasOwnProperty(want)?want:0;
    }
    private static function colored(dm:Object,parts:Array,color:int,seed:uint,slot:int):Array {
        var result:Array=[],style:int=cosmeticRoll(seed,slot,3)%5;
        for(var i:int=0;i<parts.length;i++){
            var p:Array=parts[i],visible:Boolean=["torso","leg","sideWeapon","topWeapon","drone"].indexOf(p[1])>=0,defaultColor:int=0;
            // Native LOCAL_OPPONENT_ID requires an explicit color value. For
            // an unpainted item mirror the owner's native power/tier appearance,
            // not a blank/flat tint. The staged opponent is ephemeral.
            if(visible)defaultColor=int(dm.getItemIDPowerColorID(int(p[0])));
            // Some cosmetic users paint a matching whole mech, others keep
            // natural/default weapon and leg colors. Stable per slot + item
            // position; no change to rarity, item record or upgrade level.
            var painted:Boolean=color>0&&(style<3||p[1]=="torso"||cosmeticRoll(seed,slot,10+i)%100<40);
            result.push([p[0],p[1],p[2],visible?(painted?color:defaultColor):0]);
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
        // The build belongs to this stable identity and its saved rank, not
        // to the guest's current equipment. High ranks use strong profiles;
        // lower ranks retain six distinct deterministic strength bands.
        var strength:Number=0.35+0.10*((sequence+slot-1)%7);
        var budget:int=rank<=5?int(limit[0])-int((sequence+slot-1)%3):
            int(Math.round(Number(limit[2])+(Number(limit[0])-Number(limit[2]))*strength));
        var color:int=paint(dm,sequence,slot,rank),which:int=archetype(sequence,slot);
        // Prefer stable identity's theme, with other exact archetype profiles
        // only if its DB cannot be resolved. Never regenerate a random
        // inventory for a ranked identity when the exact catalog is missing.
        for(var offset:int=0;offset<6;offset++){
            var rows:Array=profiles((which+offset)%6);
            for(var i:int=rows.length-1;i>=0;i--){
                var row:Array=rows[i];
                if(row[0]<=budget&&row[1]<=limit[1]&&row[2]<=dm.weightMax&&validate(dm,row[3],budget,limit[1])){
                    status="rival seed "+sequence+" archetype "+((which+offset)%6)+" PR "+row[0]+" paint "+color;
                    return colored(dm,row[3],color,sequence,slot);
                }
            }
        }
        // Never mirror a player's top-tier loadout into a low-rank bot, and
        // never grant custom/legacy weapons. A missing valid roster is safer
        // than a corrupt opponent. Ghost battles have their separate path.
        status="No valid local bot for rank "+rank;return null;
    }
}
}
