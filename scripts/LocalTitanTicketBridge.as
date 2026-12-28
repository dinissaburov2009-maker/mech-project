package {
import flash.utils.getDefinitionByName;

// Offline source candidate only. No official server, wallet, boss reward or
// fabricated teammate progress. The clock anchor is an observed reset and
// future cycles are a labelled local extrapolation (3 active + 1 inactive).
public class LocalTitanTicketBridge {
    private static const KEY:String="mechLocalTitanTicketProgress";
    private static const RESET:Number=1798274169;
    private static const NATIVE_DAY:int=3061;
    public static const ONBOARDING_PREVIEW_LEVEL:int=15; // original nonmember preview only
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var win:Object;
    private static function whole(v:*):Boolean {return v is Number&&isFinite(Number(v))&&Number(v)>=0&&Number(v)==Math.floor(Number(v));}
    public static function clockAt(seconds:Number):Object {
        if(!isFinite(seconds)||seconds<RESET)return null;
        var elapsed:Number=Math.floor((seconds-RESET)/86400);
        if(elapsed>2147480582)return null;
        var day:int=int(elapsed),offset:int=day%4;
        return {day:NATIVE_DAY+day,cycle:Math.floor(day/4),phase:offset};
    }
    private static function clock():Object {return clockAt(Math.floor(new Date().time/1000));}
    private static function local(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            !dm.raidData.isRaidInProgress()&&!LocalArenaMatch.active&&!LocalArenaReplay.isPlaying()&&
            !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    private static function clan(dm:Object):String {
        if(!local(dm))return null;
        var c:Object=dm.guestSharedObject.data.mechLocalClan;
        if(!c||c.version!==1||!whole(c.createdAt)||c.createdAt<=0||!(c.members is Array)||
            !(c.name is String)||c.name.length<3||c.name.length>24)return null;
        // Name may be changed. Creation timestamp is the current schema's
        // immutable local identifier; no clan migration/leave path is added.
        return "local:"+String(c.createdAt);
    }
    private static function valid(s:Object):Boolean {
        return s&&s.version===1&&LocalTitanTicketLedger.valid(s.ledger)&&whole(s.day)&&s.day>=NATIVE_DAY&&
            Math.floor((s.day-NATIVE_DAY)/4)==s.ledger.cycle&&
            (s.ledger.active==null?s.layout===null:(s.layout is String&&s.layout.length>0&&s.layout.length<65536));
    }
    private static function wrapped(ledger:Object,day:Number,layout:*):Object {
        return {version:1,ledger:ledger,day:day,layout:layout};
    }
    private static function rawFlag(raw:Object,a:Object):String {
        var fields:Array=a.story==0?["mapProgress","mapProgressHard","mapProgressInsane"]:
            a.story==1?["mapProgress1Normal","mapProgress1Hard","mapProgress1Insane"]:
            ["mapProgress3Normal","mapProgress3Hard","mapProgress3Insane"];
        var flags:*=raw[fields[a.mode]];
        if(flags is Array)return String(flags[a.slot]);
        if(flags is String)return String(flags).charAt(a.slot);
        return "";
    }
    private static function rawIdentity(raw:Object,a:Object,layout:String):Boolean {
        return raw&&raw.missionID===a.missionID&&raw.currentStoryID===a.story&&raw.currentMissionSlot===a.slot&&
            raw.currentMissionMode===a.mode&&raw.mission_layout===layout;
    }
    // Only proved closure can release a reservation. In particular, raw
    // "v" on a replay does not prove a new win: never award in this branch.
    private static function rawClosed(raw:Object,a:Object,layout:String):Boolean {
        if(!raw)return false;
        if(raw.missionID===0&&raw.mission_layout==="")return true;
        if(!rawIdentity(raw,a,layout))return false;
        var flag:String=rawFlag(raw,a);return flag=="v"||flag=="x";
    }
    private static function stateAt(root:Object,id:String,now:Object):Object {
        if(!now||!id)return null;
        var s:Object=root[KEY];
        if(!root.hasOwnProperty(KEY))return wrapped(LocalTitanTicketLedger.create(id,now.cycle),now.day,null);
        if(!valid(s)||s.ledger.clan!==id||now.day<s.day||now.cycle<s.ledger.cycle)return null;
        var ledger:Object=s.ledger;
        if(ledger.active!=null&&rawClosed(root.profile,ledger.active,String(s.layout))){
            ledger=LocalTitanTicketLedger.abandon(ledger,id,ledger.cycle,ledger.active.id);
            if(!ledger)return null;
        }
        if(now.cycle>ledger.cycle){
            ledger=LocalTitanTicketLedger.rollover(ledger,id,now.cycle);
            if(!ledger)return null;
        }
        return wrapped(ledger,now.day,ledger.active==null?null:s.layout);
    }
    private static function current(dm:Object,story:int):Object {
        var p:Object=dm.myProfile,slot:int=p.currentMissionSlot,mode:int=p.currentMissionMode;
        if([0,1,3].indexOf(story)<0||p.currentStoryID!=story||slot<0||mode<0||mode>2||
            p.missionID!=slot+1||!p.mission_layout)return null;
        var loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot);
        if(!loc||loc.type!=1||[1,2].indexOf(int(loc.subType))<0||loc.chapterID<1||loc.chapterID>7)return null;
        var flag:String=p.getCurrentMissionProgress(story);
        return {story:story,slot:slot,mode:mode,missionID:int(p.missionID),location:int(loc.campaignID),flag:flag,layout:String(p.mission_layout)};
    }
    public static function backup(dm:Object):Object {
        var root:Object=dm.guestSharedObject.data;return {had:root.hasOwnProperty(KEY),value:root[KEY]};
    }
    public static function restore(dm:Object,old:Object):void {
        if(!old)return;var root:Object=dm.guestSharedObject.data;
        if(old.had)root[KEY]=old.value;else delete root[KEY];
    }
    // Exactly two creation call sites only: solo record and team transaction.
    // The existing mission save persists this sidecar together with fuel/map.
    // A resumed old pre-candidate mission cannot manufacture an entitlement.
    public static function beginCreated(dm:Object):void {
        try {
            var id:String=clan(dm),now:Object=clock();
            if(!id||!now)return;
            var p:Object=dm.myProfile,root:Object=dm.guestSharedObject.data,a:Object=current(dm,int(p.currentStoryID));
            if(!a||!(a.flag=="c"||a.flag=="r")||p.mission_playerPosition!=p.mission_startingPosition||
                !p.mission_progress||p.mission_progress.length!=0)return;
            var rec:Object=root.mechCampaignResume;
            if(!rec||rec.version!==1||rec.id!==a.missionID||rec.story!==a.story||rec.slot!==a.slot||rec.mode!==a.mode)return;
            // Do not reserve twice while an existing raw live mission persists.
            var raw:Object=root.profile;if(!raw)return;
            if(raw.missionID>0&&raw.mission_layout){
                var old:Object=root[KEY];
                if(!valid(old)||old.ledger.active==null||!rawClosed(raw,old.ledger.active,String(old.layout)))return;
            }
            var s:Object=stateAt(root,id,now);if(!s||s.ledger.active!=null)return;
            var ledger:Object=LocalTitanTicketLedger.begin(s.ledger,id,now.cycle,now.phase,a.story,a.location,a.slot,a.mode,a.missionID);
            root[KEY]=ledger?wrapped(ledger,now.day,a.layout):s;
        }catch(e:Error){trace("Local Titan begin refused",e.message);}
    }
    // BeforeCompletion is reached only from the actual native mission victory
    // call; stage is then guarded by the genuine c/r -> v and XP reward delta.
    // Mark is memory-only until native save has serialized the exact result.
    public static function stageWin(dm:Object,mark:Object,reward:Object):void {
        win=null;
        try {
            var id:String=clan(dm),now:Object=clock();
            if(!id||!now||now.phase>2||!mark||!reward||reward.xp<=0)return;
            var root:Object=dm.guestSharedObject.data,s:Object=root[KEY],p:Object=dm.myProfile;
            if(!valid(s)||s.ledger.clan!==id||s.ledger.cycle!==now.cycle||now.day<s.day||
                !s.ledger.active||p!==mark.profile||Number(p.XP)-Number(mark.xp)!=Number(reward.xp))return;
            var a:Object=current(dm,int(mark.story)),pin:Object=s.ledger.active;
            if(!a||a.flag!="v"||a.slot!==mark.slot||a.story!==pin.story||a.slot!==pin.slot||
                a.location!==pin.location||a.mode!==pin.mode||a.missionID!==pin.missionID||a.layout!==s.layout)return;
            // Prove the existing serialized reservation came from mission
            // creation, not admin or stale result on a finished raw map.
            var raw:Object=root.profile;
            if(!rawIdentity(raw,pin,String(s.layout))||[ "c","r" ].indexOf(rawFlag(raw,pin))<0||
                Number(raw.XP)!=Number(mark.xp))return;
            var next:Object=LocalTitanTicketLedger.end(s.ledger,id,now.cycle,now.phase,pin.id,a.story,a.location,a.slot,a.mode,a.missionID,true);
            if(!next)return;
            win={profile:p,sidecar:s,clock:now,pin:pin,xp:Number(p.XP),completed:Number(p.missionsCompleted),next:next};
            reward.clanBossTickets=int(next.tickets)-int(s.ledger.tickets); // native result presentation only
        }catch(e:Error){trace("Local Titan stage refused",e.message);}
    }
    public static function clearMark():void {win=null;}
    // Existing native saveGuestData op74 executes after the profile's fields
    // are serialized and before the original SharedObject.flush. Update only
    // the sidecar, in that exact flush: no separate partial ticket write.
    public static function beforeNativeSave(dm:Object):void {
        try {
            var id:String=clan(dm),now:Object=clock();if(!id||!now)return;
            var root:Object=dm.guestSharedObject.data,s:Object=root[KEY],p:Object=dm.myProfile;
            if(win){
                var w:Object=win;win=null;var raw:Object=root.profile;
                if(w.profile===p&&w.sidecar===s&&valid(s)&&id===s.ledger.clan&&
                    now.day>=w.clock.day&&now.cycle===w.clock.cycle&&now.phase<=2&&
                    rawIdentity(raw,w.pin,String(s.layout))&&rawFlag(raw,w.pin)=="v"&&
                    Number(raw.XP)==w.xp&&Number(raw.missionsCompleted)==w.completed){
                    root[KEY]=wrapped(w.next,now.day,null);return;
                }
            }
            if(!valid(s)||s.ledger.clan!==id||now.day<s.day)return;
            // Explicit terminal/discard/abort paths can clear stale reservations
            // once the raw profile shows closure. They NEVER earn tickets.
            if(s.ledger.active&&rawClosed(root.profile,s.ledger.active,String(s.layout))){
                var ended:Object=LocalTitanTicketLedger.abandon(s.ledger,id,s.ledger.cycle,s.ledger.active.id);
                if(ended)root[KEY]=wrapped(ended,s.day,null);
            }
            // Advance clock watermark only in same cycle; no fictional carry.
            var next:Object=stateAt(root,id,now);if(next)root[KEY]=next;
        }catch(e:Error){win=null;trace("Local Titan save refused",e.message);}
    }
    // UI preview for a future clan/Titan screen. Read-only and bounded.
    public static function balance(dm:Object):int {
        try {var id:String=clan(dm),s:Object=stateAt(dm.guestSharedObject.data,id,clock());return s?int(s.ledger.tickets):0;}
        catch(e:Error){return 0;}
        return 0;
    }
    public static function preview(dm:Object,story:int,location:int,mode:int):int {
        try {
            var id:String=clan(dm),now:Object=clock();
            if(!now||now.phase>2)return 0;
            var s:Object=stateAt(dm.guestSharedObject.data,id,now);
            return s?Math.max(0,Math.min(OfflineTitanTickets.amount(story,location,mode),LocalTitanTicketLedger.REQUIRED-int(s.ledger.tickets))):0;
        }catch(e:Error){return 0;}
        return 0;
    }
}
}
