// STAGED: construct typed native mission and opponent drafts, without
// touching guest save, main profile, wallet, network, or opening screens.
// The caller must implement exact guarded hooks + atomic transactions first.
package {
public class LocalRaidNativeDraft {
    private static const STATS:Array=["hp","hpMax","energy","energyRegeneration","heat","heatCooling","bullets","rockets"];
    private static function whole(v:*):Boolean {return typeof v=="number"&&isFinite(v)&&v>=0&&Math.floor(v)==v;}
    private static function need(test:Boolean,msg:String):void {if(!test)throw Error(msg);}
    public static function mission(dm:Object,plan:Object,missionID:int,mode:int,statsCtor:Class,missionCtor:Class):Object {
        need(dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID,"Guest profile required");
        need(dm.gameType==1||dm.gameType==2,"Local engine required");
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data;
        // Never reinterpret or discard a campaign, even if its native
        // in-memory missionID was suppressed while raw save is still active.
        need(!p.missionID&&!p.mission_layout&&root.profile&&!root.profile.missionID&&!root.profile.mission_layout,"Finish the current mission first");
        need(plan&&plan.team>=1&&plan.team<=3&&plan.tier>=0&&plan.tier<6&&mode==int(plan.tier/2),"Invalid captured tier/mode");
        need(missionID>0&&dm.areMechsReadyForBattle(plan.team),"Required RAID mechs are not ready");
        need(!dm.myPlayerData.isBlockedFromPlayingInCompetitveBattles(plan.team),"A selected mech is not permitted");
        var ids:Array=[],rows:Array=[];
        for(var slot:int=1;slot<=plan.team;slot++)ids.push(slot);
        need(dm.mechIsOverWeight(ids)==0,"A RAID mech exceeds weight limit");
        for(slot=1;slot<=plan.team;slot++){
            need(!dm.doesMechHaveInvalidHPDueToOverload(slot),"Invalid HP");
            var row:Object=new statsCtor(),weight:Number=0,seen:Object={};
            for each(var pi:Object in dm.myPlayerData.items){
                if(pi.equipped!=slot)continue;
                var r:Object=dm.itemsDB[pi.itemID],key:String=pi.equipmentType+":"+pi.equipmentID;
                need(r&&r.type==pi.equipmentType&&!seen[key]&&whole(pi.weight),"Invalid equipped RAID item");
                seen[key]=true;weight+=pi.weight;
                if(["torso","leg","module"].indexOf(r.type)<0)continue;
                row.hp+=r.HPBase;row.energy+=r.energyBase;row.energyRegeneration+=r.energyAddon;
                row.heat+=r.heatBase;row.heatCooling+=r.heatAddon;row.bullets+=r.bullets;row.rockets+=r.rockets;
            }
            need(weight<=dm.weightMax+dm.weightOverload,"RAID overweight");
            row.hp-=dm.getOverloadHPPenaltyForWeight(weight);row.hpMax=row.hp;
            // Deliberately NO LocalPremiumShop.boostFreshStats: the original
            // BMDataManager.hasHpBonus() excludes active Raid.
            need(row.hp>0,"RAID mech HP would be zero");
            for each(var stat:String in STATS)need(whole(row[stat]),"Invalid native mech stat");
            rows.push(row);
        }
        var m:Object=new missionCtor();
        m.missionID=missionID;m.rows=plan.rows;m.columns=plan.columns;m.layout=plan.layout;
        m.startingPosition=plan.start;m.playerPosition=plan.start;m.themeID=plan.theme;
        m.mode=mode;m.difficulty=mode+1;m.raidMechsPerPlayer=plan.team;
        m.mechsStats=rows;m.progress=[];m.loot=[];m.upgrades=[];m.gold=0;m.xp=0;
        // Caller still must snapshot original story/slot/mode and transient
        // fields, bind missionID to durable attempt and commit exactly once.
        return m;
    }
    public static function opponentVector(dm:Object,plan:Object,position:int,type:String,C:Class,vector:Object):Object {
        // A caller must supply a new typed Vector.<BMMechStructure>, built by
        // a native ABC wrapper. No attempts to construct generic Vector.<Object>.
        need(dm&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&vector&&vector.length==0,"Invalid opponent vector");
        var enc:Object=LocalRaidMapPlan.encounter(plan,position,type);
        need(enc&&enc.members.length==plan.team,"No exact captured raid encounter");
        var staged:Array=[];
        for each(var member:Array in enc.members){
            var mech:Object=new C("itemID"),slots:Object={};
            for each(var slot:String in C.ALL_ITEMS){
                mech[slot]=0;
                if(mech.hasOwnProperty(slot+"_colorID"))mech[slot+"_colorID"]=0;
            }
            for each(var part:Object in member){
                need(C.ALL_ITEMS.indexOf(part.slot)>=0&&!slots[part.slot]&&dm.itemsDB[part.item],"Missing captured raid equipment");
                slots[part.slot]=true;mech[part.slot]=part.item;
                if(mech.hasOwnProperty(part.slot+"_colorID"))mech[part.slot+"_colorID"]=part.color;
            }
            need(mech.leg&&mech.torso,"Captured raid enemy has missing body");
            mech.playerID=dm.LOCAL_OPPONENT_ID;staged.push(mech);
        }
        // All captured structures validated before the caller's typed
        // vector is populated. No calls to addInventoryItem on the player.
        for each(var ready:Object in staged)vector.push(ready);
        return vector;
    }
}
}
