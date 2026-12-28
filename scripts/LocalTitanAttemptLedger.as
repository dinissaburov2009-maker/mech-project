package {
// Pure offline Titan lifecycle. No wallet/rewards, native actions or save.
// A daily attempt is durably reserved before launch; only a proven native
// terminal HP report may reduce persistent boss HP. Crash/quit consumes the
// started attempt without credit; a failed unstarted launch may roll back.
public class LocalTitanAttemptLedger {
    public static const MAX:int=2147483647;
    private static const FIRST_DAY:int=3061;
    private static function whole(v:*,lo:Number,hi:Number):Boolean {
        return typeof v==="number"&&isFinite(Number(v))&&Number(v)==Math.floor(Number(v))&&Number(v)>=lo&&Number(v)<=hi;
    }
    private static function clanOK(id:String):Boolean {
        return id!=null&&/^local:[1-9][0-9]{0,15}$/.test(id);
    }
    public static function clockOK(t:Object):Boolean {
        return t&&whole(t.day,FIRST_DAY,MAX)&&whole(t.cycle,0,MAX)&&whole(t.phase,0,3)&&
            t.cycle===Math.floor((t.day-FIRST_DAY)/4)&&t.phase===(t.day-FIRST_DAY)%4;
    }
    public static function create(id:String,t:Object,serial:int=0):Object {
        if(!clanOK(id)||!clockOK(t)||serial<0)return null;
        return {version:1,clan:id,boss:OfflineTitanBoss.KEY,cycle:t.cycle,day:t.day,hp:OfflineTitanBoss.HP,
            damage:0,used:0,serial:serial,active:null,last:null};
    }
    private static function lastOK(row:Object,s:Object):Boolean {
        return row==null||whole(row.id,1,s.serial)&&whole(row.day,FIRST_DAY,s.day)&&
            Math.floor((row.day-FIRST_DAY)/4)===s.cycle&&
            ["win","loss","quit","abandoned","launchFailed","unverified","expired"].indexOf(row.result)>=0&&
            whole(row.damage,0,OfflineTitanBoss.HP)&&whole(row.hp,0,OfflineTitanBoss.HP)&&
            row.hp===s.hp&&row.damage<=s.damage&&row.hp+row.damage<=OfflineTitanBoss.HP&&
            (row.result=="win"?row.hp===0:row.result=="loss"||row.damage===0);
    }
    public static function valid(s:Object):Boolean {
        if(!s||s.version!==1||!(s.clan is String)||!clanOK(s.clan)||s.boss!==OfflineTitanBoss.KEY||
            !whole(s.cycle,0,MAX)||!whole(s.day,FIRST_DAY,MAX)||Math.floor((s.day-FIRST_DAY)/4)!==s.cycle||
            !whole(s.hp,0,OfflineTitanBoss.HP)||!whole(s.damage,0,OfflineTitanBoss.HP)||s.hp+s.damage!==OfflineTitanBoss.HP||
            !whole(s.used,0,OfflineTitanBoss.MAX_DAILY)||!whole(s.serial,0,MAX)||
            !s.hasOwnProperty("active")||!s.hasOwnProperty("last")||!lastOK(s.last,s))return false;
        var a:Object=s.active;
        if(a==null)return true;
        return s.used>0&&s.hp>0&&whole(a.id,1,MAX)&&a.id===s.serial&&a.day===s.day&&
            (s.day-FIRST_DAY)%4<3&&a.startHP===s.hp&&
            ["reserved","started"].indexOf(a.stage)>=0&&(!s.last||s.last.id<a.id);
    }
    private static function copy(s:Object):Object {return JSON.parse(JSON.stringify(s));}
    public static function advance(s:Object,id:String,t:Object):Object {
        if(!valid(s)||s.clan!==id||!clockOK(t)||t.day<s.day||t.cycle<s.cycle||s.active!=null)return null;
        if(t.cycle>s.cycle)return create(id,t,int(s.serial));
        var n:Object=copy(s);
        if(t.day>s.day){n.day=t.day;n.used=0;}
        return n;
    }
    // A cold-start recovery never credits unproved partial damage and never
    // returns an already-started daily attempt. No native session resumes.
    public static function recover(s:Object,id:String,t:Object):Object {
        if(!valid(s)||s.clan!==id||!clockOK(t)||t.day<s.day||t.cycle<s.cycle)return null;
        var n:Object=copy(s);
        if(n.active!=null){
            n.last={id:n.active.id,day:n.active.day,result:"abandoned",damage:0,hp:n.hp};
            n.active=null;
        }
        return advance(n,id,t);
    }
    public static function reserve(s:Object,id:String,t:Object,tickets:int):Object {
        var n:Object=advance(s,id,t);
        if(!n||t.phase>2||tickets!=OfflineTitanBoss.TICKETS||n.hp<=0||
            n.used>=OfflineTitanBoss.MAX_DAILY||n.serial>=MAX)return null;
        n.serial=int(n.serial)+1;n.used=int(n.used)+1;
        n.active={id:n.serial,day:n.day,startHP:n.hp,stage:"reserved"};
        return n;
    }
    public static function start(s:Object,id:String,t:Object,attempt:int):Object {
        if(!valid(s)||s.clan!==id||!clockOK(t)||t.day!==s.day||t.cycle!==s.cycle||t.phase>2||
            !s.active||s.active.id!==attempt||s.active.stage!=="reserved")return null;
        var n:Object=copy(s);n.active.stage="started";return n;
    }
    public static function cancelLaunch(s:Object,id:String,t:Object,attempt:int):Object {
        if(!valid(s)||s.clan!==id||!clockOK(t)||t.day!==s.day||t.cycle!==s.cycle||
            !s.active||s.active.id!==attempt||s.active.stage!=="reserved")return null;
        var n:Object=copy(s);n.last={id:attempt,day:n.day,result:"launchFailed",damage:0,hp:n.hp};
        n.active=null;n.used=int(n.used)-1;return n;
    }
    // The adapter must supply exact native terminal evidence. End HP is the
    // actual net boss HP, not a damage estimate or simulated teammate sum.
    // Unknown/quit/expired results close the attempt without reducing HP.
    public static function finish(s:Object,id:String,t:Object,attempt:int,result:String,endHP:Number=NaN):Object {
        if(!valid(s)||s.clan!==id||!clockOK(t)||t.day<s.day||t.cycle<s.cycle||
            !s.active||s.active.id!==attempt||s.active.stage!=="started"||
            ["win","loss","quit","unverified"].indexOf(result)<0)return null;
        var n:Object=copy(s),amount:int=0;
        if(t.cycle!==s.cycle||t.phase>2){result="expired";}
        else if(result=="win"||result=="loss"){
            if(!whole(endHP,0,n.hp)||(result=="win")!==(endHP===0))return null;
            amount=int(n.hp-endHP);n.hp=endHP;n.damage=OfflineTitanBoss.HP-int(n.hp);
        }
        n.last={id:attempt,day:n.active.day,result:result,damage:amount,hp:n.hp};n.active=null;
        // Keep terminal receipt in its original cycle. A later preview/reserve
        // advances/reset clocks; crossing midnight cannot duplicate HP credit.
        if(t.cycle===s.cycle&&t.day>s.day){n.day=t.day;n.used=0;}
        return n;
    }
}
}