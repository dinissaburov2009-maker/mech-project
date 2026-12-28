package {
import flash.utils.getDefinitionByName;

// Offline deterministic rival identities, native item records and native paint.
// No online names, network, player inventory edits or global graphic changes.
public class LocalArenaBots {
    private static const NAMES:Array=["Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite"];
    // Exact original ItemCache in-shop cosmetic kit IDs (animation/color).
    // Do not mistake default level colors 11–21 for purchased cosmetics.
    private static const PAINT:Array=[1,3,4,5,7,8,9];
    private static const BASIC:Array=[1,3,4,5,7]; // 5–7 T
    private static const MID:Array=[8,500,501,502]; // 20–50 T
    private static const VALUABLE:Array=[9,510,511]; // 100 T
    private static const ELITE:Array=[520,521,522,530,531]; // 200–300 T
    private static var patternValidated:Object={};
    private static var profileCache:Object={},variantCache:Object={},metaCache:Object={};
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
    private static function cosmeticChance(rank:int,level:uint):int {
        rank=Math.max(1,Math.min(25,rank));
        var n:int=rank>=21?4+(25-rank)*2:rank>=16?14+(20-rank)*2:rank>=11?25+(15-rank)*2:rank>=6?34+(10-rank)*2:43+(5-rank)*2;
        return Math.min(55,n+(level>=220?4:level>=150?2:0));
    }
    // Local calibrated spending preference, not official purchase odds.
    // Relative prices come from exact cached in-shop kit records.
    private static function cosmeticTier(rank:int,roll:int):int {
        rank=Math.max(1,Math.min(25,rank));
        var elite:int=rank<=5?55+(5-rank)*5:rank<=10?20+(10-rank)*5:rank<=15?4+(15-rank)*3:0;
        var valuable:int=rank<=5?elite+20:rank<=10?elite+30:rank<=15?elite+20:rank<=20?5+(20-rank)*2:0;
        var mid:int=rank<=5?98:rank<=10?88+(10-rank):rank<=15?65+(15-rank)*3:rank<=20?30+(20-rank)*4:5+(25-rank)*5;
        return roll<elite?4:roll<valuable?3:roll<mid?2:1;
    }
    private static function effectivePaintRank(dm:Object,rank:int,sequence:uint,progress:int,level:uint):int {
        // Rival display level is nondecreasing. Its original deterministic
        // level formula contains the strongest earned progress, so a rank loss
        // cannot repeatedly confiscate a previously preferred cosmetic.
        var inferred:int=Math.max(progress,Math.min(125,int(Math.ceil((Number(level)-1-int(sequence%7))/1.9))));
        var earned:int=dm.getLadderRankByProgress(inferred);
        return earned>=1&&earned<=25?Math.min(rank,earned):rank;
    }
    private static function cosmeticPreference(sequence:uint,slot:int,rank:int,level:uint):int {
        if(cosmeticRoll(sequence,slot,1)%100>=cosmeticChance(rank,level))return 0;
        var tier:int=cosmeticTier(rank,cosmeticRoll(sequence,slot,6)%100);
        var palette:Array=tier==4?ELITE:tier==3?VALUABLE:tier==2?MID:BASIC;
        return palette[cosmeticRoll(sequence,slot,2)%palette.length];
    }
    private static function patternReady(color:int):Boolean {
        // Original pattern symbols are in generalLibraryExt; never give an
        // unavailable/unloaded external symbol to the native colorItemGrp.
        try{
            var assets:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMExternalAssetsManager")).getInstance();
            if(!assets||!assets.generalLibraryExtensionLoaded)return false;
            if(patternValidated[color]===true)return true;
            var pattern:Object=assets.getAsset("general","ColorPattern"+color,0,0,false,false,false);
            if(!pattern||pattern.loading===true||!(pattern.width>0)||!(pattern.height>0))return false;
            patternValidated[color]=true;return true;
        }catch(e:Error){return false;}
        return false;
    }
    private static function paint(dm:Object,sequence:uint,slot:int,rank:int,level:uint):int {
        var want:int=cosmeticPreference(sequence,slot,rank,level);
        if(want==0)return 0;
        if(want>=500){
            if(patternReady(want))return want;
            // Keep a genuine same-quality solid fallback until assets load.
            want=want>=510?9:8;
        }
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
        var seen:Object={},weight:Number=0,score:Number=0,hp:Number=0,energy:Number=0,regen:Number=0,heat:Number=0,cooling:Number=0,weapon:Boolean=false,attacks:Array=[],resistMask:int=0,noJump:Boolean=false,fireJump:Boolean=false;
        for each(var p:Array in parts){
            if(!p||p.length<3)return false;
            var id:Number=Number(p[0]),type:String=String(p[1]),idx:Number=Number(p[2]),key:String=type+":"+idx;
            if(!(id>0)||id!=Math.floor(id)||id>65535||!OfflineCatalog.imported(id)||seen[key])return false;
            var r:Object=dm.itemsDB[id];
            if(!r||r.isDeprecated||r.type!=type||!(r.weight>=0)||!(r.powerRating>=1)||r.powerRating>cap)return false;
            if(type=="sideWeapon"||type=="topWeapon"||type=="module"){
                if(!(idx>=1)||idx!=Math.floor(idx)||idx>dm.maxEquipment[type])return false;
            }else if(idx!=0||["torso","leg","drone","teleport","charge","harpoon"].indexOf(type)<0)return false;
            // Original Workshop blocks overlapping resistance MODULES and
            // recoil/fire-jump weapons on non-jumping legs.
            if(type=="module"){
                var mask:int=(r.resist1>0?1:0)|(r.resist2>0?2:0)|(r.resist3>0?4:0);
                if((resistMask&mask)!=0)return false;resistMask|=mask;
            }
            if(type=="leg"&&r.stepsPerJump==0)noJump=true;
            if(r.pushSelf!=0&&String(r.animation).indexOf("shotgun")<0)fireJump=true;
            seen[key]=true;weight+=r.weight;score+=r.powerRating*r.weight*(type=="drone"?2:1);
            if(type=="torso"||type=="leg"||type=="module"){
                hp+=r.HPBase;energy+=r.energyBase;regen+=r.energyAddon;heat+=r.heatBase;cooling+=r.heatAddon;
            }else if(type=="sideWeapon"||type=="topWeapon"||type=="drone"){
                if(type!="drone")weapon=true;
                attacks.push(r);
            }
        }
        if(noJump&&fireJump)return false;
        if(!seen["torso:0"]||!seen["leg:0"]||!weapon||!(hp>0)||weight>Math.min(1000,dm.weightMax)||Math.ceil(score/1000)>budget)return false;
        for each(r in attacks){
            if(r.costEnergy>energy||r.costHeat>heat||2*r.costEnergy>energy+regen||2*r.costHeat>heat+cooling)return false;
        }
        return true;
    }
    private static function roleCode(type:String,idx:int):int {
        var roles:Object={torso:1,leg:2,sideWeapon:10,topWeapon:20,drone:30,module:40,teleport:60,charge:61,harpoon:62};
        return int(roles[type])+idx;
    }
    private static function variants(which:int):Object {
        if(!variantCache[which]){
            var map:Object={},rows:Array=LocalArenaBotData.getVariants(which);
            for each(var row:Array in rows)map[row[0]]=row[1];
            variantCache[which]=map;
        }
        return variantCache[which];
    }
    private static function buildBudget(rank:int,actualCap:int,sequence:uint,slot:int):int {
        var limit:Array=caps(rank),strength:Number=0.35+0.10*((sequence+slot-1)%7);
        var wanted:int=rank<=5?int(limit[0])-int((sequence+slot-1)%3):
            int(Math.round(Number(limit[2])+(Number(limit[0])-Number(limit[2]))*strength));
        return Math.min(actualCap,wanted);
    }
    private static function retainedBuildRank(dm:Object,rank:int,seed:uint,progress:int,level:uint):int {
        // Keep earned loadout preferences across a small adjacent demotion,
        // never across the 5-rank strength bands. Current hard cap is applied
        // separately, so a lower-rank rival cannot retain unfair excess PR.
        var earned:int=effectivePaintRank(dm,rank,seed,progress,level);
        var bandStart:int=1+int((rank-1)/5)*5;
        return Math.max(bandStart,rank-1,earned);
    }
    private static function vary(dm:Object,base:Array,which:int,seed:uint,slot:int,budget:int,cap:int):Array {
        var result:Array=base.concat(),alternatives:Object=variants(which);
        for(var i:int=0;i<base.length;i++){
            var p:Array=base[i],code:int=roleCode(String(p[1]),int(p[2]));
            var list:Array=alternatives[code] as Array;
            // Keep a recognizable archetype. Identity-specific choices use
            // role code rather than array index, so adding a new slot as gear
            // progresses does not reroll another owned-looking item.
            if(!list||!list.length||cosmeticRoll(seed,slot,100+code+which*71)%100>=68)continue;
            var old:Object=dm.itemsDB[p[0]],power:int=int(old.powerRating);
            var first:int=cosmeticRoll(seed,slot,200+code+which*71)%list.length;
            for(var attempt:int=0;attempt<Math.min(3,list.length);attempt++){
                var chain:Array=list[(first+attempt)%list.length];
                var candidate:Object=null;
                for(var j:int=chain.length-1;j>=0;j--){
                    var q:Object=dm.itemsDB[chain[j]];
                    if(q&&q.powerRating<=power){candidate=q;break;}
                }
                if(!candidate||candidate.chainID==old.chainID||candidate.type!=old.type||candidate.powerRating<power-6)continue;
                if((p[1]=="sideWeapon"||p[1]=="topWeapon"||p[1]=="drone")&&candidate.damageType!=old.damageType)continue;
                result[i]=[candidate.itemID,p[1],p[2]];
                if(validate(dm,result,budget,cap))break;
                result[i]=p;
            }
        }
        return result;
    }
    // Top league uses prevalidated whole reference archetypes with premium
    // armor, resource modules, resistance and intentional weapon synergy.
    // Stable rank/identity/slot selection does not independently shuffle
    // unrelated weapons. The same chosen team is used for preview and battle.
    private static function metaGroup(seed:uint,slot:int):int {
        var order:Array=[0,1,1,2,0,1,0,2];
        return int(order[(seed+slot-1)%order.length]);
    }
    private static function metaRows(group:int,index:int):Array {
        var key:String=group+":"+index;
        if(!metaCache[key])metaCache[key]=LocalArenaBotData.getMetaProfiles(group,index);
        return metaCache[key];
    }
    private static function chooseMeta(dm:Object,sequence:uint,slot:int,budget:int,cap:int,color:int):Array {
        // Keep team slots distinct by role; close/distance and counter builds
        // are mixed by the stable roster's preferences, not player gear.
        var group:int=metaGroup(sequence,slot),count:int=LocalArenaBotData.getMetaCount(group);
        var first:int=int((Number(cosmeticRoll(sequence,1,351))+(slot-1)*Math.floor(count/3))%count);
        for(var offset:int=0;offset<count;offset++){
            var index:int=(first+offset)%count;
            for each(var row:Array in metaRows(group,index)){
                if(row[0]<=budget&&row[1]<=cap&&row[2]<=dm.weightMax&&validate(dm,row[3],budget,cap)){
                    status="rival seed "+sequence+" meta "+group+"/"+index+" PR "+row[0]+" paint "+color;
                    return colored(dm,row[3],color,sequence,slot);
                }
            }
        }
        status="No valid top league build";return null;
    }
    public static function choose(dm:Object,slot:int,sequence:uint,progress:int,level:uint=0):Array {
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||slot<1||slot>3)return null;
        var rank:int=dm.getLadderRankByProgress(progress),limit:Array=caps(rank);
        // The build belongs to this stable identity and its saved rank, not
        // to the guest's current equipment. High ranks use strong profiles;
        // lower ranks retain six distinct deterministic strength bands.
        var retained:int=retainedBuildRank(dm,rank,sequence,progress,level);
        var budget:int=buildBudget(retained,int(limit[0]),sequence,slot);
        var paintRank:int=effectivePaintRank(dm,rank,sequence,progress,level);
        var color:int=paint(dm,sequence,slot,paintRank,level),which:int=archetype(sequence,slot);
        if(rank<=5)return chooseMeta(dm,sequence,slot,budget,int(limit[1]),color);
        // Prefer stable identity's theme, with other exact archetype profiles
        // only if its DB cannot be resolved. Never regenerate a random
        // inventory for a ranked identity when the exact catalog is missing.
        for(var offset:int=0;offset<6;offset++){
            var rows:Array=profiles((which+offset)%6);
            for(var i:int=rows.length-1;i>=0;i--){
                var row:Array=rows[i];
                if(row[0]<=budget&&row[1]<=limit[1]&&row[2]<=dm.weightMax&&validate(dm,row[3],budget,limit[1])){
                    status="rival seed "+sequence+" archetype "+((which+offset)%6)+" PR "+row[0]+" paint "+color;
                    var variant:Array=vary(dm,row[3],(which+offset)%6,sequence,slot,budget,int(limit[1]));
                    return colored(dm,variant,color,sequence,slot);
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
