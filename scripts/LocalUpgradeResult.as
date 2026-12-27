package {
import flash.display.DisplayObject;
import flash.events.MouseEvent;
import flash.geom.Rectangle;
import flash.utils.getDefinitionByName;

// Native completion screens are missing from AIR's manual mobile target list.
// Route a local guest's actual tap exclusively to the completed modal and
// invoke its original guarded backClicked(). No upgrade transaction is repeated.
public class LocalUpgradeResult {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static function localMobile():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.runAsMobile;
    }
    // Retain the exported method slot for bytecode compatibility. The
    // transform screen no longer calls it; original native GlowFilter owns
    // the whole outline and reveal, without a second raster contour.
    public static function outline(clip:Object):Object { return clip; }
    public static function target(sm:Object):Array {
        if(!localMobile())return null;
        var C:Object=getDefinitionByName(PKG+"BMScreensManager");
        // Preserve priority of real confirmation/black-screen/other modal overlays.
        for each(var name:String in ["SCR_DEBUGGER","SCR_RECONNECTING","SCR_SUPPORT_TICKET",
            "SCR_LOST_CONNECTION","SCR_LOAD_EXTERNAL_LIBRARY","SCR_CONFIRMATION",
            "SCR_SELECT_ACCOUNT","SCR_YES_NO_POPUP","SCR_EQUIP_BETTER_ITEM_RECOMMENDATION",
            "SCR_BOOST_ITEM_RECOMMENDATION","SCR_INVENTORY_FULL","SCR_UNCLAIMED_BOXES",
            "SCR_POPUP","SCR_WEB_VIEW","SCR_WATCH_REWARDED_VIDEO"]) {
            if(C.hasOwnProperty(name) && sm.isScreenOpened(C[name]))return null;
        }
        if(sm.isScreenOpened(C.SCR_HANGER_TRANSFORM_COMPLETE))return [C.SCR_HANGER_TRANSFORM_COMPLETE];
        if(sm.isScreenOpened(C.SCR_HANGER_BOOST_COMPLETE))return [C.SCR_HANGER_BOOST_COMPLETE];
        return null;
    }
    public static function click(sm:Object,event:MouseEvent):Boolean {
        var targets:Array=target(sm);
        if(!targets)return false;
        // Consume an existing native click-through guard without touching the result.
        if(sm.disableNextClickForMobile) {sm.disableNextClickForMobile=false;return true;}
        if(sm.screenBlack.isActive())return true;
        var modal:Object=sm[targets[0]];
        if(!modal || !modal.parent || !modal.isInteractive)return true;
        var b:Object=modal.btnOK;
        var btn:DisplayObject=b as DisplayObject;
        if(!btn || !btn.stage || !btn.visible || !b.isEnabled())return true;
        var bounds:Rectangle=btn.getBounds(btn.stage);
        if(!bounds.contains(event.stageX,event.stageY))return true;
        // This is the native callback: it independently checks committed upgrade
        // and inactive result animation. The screen remove guard prevents double
        // routing if the direct button listener already got the tap.
        event.stopImmediatePropagation();
        modal.backClicked();
        // This event was consumed by us, rather than bubbling from the native
        // button; do not swallow the user's next unrelated tap.
        sm.disableNextClickForMobile=false;
        return true;
    }
}
}
