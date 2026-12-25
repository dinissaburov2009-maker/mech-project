package {
import flash.utils.getDefinitionByName;
import flash.utils.Dictionary;

// Native campaign payout adapter. Rates are measured community estimates,
// never presumed to be exact server constants. Unknown stages stay unknown.
public class LocalCampaignLoot {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const MIX:int=1000;
    private static const OD5_RATE:Number=234/557;
    private static var pending:Array;
    private static var credited:Dictionary=new Dictionary(true);
    private static function local(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            !dm.raidData.isRaidInProgress()&&!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    public static function beforeCompletion(dm:Object,story:int,loot:Array):void {
        pending=null;
        if(!local(dm)||!loot||story!=0)return;
        var p:Object=dm.myProfile,slot:int=p.currentMissionSlot;
        if(p.currentStoryID!=story||p.missionID!=slot+1)return;
        var progress:String=p.getCurrentMissionProgress(story);
        if(progress!="c"&&progress!="r")return;
        var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot);
        // Sample was OD5, difficulty unspecified; use only this mission.
        if(!loc||loc.type!=1||loc.subType!=1||!loc.mainPath||loc.chapterID!=7||loc.displayNumber!=5)return;
        if(Math.random()>=OD5_RATE)return;
        var cards:Array=[],count:int=Math.random()<0.5?2:3;
        for(var i:int=0;i<count;i++)cards.push(OfflineCatalog.campaignMixPick(Math.random(),Math.random()));
        pending=cards;
        loot.push({type:"freeBox",boostID:MIX});
    }
    // The native missionCompletedSuccess saves once after setPrizes. Keep
    // the earned queue with that same progress/currency snapshot; the later
    // animation is only presentation. Preselect cards so reopening the app
    // or an inventory-full failure cannot reroll the earned box.
    public static function stage(dm:Object,reward:Object):void {
        if(!pending)return;
        var cards:Array=pending;pending=null;
        if(!local(dm)||!reward||reward.boxes.length!=1||int(reward.boxes[0])!=MIX||credited[reward])return;
        var root:Object=dm.guestSharedObject.data;
        var q:Array=root.mechCampaignBoxQueue is Array?root.mechCampaignBoxQueue.concat():[];
        q.push({id:MIX,cards:cards});
        root.mechCampaignBoxQueue=q;
        dm.myProfile.freePackages.push(MIX);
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
        if(id!=MIX)return null;
        for each(var row:Object in queue(dm)){
            if(row&&row.id==id&&row.cards is Array&&row.cards.length>=2&&row.cards.length<=3){
                for each(var card:int in row.cards)if(!OfflineCatalog.campaignMixContains(card))return null;
                return row.cards.concat();
            }
        }
        return null;
    }
    public static function consume(dm:Object,id:int):void {
        var root:Object=dm.guestSharedObject.data,q:Array=queue(dm).concat();
        for(var i:int=0;i<q.length;i++)if(q[i]&&q[i].id==id){q.splice(i,1);root.mechCampaignBoxQueue=q;return;}
        throw Error("Missing earned campaign box");
    }
}
}
