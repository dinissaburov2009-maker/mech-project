// Disabled offline Clan War rules and evidence model. No live socket, fake
// online rank, item grants, native battle launch, save or wallet mutation.
// Config comes from the existing game's captured non-player general settings;
// native manager formula is exact for max score / aggregation / prize preview.
// Battle score itself is explicitly a local hypothesis, not a server formula.
package {
public class LocalClanWarModel {
    public static const SCOPE:String="local-clan-war-v1";
    public static const POLICY:String="war-local-damage-v1";
    private static const MAX:Number=2147483647;
    private static const MAX_SCORE:Number=1000000;
    private static const DAY:Number=86400000;
    private static const SLOTS:Array=["torso","leg","sideWeapon","sideWeapon","sideWeapon","sideWeapon","topWeapon","topWeapon",
        "module","module","module","module","module","module","module","module","drone","teleport","charge","harpoon","shield","perk"];
    private static const TIERS:Array=["D","C","B","A","S","S+"];
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=lo&&n<=hi;
    }
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function copy(x:Object):Object {return JSON.parse(JSON.stringify(x));}
    private static function key(v:*):Boolean {return v is String&&/^[A-Za-z0-9._:-]{1,120}$/.test(v);}
    private static function same(a:Object,b:Object):Boolean {return JSON.stringify(a)===JSON.stringify(b);}
    // The existing original_server_data.json stores this as JSON text.
    // Read through the native settings adapter; do not infer missing values.
    public static function settings(settings:Object):Object {
        need(settings&&settings.clanWarsData!=null&&settings.itemPROffset!=null&&settings.mechBuildsMinXPLevel!=null,
            "Clan War source settings unavailable");
        var c:Object=settings.clanWarsData is String?JSON.parse(settings.clanWarsData):settings.clanWarsData;
        need(c&&c.rewards&&c.daysToPhases,"Incomplete Clan War settings");
        var phases:Array=[];
        for(var i:int=1;i<=7;i++){need(c.daysToPhases.hasOwnProperty(String(i)),"Missing Clan War phase");phases.push(Number(c.daysToPhases[i]));}
        var out:Object={version:1,policy:POLICY,minMembers:Number(c.minMembersForWar),maxMembers:24,
            attacks:Number(c.numOfAttacksPerPlayer),hpPart:Number(c.attackerHPScorePart),multiplier:Number(c.powerRatingToScoreMultiplier),
            prOffset:Number(settings.itemPROffset),level:Number(settings.mechBuildsMinXPLevel),phases:phases,
            coinRatio:Number(c.rewards.scoreToClanCoinsRatio)};
        need(validSettings(out),"Unsupported Clan War settings; preserve prior policy");
        return out;
    }
    public static function validSettings(s:Object):Boolean {
        // This review binds the observed settings revision, not arbitrary
        // changes to the game economy. New revisions need explicit review.
        return s&&s.version===1&&s.policy===POLICY&&s.minMembers===5&&s.maxMembers===24&&s.attacks===3&&
            s.hpPart===0.25&&s.multiplier===100&&s.prOffset===22&&s.level===50&&s.coinRatio===0.002&&
            same(s.phases,[0,0,0,1,1,2,2]);
    }
    public static function clockAt(now:Number,anchor:Number):Object {
        need(integral(now,0,8640000000000000)&&integral(anchor,0,8640000000000000)&&now>=anchor,"Invalid local War epoch");
        var d:Number=Math.floor((now-anchor)/DAY),week:Number=Math.floor(d/7),day:int=int(d%7)+1;
        need(integral(week,0,MAX),"Local War clock exhausted");
        return {week:week,day:day,phase:day<=3?0:day<=5?1:2,nextDay:anchor+(d+1)*DAY};
    }
    // ClanWarPlayerData.arrayStructure order, raw ItemCache IDs + optional
    // paint. Max points formula is exactly BMClanWarsManager.getTeamMaxScore:
    // ceil(sum((powerRating+itemPROffset)*weight)/multiplier) PER MECH.
    // Actual competitive eligibility, damage stats and owning inventory are
    // still independently checked by native owner, not inferred from weight.
    public static function team(rows:Array,items:Object,s:Object):Object {
        need(validSettings(s)&&items&&rows is Array&&rows.length===3,"A valid three-mech lineup is required");
        var caps:Array=[],weights:Array=[],lineup:Array=[];
        for each(var mech:Array in rows){
            need(mech is Array&&mech.length===SLOTS.length,"Invalid Clan War lineup shape");
            var sum:Number=0,weight:Number=0,parts:Array=[];
            for(var i:int=0;i<mech.length;i++){
                var part:Array=mech[i];
                need(part is Array&&part.length===2&&integral(part[0],0,65535)&&integral(part[1],0,255),"Invalid Clan War item/paint");
                if(part[0]===0){need(i>1&&part[1]===0,"Missing native body");parts.push([0,0]);continue;}
                var item:Object=items[part[0]];
                need(item&&item.itemID===part[0]&&item.type===SLOTS[i]&&integral(item.powerRating,0,1000)&&
                    integral(item.weight,0,100000),"Unknown native Clan War item");
                sum+=(item.powerRating+s.prOffset)*item.weight;weight+=item.weight;
                parts.push([part[0],part[1]]);
            }
            var cap:Number=Math.ceil(sum/s.multiplier);
            need(integral(cap,1,MAX_SCORE),"Invalid native war score cap");
            caps.push(cap);weights.push(weight);lineup.push(parts);
        }
        return {caps:caps,weights:weights,lineup:lineup,signature:JSON.stringify(lineup)};
    }
    public static function validTeam(t:Object):Boolean {
        if(!t||!(t.caps is Array)||t.caps.length!==3||!(t.weights is Array)||t.weights.length!==3||
            !(t.lineup is Array)||t.lineup.length!==3||t.signature!==JSON.stringify(t.lineup))return false;
        for(var i:int=0;i<3;i++){
            if(!integral(t.caps[i],1,MAX_SCORE)||!integral(t.weights[i],1,2200000)||!(t.lineup[i] is Array)||t.lineup[i].length!==SLOTS.length)return false;
            for(var j:int=0;j<SLOTS.length;j++){
                var p:Array=t.lineup[i][j];
                if(!(p is Array)||p.length!==2||!integral(p[0],0,65535)||!integral(p[1],0,255)||
                    (p[0]===0&&(j<=1||p[1]!==0)))return false;
            }
        }
        return true;
    }
    // On cold load, rebuild each frozen lineup's native score vector from
    // current original catalog. Never accept a saved cap edited independently.
    public static function verifyRoster(s:Object,items:Object):Boolean {
        if(!valid(s))return false;
        try{
            for each(var p:Object in s.allies.concat(s.enemies))if(!verifiedTeam(p.team,items,s.settings))return false;
            for each(var a:Object in s.attacks)if(a.offense&&!verifiedTeam(a.offense,items,s.settings))return false;
            if(s.pending&&s.pending.offense&&!verifiedTeam(s.pending.offense,items,s.settings))return false;
        }catch(e:Error){return false;}
        return true;
    }
    private static function verifiedTeam(t:Object,items:Object,s:Object):Boolean {
        var actual:Object=team(t.lineup,items,s);
        return same(actual.caps,t.caps)&&same(actual.weights,t.weights)&&actual.signature===t.signature;
    }
    private static function total(a:Array):Number {var n:Number=0;for each(var v:Number in a)n+=v;return n;}
    private static function hpOK(a:*,b:*):Boolean {
        if(!(a is Array)||!(b is Array)||a.length!==3||b.length!==3)return false;
        for(var i:int=0;i<3;i++)if(!integral(a[i],1,MAX_SCORE)||!integral(b[i],0,a[i]))return false;
        return true;
    }
    // Model partial damage by each defender mech's own native cap. Original
    // settings express attacker HP part=.25 but server implementation absent.
    // The deliberately conservative LOCAL rule multiplies earned damage
    // by (.75 + .25 * surviving own HP fraction); no damage => zero.
    // The driver MUST read all 3 real slots (incl reserves) at battle start
    // and terminal; the replay's currently selected mech alone is insufficient.
    public static function estimate(caps:Array,ownStart:Array,ownEnd:Array,enemyStart:Array,enemyEnd:Array,outcome:String,s:Object):Object {
        if(!validSettings(s)||!(caps is Array)||caps.length!==3||!hpOK(ownStart,ownEnd)||!hpOK(enemyStart,enemyEnd)||
            ["win","loss","quit"].indexOf(outcome)<0)return null;
        for each(var cap:* in caps)if(!integral(cap,1,MAX_SCORE))return null;
        var own:Number=total(ownEnd),enemy:Number=total(enemyEnd);
        if(outcome==="win"&&(enemy!==0||own===0)||outcome==="loss"&&(own!==0||enemy===0))return null;
        var raw:Number=0;
        for(var i:int=0;i<3;i++)raw+=caps[i]*(enemyStart[i]-enemyEnd[i])/enemyStart[i];
        var factor:Number=1-s.hpPart+s.hpPart*own/total(ownStart);
        var points:Number=outcome==="quit"?0:Math.floor(raw*factor);
        // No floating-point final-score overshoot.
        points=Math.max(0,Math.min(total(caps),points));
        return {score:points,cap:total(caps),ownHPFraction:own/total(ownStart),damageWeighted:raw,
            provenance:"local-estimate",policy:POLICY};
    }
    private static function roster(a:*,s:Object,owner:String,own:Boolean):Boolean {
        if(!(a is Array)||a.length<s.minMembers||a.length>s.maxMembers)return false;
        var ids:Array=[],ownerCount:int=0;
        for each(var p:Object in a){
            if(!p||!key(p.id)||ids.indexOf(p.id)>=0||!validTeam(p.team)||
                ["local-owner","local-bot","local-ghost"].indexOf(p.kind)<0)return false;
            if(p.kind==="local-owner"){if(!own||p.id!==owner)return false;ownerCount++;}
            ids.push(p.id);
        }
        return own?ownerCount===1:ownerCount===0;
    }
    private static function find(a:Array,id:String):Object {for each(var p:Object in a)if(p.id===id)return p;return null;}
    private static function member(s:Object,id:String):Object {return find(s.allies,id)||find(s.enemies,id);}
    private static function opposite(s:Object,a:String,b:String):Boolean {
        return (find(s.allies,a)&&find(s.enemies,b))||(find(s.enemies,a)&&find(s.allies,b));
    }
    private static function phase(day:int):int {return day<=3?0:day<=5?1:2;}
    private static function validTicket(s:Object,t:Object):Boolean {
        if(!t||t.scope!==SCOPE||t.policy!==POLICY||t.week!==s.week||!integral(t.round,1,2)||
            !integral(t.id,1,MAX)||!opposite(s,t.actor,t.target))return false;
        var a:Object=member(s,t.actor),b:Object=member(s,t.target);
        if(!t.hasOwnProperty("offense")||t.offense!==null&&(a.kind!=="local-owner"||!validTeam(t.offense)))return false;
        return t.actorTeam===(t.offense?t.offense.signature:a.team.signature)&&t.targetTeam===b.team.signature&&
            (a.kind==="local-owner"?t.route==="native-player":t.route==="native-npc");
    }
    private static function ticketMatch(a:Object,b:Object):Boolean {
        return a&&b&&a.id===b.id&&a.week===b.week&&a.round===b.round&&a.actor===b.actor&&a.target===b.target&&
            a.actorTeam===b.actorTeam&&a.targetTeam===b.targetTeam&&a.route===b.route&&a.scope===SCOPE&&b.scope===SCOPE&&
            a.policy===POLICY&&b.policy===POLICY;
    }
    private static function uses(s:Object,round:int,actor:String,target:String=null):int {
        var n:int=0;
        for each(var a:Object in s.attacks)if(a.round===round&&a.actor===actor&&(target===null||a.target===target))n++;
        if(s.pending&&s.pending.round===round&&s.pending.actor===actor&&(target===null||s.pending.target===target))n++;
        return n;
    }
    public static function fresh(s:Object,clock:Object,clan:String,owner:String,level:int,eligible:Boolean,allies:Array,enemies:Array,tier:String):Object {
        need(validSettings(s)&&clock&&integral(clock.week,0,MAX)&&integral(clock.day,1,3)&&clock.phase===0&&
            key(clan)&&key(owner)&&level>=s.level&&eligible&&TIERS.indexOf(tier)>=0&&tier!=="S+"&&
            roster(allies,s,owner,true)&&roster(enemies,s,owner,false),"Clan War preparation requirements not met");
        var r:Object={version:1,scope:SCOPE,policy:POLICY,settings:copy(s),clan:clan,owner:owner,baseTier:tier,
            week:clock.week,day:clock.day,clockWeek:clock.week,clockDay:clock.day,closed:false,
            allies:copy(allies),enemies:copy(enemies),sequence:0,pending:null,attacks:[]};
        need(valid(r),"Invalid initial War roster");return r;
    }
    public static function valid(s:Object):Boolean {
        if(!s||s.version!==1||s.scope!==SCOPE||s.policy!==POLICY||!validSettings(s.settings)||!key(s.clan)||!key(s.owner)||
            TIERS.indexOf(s.baseTier)<0||s.baseTier==="S+"||!integral(s.week,0,MAX)||!integral(s.day,1,7)||
            !integral(s.clockWeek,s.week,MAX)||!integral(s.clockDay,1,7)||
            (s.clockWeek===s.week&&s.clockDay<s.day)||!(s.closed is Boolean)||
            !roster(s.allies,s.settings,s.owner,true)||!roster(s.enemies,s.settings,s.owner,false)||
            !integral(s.sequence,0,288)||!(s.attacks is Array)||s.attacks.length>288||
            !s.hasOwnProperty("pending"))return false;
        for each(var ally:Object in s.allies)if(find(s.enemies,ally.id))return false;
        if(s.closed!==(!s.pending&&s.clockWeek>s.week)||(!s.pending&&!s.closed&&s.day!==s.clockDay))return false;
        var pairs:Object={},counts:Object={},last:int=0;
        for each(var a:Object in s.attacks){
            if(!validTicket(s,a)||a.id!==last+1||!integral(a.score,0,total(member(s,a.target).team.caps))||
                a.round>phase(s.day)||["win","loss","quit","abandon"].indexOf(a.outcome)<0||
                !(a.verified is Boolean)||(a.outcome==="abandon"?(a.verified||a.score!==0):!a.verified)||
                (a.outcome==="quit"&&a.score!==0))return false;
            if(a.verified){
                if(!a.proof)return false;
                var e:Object=estimate(member(s,a.target).team.caps,a.proof.ownStart,a.proof.ownEnd,
                    a.proof.enemyStart,a.proof.enemyEnd,a.outcome,s.settings);
                if(!e||e.score!==a.score)return false;
            }else if(a.proof!==null)return false;
            var pair:String=JSON.stringify([a.round,a.actor,a.target]),count:String=JSON.stringify([a.round,a.actor]);
            if(pairs[pair])return false;pairs[pair]=true;
            counts[count]=int(counts[count]||0)+1;if(counts[count]>s.settings.attacks)return false;
            last=a.id;
        }
        var p:Object=s.pending;
        if(p!==null){
            if(!validTicket(s,p)||p.id!==last+1||p.round!==phase(s.day)||s.closed||
                uses(s,p.round,p.actor)>s.settings.attacks||uses(s,p.round,p.actor,p.target)!==1)return false;
            last=p.id;
        }
        return s.sequence===last;
    }
    private static function advanceDraft(s:Object):void {
        if(s.pending)return; // pin original round across boundary
        if(s.clockWeek>s.week){s.day=7;s.closed=true;}
        else s.day=s.clockDay;
    }
    public static function observe(s:Object,clock:Object):Object {
        need(valid(s)&&clock&&integral(clock.week,0,MAX)&&integral(clock.day,1,7)&&clock.phase===phase(clock.day),"Invalid local War state/clock");
        var n:Object=copy(s);
        if(clock.week>n.clockWeek||clock.week===n.clockWeek&&clock.day>n.clockDay){n.clockWeek=clock.week;n.clockDay=clock.day;}
        advanceDraft(n);need(valid(n),"Invalid observed War state");return n;
    }
    // The native route is explicitly owner-player or actual local NPC
    // simulation. No invented bot score, external player or Arena record.
    public static function reserve(s:Object,clock:Object,actor:String,target:String,route:String,offense:Object=null):Object {
        var n:Object=observe(s,clock),round:int=phase(n.day);
        if(n.closed||n.pending||round===0||!opposite(n,actor,target)||uses(n,round,actor)>=n.settings.attacks||
            uses(n,round,actor,target)>0)return null;
        var a:Object=member(n,actor),b:Object=member(n,target);
        if(a.kind==="local-owner"?route!=="native-player":route!=="native-npc")return null;
        // Offensive three-mech loadout may be changed between attacks; native
        // Mech Builds button in original permits it. Defense remains frozen.
        // Caller validates alternate actual owner lineup with native catalog.
        if(offense!==null&&(a.kind!=="local-owner"||!validTeam(offense)))return null;
        var t:Object={id:n.sequence+1,week:n.week,round:round,actor:actor,target:target,
            actorTeam:offense?offense.signature:a.team.signature,offense:offense?copy(offense):null,
            targetTeam:b.team.signature,route:route,scope:SCOPE,policy:POLICY};
        n.sequence++;n.pending=t;need(valid(n),"Invalid War reservation");
        return {state:n,ticket:copy(t)};
    }
    // The native owner must prove this exact terminal and three real HP rows
    // before passing it. Invalid or missing evidence cannot invent a score.
    public static function finish(s:Object,t:Object,e:Object):Object {
        need(valid(s),"Invalid local War state");
        if(!ticketMatch(s.pending,t)||!ticketMatch(t,e)||e.nativeVerified!==true||(t.route==="native-npc"&&e.outcome==="quit"))return null;
        var target:Object=member(s,t.target),estimated:Object=estimate(target.team.caps,e.ownStart,e.ownEnd,e.enemyStart,e.enemyEnd,e.outcome,s.settings);
        if(!estimated)return null;
        var n:Object=copy(s),a:Object=copy(s.pending);
        a.score=estimated.score;a.outcome=e.outcome;a.verified=true;
        a.proof={ownStart:copy(e.ownStart),ownEnd:copy(e.ownEnd),enemyStart:copy(e.enemyStart),enemyEnd:copy(e.enemyEnd)};
        n.attacks.push(a);n.pending=null;advanceDraft(n);need(valid(n),"Invalid War terminal");
        return {state:n,result:a,estimate:estimated};
    }
    // Cold abandonment consumes reserved attack, cannot earn points.
    // Native owner only calls after confirmed exact pending ticket.
    public static function abandon(s:Object,t:Object):Object {
        need(valid(s),"Invalid local War state");
        if(!ticketMatch(s.pending,t))return null;
        var n:Object=copy(s),a:Object=copy(s.pending);
        a.score=0;a.outcome="abandon";a.verified=false;a.proof=null;n.attacks.push(a);n.pending=null;
        advanceDraft(n);need(valid(n),"Invalid abandoned War state");return {state:n,result:a};
    }
    // Original manager: best per defender per round, sum across rounds.
    // Personal score is the owner's best per defender in each round.
    public static function summary(s:Object):Object {
        need(valid(s),"Invalid local War state");
        var roundScores:Array=[[0,0],[0,0]],battleCounts:Array=[[0,0],[0,0]],best:Object={},personal:Number=0;
        var allyCap:Number=0,enemyCap:Number=0,ownerBattles:int=0;
        for each(var p:Object in s.allies)allyCap+=total(p.team.caps);
        for each(p in s.enemies)enemyCap+=total(p.team.caps);
        for each(var a:Object in s.attacks){
            var side:int=find(s.allies,a.actor)?0:1,round:int=a.round-1;
            var k:String=JSON.stringify([side,round,a.target]);
            var prev:Number=Number(best[k]||0);
            if(a.score>prev){roundScores[round][side]+=a.score-prev;best[k]=a.score;}
            if(a.actor===s.owner)personal+=a.score; // one attack per target/round is enforced
            if(a.verified&&a.outcome!=="quit"){battleCounts[round][side]++;if(a.actor===s.owner)ownerBattles++;}
        }
        // Without actual battle evidence from both sides in both rounds,
        // never infer that absent opponents lost 0% or award victory.
        var enough:Boolean=battleCounts[0][0]>0&&battleCounts[0][1]>0&&battleCounts[1][0]>0&&battleCounts[1][1]>0;
        var mine:Number=(roundScores[0][0]+roundScores[1][0])/(2*enemyCap);
        var theirs:Number=(roundScores[0][1]+roundScores[1][1])/(2*allyCap);
        var outcome:String=!s.closed||!enough?"unresolved":mine>theirs?"win":mine<theirs?"loss":"tie";
        return {scope:SCOPE,local:true,closed:s.closed,roundScores:roundScores,battleCounts:battleCounts,
            allyCap:allyCap,enemyCap:enemyCap,personal:personal,ownerBattles:ownerBattles,allyRatio:mine,enemyRatio:theirs,outcome:outcome};
    }
    // Validate the archived summary's presentation fields before any stock UI
    // reads them. No score, prize or persistence format change. Missing/invalid
    // evidence stays unavailable, not a fictional 0% result.
    public static function validSummary(r:Object):Boolean {
        if(!r||r.scope!==SCOPE||r.local!==true||!(r.closed is Boolean)||
            !integral(r.allyCap,15,72000000)||!integral(r.enemyCap,15,72000000)||
            !integral(r.personal,0,18000000)||!integral(r.ownerBattles,0,6)||
            !(r.roundScores is Array)||r.roundScores.length!==2||
            !(r.battleCounts is Array)||r.battleCounts.length!==2)return false;
        for(var row:int=0;row<2;row++){
            var scores:Object=r.roundScores[row],counts:Object=r.battleCounts[row];
            if(!(scores is Array)||scores.length!==2||!(counts is Array)||counts.length!==2)return false;
            for(var side:int=0;side<2;side++){
                if(!integral(scores[side],0,side===0?r.enemyCap:r.allyCap)||!integral(counts[side],0,72)||
                    (counts[side]===0&&scores[side]!==0))return false;
            }
        }
        var own:Number=(r.roundScores[0][0]+r.roundScores[1][0])/(2*r.enemyCap);
        var other:Number=(r.roundScores[0][1]+r.roundScores[1][1])/(2*r.allyCap);
        if(typeof r.allyRatio!=="number"||typeof r.enemyRatio!=="number"||!isFinite(r.allyRatio)||!isFinite(r.enemyRatio)||
            Math.abs(r.allyRatio-own)>0.0000000001||Math.abs(r.enemyRatio-other)>0.0000000001||
            r.personal>r.roundScores[0][0]+r.roundScores[1][0]||r.ownerBattles>r.battleCounts[0][0]+r.battleCounts[1][0])return false;
        var enough:Boolean=r.battleCounts[0][0]>0&&r.battleCounts[0][1]>0&&r.battleCounts[1][0]>0&&r.battleCounts[1][1]>0;
        var expected:String=!r.closed||!enough?"unresolved":own>other?"win":own<other?"loss":"tie";
        return r.outcome===expected;
    }
    // side 0=allies, 1=opponents; row 1/2=round, 3=combined.
    // An observed zero is a genuine zero; a missing round is not.
    public static function displayScore(r:Object,side:int,row:int):Object {
        if(!validSummary(r)||side<0||side>1||row<1||row>3)return null;
        var count:int=row===3?r.battleCounts[0][side]+r.battleCounts[1][side]:r.battleCounts[row-1][side];
        if(count===0)return {label:"—",fill:0,status:"not-played"};
        if(row===3&&(r.battleCounts[0][side]===0||r.battleCounts[1][side]===0))return {label:"PARTIAL",fill:0,status:"partial"};
        var ratio:Number=row===3?(side===0?r.allyRatio:r.enemyRatio):r.roundScores[row-1][side]/(side===0?r.enemyCap:r.allyCap);
        return {label:String(Math.round(ratio*1000)/10)+"%",fill:ratio,status:"observed"};
    }
    // A target shown before a calendar boundary cannot silently become a
    // different round or different frozen opponent when the user clicks.
    public static function selectionValid(w:Object,clan:String,selected:Object):Boolean {
        if(!valid(w)||w.closed||w.pending||w.clan!==clan||!selected||selected.week!==w.week||
            selected.round!==phase(w.day)||selected.round===0||!integral(selected.index,0,w.enemies.length-1))return false;
        var target:Object=w.enemies[selected.index];
        return target.id===selected.id&&target.team.signature===selected.signature&&
            uses(w,selected.round,w.owner)<w.settings.attacks&&uses(w,selected.round,w.owner,target.id)===0;
    }
    // Native preview: default box D..S => IDs 900..904; win advances
    // exactly one (S+ 905) and doubles floor(personal*ratio). The default
    // tier is an explicit LOCAL matchup choice, not a true clan rank.
    // This is NOT a grant/claim: box contents and native wallet transaction
    // must be separately validated. Unresolved/tied war has no prize.
    public static function prizePreview(s:Object):Object {
        var r:Object=summary(s);
        if(!s.closed||r.ownerBattles===0||["win","loss"].indexOf(r.outcome)<0)return null;
        var tier:int=TIERS.indexOf(s.baseTier),coins:Number=Math.floor(r.personal*s.settings.coinRatio);
        if(r.outcome==="win"){tier++;coins*=2;}
        return {scope:SCOPE,provenance:"local-preview",box:900+tier,tier:TIERS[tier],
            clanCoins:coins,claimable:false,week:s.week};
    }
}
}
