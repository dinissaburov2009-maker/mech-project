package {
import flash.utils.getDefinitionByName;

// Native campaign revive confirmation spends only the captured 10 local
// tokens. Restore precisely the native HP/origin fields and persist both
// balance and restored mission state before displaying native animation.
public class LocalCampaignRevive {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const COST:uint=10;
    private static const FIELDS:Array=["hp","energy","energyRegeneration","heat","heatCooling","bullets","rockets"];
    private static const ORIGINS:Array=["hpMax","energyOrigin","energyRegenerationOrigin","heatOrigin","heatCoolingOrigin","bulletsOrigin","rocketsOrigin"];
    private static var armedMap:Object,armedDialog:Object,armedID:uint,armedStory:int,armedMode:int,busy:Boolean;
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function actualTutorial():Boolean{return Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();}
    private static function local(dm:Object):Boolean{return dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.myProfile&&dm.guestSharedObject&&!dm.raidData.isRaidInProgress()&&!LocalArenaMatch.active;}
    private static function notice(s:String):void {try{screens().screenConfirmation.displayCustomMessage(s);}catch(e:Error){trace("Local revive: "+s);}}
    private static function clear():void {armedMap=null;armedDialog=null;armedID=0;}
    // Native openReviveDialog just created the actual confirmation with
    // its original title/cost and callback. Keep its exact instance identity.
    public static function arm(map:Object):void {
        var dm:Object=data(),sm:Object=screens();
        if(!local(dm)||actualTutorial()||!map||!map.parent||!map.doesPlayerNeedToRevive())return;
        clear();var p:Object=dm.myProfile;
        if(!p.missionID||!p.mission_layout)return;
        armedMap=map;armedDialog=sm.screenBuyConfirmation;armedID=p.missionID;armedStory=p.currentStoryID;armedMode=p.currentMissionMode;
    }
    public static function insufficient(dialog:Object):void {
        var dm:Object=data();
        if(local(dm)&&!actualTutorial()&&dialog===armedDialog&&armedMap&&armedID==dm.myProfile.missionID){
            notice("Not enough tokens to revive.");return;
        }
        // Every other native confirmation retains its original action.
        dm.openBuyTokensPage("screenBuyConfirmation");
    }
    private static function snapshot(p:Object):Array {
        var rows:Array=[];
        for each(var st:Object in p.mission_mechStats){
            var row:Array=[];
            if(!st)throw Error("Incomplete mission stats");
            for(var i:int=0;i<FIELDS.length;i++){
                var v:Number=Number(st[FIELDS[i]]),o:Number=Number(st[ORIGINS[i]]);
                if(!isFinite(v)||!isFinite(o)||o<0||o>2147483647||(i==0&&o<=0))throw Error("Invalid mission stats");
                row.push(v);
            }
            rows.push(row);
        }
        return rows;
    }
    private static function restore(p:Object,rows:Array=null):void {
        for(var i:int=0;i<p.mission_mechStats.length;i++){
            var st:Object=p.mission_mechStats[i];
            for(var j:int=0;j<FIELDS.length;j++)st[FIELDS[j]]=rows?rows[i][j]:st[ORIGINS[j]];
        }
    }
    public static function buy(map:Object):void {
        if(busy)return;
        var dm:Object=data();
        // The genuinely active original tutorial keeps its original free
        // revive semantics, not the offline paid-campaign override.
        if(actualTutorial()){map.reviveSuccessful();return;}
        if(!local(dm))return;
        var p:Object=dm.myProfile,sm:Object=screens();
        if(map!==armedMap||map!==sm.screenMissionBaseMap||!map.parent||!armedID||armedID!=p.missionID||armedStory!=p.currentStoryID||armedMode!=p.currentMissionMode||!p.mission_layout||!map.doesPlayerNeedToRevive())return;
        var pending:Object=LocalCampaignResume.pending(dm);
        if(!pending||pending.mode<0||dm.missionReviveTokensCost!=COST){notice("Revive unavailable.");return;}
        if(p.tokens<COST||Number(p.tokens_bonus)+Number(p.tokens_supporter)<COST){notice("Not enough tokens to revive.");return;}
        busy=true;
        var before:Array=null,old:Array=[p.tokens,p.tokens_bonus,p.tokens_supporter],committed:Boolean=false;
        try {
            var count:int=dm.getCurrentMissionMechsPerPlayer();
            if(count<1||count>3||p.mission_mechStats.length!=count||p.missionMechsAlive()!=0)throw Error("Incomplete defeated team");
            before=snapshot(p);
            p.removeFromTokens(COST);restore(p);
            if(p.tokens!=old[0]-COST||p.missionMechsAlive()!=count)throw Error("Revive update failed");
            dm.saveGuestData("local campaign revive");
            if(dm.guestSharedObject.flush()!="flushed"||dm.guestSharedObject.data.profile.tokens!=p.tokens||dm.guestSharedObject.data.profile.mission_hp!=p.missionCurrentMechStats.hp)throw Error("Revive storage unavailable");
            // The team stage writes its full snapshot before native flush.
            // Verify every paid-restored slot, not only the active legacy HP.
            if(count>1){
                var team:Object=dm.guestSharedObject.data.mechCampaignTeam;
                if(!team||team.version!=1||team.id!=p.missionID||team.story!=p.currentStoryID||team.mode!=p.currentMissionMode||team.active!=p.missionCurrentMechID||!(team.rows is Array)||team.rows.length!=count)throw Error("Team revive storage unavailable");
                for(var slot:int=0;slot<count;slot++)for each(var field:String in FIELDS)
                    if(team.rows[slot][field]!=p.mission_mechStats[slot][field])throw Error("Team revive save mismatch");
            }
            committed=true;clear();
        }catch(e:Error){
            if(before){p.tokens=old[0];p.tokens_bonus=old[1];p.tokens_supporter=old[2];restore(p,before);
                try{dm.saveGuestData("local campaign revive rollback");dm.guestSharedObject.flush();}catch(err:Error){trace("Revive rollback "+err.message);}}
            notice(e.message);
        }finally{busy=false;}
        // Native successful animation repeats exact same restoration; no
        // second charge, no server request, no guessed stats or progression.
        if(committed)try{map.reviveSuccessful();}catch(ui:Error){notice("Revive saved. Reopen campaign to continue.");}
    }
}
}
