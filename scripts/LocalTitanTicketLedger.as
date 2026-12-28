package {
    // Source-only offline state transition helper. It never writes a save,
    // awards currency, begins a native fight, or reads a user profile itself.
    // The verified native adapter must commit returned state atomically with
    // mission creation or terminal settlement.
    public class LocalTitanTicketLedger {
        public static const REQUIRED:int=3000;
        public static function create(clan:String,cycle:int):Object {
            if(!clanOK(clan)||cycle<0)return null;
            return {version:1,clan:clan,cycle:cycle,tickets:0,serial:0,active:null};
        }
        private static function clanOK(clan:String):Boolean {
            return clan!=null&&clan.length>0&&clan.length<=64;
        }
        private static function whole(v:*,lo:int,hi:int):Boolean {
            return v is Number&&isFinite(Number(v))&&Number(v)==Math.floor(Number(v))&&Number(v)>=lo&&Number(v)<=hi;
        }
        private static function identity(a:Object,story:int,location:int,slot:int,mode:int,missionID:int):Boolean {
            return a!=null&&a.story===story&&a.location===location&&a.slot===slot&&a.mode===mode&&a.missionID===missionID;
        }
        public static function valid(s:Object):Boolean {
            if(!s||s.version!==1||!(s.clan is String)||!clanOK(s.clan)||
               !whole(s.cycle,0,int.MAX_VALUE)||!whole(s.tickets,0,REQUIRED)||
               !whole(s.serial,0,int.MAX_VALUE)||!s.hasOwnProperty("active"))return false;
            var a:Object=s.active;
            if(a==null)return true;
            return whole(a.id,1,int.MAX_VALUE)&&a.id===s.serial&&
                   whole(a.story,0,3)&&a.story!==2&&whole(a.location,1,int.MAX_VALUE)&&
                   whole(a.slot,0,int.MAX_VALUE-1)&&whole(a.mode,0,2)&&
                   whole(a.missionID,1,int.MAX_VALUE)&&a.missionID===a.slot+1&&
                   whole(a.amount,1,12)&&a.amount===OfflineTitanTickets.amount(a.story,a.location,a.mode);
        }
        private static function copy(s:Object):Object {
            var a:Object=s.active;
            return {version:1,clan:s.clan,cycle:s.cycle,tickets:s.tickets,serial:s.serial,
                active:a==null?null:{id:a.id,story:a.story,location:a.location,slot:a.slot,mode:a.mode,missionID:a.missionID,amount:a.amount}};
        }
        // Do not accept clock reversal old cycles; do not silently transfer
        // clan-wide tickets to another clan or supply missed-cycle grants.
        public static function rollover(s:Object,clan:String,cycle:int):Object {
            if(!valid(s)||s.clan!==clan||cycle<s.cycle)return null;
            if(cycle>s.cycle&&s.active!=null)return null;
            return cycle==s.cycle?copy(s):create(clan,cycle);
        }
        // Call only from durable ordinary campaign creation, after validated
        // mission cost/availability, with locally owned clan and active cycle.
        // story=2 Raid, ghosts, Admin/training and unknown rows return null.
        // A non-ticket mission is ignored and cannot allocate an attempt.
        public static function begin(s:Object,clan:String,cycle:int,day:int,
            story:int,location:int,slot:int,mode:int,missionID:int):Object {
            if(!valid(s)||s.clan!==clan||s.cycle!==cycle||day<0||day>2||
                story==2||story<0||story>3||slot<0||slot>=int.MAX_VALUE||missionID!=slot+1||
                s.tickets>=REQUIRED||s.serial>=int.MAX_VALUE||s.active!=null)return null;
            var amount:int=OfflineTitanTickets.amount(story,location,mode);
            if(amount<=0)return null;
            var n:Object=copy(s);n.serial=int(n.serial)+1;
            n.active={id:n.serial,story:story,location:location,slot:slot,mode:mode,missionID:missionID,amount:amount};
            return n;
        }
        // Explicit interrupted/expired campaign recovery. Verify in the
        // adapter that no live matching mission can complete before calling.
        // May be invoked during inactive day; never credits old-cycle tickets.
        public static function abandon(s:Object,clan:String,cycle:int,attempt:int):Object {
            if(!valid(s)||s.clan!==clan||s.cycle!==cycle||s.active==null||
                s.active.id!==attempt)return null;
            var n:Object=copy(s);n.active=null;return n;
        }
        // Call only from verified terminal campaign settlement for THIS
        // nonce; native adapter must confirm actual win and exact mission
        // identity, then save atomically with native reward/progress. Abort,
        // loss and surrender consume the pending attempt without tickets.
        public static function end(s:Object,clan:String,cycle:int,day:int,attempt:int,
            story:int,location:int,slot:int,mode:int,missionID:int,won:Boolean):Object {
            if(!valid(s)||s.clan!==clan||s.cycle!==cycle||day<0||day>2||
                s.active==null||s.active.id!==attempt||
                !identity(s.active,story,location,slot,mode,missionID))return null;
            var n:Object=copy(s);
            if(won)n.tickets=Math.min(REQUIRED,int(n.tickets)+int(n.active.amount));
            n.active=null;
            return n;
        }
    }
}
