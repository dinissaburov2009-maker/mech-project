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
    private static var credited:Dictionary=new Dictionary(true);
    private static function local(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            !dm.raidData.isRaidInProgress()&&!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    // Original chapter box uses a server response whose content was not
    // captured. Until its reward is verified, keep the earned box available
    // and avoid the native permanently waiting/mark-complete server route.
    public static function worldBox(dm:Object,screen:Object,loc:Object):Boolean {
        if(!local(dm)||!screen||!loc||loc.type!=2||[0,1,3].indexOf(int(screen.storyID))<0)return false;
        if(dm.myProfile.ladderWins<loc.onlineWinsRequired)return false; // native wins-required dialog
        Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().screenConfirmation.displayCustomMessage("Chapter reward is not available offline yet. Your progress is unchanged.");
        return true;
    }
    public static function beforeCompletion(dm:Object,story:int,loot:Array):void {
        pending=null;
        if(!local(dm)||!loot||[0,1,3].indexOf(story)<0)return;
        var p:Object=dm.myProfile,slot:int=p.currentMissionSlot;
        if(p.currentStoryID!=story||p.missionID!=slot+1)return;
        var progress:String=p.getCurrentMissionProgress(story);
        if(progress!="c"&&progress!="r")return;
        var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot),mode:int=p.currentMissionMode;
        if(!loc||loc.type!=1||[1,2].indexOf(int(loc.subType))<0||loc.chapterID<1||loc.chapterID>7||mode<0||mode>2)return;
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
        if(id!=MIX&&id!=FORTUNE)return null;
        var q:Array=queue(dm),count:int=0,first:Object=null;
        for each(var row:Object in q)if(row&&row.id==id){count++;if(!first)first=row;}
        if(!first)return null;
        if(count>dm.myProfile.getFreePackageAmount(id))throw Error("Earned campaign package count mismatch");
        if(!(first.cards is Array)||first.cards.length<2||first.cards.length>(id==MIX?3:2))throw Error("Invalid earned campaign cards");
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
        if(id!=FORTUNE||!local(dm))return false;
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
