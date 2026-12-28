package {
import flash.utils.getDefinitionByName;
import flash.utils.Dictionary;

// Native campaign payout adapter. Exact original core eligibility;
// user-approved approximate progression for hidden rates, never server odds.
public class LocalCampaignLoot {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const MIX:int=1000;
    private static const FORTUNE:int=701;
    private static const OD5_RATE:Number=234/557;
    private static const FIRST_BOSS_POWER_UNIT:int=11711; // original Epic Power Unit L1
    // Evidence-calibrated design (not hidden original server weights). Keep
    // normal repeat rewards useful from early chapters, increase gradually.
    public static function mixRate(story:int,chapter:int,mode:int,mission:int,main:Boolean):Number {
        if(story==0&&chapter==7&&main&&mission==5)return OD5_RATE;
        return Math.min(0.50,0.26+0.025*(chapter-1)+0.02*mode+(story==3?0.04:story==1?0.02:0));
    }
    public static function fortuneRate(story:int,chapter:int,mode:int):Number {
        if(story==0&&chapter==7&&mode==2)return 0.10; // 2022 approx12%, 2024 approx1/12
        if(story==1&&chapter==7&&mode==1)return 0.09; // existing 2022 estimate
        if(story==0&&chapter==1&&mode==0)return 0.09; // 2023 8–10% player estimate
        return Math.min(0.13,0.06+0.005*(chapter-1)+0.01*mode+(story==3?0.02:story==1?0.01:0));
    }
    private static var pending:Object;
    private static var pendingLevelXP:Object;
    private static var credited:Dictionary=new Dictionary(true);
    private static function local(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            !dm.raidData.isRaidInProgress()&&!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    // Refuel only on an earned post-tutorial XP crossing. Native
    // BMLevelUpManager.applyLevelUpData refills effective fuel by default;
    // do not invent the unavailable original per-level rewards. Existing
    // profile mismatches, capped levels and ADMIN changes never qualify.
    public static function refillForEarnedXP(dm:Object,oldXP:Number,oldLevel:int):Boolean {
        if(!local(dm)||oldLevel<3||!isFinite(oldXP)||oldXP<0)return false;
        var p:Object=dm.myProfile,newXP:Number=Number(p.XP);
        if(!isFinite(newXP)||newXP<=oldXP||int(dm.getLevelForXp(int(oldXP),1))!=oldLevel||
            int(dm.getLevelForXp(int(newXP),oldLevel))<=oldLevel)return false;
        var cap:int=int(dm.battleCreditsManager.battleCreditsMax),fuel:int=int(p.battleCredits);
        if(cap<=0||fuel<0||fuel>=cap)return false;
        // Native cap includes the player's Arena fuel perk. Its refill setter
        // changes fuel only (no clock reset); preserve the prior timer.
        try{dm.battleCreditsManager.setBattleCreditsToMax();}
        catch(e:Error){p.battleCredits=fuel;return false;}
        return int(p.battleCredits)==cap;
    }
    // Native map gates/box IDs are preserved. Unobserved contents use the
    // same local Premium pools; old "mythicalCards" is conservatively
    // interpreted as legendary-start gear that can be transformed later.
    public static function worldBox(dm:Object,screen:Object,loc:Object):Boolean {
        LocalBase.status="Chapter: entry";
        if(!local(dm)||!screen||!loc||loc.type!=2||[0,1,3].indexOf(int(screen.storyID))<0){LocalBase.status="Chapter: not local";return false;}
        // Original gate reads ladderWins. Offline Arena keeps lifetime wins
        // in its durable local ledger, not the native online profile field.
        var ledger:Object=dm.guestSharedObject.data.mechLocalArena;
        if(ledger&&isFinite(Number(ledger.wins))&&Number(ledger.wins)>=0)
            dm.myProfile.ladderWins=Math.max(dm.myProfile.ladderWins,Math.min(2000000000,Math.floor(Number(ledger.wins))));
        if(dm.myProfile.ladderWins<loc.onlineWinsRequired){LocalBase.status="Chapter: wins gate "+dm.myProfile.ladderWins+"/"+loc.onlineWinsRequired;return false;} // native wins-required dialog
        var p:Object=dm.myProfile,story:int=int(screen.storyID),slot:int=int(loc.locationID),chapter:int=int(loc.chapterID);
        var screens:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
        var map:Array=p.getNormalMapProgress(story),highest:int=dm.singlePlayerM.getHighestPlayableMissionSlot(story,0);
        if(int(loc.storyID)!=story||slot<0||dm.singlePlayerM.getSpecificMissionDB(story,slot)!==loc||chapter<1||chapter>7||
            (map[slot]!=null&&map[slot]!="x")||
            (slot>highest&&!(dm.singlePlayerM.didCompleteCampaign(story,0)&&slot==map.length&&slot==highest+1))){LocalBase.status="Chapter: invalid marker "+story+":"+slot+" high="+highest+" flag="+map[slot];return true;}
        var id:int=chapter<=2?5:chapter<=5?6:9,count:int=id==5?5:id==6?1:chapter-5;
        if((id==9?int(loc.mythicalCards)!=count:int(loc.itemBoxID)!=id)||!dm.getGacheMachine(id)){
            screens.screenConfirmation.displayCustomMessage("Chapter reward unavailable. Your progress is unchanged.");return true;
        }
        LocalBase.status="Chapter: draw "+story+":"+slot+" #"+id;
        var cards:Array=[];
        for(var i:int=0;i<count;i++)cards.push(OfflineCatalog.chapterRewardPick(id,Math.random(),Math.random(),Math.random()));
        var root:Object=dm.guestSharedObject.data,oldQueue:*=root.mechCampaignBoxQueue,oldPackages:Array=p.freePackages.concat();
        var oldLength:int=map.length,oldFlag:*=map[slot];
        var q:Array=queue(dm).concat();
        q.push({id:id,cards:cards,chapter:chapter,chapterStory:story,chapterSlot:slot});
        try {
            map[slot]="v";root.mechCampaignBoxQueue=q;p.freePackages.push(id);
            dm.saveGuestData("local campaign chapter reward");
            var key:String=story==0?"mapProgress":story==1?"mapProgress1Normal":"mapProgress3Normal";
            var rawFlags:*=root.profile[key];
            var savedFlag:String=rawFlags is Array?String(rawFlags[slot]):String(rawFlags).charAt(slot);
            if(dm.guestSharedObject.flush()!="flushed"||savedFlag!="v"||root.profile.freePackages!=p.getFreePackagesString())throw Error("Chapter reward storage unavailable");
        } catch(e:Error) {
            map.length=oldLength;if(slot<oldLength)map[slot]=oldFlag;
            p.freePackages=oldPackages;
            if(oldQueue===undefined)delete root.mechCampaignBoxQueue;else root.mechCampaignBoxQueue=oldQueue;
            dm.saveGuestData("local campaign chapter rollback");
            LocalBase.status="Chapter rollback: "+e.message;
            screens.screenConfirmation.displayCustomMessage("Chapter reward unavailable. Your progress is unchanged.");return true;
        }
        // Open through the established atomic Unclaimed transaction. Do
        // not re-enter the world-map refresh from its own click handler;
        // the native caller hides the consumed marker after the saved flag.
        LocalBase.status="Chapter: saved "+story+":"+slot;
        MechAdmin.localCampaignOpenChapterBox(id);
        return true;
    }
    public static function beforeCompletion(dm:Object,story:int,loot:Array):void {
        pending=null;pendingLevelXP=null;LocalTitanTicketBridge.clearMark();
        if(!local(dm)||!loot||[0,1,3].indexOf(story)<0)return;
        var p:Object=dm.myProfile,slot:int=p.currentMissionSlot;
        if(p.currentStoryID!=story||p.missionID!=slot+1)return;
        var progress:String=p.getCurrentMissionProgress(story);
        if(progress!="c"&&progress!="r")return;
        var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot),mode:int=p.currentMissionMode;
        if(!loc||loc.type!=1||[1,2].indexOf(int(loc.subType))<0||loc.chapterID<1||loc.chapterID>7||mode<0||mode>2)return;
        // Independent of whether this particular mission earns a box. The
        // native payout increments XP before setPrizes and syncs level/save
        // afterwards. This one-use marker binds the XP delta to that payout.
        pendingLevelXP={profile:p,story:story,slot:slot,xp:Number(p.XP),level:int(p.level)};
        // 0/1 box availability is taken from the captured core mission table.
        if(MechAdmin.campaignValue(8,story,loc.campaignID,mode)!=1)return;
        var boss:Boolean=loc.isBossMission(),firstBoss:Boolean=boss&&progress=="c";
        var id:int=0,mix:Number=mixRate(story,loc.chapterID,mode,loc.displayNumber,loc.mainPath),roll:Number=Math.random();
        if(firstBoss)id=FORTUNE; // reported first-clear Fortune/epic kit; local rule
        else if(boss&&roll<fortuneRate(story,loc.chapterID,mode))id=FORTUNE;
        else if(roll<mix)id=MIX;
        if(!id||(id==FORTUNE&&!dm.getGacheMachine(id)))return;
        var cards:Array=[],count:int=id==MIX?(Math.random()<0.5?2:3):2;
        if(firstBoss){
            // Exactly one native Epic Power Unit, supported by community
            // first-boss prize reports; its placement/content is reconstructed.
            if(!dm.itemsDB[FIRST_BOSS_POWER_UNIT])return;
            cards.push(FIRST_BOSS_POWER_UNIT);
        }
        while(cards.length<count)cards.push(id==MIX?OfflineCatalog.campaignMixPick(Math.random(),Math.random()):OfflineCatalog.campaignFortunePick(Math.random(),Math.random()));
        pending={id:id,cards:cards,firstBoss:firstBoss};
        loot.push({type:"freeBox",boostID:id});
    }
    // The native missionCompletedSuccess saves once after setPrizes. Keep
    // the earned queue with that same progress/currency snapshot; the later
    // animation is only presentation. Preselect cards so reopening the app
    // or an inventory-full failure cannot reroll the earned box.
    public static function stage(dm:Object,reward:Object):void {
        var mark:Object=pendingLevelXP;pendingLevelXP=null;
        if(mark&&local(dm)&&reward&&dm.myProfile===mark.profile&&reward.xp>0){
            var p:Object=dm.myProfile;
            if(p.currentStoryID==mark.story&&p.currentMissionSlot==mark.slot&&p.missionID==mark.slot+1&&
                p.getCurrentMissionProgress(mark.story)=="v"&&Number(p.XP)-Number(mark.xp)==Number(reward.xp)){
                LocalTitanTicketBridge.stageWin(dm,mark,reward);
                refillForEarnedXP(dm,Number(mark.xp),int(mark.level));
                LocalLevelRewards.stage(dm,Number(mark.xp),int(mark.level));
            }
        }
        if(!pending)return;
        var earned:Object=pending;pending=null;
        if(!local(dm)||!reward||reward.boxes.length!=1||int(reward.boxes[0])!=earned.id||credited[reward])return;
        var root:Object=dm.guestSharedObject.data;
        var q:Array=root.mechCampaignBoxQueue is Array?root.mechCampaignBoxQueue.concat():[];
        q.push(earned);
        root.mechCampaignBoxQueue=q;
        dm.myProfile.freePackages.push(earned.id);
        credited[reward]=true;
    }
    public static function addVisualPackages(dm:Object,reward:Object):void {
        if(!credited[reward])dm.myProfile.addFreePackages(reward.boxes);
    }
    public static function queue(dm:Object):Array {
        var q:*=dm.guestSharedObject.data.mechCampaignBoxQueue;
        return q is Array?q:[];
    }
    public static function cards(dm:Object,id:int):Array {
        if([MIX,FORTUNE,5,6,9].indexOf(id)<0)return null;
        var q:Array=queue(dm),count:int=0,first:Object=null;
        for each(var row:Object in q)if(row&&row.id==id){count++;if(!first)first=row;}
        if(!first)return null;
        if(count>dm.myProfile.getFreePackageAmount(id))throw Error("Earned campaign package count mismatch");
        if(!(first.cards is Array))throw Error("Invalid earned campaign cards");
        if([5,6,9].indexOf(id)>=0){
            var chapter:int=int(first.chapter),story:int=int(first.chapterStory),slot:int=int(first.chapterSlot);
            var countCards:int=id==5?5:id==6?1:chapter-5;
            if([0,1,3].indexOf(story)<0||slot<0||chapter<1||chapter>7||id!=(chapter<=2?5:chapter<=5?6:9)||first.cards.length!=countCards||
                dm.myProfile.getNormalMapProgress(story)[slot]!="v")throw Error("Invalid earned chapter box");
            var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot);
            if(!loc||loc.type!=2||loc.chapterID!=chapter)throw Error("Invalid earned chapter marker");
            for each(var chapterCard:int in first.cards) {
                if(!OfflineCatalog.chapterRewardContains(chapterCard,id==9))throw Error("Invalid earned chapter item");
            }
            return first.cards.concat();
        }
        if(first.cards.length<2||first.cards.length>(id==MIX?3:2))throw Error("Invalid earned campaign cards");
        var firstBoss:Boolean=first.firstBoss===true;
        if(firstBoss&&(id!=FORTUNE||first.cards.length!=2||int(first.cards[0])!=FIRST_BOSS_POWER_UNIT))throw Error("Invalid first-boss reward");
        for(var i:int=0;i<first.cards.length;i++){
            var card:int=int(first.cards[i]);
            if(firstBoss&&i==0)continue; // only this exact original L1 power kit
            if(id==MIX?!OfflineCatalog.campaignMixContains(card):!OfflineCatalog.campaignFortuneContains(card))throw Error("Invalid earned campaign item");
        }
        return first.cards.concat();
    }
    public static function claimable(dm:Object,id:int):Boolean {
        if([FORTUNE,5,6,9].indexOf(id)<0||!local(dm))return false;
        // Route only a locally issued Fortune package. A noncampaign
        // Fortune, daily or premium pack retains its original path.
        for each(var row:Object in queue(dm))if(row&&row.id==id)return true;
        return false;
    }
    public static function consume(dm:Object,id:int):void {
        var root:Object=dm.guestSharedObject.data,q:Array=queue(dm).concat();
        for(var i:int=0;i<q.length;i++)if(q[i]&&q[i].id==id){q.splice(i,1);root.mechCampaignBoxQueue=q;return;}
        throw Error("Missing earned campaign box");
    }
}
}
