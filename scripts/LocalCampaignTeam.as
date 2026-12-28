package {
import flash.utils.getDefinitionByName;

// Offline campaign teams use native map generation, rewards, battle
// switching and result settlement. This adapter supplies the native stats
// for all slots, and commits fuel and map creation as one guest save.
public class LocalCampaignTeam {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const STATS:Array=["hp","hpMax","energy","energyRegeneration","heat","heatCooling","bullets","rockets","energyOrigin","energyRegenerationOrigin","heatOrigin","heatCoolingOrigin","bulletsOrigin","rocketsOrigin"];
    private static const FIELDS:Array=["missionID","mission_layout","mission_mechStats","mission_startingPosition","mission_playerPosition","mission_themeID","mission_flag","mission_rows","mission_columns","mission_progress","mission_upgrades","mission_loot","mission_gold","mission_xp","mission_difficulty","mission_colorID","mission_startPositions","mission_computerItems","mission_mode","mission_damagedEnemies","missionCurrentMechID"];
    private static var entering:Boolean;
    public static var status:String="campaign team idle";
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function guest(dm:Object):Boolean{return dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.guestSharedObject!=null && dm.myProfile!=null;}
    private static function count(story:int):int{return story==1?2:story==3?3:0;}
    // Generic local map templates are valid gameplay tokens, but the native
    // renderer appends _x2/_x3 and exports only numbered team artwork. Keep
    // the saved tokens unchanged; resolve the eight missing names to original
    // numbered symbols, only for the corresponding local campaign team.
    public static function mapAssetName(library:String,name:String):String {
        if(library!="general")return name;
        switch(name){
            case "mo_tank_x2":case "mo_jeep_x2":case "mo_mech_x2":case "mo_boss_x2":
            case "mo_tank_x3":case "mo_jeep_x3":case "mo_mech_x3":case "mo_boss_x3":break;
            default:return name;
        }
        var dm:Object=data();
        if(!guest(dm)||dm.myProfile.missionID<=0||
           count(dm.myProfile.currentStoryID)!=int(name.charAt(name.length-1))||
           (dm.raidData&&dm.raidData.isRaidInProgress()))return name;
        if(dm.externalLibrarySharedObjectExists&&dm.externalLibrarySharedObject.data[name+".swf"]!=null)return name;
        return name.substr(0,name.length-3)+"_1"+name.substr(name.length-3);
    }
    // Visually identified chapter-map label table, not a server roster.
    private static const OBSERVED_ELEMENTS:Object=__CAMPAIGN_ELEMENT_TABLE__;
    public static function observedElement(story:int,loc:Object):int {
        if(!loc||loc.bossID||loc.subType!=1)return 0;
        var key:String=story+":"+loc.chapterID+":"+(loc.mainPath?"main":"side")+":"+loc.displayNumber;
        return OBSERVED_ELEMENTS.hasOwnProperty(key)?int(OBSERVED_ELEMENTS[key]):0;
    }
    // Visual source map rows keyed by the original world-map identifiers,
    // not by random template or the order in which the user plays.
    private static const OBSERVED_LAYOUTS:Object=__CAMPAIGN_LAYOUT_TABLE__;
    private static function observedLayout(story:int,loc:Object,mode:int=-1):Object {
        if(!loc||loc.type!=1||loc.subType==3)return null;
        var key:String=story+":"+loc.chapterID+":"+(loc.mainPath?"main":"side")+":"+loc.displayNumber;
        var layout:Object=OBSERVED_LAYOUTS.hasOwnProperty(key)?OBSERVED_LAYOUTS[key]:null;
        if(!layout||(!layout.hasOwnProperty("mode")?false:int(layout.mode)!=mode))return null;
        // Only use a recovered boss layout when its native boss identity and one
        // explicit boss tile agree. Regular captured grids cannot become boss maps.
        if(Boolean(loc.bossID)!=/(^|\|)(BS|B[123])_\d+($|\|)/.test(layout.layout))return null;
        return layout;
    }
    // Count-only evidence does not recover coordinates. These fallback
    // grids adapt native templates to match reported enemy count/element and
    // remain explicitly separate from the observed original map table.
    private static function rosterConstrainedFallback(story:int,loc:Object,mode:int):Object {
        if(story!=0||!loc||loc.bossID||!loc.mainPath)return null;
        // Two independent reports (2021 and 2023) identify 1v1 Silent
        // Waters main 4 Normal as six tanks, 3 fuel. Select the unchanged
        // native six-tank template; exact original coordinates/element unknown.
        if(loc.chapterID==3&&loc.displayNumber==4&&mode==0)return {rows:5,columns:4,startLocation:18,layout:"TK_2_3_6_7_10_11|SI1_9_12|L1_1_4|XX_17_20|SI2_5_8|CA1_13_16"};
        if(loc.chapterID!=7)return null;
        if(loc.displayNumber==7&&mode==0)return {rows:6,columns:7,startLocation:39,layout:"CB1_29_30|SB1_1_7|SI2_16_17_19_20|L1_2|M3_5_12_13|SI1_23_24_26_27|L3_6|J3_9_10|XX_36_37_38_40_41_42|T3_3_32"};
        if(loc.displayNumber==6&&mode==2)return {rows:4,columns:4,startLocation:14,layout:"M2_3_6_7|L3_2|CA2_10|CA3_11"};
        return null;
    }
    public static function chooseLayout(story:int,loc:Object,layouts:Array,mode:int=-1):Object {
        var layout:Object=observedLayout(story,loc,mode);
        if(layout)return layout;
        // All nine independently compared 2v2/3v3 maps of the same
        // location match every visual tile, including element and boss marker.
        // Borrow only geometry from the corresponding team mission when its
        // own observed map is missing, respecting the source difficulty.
        // This is an inferred fallback, NOT original evidence for this story.
        // Native team size, boss profile, economy and roster remain story-specific.
        if(story==1||story==3){
            layout=observedLayout(story==1?3:1,loc,mode);
            if(layout)return layout;
            // Both full original team guides explicitly state the map and
            // enemy setups stay the same over Normal/Hard/Insane. Their
            // boards for these five bosses corroborate the Insane grids.
            // Retain original mode labels; use cross-mode only as fallback.
            if(loc&&loc.bossID&&loc.mainPath&&mode>=0&&mode<=2&&
                ((loc.chapterID==1&&loc.displayNumber==6)||
                 (loc.chapterID==2&&loc.displayNumber==7)||
                 (loc.chapterID==5&&loc.displayNumber==8)||
                 (loc.chapterID==6&&loc.displayNumber==11)||
                 (loc.chapterID==7&&loc.displayNumber==8))){
                layout=observedLayout(story,loc,2);
                if(!layout)layout=observedLayout(story==1?3:1,loc,2);
                if(layout)return layout;
            }
        }
        layout=rosterConstrainedFallback(story,loc,mode);if(layout)return layout;
        // The original server geometry is still missing for other slots.
        // Fixed native fallback per mission: no random reshuffle on replay,
        // and each difficulty retains the same map. The independently
        // compared team maps share geometry, so use the established 2v2
        // template index for an unobserved 3v3 equivalent. Team size and
        // captured enemy/economy data remain story-specific. Approximation.
        if(!loc||!layouts||!layouts.length)return null;
        var layoutStory:int=story==3?1:story;
        return layouts[(uint(loc.campaignID)+31*layoutStory+7*uint(loc.chapterID))%layouts.length];
    }
    public static function prepareSoloMap(dm:Object):void {
        try {
            var p:Object=dm.myProfile;
            if(!guest(dm)||tutorial()||p.currentStoryID!=0||dm.raidData.isRaidInProgress()||
               p.missionID!=p.currentMissionSlot+1||!p.mission_layout||p.mission_progress.length||p.mission_playerPosition!=p.mission_startingPosition)return;
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(0,p.currentMissionSlot);
            if(!loc||loc.type!=1||loc.subType==3)return;
            // The real tutorial is never altered. For post-tutorial replays
            // of the first three Normal maps use the visual-confirmed native
            // geometry and typed physical enemy art (first map also captured).
            var layout:Object;
            if(p.currentMissionSlot<=2){if(p.currentMissionMode!=0)return;layout=observedLayout(0,loc);}
            else layout=chooseLayout(0,loc,dm.singlePlayerM.missionLayouts_regular[loc.difficulty],p.currentMissionMode);
            if(!layout)return;
            p.mission_rows=layout.rows;p.mission_columns=layout.columns;p.mission_layout=layout.layout;
            p.mission_startingPosition=layout.startLocation;p.mission_playerPosition=layout.startLocation;
        }catch(e:Error){trace("Local stable mission layout",e.message);}
    }
    public static function tileElement(dm:Object):int {
        try {
            var pos:int=dm.singlePlayerM.getCurrentMissionPosition();
            if(pos<1)return 0;
            for each(var group:String in String(dm.myProfile.mission_layout).split("|")){
                var p:Array=group.split("_"), code:String=String(p.shift());
                if(!/^[MTJ][123]$/.test(code))continue;
                if(p.indexOf(String(pos))>=0)return int(code.charAt(1));
            }
        }catch(e:Error){}
        return 0;
    }
    private static function statsClass():Class{return getDefinitionByName("net.battleMechsMulti.screens.missionBaseMap.BMMissionMechStats") as Class;}
    private static function whole(v:*):Boolean {return v!=null && isFinite(Number(v)) && Number(v)>=0 && Number(v)==Math.floor(Number(v));}
    private static function notice(msg:String):void {status=msg;try{screens().screenConfirmation.displayCustomMessage(msg);}catch(e:Error){trace(msg,e.message);}}
    private static function tutorial():Boolean{return Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();}
    private static function stats(dm:Object,n:int):Array {
        var player:Object=dm.myPlayerData,C:Class=statsClass(),out:Array=[];
        if(!player||n<2||n>3||!dm.areMechsReadyForBattle(n))throw Error("Equip a torso, legs and weapon on each of the first "+n+" mechs.");
        var ids:Array=n==2?[1,2]:[1,2,3];
        if(dm.mechIsOverWeight(ids)>0)throw Error("A campaign mech exceeds the allowed weight.");
        for(var slot:int=1;slot<=n;slot++){
            if(dm.doesMechHaveInvalidHPDueToOverload(slot))throw Error("Invalid HP on mech "+slot);
            var row:Object=new C(),weight:Number=0,seen:Object={};
            for each(var pi:Object in player.items){
                if(pi.equipped!=slot)continue;
                var r:Object=dm.itemsDB[pi.itemID],key:String=pi.equipmentType+":"+pi.equipmentID;
                if(!r||r.type!=pi.equipmentType||seen[key]||!whole(pi.weight))throw Error("Invalid equipment on mech "+slot);
                seen[key]=true;weight+=pi.weight;
                if(r.type!="torso"&&r.type!="leg"&&r.type!="module")continue;
                row.hp+=r.HPBase;row.energy+=r.energyBase;row.energyRegeneration+=r.energyAddon;
                row.heat+=r.heatBase;row.heatCooling+=r.heatAddon;row.bullets+=r.bullets;row.rockets+=r.rockets;
            }
            if(weight>dm.weightMax+dm.weightOverload)throw Error("Mech "+slot+" exceeds the weight limit.");
            row.hp-=dm.getOverloadHPPenaltyForWeight(weight);row.hpMax=row.hp;
            LocalPremiumShop.boostFreshStats(row);
            if(row.hp<=0)throw Error("Mech "+slot+" has no HP.");
            for each(var k:String in STATS)if(!whole(row[k]))throw Error("Invalid campaign stats "+slot+" "+k);
            out.push(row);
        }
        return out;
    }
    private static function packed(p:Object):Array {
        var rows:Array=[];
        for each(var row:Object in p.mission_mechStats){
            var copy:Object={missionOriginValuesCreated:row.missionOriginValuesCreated};
            for each(var k:String in STATS){if(!whole(row[k]))throw Error("Invalid saved campaign stats "+k);copy[k]=row[k];}
            if(copy.hp>copy.hpMax)throw Error("Invalid saved campaign HP");
            rows.push(copy);
        }
        return rows;
    }
    public static function valid(p:Object):Boolean {
        var n:int=count(p.currentStoryID);
        if(n==0)return true;
        try {
            var rows:Array=packed(p);
            if(rows.length!=n||p.missionCurrentMechID<1||p.missionCurrentMechID>n)return false;
            return true;
        }catch(e:Error){return false;}
        return false;
    }
    private static function snapshotEnemies(p:Object):Object {
        var enemies:Object={};
        for(var pos:String in p.mission_computerItems){
            var rows:Array=[];
            for each(var item:Object in p.mission_computerItems[pos]){
                rows.push({itemID:item.itemID,equipped:item.equipped,equipmentType:item.equipmentType,equipmentID:item.equipmentID,colorID:item.colorID,power:item.power});
            }
            enemies[pos]=rows;
        }
        return enemies;
    }
    public static function save(dm:Object):void {
        if(!guest(dm))return;
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,n:int=count(p.currentStoryID);
        if(!n||p.missionID<=0||!p.mission_layout){delete root.mechCampaignTeam;return;}
        if(!valid(p)){trace("Refusing to overwrite invalid campaign team");return;}
        root.mechCampaignTeam={version:1,id:p.missionID,story:p.currentStoryID,mode:p.currentMissionMode,active:p.missionCurrentMechID,
            rows:packed(p),enemies:snapshotEnemies(p),damaged:p.mission_damagedEnemies.concat()};
    }
    public static function restore(dm:Object):void {
        if(!guest(dm))return;
        var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,s:Object=root.mechCampaignTeam,n:int=count(p.currentStoryID);
        if(!n||!p.missionID||!p.mission_layout||!s||s.version!=1||s.id!=p.missionID||s.story!=p.currentStoryID||s.mode!=p.currentMissionMode||!s.rows||s.rows.length!=n)return;
        try {
            var C:Class=statsClass(),rows:Array=[];
            for each(var copy:Object in s.rows){
                var row:Object=new C();
                for each(var key:String in STATS){if(!whole(copy[key]))throw Error("Invalid saved campaign stat");row[key]=copy[key];}
                if(row.hp>row.hpMax)throw Error("Invalid saved HP");
                row.missionOriginValuesCreated=copy.missionOriginValuesCreated===true;
                rows.push(row);
            }
            if(!whole(s.active)||s.active<1||s.active>n)throw Error("Invalid saved campaign selection");
            p.mission_mechStats=rows;p.missionCurrentMechID=s.active;
            p.mission_computerItems=s.enemies||{};p.mission_damagedEnemies=s.damaged is Array?s.damaged.concat():[];
        }catch(e:Error){trace("Campaign team restore",e.message);}
    }
    // The guest runtime deliberately uses tutorial-PVE gameType to keep local
    // IDs and saves. Recognize actual post-tutorial team campaign only for
    // the native spawned-mech selection bookkeeping (not the global resolver).
    public static function isMissionBattle(dm:Object):Boolean {
        if(!guest(dm)||tutorial()||dm.battleType!="mission"||dm.myProfile.missionID<=0||dm.raidData.isRaidInProgress())return false;
        var n:int=count(dm.myProfile.currentStoryID);
        return n>1&&n==dm.battleMechsPerPlayer;
    }
    private static function localEncounter(dm:Object,id:Number):Boolean {
        return guest(dm)&&!tutorial()&&count(dm.myProfile.currentStoryID)==dm.battleMechsPerPlayer&&
            dm.battleType=="mission"&&id==dm.LOCAL_OPPONENT_ID&&!dm.raidData.isRaidInProgress()&&dm.computerMechStructures==null;
    }
    // The local native tank/jeep/boss template paths only populate slot 1.
    // No original server companion loadouts were captured. Reuse that exact
    // validated native template, with independent native player-item IDs.
    public static function copyExtra(dm:Object,id:Number,slot:int,sourceSlot:int=1):Boolean {
        if(!localEncounter(dm,id)||slot<2||slot>dm.battleMechsPerPlayer||sourceSlot<1||sourceSlot>=slot)return false;
        var invKey:String="playerData"+id+"Inventory",counterKey:String="player"+id+"playerItemIDCounter";
        var inv:Object=dm[invKey],staged:Object={},parts:Array=[],seen:Object={},weapon:Boolean=false;
        if(!inv)return false;
        for(var key:String in inv){
            var pi:Object=inv[key];
            if(pi.equipped==slot)return false;
            staged[key]=pi;
            if(pi.equipped!=sourceSlot)continue;
            var item:Object=dm.itemsDB[pi.itemID],kind:String=pi.type+":"+pi.equipmentID;
            if(!item||item.type!=pi.type||seen[kind])return false;
            seen[kind]=true;parts.push(pi);
            if(pi.type=="sideWeapon"||pi.type=="topWeapon")weapon=true;
        }
        var body:Boolean=false,legs:Boolean=false;
        for each(pi in parts){if(pi.type=="torso")body=true;if(pi.type=="leg")legs=true;}
        if(!body||!legs||!weapon)return false;
        var previous:Number=dm[counterKey];
        try {
            for each(pi in parts)dm.addInventoryItem(id,staged,pi.itemID,slot,pi.type,pi.equipmentID,pi.colorID,pi.power);
            dm[invKey]=staged;return true;
        }catch(e:Error){dm[counterKey]=previous;trace("Campaign companion",e.message);return false;}
        return false;
    }
    // JIYOON's 2024 3v3 campaign guide visually documents the third opponent
    // repeating either of the first two, with six named physical exceptions.
    // The complete original compositions and selection probabilities are still
    // unknown. This local approximation chooses either validated existing slot.
    // It does not replace captured boss records or change 1v1/2v2/tank/jeep.
    public static function independentThird(chapter:int,main:Boolean,number:int):Boolean {
        return (chapter==3&&(main?(number==5||number==7):number==1))||
               (chapter==4&&(main?number==6:number==3))||
               (chapter==5&&!main&&number==2);
    }
    public static function beforeOpponent(dm:Object,id:Number,slot:int):Boolean {
        if(!localEncounter(dm,id))return false;
        if(dm.battleSubType!="mech")return copyExtra(dm,id,slot);
        if(dm.myProfile.currentStoryID!=3||slot!=3)return false;
        var loc:Object=dm.singlePlayerM.getSpecificMissionDB(3,dm.myProfile.currentMissionSlot);
        if(!loc||loc.bossID||loc.chapterID<1||loc.chapterID>7||loc.displayNumber<1||
           independentThird(loc.chapterID,loc.mainPath,loc.displayNumber))return false;
        var sourceSlot:int=Math.random()<0.5?1:2;
        return copyExtra(dm,id,slot,sourceSlot)||copyExtra(dm,id,slot,3-sourceSlot);
    }
    public static function completeOpponent(dm:Object):void {
        var id:Number=dm.LOCAL_OPPONENT_ID;
        if(!localEncounter(dm,id)||dm.battleSubType!="boss")return;
        for(var slot:int=2;slot<=dm.battleMechsPerPlayer;slot++)copyExtra(dm,id,slot);
    }
    public static function enter(screen:Object):void {
        if(entering)return;
        var dm:Object=data(),p:Object=dm.myProfile,sm:Object=screens(),story:int=screen.storyID,n:int=count(story);
        if(!guest(dm)||!n||tutorial())return;
        entering=true;
        var old:Object={},progress:Array,oldProgress:*,oldLength:int=0,root:Object=dm.guestSharedObject.data,oldResume:Object=root.mechCampaignResume,oldTeam:Object=root.mechCampaignTeam;
        var oldTitan:Object=LocalTitanTicketBridge.backup(dm);
        var slot:int=p.currentMissionSlot,mode:int=p.currentMissionMode,oldStory:int=p.currentStoryID,oldFuel:int=p.battleCredits,oldStamp:Number=dm.lastBattleCreditAddon,mutated:Boolean=false;
        try {
            if(p.hasClanBossReward)throw Error("Collect the clan boss reward first.");
            if(LocalCampaignResume.pending(dm)!=null || (p.missionID>0&&p.mission_layout))throw Error("Resume or finish the saved mission first.");
            if(dm.singlePlayerM.isStoryLocked(story)||mode<0||mode>2||slot<0)throw Error("Campaign mission unavailable.");
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot);
            if(!loc||int(loc.type)!=1||int(loc.subType)==3)throw Error("Invalid campaign mission.");
            // The multi-campaign maps are regular mission slots. Do not invent
            // dungeon progression or charge fuel for another mission type.
            progress=p.getMapProgress(story,mode);
            if(!progress)throw Error("Campaign progress unavailable.");
            oldProgress=progress[slot];oldLength=progress.length;
            var rows:Array=stats(dm,n),cost:int=dm.singlePlayerM.shouldUserBeExposedToBattleCredits()?screen.getBattleCreditsCost(slot,mode):0;
            if(cost<0||oldFuel<cost)throw Error("Not enough fuel.");
            for each(var k:String in FIELDS)old[k]=p[k];
            mutated=true;p.currentStoryID=story;p.missionCurrentMechID=1;
            // Same native regular-map generator and typed mission data as
            // createMissionLocally, but never use the 1v1 tutorial maps for
            // early slots of a different story or aggregate all inventory HP.
            var layouts:Array=dm.singlePlayerM.missionLayouts_regular[loc.difficulty];
            if(!layouts||!layouts.length)throw Error("Native campaign layout unavailable.");
            var layout:Object=chooseLayout(story,loc,layouts,mode);if(!layout)throw Error("Native campaign layout unavailable.");
            var M:Class=getDefinitionByName("net.battleMechsMulti.screens.missionBaseMap.BMMissionServerToClientStats") as Class;
            var mission:Object=new M();
            mission.rows=layout.rows;mission.columns=layout.columns;mission.difficulty=loc.difficulty;
            mission.layout=layout.layout;mission.playerPosition=layout.startLocation;mission.startingPosition=layout.startLocation;
            mission.missionID=slot+1;mission.themeID=loc.themeID;mission.mode=mode;mission.mechsStats=rows;
            p.updateMissionData(mission);p.missionCurrentMechID=1;p.mission_damagedEnemies=[];
            p.updateCurrentMissionProgress(story,oldProgress=="v"?"r":"c");
            if(cost>0){
                if(oldFuel>=dm.battleCreditsManager.battleCreditsMax)dm.lastBattleCreditAddon=Math.floor(new Date().time/1000);
                dm.battleCreditsManager.setBattleCredits(oldFuel-cost);
            }
            // Apply the original boss route only to this newly created map,
            // before persisting it. Resumed missions retain their saved layout.
            LocalBossMap.prepare(dm);
            LocalCampaignResume.record(dm);
            LocalTitanTicketBridge.beginCreated(dm);
            dm.saveGuestData("local campaign team create");
            if(dm.guestSharedObject.flush()!="flushed"||root.profile.battleCredits!=oldFuel-cost||
               !root.mechCampaignTeam||root.mechCampaignTeam.rows.length!=n||root.mechCampaignTeam.id!=p.missionID)
                throw Error("Campaign storage unavailable.");
        }catch(e:Error){
            if(mutated)try {
                for each(k in FIELDS)p[k]=old[k];
                p.currentStoryID=oldStory;p.setCurrentMissionSlot(slot);p.setCurrentMissionMode(mode);
                progress.length=oldLength;if(slot<oldLength)progress[slot]=oldProgress;
                dm.lastBattleCreditAddon=oldStamp;dm.battleCreditsManager.setBattleCredits(oldFuel);
                root.mechCampaignResume=oldResume;root.mechCampaignTeam=oldTeam;
                LocalTitanTicketBridge.restore(dm,oldTitan);
                dm.saveGuestData("local campaign team rollback");dm.guestSharedObject.flush();
            }catch(rollback:Error){trace("Campaign team rollback",rollback.message);}
            entering=false;notice(e.message);return;
        }
        entering=false;status="campaign team "+n+" saved";
        // After durable commit, use the native transition exactly once.
        try{screen.newMissionCreated();}catch(ui:Error){notice("Mission saved. Reopen Campaign to resume.");}
    }
}
}
