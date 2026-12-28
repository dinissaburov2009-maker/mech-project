"""Админка в APK: кнопка ADMIN поверх игры. Меняет настоящие данные и сохраняет их.

Компилирует класс MechAdmin (mxmlc), вшивает его в SWF и вызывает MechAdmin.start()
из BMRemoteManager.initialize(). Только для APK (scripts/apk_build.sh),
запускать после всех патчей и после возврата cacheAsBitmapMatrix.
"""
import json
import os
import struct
import subprocess
import sys
import tarfile
import zlib
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game

# функции компиляции и чтения SWF из build_patched.py без запуска сборки
tool = {}
exec(Path('tools/build_patched.py').read_text(encoding='utf-8')
     .split('usage_report()\nmake_interfaces()\ncompile_stubs()\ninject()')[0], tool)

ADMIN = r'''package {
import flash.display.Sprite;
import flash.net.SharedObject;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.InteractiveObject;
import flash.events.Event;
import flash.events.MouseEvent;
import flash.events.TimerEvent;
import flash.text.TextField;
import flash.text.TextFieldType;
import flash.text.TextFormat;
import flash.utils.Timer;
import flash.utils.setTimeout;
import flash.utils.Dictionary;
import flash.utils.describeType;
import flash.utils.getDefinitionByName;

public class MechAdmin extends Sprite {
    private static const LEVELS:Array = __LEVELS__;
    private static const PKG:String = "net.battleMechsMulti.managers.";
    private static var inst:MechAdmin;

    // Compact rows: fuel, low/high gold, XP, first-clear tokens, enemy power, difficulty, regular-loot eligibility.
    private static const CAMPAIGN:String=__CAMPAIGN__;
    private static var missions:Object;
    private static const BOX_PERIOD:int=__BOX_PERIOD__;
    private static const BOX_LIMIT:int=__BOX_LIMIT__;
    public static function campaignValue(field:int, story:int=-1, location:int=-1, mode:int=0):Number {
        var row:Array;
        try {
            if (!missions) missions=JSON.parse(CAMPAIGN);
            if (story<0) {
                var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
                mode=dm.myProfile.currentMissionMode;
                story=dm.myProfile.currentStoryID;
                location=dm.singlePlayerM.currentMissionDB.campaignID;
            }
            if (missions[story] && missions[story][location]) row=missions[story][location][mode];
        } catch (e:Error) { trace("Mission lookup",e.message); }
        if (!row) {
            var gold:int=1800+900*mode;
            row=[2+mode,gold,gold,75+35*mode,5,1,1,0];
        }
        // No server roll weights in the recording. Only sample inside known bounds.
        if (field==5) return row[1]+Math.floor(Math.random()*(row[2]-row[1]+1));
        if (field==6) return row[5] == null ? 0 : row[5];
        if (field==7) return row[6];
        if (field==8) return row.length>7?row[7]:0;
        return row[field];
    }

    // doUpgarde passes the private native bound updateUpgradeChanges method.
    // Failure is closed and committed state is never passed to success UI twice.
    public static function localDailyFusion(data:Object,target:Number,sources:Array,boost:Boolean,mutate:Function):Boolean {
        try {
            LocalDailyQuests.commitFusion(data,target,sources,boost,function():void {mutate(target,sources);},LocalDailyQuests.today(new Date().time));
            return true;
        } catch(e:Error) {
            trace("Local fusion transaction",e.message);
            LocalBase.status="Fusion: "+e.message;
            try {
                var screenType:Object=Object(getDefinitionByName(PKG+"BMScreensManager"));
                var screens:Object=screenType.getInstance();
                for each(var key:String in [screenType.SCR_HANGER_BOOST_COMPLETE,screenType.SCR_HANGER_TRANSFORM_COMPLETE,screenType.SCR_CONFIRMATION])
                    if(screens.isScreenOpened(key))screens.removeScreen(key);
                screens.screenConfirmation.displayCustomMessage("Upgrade not saved. Please try again.");
            } catch(uiError:Error) {trace("Fusion error popup",uiError.message);}
            return false;
        }
        return false;
    }
    private static const QUESTS:String = __LOCAL_QUESTS__;
    private static const QUEST_LAB:Boolean=false; // diagnostic build only, never production
    private static var questDisk:SharedObject;
    private static var syncing:Boolean;
    private static var prepaidQuest:Object;
    // Native giveRewardPopup allocates fresh BMDisplayRewardData objects. Bind
    // only the row of the exact claimed BMRewardData to its exact screen owner.
    // Weak keys disappear with the row; neither amount-matching nor a stale
    // screen identity can suppress a later unrelated reward. Keep row mapping
    // even after first animation so an accidental repeat is still presentation-only.
    private static const prepaidQuestRows:Dictionary=new Dictionary(true);
    private static const prepaidQuestOwners:Dictionary=new Dictionary(true);
    private static var nextQuestOwner:Number=0;
    public static function bindQuestReward(reward:Object,owner:Object,rows:Array):void {
        if(!prepaidQuest || prepaidQuest.reward!==reward)return;
        if(!owner || !rows || rows.length!=1 || !rows[0] || rows[0].type!=prepaidQuest.type || rows[0].amount!=prepaidQuest.amount)
            throw Error("Unexpected native prepaid quest popup");
        // Numeric values in both weak maps avoid owner -> row reference cycles.
        if(!prepaidQuestOwners[owner])prepaidQuestOwners[owner]=++nextQuestOwner;
        prepaidQuestRows[rows[0]]=prepaidQuestOwners[owner];
    }
    public static function consumeQuestReward(owner:Object,row:Object):Boolean {
        if(!owner||!row||!prepaidQuestOwners[owner]||prepaidQuestRows[row]!==prepaidQuestOwners[owner])return false;
        // Presentation must never throw after recognising durable payment.
        try {
            var screens:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
            if(screens.screenDisplayReward===owner&&screens.screenTopBar)screens.screenTopBar.refreshScreen(false,true);
        } catch(refreshError:Error) {trace("Quest reward top bar",refreshError.message);}
        return true;
    }
    private static function presentPrepaidQuest(q:Object,claim:int,reward:Object):void {
        prepaidQuest.reward=reward;
        try {q.onClaimReward(claim,reward);}
        catch(uiError:Error){trace("Quest reward popup",uiError.message);}
        finally {prepaidQuest=null;} // clear only pending exact reward, never bound row
    }
    private static function saveLocal(data:Object,reason:String):void {
        try { data.saveGuestData(reason); }
        catch (arity:ArgumentError) { data.saveGuestData(); }
    }
    private static function quests(menu:Object,claim:int=0):void {
        if (syncing) return;
        syncing=true;
        try {
            var data:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
            var q:Object=data.questsManager, profile:Object=data.myProfile;
            if (!questDisk) questDisk=SharedObject.getLocal("mechOfflineQuests1");
            var d:Object=questDisk.data;
            var day:int=Math.floor(new Date().time/86400000);
            var count:int=profile.missionsCompleted, items:Number=data.myPlayerData.playerItemIDCounter;
            var guestRoot:Object=data.guestSharedObject.data,adminItems:Number=NaN;
            // Keep other quests usable if an invalid Collector sidecar is
            // encountered. No Collector progress is inferred in that case.
            try{adminItems=LocalDailyQuests.adminOffset(guestRoot);}
            catch(offsetError:Error){trace("Collector admin offset",offsetError.message);}
            if (!d.paid) { d.paid={}; d.seen={}; }
            if(d.day!=null && day<Number(d.day))return; // do not revisit prior UTC claims
            if (d.day==null || day>d.day) {
                d.day=day; d.wins=0; d.items=0;
                d.lastCount=count; d.lastItems=items; d.lastAdminOffset=adminItems;
                for each(var dailyID:int in [1,2,3,4,5,6]){delete d.paid[dailyID];delete d.seen[dailyID];}
            }
            // The guest save is authoritative for completed claims, even if
            // the app stopped before the separate quest-counter store flushed.
            var confirmed:Object=data.guestSharedObject.data.mechQuestClaims;
            if (confirmed) for (var claimKey:String in confirmed) {
                if (confirmed[claimKey]==-1 || confirmed[claimKey]==d.day) d.paid[claimKey]=true;
            }
            LocalArenaAchievements.syncPaid(d.paid,confirmed);
            // The low/high level Champion variants represent one bonus.
            // Read only the durable guest marks, never overwrite a history mark.
            if(LocalDailyQuests.championPaid(data.guestSharedObject.data,day)){
                d.paid[5]=true; d.paid[6]=true;
            }
            d.wins+=Math.max(0,count-d.lastCount);
            // Old mirror used a raw counter and the old ADMIN offset had
            // no caller. Do not remove any already-earned/claimed progress.
            var oldAdminOffset:Number=d.hasOwnProperty("lastAdminOffset")?Number(d.lastAdminOffset):0;
            d.items+=LocalDailyQuests.collectorDelta(Number(d.lastItems),items,oldAdminOffset,adminItems);
            d.lastCount=count; d.lastItems=items; d.lastAdminOffset=adminItems;
            // The authored world-map mission table excludes loot/chest tiles.
            // Count each actually completed mission in each difficulty once;
            // replay flags describe an already completed slot, not extra stars.
            var stars:int=0, hard:int=0, insane:int=0, chapters:Object={}, chapterBoss:Object={};
            // Explicit fields exactly as BMPlayerProfile.getMapProgress maps
            // story IDs/difficulties. Never alias one story to another.
            var fields:Object={"0":["mapProgress","mapProgressHard","mapProgressInsane"],
                "1":["mapProgress1Normal","mapProgress1Hard","mapProgress1Insane"],
                "3":["mapProgress3Normal","mapProgress3Hard","mapProgress3Insane"]};
            var questDiag:Object=QUEST_LAB?{flags:{},getter:{},map:{},rows:{}}:null;
            if(data.singlePlayerM)for each(var story:int in [0,1,3]) {
                var db:Object=data.singlePlayerM.getMissionsDB(story);
                if(!db)continue;
                for(var mode:int=0;mode<3;mode++) {
                    var flags:Array=profile[fields[String(story)][mode]] as Array;
                    if(QUEST_LAB){
                        var diagnosticKey:String=story+":"+mode;
                        questDiag.flags[diagnosticKey]=flags?flags.concat():null;
                        var nativeFlags:Array=profile.getMapProgress(story,mode);
                        questDiag.getter[diagnosticKey]=nativeFlags?nativeFlags.concat():null;
                        if(mode==0){
                            var mapRows:Array=[];
                            for(var k:int=0;k<Math.min(db.length,12);k++)if(db[k])mapRows.push([k,db[k].type,db[k].subType,db[k].mainPath,db[k].chapterID,db[k].campaignID]);
                            questDiag.map[String(story)]=mapRows;
                        }
                    }
                    if(!flags)continue;
                    for(var slot:int=0;slot<db.length;slot++) {
                        var loc:Object=db[slot];
                        // BMWorldMapLocationData.TYPE_MISSION=1; dungeon has separate progress.
                        if(!loc || loc.type!=1 || loc.subType==3)continue;
                        if(flags[slot]!="v" && flags[slot]!="r")continue;
                        stars++;
                        if(story==0 && mode==1)hard=1;
                        if(story==0 && mode==2)insane=1;
                        if(loc.mainPath) {
                            var chapterKey:String=story+":"+(mode+1)+":"+loc.chapterID;
                            // AIR can coerce undefined to the int-max sentinel. Never
                            // read a missing counter through an integer cast.
                            chapters[chapterKey]=chapters.hasOwnProperty(chapterKey) ? Number(chapters[chapterKey])+1 : 1;
                            if(loc.subType==2)chapterBoss[chapterKey]=true; // native boss mission only
                        }
                    }
                }
            }
            var values:Object={missionsCompleted:d.wins,itemsAcquired:d.items,
                ladderWins:LocalDailyQuests.arenaWins(guestRoot.mechLocalArena,day),fuseItems:LocalDailyQuests.fusionCount(guestRoot,day),
                completeAllDailyQuests:LocalDailyQuests.championClaims(guestRoot,day,int(profile.level)),
                goldGained:profile.totalGoldGained,buyItemBoxes:profile.itemBoxesBought_guest,
                completeMissionsAny:stars,completedFirstMissionInDifficulty2:hard,completedFirstMissionInDifficulty3:insane};
            // Both native rows share subtype ladderWins; daily and lifetime are distinct counters.
            var lifetimeArenaWins:Number=LocalArenaAchievements.rankedWins(data);
            var rules:Object=JSON.parse(QUESTS);
            var daily:Object={}, achievements:Object={}, progress:Object={}, readyByID:Object={}, visibleRules:Object={};
            var alertID:int=0;
            for each(var rule:Object in rules) {
                var id:int=rule.questID;
                // Native BMQuestData does not include minLevel/maxLevel and canShowQuest
                // returns true for non-star rows. Replicate server visibility locally.
                if(rule.type==1&&((rule.minLevel>=0&&profile.level<rule.minLevel)||(rule.maxLevel>=0&&profile.level>rule.maxLevel)))continue;
                visibleRules[id]=rule;
                var key:String=rule.storyID+":"+rule.difficulty+":"+rule.campaignLevel;
                var isChapter:Boolean=rule.subType=="completeChapter";
                var rawValue:Number=isChapter ? (chapters.hasOwnProperty(key) ? Number(chapters[key]) : 0) :
                    (rule.type==2&&rule.subType=="ladderWins" ? lifetimeArenaWins :
                    (values.hasOwnProperty(rule.subType) ? Number(values[rule.subType]) : 0));
                if(!isFinite(rawValue)||rawValue<0)rawValue=0;
                var raw:int=int(Math.min(2147483647,Math.floor(rawValue)));
                var amount:int=Math.min(rule.requiredProgress,raw);
                if((id==5||id==6)&&d.paid[id])amount=rule.requiredProgress;
                var open:Boolean=(!rule.previousQuestID || d.paid[rule.previousQuestID]) &&
                    (rule.minLevel<0 || profile.level>=rule.minLevel) && (rule.maxLevel<0 || profile.level<=rule.maxLevel);
                // Captured chapter achievement is a boss victory, not just
                // enough flags. Require the exact completed native boss node.
                var bossVerified:Boolean=!isChapter || chapterBoss[key]===true;
                var finished:Boolean=open && amount>=rule.requiredProgress && bossVerified;
                readyByID[id]=finished && !d.paid[id];
                if(QUEST_LAB && (id==1001||id==5001||id==1130))questDiag.rows[id]={key:key,raw:raw,amount:amount,required:rule.requiredProgress,open:open,bossVerified:bossVerified,finished:finished,ready:readyByID[id]};
                var row:Object={questID:id,created:day*86400,completed:finished,rewarded:Boolean(d.paid[id])};
                if (rule.type==1) daily[id]=row; else achievements[id]=row;
                progress[id]=amount;
                if (finished && !d.paid[id] && !d.seen[id] && (!alertID || id==1130)) alertID=id;
            }
            q.parseQuestData(visibleRules);
            q.parsePlayerQuestData(progress,daily,achievements,null);
            if(QUEST_LAB) {
                questDiag.chapters=chapters;questDiag.chapterBoss=chapterBoss;questDiag.alertID=alertID;
                for each(var labID:int in [1001,5001,1130]) {
                    var labPlayer:Object=q.getPlayerQuest(labID);
                    questDiag.rows[labID].nativeProgress=q.getQuestProgress(labID);
                    questDiag.rows[labID].nativeReady=Boolean(labPlayer && labPlayer.isReadyToClaim);
                }
                var lab:SharedObject=SharedObject.getLocal("mechQuestDiagnosticLab1");
                lab.data.report=questDiag;lab.flush();
                trace("QUEST LAB",JSON.stringify(questDiag));
            }
            q.dailyQuestsLastResetTime=int(data.currentTime)-int(new Date().time/1000%86400);
            if (menu) {
                if (!menu.mcQuestsMiniPanel.visible) menu.mcQuestsMiniPanel.initialize();
                menu.mcQuestsMiniPanel.visible=true;
                menu.mcQuestsMiniPanel.onQuestsDataUpdated();
            }
            if (claim) {
                var screenClass:Object=Object(getDefinitionByName(PKG+"BMScreensManager"));
                var screenManager:Object=screenClass.getInstance();
                if(screenManager.isScreenOpened(screenClass.SCR_DISPLAY_REWARD))return;
                var player:Object=q.getPlayerQuest(claim);
                if (readyByID[claim]===true && player && player.isReadyToClaim && !d.paid[claim]) {
                    var reward:Object=q.getQuest(claim).reward;
                    if(rules[claim].type==1){
                        prepaidQuest=LocalDailyQuests.claimDaily(data,claim,day,reward);
                        d.paid[claim]=true;
                        // Champion counts durable claim marks, not completed tasks.
                        // Native onClaimReward redraws but does not change its
                        // progress dictionary. Rebind the existing player rows
                        // before that redraw; preserve the exact reward object.
                        var championID:int=LocalDailyQuests.championID(int(profile.level));
                        if(claim>=1&&claim<=4&&daily[championID])try {
                            var championClaims:int=LocalDailyQuests.championClaims(guestRoot,day,int(profile.level));
                            if(d.paid[championID])championClaims=rules[championID].requiredProgress;
                            progress[championID]=championClaims;
                            daily[championID].completed=championClaims>=rules[championID].requiredProgress;
                            daily[claim].rewarded=true;
                            q.parsePlayerQuestData(progress,daily,achievements,null);
                        } catch(championUIError:Error) {trace("Champion post-claim refresh",championUIError.message);}
                        // The native renderer receives the original BMRewardData; its
                        // common addRewardToProfile guard also handles battleCredits.
                        presentPrepaidQuest(q,claim,reward);
                        try {if(claim==2)data.battleCreditsManager.setBattleCredits(profile.battleCredits);}
                        catch(fuelUIError:Error){trace("Daily fuel callback",fuelUIError.message);}
                        questDisk.flush();
                        return;
                    }
                    if(LocalArenaAchievements.supported(claim)){
                        var arenaReceipt:Object=LocalArenaAchievements.claim(data,claim,reward);
                        d.paid[claim]=true;
                        // Refresh the unlocked successor immediately when past
                        // actual wins already satisfy it; the next claim still
                        // re-parses and checks the authoritative guest marker.
                        var arenaNext:int=int(q.getQuest(claim).nextQuestID);
                        if(LocalArenaAchievements.supported(arenaNext)){
                            var arenaNextRow:Object=q.getPlayerQuest(arenaNext);
                            if(arenaNextRow&&!arenaNextRow.rewarded&&LocalArenaAchievements.rankedWins(data)>=q.getQuest(arenaNext).requiredProgress)arenaNextRow.completed=true;
                        }
                        if(arenaReceipt.itemID){
                            // Already committed fixed item. Calling native onClaimReward
                            // would add it a second time before showing reward cards.
                            player.rewarded=true;
                            try {q.onQuestDataUpdated();LocalArenaAchievements.reveal(arenaReceipt);}
                            catch(itemUI:Error){trace("Arena fixed achievement popup",itemUI.message);}
                        }else {
                            prepaidQuest={type:"tokens",amount:arenaReceipt.tokens};
                            presentPrepaidQuest(q,claim,reward);
                        }
                        questDisk.flush();
                        return;
                    }
                    // The captured local quests have exactly one currency reward.
                    if (!reward || (reward.gold>0)==(reward.tokens>0) || reward.xp || reward.items.length || reward.boxes.length)
                        throw new Error("Unsupported local quest reward");
                    var oldGold:Number=profile.gold, oldTokens:Number=profile.tokens, oldBonus:Number=profile.tokens_bonus;
                    var prior:Object=data.guestSharedObject.data.mechQuestClaims;
                    var marks:Object=prior ? JSON.parse(JSON.stringify(prior)) : {};
                    marks[claim]=rules[claim].type==1 ? d.day : -1;
                    try {
                        profile.gold+=reward.gold;
                        profile.tokens+=reward.tokens;
                        profile.tokens_bonus+=reward.tokens;
                        data.guestSharedObject.data.mechQuestClaims=marks;
                        saveLocal(data,"quests-prepaid");
                        if (data.guestSharedObject.flush()!="flushed" || data.guestSharedObject.data.profile.gold!=profile.gold ||
                            data.guestSharedObject.data.profile.tokens!=profile.tokens) throw new Error("Quest guest storage");
                    } catch (failure:Error) {
                        profile.gold=oldGold; profile.tokens=oldTokens; profile.tokens_bonus=oldBonus;
                        data.guestSharedObject.data.mechQuestClaims=prior;
                        saveLocal(data,"quests-rollback");
                        throw failure;
                    }
                    d.paid[claim]=true;
                    // The native popup only animates this already credited amount.
                    prepaidQuest={type:reward.gold>0 ? "gold" : "tokens", amount:reward.gold>0 ? reward.gold : reward.tokens};
                    presentPrepaidQuest(q,claim,reward);
                    questDisk.flush();
                } else q.onQuestDataUpdated();
            } else {
                q.onQuestDataUpdated();
                if (menu && alertID && readyByID[alertID]===true && q.getPlayerQuest(alertID).isReadyToClaim) {
                    q.handleQuestCompleted(alertID);
                    d.seen[alertID]=true;
                }
            }
            questDisk.flush();
        } catch(e:Error) {
            LocalBase.status="Quests: "+e.message;
            trace("local quests error",e.message);
        } finally { syncing=false; }
    }

    private static const MACHINES:String = __LOCAL_BOXES__;
    private static var boxDisk:SharedObject;
    private static var buying:Boolean;
    // Stock lives in the same guest SOL as paid inventory and currencies.
    // Read the old separate stock once, then mirror it only AFTER the guest
    // transaction commits (for rollback to an older APK).
    private static function mirrorBoxStock(d:Object):void {
        try {
            boxDisk.data.count=d.count;boxDisk.data.next=d.next;boxDisk.data.bought=d.bought;
            boxDisk.flush();
        } catch(e:Error) { trace("Old box stock mirror",e.message); }
    }
    // Native timed-box UI derives its exact threshold from the Arena skill,
    // not from a guessed fixed interval. The local counter is durable with
    // stock; only successful free claims can move it.
    private static function fortuneThreshold(dm:Object):int {
        var m:Object=dm.playerSkillsManager;
        if(!m)return 0;
        var skill:int=m.getSkillIDByType("fortuneBox");
        if(skill<0||m.getSkillLevel(dm.player1PlayerID,skill)<=0)return 0;
        var n:Number=m.getSkillCurrentLevelBonus(dm.player1PlayerID,skill);
        return isFinite(n)&&n>=1&&n<=1000&&n==Math.floor(n)?int(n):0;
    }
    private static function stock(dm:Object):void {
        if (!boxDisk) boxDisk=SharedObject.getLocal("mechOfflineBoxes1");
        var root:Object=dm.guestSharedObject.data;
        var d:Object=root.mechBoxState;
        var now:Number=Math.floor(new Date().time/1000);
        var period:int=BOX_PERIOD;
        dm.secondsForFreeItemBox=period;
        if(!d || d.version!=1) {
            var old:Object=boxDisk.data;
            d={version:1,count:old.hasOwnProperty("count")?Math.max(0,Math.min(BOX_LIMIT,int(old.count))):1,
               next:old.hasOwnProperty("next")&&Number(old.next)>0?Number(old.next):now+period,
               bought:dm.myProfile.itemBoxesBought_guest};
            root.mechBoxState=d;
        }
        if (now>=d.next) {
            var steps:int=1+int((now-d.next)/period);
            d.count=Math.min(BOX_LIMIT,d.count+steps);
            d.next+=steps*period;
        }
        if (d.count>=BOX_LIMIT) d.next=now+period;
        dm.myProfile.freeItemBoxes=d.count;
        var threshold:int=fortuneThreshold(dm),fortune:Number=Number(d.fortuneCount);
        if(!isFinite(fortune)||fortune<0||fortune>1000||Math.floor(fortune)!=fortune)fortune=0;
        d.fortuneCount=int(fortune);
        dm.myProfile.fortuneBoxFreeBoxCount=threshold>0?Math.min(threshold,d.fortuneCount):0;
        dm.myProfile.gotFreeItemBox=dm.currentTime+d.next-now-period;
        d.bought=dm.myProfile.itemBoxesBought_guest;
        dm.generalSettings.showUnclaimedTimedItemBoxes=1;
        if(dm.guestSharedObject.flush()!="flushed") throw Error("Box storage unavailable");
        mirrorBoxStock(d);
    }
    private static function catalog(dm:Object):void {
        var G:Class=getDefinitionByName(PKG+"shop.BMGachaMachineData") as Class;
        for each(var old:Object in dm.gachaMachinesArray) if (old) old.isInShop=false;
        for each(var row:Object in JSON.parse(MACHINES)) {
            var box:Object=new G(row.gachaMachineID,row.name,row.description,0,row.costTokens,
                row.costTokensDefault,row.imageNumber,true,false,false,[],false);
            dm.gachaMachinesDB[row.gachaMachineID]=box;
            var found:Boolean=false;
            for(var i:int=0;i<dm.gachaMachinesArray.length;i++) {
                if(dm.gachaMachinesArray[i] && dm.gachaMachinesArray[i].gachaMachineID==row.gachaMachineID) {
                    dm.gachaMachinesArray[i]=box; found=true; break;
                }
            }
            if(!found) dm.gachaMachinesArray.push(box);
        }
    }
    private static function shop(op:int,owner:Object,id:int,qty:int):void {
        if (buying) return;
        buying=true;
        var screens:Object;
        try {
            var data:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
            screens=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
            if (Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()) return;
            stock(data);
            if (op==11) { catalog(data); return; }
            if (op==14) return;
            var free:Boolean=op==13;
            var unclaimed:Boolean=op==51;
            if (free) id=999;
            else if (unclaimed && id==1000) {}
            else if ((id!=2 && id!=5) || qty!=1) throw new Error("Offer unavailable offline");
            var prof:Object=data.myProfile, d:Object=data.guestSharedObject.data.mechBoxState;
            var cost:int=(free||unclaimed) ? 0 : data.getGacheMachine(id).costTokens;
            if (free && d.count<1) throw new Error("No free box yet");
            if (unclaimed && prof.getFreePackageAmount(1000)<1) throw Error("No unclaimed MIX box");
            if (!free && !unclaimed && (cost<=0 || prof.tokens<cost)) throw new Error("Not enough tokens");
            var threshold:int=free?fortuneThreshold(data):0;
            var timedFortune:Boolean=free&&threshold>0&&int(d.fortuneCount)>=threshold;
            var num:int=id==5 ? 5 : 1;
            if(timedFortune)num=2;
            var limit:Object=prof.inventorySizeState;
            if (limit && limit.maxSize>0 && !limit.isInGracePeriod() &&
                data.getNumOfInventoryItemsForInventorySize()+num>limit.maxSize) throw new Error("Inventory full");
            var pool:Array=[];
            for each(var it:Object in data.itemsDB) {
                if (!it || it.itemID<=0 || ["torso","leg","sideWeapon","topWeapon","module","drone","teleport","charge","hook"].indexOf(it.type)<0) continue;
                if ((free||unclaimed) ? (it.specialStatus==0 || it.specialStatus==1) : (it.specialStatus==2 || it.specialStatus==3)) pool.push(it.itemID);
            }
            if (!pool.length) throw new Error("No matching items");
            var player:Object=data.myPlayerData;
            var length:int=player.items.length, counter:uint=player.playerItemIDCounter;
            var oldNew:int=prof.newItemsPurchased.length;
            var before:Array=[prof.tokens,prof.tokens_bonus,prof.tokens_supporter,d.count,d.bought,prof.itemBoxesBought_guest,d.fortuneCount,prof.fortuneBoxFreeBoxCount];
            var cards:Array=[], ids:Array=[], packages:Array=prof.freePackages.concat();
            try {
                for(var j:int=0;j<num;j++) {
                    var itemID:int=pool[int(Math.random()*pool.length)];
                    var added:uint=data.addPlayerItemDataToInventory(data.player1PlayerID,itemID,0,0,0,0);
                    cards.push(itemID); ids.push(added);
                }
                if (free) {
                    d.count--; prof.freeItemBoxes=d.count;
                    if(threshold>0)d.fortuneCount=timedFortune?0:Math.min(threshold,int(d.fortuneCount)+1);
                    prof.fortuneBoxFreeBoxCount=threshold>0?int(d.fortuneCount):0;
                }
                else if (unclaimed) {
                    for(var k:int=0;k<prof.freePackages.length;k++)if(int(prof.freePackages[k])==1000){prof.freePackages.splice(k,1);break;}
                }
                else { prof.removeFromTokens(cost); d.bought=++prof.itemBoxesBought_guest; }
                saveLocal(data,"shop");
                if(data.guestSharedObject.flush()!="flushed" ||
                   data.guestSharedObject.data.profile.tokens!=prof.tokens ||
                   data.guestSharedObject.data.profile.freePackages!=prof.getFreePackagesString() ||
                   data.guestSharedObject.data.profile.itemBoxesBought!=prof.itemBoxesBought_guest ||
                   data.guestSharedObject.data.mechBoxState.fortuneCount!=d.fortuneCount ||
                   data.guestSharedObject.data.items.length!=player.items.length)
                    throw Error("Box guest transaction unavailable");
                mirrorBoxStock(d);
            } catch (failure:Error) {
                player.items.length=length; player.playerItemIDCounter=counter; player.updateExistingPlayerItemIDs();
                prof.newItemsPurchased.length=oldNew;prof.freePackages=packages;
                prof.tokens=before[0]; prof.tokens_bonus=before[1]; prof.tokens_supporter=before[2];
                prof.freeItemBoxes=d.count=before[3]; d.bought=before[4]; prof.itemBoxesBought_guest=before[5];
                d.fortuneCount=before[6];prof.fortuneBoxFreeBoxCount=before[7];
                saveLocal(data,"shop-rollback");
                mirrorBoxStock(d);
                throw failure;
            }
            quests(null);
            var screenClass:Object=getDefinitionByName(PKG+"BMScreensManager");
            screens.addScreen(screenClass.SCR_ITEM_CARDS);
            if(timedFortune)Object(getDefinitionByName(PKG+"shop.BMShopManager")).gi().setNextTimedBoxToBeFortuneBox();
            screens.screenItemCards.refreshScreen(cards,ids,id);
            owner.refresh();
        } catch(e:Error) {
            LocalBase.status="Shop: "+e.message;
            if (screens && op!=14 && op!=11) screens.screenConfirmation.displayCustomMessage(e.message);
        } finally { buying=false; }
    }

    public static function localBase(op:int, menu:Object, p:int=0, a:int=0, n:int=0):void {
        if (op==51 || (op>=11 && op<=14)) { shop(op,menu,p,a); return; }
        if (op==9) {
            // Native addScreen initializes BMScreenQuests before registering it as
            // open; the stock socket reply is asynchronous. Let the native
            // open animation choose its tab before publishing the local data.
            try {
                var questData:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
                var questProfile:Object=questData.myProfile;
                var questManager:Object=questData.questsManager;
                setTimeout(function():void {
                    if(questData.myProfile===questProfile && questData.questsManager===questManager)
                        quests(null);
                },1);
            } catch(questLoadError:Error) {trace("Quest deferred load",questLoadError.message);}
            return;
        }
        if (op==10) { quests(null,p); return; }
        if (op==8) {
            try {
                var dm:Object = Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
                try { dm.saveGuestData("hangar"); }
                catch (arity:ArgumentError) { dm.saveGuestData(); }
                trace("local hangar order saved");
            } catch (saveError:Error) {
                trace("local hangar save error",saveError.message);
                LocalBase.status="Hangar save: "+saveError.message;
            }
            return;
        }
        LocalBase.run(op,menu,p,a,n);
        if (op!=0) return;
        try {
            // The native battle difficulty call needs an actual repository receiver.
            var gameData:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
            if (!gameData.campaignMissionRewardsRepository) {
                var Repository:Class=getDefinitionByName("net.battleMechsMulti.data.BMMissionDefinitionRepository") as Class;
                gameData.campaignMissionRewardsRepository=new Repository();
            }
            // initialize() can hide the buttons before offline settings arrive.
            var playing:Boolean = !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
            if (playing) { shop(14,menu,0,0); quests(menu); }
            menu.mcClanButton.visible=playing;
            menu.mcRaidButton.visible=playing;
            if (!playing) menu.mcRaidBadge.visible=false;
            for each (var badge:DisplayObject in [menu.mcBaseNotification_items,menu.mcBaseNotification_gold,
                    menu.mcShopCounter,menu.mcUpgradeCounter,menu.mcPVPHighRewardsCounter,menu.mcRaidBadge]) {
                if (badge is InteractiveObject) InteractiveObject(badge).mouseEnabled=false;
                if (badge is DisplayObjectContainer) DisplayObjectContainer(badge).mouseChildren=false;
            }
            trace("local hangar buttons",playing);
        } catch (err:Error) { trace("local hangar error",err.message); }
    }

    public static function start():void {
        if (!inst) inst = new MechAdmin();
    }

    private var timer:Timer = new Timer(1000);
    private var button:Sprite;
    private var panel:Sprite = new Sprite();
    private var status:TextField;
    private var levelBox:TextField;
    private var goldBox:TextField;
    private var tokenBox:TextField;
    private var searchBox:TextField;
    private var rows:Sprite = new Sprite();
    private var found:Array = [];
    private var page:int = 0;
    private var tables:String = "";

    public function MechAdmin() {
        button = makeButton("ADMIN", 70, 34, open);
        build();
        timer.addEventListener(TimerEvent.TIMER, keepOnTop);
        timer.start();
    }

    private function manager(name:String):Object {
        return Object(getDefinitionByName(PKG + name)).getInstance();
    }

    private function keepOnTop(e:Event):void {
        try {
            var st:Object = manager("BMScreensManager").stagePointer;
            if (!st) return;
            var k:Number = Math.min(st.stageWidth / 800, st.stageHeight / 480);
            button.scaleX = button.scaleY = panel.scaleX = panel.scaleY = k;
            button.x = st.stageWidth * 0.42;
            button.y = 0;
            st.addChild(button);
            if (panel.visible) st.addChild(panel);
        } catch (err:Error) {}
    }

    private function text(value:String, x:int, y:int, w:int, h:int, input:Boolean = false):TextField {
        var t:TextField = new TextField();
        t.defaultTextFormat = new TextFormat("_sans", 17, input ? 0x000000 : 0xFFFFFF);
        t.x = x; t.y = y; t.width = w; t.height = h;
        t.text = value;
        if (input) {
            t.type = TextFieldType.INPUT;
            t.background = true;
            t.backgroundColor = 0xFFFFFF;
        } else {
            t.selectable = false;
            t.mouseEnabled = false;
            t.wordWrap = true;
        }
        return t;
    }

    private function makeButton(label:String, w:int, h:int, action:Function):Sprite {
        var s:Sprite = new Sprite();
        s.graphics.beginFill(0x2255AA, 0.95);
        s.graphics.drawRoundRect(0, 0, w, h, 8, 8);
        s.graphics.endFill();
        s.addChild(text(label, 6, 5, w - 8, h - 6));
        s.addEventListener(MouseEvent.CLICK, function(e:MouseEvent):void {
            e.stopPropagation();
            try { action(); } catch (err:Error) { say("Ошибка: " + err.message); }
        });
        return s;
    }

    private function add(child:Sprite, x:int, y:int):void {
        child.x = x; child.y = y;
        panel.addChild(child);
    }

    private function build():void {
        panel.visible = false;
        panel.graphics.beginFill(0x10151C, 0.97);
        panel.graphics.drawRect(0, 0, 800, 480);
        panel.graphics.endFill();
        add(makeButton("Закрыть", 100, 34, close), 690, 8);
        status = text("", 10, 4, 670, 66);
        status.multiline = true;
        status.defaultTextFormat = new TextFormat("_sans", 14, 0xFFFFFF);
        panel.addChild(status);

        panel.addChild(text("Уровень", 10, 74, 80, 26));
        panel.addChild(levelBox = text("10", 95, 72, 100, 26, true));
        add(makeButton("Поставить", 110, 30, setLevel), 205, 70);
        panel.addChild(text("Золото", 10, 112, 80, 26));
        panel.addChild(goldBox = text("1000000", 95, 110, 100, 26, true));
        add(makeButton("Поставить", 110, 30, setGold), 205, 108);
        panel.addChild(text("Токены", 10, 150, 80, 26));
        panel.addChild(tokenBox = text("10000", 95, 148, 100, 26, true));
        add(makeButton("Поставить", 110, 30, setTokens), 205, 146);
        add(makeButton("Пропустить обучение", 300, 34, skipTutorial), 15, 190);
        panel.addChild(text("После изменений закрой игру полностью и открой заново.", 15, 240, 300, 80));

        panel.addChild(searchBox = text("", 340, 72, 230, 28, true));
        add(makeButton("Найти", 90, 30, search), 580, 70);
        add(makeButton("<", 50, 30, prev), 680, 70);
        add(makeButton(">", 50, 30, next), 740, 70);
        add(rows, 340, 112);
    }

    private function open():void {
        panel.visible = true;
        keepOnTop(null);
        info();
    }

    private function close():void {
        panel.visible = false;
        if (panel.parent) panel.parent.removeChild(panel);
    }

    private function say(message:String):void {
        status.text = message;
    }

    private function count(o:Object):int {
        var n:int = 0;
        for (var k:* in o) n++;
        return n;
    }

    // Все предметы из всех таблиц менеджера данных, в имени которых есть "item".
    // Заодно запоминает, сколько предметов в какой таблице.
    private function allItems():Object {
        var dm:Object = manager("BMDataManager");
        var all:Object = {};
        var about:XML = describeType(dm);
        var members:XMLList = about.variable + about.accessor;
        var lines:Array = [];
        for each (var member:XML in members) {
            var key:String = String(member.@name);
            if (key.toLowerCase().indexOf("item") < 0) continue;
            var n:int = 0;
            try {
                var table:Object = dm[key];
                for each (var d:Object in table) {
                    if (d && ("itemID" in d) && ("type" in d)) {
                        all[d.itemID] = d;
                        n++;
                    }
                }
            } catch (err:Error) {}
            if (n > 0) lines.push(key + " " + n);
        }
        tables = lines.length ? lines.join(", ") : "не найдены";
        return all;
    }

    private function info():void {
        var dm:Object = manager("BMDataManager");
        var line:String = "";
        try { line += "Уровень " + dm.myProfile.level + ", обучение " + dm.myProfile.tutorialLevel; } catch (a:Error) {}
        try { line += ", боксов " + (dm.gachaMachinesArray ? dm.gachaMachinesArray.length : 0); } catch (c:Error) {}
        try { line += ", настроек " + count(dm.generalSettings); } catch (d:Error) {}
        allItems();
        var diag:String = "";
        try {
            var bm:Object = dm.baseBuildingManager;
            diag = "BASE flag=" + dm.getGeneralSetting("enableBaseBuilding", 0)
                + " count=" + bm.state.getPositionsWithStructures().length
                + " enabled=" + bm.isEnabled;
            diag += " HQmax=" + bm.db.getStructureMaxLevel(1);
        } catch (baseError:Error) { diag += " rules error " + baseError.errorID; }
        try {
            diag += " socketM=" + Boolean(manager("BMRemoteManager").socketM)
                + " raid=" + dm.getGeneralSetting("raidEnabled", 0);
        } catch (remoteError:Error) { diag += " remote error " + remoteError.errorID; }
        say(line + "\n" + diag + "\nBASE: " + LocalBase.status + " | " + tables);
    }

    private function profile():Object {
        return manager("BMDataManager").myProfile;
    }

    private function save():void {
        var dm:Object = manager("BMDataManager");
        try { dm.saveGuestData("admin"); }
        catch (e:ArgumentError) { dm.saveGuestData(); }
    }

    private function number(box:TextField, low:Number, high:Number):Number {
        var v:Number = Number(box.text);
        if (isNaN(v)) throw new Error("введи число");
        return Math.floor(Math.max(low, Math.min(high, v)));
    }

    private function setLevel():void {
        var level:int = number(levelBox, 1, LEVELS.length);
        var p:Object = profile();
        p.XP = LEVELS[level - 1];
        p.level = level;
        try { p.lastLevel = level; } catch (e:Error) {}
        save();
        say("Уровень " + level + " сохранён. Перезапусти игру.");
    }

    private function setGold():void {
        profile().gold = number(goldBox, 0, 2000000000);
        save();
        say("Золото сохранено. Перезапусти игру.");
    }

    private function setTokens():void {
        var v:Number = number(tokenBox, 0, 2000000000);
        var p:Object = profile();
        p.tokens = v;
        try { p.tokens_bonus = v; p.tokens_supporter = 0; } catch (e:Error) {}
        save();
        say("Токены сохранены. Перезапусти игру.");
    }

    private function skipTutorial():void {
        var done:int = Object(getDefinitionByName(PKG + "BMTutorialManager")).TUTORIAL_LEVEL_COMPLETED;
        profile().tutorialLevel = done;
        try { manager("BMDataManager").tutorialSkipped = true; } catch (e:Error) {}
        save();
        say("Обучение отмечено пройденным. Перезапусти игру.");
    }

    private function search():void {
        var db:Object = allItems();
        var query:String = searchBox.text.toLowerCase();
        found = [];
        for each (var d:Object in db) {
            var name:String = "";
            try { name = String(d.fullName); } catch (e:Error) {}
            var line:String = d.itemID + "  " + name + "  [" + d.type + "]";
            try { line += " ур." + d.level; } catch (f:Error) {}
            if (line.toLowerCase().indexOf(query) >= 0) found.push({id: d.itemID, label: line, item: d});
        }
        found.sortOn("id", Array.NUMERIC);
        page = 0;
        show();
        say("Найдено: " + found.length + ". Нажми на предмет, чтобы получить.\nПредметы: " + tables);
    }

    private function prev():void { if (page > 0) { page--; show(); } }

    private function next():void { if ((page + 1) * 8 < found.length) { page++; show(); } }

    private function show():void {
        while (rows.numChildren) rows.removeChildAt(0);
        for (var i:int = 0; i < 8 && page * 8 + i < found.length; i++) {
            var row:Sprite = giver(found[page * 8 + i]);
            row.y = i * 44;
            rows.addChild(row);
        }
    }

    private function giver(entry:Object):Sprite {
        return makeButton(entry.label, 450, 38, function():void { give(entry.item); });
    }

    private function playerID(dm:Object):int {
        try { return dm.LOCAL_PLAYER_ID; } catch (e:Error) {}
        try { return dm.player1PlayerID; } catch (f:Error) {}
        return 1;
    }

    private function put(target:Object, key:String, value:*):void {
        try { target[key] = value; } catch (e:Error) {}
    }

    private function give(item:Object):void {
        var dm:Object = manager("BMDataManager");
        var pid:int = playerID(dm);
        var bag:Object = dm["playerData" + pid + "Inventory"];
        if (!bag) throw new Error("инвентарь не найден");
        var sample:Object = null;
        var id:int = 0;
        for each (var old:Object in bag) {
            sample = old;
            if (int(old.playerItemID) > id) id = int(old.playerItemID);
        }
        id++;
        var type:Class = sample ? Object(sample).constructor as Class : Object;
        var e:Object = type ? new type() : {};
        if (sample) for (var k:String in sample) put(e, k, sample[k]);
        put(e, "itemID", item.itemID);
        put(e, "playerItemID", id);
        put(e, "equipmentType", item.type);
        put(e, "type", item.type);
        put(e, "weight", item.weight);
        put(e, "equipmentID", 0);
        put(e, "equipped", 0);
        put(e, "power", 0);
        bag[id] = e;
        put(dm, "player" + pid + "playerItemIDCounter", id + 1);
        save();
        say("Выдано: " + item.itemID + ". Перезапусти игру и открой мастерскую.");
    }
}
}
'''


