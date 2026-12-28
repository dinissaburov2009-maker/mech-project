// Disabled stock-art local War panel. Parent LocalClanNativeShell supplies
// real native host + explicit local battle controls. Do not initialize the
// stock online ClanWarsManager screens or issue a socket call.
package {
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.Sprite;
import flash.events.MouseEvent;
import flash.geom.Rectangle;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;
public class LocalClanWarNativePanel {
    public static const ENABLED:Boolean=false;
    private static const LOCAL_EPOCH:Number=345600000; // Monday UTC, local only
    private static const DAY:Number=86400000;
    private static const SLOTS:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2",
        "module1","module2","module3","module4","module5","module6","module7","module8","drone","teleport","charge","harpoon","shield","perk"];
    private static const PAINT:Array=["torso","leg","sideWeapon1","sideWeapon2","sideWeapon3","sideWeapon4","topWeapon1","topWeapon2","drone"];
    private static var pane:Sprite,view:Object,dm:Object,clan:String,choose:Function,launch:Function,builds:Function,
        abandon:Function,notice:Function,state:Object,cfg:Object,page:String="",target:int=0,prevTarget:TextField,nextTarget:TextField,selected:Object;
    private static function need(v:Boolean,msg:String):void {if(!v)throw Error(msg);}
    private static function make(n:String):Object {var C:Class=getDefinitionByName(n) as Class;return new C();}
    private static function note(t:String):void {if(notice!=null)notice(t);}
    private static function field(o:Object,name:String,value:String):void {
        var f:TextField=o[name] as TextField;need(f!=null,"Missing native War UI field "+name);f.text=value;
    }
    private static function hide(o:Object,name:String):void {
        try{var d:DisplayObject=o[name] as DisplayObject;if(d)d.visible=false;}catch(e:Error){}
    }
    private static function text(t:String,x:Number,y:Number,w:Number,h:Number,size:Number=17,color:uint=0xF5D17A):TextField {
        var f:TextField=new TextField();f.defaultTextFormat=new TextFormat("_sans",size,color,true,null,null,null,null,"center");
        f.text=t;f.wordWrap=true;f.selectable=false;f.mouseEnabled=false;f.x=x;f.y=y;f.width=w;f.height=h;return f;
    }
    private static function button(o:Object,label:String,visible:Boolean=true):void {
        o.text=label;o.visible=visible;
    }
    private static function config(data:Object):Object {
        return LocalClanWarModel.settings({clanWarsData:data.getGeneralSetting("clanWarsData",null),
            itemPROffset:data.getGeneralSetting("itemPROffset",null),mechBuildsMinXPLevel:data.getGeneralSetting("mechBuildsMinXPLevel",null)});
    }
    private static function now():Number {return new Date().time;}
    private static function clock():Object {
        return state?{week:state.clockWeek,day:state.clockDay,phase:state.clockDay<=3?0:state.clockDay<=5?1:2}:
            LocalClanWarModel.clockAt(now(),LOCAL_EPOCH);
    }
    private static function war():Object {return state?state.current:null;}
    private static function refresh():void {
        state=LocalClanWarDurableStore.current(dm.guestSharedObject);
        if(!state)return;
        need(state.owner==="local-owner"&&LocalClanWarModel.validSettings(state.settings),"Saved local War policy differs");
        var p:Object=LocalClanWarCycle.observe(state,now());
        // Persist logical time only when it actually moves; no repeated UI
        // flush or silent reset. Pending old round remains pinned.
        if(p.state.clockWeek!==state.clockWeek||p.state.clockDay!==state.clockDay){
            need(LocalClanWarDurableStore.commit(dm.guestSharedObject,p),"Local War clock save unavailable");
            state=LocalClanWarDurableStore.current(dm.guestSharedObject);
        }
    }
    public static function open(host:DisplayObjectContainer,data:Object,clanID:String,botChoose:Function,startBattle:Function,
        openBuilds:Function,showNote:Function,confirmAbandon:Function=null):Boolean {
        if(!ENABLED||!host||!data||botChoose==null)return false;
        try{
            close();dm=data;clan=clanID;choose=botChoose;launch=startBattle;builds=openBuilds;notice=showNote;abandon=confirmAbandon;
            cfg=config(dm);pane=new Sprite();host.addChild(pane);refresh();page="";target=0;renderHome();return true;
        }catch(e:Error){close();trace("Local War panel unavailable",e.message);return false;}
        return false;
    }
    public static function close():void {
        if(pane&&pane.parent)pane.parent.removeChild(pane);
        pane=null;view=null;dm=null;clan=null;choose=null;launch=null;builds=null;notice=null;abandon=null;state=null;cfg=null;
        prevTarget=null;nextTarget=null;selected=null;page="";target=0;
    }
    private static function newView(symbol:String):void {
        while(pane.numChildren)pane.removeChildAt(pane.numChildren-1);
        view=make(symbol);pane.addChild(view as DisplayObject);prevTarget=null;nextTarget=null;selected=null;
    }
    private static function renderHome():void {
        var w:Object=war(),c:Object=clock();
        if(w&&!w.closed&&w.clan===clan&&w.day>=4)renderBattle();
        else renderJoin(c,w);
    }
    // Original join art/fields; no initialize(), timers or online JOIN.
    private static function renderJoin(c:Object,w:Object):void {
        page="join";newView("BMScreenClanWarJoin");
        field(view,"txtTitle","LOCAL CLAN WAR");
        field(view,"txtTimeLeft",c.phase===0?"Preparation • day "+c.day+" / 3":"Registration closed • local day "+c.day+" / 7");
        field(view,"txtRules","Offline NPC squads only. 3 preparation days, two 2-day rounds, 3 attacks each round. Only the best score against a defender counts. Local score model; no live rankings or verified war prizes.");
        hide(view,"mcTimer");hide(view,"mcMechsHolder1");hide(view,"mcMechsHolder2");hide(view,"mcMechsHolder3");
        var sameWeek:Boolean=state&&state.lastRegistered===c.week;
        button(view.btnJoin,sameWeek?"REGISTERED":c.phase===0?"JOIN LOCAL WAR":"JOIN CLOSED");
        if(sameWeek||c.phase!==0)view.btnJoin.disableMe();
        button(view.btnLastWar,"LAST WAR",w&&w.closed||state&&state.lastWar!==null);
        pane.addChild(text("LEVEL "+cfg.level+" • THREE READY MECHS",65,405,670,26,15));
        if(w&&w.clan!==clan&&!w.closed)pane.addChild(text("This week's local war belongs to another clan.",65,435,670,25,15,0xFF7070));
    }
    private static function register():void {
        refresh();var c:Object=clock();if(c.phase!==0||state&&state.lastRegistered===c.week){note("Local registration is closed.");return;}
        var roster:Object=LocalClanWarLocalRoster.build(dm,cfg,c.week,"local-owner",choose);
        if(!state){
            var blank:Object=LocalClanWarCycle.fresh("local-owner",LOCAL_EPOCH,now(),cfg);
            need(LocalClanWarDurableStore.initialize(dm.guestSharedObject,blank),"Local War setup failed");
            state=LocalClanWarDurableStore.current(dm.guestSharedObject);
        }
        var p:Object=LocalClanWarCycle.register(state,now(),clan,int(dm.myProfile.level),true,roster.allies,roster.enemies,roster.defaultTier);
        need(p&&LocalClanWarDurableStore.commit(dm.guestSharedObject,p),"Local War registration unavailable");
        note("Registered five local NPC squads per side. These are not live clan members.");
        refresh();renderHome();
    }
    private static function round(w:Object):int {return w.day<=5?1:2;}
    private static function attacksUsed(w:Object):int {
        var r:int=round(w),n:int=0;
        for each(var a:Object in w.attacks)if(a.round===r&&a.actor===w.owner)n++;
        if(w.pending&&w.pending.round===r&&w.pending.actor===w.owner)n++;
        return n;
    }
    private static function percent(v:Number):String {return String(Math.round(v*1000)/10)+"%";}
    // Native battle overview bars, no invented enemy clan badges/ranks.
    private static function renderBattle():void {
        var w:Object=war(),s:Object=LocalClanWarModel.summary(w),r:int=round(w);
        page="battle";newView("BMScreenClanWarBattle");
        hide(view,"mcClanOverview1");hide(view,"mcClanOverview2");hide(view,"mcMechsHolder1");hide(view,"mcMechsHolder2");hide(view,"mcMechsHolder3");
        hide(view,"mcMedal1");hide(view,"mcMedal2");hide(view,"mcTimer");hide(view,"mcReward");
        field(view,"txtRound","LOCAL WAR • ROUND "+r+" / 2");
        var own:Object=LocalClanWarModel.displayScore(s,0,r),enemy:Object=LocalClanWarModel.displayScore(s,1,r);
        need(own&&enemy,"Invalid local War score display");
        field(view,"txtScore1",own.label);field(view,"txtScore2",enemy.label);
        view.mcScoreBar1.initialize("blue");view.mcScoreBar1.addSeparateorLines(4);view.mcScoreBar1.setFill(own.fill,false);
        view.mcScoreBar2.initialize("blue","left");view.mcScoreBar2.addSeparateorLines(4);view.mcScoreBar2.setFill(enemy.fill,false);
        pane.addChild(text("LOCAL ALLIES",75,108,265,30,18));pane.addChild(text("NPC DEFENDERS",465,108,265,30,18));
        pane.addChild(text("— = not played. Local War score; no online ranking or automatic prize.",90,270,620,50,16));
        button(view.btnInspectDefence,"YOUR DEFENSE",false);button(view.btnInspectOffence,"LOCAL TARGETS",false);
        button(view.btnBattle,w.pending?"ATTEMPT PENDING":"SELECT TARGET");view.btnBattle.subText=(w.settings.attacks-attacksUsed(w))+" / "+w.settings.attacks;
        if(w.pending)pane.addChild(text("Interrupted attempt: exact reservation must be abandoned before another attack.",60,425,680,38,14,0xFF7070));
    }
    private static function usedTarget(w:Object,id:String):Boolean {
        var r:int=round(w);
        for each(var a:Object in w.attacks)if(a.round===r&&a.actor===w.owner&&a.target===id)return true;
        return false;
    }
    private static function ownAttack(w:Object,id:String):Object {
        var r:int=round(w);
        for each(var a:Object in w.attacks)if(a.round===r&&a.actor===w.owner&&a.target===id)return a;
        return null;
    }
    private static function teamCap(t:Object):Number {var n:Number=0;for each(var v:Number in t.caps)n+=v;return n;}
    // Stock BMMechView artwork via native createMechIcon, with exact
    // ItemCache structure and manual colors. No external images.
    private static function iconFor(row:Array,slot:int):DisplayObject {
        var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class,
            Colors:Class=getDefinitionByName("net.battleMechsMulti.mobiles.mechView.BMMechViewManualColors") as Class;
        var structure:Object=new C("itemID");structure.initialize(0,slot);
        for(var i:int=0;i<SLOTS.length;i++){
            structure[SLOTS[i]]=row[i][0];
            if(PAINT.indexOf(SLOTS[i])>=0)structure[SLOTS[i]+"_colorID"]=row[i][1];
        }
        var colors:Object=new Colors();colors.setByMechStructure(structure);
        return dm.createMechIcon(0,slot,structure,colors,110,0,false,false,true,false) as DisplayObject;
    }
    private static function renderTarget():void {
        var w:Object=war();
        target=Math.max(0,Math.min(w.enemies.length-1,target));var rival:Object=w.enemies[target],cap:Number=teamCap(rival.team),attack:Object=ownAttack(w,rival.id);
        var observed:Boolean=attack&&attack.verified&&attack.outcome!=="quit",best:Number=observed?attack.score:0;
        page="target";newView("BMScreenClanWarInspectPlayerOffence");
        selected={week:w.week,round:round(w),index:target,id:rival.id,signature:rival.team.signature};
        field(view,"txtName","NPC DEFENDER "+(target+1)+" / "+w.enemies.length);
        field(view,"txtInfo","LOCAL OPPONENT • "+cap+" MAX POINTS");field(view,"txtScore",observed?percent(best/cap):"—");
        field(view,"txtMyBestAttack",observed?"ATTACK USED":attack?"ATTACK USED • NO RESULT":"NOT ATTACKED");
        view.mcScoreBar.initialize("blue");view.mcScoreBar.setFill(best/cap,false);
        for(var i:int=0;i<3;i++){
            var nativeThumb:DisplayObject=view["mcMechThumb"+i] as DisplayObject;
            if(!nativeThumb)continue;
            var bounds:Rectangle=nativeThumb.getBounds(view as DisplayObject);nativeThumb.visible=false;
            try{
                var icon:DisplayObject=iconFor(rival.team.lineup[i],i+1);
                if(icon&&icon.width>0&&icon.height>0){
                    var scale:Number=Math.min(bounds.width/icon.width,bounds.height/icon.height)*0.85;
                    icon.scaleX*=scale;icon.scaleY*=scale;icon.x=bounds.x+(bounds.width-icon.width)/2;icon.y=bounds.y+(bounds.height-icon.height)/2;
                    (view as DisplayObjectContainer).addChild(icon);
                }
            }catch(e:Error){pane.addChild(text("MECH "+(i+1),bounds.x,bounds.y,bounds.width,bounds.height,14));}
        }
        var ready:Boolean=LocalClanWarNativeController.ENABLED&&launch!=null&&!usedTarget(w,rival.id)&&!w.pending&&attacksUsed(w)<w.settings.attacks;
        button(view.btnBattle,ready?"BATTLE":"UNAVAILABLE",true);button(view.btnMechBuilds,"MECH BUILDS",builds!=null);
        prevTarget=text("< PREV",75,430,130,35,18);nextTarget=text("NEXT >",595,430,130,35,18);prevTarget.mouseEnabled=nextTarget.mouseEnabled=true;
        pane.addChild(prevTarget);pane.addChild(nextTarget);
        pane.addChild(text("LOCAL • NO LIVE RANKING / PRIZE",220,433,360,29,14));
    }
    private static function renderLast():void {
        var w:Object=war(),r:Object=w&&w.closed?LocalClanWarModel.summary(w):state&&state.lastWar?state.lastWar.summary:null;
        if(!r){renderHome();return;}
        page="last";newView("BMScreenClanWarLastWar");
        field(view,"txtTitle","LAST LOCAL WAR");
        hide(view,"mcClanOverview1");hide(view,"mcClanOverview2");hide(view,"mcResultLight");
        field(view,"txtRound1","ROUND 1");field(view,"txtRound2","ROUND 2");field(view,"txtFinalScore","FINAL LOCAL SCORE");
        field(view,"txtResult",String(r.outcome).toUpperCase());
        for(var side:int=1;side<=2;side++)for(var row:int=1;row<=3;row++){
            var display:Object=LocalClanWarModel.displayScore(r,side-1,row);
            need(display!=null,"Invalid archived War score display");
            field(view,"txtScore"+side+"_"+row,display.label);
            var bar:Object=view["mcScoreBar"+side+"_"+row];bar.initialize("blue",side===1?"right":"left");bar.setFill(display.fill,false);
        }
        pane.addChild(text("— = NOT PLAYED • OFFLINE RESULT • NO AUTOMATIC PRIZES",100,405,600,34,16));
    }
    private static function hit(o:Object,e:MouseEvent):Boolean {
        var d:DisplayObject=o as DisplayObject;return d&&d.visible&&pane&&pane.stage&&d.stage===pane.stage&&d.getBounds(pane.stage).contains(e.stageX,e.stageY);
    }
    // Parent stage capture calls this only while the local War tab owns
    // input. Never install original online buttons' native HIT listeners.
    public static function handleClick(e:MouseEvent):Boolean {
        if(!pane||!view||!pane.parent||!ENABLED)return false;
        try{
            if(page==="join"){
                if(hit(view.btnJoin,e)){e.stopImmediatePropagation();register();return true;}
                if(hit(view.btnLastWar,e)){e.stopImmediatePropagation();renderLast();return true;}
            }else if(page==="battle"&&hit(view.btnBattle,e)){
                e.stopImmediatePropagation();var prior:Object=war();refresh();var current:Object=war();
                if(!current||current.closed||current.clan!==clan||!prior||current.week!==prior.week||round(current)!==round(prior)){
                    note("Local War round changed. Review the current round.");renderHome();return true;
                }
                if(current.pending){if(abandon!=null)abandon(current.pending);else note("An interrupted attack requires explicit abandonment.");return true;}
                target=0;renderTarget();return true;
            }else if(page==="target"){
                if(hit(prevTarget,e)||hit(nextTarget,e)){e.stopImmediatePropagation();target+=hit(prevTarget,e)?-1:1;renderTarget();return true;}
                if(hit(view.btnClose,e)){e.stopImmediatePropagation();renderBattle();return true;}
                if(hit(view.btnMechBuilds,e)&&builds!=null){e.stopImmediatePropagation();builds();return true;}
                if(hit(view.btnBattle,e)){
                    e.stopImmediatePropagation();refresh();var w:Object=war();
                    if(!LocalClanWarNativeController.ENABLED||launch==null||!LocalClanWarModel.selectionValid(w,clan,selected)){
                        note("Local attack unavailable or round changed. Review current targets.");renderHome();return true;
                    }
                    // Native owner commits and starts exact visible ticket,
                    // then closes this preview after successful handoff.
                    launch(clan,selected.id);return true;
                }
            }else if(page==="last"&&hit(view.btnClose,e)){e.stopImmediatePropagation();renderHome();return true;}
        }catch(err:Error){note("Local War: "+err.message);return true;}
        return false;
    }
}
}
