package {
import flash.display.DisplayObject;
import flash.display.MovieClip;
import flash.display.Bitmap;
import flash.display.BitmapData;
import flash.filters.GlowFilter;
import flash.geom.Matrix;
import flash.geom.Point;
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
    // AIR native display filters are absent in the observed local mobile reveal.
    // CPU-rasterize only the existing native rarity glow, retaining the actual
    // item art, tier palette, tint animation and orange rays. This is called
    // only by the two item constructions in the Transform/Ascend result.
    public static function outline(clip:Object):Object {
        if(!localMobile())return clip;
        var wrapper:MovieClip=clip as MovieClip;
        if(!wrapper||wrapper.numChildren!=1)return clip;
        var filters:Array=wrapper.filters;
        if(filters.length!=1||!(filters[0] is GlowFilter))return clip;
        var glow:GlowFilter=filters[0] as GlowFilter;
        var content:DisplayObject=wrapper.getChildAt(0);
        var bounds:Rectangle=content.getBounds(wrapper);
        var source:BitmapData=null,result:BitmapData=null;
        var bitmap:Bitmap=null;
        try {
            // High-resolution alpha preserves the fine native contour; the
            // original vector artwork stays live above this baked outline.
            const scale:Number=2;
            const padding:Number=8;
            var x:Number=Math.floor(bounds.left)-padding;
            var y:Number=Math.floor(bounds.top)-padding;
            var width:Number=Math.ceil((bounds.right-x+padding)*scale);
            var height:Number=Math.ceil((bounds.bottom-y+padding)*scale);
            if(!isFinite(width)||!isFinite(height)||width<1||height<1||width>1024||height>1024)return clip;
            source=new BitmapData(width,height,true,0);
            var matrix:Matrix=content.transform.matrix.clone();
            matrix.translate(-x,-y);matrix.scale(scale,scale);
            source.draw(content,matrix,content.transform.colorTransform,null,null,true);
            result=new BitmapData(width,height,true,0);
            var nativeGlow:GlowFilter=glow.clone() as GlowFilter;
            nativeGlow.blurX*=scale;nativeGlow.blurY*=scale;
            // Knockout gives the contour only. Composite original live image
            // above it, producing the exact intended non-knockout native glow.
            nativeGlow.knockout=true;
            result.applyFilter(source,source.rect,new Point(),nativeGlow);
            if(result.getColorBoundsRect(0xff000000,0,false).isEmpty())throw new Error("Empty native contour");
            bitmap=new Bitmap(result,"auto",true);
            bitmap.x=x;bitmap.y=y;bitmap.scaleX=bitmap.scaleY=1/scale;
            wrapper.addChildAt(bitmap,0);
            wrapper.filters=[];
            result=null; // ownership transferred to bitmap
        } catch(e:Error) {
            if(bitmap&&bitmap.parent==wrapper)wrapper.removeChild(bitmap);
            wrapper.filters=filters; // exact native visual fallback
        } finally {
            if(source)source.dispose();if(result)result.dispose();
        }
        return clip;
    }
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