def compile_admin():
    with open('original_server_data.json', encoding='utf-8-sig') as f:
        reference = json.load(f)
        table = reference['experience']
    levels = [table[k] for k in sorted(table, key=int)]
    work = tool['WORK']
    os.makedirs(work + '/admin', exist_ok=True)
    source = work + '/admin/MechAdmin.as'
    with zipfile.ZipFile("reports/capture.zip") as capture:
        initial = json.loads(capture.read("original_capture_clean.json").decode("utf-8-sig"))["initial"]
    general = initial["general"]
    rules = general["baseBuildingDB"]
    if initial["experience"] != table:
        raise ValueError("XP tables diverged")
    campaign = {}
    disputed = []
    # Native map ordering includes chapter reward-box nodes. Only actual core
    # missions (not box nodes, event IDs, or raid) use the local loot model.
    import re
    map_source=Path('extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/singlePlayer/BMSinglePlayerManager.as').read_text(encoding='utf-8')
    calls=re.findall(r'this\.(createWorldMap\w+LocationData)\((.*?)\);',map_source)
    core_slots={str(i) for i,(name,_) in enumerate(calls) if name=='createWorldMapMissionLocationData'}
    assert len(calls)==83 and len(core_slots)==76
    for group in ('0','1','3'):
        campaign[group] = {}
        for location, variants in general["campaignMissionsData"][group].items():
            rows = []
            for index, row in enumerate(variants):
                other = reference["campaignMissionsData"][group][location][index]
                lo, hi = row["min"], row["max"]
                if row != other:
                    if {k for k in row if row[k]!=other[k]} != {"max"}:
                        raise ValueError("New campaign conflict")
                    disputed.append((group,location,index))
                    hi = lo
                if lo["xp"] != hi["xp"] or lo["gold"] > hi["gold"]:
                    raise ValueError("Review payout range")
                rows.append([row["battleCreditsCost"],lo["gold"],hi["gold"],lo["xp"],row["firstClearRewardTokens"],row["enemyPowerRating"],row["difficultyMultiplier"],int(location in core_slots and bool(row["max"]["boxes"]))])
            if len(rows)!=3:
                raise ValueError("Missing difficulty")
            campaign[group][location]=rows
    count = sum(len(v)*3 for v in campaign.values())
    if count!=1458 or len(disputed)!=7:
        raise ValueError("Review original mission coverage")
    # New original source changes only event max ranges, which fluctuate;
    # retain conservative minima in every newly disputed event mode.
    from campaign_event_capture import validated
    changed,_,new_disputes=validated(initial)
    for _,location,mode in new_disputes:
        row=campaign['0'][location][mode]
        row[2]=row[1]
    # New event reward metadata with exact equal bounds; no dungeon map
    # or active event schedule is inferred from this data.
    campaign['0']['10297']=[
        [row['battleCreditsCost'],row['min']['gold'],row['max']['gold'],row['min']['xp'],row['firstClearRewardTokens'],row['enemyPowerRating'],row['difficultyMultiplier'],0]
        for row in changed['10297']
    ]
    disputed=set(disputed)|new_disputes
    count=sum(len(v)*3 for v in campaign.values())
    if count!=1461 or len(disputed)!=13:
        raise ValueError("Review event mission delta")
    if (general["secondsForFreeItemBox"],general["maxFreeItemBoxes"])!=(21600,2):
        raise ValueError("Review box settings")
    def literal(value):
        return json.dumps(json.dumps(value,separators=(',',':')))
    source_text = (ADMIN.replace("__CAMPAIGN__",literal(campaign))
                   .replace("__BOX_PERIOD__",str(general["secondsForFreeItemBox"]))
                   .replace("__BOX_LIMIT__",str(general["maxFreeItemBoxes"])))
    print("Stage17.1: missions",count,"min-only",len(disputed),"box",general["secondsForFreeItemBox"])
    boxes = [row for row in initial["gachaMachinesData"] if row["gachaMachineID"] in (2,5)]
    if {b["gachaMachineID"]: b["costTokens"] for b in boxes} != {2:75,5:335}:
        raise ValueError("Unexpected shop catalog")
    quest_ids = (1,2,3,4,5,1043,1044,1045,1049,1050,1051,1130,1131,1132,1023,1024) + tuple(range(1001,1022)) + tuple(range(5001,5043))
    arena_achievement_rows = {4001:(1,None,4002,5,None),4002:(3,4001,4003,7,None),4003:(5,4002,None,10,None),
                              1040:(50,None,1041,5,None),1041:(100,1040,1042,10,None),1042:(1000,1041,None,0,11711)}
    quest_ids += tuple(arena_achievement_rows)
    quests = {str(i): initial["questsData"][str(i)] for i in quest_ids}
    # The fresh low-level original capture (22 Dec, v7610) contains #6
    # rather than lvl8+ row #5. Preserve this captured row, not an invented one.
    low=reference["questsData"]["6"]
    if (low["title"],low["body"],low["previousQuestID"],low["nextQuestID"],low["icon"],low["order"])!=("ID:5","ID:5",None,None,"quest_trophy_icon",5):
        raise ValueError("Unexpected original low-level Champion row")
    quests["6"]=low
    for i,expected_row in arena_achievement_rows.items():
        row=quests[str(i)]; threshold,previous,following,tokens,item=expected_row; reward=row["reward"]
        if (row["isActive"],row["type"],row["subType"],row["minLevel"],row["maxLevel"],row["requiredProgress"],row["previousQuestID"],row["nextQuestID"])!=(1,2,"ladderWins",-1,-1,threshold,previous,following):
            raise ValueError("Unexpected original Arena achievement route")
        if reward["tokens"]!=tokens or reward["items"]!=([{"itemID":item}] if item else []) or any(x for k,x in reward.items() if k not in ("tokens","items")):
            raise ValueError("Unexpected original Arena achievement reward")
    daily_rows={1:("missionsCompleted",3,-1,"gold",5000),2:("ladderWins",3,8,"battleCredits",20),3:("itemsAcquired",20,-1,"gold",4500),4:("fuseItems",15,-1,"gold",5000),5:("completeAllDailyQuests",4,8,"tokens",10),6:("completeAllDailyQuests",3,-1,"tokens",10)}
    for i,(sub,req,min_level,currency,amount) in daily_rows.items():
        q=quests[str(i)]
        if (q["isActive"],q["type"],q["subType"],q["requiredProgress"],q["minLevel"],q["maxLevel"],q["reward"][currency])!=(1,1,sub,req,min_level,7 if i==6 else -1,amount) or any(x for k,x in q["reward"].items() if k!=currency):
            raise ValueError("Unexpected daily quest reward")
    if quests["2"]["body"]!="Win 5 Arena Battle":raise ValueError("Review original warrior display")
    if any(v["isActive"] != 1 or ((v["reward"]["gold"]>0)==(v["reward"]["tokens"]>0)) or any(x for k,x in v["reward"].items() if k not in ("gold","tokens")) for k,v in quests.items() if int(k) not in daily_rows and int(k) not in arena_achievement_rows):
        raise ValueError("Unexpected quest reward")
    chapter_counts=(6,7,7,7,8,11,8)
    observed={(v["storyID"],v["campaignLevel"],v["difficulty"]):v["requiredProgress"] for v in quests.values() if v["subType"]=="completeChapter"}
    expected={(story,ch,mode):chapter_counts[ch-1] for story in (0,1,3) for ch in range(1,8) for mode in range(1,4)}
    if len(quests)!=86 or observed!=expected:
        raise ValueError("Unexpected captured campaign achievements")
    if set(rules["structures"]) != {"1", "2", "3"}:
        raise ValueError("Unexpected base rules")
    local = Path("scripts/LocalBase.as").read_text(encoding="utf-8")
    Path(work + "/admin/LocalBase.as").write_text(
        local.replace("__BASE_RULES__", json.dumps(json.dumps(rules, separators=(",", ":")))), encoding="utf-8")
    Path(source).write_text(source_text.replace('__LOCAL_BOXES__',json.dumps(json.dumps(boxes,separators=(',',':')))).replace('__LEVELS__', json.dumps(levels)).replace('__LOCAL_QUESTS__', json.dumps(json.dumps(quests,separators=(',',':')))), encoding='utf-8')
    if not os.path.isdir(tool['SDK']):
        tool['fetch'](tool['SDK_URLS'], work + '/sdk.tar.gz')
        tarfile.open(work + '/sdk.tar.gz').extractall(work)
    pg = work + '/playerglobal.swc'
    if not os.path.exists(pg):
        tool['fetch']([tool['PG_URL']], pg)
    sys.stdout.flush()
    subprocess.run(
        ['java', '-jar', tool['SDK'] + '/lib/mxmlc.jar', '+flexlib=' + tool['SDK'] + '/frameworks',
         '-load-config=', '-external-library-path=' + pg, '-target-player=30.0', '-debug=false',
         '-source-path=' + work + '/admin', '-output=' + work + '/admin.swf', source],
        check=True)
    tags = tool['read_swf'](work + '/admin.swf')[2]
    return [tool['abc_tag'](c, d) for c, _, d in tags if c in (72, 82)]


