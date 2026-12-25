package {
import flash.display.StageQuality;
import flash.utils.getDefinitionByName;
import flash.net.SharedObject;

// Native rendering only. Persist the original visual options for offline guest.
public class MechGraphics {
    private static var loaded:Boolean;
    private static var selected:int=-1;
    private static var disk:SharedObject;
    public static function diagnostic():String {return " native gfx";}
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
        if (!st) return;
        load();
        // Preserve the original startup quality until the player chooses.
        if (selected>=0) {
            var q:String=[StageQuality.LOW,StageQuality.MEDIUM,StageQuality.HIGH][selected];
            if (String(st.quality).toLowerCase()!=q.toLowerCase()) st.quality=q;
        }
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
    // The original preferences screen sets these native fields immediately,
    // then tries to save through a server. Keep just visual preferences local.
    public static function savePreference(key:String):void {
        if(key!="breathing" && key!="particles")return;
        load();
        try {
            var dm:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMDataManager")).getInstance();
            if(!disk||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)return;
            var value:int=int(dm.myProfile.getSetting(key));
            if(value<0||value>(key=="breathing"?1:3))return;
            disk.data[key]=value;disk.flush();
        }catch(e:Error){trace("Local visual setting save",e.message);}
    }
    public static function applyPreferences(dm:Object):void {
        load();
        try {
            if(!disk||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)return;
            for each(var key:String in ["breathing","particles"]) {
                if(!disk.data.hasOwnProperty(key))continue;
                var value:int=int(disk.data[key]);
                if(value<0||value>(key=="breathing"?1:3))continue;
                dm.myProfile.setSetting(key,value);
                if(key=="breathing")dm.breathingEffect=value==1;
                else {dm.movieClipParticleEffectsLevel=value;dm.movieClipParticleEffects=value>0;dm.refreshMovieClipParticlesRatio();}
            }
        }catch(e:Error){trace("Local visual setting restore",e.message);}
    }
}
}
