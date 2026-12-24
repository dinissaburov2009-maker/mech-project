package {
import flash.display.DisplayObject;
import flash.display.StageQuality;
import flash.geom.Matrix;
import flash.geom.Rectangle;
import flash.net.SharedObject;

// APK-only local preference. High is the original profile default; users
// can lower it on slower hardware. Never substitute or upscale source art.
public class MechGraphics {
    private static var loaded:Boolean;
    private static var selected:int=2;
    private static var disk:SharedObject;
    private static var lastStage:Object;

    public static function level():int {
        if (!loaded) {
            loaded=true;
            try {
                disk=SharedObject.getLocal("mechOfflineGraphics1");
                if (disk.data.hasOwnProperty("quality")) {
                    var q:int=int(disk.data.quality);
                    if (q>=0 && q<=2) selected=q;
                }
            } catch (e:Error) {}
        }
        return selected;
    }
    public static function title():String {
        return ["Эконом","Среднее","HD 2x"][level()];
    }
    public static function apply(st:Object):void {
        if (!st || lastStage===st) return;
        st.quality=[StageQuality.LOW,StageQuality.MEDIUM,StageQuality.HIGH][level()];
        lastStage=st;
    }
    public static function cycle(st:Object):void {
        selected=(level()+1)%3;
        lastStage=null;
        apply(st);
        if (disk) {
            disk.data.quality=selected;
            disk.flush();
        }
    }

    // Only the actual mech part loaded by BMMechView, not every UI asset.
    // Keep the original MovieClip, animation and transform. Render its
    // existing bitmap cache at 2x if it uses an identity cache matrix.
    // Limit memory, leave unusual matrices / explicitly uncached clips alone.
    public static function prepare(value:Object):void {
        if (level()!=2 || !(value is DisplayObject)) return;
        try {
            if (value.hasOwnProperty("loading") && value.loading) return;
            var part:DisplayObject=value as DisplayObject;
            if (!part.cacheAsBitmap) return;
            var old:Matrix=Object(part)["cacheAsBitmapMatrix"] as Matrix;
            if (old && (old.a!=1 || old.d!=1 || old.b!=0 || old.c!=0 || old.tx!=0 || old.ty!=0)) return;
            var bounds:Rectangle=part.getBounds(part);
            var w:Number=Math.ceil(bounds.width*2), h:Number=Math.ceil(bounds.height*2);
            if (!(w>0 && h>0 && w<=1024 && h<=1024 && w*h<=1048576)) return;
            Object(part)["cacheAsBitmapMatrix"]=new Matrix(2,0,0,2,0,0);
        } catch (e:Error) { trace("Mech HD cache",e.message); }
    }
}
}
