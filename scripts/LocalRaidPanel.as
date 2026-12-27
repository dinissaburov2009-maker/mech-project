package {
import flash.utils.getDefinitionByName;
import flash.events.Event;
import flash.events.MouseEvent;
import flash.display.DisplayObject;
import flash.display.Stage;

// Native raid artwork; one independently validated captured opponent only.
// Never starts the official Raid protocol or changes raid rewards/scores.
public class LocalRaidPanel {
    private static const MAP_PILOT:Boolean=false;
    private static const MAP_PILOT_TIER4:Boolean=false;
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var prepared:Object;
    private static var inputScreen:Object;
    private static var inputStage:Stage;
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
        var dm:Object=data();
        LocalRaidMapSession.releaseAfterNativeClear(dm);
        if(MAP_PILOT){preparePilot(dm);return;}
        var row:Object=OfflineRaid.snapshot(), rd:Object=dm.raidData;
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
    private static function preparePilot(dm:Object):void {
        var row:Object=MAP_PILOT_TIER4?OfflineRaid.snapshot():OfflineRaid468.snapshot(),rd:Object=dm.raidData;
        prepared=null;rd.day=row.raidDay;rd.currentLevel=row.currentLevel;rd.attemptedLevel=-1;
        rd.currentLevelHighestScore=0;rd.missionStatus="x";rd.themeID=row.mapLayout.themeID;
        rd.layout=row.mapLayout.layout.layout;rd.mechsPerPlayer=row.mechsPerPlayer;rd.lastRaidReward=null;
        rd.previewEnemiesCount=[];rd.previewMechStructures=[];
        try {
            var pn:Object=LocalRaidMapPlan.build(row),C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
            var counts:Array=[],structs:Array=[];
            for each(var roster:Object in row.rosters){
                if(!roster.mapCount)continue;
                counts.push(roster.mapCount);
                for each(var member:Array in roster.members)structs.push(previewMech(dm,C,member));
            }
            if(counts.length!=3||structs.length!=counts.length*pn.team||pn.raidID!=(MAP_PILOT_TIER4?467:468))throw Error("Incomplete captured map preview");
            rd.previewEnemiesCount=counts;rd.previewMechStructures=structs;prepared=row;
        }catch(e:Error){trace("Offline map practice unavailable: "+e.message);}
    }
    public static function decorate(screen:Object):void {
        screen.btnMechBuilds.visible=false;
        screen.btnBattle_short.visible=false;
        screen.btnBattle2v2And3v3.visible=false;
        screen.btnBattle2v2And3v3_short.visible=false;
        screen.btnBattle.visible=true;
        screen.btnBattle.text=prepared?(MAP_PILOT?"Map Practice":"1v1 Practice"):"Unavailable";
        if(prepared)screen.btnBattle.enableMe();else screen.btnBattle.disableMe();
        attachPracticeInput(screen);
        screen.txtPlayerCurrentDay.text="OFFLINE PRACTICE";
        screen.txtScore.text=MAP_PILOT&&!MAP_PILOT_TIER4?"Capture #468 • Tier 1":"Capture #467 • Tier 4";
        screen.txtTimeLeftTitle.text=MAP_PILOT?(MAP_PILOT_TIER4?"2v2 • 5 enemies":"1v1 • 3 enemies"):data().raidData.mechsPerPlayer==2?"2v2 enemy reference":"Captured opponent";
        screen.mcTimer.visible=false;
        screen.txtRewards.text="No raid score or rewards";
        for(var i:int=1;i<=4;i++)screen["mcReward"+i].visible=false;
        // The native tier strip must never present fictitious completed days.
        for(i=1;i<=6;i++){
            var day:Object=screen["mcDay"+i];
            day.initialize(i,i==(MAP_PILOT&&!MAP_PILOT_TIER4?1:4)?"current":"notCurrent",i==(MAP_PILOT&&!MAP_PILOT_TIER4?1:4)?"current":"locked");
        }
    }
    // Offline native panel can render while BMIntractable's original
    // director gate swallows the touch. Capture only the visible Practice
    // button's rectangle, only on the active Raid battle panel, never modal.
    // A real native callback and this fallback cannot start two matches.
    private static function attachPracticeInput(screen:Object):void {
        detachPracticeInput();
        if(!screen||!prepared)return;
        // BMScreensManager.addScreen calls initialize BEFORE adding the
        // BMScreenRaidBattle to its layer; stage is null at that point.
        inputScreen=screen;
        inputScreen.addEventListener(Event.ADDED_TO_STAGE,added);
        inputScreen.addEventListener(Event.REMOVED_FROM_STAGE,removed);
        if(screen.stage)bindPracticeStage();
    }
    private static function added(e:Event):void {
        if(e.target===inputScreen)bindPracticeStage();
    }
    private static function bindPracticeStage():void {
        if(!inputScreen||!inputScreen.stage||inputStage)return;
        inputStage=inputScreen.stage;
        inputStage.addEventListener(MouseEvent.CLICK,onPracticeInput,true,10000);
    }
    private static function removed(e:Event):void {if(e.target===inputScreen)detachPracticeInput();}
    private static function detachPracticeInput():void {
        if(inputStage)inputStage.removeEventListener(MouseEvent.CLICK,onPracticeInput,true);
        if(inputScreen){
            inputScreen.removeEventListener(Event.ADDED_TO_STAGE,added);
            inputScreen.removeEventListener(Event.REMOVED_FROM_STAGE,removed);
        }
        inputStage=null;inputScreen=null;
    }
    private static function onPracticeInput(e:MouseEvent):void {
        try {
            var sm:Object=screens(),dm:Object=data(),screen:Object=inputScreen;
            if(!prepared||!screen||!screen.parent||!inputStage||LocalArenaMatch.active||
               dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||dm.raidData.isRaidInProgress()||
               Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()||
               sm.screenRaidBattle!==screen||!sm.isScreenOpened("screenRaidBattle")||
               sm.isScreenOpened("screenConfirmation")||sm.screenBlack.isActive())return;
            var button:Object=screen.btnBattle;
            if(!button||!button.visible||!button.isEnabled()||
                !(button as DisplayObject).getBounds(inputStage).contains(e.stageX,e.stageY))return;
            e.stopImmediatePropagation();
            practice(screen);
        }catch(failure:Error){trace("Offline RAID practice input: "+failure.message);}
    }
    // Existing Arena lobby recovery cancels a stale local reservation on
    // restart. Raid practice enters through another screen, so it needs the
    // same local, unrewarded cancellation gate. Never clear a live match,
    // a campaign or any other save; do not touch history/rank/coins/sequence.
    private static function recoverPracticeReservation(dm:Object):void {
        var root:Object=dm.guestSharedObject.data,s:Object=root.mechLocalArena;
        if(!s||!s.pending)return;
        var oldPending:*=s.pending,id:Number=Number(oldPending),seq:Number=Number(s.sequence);
        // Early synthetic/legacy guest serialization can store an empty
        // array instead of numeric zero. It has no reservation identity.
        var emptyLegacy:Boolean=oldPending is Array&&oldPending.length==0;
        if(s.version!=1||(!emptyLegacy&&(!isFinite(id)||id!=Math.floor(id)||id<1||id>2147483647||id!=seq))||
           LocalArenaMatch.active||screens().isBattleOpened()||dm.raidData.isRaidInProgress()||
           dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.myProfile||dm.myProfile.missionID||
           dm.myProfile.mission_layout||(root.profile&&(root.profile.missionID||root.profile.mission_layout)))
            throw Error("Another local battle or mission must finish first");
        try {
            if(emptyLegacy)s.pending=0;
            else if(!LocalArena.settle(s,uint(id),"cancel"))throw Error("Invalid stale reservation");
            if(dm.guestSharedObject.flush()!="flushed")
                throw Error("Incomplete local battle recovery could not be saved");
        }catch(e:Error){
            s.pending=oldPending;try{dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
    }
    public static function practice(screen:Object):void {
        if(LocalArenaMatch.active)return;
        if(!prepared){notice("Captured practice opponent unavailable.");return;}
        if(MAP_PILOT){LocalRaidMapPilot.open(screen,prepared);return;}
        try {
            var dm:Object=data();
            if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject)throw Error("Local guest required");
            recoverPracticeReservation(dm);
            LocalArenaMatch.beginRaidPractice(screen,LocalArenaGhost.validate(dm,JSON.stringify(prepared)));
        }catch(e:Error){notice(e.message);}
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
        detachPracticeInput();
        screens().screenTransitionsManager.mainMenu(true);
    }
}
}
