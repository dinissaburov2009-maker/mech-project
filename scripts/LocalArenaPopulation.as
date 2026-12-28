package {
public class LocalArenaPopulation {
    public static const TARGET:int=2500,SOFT_LIMIT:int=2700;
    private static const DAY:Number=86400000,HOUR:Number=3600000;
    private static const MAX_DAY:int=365250;
    private static function dayAt(t:Number):int{return isFinite(t)&&t>=0&&t<DAY*MAX_DAY?int(Math.floor(t/DAY)):-1;}
    private static function hash(seed:int,day:int,salt:int):int {var n:Number=(Number(seed)*48271+Number(day)*196613+Number(salt)*104729+1)%2147483647;return int((n*48271)%2147483647);}
    private static function gcd(a:int,b:int):int {while(b){var t:int=a%b;a=b;b=t;}return a;}
    private static function stride(c:int):int {var x:int=97;while(gcd(x,c)!=1)x++;return x;}
    public static function ready(seed:int,rank:int,now:Number):Boolean {
        var day:int=dayAt(now);if(seed<0||seed>=5000||rank<1||rank>25||day<0)return false;
        var hour:int=int(Math.floor(now/HOUR)%24),dow:int=(day+4)%7,off:int=rank<=5?5:rank<=10?9:rank<=15?13:rank<=20?17:22;
        if(hash(seed,day,7)%100<off)return false;
        var start:int=(hash(seed,0,1)%24+hash(seed,day,2)%3+23)%24,len:int=(rank<=5?10:rank<=10?8:rank<=15?6:rank<=20?5:4)+hash(seed,day,3)%3+(dow==0||dow==6?1:0);
        return (hour-start+24)%24<len || hash(seed,day,4)%3==0&&(hour-start+36)%24<(rank<=5?3:2);
    }
    public static function summary(s:Object,dm:Object,now:Number,valid:Function):Object {
        var count:int=0,available:int=0;
        if(s&&s.rivals&&s.rivals.rows)for each(var row:Object in s.rivals.rows)if(valid(row)){count++;if(ready(int(row.seed),dm.getLadderRankByProgress(row.progress),now))available++;}
        return {count:count,ready:available};
    }
    // Compact deterministic LOCAL league simulation. These are aggregate
    // simulated rank results, not native battles, online users or replays.
    // One representative pair per rival/day at most. Preserve bot star mass,
    // use one-star local background outcomes (no streak bonus), and never
    // alter guest history, economy, inventory or the real-match ledger.
    private static function activityBudget(seed:int,rank:int,day:int):int {
        var off:int=rank<=5?5:rank<=10?9:rank<=15?13:rank<=20?17:22;
        if(hash(seed,day,7)%100<off)return 0;
        var trait:int=hash(seed,0,31)%100,n:int=hash(seed,day,32);
        if(rank<=5){if(trait<10)return 60+n%41;if(trait<35)return 25+n%26;return 6+n%19;}
        if(rank<=10){if(trait<8)return 35+n%31;return 6+n%25;}
        if(rank<=15)return 3+n%22;
        if(rank<=20)return 2+n%15;
        return 1+n%9;
    }
    private static function counter(row:Object,key:String):Number {
        var n:Number=row.hasOwnProperty(key)?Number(row[key]):0;
        return isFinite(n)&&n>=0&&n<=2147483647&&n==Math.floor(n)?n:-1;
    }
    // Condensed LOCAL practice activity, no individual native battle or
    // rank/reward event. Pair equal-rank neighbours with similar activity
    // budgets once per day; one simulated win always equals one simulated loss.
    // These counters are separate from ranked W/L, streaks and actual history.
    private static function activityResults(rows:Object,dm:Object,day:int,valid:Function):int {
        var cohorts:Array=[],budgets:Object={},seen:Object={},rank:int,key:String,played:int=0;
        for(rank=1;rank<=25;rank++)cohorts.push([]);
        for(key in rows){
            var row:Object=rows[key];if(!valid(row)||seen[row.seed])continue;
            rank=dm.getLadderRankByProgress(row.progress);if(rank<1||rank>25)continue;
            seen[row.seed]=true;
            if(row.hasOwnProperty("simulatedActivityDay")){
                var last:Number=counter(row,"simulatedActivityDay");
                if(last<0||last>=MAX_DAY||last>=day)continue;
            }
            var budget:int=activityBudget(int(row.seed),rank,day);
            if(budget>0){budgets[key]=budget;cohorts[rank-1].push(key);}
        }
        for(rank=1;rank<=25;rank++){
            var pool:Array=cohorts[rank-1];
            pool.sort(function(a:String,b:String):Number {
                var d:int=int(budgets[b])-int(budgets[a]);if(d!=0)return d;
                var x:int=hash(int(rows[a].seed),day,33),y:int=hash(int(rows[b].seed),day,33);
                return x!=y?x-y:int(rows[a].seed)-int(rows[b].seed);
            });
            for(var i:int=0;i+1<pool.length;i+=2){
                var ak:String=pool[i],bk:String=pool[i+1],a:Object=rows[ak],b:Object=rows[bk];
                var aw:Number=counter(a,"simulatedPracticeWins"),al:Number=counter(a,"simulatedPracticeLosses"),
                    bw:Number=counter(b,"simulatedPracticeWins"),bl:Number=counter(b,"simulatedPracticeLosses");
                if(Math.min(aw,al,bw,bl)<0)continue;
                var n:int=Math.min(int(budgets[ak]),int(budgets[bk]));
                var spread:int=Math.max(1,int(n/4)),wins:int=Math.max(0,Math.min(n,int(n/2)+hash(int(a.seed),day,34)%(2*spread+1)-spread));
                if(Math.max(aw+wins,al+n-wins,bw+n-wins,bl+wins)>2147483647)continue;
                a=cloneRow(a);b=cloneRow(b);
                a.simulatedPracticeWins=aw+wins;a.simulatedPracticeLosses=al+n-wins;
                b.simulatedPracticeWins=bw+n-wins;b.simulatedPracticeLosses=bl+wins;
                a.simulatedActivityDay=day;b.simulatedActivityDay=day;
                a.simulatedPracticeToday=n;b.simulatedPracticeToday=n;
                rows[ak]=a;rows[bk]=b;played+=n;
            }
        }
        return played;
    }
    private static function cloneRow(row:Object):Object {
        var copy:Object={};for(var key:String in row)copy[key]=row[key];return copy;
    }
    private static function balancedPair(rows:Object,winKey:String,loseKey:String,dm:Object,format:int,valid:Function,progressFor:Function,levelFor:Function,stayInRank:Boolean):Boolean {
        if(winKey==loseKey)return false;
        var a:Object=rows[winKey],b:Object=rows[loseKey];
        if(!valid(a)||!valid(b)||a.seed==b.seed)return false;
        var ar:int=dm.getLadderRankByProgress(a.progress),br:int=dm.getLadderRankByProgress(b.progress);
        if(ar<1||ar>25||br<1||br>25||Math.abs(ar-br)>1)return false;
        var ap:int=progressFor(int(a.progress),1,true,format),bp:int=progressFor(int(b.progress),-1,false,format);
        if(ap!=int(a.progress)+1||bp!=int(b.progress)-1)return false;
        if(stayInRank&&(dm.getLadderRankByProgress(ap)!=ar||dm.getLadderRankByProgress(bp)!=br))return false;
        // Reject corrupt counters rather than renumbering an existing identity.
        if(!isFinite(Number(a.wins))||!isFinite(Number(b.losses))||Number(a.wins)<0||Number(b.losses)<0||Number(a.wins)>=2147483647||Number(b.losses)>=2147483647)return false;
        var sw:Number=counter(a,"simulatedRankedWins"),sl:Number=counter(b,"simulatedRankedLosses");
        if(sw<0||sl<0||Math.max(sw,sl)>=2147483647)return false;
        a=cloneRow(a);b=cloneRow(b);
        a.simulatedRankedWins=sw+1;b.simulatedRankedLosses=sl+1;
        a.progress=ap;b.progress=bp;a.wins++;b.losses++;
        a.streak=Math.max(0,int(a.streak))+1;b.streak=Math.min(0,int(b.streak))-1;
        a.level=Math.max(uint(a.level),uint(levelFor(a)));
        rows[winKey]=a;rows[loseKey]=b;
        return true;
    }
    // Persist only a tiny, deterministic representative sample of actual
    // successful local ranked pairs. Nothing is visible before the population
    // transaction commits; no native battle, replay, or guest reward is made.
    private static const AMBIENT_MAX:int=10;
    private static function rememberPair(sample:Array,rows:Object,day:int,winner:String,loser:String):void {
        if(!sample||!rows[winner]||!rows[loser])return;
        var a:int=int(rows[winner].seed),b:int=int(rows[loser].seed);
        if(a<0||a>=5000||b<0||b>=5000||a==b)return;
        sample.push({day:day,winner:winner,loser:loser,winnerSeed:a,loserSeed:b});
        sample.sort(function(x:Object,y:Object):Number {
            var px:int=hash(int(x.winnerSeed)+5000*int(x.loserSeed),day,67);
            var py:int=hash(int(y.winnerSeed)+5000*int(y.loserSeed),day,67);
            return px!=py?px-py:int(x.winnerSeed)-int(y.winnerSeed);
        });
        if(sample.length>AMBIENT_MAX)sample.pop();
    }
    // Old v1 population saves have no sample. Do not synthesize history from
    // their aggregate counters. Corrupt/stale/missing rows are safely ignored.
    // Read-only, current day only; rotate a bounded pair of entries each hour.
    public static function ambientPairs(s:Object,now:Number):Array {
        var day:int=dayAt(now),out:Array=[],eligible:Array=[],seen:Object={};
        if(day<0||!s||!s.population||s.population.version!==1||s.population.day!==day||
           !(s.population.feed is Array)||s.population.feed.length>AMBIENT_MAX||!s.rivals||!s.rivals.rows)return out;
        var rows:Object=s.rivals.rows;
        for each(var pair:Object in s.population.feed){
            if(!pair||pair.day!==day||!(pair.winner is String)||!(pair.loser is String)||pair.winner==pair.loser||
               !rows.hasOwnProperty(pair.winner)||!rows.hasOwnProperty(pair.loser))continue;
            var a:Object=rows[pair.winner],b:Object=rows[pair.loser];
            if(!a||!b||pair.winnerSeed!==a.seed||pair.loserSeed!==b.seed||
               !isFinite(Number(a.seed))||!isFinite(Number(b.seed))||a.seed<0||a.seed>=5000||b.seed<0||b.seed>=5000||
               Number(a.seed)!=Math.floor(Number(a.seed))||Number(b.seed)!=Math.floor(Number(b.seed))||
               a.seed==b.seed||counter(a,"simulatedRankedWins")<1||counter(b,"simulatedRankedLosses")<1)continue;
            var token:String=String(a.seed)+":"+String(b.seed);
            if(seen[token])continue;
            seen[token]=true;eligible.push({winner:String(pair.winner),loser:String(pair.loser)});
        }
        if(!eligible.length)return out;
        var offset:int=int(Math.floor(now/HOUR)%eligible.length);
        for(var i:int=0;i<Math.min(2,eligible.length);i++)out.push(eligible[(offset+i)%eligible.length]);
        return out;
    }
    private static function dailyResults(rows:Object,dm:Object,day:int,format:int,valid:Function,progressFor:Function,levelFor:Function,sample:Array=null):int {
        var cohorts:Array=[],rank:int,key:String,seen:Object={},made:int=0;
        for(rank=1;rank<=25;rank++)cohorts.push([]);
        for(key in rows){
            var row:Object=rows[key];if(!valid(row)||seen[row.seed])continue;
            rank=dm.getLadderRankByProgress(row.progress);if(rank<1||rank>25)continue;
            seen[row.seed]=true;cohorts[rank-1].push(key);
        }
        // Beginner loss protection prevents a balanced ranked pair. A protected
        // or cap-bound pair is skipped, rather than inventing extra stars.
        for(rank=1;rank<=19;rank++){
            var pool:Array=cohorts[rank-1];
            pool.sort(function(a:String,b:String):Number {
                var x:int=hash(int(rows[a].seed),day,21),y:int=hash(int(rows[b].seed),day,21);
                return x!=y?x-y:int(rows[a].seed)-int(rows[b].seed);
            });
            for(var i:int=0;i+1<pool.length;i+=2){
                var left:String=pool[i],right:String=pool[i+1];
                var reverse:Boolean=hash(int(rows[left].seed),day,22)%2==0;
                var winner:String=reverse?right:left,loser:String=reverse?left:right;
                if(balancedPair(rows,winner,loser,dm,format,valid,progressFor,levelFor,true)){
                    made++;
                    rememberPair(sample,rows,day,winner,loser);
                }
            }
        }
        return made;
    }
    // A long strong-guest streak can exhaust an entire rank because only
    // guest matches demote actual opponents. Qualifying results redistribute
    // existing rival stars in bounded local batches. Never invent a rank,
    // create an identity or adjust the guest. Commit only a successful batch.
    private static function qualify(rows:Object,dm:Object,target:int,format:int,valid:Function,progressFor:Function,levelFor:Function,budget:Object=null):Boolean {
        if(target<1||target>19)return false;
        if(!budget)budget={left:126};
        var candidates:Array=[],key:String,row:Object;
        for(key in rows){
            row=rows[key];if(!valid(row))continue;
            var rank:int=dm.getLadderRankByProgress(row.progress);
            if(rank==target)return false;
            if(rank>target&&rank<=19)candidates.push(key);
        }
        candidates.sort(function(a:String,b:String):Number {
            var d:int=int(rows[b].progress)-int(rows[a].progress);return d!=0?d:int(rows[a].seed)-int(rows[b].seed);
        });
        if(!candidates.length)return false;
        var win:String=candidates[0];
        // At most eighteen adjoining bands, each <= seven stars. Stop at
        // 126 representative results; ordinary rank1 refill is one or a few.
        while(int(budget.left)>0){
            row=rows[win];rank=dm.getLadderRankByProgress(row.progress);
            if(rank==target)return true;
            if(rank<=target||rank>19)return false;
            var donors:Array=[];
            for(key in rows){
                if(key==win)continue;
                var donor:Object=rows[key];if(!valid(donor)||donor.seed==row.seed)continue;
                var dr:int=dm.getLadderRankByProgress(donor.progress);
                if(dr>=1&&dr<=19&&Math.abs(dr-rank)<=1&&progressFor(int(donor.progress),-1,false,format)==int(donor.progress)-1)donors.push(key);
            }
            donors.sort(function(a:String,b:String):Number {
                var ra:int=dm.getLadderRankByProgress(rows[a].progress),rb:int=dm.getLadderRankByProgress(rows[b].progress);
                var da:int=Math.abs(ra-rank),db:int=Math.abs(rb-rank);
                var delta:int=da-db;if(delta!=0)return delta;delta=int(rows[b].progress)-int(rows[a].progress);return delta!=0?delta:int(rows[a].seed)-int(rows[b].seed);
            });
            if(!donors.length){
                // An intervening empty cohort can be rebuilt first from the
                // next lower band. All nested pairs share one hard budget.
                if(rank>=19||!qualify(rows,dm,rank+1,format,valid,progressFor,levelFor,budget))return false;
                continue;
            }
            if(!balancedPair(rows,win,donors[0],dm,format,valid,progressFor,levelFor,false))return false;
            budget.left--;
        }
        return dm.getLadderRankByProgress(rows[win].progress)==target;
    }
    public static function refillRank(s:Object,dm:Object,target:int,valid:Function,progressFor:Function,levelFor:Function):Boolean {
        if(!s||!s.rivals||!s.rivals.rows||s.pending||!dm||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||(dm.gameType!=1&&dm.gameType!=2)||!dm.guestSharedObject||dm.guestSharedObject.data.mechLocalArena!==s)return false;
        var oldRows:Object=s.rivals.rows,rows:Object={};
        for(var name:String in oldRows)rows[name]=oldRows[name];
        if(!qualify(rows,dm,target,int(s.topFormat),valid,progressFor,levelFor))return false;
        try{
            s.rivals.rows=rows;
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Local rank refill storage unavailable");
            return true;
        }catch(e:Error){
            s.rivals.rows=oldRows;
            try{dm.guestSharedObject.flush();}catch(rollback:Error){trace("Local rank refill rollback",rollback.message);}
            throw e;
        }
        return false;
    }
    public static function sync(s:Object,dm:Object,now:Number,first:int,counts:Array,keyFor:Function,rowFor:Function,valid:Function,progressFor:Function=null,levelFor:Function=null):Boolean {
        var today:int=dayAt(now);
        if(today<0||!s||!s.rivals||!s.rivals.rows||s.pending||!dm||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||(dm.gameType!=1&&dm.gameType!=2)||!dm.guestSharedObject||dm.guestSharedObject.data.mechLocalArena!==s)return false;
        var prior:*=s.hasOwnProperty("population")?s.population:undefined;
        if(prior!==undefined&&(!prior||prior.version!==1||!isFinite(Number(prior.day))||Number(prior.day)!=Math.floor(Number(prior.day))||Number(prior.day)<0||Number(prior.day)>=MAX_DAY||!isFinite(Number(prior.joined))||Number(prior.joined)!=Math.floor(Number(prior.joined))||Number(prior.joined)<0||Number(prior.joined)>SOFT_LIMIT-TARGET))throw Error("Invalid local population ledger");
        if(prior!==undefined&&today<=Number(prior.day))return false;
        if(first!=158||!counts||counts.length!=25)throw Error("Local identity catalog changed");
        var total:int=0;for each(var c:int in counts){if(c<1)throw Error("Invalid cohort");total+=c;}
        if(total!=4842)throw Error("Local identity catalog changed");
        var oldRows:Object=s.rivals.rows,rows:Object={},occupied:Object={},size:int=0;
        for(var name:String in oldRows)rows[name]=oldRows[name];
        for each(var row:Object in rows)if(valid(row)){size++;occupied[int(row.seed)]=true;}
        var joined:int=prior===undefined?0:int(prior.joined),firstSeed:int=first,prefix:int=0,rank:int,i:int,seed:int,step:int,offset:int;
        if(prior===undefined&&size<TARGET){
            for(rank=1;rank<=25&&size<TARGET;rank++){
                c=int(counts[rank-1]);
                var quota:int=int(Math.floor(Number(prefix+c)*(TARGET-first)/total)-Math.floor(Number(prefix)*(TARGET-first)/total)),have:int=0;
                for(i=0;i<c;i++)if(occupied[firstSeed+i])have++;
                step=stride(c);offset=hash(rank,0,9)%c;
                for(i=0;i<c&&have<quota&&size<TARGET;i++){
                    seed=firstSeed+(offset+i*step)%c;if(occupied[seed])continue;
                    name=String(keyFor(seed));if(rows.hasOwnProperty(name))continue;
                    row=rowFor(dm,seed,rank);if(!valid(row))throw Error("Invalid local population profile");
                    rows[name]=row;occupied[seed]=true;have++;size++;
                }
                firstSeed+=c;prefix+=c;
            }
            firstSeed=first;
            for(rank=1;rank<=25&&size<TARGET;rank++){
                c=int(counts[rank-1]);
                for(i=0;i<c&&size<TARGET;i++){
                    seed=firstSeed+i;if(occupied[seed])continue;
                    name=String(keyFor(seed));if(rows.hasOwnProperty(name))continue;
                    row=rowFor(dm,seed,rank);if(!valid(row))throw Error("Invalid local population profile");
                    rows[name]=row;occupied[seed]=true;size++;
                }
                firstSeed+=c;
            }
        }else if(prior!==undefined&&size<SOFT_LIMIT){
            var begin:int=Math.max(int(prior.day)+1,today-6),low:int=int(counts[24]),start:int=first+total-low,beginnerCount:int=0,beginnerReady:int=0;
            for each(row in rows)if(valid(row)&&dm.getLadderRankByProgress(row.progress)==25){beginnerCount++;if(ready(int(row.seed),25,now))beginnerReady++;}
            var beginnerTarget:int=int(Math.ceil(Number(low)*(TARGET-first)/total))+6,deficit:int=beginnerCount<int(beginnerTarget*.85)?beginnerTarget-beginnerCount:beginnerReady<4?4-beginnerReady:0,budget:int=0;
            for(var day:int=begin;day<=today;day++)budget+=2+hash(0,day,13)%4;
            budget=Math.min(budget,deficit,SOFT_LIMIT-size,SOFT_LIMIT-TARGET-joined);
            step=stride(low);offset=hash(25,today,11)%low;
            var progress:int=dm.getLadderProgressBaseByRank(25);
            if(progress<1||progress>125||dm.getLadderRankByProgress(progress)!=25)throw Error("Original beginner rank unavailable");
            for(i=0;i<low&&budget>0;i++){
                seed=start+(offset+i*step)%low;if(occupied[seed])continue;
                name=String(keyFor(seed));if(rows.hasOwnProperty(name))continue;
                row=rowFor(dm,seed,25);row.progress=progress;row.level=1+seed%7;
                if(!valid(row))throw Error("Invalid local recruit");
                rows[name]=row;occupied[seed]=true;size++;joined++;budget--;
            }
        }
        var feed:Array=[];
        if(prior!==undefined&&progressFor!=null&&levelFor!=null){
            var firstDay:int=Math.max(int(prior.day)+1,today-6);
            for(var simulatedDay:int=firstDay;simulatedDay<=today;simulatedDay++){
                dailyResults(rows,dm,simulatedDay,int(s.topFormat),valid,progressFor,levelFor,simulatedDay==today?feed:null);
                activityResults(rows,dm,simulatedDay,valid);
            }
        }
        try{
            s.rivals.rows=rows;s.population={version:1,day:today,joined:joined,feed:feed};
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Local population storage unavailable");
            return true;
        }catch(e:Error){
            s.rivals.rows=oldRows;if(prior===undefined)delete s.population;else s.population=prior;
            try{dm.guestSharedObject.flush();}catch(rollback:Error){trace("Local population rollback",rollback.message);}
            throw e;
        }
        return false;
    }
}
}
