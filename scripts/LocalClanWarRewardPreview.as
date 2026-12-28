// Independent stock War reward preview, no award/claim, no online rank.
// Exact original client mapping and floor-then-double; default tier is
// supplied explicitly by a local matchup owner, never inferred from rank.
package {
public class LocalClanWarRewardPreview {
    private static const TIERS:Array=["D","C","B","A","S","S+"];
    private static const MAX_PERSONAL:Number=18000000;
    private static function scoreOK(n:*):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=0&&n<=MAX_PERSONAL;
    }
    public static function make(personal:*,tier:*,joined:Boolean,active:Boolean):Object {
        if(!joined||!active||!scoreOK(personal)||!(tier is String))return null;
        var k:int=TIERS.indexOf(tier);
        if(k<0||k>=5)return null; // S+ is win result, not a local base tier.
        var defaultCoins:Number=Math.floor(personal*0.002);
        return {scope:"local-clan-war-v1",provenance:"local-preview",claimable:false,personal:personal,
            defaultBox:900+k,winBox:901+k,defaultTier:TIERS[k],winTier:TIERS[k+1],
            defaultCoins:defaultCoins,winCoins:2*defaultCoins};
    }
    // Use existing stock MC fields/frames, but no original initialization,
    // event registration, claim callback, economy mutation or socket. The
    // exact current original server prize tier is not available offline.
    public static function show(widget:Object,personal:*,tier:*,joined:Boolean,active:Boolean):Boolean {
        if(!widget)return false;
        try{
            widget.visible=false;
            var p:Object=make(personal,tier,joined,active);
            if(!p||!widget.txtRewardTitle1||!widget.txtRewardTitle2||!widget.txtClanCoins1||!widget.txtClanCoins2||
                !widget.mcBoxes1||!widget.mcBoxes2)return false;
            widget.mouseEnabled=false;widget.mouseChildren=false;
            widget.txtRewardTitle1.text="LOCAL PREVIEW";
            widget.txtRewardTitle2.text="IF WIN (LOCAL)";
            widget.txtClanCoins1.text=String(p.defaultCoins);widget.txtClanCoins2.text=String(p.winCoins);
            widget.mcBoxes1.gotoAndStop("box"+p.defaultBox);widget.mcBoxes2.gotoAndStop("box"+p.winBox);
            widget.visible=true;return true;
        }catch(e:Error){try{widget.visible=false;}catch(ignored:Error){}return false;}
        return false;
    }
}
}
