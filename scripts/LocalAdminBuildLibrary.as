package {
import flash.net.SharedObject;
import flash.utils.getDefinitionByName;

// Private local templates. A template is a description, never an inventory item.
public class LocalAdminBuildLibrary {
    private static const KEY:String="mechAdminBuildLibraryV1";
    private static const MAX:int=60;
    private static const SLOTS:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone","teleport","charge","harpoon","module1","module2","module3","module4","module5","module6","module7","module8","perk","shield"];
    private static function copy(o:*):* {return JSON.parse(JSON.stringify(o));}
    private static function integer(n:*,lo:Number,hi:Number):Boolean {return n is Number&&isFinite(Number(n))&&Number(n)==Math.floor(Number(n))&&Number(n)>=lo&&Number(n)<=hi;}
    private static function requiredName(n:*):String {
        if(!(n is String))throw Error("Нужно название сборки.");
        var name:String=String(n).replace(/^\s+|\s+$/g,"");
        if(name.length<1||name.length>24||/[\x00-\x1f<>]/.test(name))throw Error("Название: 1–24 символа.");
        return name;
    }
    private static function guest(dm:Object):void {
        if(!dm||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.myProfile||!dm.myPlayerData||!dm.guestSharedObject||LocalArenaMatch.active||LocalArenaReplay.isPlaying())throw Error("Только локальный профиль вне боя.");
        var sm:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMScreensManager")).getInstance();
        if(sm.isBattleOpened())throw Error("Сначала закончи бой.");
    }
    public static function slots(dm:Object):int {guest(dm);return Math.max(1,Math.min(3,int(dm.getNumberOfMechsUnlocked())));}
    private static function validSlot(slot:String):Boolean {return SLOTS.indexOf(slot)>=0;}
    private static function typeFor(slot:String):String {return slot.replace(/[0-9]+$/,"");}
    private static function validColor(dm:Object,n:*):Boolean {
        // Exact native general-library pattern symbols; never guess an unknown paint ID.
        return integer(n,0,65535)&&(n==0||dm.colorsDB.hasOwnProperty(n)||LocalArenaGhost.validPattern(n));
    }
    public static function validate(dm:Object,row:Object):Object {
        if(!row||row.format!="MECH-BUILD-1"||!(row.parts is Array)||row.parts.length>SLOTS.length||!(row.unknown is Array)||row.unknown.length>SLOTS.length)throw Error("Неверный формат сборки.");
        var name:String=requiredName(row.name),seen:Object={},parts:Array=[],unknown:Array=[],weight:Number=0;
        for each(var p:Object in row.parts){
            if(!p||!(p.slot is String)||!validSlot(p.slot)||seen[p.slot]||!integer(p.item,1,65535))throw Error("Неверная/повторная деталь.");
            var d:Object=dm.itemsDB[int(p.item)];
            if(!d||d.isDeprecated||(!OfflineCatalog.imported(p.item)&&!OfflineCatalog.nativeItem(p.item)&&!TripleEclipse.admin(p.item))||d.type!=typeFor(p.slot))throw Error("Недоступный ID/тип: "+p.item);
            if(!validColor(dm,p.color)||!integer(p.power,d.minPowerToHave,Math.max(d.minPowerToHave,d.powerToUpgrade)))throw Error("Уточни цвет/Power: "+p.slot);
            // Optional level/rarity assertions protect against a mistaken photo ID.
            if(p.hasOwnProperty("level")&&p.level!==d.displayLevel||p.hasOwnProperty("rarity")&&p.rarity!==d.specialStatus)throw Error("Уровень/редкость не соответствуют ID: "+p.slot);
            seen[p.slot]=true;weight+=Number(d.weight);
            parts.push({slot:p.slot,item:int(p.item),power:Number(p.power),color:int(p.color),level:int(d.displayLevel),rarity:int(d.specialStatus)});
        }
        for each(var u:Object in row.unknown){
            if(!u||!(u.slot is String)||!validSlot(u.slot)||seen[u.slot]||!(u.note is String)||u.note.length<1||u.note.length>120||/[\x00-\x1f<>]/.test(u.note))throw Error("Неверная неизвестная деталь.");
            seen[u.slot]=true;unknown.push({slot:u.slot,note:u.note});
        }
        if(!parts.length&&!unknown.length)throw Error("Пустая сборка.");
        return {format:"MECH-BUILD-1",name:name,parts:parts,unknown:unknown,weight:weight};
    }
    public static function parse(dm:Object,code:String):Object {
        if(!code||code.length>16384)throw Error("Код сборки слишком длинный/пустой.");
        return validate(dm,JSON.parse(code));
    }
    public static function snapshot(dm:Object,slot:int,name:String):Object {
        guest(dm);if(slot<1||slot>slots(dm))throw Error("Слот недоступен.");
        var parts:Array=[];
        for each(var p:Object in dm.myPlayerData.items)if(p.equipped==slot){
            var key:String=p.getSlotName();
            if(!validSlot(key))throw Error("Неподдерживаемый слот: "+key);
            parts.push({slot:key,item:Number(p.itemID),power:Number(p.power),color:Number(p.colorID)});
        }
        return validate(dm,{format:"MECH-BUILD-1",name:name,parts:parts,unknown:[]});
    }
    private static function root(dm:Object):Object {guest(dm);return dm.guestSharedObject.data;}
    public static function entries(dm:Object):Array {
        var saved:*=root(dm)[KEY];if(saved===undefined)return [];
        if(!saved||saved.version!=1||!(saved.entries is Array)||saved.entries.length>MAX)throw Error("Неверная библиотека сборок.");
        // Retain original raw templates, even if a future catalogue no longer validates one.
        return copy(saved.entries) as Array;
    }
    private static function store(dm:Object,rows:Array):void {
        var r:Object=root(dm),old:*=r[KEY];
        r[KEY]={version:1,entries:copy(rows)};
        try{if(dm.guestSharedObject.flush()!="flushed")throw Error("Не удалось сохранить библиотеку.");}
        catch(e:Error){if(old===undefined)delete r[KEY];else r[KEY]=old;try{dm.guestSharedObject.flush();}catch(ignored:Error){}throw e;}
    }
    private static function unique(rows:Array,name:String,except:int=-1):void {
        for(var i:int=0;i<rows.length;i++)if(i!=except&&String(rows[i].name).toLowerCase()==name.toLowerCase())throw Error("Сборка с таким названием уже есть.");
    }
    public static function add(dm:Object,row:Object):int {
        var rows:Array=entries(dm),clean:Object=validate(dm,row);if(rows.length>=MAX)throw Error("Лимит 60 сборок; удали одну вручную.");
        unique(rows,clean.name);rows.push(clean);store(dm,rows);return rows.length-1;
    }
    public static function replace(dm:Object,index:int,row:Object):void {
        var rows:Array=entries(dm),clean:Object=validate(dm,row);if(index<0||index>=rows.length)throw Error("Сборка не найдена.");
        unique(rows,clean.name,index);rows[index]=clean;store(dm,rows);
    }
    public static function rename(dm:Object,index:int,name:String):void {
        var rows:Array=entries(dm);if(index<0||index>=rows.length)throw Error("Сборка не найдена.");
        name=requiredName(name);unique(rows,name,index);rows[index].name=name;store(dm,rows);
    }
    public static function remove(dm:Object,index:int):void {
        var rows:Array=entries(dm);if(index<0||index>=rows.length)throw Error("Сборка не найдена.");
        rows.splice(index,1);store(dm,rows);
    }
    // A saved draft may remain incomplete or illegal so it can be edited. The
    // resolved final set, however, must obey the native Workshop equip rules
    // before inventory lookup/grant or creating an Arena training opponent.
    private static function checkExecutable(dm:Object,build:Object,training:Boolean):void {
        var resistance:uint=0,noJump:Boolean=false,fireJump:Boolean=false;
        for each(var part:Object in build.parts){
            var d:Object=dm.itemsDB[int(part.item)],slot:String=String(part.slot);
            if(d.type=="module"){
                var mask:uint=(d.resist1>0?1:0)|(d.resist2>0?2:0)|(d.resist3>0?4:0);
                if((resistance&mask)!=0)throw Error("Нельзя совмещать модули с одинаковым сопротивлением.");
                resistance|=mask;
            }
            if(slot=="leg")noJump=d.isNoJumpingLeg;
            if((d.type=="sideWeapon"||d.type=="topWeapon")&&d.isFireJumpWeapon)fireJump=true;
        }
        if(noJump&&fireJump)throw Error("Эти ноги несовместимы с оружием, требующим прыжка.");
        // Native BattleData applies overload HP penalty to player1 (or PvP)
        // only. Until a ghost-specific native penalty is independently proven,
        // reject overloaded ghosts rather than give the local opponent free HP.
        var limit:Number=Number(dm.weightMax)+(training?0:Number(dm.weightOverload));
        if(!isFinite(limit)||!isFinite(Number(build.weight))||Number(build.weight)>limit)
            throw Error(training?"Тренировка с перегрузом пока недоступна.":"Превышен допустимый вес меха.");
    }
    // Never use rows equipped in other mechs. Reserve each exact inventory
    // object once, preferring the current slot, then an unequipped item.
    public static function plan(dm:Object,row:Object,slot:int):Object {
        guest(dm);var clean:Object=validate(dm,row);if(clean.unknown.length)throw Error("Уточни неизвестные детали перед загрузкой.");
        checkExecutable(dm,clean,false);
        if(slot<1||slot>slots(dm)||!dm.myPlayerData.mechStructures[slot])throw Error("Слот недоступен.");
        var reused:Array=[],missing:Array=[],taken:Object={};
        for each(var part:Object in clean.parts){
            var found:Object=null;
            for(var pass:int=0;pass<2&&!found;pass++)for each(var p:Object in dm.myPlayerData.items){
                if(taken[String(p.playerItemID)]||p.equipped!=(pass==0?slot:0)||p.itemID!=part.item||p.colorID!=part.color||p.power!=part.power)continue;
                found=p;break;
            }
            if(found){taken[String(found.playerItemID)]=true;reused.push({part:part,row:found});}else missing.push(part);
        }
        return {build:clean,reused:reused,missing:missing};
    }
    private static function sameItems(dm:Object):Boolean {
        var a:Array=dm.guestSharedObject.data.items as Array,b:Array=dm.myPlayerData.items as Array;
        if(!a||!b||a.length!=b.length)return false;
        var exact:Boolean=true,reindex:Boolean=true,rawIDs:Object={},liveIDs:Object={};
        for(var i:int=0;i<a.length;i++){
            if(!a[i]||!b[i])return false;
            for each(var key:String in ["itemID","equipmentType","equipmentID","equipped","colorID","power","weight"])if(a[i][key]!=b[i][key])return false;
            if(Number(a[i].durability||0)!=Number(b[i].durability||0))return false;
            var rawID:Number=Number(a[i].playerItemID),liveID:Number=Number(b[i].playerItemID);
            if(!integer(rawID,1,4294967295)||!integer(liveID,1,4294967295)||rawIDs[rawID]||liveIDs[liveID])return false;
            rawIDs[rawID]=liveIDs[liveID]=true;
            if(rawID!=liveID)exact=false;if(liveID!=i+1)reindex=false;
        }
        return exact||reindex;
    }
    public static function load(dm:Object,row:Object,slot:int,grantMissing:Boolean):Object {
        guest(dm);
        var p:Object=dm.myProfile,holder:Object=dm.myPlayerData,r:Object=root(dm),raw:Object=r.profile;
        if(p.missionID>0&&p.mission_layout||raw&&raw.missionID>0&&raw.mission_layout||dm.raidData.isRaidInProgress())throw Error("Сначала закончи активное задание.");
        if(!sameItems(dm))throw Error("Сохранение инвентаря не совпадает. Перезапусти игру.");
        var planned:Object=plan(dm,row,slot),count:int=planned.missing.length;
        if(count&&!grantMissing)throw Error("Не хватает "+count+" точных деталей. Подтверди выдачу отдельно.");
        var limit:Object=p.inventorySizeState;
        if(count&&limit&&limit.maxSize>0&&!limit.isInGracePeriod()&&dm.getNumOfInventoryItemsForInventorySize()+count>limit.maxSize)throw Error("Недостаточно места в инвентаре.");
        var oldItems:Array=r.items,oldLength:int=holder.items.length,oldCounter:Number=holder.playerItemIDCounter,oldNew:int=p.newItemsPurchased.length,oldPerks:*=p.hasPerks,moved:Array=[];
        var priorOffset:*=r.mechDailyAdminOffset,oldOffset:Number=count?LocalDailyQuests.adminOffset(r):0;
        if(count&&(!integer(oldCounter,1,4294967295)||oldCounter+count>4294967295))throw Error("Неверный счётчик инвентаря.");
        var granted:int=0;
        try {
            for each(var old:Object in holder.items)if(old.equipped==slot||planned.reused.some(function(entry:Object,i:int,a:Array):Boolean{return entry.row===old;})){
                moved.push({row:old,equipped:old.equipped,equipmentID:old.equipmentID,equipmentType:old.equipmentType});
                if(old.equipped==slot)old.resetEquippedData();
            }
            for each(var entry:Object in planned.reused){entry.row.equipped=slot;entry.row.setSlotName(entry.part.slot);}
            for each(var part:Object in planned.missing){
                var suffix:Array=String(part.slot).match(/\d+$/);var idx:int=suffix?int(suffix[0]):0;
                var expectedID:Number=oldCounter+granted;
                if(dm.getPlayerItemData(dm.LOCAL_PLAYER_ID,expectedID))throw Error("Повторный ID детали.");
                var added:uint=dm.addPlayerItemDataToInventory(dm.LOCAL_PLAYER_ID,part.item,0,idx,slot,part.power,part.color);
                if(added!=expectedID)throw Error("Неверный ID детали.");
                granted++;
            }
            if(holder.items.length!=oldLength+count||holder.playerItemIDCounter!=oldCounter+count||granted!=count)throw Error("Неполная выдача деталей.");
            dm.updateMechStructure(dm.LOCAL_PLAYER_ID,slot);holder.updateMechsWeight();
            // Recheck the resolved native structure, including the native HP
            // and actual weight, before the existing durable flush/rollback.
            if(dm.mechIsOverWeight([slot])||dm.doesMechHaveInvalidHPDueToOverload(slot)||dm.getStationaryMechsWithFireJumpWeapons([slot]).length)
                throw Error("Сборка не прошла проверку мастерской.");
            // Verify exact reconstituted slots before the one durable commit.
            var verify:Object=snapshot(dm,slot,planned.build.name),expected:Object={};
            for each(part in planned.build.parts)expected[part.slot]=part.item+":"+part.power+":"+part.color;
            if(verify.parts.length!=planned.build.parts.length)throw Error("Не совпадает сборка.");
            for each(part in verify.parts)if(expected[part.slot]!=part.item+":"+part.power+":"+part.color)throw Error("Не совпадает слот "+part.slot);
            // Reusing an owned detail is not acquisition. Only missing
            // parts actually granted by ADMIN increment the same-save exclusion.
            if(count)LocalDailyQuests.stageAdminGrant(r,count);
            r.items=holder.items.concat();
            if(dm.guestSharedObject.flush()!="flushed"||(count&&LocalDailyQuests.adminOffset(r)!=oldOffset+count))throw Error("Не удалось сохранить экипировку.");
        }catch(e:Error){
            holder.items.length=oldLength;holder.playerItemIDCounter=oldCounter;p.newItemsPurchased.length=oldNew;p.hasPerks=oldPerks;
            if(priorOffset===undefined)delete r.mechDailyAdminOffset;else r.mechDailyAdminOffset=priorOffset;
            for each(var m:Object in moved){m.row.equipped=m.equipped;m.row.equipmentID=m.equipmentID;m.row.equipmentType=m.equipmentType;}
            holder.updateExistingPlayerItemIDs();dm.updateMechStructure(dm.LOCAL_PLAYER_ID,slot);holder.updateMechsWeight();r.items=oldItems;
            try{dm.guestSharedObject.flush();}catch(ignored:Error){}throw e;
        }
        return {reused:planned.reused.length,granted:count};
    }
    public static function ghost(dm:Object,row:Object):Object {
        guest(dm);var clean:Object=validate(dm,row);if(clean.unknown.length)throw Error("Уточни неизвестные детали перед тренировкой.");
        checkExecutable(dm,clean,true);
        var parts:Array=[];
        for each(var part:Object in clean.parts){
            if(TripleEclipse.isCustom(part.item))throw Error("Тренировка с кастомным предметом пока недоступна.");
            if(part.slot=="perk"||part.slot=="shield")throw Error("Точная копия с perk/shield пока недоступна.");
            parts.push({slot:part.slot,item:part.item,color:part.color});
        }
        return LocalArenaGhost.validate(dm,JSON.stringify({format:"MECH-GHOST-1",nick:clean.name,parts:parts}));
    }
}
}
