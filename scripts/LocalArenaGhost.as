package {
public class LocalArenaGhost {
    private static const SLOTS:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4",
        "topWeapon1","topWeapon2","drone","teleport","charge","harpoon",
        "module1","module2","module3","module4","module5","module6","module7","module8"];
    // Export only voluntarily selected equipment, as a ghost operated by a bot.
    // No user ID, currencies, credentials, history, progression or account data.
    public static function exportMech(dm:Object,mechNo:int,nick:String):String {
        return selectedMech(dm,mechNo,nick,false);
    }
    // Private local Arena mirror only: never expose custom admin equipment to
    // external ghost export/import, or hand the custom item to the opposing bot.
    public static function localMirror(dm:Object,mechNo:int):Object {
        return validate(dm,selectedMech(dm,mechNo,"Local mirror",true));
    }
    private static function selectedMech(dm:Object,mechNo:int,nick:String,mirror:Boolean):String {
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || mechNo<1 || mechNo>dm.inventoryMaxMechs)
            throw Error("Local guest mech required");
        var mech:Object=dm.myPlayerData.mechStructures[mechNo];
        if(!mech) throw Error("Missing mech");
        var parts:Array=[];
        for each(var slot:String in SLOTS) {
            var playerItemID:Number=Number(mech[slot]);
            if(!(playerItemID>0)) continue;
            var p:Object=dm.getPlayerItemData(dm.LOCAL_PLAYER_ID,playerItemID);
            if(!p) throw Error("Missing part "+slot);
            var id:Number=Number(p.itemID);
            if(mirror && TripleEclipse.isCustom(id)) {
                if(slot!="topWeapon1" && slot!="topWeapon2") throw Error("Invalid custom mirror slot");
                id=TripleEclipse.localMirrorSubstitute(dm,id);
            }
            parts.push({slot:slot,item:id,color:Number(p.colorID)});
        }
        var code:String=JSON.stringify({format:"MECH-GHOST-1",nick:nick,parts:parts});
        validate(dm,code);
        return code;
    }
    // Exact ColorPattern symbols present in the original generalLibraryExt.
    public static function validPattern(color:Number):Boolean {
        return [500,501,502,510,511,520,521,522,530,531,540,541].indexOf(color)>=0;
    }
    public static function validate(dm:Object,code:String):Object {
        if(!code || code.length>8192) throw Error("Invalid ghost size");
        var row:Object=JSON.parse(code);
        if(!row || row.format!="MECH-GHOST-1" || !(row.nick is String) ||
           row.nick.length<1 || row.nick.length>24 || /[\x00-\x1f<>]/.test(row.nick) ||
           !(row.parts is Array) || row.parts.length<3 || row.parts.length>SLOTS.length)
            throw Error("Invalid ghost format");
        var clean:Array=[], seen:Object={}, weight:Number=0, weapon:Boolean=false;
        for each(var p:Object in row.parts) {
            if(!p || !(p.slot is String) || SLOTS.indexOf(p.slot)<0 || seen[p.slot])
                throw Error("Invalid or duplicate slot");
            var id:Number=Number(p.item);
            if(!(id>0) || id>65535 || id!=Math.floor(id) || (!OfflineCatalog.imported(id) && !OfflineCatalog.nativeItem(id)))
                throw Error("Unknown item "+id);
            var r:Object=dm.itemsDB[id];
            var m:Array=/^(.*?)(\d+)$/.exec(p.slot);
            var expected:String=m?m[1]:p.slot;
            if(!r || r.isDeprecated || r.type!=expected || !(r.weight>=0)) throw Error("Wrong item type");
            if(expected=="sideWeapon" || expected=="topWeapon") weapon=true;
            var color:Number=Number(p.color);
            if(!(color>=0) || color!=Math.floor(color) || color>65535) throw Error("Invalid paint");
            // A missing cosmetic safely uses default paint; no remote assets.
            if(color>0 && (!dm.colorsDB || !dm.colorsDB.hasOwnProperty(color))&&!validPattern(color)) color=0;
            seen[p.slot]=true;weight+=r.weight;
            clean.push({slot:p.slot,item:id,color:color});
        }
        if(!seen.torso || !seen.leg || !weapon || weight>dm.weightMax) throw Error("Incomplete or overweight mech");
        return {format:"MECH-GHOST-1",nick:row.nick,parts:clean,weight:weight};
    }
    public static function lab(dm:Object):String {
        var code:String=exportMech(dm,1,"LAB Pilot");
        var good:Object=validate(dm,code);
        var bad:Object=JSON.parse(code);
        bad.parts.push(bad.parts[0]);
        try { validate(dm,JSON.stringify(bad));return "ghost fail duplicate"; } catch(e:Error) {}
        bad=JSON.parse(code);bad.parts[0].item=65535;
        try { validate(dm,JSON.stringify(bad));return "ghost fail ID"; } catch(e:Error) {}
        return "ghost PASS "+good.parts.length+" parts "+good.weight+"kg, invalid rejected";
    }
}
}
