package {
import flash.utils.getDefinitionByName;

// Native raid artwork; one independently validated captured opponent only.
// Never starts the official Raid protocol or changes raid rewards/scores.
public class LocalRaidPanel {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var prepared:Object;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function notice(msg:String):void {screens().screenConfirmation.displayCustomMessage(msg);}
    // Display full captured enemy teams strictly as reference. Only the
    // old separately validated 1v1 ghost is playable; the native RAID map
    // transaction and server score/payout are not activated by this preview.
    private static function previewMech(dm:Object,C:Class,parts:Array):Object {
        var mech:Object=new C("itemID"), seen:Object={};
        for each(var slot:String in C.ALL_ITEMS) {
            mech[slot]=0;
            if(mech.hasOwnProperty(slot+"_colorID"))mech[slot+"_colorID"]=0;
        }
        for each(var part:Object in parts) {
            if(C.ALL_ITEMS.indexOf(part.slot)<0||seen[part.slot]||!dm.itemsDB[part.item])throw Error("Missing captured RAID part");
            seen[part.slot]=true;
            mech[part.slot]=part.item;
            if(mech.hasOwnProperty(part.slot+"_colorID"))mech[part.slot+"_colorID"]=part.color;
        }
        if(!mech.leg||!mech.torso)throw Error("Incomplete captured RAID structure");
        return mech;
    }
    public static function prepare():void {
        var dm:Object=data(), row:Object=OfflineRaid.snapshot(), rd:Object=dm.raidData;
        prepared=null;
        rd.day=row.raidDay;
        rd.currentLevel=row.currentLevel;
        rd.attemptedLevel=-1;
        rd.currentLevelHighestScore=0;
        rd.missionStatus="x"; // native MAP_PROGRESS_INCOMPLETE
        rd.themeID=row.mapLayout.themeID;
        rd.layout=row.mapLayout.layout.layout;
        rd.mechsPerPlayer=1; // fallback single practice opponent
        rd.lastRaidReward=null;
        rd.previewEnemiesCount=[];
        rd.previewMechStructures=[];
        try {
            var valid:Object=LocalArenaGhost.validate(dm,JSON.stringify(row.practice));
            var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
            var mech:Object=previewMech(dm,C,valid.parts);
            rd.previewEnemiesCount=[1];
            rd.previewMechStructures=[mech];
            prepared=valid;
            // Do not partially mutate native arrays: build and validate
            // every typed structure, then replace both arrays atomically.
            var counts:Array=[], structs:Array=[];
            for each(var roster:Object in row.rosters) {
                if(roster.mapCount==0)continue;
                if(roster.members.length!=row.mechsPerPlayer)throw Error("Captured RAID team size mismatch");
                counts.push(roster.mapCount);
                for each(var member:Array in roster.members)structs.push(previewMech(dm,C,member));
            }
            if(counts.length!=3||structs.length!=counts.length*row.mechsPerPlayer)throw Error("Captured preview count mismatch");
            rd.previewEnemiesCount=counts;
            rd.previewMechStructures=structs;
            rd.mechsPerPlayer=row.mechsPerPlayer;
        }catch(e:Error){trace("Offline raid preview fallback: "+e.message);}
    }
    public static function decorate(screen:Object):void {
        screen.btnMechBuilds.visible=false;
        screen.btnBattle_short.visible=false;
        screen.btnBattle2v2And3v3.visible=false;
        screen.btnBattle2v2And3v3_short.visible=false;
        screen.btnBattle.visible=true;
        screen.btnBattle.text=prepared?"1v1 Practice":"Unavailable";
        screen.txtPlayerCurrentDay.text="OFFLINE PRACTICE";
        screen.txtScore.text="Capture #467 • Tier 4";
        screen.txtTimeLeftTitle.text=data().raidData.mechsPerPlayer==2?"2v2 enemy reference":"Captured opponent";
        screen.mcTimer.visible=false;
        screen.txtRewards.text="No raid score or rewards";
        for(var i:int=1;i<=4;i++)screen["mcReward"+i].visible=false;
        // The native tier strip must never present fictitious completed days.
        for(i=1;i<=6;i++){
            var day:Object=screen["mcDay"+i];
            day.initialize(i,i==4?"current":"notCurrent",i==4?"current":"locked");
        }
    }
    public static function practice(screen:Object):void {
        if(LocalArenaMatch.active)return;
        if(!prepared){notice("Captured practice opponent unavailable.");return;}
        try {LocalArenaMatch.beginRaidPractice(screen,LocalArenaGhost.validate(data(),JSON.stringify(prepared)));}
        catch(e:Error){notice(e.message);}
    }
    public static function leaderboard():void {notice("Offline practice has no online leaderboard.");}
    public static function rules():void {
        // Original rule text remains intact; only its first-line title marks
        // this display as reference rather than a live raid promise.
        var dm:Object=data(),sm:Object=screens();
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || !sm.isScreenOpened("screenRaidRules"))return;
        try {
            var field:Object=sm.screenRaidRules.txtRules;
            var end:int=String(field.text).search(/[\r\n]/);
            var label:String="OFFLINE RULES REFERENCE";
            if(end<=0 || String(field.text).substr(0,end)==label)return;
            var fmt:Object=field.getTextFormat(0,1);
            field.replaceText(0,end,label);
            field.setTextFormat(fmt,0,label.length);
        } catch(e:Error) {trace("Offline raid rules label: "+e.message);}
    }
    public static function close():void {
        if(LocalArenaMatch.active)return;
        screens().screenTransitionsManager.mainMenu(true);
    }
}
}
