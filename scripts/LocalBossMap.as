package {
import flash.utils.getDefinitionByName;
// The offline client's original regular templates contain ME/TK/JP, never
// the server's missing boss map. Keep the chosen original geometry and all
// tile coordinates, but mark one existing enemy tile BS when a captured campaign
// boss profile exists. The native engine then uses its real boss route.
// This is a local layout adaptation, not a recovered server map.
public class LocalBossMap {
    public static function prepare(dm:Object):void {
        try {
            var p:Object=dm.myProfile;
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!p||!p.mission_layout||p.missionID<=0)return;
            if(p.currentStoryID!=0&&p.currentStoryID!=1&&p.currentStoryID!=3)return;
            if(dm.raidData.isRaidInProgress())return;
            // Original capture contains the same first mission map twice.
            // Its enemy art is M1 (mech_1), not the legacy tutorial ME;
            // the geometry, entry and both loot positions are identical.
            if(!Object(getDefinitionByName("net.battleMechsMulti.managers.BMTutorialManager")).gi().isTutorialActive()&&
                p.currentStoryID==0&&p.currentMissionSlot==0&&p.currentMissionMode==0&&p.missionID==1&&
                p.mission_rows==3&&p.mission_columns==3&&p.mission_startingPosition==8&&p.mission_playerPosition==8&&
                p.mission_progress.length==0&&p.mission_layout=="ME_5|L1_1_3")p.mission_layout="M1_5|L1_1_3";
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(p.currentStoryID,p.currentMissionSlot);
            if(!loc||!loc.bossID||!dm.missionBossData[loc.bossID]||!dm.missionMapObjectDB["BS"])return;
            if(!OfflineBosses.boss(p.currentStoryID,loc.campaignID,String(loc.bossID),p.currentMissionMode))return;
            var layout:String=String(p.mission_layout),result:String=mark(layout);
            if(result!=layout)p.mission_layout=result;
        }catch(e:Error){trace("Local boss map",e.message);}
    }
    public static function mark(layout:String):String {
        var groups:Array=layout.split("|"),best:int=-1,priority:int=-1;
        for(var i:int=0;i<groups.length;i++){
            var parts:Array=String(groups[i]).split("_"),kind:String=String(parts[0]);
            if(/^(BS|B1|B2|B3)$/.test(kind))return layout;
            var rank:int=/^(ME|M1|M2|M3)$/.test(kind)?2:/^(TK|T1|T2|T3|JP|J1|J2|J3)$/.test(kind)?1:-1;
            if(parts.length>1&&rank>=0&&rank>=priority){best=i;priority=rank;}
        }
        if(best<0)return layout;
        var selected:Array=String(groups[best]).split("_"),tile:String=String(selected.pop());
        if(!/^\d+$/.test(tile))return layout;
        if(selected.length==1)groups[best]="BS_"+tile;
        else{groups[best]=selected.join("_");groups.splice(best+1,0,"BS_"+tile);}
        return groups.join("|");
    }
}
}
