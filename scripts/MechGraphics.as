package {
import flash.display.StageQuality;
import flash.net.SharedObject;

// Only persist the native quality control on the local offline installation.
// No rendering, bitmap caching, custom scaling or replacement graphics.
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
}
}
