package {
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;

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
    private static function terminal(s:String):Boolean {return s=="x"||s=="v";}
    private static function storyOK(n:int):Boolean {return n==0||n==1||n==3;}
    private static function rowMatches(row:Object,p:Object,story:int,slot:int):Boolean {return row&&row.version==1&&row.id==p.missionID&&row.story==story&&row.slot==slot&&row.mode>=0&&row.mode<=2;}
    private static const TRANSIENT:Array=["missionID","mission_layout","mission_mechStats","mission_startingPosition","mission_playerPosition","mission_themeID","mission_flag","mission_rows","mission_columns","mission_progress","mission_loot","mission_colorID","mission_startPositions","mission_computerItems","mission_damagedEnemies","mission_gold","mission_xp","mission_upgrades","missionCurrentMechID","nextMissionBonus"];
    private static const META:Array=["mechCampaignResume","mechCampaignTeam","mechCampaignAbort"];
    public static function record(dm:Object):void {
        try {
            var p:Object=dm.myProfile;
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject||!p||int(p.missionID)<=0)return;
            if(int(p.currentMissionSlot)+1!=int(p.missionID))return;
            dm.guestSharedObject.data.mechCampaignResume={version:1,id:int(p.missionID),story:int(p.currentStoryID),slot:int(p.currentMissionSlot),mode:int(p.currentMissionMode)};
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(p.currentStoryID,p.currentMissionSlot);
            if(loc&&active(progress(p,loc,p.currentStoryID,p.currentMissionSlot,p.currentMissionMode)))delete dm.guestSharedObject.data.mechCampaignAbort;
        }catch(e:Error){trace("Local campaign resume record",e.message);}
    }
    // null = no saved map, terminal = confirmed closed mission, mode -1 =
    // ambiguous saved map. Never infer a different story from a bare slot.
    public static function pending(dm:Object):Object {
        var p:Object=dm.myProfile;
        if(!p||!(p.missionID>0)||!p.mission_layout)return null;
        var slot:int=int(p.missionID)-1,story:int=int(p.currentStoryID),loc:Object;
        try {
            var root:Object=dm.guestSharedObject.data,row:Object=root.mechCampaignResume,team:Object=root.mechCampaignTeam;
            // Native load can lose the current story. Require matching team
            // and resume metadata before correcting another story identifier.
            if(row&&row.version==1&&row.id==p.missionID&&row.slot==slot&&storyOK(int(row.story))&&
               (!storyOK(story)||(team&&team.version==1&&team.id==row.id&&team.story==row.story&&team.mode==row.mode)))
                story=int(row.story);
            if(!storyOK(story))throw Error("Unknown saved story");
            loc=dm.singlePlayerM.getSpecificMissionDB(story,slot);
            if(!loc)throw Error("Unknown saved mission");
            var matched:Boolean=rowMatches(row,p,story,slot),found:Array=[];
            var marker:Object=root.mechCampaignAbort;
            if(matched&&active(progress(p,loc,story,slot,int(row.mode))))
                return {story:story,slot:slot,mode:int(row.mode)};
            for(var mode:int=0;mode<3;mode++)if(active(progress(p,loc,story,slot,mode)))found.push(mode);
            // Old v75 aborts saved the native x/v terminal flag without
            // clearing the map. A matching resume row plus no active variant
            // proves closure. The new abort marker additionally keys layout.
            if(matched&&!found.length&&terminal(progress(p,loc,story,slot,int(row.mode))))
                return {story:story,slot:slot,mode:int(row.mode),terminal:true};
            if(!found.length&&marker&&marker.version==1&&marker.id==p.missionID&&marker.story==story&&marker.slot==slot&&
               marker.mode>=0&&marker.mode<=2&&marker.layout==p.mission_layout&&terminal(progress(p,loc,story,slot,int(marker.mode))))
                return {story:story,slot:slot,mode:int(marker.mode),terminal:true};
            if(found.length==1)return {story:story,slot:slot,mode:int(found[0])};
            if(found.length>1&&p.currentMissionSlot==slot&&found.indexOf(int(p.currentMissionMode))>=0)
                return {story:story,slot:slot,mode:int(p.currentMissionMode)};
        }catch(e:Error){trace("Local campaign resume pending",e.message);}
        return {story:story,slot:slot,mode:-1};
    }
    // Clear ONLY transient mission data. Existing progression flags, all
    // currency, equipment, levels, daily rewards, Arena and other saves stay.
    // On explicit abandon, change the one unambiguous active progress row.
    private static function discard(dm:Object,saved:Object,explicit:Boolean):Boolean {
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,old:Object= {},meta:Object={},had:Object={};
        if(!p||p.missionID<=0||!p.mission_layout)return true;
        if(!explicit&&(!saved||!saved.terminal))return false;
        if(LocalArenaMatch.active||screens().isBattleOpened()||screens().isScreenOpened("screenMissionBaseMap"))return false;
        var previous:String=null,changed:Boolean=false;
        try {
            for each(var k:String in TRANSIENT)old[k]=p[k];
            for each(k in META){had[k]=root.hasOwnProperty(k);meta[k]=root[k];}
            if(explicit&&saved&&storyOK(int(saved.story))&&saved.mode>=0&&saved.mode<=2){
                var loc:Object=dm.singlePlayerM.getSpecificMissionDB(saved.story,saved.slot);
                previous=progress(p,loc,saved.story,saved.slot,saved.mode);
                if(active(previous)){
                    p.updateMissionProgress(saved.story,saved.slot,previous=="r"?"v":"x",saved.mode);changed=true;
                }
            }
            p.clearMissionData();p.mission_gold=0;p.mission_xp=0;p.mission_upgrades=[];p.missionCurrentMechID=1;
            for each(k in META)delete root[k];
            dm.saveGuestData("local campaign closed map recovery");
            if(dm.guestSharedObject.flush()!="flushed"||root.profile.missionID!=0||root.profile.mission_layout!="")
                throw Error("Mission recovery storage unavailable");
            return true;
        }catch(e:Error){
            try{
                for each(k in TRANSIENT)if(old.hasOwnProperty(k))p[k]=old[k];
                if(changed)p.updateMissionProgress(saved.story,saved.slot,previous,saved.mode);
                for each(k in META){if(had[k])root[k]=meta[k];else delete root[k];}
                dm.saveGuestData("local campaign recovery rollback");dm.guestSharedObject.flush();
            }catch(rollback:Error){trace("Campaign recovery rollback",rollback.message);}
            trace("Campaign recovery",e.message);return false;
        }
        return false;
    }
    // The native guest loader can suppress a finished mission in memory
    // while the prior serialized SOL still carries its paid terminal map.
    // Prove the saved story, slot, mode and terminal flag before reconciling.
    private static function rawFlag(raw:Object,story:int,slot:int,mode:int):String {
        var fields:Array=story==0?["mapProgress","mapProgressHard","mapProgressInsane"]:
            story==1?["mapProgress1Normal","mapProgress1Hard","mapProgress1Insane"]:
            ["mapProgress3Normal","mapProgress3Hard","mapProgress3Insane"];
        var flags:*=raw[fields[mode]];
        if(flags is Array)return String(flags[slot]);
        if(flags is String)return String(flags).charAt(slot);
        return "";
    }
    private static function discardStoredTerminal(dm:Object,raw:Object):Boolean {
        var root:Object=dm.guestSharedObject.data,p:Object=dm.myProfile,row:Object=root.mechCampaignResume;
        // A terminal abort marker contains the same identity plus the exact
        // saved layout. If (and only if) the resume row is genuinely absent,
        // accept that stronger proof. Never replace a malformed or conflicting
        // existing resume row, nor infer a story/difficulty from a bare slot.
        if(!root.hasOwnProperty("mechCampaignResume")){
            var marker:Object=root.mechCampaignAbort;
            if(!marker||marker.layout!==raw.mission_layout)return false;
            row=marker;
        }
        if(!row||row.version!=1||row.id!=raw.missionID||row.slot+1!=row.id||
           !storyOK(int(row.story))||row.mode<0||row.mode>2)return false;
        if(raw.currentStoryID!=row.story||raw.currentMissionSlot!=row.slot||raw.currentMissionMode!=row.mode)return false;
        var loc:Object=dm.singlePlayerM.getSpecificMissionDB(int(row.story),int(row.slot));
        if(!loc||int(loc.subType)==3||!terminal(rawFlag(raw,int(row.story),int(row.slot),int(row.mode))))return false;
        for(var mode:int=0;mode<3;mode++)if(active(rawFlag(raw,int(row.story),int(row.slot),mode)))return false;
        if(LocalArenaMatch.active||screens().isBattleOpened()||screens().isScreenOpened("screenMissionBaseMap"))return false;
        // A raw-only stale tail must never invoke native saveGuestData: it
        // rewrites the entire profile and can normalize unrelated native rows.
        // p is already cleared by the native loader; modify only serialized
        // transient keys, preserving all other profile and root references.
        if(!p||int(p.missionID)!=0||String(p.mission_layout)!="")return false;
        var out:Object={},meta:Object={},had:Object={},changed:Boolean=false;
        var zeros:Array=["missionID","mission_hp","mission_energy","mission_energyRegeneration","mission_heat","mission_heatCooling","mission_bullets","mission_rockets","mission_startingPosition","mission_playerPosition","mission_themeID","mission_rows","mission_columns","mission_gold","mission_xp","mission_colorID"];
        var strings:Array=["mission_layout","mission_flag"],arrays:Array=["mission_progress","mission_upgrades","mission_loot"];
        try {
            // Reject unrelated or malformed recovery metadata rather than
            // deleting it. Only the exact proved terminal map is discarded.
            for each(var k:String in META){
                had[k]=root.hasOwnProperty(k);meta[k]=root[k];
                if(had[k]&&(!meta[k]||meta[k].version!=1||meta[k].id!=row.id||meta[k].story!=row.story||meta[k].mode!=row.mode))return false;
            }
            if(had["mechCampaignAbort"]&&(meta["mechCampaignAbort"].slot!=row.slot||meta["mechCampaignAbort"].layout!=raw.mission_layout))return false;
            for(var key:String in raw)out[key]=raw[key];
            // Reset precisely the native serialized mission tail. Missing
            // optional fields remain missing, and difficulty/selection stay.
            for each(k in zeros)if(raw.hasOwnProperty(k))out[k]=0;
            for each(k in strings)if(raw.hasOwnProperty(k))out[k]="";
            for each(k in arrays)if(raw.hasOwnProperty(k))out[k]=[];
            if(out.missionID!=0||out.mission_layout!="")return false;
            changed=true;root.profile=out;
            for each(k in META)if(had[k])delete root[k];
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Stored mission recovery storage unavailable");
            return true;
        }catch(e:Error){
            if(changed)try{
                root.profile=raw;
                for each(k in META){if(had[k])root[k]=meta[k];else delete root[k];}
                dm.guestSharedObject.flush();
            }catch(rollback:Error){}
            trace("Stored campaign reconciliation",e.message);return false;
        }
        return false;
    }
    public static function blocked(dm:Object):Boolean {
        var saved:Object=pending(dm);
        if(!saved){
            var root:Object=dm.guestSharedObject.data,raw:Object=root.profile;
            if(raw&&raw.missionID>0&&raw.mission_layout)return !discardStoredTerminal(dm,raw);
            return false;
        }
        return !(saved.terminal&&discard(dm,saved,false));
    }
    // Native abort flags are set before this callback. Defer the local
    // result until confirmation has finished its synchronous pleaseWait
    // setup, remove that overlay, and persist the terminal identity before
    // showing native DEFEAT. Interrupted exits can be recovered on restart.
    public static function abortLocal(map:Object):void {
        var dm:Object=data(),p:Object=dm.myProfile,sm:Object=screens();
        var id:int=p.missionID,story:int=p.currentStoryID,slot:int=p.currentMissionSlot,mode:int=p.currentMissionMode;
        var layout:String=String(p.mission_layout);
        setTimeout(function():void {
            try {
                sm.removeScreen("screenConfirmation");
                if(!p||p.missionID!=id||p.mission_layout!=layout)return;
                if(dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&!dm.raidData.isRaidInProgress()&&storyOK(story)&&slot+1==id&&mode>=0&&mode<=2){
                    var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot);
                    if(loc&&terminal(progress(p,loc,story,slot,mode))){
                        var root:Object=dm.guestSharedObject.data;
                        root.mechCampaignResume={version:1,id:id,story:story,slot:slot,mode:mode};
                        root.mechCampaignAbort={version:1,id:id,story:story,slot:slot,mode:mode,layout:layout};
                        dm.saveGuestData("local campaign abort terminal");
                        if(dm.guestSharedObject.flush()!="flushed")throw Error("Abort storage unavailable");
                    }
                }
                map.missionAborted(0,0,null);
                dm.saveGuestData("local campaign abort result");dm.guestSharedObject.flush();
            }catch(e:Error){
                trace("Local abort",e.message);
                sm.screenConfirmation.displayCustomMessage("Could not finish the local abort. Restart and reopen Campaign to recover the mission.");
            }
        },1);
    }
    private static function offerRecovery(dm:Object,saved:Object):void {
        var p:Object=dm.myProfile,sm:Object=screens(),id:int=p.missionID,layout:String=String(p.mission_layout);
        sm.screenConfirmation.displayCustomYesNoQuestion("Discard only the stuck mission? Your completed missions, items, gold, tokens and Arena progress stay. Fuel already used and unclaimed mission loot are not refunded.",function(yes:Boolean):void{
            if(!yes||p.missionID!=id||p.mission_layout!=layout)return;
            if(discard(dm,saved,true))sm.screenConfirmation.displayCustomMessage("Stuck mission cleared. Your profile is preserved. Open Campaign or Arena again.");
            else sm.screenConfirmation.displayCustomMessage("Could not clear mission safely. Your profile has not been overwritten.");
        });
    }
    public static function open(screen:Object):Boolean {
        var dm:Object=data();
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject||LocalArenaMatch.active)return false;
        if(opening)return true;
        var saved:Object=pending(dm);
        var sm:Object=screens(),p:Object=dm.myProfile;
        if(!saved){
            var raw:Object=dm.guestSharedObject.data.profile;
            if(raw&&raw.missionID>0&&raw.mission_layout){
                if(discardStoredTerminal(dm,raw))return false;
                sm.screenConfirmation.displayCustomMessage("A saved mission could not be recovered safely. Campaign and Arena are blocked to prevent losing progress. No saved data was erased.");
                return true;
            }
            return false;
        }
        if(saved.terminal){if(discard(dm,saved,false))return false;offerRecovery(dm,saved);return true;}
        if(saved.mode<0||p.mission_rows<=0||p.mission_columns<=0){offerRecovery(dm,saved);return true;}
        if(!LocalCampaignTeam.valid(p)||p.currentStoryID!=saved.story||p.currentMissionMode!=saved.mode){
            // Try the exact saved team snapshot after restoring its identity.
            var oldStory:int=p.currentStoryID,oldSlot:int=p.currentMissionSlot,oldMode:int=p.currentMissionMode;
            p.currentStoryID=saved.story;p.setCurrentMissionSlot(saved.slot);p.setCurrentMissionMode(saved.mode);LocalCampaignTeam.restore(dm);
            if(!LocalCampaignTeam.valid(p)){p.currentStoryID=oldStory;p.setCurrentMissionSlot(oldSlot);p.setCurrentMissionMode(oldMode);offerRecovery(dm,saved);return true;}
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
