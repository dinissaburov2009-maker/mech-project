// STAGED: exact captured RAID map -> encounter plan and native-completion proof.
// Not linked into v110 or the preview candidate. Never mutates wallet/profile,
// does not pick unsupported tiers, and never starts server or a real battle.
package {
public class LocalRaidMapPlan {
    private static const TYPES:Object={JP:"jeep",J1:"jeep",J2:"jeep",J3:"jeep",
        TK:"tank",T1:"tank",T2:"tank",T3:"tank",ME:"mech",M1:"mech",M2:"mech",M3:"mech",
        BS:"boss",B1:"boss",B2:"boss",B3:"boss"};
    private static const ROSTER:Object={jeep:"JP",tank:"TK",mech:"ME",boss:"BS"};
    private static function integral(n:*,lo:int,hi:int):Boolean {
        return typeof n=="number"&&isFinite(n)&&Math.floor(n)==n&&n>=lo&&n<=hi;
    }
    public static function build(c:Object):Object {
        if(!c||!c.mapLayout||!c.mapLayout.layout||!integral(c.raidID,1,2147483647)||
            !integral(c.currentLevel,0,5)||!integral(c.mechsPerPlayer,1,3)||
            !integral(c.mapLayout.themeID,1,32)||!(c.rosters is Array))throw Error("Invalid captured raid");
        var m:Object=c.mapLayout.layout;
        if(!integral(m.rows,1,20)||!integral(m.columns,1,20)||!integral(m.startLocation,1,m.rows*m.columns)||
            !(m.layout is String)||m.layout.length==0)throw Error("Invalid captured layout");
        var byType:Object={},counts:Object={},tiles:Object={},seen:Object={},required:Array=[];
        for each(var r:Object in c.rosters){
            if(!r||["JP","TK","ME","BS"].indexOf(r.type)<0||byType.hasOwnProperty(r.type)||
                !integral(r.mapCount,0,m.rows*m.columns)||!(r.members is Array)||
                r.members.length!=c.mechsPerPlayer)throw Error("Invalid captured roster");
            byType[r.type]=r;counts[r.type]=0;
            for each(var mem:Array in r.members){
                var slots:Object={};
                if(!mem||!mem.length)throw Error("Empty captured opponent");
                for each(var item:Object in mem){
                    if(!item||!(item.slot is String)||!(/^(leg|torso|sideWeapon[1-4]|topWeapon[1-2]|drone|shield|teleport|charge|harpoon|module[1-8]|perk)$/.test(item.slot))||
                        slots[item.slot]||!integral(item.item,1,65535)||!integral(item.original,1,65535)||!integral(item.color,0,255))throw Error("Invalid captured item");
                    slots[item.slot]=true;
                }
                if(!slots.torso||!slots.leg)throw Error("Captured enemy missing body");
            }
        }
        for each(var code:String in m.layout.split("|")){
            var parts:Array=code.split("_"),label:String=String(parts.shift());
            if(!/^[A-Z][A-Z0-9]$/.test(label)||!parts.length)throw Error("Invalid terrain token");
            for each(var raw:String in parts){
                var pos:Number=Number(raw);
                if(!/^\d+$/.test(raw)||!integral(pos,1,m.rows*m.columns)||pos==m.startLocation||seen[pos])
                    throw Error("Duplicate or invalid map cell");
                seen[pos]=true;
                if(TYPES.hasOwnProperty(label)){
                    var type:String=TYPES[label],group:String=ROSTER[type];
                    if(!byType[group])throw Error("Missing exact encounter roster");
                    counts[group]++;
                    tiles[pos]={position:pos,type:type,code:label,members:byType[group].members};
                    required.push(pos);
                }
            }
        }
        for(var groupName:String in byType){
            if(counts[groupName]!=byType[groupName].mapCount)throw Error("Captured roster/map count mismatch");
        }
        if(!required.length||counts.BS!=1)throw Error("Missing captured boss");
        required.sort(Array.NUMERIC);
        var key:String=c.raidID+":"+c.currentLevel+":"+c.mechsPerPlayer+":"+c.mapLayout.themeID+":"+m.layout;
        if(key.length>128)throw Error("Captured map identity too long");
        return {key:key,raidID:c.raidID,tier:c.currentLevel,team:c.mechsPerPlayer,theme:c.mapLayout.themeID,
            rows:m.rows,columns:m.columns,start:m.startLocation,layout:m.layout,required:required,tiles:tiles};
    }
    public static function encounter(plan:Object,position:int,type:String):Object {
        if(!plan||!plan.tiles||!plan.tiles[position]||plan.tiles[position].type!=type)return null;
        return JSON.parse(JSON.stringify(plan.tiles[position]));
    }
    // Conservative proof: native map must show no hostile tile remaining and
    // serialized native progress must contain every required hostile cell.
    // Whether original allows partial completion is not yet demonstrated.
    public static function proof(plan:Object,ticket:Object,profile:Object,nativeTotal:int,nativeRemaining:int):Boolean {
        if(!plan||!ticket||!profile||ticket.mapKey!==plan.key||ticket.tier!==plan.tier||
            !integral(profile.missionID,1,2147483647)||ticket.missionID!==profile.missionID||
            !integral(ticket.id,1,2147483647)||!integral(ticket.week,0,2147483647)||!integral(ticket.day,0,5)||profile.currentStoryID!==2||
            profile.mission_layout!==plan.layout||profile.mission_rows!==plan.rows||
            profile.mission_columns!==plan.columns||profile.mission_themeID!==plan.theme||profile.mission_startingPosition!==plan.start||
            !(profile.mission_progress is Array)||nativeTotal!==plan.required.length||nativeRemaining!==0)
            return false;
        for each(var pos:int in plan.required)if(profile.mission_progress.indexOf(pos)<0)return false;
        return true;
    }
    // Converts captured slot names to the native inventory call contract.
    // Enemy-only vehicle / perk IDs are permitted only on opponent plan; never
    // exposed to the player inventory, loot/ADMIN or shop.
    public static function inventoryRows(enc:Object):Array {
        if(!enc||!enc.members||!enc.members.length)return null;
        var rows:Array=[],party:int=0;
        for each(var member:Array in enc.members){
            ++party;
            for each(var p:Object in member){
                var parts:Array=/^([A-Za-z]+)(\d*)$/.exec(p.slot);
                if(!parts)throw Error("Invalid native equipment slot");
                rows.push({mech:party,item:p.item,type:parts[1],equipment:parts[2]?int(parts[2]):0,color:p.color});
            }
        }
        return rows;
    }
}
}
