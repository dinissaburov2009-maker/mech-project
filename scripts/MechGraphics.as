package {
import flash.display.StageQuality;
import flash.display.DisplayObject;
import flash.display.Bitmap;
import flash.geom.Matrix;
import flash.net.SharedObject;

// Persist the native setting and let HIGH apply to thumbnails only.
// No custom resolution multiplier, replacement graphics or mech changes.
public class MechGraphics {
    private static var loaded:Boolean;
    private static var selected:int=-1;
    private static var disk:SharedObject;
    private static var lastStage:Object;

    private static function load():void {
        if (loaded) return;
        loaded=true;
        try {
            disk=SharedObject.getLocal("mechOfflineGraphics1");
            if (disk.data.hasOwnProperty("quality")) {
                var q:int=int(disk.data.quality);
                if (q>=0 && q<=2) selected=q;
            }
        } catch (e:Error) { trace("Offline quality read",e.message); }
    }

    public static function apply(st:Object):void {
        if (!st || lastStage===st) return;
        load();
        // Preserve the original startup quality until the player chooses.
        if (selected>=0) st.quality=[StageQuality.LOW,StageQuality.MEDIUM,StageQuality.HIGH][selected];
        lastStage=st;
    }

    public static function save(st:Object):void {
        if (!st) return;
        load();
        var value:String=String(st.quality).toLowerCase();
        selected=value=="low"?0:value=="medium"?1:2;
        try {
            if (disk) { disk.data.quality=selected; disk.flush(); }
        } catch (e:Error) { trace("Offline quality save",e.message); }
    }
    private static function high(st:Object):Boolean {
        if (!st) return false;
        var q:String=String(st.quality).toLowerCase();
        return q=="high" || q=="best";
    }

    // The AIR identity cache matrix fixes the bitmap at the unscaled asset
    // resolution. At HIGH, let the native cache follow the displayed icon
    // size instead. Keep cacheAsBitmap itself enabled, never scale the art.
    // Called only for positive-size BMItem thumbnails, not full-size mechs.
    public static function prepareIcon(value:Object, st:Object):void {
        if (!high(st) || !(value is DisplayObject)) return;
        try {
            if (value.hasOwnProperty("loading") && value.loading) return;
            var part:DisplayObject=value as DisplayObject;
            if (!part.cacheAsBitmap) return;
            var m:Matrix=Object(part)["cacheAsBitmapMatrix"] as Matrix;
            if (m && m.a==1 && m.d==1 && m.b==0 && m.c==0 && m.tx==0 && m.ty==0) {
                Object(part)["cacheAsBitmapMatrix"]=null;
                part.cacheAsBitmap=true;
            }
        } catch (e:Error) { trace("Offline icon cache",e.message); }
    }

    public static function smoothIcon(value:Object, st:Object):void {
        if (high(st) && value is Bitmap) Bitmap(value).smoothing=true;
    }
}
}
