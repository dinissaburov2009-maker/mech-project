// Disabled native boundary helper. No save, battle entry, shared hook, network,
// actual reward or inventory mutation. Native driver owns separate war scope.
// Read all real BMMechBattleData slots, not the current replay/HUD active mech.
package {
public class LocalClanWarNativeProof {
    private static const SLOTS:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2",
        "module1","module2","module3","module4","module5","module6","module7","module8","drone","teleport","charge","harpoon","shield","perk"];
    private static const PAINT:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone"];
    private static const MAX:Number=2147483647;
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(n)&&Math.floor(n)===n&&n>=lo&&n<=hi;
    }
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function copy(x:Object):Object {return JSON.parse(JSON.stringify(x));}
    private static function same(a:Object,b:Object):Boolean {return JSON.stringify(a)===JSON.stringify(b);}
    private static function slotType(name:String):String {return name.replace(/[0-9]+$/,"");}
    private static function slotNum(name:String):int {
        var m:Array=/([0-9]+)$/.exec(name);return m?int(m[1]):0;
    }
    private static function slotIndex(type:String,id:int):int {return SLOTS.indexOf(type+(id>0?String(id):""));}
    private static function blank():Array {
        var out:Array=[];
        for(var i:int=0;i<SLOTS.length;i++)out.push([0,0]);
        return out;
    }
    // Existing LocalArenaBots chooses arrays [itemID,type,equipmentID,color].
    // These are candidate defender lineups, never actual live players.
    public static function teamFromParts(builds:Array,items:Object,cfg:Object):Object {
        need(builds is Array&&builds.length===3,"War requires three actual opponent mechs");
        var rows:Array=[];
        for each(var build:Array in builds){
            need(build is Array&&build.length>0&&build.length<=SLOTS.length,"Invalid War opponent parts");
            var mech:Array=blank(),seen:Object={};
            for each(var part:Array in build){
                need(part is Array&&part.length===4&&integral(part[0],1,65535)&&part[1] is String&&
                    integral(part[2],0,8)&&integral(part[3],0,255),"Invalid War opponent slot");
                var ix:int=slotIndex(part[1],part[2]);
                need(ix>=0&&!seen[ix],"Duplicate or unknown War opponent slot");seen[ix]=true;
                mech[ix]=[part[0],part[3]];
            }
            rows.push(mech);
        }
        return LocalClanWarModel.team(rows,items,cfg);
    }
    // Detached native build rows for the audited opponent scratch inventory
    // path. Do not copy items into player inventory or unranked/Ranked Arena.
    public static function parts(team:Object):Array {
        need(LocalClanWarModel.validTeam(team),"Invalid frozen War lineup");
        var result:Array=[];
        for each(var mech:Array in team.lineup){
            var rows:Array=[];
            for(var i:int=0;i<SLOTS.length;i++)if(mech[i][0]>0)rows.push([mech[i][0],slotType(SLOTS[i]),slotNum(SLOTS[i]),mech[i][1]]);
            result.push(rows);
        }
        return result;
    }
    // Preparation source: real local player's equipped slots. Existing
    // native competitive readiness remains authoritative; no ADMIN/weight
    // shortcut, no manually synthesized item levels.
    public static function ownerTeam(dm:Object,cfg:Object):Object {
        need(dm&&dm.myProfile&&dm.myPlayerData&&dm.itemsDB&&dm.player1PlayerID===dm.LOCAL_PLAYER_ID&&
            (dm.gameType===1||dm.gameType===2)&&dm.myProfile.level>=cfg.level&&dm.areMechsReadyForBattle(3)&&
            dm.myPlayerData.isBlockedFromPlayingInCompetitveBattles(3)==null,"Three ready Clan War mechs and required level needed");
        var builds:Array=[[],[],[]],seen:Object={};
        for each(var p:Object in dm.myPlayerData.items){
            if(!p||!integral(p.equipped,1,3))continue;
            need(integral(p.playerItemID,1,MAX)&&!seen[p.playerItemID],"Duplicate War item instance");seen[p.playerItemID]=true;
            builds[p.equipped-1].push([p.itemID,p.equipmentType,p.equipmentID,p.colorID]);
        }
        return teamFromParts(builds,dm.itemsDB,cfg);
    }
    private static function sameTicket(a:Object,b:Object):Boolean {
        return a&&b&&a.id===b.id&&a.week===b.week&&a.round===b.round&&a.actor===b.actor&&a.target===b.target&&
            a.actorTeam===b.actorTeam&&a.targetTeam===b.targetTeam&&a.route===b.route&&
            a.scope===LocalClanWarModel.SCOPE&&b.scope===LocalClanWarModel.SCOPE&&a.policy===LocalClanWarModel.POLICY&&b.policy===LocalClanWarModel.POLICY;
    }
    private static function find(a:Array,id:String):Object {for each(var p:Object in a)if(p.id===id)return p;return null;}
    private static function nativeOwner(dm:Object,screen:Object):Boolean {
        return dm&&screen&&dm.myProfile&&dm.itemsDB&&dm.player1PlayerID===dm.LOCAL_PLAYER_ID&&
            dm.player2PlayerID===dm.LOCAL_OPPONENT_ID&&dm.gameType===2&&dm.battleType==="regular"&&dm.battleSubType==="mech"&&
            dm.LOCAL_PLAYER_ID!==dm.LOCAL_OPPONENT_ID&&screen.mechBattleDatas!=null;
    }
    private static function validHP(data:Object,id:Number,slot:int):Boolean {
        return data&&data.playerID===id&&data.mechID===slot&&integral(data.HPMax,1,1000000)&&integral(data.HP,-MAX,data.HPMax);
    }
    // BMMechStructure in native battle uses playerItemID. Resolve those to
    // original ItemCache IDs through native getPlayerItemData, never infer
    // itemID from the volatile player instance ID or HUD image.
    private static function nativeLineup(dm:Object,id:Number,structure:Object,seen:Object):Array {
        need(structure&&structure.playerID===id&&structure.itemType==="playerItemID","Foreign War mech structure");
        var rows:Array=[];
        for each(var name:String in SLOTS){
            var instance:*=structure[name];
            need(integral(instance,0,MAX),"Unknown native War slot");
            if(instance===0){rows.push([0,0]);continue;}
            need(!seen[instance],"Duplicate native War item instance");seen[instance]=true;
            var p:Object=dm.getPlayerItemData(id,instance);
            need(p&&p.playerItemID===instance&&integral(p.itemID,1,65535)&&dm.itemsDB[p.itemID]&&integral(p.colorID,0,255),
                "Unknown native War item instance");
            rows.push([p.itemID,p.colorID]);
        }
        return rows;
    }
    // Pure cosmetic projection: an explicit saved paint must match. Only a
    // local opponent's unpainted colorable part may use the native earned
    // power color instead of zero. It never changes gear/score.
    private static function sameLineup(dm:Object,id:Number,expected:Array,actual:Array):Boolean {
        if(!(expected is Array)||expected.length!==SLOTS.length||!(actual is Array)||actual.length!==SLOTS.length)return false;
        for(var i:int=0;i<SLOTS.length;i++){
            if(expected[i][0]!==actual[i][0])return false;
            if(expected[i][1]===actual[i][1])continue;
            if(id!==dm.LOCAL_OPPONENT_ID||expected[i][1]!==0||!expected[i][0]||PAINT.indexOf(SLOTS[i])<0||
                !dm.itemsDB[expected[i][0]].canBeColored||actual[i][1]!==dm.getItemIDPowerColorID(expected[i][0]))return false;
        }
        return true;
    }
    private static function captureSide(dm:Object,screen:Object,id:Number,team:Object):Object {
        need(LocalClanWarModel.validTeam(team),"Invalid War team");
        var refs:Array=[],order:Array=[],hps:Array=[0,0,0],max:Array=[0,0,0],seen:Array=[],instances:Object={};
        for(var slot:int=1;slot<=3;slot++){
            var d:Object=screen.mechBattleDatas[id+"_"+slot];
            need(validHP(d,id,slot)&&d.HP>0,"Missing initial War slot HP");
            var actual:Array=nativeLineup(dm,id,d.mechStructure,instances),match:int=-1;
            // Native picker may reorder 2,3,1. Match the complete equipment
            // rows exactly and consume each frozen slot once; duplicate
            // identical lineups have the same cap so first unmatched is safe.
            for(var i:int=0;i<3;i++)if(seen.indexOf(i)<0&&sameLineup(dm,id,team.lineup[i],actual)){match=i;break;}
            need(match>=0,"Native War lineup differs from frozen roster");
            seen.push(match);refs.push(d);order.push(match);
            hps[match]=d.HP;max[match]=d.HPMax;
        }
        return {refs:refs,order:order,hp:hps,max:max};
    }
    private static function terminalSide(screen:Object,id:Number,start:Object):Array {
        var out:Array=[0,0,0];
        for(var slot:int=1;slot<=3;slot++){
            var d:Object=screen.mechBattleDatas[id+"_"+slot],index:int=start.order[slot-1];
            need(d===start.refs[slot-1]&&validHP(d,id,slot)&&d.HPMax===start.max[index]&&d.HP<=start.hp[index],
                "War battle identity/HP changed; do not score");
            out[index]=Math.max(0,d.HP);
        }
        return out;
    }
    // Only call from the dedicated native WAR owner after it has started the
    // actual three-slot battle. ownerToken is an ephemeral unshared driver
    // object, never a UI code, save value or network response. A practice or
    // Arena path never has the owner token / exact pending War ticket.
    public static function start(dm:Object,screen:Object,state:Object,t:Object,ownerToken:Object):Object {
        need(ownerToken&&nativeOwner(dm,screen)&&LocalClanWarModel.verifyRoster(state,dm.itemsDB)&&
            sameTicket(state.pending,t)&&t.actor===state.owner&&t.route==="native-player","No native local War ownership");
        var a:Object=find(state.allies,t.actor),b:Object=find(state.enemies,t.target);
        need(a&&b,"Unbound native War lineup");
        return {owner:ownerToken,dm:dm,screen:screen,ticket:copy(t),
            own:captureSide(dm,screen,dm.LOCAL_PLAYER_ID,state.pending.offense?state.pending.offense:a.team),enemy:captureSide(dm,screen,dm.LOCAL_OPPONENT_ID,b.team)};
    }
    // Call before native result/cleanup mutates or drops battle data.
    // Marker is intentionally in-memory, not persisted; cold restart aborts
    // reserved attack without reward. No recorded replay or HUD is used.
    public static function terminal(dm:Object,screen:Object,state:Object,t:Object,marker:Object,ownerToken:Object,result:String):Object {
        if(!marker||!ownerToken||marker.owner!==ownerToken||marker.dm!==dm||marker.screen!==screen||
            !nativeOwner(dm,screen)||!LocalClanWarModel.valid(state)||!sameTicket(state.pending,t)||!sameTicket(marker.ticket,t)||
            ["youWon","youLost","playerQuit"].indexOf(result)<0)return null;
        try{
            var ownEnd:Array=terminalSide(screen,dm.LOCAL_PLAYER_ID,marker.own);
            var enemyEnd:Array=terminalSide(screen,dm.LOCAL_OPPONENT_ID,marker.enemy);
            var e:Object=copy(t);e.nativeVerified=true;e.outcome=result==="youWon"?"win":result==="youLost"?"loss":"quit";
            e.ownStart=copy(marker.own.hp);e.ownEnd=ownEnd;e.enemyStart=copy(marker.enemy.hp);e.enemyEnd=enemyEnd;
            return e;
        }catch(error:Error){return null;}
        return null;
    }
}
}
