package {
import flash.net.SharedObject;
import flash.utils.getDefinitionByName;

// ORIGINAL MOBILE comparison-only. Preserve native renderer and quality
// behavior without reading/writing existing saved quality preferences.
public class MechGraphics {
    private static var loaded:Boolean;
    private static var disk:SharedObject;
    private static function load():void {
        if(loaded)return;loaded=true;
        try{disk=SharedObject.getLocal("mechOfflineGraphics1");}catch(e:Error){trace("Local visual setting read",e.message);}
    }
    public static function diagnostic(st:Object):String {
        return " • ORIGINAL MOBILE • render "+(st?String(st.quality).toUpperCase():"?");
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
