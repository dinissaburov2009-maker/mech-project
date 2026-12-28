// Source-only review gate. Never registered in the native Raid lifecycle.
// Visual geometry and stat targets do not establish original item identities,
// enemy AI, weapons, color, difficulty scaling, rewards or score.
package {
public class LocalRaidVisualCandidateDraft {
    private static const TYPES:Object={JP:"JP",J1:"JP",J2:"JP",J3:"JP",TK:"TK",T1:"TK",T2:"TK",T3:"TK",
        ME:"ME",M1:"ME",M2:"ME",M3:"ME",BS:"BS",B1:"BS",B2:"BS",B3:"BS"};

    private static function need(test:Boolean,msg:String):void {if(!test)throw Error(msg);}
    private static function integral(n:*,lo:int,hi:int):Boolean {
        return typeof n=="number"&&isFinite(n)&&Math.floor(n)==n&&n>=lo&&n<=hi;
    }
    // The pinned v1 encoding is the compact JSON array of reviewed scalar
    // values. Construct it explicitly: native AIR's JSON stringifier and
    // AVM2 integer coercions are not a cross-runtime fingerprint contract.
    // These are ASCII identifier/geometry strings (no escaping needed).
    private static function canonicalBody(v:*):String {
        if(v is Array){
            var parts:Array=[];
            for(var i:int=0;i<v.length;i++)parts.push(canonicalBody(v[i]));
            return "["+parts.join(",")+"]";
        }
        if(v is String){
            need(/^[A-Za-z0-9_.:|\-]+$/.test(v),"Noncanonical visual candidate token");
            return '"'+v+'"';
        }
        need(typeof v==="number"&&isFinite(v)&&Math.abs(v)<2147483648,"Noncanonical visual candidate number");
        return String(v);
    }
    private static function canonicalHash(s:String):String {
        // Explicit Number remainder: every multiply/add is <2^53 and exact.
        // Never coerce an intermediate >2^32 to signed/unsigned AVM2 int.
        var h:Number=2166136261;
        for(var i:int=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))%4294967296;
        // Render unsigned 32-bit value independent of native toString radix.
        var x:String="",hex:String="0123456789abcdef";
        for(i=0;i<8;i++){x=hex.charAt(h%16)+x;h=Math.floor(h/16);}
        return x;
    }

    // keyFor() binds the original v1 ordered arrays, not property enumeration.
    // Use explicit index order for every native Array.
    public static function keyFor(c:Object):String {
        var m:Object=c.mapLayout.layout,body:Array=[c.provenance,c.version,c.raidID,c.recordID,c.currentLevel,c.mechsPerPlayer,
            c.multiplier,c.multiplierEvidence,c.mapLayout.themeID,m.rows,m.columns,m.startLocation,m.layout];
        for(var i:int=0;i<c.rosters.length;i++){
            var r:Object=c.rosters[i],group:Array=[r.type,r.mapCount];
            for(var j:int=0;j<r.members.length;j++){
                var member:Object=r.members[j],target:Object=member.target,parts:Array=[];
                for(var k:int=0;k<member.parts.length;k++){
                    var p:Object=member.parts[k];parts.push([p.slot,p.item,p.color,p.colorEvidence,p.weaponEvidence]);
                }
                group.push([target.hp,target.energy,target.heat,target.resistanceEHP,parts]);
            }
            body.push(group);
        }
        return "visual-v1:"+c.raidID+":"+canonicalHash(canonicalBody(body));
    }

    // Materialize a detached plan only; the existing captured-only session
    // and save paths are deliberately not invoked or modified.
    public static function preview(c:Object,itemsDB:Object,mapCodes:Object,expectedKey:String,occupiedIDs:Object):Object {
        need(c&&itemsDB&&mapCodes&&occupiedIDs,"Review context required");
        need(c.provenance==="video-derived-candidate"&&c.version===1&&integral(c.raidID,1900000000,1900999999),
             "Not a reserved visual candidate");
        need(!occupiedIDs.hasOwnProperty(String(c.raidID)),"Raid ID already occupied");
        need(c.multiplierEvidence==="hypothesis"&&typeof c.multiplier=="number"&&isFinite(c.multiplier)&&
             c.multiplier>=0.25&&c.multiplier<=4&&integral(c.currentLevel,0,5)&&integral(c.mechsPerPlayer,1,3),
             "Invalid candidate scale or team");
        if(c.currentLevel>=4)need(c.multiplier===2.0,"Tier 5/6 candidate scale must be 2.0");
        var identity:Array=/^R[1-9][0-9]*-T([1-6])-([1-3])(?:-[A-Za-z0-9]+)?$/.exec(c.recordID);
        need(c.recordID is String&&identity!=null&&int(identity[1])-1===c.currentLevel&&int(identity[2])===c.mechsPerPlayer,"Visual target record identity mismatch");
        need(c.mapLayout&&integral(c.mapLayout.themeID,1,32)&&c.mapLayout.layout&&c.rosters is Array,
             "Missing candidate map");
        var m:Object=c.mapLayout.layout;
        need(integral(m.rows,1,20)&&integral(m.columns,1,20)&&integral(m.startLocation,1,m.rows*m.columns)&&
             m.layout is String&&m.layout.length>0,"Invalid candidate geometry");

        var seen:Object={},blocked:Object={},counts:Object={},enemy:Array=[];
        for each(var code:String in m.layout.split("|")){
            var parts:Array=code.split("_"),label:String=String(parts.shift());
            need(parts.length>0&&(label==="XX"||label==="X1"||TYPES.hasOwnProperty(label))&&
                 mapCodes.hasOwnProperty(label)&&mapCodes[label],"Unknown native map code");
            for each(var tok:String in parts){
                var pos:Number=Number(tok);
                need(/^\d+$/.test(tok)&&integral(pos,1,m.rows*m.columns)&&pos!==m.startLocation&&!seen[pos],
                     "Invalid or duplicate map cell");
                seen[pos]=true;
                if(TYPES.hasOwnProperty(label)){
                    var group:String=TYPES[label];
                    counts[group]=int(counts[group]||0)+1;enemy.push(pos);
                }else blocked[pos]=true;
            }
        }
        need(enemy.length>0&&counts.BS===1,"Missing candidate boss");
        var reached:Object={},queue:Array=[m.startLocation];reached[m.startLocation]=true;
        while(queue.length){
            var v:int=int(queue.shift()),x:int=(v-1)%m.columns,y:int=int((v-1)/m.columns);
            var near:Array=[];
            if(x>0)near.push(v-1);
            if(x+1<m.columns)near.push(v+1);
            if(y>0)near.push(v-m.columns);
            if(y+1<m.rows)near.push(v+m.columns);
            for each(var n:int in near)if(!blocked[n]&&!reached[n]){reached[n]=true;queue.push(n);}
        }
        for each(var position:int in enemy)need(reached[position],"Unreachable visual encounter");

        var nativeRosters:Array=[],roles:Object={};
        for each(var row:Object in c.rosters){
            need(row&&["JP","TK","ME","BS"].indexOf(row.type)>=0&&!roles[row.type]&&
                 integral(row.mapCount,1,m.rows*m.columns)&&row.mapCount===counts[row.type]&&
                 row.members is Array&&row.members.length===c.mechsPerPlayer,"Missing or incompatible candidate roster");
            roles[row.type]=true;
            var nativeMembers:Array=[];
            for each(var member:Object in row.members)nativeMembers.push(memberParts(member,itemsDB,c.multiplier));
            nativeRosters.push({type:row.type,mapCount:row.mapCount,members:nativeMembers});
        }
        for(var role:String in counts)need(roles[role],"Missing candidate group");
        need(typeof expectedKey=="string"&&expectedKey.length<=64&&c.key===expectedKey&&keyFor(c)===expectedKey,
             "Untrusted or altered candidate revision");
        var scratch:Object={raidID:c.raidID,currentLevel:c.currentLevel,mechsPerPlayer:c.mechsPerPlayer,
            mapLayout:{themeID:c.mapLayout.themeID,layout:{rows:m.rows,columns:m.columns,startLocation:m.startLocation,layout:m.layout}},
            rosters:nativeRosters};
        var plan:Object=LocalRaidMapPlan.build(scratch);
        // Detached native-shaped plan for inspection only. Capture adapter's
        // legacy 'original' field is filled with the local candidate ID, not
        // an asserted original server item ID.
        plan.nativeShapeKey=plan.key;plan.key=expectedKey;
        plan.activatable=false;plan.provenance=c.provenance;plan.visualKey=c.key;plan.recordID=c.recordID;plan.captureEquivalent=false;
        return {activatable:false,provenance:c.provenance,revision:c.key,multiplier:c.multiplier,
            multiplierEvidence:"hypothesis",weaponIdentity:"unverified",colorIdentity:"candidate-or-unknown",
            plan:plan};
    }

    private static function memberParts(member:Object,itemsDB:Object,multiplier:Number):Array {
        need(member&&member.parts is Array&&member.parts.length>0&&member.target,"Missing member or displayed HUD target");
        var target:Object=member.target;
        need(integral(target.hp,1,1000000)&&integral(target.energy,0,1000000)&&integral(target.heat,0,1000000)&&
             target.resistanceEHP is Array&&target.resistanceEHP.length===3,"Invalid displayed HUD target");
        for each(var res:* in target.resistanceEHP)need(integral(res,-100000,100000),"Invalid target resistance");
        var hp:Number=0,energy:Number=0,heat:Number=0,er:Number=0,hr:Number=0,pr:Number=0;
        var seen:Object={},weapons:int=0,nativeParts:Array=[];
        for each(var part:Object in member.parts){
            need(part&&part.slot is String&&!seen[part.slot]&&integral(part.item,1,65535)&&
                 !part.hasOwnProperty("original")&&integral(part.color,0,255),"Invalid candidate item/slot");
            var slot:Array=/^(leg|torso|sideWeapon|topWeapon|drone|shield|teleport|charge|harpoon|module|perk)([0-9]*)$/.exec(part.slot);
            need(slot!=null&&/^(leg|torso|sideWeapon[1-4]|topWeapon[1-2]|drone|shield|teleport|charge|harpoon|module[1-8]|perk)$/.test(part.slot),
                 "Unknown native slot");
            var item:Object=itemsDB[part.item];
            need(item&&item.itemID===part.item&&item.type===slot[1]&&integral(item.weight,0,100000),
                 "Missing or mismatched native item");
            need(part.colorEvidence==="candidate"||part.colorEvidence==="unknown"&&part.color===0,
                 "Color must be candidate or unknown (zero)");
            var weapon:Boolean=["sideWeapon","topWeapon","drone","charge","harpoon"].indexOf(slot[1])>=0;
            need(part.weaponEvidence===(weapon?"candidate-unverified":"not-applicable"),
                 "Unobserved weapon identity cannot claim capture equivalence");
            if(["sideWeapon","topWeapon","drone"].indexOf(slot[1])>=0)weapons++;
            seen[part.slot]=true;
            if(["torso","leg","module"].indexOf(slot[1])>=0){
                need(integral(item.HPBase,0,100000)&&integral(item.energyBase,0,100000)&&integral(item.heatBase,0,100000)&&
                     integral(item.resist3,-100000,100000)&&integral(item.resist2,-100000,100000)&&integral(item.resist1,-100000,100000),
                     "Invalid native stat fields");
                hp+=item.HPBase;er+=item.resist3;hr+=item.resist2;pr+=item.resist1;
                if(slot[1]!=="leg"){energy+=item.energyBase;heat+=item.heatBase;}
            }
            nativeParts.push({slot:part.slot,item:part.item,original:part.item,color:part.color});
        }
        need(seen.torso&&seen.leg&&weapons>0,"Incomplete native enemy");
        need(Math.round(hp*multiplier)===target.hp&&Math.round(energy*multiplier)===target.energy&&
             Math.round(heat*multiplier)===target.heat&&er===target.resistanceEHP[0]&&
             hr===target.resistanceEHP[1]&&pr===target.resistanceEHP[2],"Displayed HUD target not reproduced by native rows");
        return nativeParts;
    }
}
}
