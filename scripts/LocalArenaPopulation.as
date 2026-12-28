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
    public static function sync(s:Object,dm:Object,now:Number,first:int,counts:Array,keyFor:Function,rowFor:Function,valid:Function):Boolean {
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
        try{
            s.rivals.rows=rows;s.population={version:1,day:today,joined:joined};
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
