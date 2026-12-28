package {
import flash.display.Sprite;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;

// A local simulated ranking table, never an official leaderboard.
// Rival records include actual guest results and aggregate local simulation.
public class LocalArenaLeague {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const NAMES:Array=["Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite"];
    private static var panel:Sprite;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function bound(v:Number):int {return Math.max(1,Math.min(125,int(v)));}
    private static const BOTS_PER_RANK:int=6;
    // Local roster: 158 backwards-compatible stored identities + 4,842
    // virtual identities. Bounded aggregate local background results only; no online users or timers.
    public static const BOT_COUNT:int=5000;
    private static const FIRST_VIRTUAL:int=158;
    private static const VIRTUAL_COUNT:int=4842;
    // Rank 1 through 25. Together with the six old rows/rank and the eight
    // movable legacy identities this starts near 250 / 1850 / 2900 by bands.
    private static const VIRTUAL_COUNTS:Array=[14,24,39,59,84,104,119,134,149,164,179,194,219,244,284,214,224,234,254,274,294,314,334,344,346];
    private static const HANDLE_A:Array=["aero","arvi","avra","azu","brex","calu","ceru","davi","deru","drae","eiro","elvi","enra","fayo","firu","gaio","gavo","geli","haku","halu","izei","jalu","jori","kavi","kero","kivo","lani","lero","lezu","lumi","maro","mezu","navi","nelo","niru","orvi","osku","quari","ralu","ravo","rezi","rilo","saku","savu","sevi","sila","sori","taku","tavi","tezu","toro","tuli","urvi","vajo","veko","walu","xari","yalo","yori","zaku","zavi","zevi","ashen","amber","bronze","cobalt","crimson","dusk","ember","frost","lunar","nova"];
    private static const HANDLE_B:Array=["arc","anchor","aurora","beacon","blade","bolt","candle","cinder","comet","crest","drift","echo","fern","finch","flare","forge","fox","glider","glyph","harrier","hawk","heron","hound","iris","kite","lantern","lark","lynx","moth","moss","otter","owl","petal","pike","pulse","quartz","reed","rift","rune","shard","shell","spark","swift","thorn","tide","vale","wisp","wolf","bruma","cielo","cobre","costa","cristal","duna","eco","faro","fuego","hielo","isla","lago","llama","luz","monte","niebla","noche","nube","olas","oro","piedra","plata","rayo"];
    private static function virtualKey(seed:int):String {
        var slot:int=((seed-FIRST_VIRTUAL)*97)%VIRTUAL_COUNT;
        var left:String=HANDLE_A[int(slot/HANDLE_B.length)],right:String=HANDLE_B[slot%HANDLE_B.length];
        var style:int=slot%4;
        if(style==0||style==2)left=left.charAt(0).toUpperCase()+left.substr(1);
        if(style==2||style==3)right=right.charAt(0).toUpperCase()+right.substr(1);
        return left+(style<2?"_":"-")+right;
    }
    private static function virtualSeed(key:String):int {
        if(!key)return -1;
        var bits:Array=key.toLowerCase().split(/[-_]/);
        if(bits.length!=2)return -1;
        var a:int=HANDLE_A.indexOf(bits[0]),b:int=HANDLE_B.indexOf(bits[1]);
        if(a<0||b<0)return -1;
        var slot:int=a*HANDLE_B.length+b;
        if(slot>=VIRTUAL_COUNT)return -1;
        // 4243 is the multiplicative inverse of 97 modulo 4842.
        var seed:int=FIRST_VIRTUAL+(slot*4243)%VIRTUAL_COUNT;
        return virtualKey(seed)==key?seed:-1;
    }
    private static function virtualRow(dm:Object,seed:int,rank:int):Object {
        var lo:uint=dm.getLadderProgressBaseByRank(rank),hi:uint=dm.getLadderProgressMaxByRank(rank);
        if(lo<1||hi>125||lo>hi||dm.getLadderRankByProgress(lo)!=rank||dm.getLadderRankByProgress(hi)!=rank)return null;
        var row:Object={progress:lo+(seed*13+17)%(hi-lo+1),wins:0,losses:0,streak:0,seed:seed};
        row.level=levelFor(row);return row;
    }
    private static function virtualRank(seed:int):int {
        var remaining:int=seed-FIRST_VIRTUAL;
        for(var rank:int=1;rank<=25;rank++){
            if(remaining<int(VIRTUAL_COUNTS[rank-1]))return rank;
            remaining-=int(VIRTUAL_COUNTS[rank-1]);
        }
        return 0;
    }
    // Existing v2 serialized row shape stays unchanged. Untouched virtual
    // profiles are generated on demand; only settled matches write a row.
    private static function lookup(s:Object,dm:Object,key:String):Object {
        if(!key)return null;
        if(s.rivals.rows.hasOwnProperty(key))return s.rivals.rows[key];
        var seed:int=virtualSeed(key);
        return seed>=FIRST_VIRTUAL?virtualRow(dm,seed,virtualRank(seed)):null;
    }
    // Display-only projection. Keep every legacy/internal BOT: key intact in
    // history, settlement and the stable virtual identity inverse. This
    // roster is explicitly marked LOCAL in the lobby and leaderboard.
    public static function displayNick(name:String):String {
        return name&&name.indexOf("BOT: ")==0?name.substr(5):name;
    }
    private static function newKey(serial:int):String {
        var digits:String="000"+String(serial);
        return NAMES[(serial-1)%NAMES.length]+"-A"+digits.substr(digits.length-3);
    }
    private static function validProgress(v:*):Boolean {
        var n:Number=Number(v);return v!=null&&isFinite(n)&&n==Math.floor(n)&&n>=1&&n<=125;
    }
    private static function validRow(row:Object):Boolean {
        if(!row||!validProgress(row.progress)||row.seed==null)return false;
        var seed:Number=Number(row.seed);
        return isFinite(seed)&&seed==Math.floor(seed)&&seed>=0&&seed<BOT_COUNT;
    }
    // Local simulated profile level is deterministic and monotonic; it is
    // display metadata only, not a native stat modifier or an online profile.
    private static function levelFor(row:Object):uint {
        return uint(Math.max(1,Math.min(250,1+Math.floor(Number(row.progress)*1.9)+int(row.seed)%7)));
    }
    private static function ensureLevel(row:Object):void {
        var level:Number=row.hasOwnProperty("level")?Number(row.level):0;
        if(!isFinite(level)||level<1||level>250||level!=Math.floor(level))row.level=levelFor(row);
        if(!isFinite(Number(row.streak)))row.streak=0;
    }
    // v1's eight local rivals keep their existing progress/history. Seed
    // six stable new identities in each exact native rank band, once only.
    // Background ranking activity is explicitly aggregate local simulation;
    // real guest-match history retains the existing transaction.
    public static function ensure(s:Object):void {
        if(s.rivals&&s.rivals.version==2&&s.rivals.rows){
            for each(var existing:Object in s.rivals.rows)if(validRow(existing))ensureLevel(existing);
            return;
        }
        var dm:Object=data(),band:Array=[];
        for(var rank:int=1;rank<=25;rank++){
            var lo:uint=dm.getLadderProgressBaseByRank(rank),hi:uint=dm.getLadderProgressMaxByRank(rank);
            if(lo<1||hi>125||lo>hi||dm.getLadderRankByProgress(lo)!=rank||dm.getLadderRankByProgress(hi)!=rank)
                throw Error("Native local rank table unavailable");
            band.push([lo,hi]);
        }
        var prior:Object=s.rivals&&s.rivals.rows?s.rivals.rows:null,rows:Object={};
        if(prior)for(var old:String in prior)rows[old]=prior[old];
        for(var i:int=0;i<NAMES.length;i++){
            var legacy:String=NAMES[i];
            if(!rows[legacy])rows[legacy]={progress:bound(s.progress+2*(i-3)),wins:0,losses:0};
            rows[legacy].seed=i;
        }
        for(rank=1;rank<=25;rank++)for(var j:int=0;j<BOTS_PER_RANK;j++){
            var serial:int=(rank-1)*BOTS_PER_RANK+j+1,key:String=newKey(serial);
            var bounds:Array=band[rank-1];
            var progress:int=int(bounds[0])+int(Math.round((Number(bounds[1])-Number(bounds[0]))*j/(BOTS_PER_RANK-1)));
            if(!rows[key])rows[key]={progress:progress,wins:0,losses:0,seed:NAMES.length+serial-1};
        }
        for each(var current:Object in rows)if(validRow(current))ensureLevel(current);
        s.rivals={version:2,rows:rows};
        // A fresh ledger may have old history; v1 already includes it.
        if(!prior&&s.history is Array)for each(var h:Object in s.history){
            if(h&&(h.result=="win"||h.result=="loss"))applyResult(s,String(h.opponent),h.result=="win",int(h.format));
        }
    }
    private static function keyFor(s:Object,opponent:String):String {
        if(!opponent||opponent.indexOf("BOT: ")!=0||!s.rivals||!s.rivals.rows)return null;
        var key:String=opponent.substr(5);
        if(s.rivals.rows.hasOwnProperty(key)||virtualSeed(key)>=FIRST_VIRTUAL)return key;
        // Resolve previous numeric match suffixes to the original legacy row.
        var match:Array=/^BOT: ([A-Za-z]+)(?: \d+)?$/.exec(opponent);
        return match&&NAMES.indexOf(match[1])>=0?String(match[1]):null;
    }
    public static function rivalProgress(s:Object,opponent:String):uint {
        ensure(s);
        var key:String=keyFor(s,opponent),row:Object=lookup(s,data(),key);
        return validRow(row)?uint(row.progress):0;
    }
    // Prefer a scheduled local profile of exactly the guest rank; bounded on-demand refill otherwise.
    // Stable sorted keys + match sequence rotate them; avoid immediate repeat
    // when at least two comparable rivals exist. No rank mutation to match.
    private static var populationScreen:Object,populationState:Object,populationKey:String="";
    public static function preparePopulation(s:Object,dm:Object,now:Number):void {
        ensure(s);LocalArenaPopulation.sync(s,dm,now,FIRST_VIRTUAL,VIRTUAL_COUNTS,virtualKey,virtualRow,validRow,LocalArena.progressAfter,levelFor);
    }
    public static function populationSummary(s:Object,dm:Object,now:Number):Object {
        return LocalArenaPopulation.summary(s,dm,now,validRow);
    }
    public static function refreshPopulationLobby(screen:Object,dm:Object,s:Object,force:Boolean=false):void {
        if(!screen||!s||s.pending||LocalArenaMatch.active)return;
        var now:Number=new Date().time,key:String=String(Math.floor(now/3600000))+":"+s.sequence;
        if(!force&&populationScreen===screen&&populationState===s&&populationKey==key)return;
        preparePopulation(s,dm,now);var pop:Object=populationSummary(s,dm,now);
        // One original-style activity counter. Use the existing simulated
        // ready schedule, never the static total roster or a live-user claim.
        var field:TextField=screen.txtPlayersInLobby as TextField;
        if(!field)return;
        var fmt:TextFormat=field.defaultTextFormat;
        field.text="ONLINE: "+pop.ready;
        field.setTextFormat(fmt);
        while(field.textWidth>field.width-6&&Number(fmt.size)>9){
            fmt.size=Number(fmt.size)-1;field.setTextFormat(fmt);
        }
        field.visible=true;
        if(dm.runAsMobile)screens().createMultipleTextsBitmap("menuMultiPlayerLadder_txtPlayersInLobby",[field],"",screen);
        populationScreen=screen;populationState=s;populationKey=key;
    }
    public static function select(s:Object,dm:Object,sequence:uint):Object {
        var now:Number=new Date().time;
        preparePopulation(s,dm,now);
        if(!validProgress(s.progress))return null;
        var ownRank:int=dm.getLadderRankByProgress(s.progress),pool:Array=[];
        for(var key:String in s.rivals.rows){
            var row:Object=s.rivals.rows[key];
            if(!validRow(row)||dm.getLadderRankByProgress(row.progress)!=ownRank||!LocalArenaPopulation.ready(int(row.seed),ownRank,now))continue;
            pool.push({nick:"BOT: "+key,progress:uint(row.progress),seed:uint(row.seed),level:uint(row.level)});
        }
        if(!pool.length){
            // Invite a same-rank simulated rival on demand when its normal
            // schedule has no ready rows; if the entire rank is exhausted,
            // first commit a bounded local qualifying batch. No cross-rank
            // guest match and no changes to guest rank or wallet.
            for(key in s.rivals.rows){
                row=s.rivals.rows[key];
                if(validRow(row)&&dm.getLadderRankByProgress(row.progress)==ownRank)
                    pool.push({nick:"BOT: "+key,progress:uint(row.progress),seed:uint(row.seed),level:uint(row.level)});
            }
            if(!pool.length&&LocalArenaPopulation.refillRank(s,dm,ownRank,validRow,LocalArena.progressAfter,levelFor))
                for(key in s.rivals.rows){
                    row=s.rivals.rows[key];
                    if(validRow(row)&&dm.getLadderRankByProgress(row.progress)==ownRank)
                        pool.push({nick:"BOT: "+key,progress:uint(row.progress),seed:uint(row.seed),level:uint(row.level)});
                }
            if(!pool.length)throw Error("No local rival ready at your rank. Try later.");
        }
        pool.sortOn("nick");
        if(pool.length>1&&s.history is Array&&s.history.length){
            var last:String=keyFor(s,String(s.history[s.history.length-1].opponent));
            if(last)for(var i:int=0;i<pool.length;i++)if(pool[i].nick=="BOT: "+last){pool.splice(i,1);break;}
        }
        // A prime stride below the exact 53-bit Number precision bound
        // spreads early matches over the whole sorted same-rank cohort,
        // instead of repeatedly selecting the first alphabetical handles.
        // Stable across retry/restart; previous actual rival still excluded.
        var slot:int=int((Number(sequence)*104729+Number(ownRank)*15485863)%pool.length);
        return pool[slot];
    }
    // Read-only candidate sample from the already prepared same-rank
    // league. Never call select/sync/ensure, materialize identities, change
    // rank/history or reserve a match for the cosmetic shadow animation.
    public static function previewRows(s:Object,dm:Object,excludedSeed:uint,now:Number):Array {
        var pool:Array=[],ready:Array=[],seen:Object={};
        if(!s||!s.rivals||!s.rivals.rows||!validProgress(s.progress))return pool;
        var rank:int=dm.getLadderRankByProgress(s.progress);
        for each(var row:Object in s.rivals.rows){
            if(!validRow(row)||uint(row.seed)===excludedSeed||seen[row.seed]||dm.getLadderRankByProgress(row.progress)!==rank)continue;
            seen[row.seed]=true;
            var level:Number=Number(row.level);
            if(!isFinite(level)||level<1||level>250||level!==Math.floor(level))level=levelFor(row);
            var view:Object={seed:uint(row.seed),progress:uint(row.progress),level:uint(level)};
            if(LocalArenaPopulation.ready(int(row.seed),rank,now))ready.push(view);else pool.push(view);
        }
        var result:Array=[];
        // Sample without replacement. Bound cost before consulting the live
        // imported-catalog validator; ready shadows first, same-rank reserve
        // shadows second if the ready cohort is unusually small.
        for each(var source:Array in [ready,pool]){
            while(source.length&&result.length<24){
                var slot:int=int(Math.random()*source.length);
                result.push(source.splice(slot,1)[0]);
            }
        }
        return result;
    }
    private static function applyResult(s:Object,opponent:String,playerWon:Boolean,playedFormat:int=0):void {
        var key:String=keyFor(s,opponent),r:Object=lookup(s,data(),key);
        if(!validRow(r))return;
        if(!s.rivals.rows.hasOwnProperty(key))s.rivals.rows[key]=r;
        if(playerWon){r.losses++;r.streak=Math.min(0,r.streak)-1;}
        else {r.wins++;r.streak=Math.max(0,r.streak)+1;}
        var protectionFormat:int=(playedFormat==1||playedFormat==2||playedFormat==3)?playedFormat:int(s.topFormat);
        r.progress=LocalArena.progressAfter(int(r.progress),int(r.streak),!playerWon,protectionFormat);
        if(!playerWon)r.level=Math.max(uint(r.level),levelFor(r));
    }
    // Existing high-water match guard owns settlement. Migrate once without
    // replaying an already-migrated v1 ledger or counting a fresh history twice.
    public static function record(s:Object,opponent:String,playerWon:Boolean,playedFormat:int=0):void {
        var fresh:Boolean=!s.rivals||!s.rivals.rows;
        ensure(s);if(fresh)return;
        applyResult(s,opponent,playerWon,playedFormat);
    }
    private static var localRows:Object={};
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    public static function open(screen:Object):void {
        if(LocalArenaMatch.active)return;
        var dm:Object=data(),s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s)return;
        preparePopulation(s,dm,new Date().time);
        var rows:Array=[{nick:"YOU",progress:int(s.progress),wins:int(s.wins),losses:int(s.losses),local:true}];
        for(var name:String in s.rivals.rows) {
            var r:Object=s.rivals.rows[name];if(!validRow(r))continue;
            rows.push({nick:"BOT: "+name,progress:int(r.progress),wins:int(r.wins),losses:int(r.losses),seed:uint(r.seed),level:uint(r.level),local:false,
                simulatedRankedWins:uint(r.simulatedRankedWins),simulatedRankedLosses:uint(r.simulatedRankedLosses),
                simulatedPracticeWins:uint(r.simulatedPracticeWins),simulatedPracticeLosses:uint(r.simulatedPracticeLosses)});
        }

        rows.sort(function(a:Object,b:Object):Number {
            if(a.progress!=b.progress)return b.progress-a.progress;
            return a.nick<b.nick?-1:a.nick>b.nick?1:0;
        });
        // Native leaderboard renderer expects typed rows, in-memory only.
        var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMPlayerRankingListData") as Class;
        var list:Object={};localRows={};
        var own:int=0;
        for(var pos:int=0;pos<rows.length;pos++)if(rows[pos].local){own=pos;break;}
        // Global placement is accurate, but instantiate at most 101 native
        // UI rows: first 50 plus 25 neighbours on each side of the guest.
        for(var i:int=0;i<rows.length;i++){
            if(i>=50&&Math.abs(i-own)>25)continue;
            var row:Object=rows[i],item:Object=new C(),id:Number=row.local?dm.userID:91000+row.seed;
            if(!row.local&&row.seed>=FIRST_VIRTUAL)id=192000+row.seed;
            item.playerID=id;item.playerName=row.local?row.nick:displayNick(row.nick);item.overallRank=i+1;
            item.ladderProgress=row.progress;item.arenaPoints=row.progress;
            item.level=row.local?dm.myProfile.level:row.level;item.isOnline=false;
            list[id]=item;localRows[id]=row;
        }
        dm.rankingList_weekly=list;
        dm.rankingList_online={};
        // Native CLANS list includes only an actually created offline clan.
        // Ghosts are roster members, not fabricated ranked points or online users.
        dm.clanMaxMembers=24; // current original capture and existing local clan cap
        dm.clansRankingList={};
        var clan:Object=dm.guestSharedObject.data.mechLocalClan;
        if(clan&&clan.version==1&&clan.members is Array&&String(clan.name).length>=3){
            var Clan:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMClanRankingListData") as Class;
            var typed:Object=new Clan();typed.clanID=92000;typed.rank=1;typed.clanName=String(clan.name);
            typed.leaderName="YOU";typed.leaderID=dm.userID;typed.members=Math.min(24,clan.members.length+1);
            typed.arenaPoints=s.progress;typed.ladderProgress=s.progress;typed.flag="";
            dm.clansRankingList[typed.clanID]=typed;
            localRows[typed.clanID]={clan:true,nick:typed.clanName,progress:s.progress,members:typed.members};
        }
        screens().screenTransitionsManager.communityRankingListClicked(true,false);
    }
    public static function decorate(screen:Object):void {
        // Local weekly countdown; neither remote reset nor official standings.
        var dm:Object=data(),s:Object=dm.guestSharedObject.data.mechLocalArena,pop:Object=populationSummary(s,dm,new Date().time);
        screen.txtTitle.text=screen.getRankingType()=="clans"?"CLAN RANKING":"RIVALS: "+pop.count;
        LocalArenaSeason.refreshLeague(screen);
        screen.btnClans.enableMe();screen.mcShowOnline.visible=screen.getRankingType()!="clans";
        screen.mcShowOnline.mouseEnabled=false;screen.mcShowOnline.mouseChildren=false;screen.mcShowOnline.alpha=0.5;
        screen.btnPrizeList.visible=true;screen.txtPrizeList.visible=true;
        if(data().runAsMobile){
            var sm:Object=screens();
            sm.createMultipleTextsBitmap("rankingList_title",[screen.txtTitle],"",screen);
            sm.createMultipleTextsBitmap("rankingList_countdown",[screen.txtCountdown],"",screen);
        }
    }
    public static function inspect(id:Number):void {
        var r:Object=localRows[id];if(!r)return;
        if(r.clan){screens().screenConfirmation.displayCustomMessage(r.nick+"<BR>"+r.members+"/24 local members<BR>Offline clan, no live ranking.");return;}
        screens().screenConfirmation.displayCustomMessage(displayNick(r.nick)+"<BR>Rank "+data().getLadderRankByProgress(r.progress)+" • Progress "+r.progress+"/125<BR>"+r.wins+" W / "+r.losses+" L<BR>Local records; aggregate simulation: "+(uint(r.simulatedRankedWins)+uint(r.simulatedRankedLosses))+" ranked, "+(uint(r.simulatedPracticeWins)+uint(r.simulatedPracticeLosses))+" practice.");
    }
}
}
