// Disabled local war training squad builder. Deliberately separate from
// actual clan members, global rankings and Arena history. Nine explicit
// NPC squads use the existing audited bot generator, not invented items.
package {
public class LocalClanWarLocalRoster {
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function total(t:Object):Number {var n:Number=0;for each(var cap:Number in t.caps)n+=cap;return n;}
    private static function seed(week:Number,k:int,attempt:int):uint {
        // Explicit Number remainder; no native uint saturation of an
        // out-of-range multiplication. Deterministic independent squads.
        return uint((week*997+k*104729+attempt*15485863)%2147483647)+1;
    }
    private static function combatKey(t:Object):String {
        var all:Array=[];
        for each(var mech:Array in t.lineup){
            var ids:Array=[];for each(var part:Array in mech)ids.push(part[0]);all.push(JSON.stringify(ids));
        }
        all.sort();return all.join("|");
    }
    // choose is the trusted LocalArenaBots.choose entry in the merged
    // native owner. Reuse its current rank/meta selection unchanged.
    public static function build(dm:Object,cfg:Object,week:Number,ownerID:String,choose:Function):Object {
        need(dm&&dm.myProfile&&dm.itemsDB&&choose!=null&&typeof week==="number"&&isFinite(week)&&
            Math.floor(week)===week&&week>=0&&week<=2147483647,"Invalid local War roster request");
        var own:Object=LocalClanWarNativeProof.ownerTeam(dm,cfg),cap:Number=total(own);
        var allies:Array=[{id:ownerID,kind:"local-owner",team:own}],enemies:Array=[],seen:Object={};
        seen[combatKey(own)]=true;
        var allyCap:Number=cap,enemyCap:Number=0;
        var progress:int=int(dm.myProfile.ladderProgress),level:uint=uint(dm.myProfile.level);
        for(var k:int=1;k<=9;k++){
            var choice:Object=null,closest:Number=Number.POSITIVE_INFINITY;
            // Small bounded alternatives. Match squad aggregate cap, never
            // mutate the real local Arena population or copy owner items.
            for(var a:int=0;a<8;a++){
                try {
                    var rows:Array=[],id:uint=seed(week,k,a);
                    for(var slot:int=1;slot<=3;slot++)rows.push(choose(dm,slot,id,progress,level));
                    var team:Object=LocalClanWarNativeProof.teamFromParts(rows,dm.itemsDB,cfg),score:Number=total(team);
                    if(seen[combatKey(team)]||score<cap*0.45||score>cap*2.2)continue;
                    var target:Number=k<=4?cap:allyCap/5;
                    var delta:Number=Math.abs(score-target);
                    if(delta<closest){closest=delta;choice=team;}
                }catch(e:Error){}
            }
            need(choice!==null,"Could not build compatible local War NPC squads");
            seen[combatKey(choice)]=true;
            var member:Object={id:(k<=4?"local-ally-":"local-enemy-")+(k<=4?k:k-4),kind:"local-bot",team:choice};
            if(k<=4){allies.push(member);allyCap+=total(choice);}else{enemies.push(member);enemyCap+=total(choice);}
        }
        need(enemyCap>=allyCap*0.75&&enemyCap<=allyCap*1.35,"Local War roster match unavailable");
        // No real saved ghost's additional mechs are invented. These are
        // simulation participants only, NOT members in mechLocalClan.
        return {local:true,provenance:"local-npc-matchup",allies:allies,enemies:enemies,allyCap:allyCap,enemyCap:enemyCap,
            defaultTier:"D",scope:LocalClanWarModel.SCOPE};
    }
}
}