def hook(abc):
    names, classes, bodies = game.parse(abc)
    cls, = [i for i,v in names.items() if v[2]=='MechAdmin']
    if [names[cls+i][2] for i in range(1,4)] != ['start','localBase','campaignValue']:
        raise ValueError("Missing campaign dispatch")
    start_name = cls+1
    edits = []
    def method(owner, name):
        start, end, header = bodies[classes[owner][name][1]]
        r = game.Reader(abc, start)
        r.many(4)
        size = r.u()
        return start, end, header, abc[r.p:r.p+size], abc[r.p+size:end]

    def dispatch(op, argc):
        args = bytes(range(0xd1, 0xd1+argc))
        return (b'\x60' + game.enc(cls) + bytes([0x24, op, 0xd0]) + args
                + b'\x4f' + game.enc(cls+2) + game.enc(2+argc))

    def replace_method(start, end, header, code, rest):
        header[0] = max(header[0], 6)
        body = b''.join(map(game.enc, header)) + game.enc(len(code)) + code + rest
        edits.append((start,end,body))

    start, end, header, code, rest = method('BMScreenMainMenu','refreshScreen')
    # Prefix before the existing prologue. Branch offsets remain relative.
    prefix = dispatch(0,0)
    reader = game.Reader(rest,0)
    count = reader.u()
    exceptions = game.enc(count)
    for _ in range(count):
        exceptions += b''.join(game.enc(reader.u() + len(prefix)) for _ in range(3))
        exceptions += game.enc(reader.u()) + game.enc(reader.u())
    replace_method(start,end,header,prefix+code,exceptions+rest[reader.p:])
    actions = [('buildStructure',2), ('upgradeStructure',1), ('collectResources',1),
               ('addToItemFactoryBuildQueue',3), ('removeFromItemFactoryBuildQueue',2),
               ('skipBaseBuildingQueue',2), ('swapStructurePositions',2)]
    for op,(name,argc) in enumerate(actions,1):
        start,end,header,code,rest = method('BMRemoteManager','baseBuilding_'+name)
        if header[1] < argc+1 or rest != b'\x00':
            raise ValueError("Unexpected method body: " + name)
        ret = b'\x47' if op <= 3 else b'\x21\x48'
        replace_method(start,end,header,b'\xd0\x30'+dispatch(op,argc)+ret,rest)
    # Reuse the game's own equipment remapping. Only handle the exact
    # pending hangar array here, keeping the separate order editor unchanged.
    socket = 'BMSocketManager'
    start,end,header,code,rest = method(socket,'inventory_changeMechsOrder')
    if rest != b'\x00' or code[:5] != b'\xd0\x30\xd0\xd1\x68':
        raise ValueError('Unexpected order method')
    field = game.Reader(code,5)
    if names[field.u()][2] != '_mechsNewLocations':
        raise ValueError('Unexpected order field')
    def public_name(key):
        index, = [i for i,v in names.items() if v[2]==key and v[0]==7]
        return game.enc(index)
    ack = b'\x4f'+public_name('onMechOrderSaved')+b'\x00'
    got = method(socket,'gotData')[3]
    success = b'\xd0\x4f'+game.enc(classes[socket]['onChangeMechsOrderSuccess'][0])+b'\x00'
    if got.count(ack+success)!=1:
        raise ValueError('Unexpected order acknowledgement')
    # Copy the socket's scoped screensM reference rather than guessing its namespace.
    refs = [b'\x60'+game.enc(i)+b'\x66'+public_name('screenTransitionsManager')
            for i,v in names.items() if v[2]=='screensM']
    manager, = [ref for ref in refs if ref+ack+success in got]
    local = success+dispatch(8,0)+manager+ack+b'\x47'
    guard = manager+b'\x66'+public_name('mechOrderToSave')+b'\xd1\x1a'+len(local).to_bytes(3,'little')
    replace_method(start,end,header,code[:field.p]+guard+local+code[field.p:],rest)
    print("LocalHangar: buttons + local mech order")
    for name,op,argc,ret in [('loadQuestData',9,0,b'\x21\x48'),('claimQuestReward',10,1,b'\x47')]:
        start,end,header,code,rest = method('BMQuestsManager',name)
        replace_method(start,end,header,b'\xd0\x30'+dispatch(op,argc)+ret,b'\x00')
    print("LocalQuests: load + claim")
    # Keep tutorial purchases intact. Select the timed box by tutorial state
    # rather than requiring an online game. No changes to the global game type.
    shop = 'BMShopManager'
    def symbol(i, label):
        if names[i][2] != label:
            raise ValueError("Unexpected shop symbol: "+label)
        return game.enc(i)
    tutorial = b'\x60'+symbol(5518,'tutorialM')+b'\x46'+symbol(8629,'isTutorialActive')+b'\x00'
    start,end,header,code,rest = method(shop,'showItemBoxes')
    test = bytes.fromhex('60852b66ab36600a66e4910114')
    if code.count(test)!=1 or rest!=b'\x00':
        raise ValueError("Unexpected timed box gate")
    gate = tutorial + b'\x02'*(len(test)-len(tutorial)-1)+b'\x11'
    replace_method(start,end,header,dispatch(11,0)+code.replace(test,gate),rest)
    start,end,header,code,rest = method(shop,'tryToBuyGachaMachine')
    if rest!=b'\x00' or not code.startswith(b'\xd0\x30'):
        raise ValueError("Unexpected box purchase method")
    # Pass the machine id and quantity. The remaining arguments are never prices.
    buy = (b'\x60'+game.enc(cls)+b'\x24\x0c\xd0\xd1\x66'+symbol(433,'id')+
           b'\xd2\x4f'+game.enc(cls+2)+b'\x04\x47')
    prefix = tutorial+b'\x11'+len(buy).to_bytes(3,'little')+buy
    replace_method(start,end,header,code[:2]+prefix+code[2:],rest)
    start,end,header,code,rest = method(shop,'tryClaimFreeBox')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(13,0)+b'\x21\x48',b'\x00')
    start,end,header,code,rest=method(shop,'tryToClaimFreeBoost')
    if not code.startswith(b'\xd0\x30') or rest!=b'\x00':raise ValueError('Unclaimed claim path changed')
    # Only the native unclaimed MIX ID; all other boosts retain their original route.
    route=dispatch(51,1)+b'\x47'
    guard=b'\xd1\x25'+game.enc(1000)+game.jump(len(route),0x14)
    replace_method(start,end,header,code[:2]+guard+route+code[2:],rest)
    print("LocalShop: stock + catalog + paid + free + atomic MIX claim")
    # Offline player already has the guest save. Suppress only the automatic
    # world-map registration notice, not the explicit user account screen.
    start,end,header,code,rest=method('BMDataManager','isNeedToSaveProgress')
    if rest!=b'\x00' or not code.startswith(b'\xd0\x30'):
        raise ValueError('Unexpected save progress notice')
    replace_method(start,end,header,b'\xd0\x30\x27\x48',rest)
    # Native saveGuestData used to clear/flush the whole SOL before writing
    # the new snapshot. Keep the existing root fields and flush the new data
    # once; explicit resetGuestSharedObject remains unchanged.
    start,end,header,code,rest=method('BMDataManager','saveGuestData')
    reset=bytes.fromhex('d02cbc3c4fd63a01')
    if code.count(reset)!=1 or names[7510][2]!='resetGuestSharedObject':
        raise ValueError('Unexpected guest clear before save')
    replace_method(start,end,header,code.replace(reset,b'\x02'*len(reset)),rest)
    # Native currency reward animation runs AFTER the saved claim. Preserve
    # its original body for all other rewards, skipping just the prepaid one.
    start,end,header,code,rest=method('BMScreenDisplayReward','addRewardToProfile')
    loot=bytes.fromhex('d066e773d066e97366f0bd01')
    if code.count(loot)<2 or rest!=b'\x00' or names[14823][2]!='_lootData' or names[14825][2]!='_lootSlot' or names[cls+6][2]!='consumeQuestReward':
        raise ValueError('Unexpected native reward animation')
    guard=b'\x60'+game.enc(cls)+b'\xd0'+loot+b'\x46'+game.enc(cls+6)+b'\x02\x12\x01\x00\x00\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    for start,end,body in sorted(edits,reverse=True):
        abc = abc[:start]+body+abc[end:]
    print("LocalBase: menu +",len(actions),"actions")
    names, classes, bodies = game.parse(abc)
    if '--base-only' in sys.argv:
        return abc
    start, end, header = bodies[classes['BMRemoteManager']['initialize'][1]]
    r = game.Reader(abc, start)
    r.many(4)
    length = r.u()
    code = abc[r.p:r.p + length]
    rest = abc[r.p + length:end]
    if code[:2] != b'\xd0\x30' or rest[:1] != b'\x00':
        raise ValueError('Неожиданный BMRemoteManager.initialize')
    call = b'\x60' + game.enc(cls) + b'\x4f' + game.enc(start_name) + b'\x00'
    code = code[:2] + call + code[2:]
    header[0] = max(header[0], 1)
    body = b''.join(map(game.enc, header)) + game.enc(len(code)) + code + rest
    abc = abc[:start] + body + abc[end:]
    game.parse(abc)
    return abc


admin_tags = compile_admin()
if not admin_tags:
    sys.exit('в admin.swf нет DoABC')
path = Path(game.OUT_SWF)
version, head, tags = game.read_swf(str(path))
parts, count = [head], 0
for tag, whole, data in tags:
    if tag == 82:
        at = data.index(b'\0', 4) + 1
        if game.D in game.parse(data[at:])[1]:
            data = data[:at] + hook(data[at:])
            whole = struct.pack('<HI', (82 << 6) | 63, len(data)) + data
            parts.extend(admin_tags)
            count += 1
    parts.append(whole)
if count != 1:
    sys.exit('Expected one game ABC')
body = b''.join(parts)
path.write_bytes(b'CWS' + bytes([version]) + struct.pack('<I', len(body) + 8) + zlib.compress(body, 9))
print('база вшита: 1' if '--base-only' in sys.argv else 'база и админка вшиты: 1')
