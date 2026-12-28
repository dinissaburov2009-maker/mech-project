package {
import flash.display.DisplayObject;
import flash.display.Bitmap;
import flash.display.BitmapData;
import flash.display.MovieClip;
import flash.display.Stage;
import flash.display.StageQuality;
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
    // Preserve the native 2x2 non-knockout GlowFilter on CPU. AIR's GPU
    // compositing cannot render display-list filters. Only for the local
    // mobile reveal, realize the SAME complete filter in a bounded bitmap
    // at a conservative bound of the native reveal scale (3 * 1.2;
    // ElasticOut may overshoot 1.1 but its ratio cannot exceed 2),
    // not in a local-scale silhouette that becomes three times too wide.
    // No geometry, palette, timing, item data or other screen is altered.
    public static function outline(clip:Object,rarityColor:uint):Object {
        var wrapper:MovieClip=clip as MovieClip;
        if(!wrapper)return clip;
        var art:DisplayObject, original:Array, source:BitmapData, filtered:BitmapData, image:Bitmap;
        var filterCleared:Boolean=false, committed:Boolean=false, artVisible:Boolean=true;
        try {
            if(!localMobile())return clip;
            var st:Stage=Object(getDefinitionByName("GlobalAccess")).stage as Stage;
            if(!st || !st.wmodeGPU || wrapper.numChildren!=1)return clip;
            art=wrapper.getChildAt(0);artVisible=art.visible;
            if(!artVisible)return clip;
            original=wrapper.filters;
            var glow:GlowFilter=new GlowFilter(rarityColor,1,2,2,10,3,false,false);
            // Some GPU engines ignore filter assignments entirely. If the
            // native filter survives as a property, require exact semantics.
            if(original.length>1)return clip;
            if(original.length==1){
                var nativeGlow:GlowFilter=original[0] as GlowFilter;
                if(!nativeGlow || nativeGlow.color!=glow.color || nativeGlow.alpha!=1 ||
                    nativeGlow.blurX!=2 || nativeGlow.blurY!=2 || nativeGlow.strength!=10 ||
                    nativeGlow.quality!=3 || nativeGlow.inner || nativeGlow.knockout)return clip;
                glow=nativeGlow;
            }
            var bounds:Rectangle=art.getBounds(wrapper);
            if(!isFinite(bounds.x)||!isFinite(bounds.y)||!isFinite(bounds.width)||!isFinite(bounds.height)||
                bounds.width<=0||bounds.height<=0)return clip;
            const density:Number=3.6; // _targetScale=3 × (1+0.1*max ElasticOut ratio 2)
            const pad:int=8; // transparent margin in destination pixels, not reveal-local pixels
            var left:Number=Math.floor(bounds.left*density)-pad, top:Number=Math.floor(bounds.top*density)-pad;
            var width:Number=Math.ceil(bounds.right*density)+pad-left, height:Number=Math.ceil(bounds.bottom*density)+pad-top;
            if(!isFinite(width)||!isFinite(height)||width<1||height<1||width>1024||height>1024||width*height>1048576)return clip;
            source=new BitmapData(int(width),int(height),true,0);
            filtered=new BitmapData(int(width),int(height),true,0);
            wrapper.filters=[];filterCleared=true;
            // Draw the live artwork without the unsupported wrapper filter;
            // children retain native matrix and power/manual paint.
            source.drawWithQuality(wrapper,new Matrix(density,0,0,density,-left,-top),null,null,null,true,StageQuality.BEST);
            var before:Rectangle=source.getColorBoundsRect(0xff000000,0,false);
            if(before.isEmpty())return clip;
            filtered.applyFilter(source,source.rect,new Point(),glow);
            var after:Rectangle=filtered.getColorBoundsRect(0xff000000,0,false);
            if(after.isEmpty() || !after.containsRect(before) || after.equals(before))return clip;
            image=new Bitmap(filtered,"auto",true);
            image.scaleX=image.scaleY=1/density;
            image.x=left/density;image.y=top/density;
            wrapper.addChild(image);
            art.visible=false;
            committed=true;
            // Native timeline still targets the very same MovieClip wrapper.
        } catch(e:Error) { /* restore native renderer on any unsupported path */ }
        finally {
            if(source)source.dispose();
            if(!committed){
                if(image && image.parent==wrapper)wrapper.removeChild(image);
                if(art)art.visible=artVisible;
                if(filterCleared)wrapper.filters=original;
                if(filtered)filtered.dispose();
            }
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
