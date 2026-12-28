// STAGED: independent, exact map-only checkpoint envelope for captured Raid.
// Never writes SharedObject, does not call native save/load, start or payout.
// A driver must persist this with its pinned ledger while keeping native raw
// campaign mission idle, and apply typed result through explicit Raid hooks.
package {
public class LocalRaidResumeDraft {
    private static const STATS:Array=["hp","hpMax","energy","energyRegeneration","heat","heatCooling","bullets","rockets",
        "energyOrigin","energyRegenerationOrigin","heatOrigin","heatCoolingOrigin","bulletsOrigin","rocketsOrigin"];
    private static const MAX:int=2147483647;
    private static function integral(v:*,lo:int,hi:int):Boolean {
        return typeof v=="number"&&isFinite(v)&&v>=lo&&v<=hi&&Math.floor(v)==v;
    }
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function ticketOK(t:Object,plan:Object):Boolean {
        return t&&plan&&t.mapKey===plan.key&&t.tier===plan.tier&&integral(t.id,1,MAX)&&
            integral(t.week,0,MAX)&&integral(t.day,0,5)&&integral(t.missionID,1,MAX);
    }
    // Native BMRaidData.getEnemiesColor chooses 301/302/303 by
    // two tiers per band. Earlier LAB checkpoints stored constructor default
    // 1 before native map refresh; retain only that explicit compatible value.
    private static function mapColor(v:*,plan:Object):Boolean {return v===1||v===301+int(plan.tier/2);}
    private static function sameTicket(a:Object,b:Object):Boolean {
        return a&&b&&a.id===b.id&&a.week===b.week&&a.day===b.day&&a.tier===b.tier&&
            a.mapKey===b.mapKey&&a.missionID===b.missionID&&a.scope===b.scope&&a.rotationId===b.rotationId;
    }
    private static function guest(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.myPlayerData&&
            dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&(dm.gameType==1||dm.gameType==2);
    }
    // Native loadSharedObjectGuestData rebuilds sequential player-item IDs.
    // Match canonical equipped slots and stats-bearing item/power/color/weight,
    // not volatile instance IDs. Duplicate instance IDs still fail closed.
    public static function equipment(dm:Object,team:int):String {
        need(guest(dm)&&integral(team,1,3),"Invalid Raid equipment scope");
        var rows:Array=[],seen:Object={},slots:Object={};
        for each(var pi:Object in dm.myPlayerData.items){
            if(pi.equipped<1||pi.equipped>team)continue;
            need(integral(pi.equipped,1,team)&&integral(pi.playerItemID,1,MAX)&&integral(pi.itemID,1,MAX)&&
                integral(pi.equipmentID,0,8)&&integral(pi.colorID,0,255)&&integral(pi.power,0,MAX)&&
                integral(pi.weight,0,MAX)&&pi.equipmentType is String&&!seen[pi.playerItemID],
                "Invalid equipped Raid item");
            var key:String=pi.equipped+":"+pi.equipmentType+":"+pi.equipmentID;
            need(!slots[key],"Duplicate Raid equipment slot");
            slots[key]=true;seen[pi.playerItemID]=true;
            rows.push([pi.equipped,pi.equipmentType,pi.equipmentID,pi.itemID,pi.colorID,pi.power,pi.weight]);
        }
        need(rows.length>0&&rows.length<=team*26,"Incomplete Raid equipment");
        for(var slot:int=1;slot<=team;slot++)need(slots[slot+":torso:0"]&&slots[slot+":leg:0"],"Incomplete Raid body");
        rows.sort(function(a:Array,b:Array):Number{
            if(a[0]!=b[0])return a[0]-b[0];
            if(a[1]!=b[1])return a[1]<b[1]?-1:1;
            return a[2]-b[2];
        });
        return JSON.stringify(rows);
    }
    private static function cells(a:*,plan:Object,hostile:Boolean):Array {
        need(a is Array&&a.length<=plan.rows*plan.columns,"Invalid Raid cells");
        var out:Array=[],allowed:Object={};
        for each(var cell:String in plan.layout.split("|")){
            var parts:Array=cell.split("_"),label:String=String(parts.shift());
            if(label=="XX")continue;
            for each(var pos:String in parts)allowed[Number(pos)]=true;
        }
        for each(var n:* in a){
            need(integral(n,1,plan.rows*plan.columns)&&n!=plan.start&&out.indexOf(n)<0&&
                allowed[n]&&(!hostile||plan.required.indexOf(n)>=0),"Invalid Raid progress cell");
            out.push(n);
        }
        return out;
    }
    private static function walkable(plan:Object,position:int,progress:Array):Boolean {
        if(!integral(position,1,plan.rows*plan.columns))return false;
        for each(var cell:String in plan.layout.split("|")){
            var parts:Array=cell.split("_"),label:String=String(parts.shift());
            if(parts.indexOf(String(position))>=0){
                if(label=="XX")return false;
                return progress.indexOf(position)>=0;
            }
        }
        return true;
    }
    private static function startPairs(a:*,plan:Object):Array {
        need(a is Array&&a.length<=plan.rows*plan.columns+1,"Invalid Raid start positions");
        var out:Array=[];
        for(var i:int=0;i<a.length;i++){
            if(a[i]==null)continue;
            var pair:Object=a[i];
            need(plan.required.indexOf(i)>=0&&integral(pair.player1Step,0,20)&&integral(pair.player2Step,0,20)&&
                pair.player1Step!=pair.player2Step,"Invalid Raid start pair");
            out.push([i,pair.player1Step,pair.player2Step]);
        }
        return out;
    }
    private static function restorePairs(a:*,plan:Object):Array {
        need(a is Array&&a.length<=plan.required.length,"Invalid Raid start pairs");
        var out:Array=[];
        for each(var pair:Array in a){
            need(pair&&pair.length==3&&plan.required.indexOf(pair[0])>=0&&out[pair[0]]==null&&
                integral(pair[1],0,20)&&integral(pair[2],0,20)&&pair[1]!=pair[2],"Invalid Raid start pair");
            out[pair[0]]={player1Step:pair[1],player2Step:pair[2]};
        }
        return out;
    }
    private static function stats(row:Object):Object {
        need(row&&row.missionOriginValuesCreated is Boolean,"Invalid Raid stats row");
        var out:Object={missionOriginValuesCreated:row.missionOriginValuesCreated};
        for each(var key:String in STATS){
            need(integral(row[key],key=="hp"?-MAX:0,MAX),"Invalid Raid mech statistic");
            out[key]=row[key];
        }
        need(out.hpMax>0&&out.hp<=out.hpMax,"Invalid Raid HP");
        return out;
    }
    // Only stable map screens; callers must prove no in-flight native
    // battle/result transition. Damaged-enemy markers stay exact.
    public static function snapshot(dm:Object,plan:Object,t:Object):Object {
        need(guest(dm)&&ticketOK(t,plan)&&dm.raidData&&dm.raidData.isRaidInProgress(),"No active local Raid");
        var p:Object=dm.myProfile,raw:Object=dm.guestSharedObject.data.profile;
        need(raw&&raw.missionID==0&&!raw.mission_layout&&
            dm.raidData.currentLevel===plan.tier&&dm.raidData.mechsPerPlayer===plan.team&&
            dm.raidData.layout===plan.layout&&dm.raidData.themeID===plan.theme,"Raw campaign or Raid status mismatch");
        need(p.missionID===t.missionID&&p.currentStoryID===2&&p.mission_layout===plan.layout&&
            p.mission_rows===plan.rows&&p.mission_columns===plan.columns&&p.mission_themeID===plan.theme&&
            p.mission_startingPosition===plan.start,"Foreign Raid map identity");
        need(integral(p.mission_playerPosition,1,plan.rows*plan.columns)&&p.mission_mechStats is Array&&
            p.mission_mechStats.length===plan.team&&integral(p.missionCurrentMechID,1,plan.team),"Invalid Raid position or mech selection");
        need(mapColor(p.mission_colorID,plan),"Unexpected Raid map color "+p.mission_colorID);
        need(p.mission_flag is String&&p.mission_flag.length<=32&&integral(p.mission_difficulty,1,3)&&integral(p.mission_mode,0,2)&&
            p.mission_mode==int(plan.tier/2)&&p.mission_difficulty==p.mission_mode+1,"Unexpected Raid map flag/difficulty");
        need(integral(p.mission_gold,0,MAX)&&integral(p.mission_xp,0,MAX),"Invalid Raid provisional spoils");
        need(p.mission_upgrades is Array&&p.mission_upgrades.length==0&&p.mission_loot is Array&&p.mission_loot.length==0,
            "Unsupported Raid pickups/loot checkpoint");
        var progress:Array=cells(p.mission_progress,plan,false),damaged:Array=cells(p.mission_damagedEnemies,plan,true);
        need(walkable(plan,p.mission_playerPosition,progress),"Blocked Raid position");
        var rows:Array=[],firstLive:int=0;
        for each(var row:Object in p.mission_mechStats){
            var r:Object=stats(row);rows.push(r);
            if(!firstLive&&r.hp>0)firstLive=rows.length;
        }
        need(firstLive>0,"No live Raid mech");
        // Native fresh map init selects the first live mech. A dead prior
        // selected slot must not prevent a stable surviving team checkpoint.
        var active:int=rows[p.missionCurrentMechID-1].hp>0?p.missionCurrentMechID:firstLive;
        return {version:1,ticket:JSON.parse(JSON.stringify(t)),raidID:plan.raidID,team:plan.team,
            equipment:equipment(dm,plan.team),position:p.mission_playerPosition,activeMech:active,
            mode:p.mission_mode,difficulty:p.mission_difficulty,color:p.mission_colorID,flag:p.mission_flag,
            gold:p.mission_gold,xp:p.mission_xp,progress:progress,damaged:damaged,stats:rows,
            startPairs:startPairs(p.mission_startPositions,plan)};
    }
    // Rehydrate validated typed mission stats only from a proved matching
    // pending attempt and idle native/raw profile. Never clear another mission.
    // Unknown spoil/upgrade states intentionally fail closed; the two exact
    // captures contain no loot or upgrade cells. No score/reward claim here.
    public static function restore(dm:Object,plan:Object,t:Object,s:Object,statsCtor:Class,missionCtor:Class):Object {
        need(s&&s.equipment===equipment(dm,plan.team),"Foreign Raid checkpoint");
        return validated(dm,plan,t,s,statsCtor,missionCtor);
    }
    // A separate read-only predicate, never used to hydrate the active map.
    // A valid but differently equipped pending checkpoint can be discarded
    // only through an explicit confirmation; malformed data stays untouched.
    public static function incompatible(dm:Object,plan:Object,t:Object,s:Object,statsCtor:Class,missionCtor:Class):Boolean {
        if(!s||s.equipment===equipment(dm,plan.team))return false;
        validated(dm,plan,t,s,statsCtor,missionCtor);
        return true;
    }
    private static function validated(dm:Object,plan:Object,t:Object,s:Object,statsCtor:Class,missionCtor:Class):Object {
        need(guest(dm)&&ticketOK(t,plan)&&s&&s.version===1&&sameTicket(s.ticket,t)&&
            s.raidID===plan.raidID&&s.team===plan.team&&s.equipment is String&&s.equipment.length<=16384,"Foreign Raid checkpoint");
        var fingerprint:Array=JSON.parse(s.equipment) as Array;
        need(fingerprint&&fingerprint.length>0&&fingerprint.length<=plan.team*26,"Invalid saved Raid equipment");
        var slots:Object={};
        for each(var part:Array in fingerprint){
            need(part&&part.length===7&&integral(part[0],1,plan.team)&&typeof part[1]=="string"&&
                integral(part[2],0,8)&&integral(part[3],1,MAX)&&integral(part[4],0,255)&&
                integral(part[5],0,MAX)&&integral(part[6],0,MAX),"Invalid saved Raid equipment");
            var slotKey:String=part[0]+":"+part[1]+":"+part[2];
            need(!slots[slotKey],"Duplicate saved Raid equipment slot");slots[slotKey]=true;
        }
        for(var slot:int=1;slot<=plan.team;slot++)need(slots[slot+":torso:0"]&&slots[slot+":leg:0"],"Incomplete saved Raid body");
        var p:Object=dm.myProfile,raw:Object=dm.guestSharedObject.data.profile;
        need(p.missionID==0&&!p.mission_layout&&raw&&raw.missionID==0&&!raw.mission_layout,
            "Existing native campaign must not be overwritten");
        need(integral(s.position,1,plan.rows*plan.columns)&&integral(s.activeMech,1,plan.team)&&
            integral(s.mode,0,2)&&s.mode==int(plan.tier/2)&&s.difficulty==s.mode+1&&mapColor(s.color,plan)&&s.flag is String&&s.flag.length<=32&&
            integral(s.gold,0,MAX)&&integral(s.xp,0,MAX)&&s.stats is Array&&s.stats.length===plan.team,
            "Malformed Raid checkpoint");
        var progress:Array=cells(s.progress,plan,false),damaged:Array=cells(s.damaged,plan,true),rows:Array=[];
        need(walkable(plan,s.position,progress),"Blocked Raid position");
        for each(var row:Object in s.stats){
            var r:Object=stats(row),typed:Object=new statsCtor();
            for(var k:String in r)typed[k]=r[k];
            rows.push(typed);
        }
        need(rows[s.activeMech-1].hp>0,"No live active Raid mech");
        var m:Object=new missionCtor();
        m.missionID=t.missionID;m.rows=plan.rows;m.columns=plan.columns;m.layout=plan.layout;
        m.startingPosition=plan.start;m.playerPosition=s.position;m.themeID=plan.theme;
        m.mode=s.mode;m.difficulty=s.difficulty;m.colorID=s.color;m.flag=s.flag;m.raidMechsPerPlayer=plan.team;
        m.mechsStats=rows;m.progress=progress;m.loot=[];m.upgrades=[];m.gold=s.gold;m.xp=s.xp;
        // Native updateMissionData sets startingPosition from playerPosition;
        // caller MUST restore the exact original start separately. No writes.
        // Return original sparse native start steps, not generated positions.
        return {mission:m,originalStart:plan.start,activeMech:s.activeMech,damaged:damaged,
            startPositions:restorePairs(s.startPairs,plan)};
    }
}
}
