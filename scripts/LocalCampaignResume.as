package {
import flash.utils.getDefinitionByName;

// A local mission ID is its native slot plus one. The world-map UI can reset
// the current selection on reopen; that is not permission to discard a saved
// mission or charge its fuel a second time. Resume the native saved map.
public class LocalCampaignResume {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var opening:Boolean=false;
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function progress(p:Object,loc:Object,story:int,slot:int,mode:int):String {
        return String(int(loc.subType)==3?p.getDungeonProgress(story,loc.locationID,mode):p.getMapProgress(story,mode)[slot]);
    }
    private static function active(s:String):Boolean {return s=="c"||s=="r";}
    public static function record(dm:Object):void {
        try {
            var p:Object=dm.myProfile;
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject||!p||int(p.missionID)<=0)return;
            if(int(p.currentMissionSlot)+1!=int(p.missionID))return;
            dm.guestSharedObject.data.mechCampaignResume={version:1,id:int(p.missionID),story:int(p.currentStoryID),slot:int(p.currentMissionSlot),mode:int(p.currentMissionMode)};
        }catch(e:Error){trace("Local campaign resume record",e.message);}
    }
    // null = no pending map, mode -1 = ambiguous saved map, do not overwrite.
    public static function pending(dm:Object):Object {
        var p:Object=dm.myProfile;
        if(!p||!(p.missionID>0)||!p.mission_layout)return null;
        var slot:int=int(p.missionID)-1,story:int=int(p.currentStoryID),loc:Object;
        try {
            loc=dm.singlePlayerM.getSpecificMissionDB(story,slot);
            if(!loc)throw Error("Unknown saved mission");
            var row:Object=dm.guestSharedObject.data.mechCampaignResume;
            if(row&&row.version==1&&row.id==p.missionID&&row.story==story&&row.slot==slot&&row.mode>=0&&row.mode<=2&&active(progress(p,loc,story,slot,int(row.mode))))
                return {story:story,slot:slot,mode:int(row.mode)};
            var found:Array=[],completed:Boolean=false;
            for(var mode:int=0;mode<3;mode++) {
                var s:String=progress(p,loc,story,slot,mode);
                if(active(s))found.push(mode);
                if(s=="v")completed=true;
            }
            if(found.length==1)return {story:story,slot:slot,mode:int(found[0])};
            if(found.length>1&&p.currentMissionSlot==slot&&found.indexOf(int(p.currentMissionMode))>=0)
                return {story:story,slot:slot,mode:int(p.currentMissionMode)};
            if(!found.length&&completed)return null;
        }catch(e:Error){trace("Local campaign resume pending",e.message);}
        return {story:story,slot:slot,mode:-1};
    }
    public static function open(screen:Object):Boolean {
        var dm:Object=data();
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject||LocalArenaMatch.active)return false;
        if(opening)return true;
        var saved:Object=pending(dm);
        if(!saved)return false;
        var sm:Object=screens(),p:Object=dm.myProfile;
        if(saved.mode<0||p.mission_rows<=0||p.mission_columns<=0){
            sm.screenConfirmation.displayCustomMessage("Saved campaign mission could not be identified. Your progress has not been overwritten.");return true;
        }
        if(!LocalCampaignTeam.valid(p)){
            sm.screenConfirmation.displayCustomMessage("Saved campaign team stats are incomplete. Your progress has not been overwritten.");return true;
        }
        // Match the native world-map enterNewMission transition, without
        // invoking createMissionLocally, subtracting fuel or recreating loot.
        try {
            p.currentStoryID=saved.story;p.setCurrentMissionSlot(saved.slot);p.setCurrentMissionMode(saved.mode);
            record(dm);dm.saveGuestData("resume local campaign");
            opening=true;
            var enter:Function=function():void {
                try {
                    sm.screenTransitionsManager.removeCurrentScreen();
                    sm.addScreen("screenMissionBaseMap");
                    sm.screenMissionBaseMap.refreshScreen(false);
                    if(dm.useHiddenBaseMap){dm.battleMechsPerPlayer=dm.getCurrentMissionMechsPerPlayer();sm.addBattleScreens();}
                }catch(err:Error){trace("Local campaign open",err.message);sm.screenBlack.unBlockOpeningScreen();sm.screenTransitionsManager.mainMenu(true);}
                opening=false;
            };
            if(sm.screenBlack.isActive()){sm.screenBlack.unBlockOpeningScreen();enter();}
            else if(dm.useHiddenBaseMap)sm.screenBlack.activateBlackScreen(null,true,true,null,0,true,enter);
            else sm.screenBlack.activateBlackScreen(enter,true,true,null,0);
        }catch(e:Error){opening=false;sm.screenConfirmation.displayCustomMessage("Could not reopen the saved mission: "+e.message);}
        return true;
    }
}
}
