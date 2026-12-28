// Source-only review bridge. This class has no native registration or setter.
// A synthetic candidate-preview ticket is never an active Raid session ticket.
package {
public class LocalRaidCandidateOpponentPreview {
    private static function need(test:Boolean,msg:String):void {if(!test)throw Error(msg);}
    public static function inventory(c:Object,itemsDB:Object,mapCodes:Object,expectedKey:String,occupiedIDs:Object,
                                     dm:Object,ticket:Object,position:int,type:String):Object {
        var review:Object=LocalRaidVisualCandidateDraft.preview(c,itemsDB,mapCodes,expectedKey,occupiedIDs);
        var plan:Object=review.plan;
        need(review.activatable===false&&plan.activatable===false&&plan.captureEquivalent===false,
            "Only detached local candidate preview is allowed");
        need(dm&&dm.itemsDB===itemsDB&&ticket&&ticket.scope==="visual-candidate-preview"&&
            ticket.mapKey===plan.key&&ticket.tier===plan.tier&&ticket.week===0,
            "Foreign or non-preview candidate ticket");
        // Existing exact native draft uses the proven scratch inventory path.
        // It returns a fallback multiplier without mutating dm. Preserve this
        // function and all capture behavior; return the candidate hypothesis
        // only in our detached review object, not computerDifficultyMultiplier.
        var native:Object=LocalRaidNativeDraft.inventoryForActiveEncounter(dm,plan,ticket,position,type);
        need(native&&native.multiplier===1&&native.missionID===ticket.missionID&&native.position===position&&native.type===type,
             "Unexpected native scratch inventory draft");
        return {activatable:false,previewOnly:true,claimable:false,revision:expectedKey,recordID:plan.recordID,
            inventory:native.inventory,nextID:native.nextID,position:native.position,type:native.type,
            missionID:native.missionID,multiplier:review.multiplier,multiplierEvidence:"hypothesis",
            weaponIdentity:"unverified"};
    }
}
}
