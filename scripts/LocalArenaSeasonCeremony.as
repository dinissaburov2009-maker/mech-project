package {
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.MovieClip;
import flash.display.Sprite;
import flash.display.Stage;
import flash.events.Event;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.utils.Dictionary;
import flash.utils.getDefinitionByName;
import flash.utils.getTimer;

// Explicit LAB only. Constructor-only original authored screens: never run
// the server's season-end callbacks nor its direct reward-grant path.
public class LocalArenaSeasonCeremony {
    public static const ENABLED:Boolean=false;
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const SCREEN:String="net.battleMechsMulti.screens.ladderSeasonInfo.";
    private static const lobbySeen:Dictionary=new Dictionary(true);
    private static var ignored:Object={};
    private static var owner:Object,pane:Sprite,stageRef:Stage,active:Object,selected:Object;
    private static var prevInteractive:Boolean,step:int,stepAt:int,lastAction:int,lastContext:int;
    private static var shine:DisplayObject,box:MovieClip,reflection:MovieClip;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function make(n:String):Object {var C:Class=getDefinitionByName(n) as Class;return new C();}
    private static function guest(dm:Object):Boolean {
        return dm&&dm.myProfile&&dm.guestSharedObject&&dm.player1PlayerID===dm.LOCAL_PLAYER_ID&&
            (dm.gameType===1||dm.gameType===2)&&!LocalArenaMatch.active&&!LocalArenaReplay.isPlaying()&&
            !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    private static function context(view:Object):Boolean {
        var sm:Object=screens();
        var targets:Array=sm.getTargetScreens();
        // Native getTargetScreens includes some overlays BEFORE the lobby;
        // merely checking "topmost" would let the ceremony open over them.
        return view&&view.parent&&view.stage&&view===sm.screenMultiPlayerLadder&&
            sm.isScreenOpened("screenMultiPlayerLadder")&&targets&&targets.length===1&&targets[0]==="screenMultiPlayerLadder"&&
            !sm.isBattleOpened()&&!sm.screenBlack.isActive()&&guest(data());
    }
    // Raw profile and live package array must agree before presenting a reward
    // as saved. This checks the existing durable package transaction, not loot.
    private static function candidate(dm:Object):Object {
        if(!guest(dm))return null;
        var root:Object=dm.guestSharedObject.data;
        if(!root||!root.profile||root.profile.freePackages!==dm.myProfile.getFreePackagesString())return null;
        var row:Object=LocalArenaSeasonCeremonyDraft.choose(root.mechLocalArena,dm.myProfile.freePackages,
            dm.rankPerLadderProgressList,new Date().time,ignored);
        if(!row)return null;
        var machine:Object=dm.gachaMachinesDB[row.box];
        if(!machine||Number(machine.imageID)!==Number(row.box)-400)return null;
        for each(var item:int in row.cards)if(!OfflineCatalog.imported(item)||!dm.itemsDB[item])return null;
        return row;
    }
    // Called from existing native lobby refresh, including its 1s frame path.
    // Never open over a modal, an active match, or another native screen.
    public static function offer(view:Object):void {
        if(!ENABLED)return;
        try {
            if(owner){
                if(!context(owner))close();
                return;
            }
            if(!context(view)||!view.isInteractive||lobbySeen[view])return;
            var row:Object=candidate(data());if(!row)return;
            lobbySeen[view]=true;
            view.addEventListener(Event.REMOVED_FROM_STAGE,ownerRemoved);
            owner=view;prevInteractive=view.isInteractive;owner.isInteractive=false;selected=row;step=1;lastAction=-10000;lastContext=getTimer();
            pane=new Sprite();pane.name="localArenaSeasonCeremony";
            pane.graphics.beginFill(0,0.96);pane.graphics.drawRect(0,0,800,500);pane.graphics.endFill();
            pane.addEventListener(Event.REMOVED_FROM_STAGE,paneRemoved);
            pane.addEventListener(Event.ENTER_FRAME,animate);
            (owner as DisplayObjectContainer).addChild(pane);
            stageRef=pane.stage;if(!stageRef)throw Error("Season display has no stage");
            stageRef.addEventListener(MouseEvent.MOUSE_DOWN,blockPointer,true,10000);
            stageRef.addEventListener(MouseEvent.MOUSE_UP,blockPointer,true,10000);
            stageRef.addEventListener(MouseEvent.CLICK,input,true,10000);
            render();
        }catch(e:Error){close();trace("Local season ceremony deferred",e.message);}
    }
    private static function field(view:Object,key:String,value:String):void {
        var f:TextField=view[key] as TextField;if(!f)throw Error("Missing authored season field "+key);
        f.text=value;
    }
    private static function rankArt(view:Object,progress:int):void {
        var dm:Object=data(),rank:int=dm.getLadderRankByProgress(progress);
        var base:int=dm.getLadderProgressBaseByRank(rank),max:int=dm.getLadderProgressMaxByRank(rank);
        if(progress<base||progress>max||max-base<2||max-base>9)throw Error("Original rank stars unavailable");
        // Original authored rank icon and exact per-rank stars, no mutation.
        make(SCREEN+"BMLadderRankDisplayer").setLadderRank(progress,view.mcRankStarsHolder,view,view.mcSizer_rank,view.txtRank,view.mcStarsBackground);
        shine=view.mcRays as DisplayObject;
    }
    private static function render():void {
        if(!pane||!selected)throw Error("Missing local season selection");
        while(pane.numChildren)pane.removeChildAt(pane.numChildren-1);
        active=null;shine=null;box=null;reflection=null;stepAt=getTimer();
        if(step===1){
            active=make(SCREEN+"BMScreenLadderSeasonHighestLadderProgress");
            pane.addChild(active as DisplayObject);
            field(active,"txtTitle","SEASON COMPLETE");
            field(active,"txtDesc","Highest local rank this season");
            rankArt(active,int(selected.highest));active.btnContinue.text="CONTINUE";
        }else if(step===2){
            active=make(SCREEN+"BMScreenLadderSeasonEndReward");
            pane.addChild(active as DisplayObject);
            field(active,"txtTitle","SEASON REWARD");
            field(active,"txtDesc","Rank "+selected.rank+" box saved: Shop / Unclaimed Boxes.");
            var dm:Object=data(),machine:Object=dm.gachaMachinesDB[selected.box];
            if(!machine||Number(machine.imageID)!==Number(selected.box)-400)throw Error("Original reward art unavailable");
            var art:Array=Object(getDefinitionByName(PKG+"shop.BMShopManager")).gi().getBoxGrpForVisualID(machine.imageID);
            box=art[0] as MovieClip;reflection=art[1] as MovieClip;
            if(!box||!reflection)throw Error("Original box visual unavailable");
            active.mcBoxHolder.addChild(box);active.mcBoxReflectionHolder.addChild(reflection);
            box.scaleX=box.scaleY=0.1;reflection.scaleX=0.1;reflection.scaleY=-0.1;
            // Reference only. No claim/reroll here: existing native Unclaimed
            // Boxes transaction retains exact cards and inventory checks.
            active.btnClaim.text="CONTINUE";
        }else if(step===3){
            active=make(SCREEN+"BMScreenLadderSeasonEndNewLadderProgress");
            pane.addChild(active as DisplayObject);
            field(active,"txtTitle","NEW LOCAL SEASON");
            var d:Object=data(),current:int=int(d.guestSharedObject.data.mechLocalArena.progress);
            var total:Number=Number(d.totalStarsPerLadderProgressList[int(selected.closing)]);
            if(!isFinite(total)||Math.floor(total)!==total||total<0||total>125)throw Error("Original total stars unavailable");
            field(active,"txtStarsColected",String(total)+" stars retained at rollover"+
                (current===int(selected.closing)?" (offline).":" • Current rank "+d.getLadderRankByProgress(current)+"."));
            rankArt(active,int(selected.closing));active.btnContinue.text="CONTINUE";
        }else throw Error("Unknown local season step");
    }
    private static function animate(e:Event):void {
        if(!pane)return;
        var now:int=getTimer();
        if(now<lastContext||now-lastContext>=1000){
            lastContext=now;
            try{if(!context(owner)){close();return;}}catch(err:Error){close();return;}
        }
        var elapsed:Number=Math.max(0,now-stepAt);
        if(shine)shine.rotation=elapsed*360/16000%360;
        if(box&&reflection){
            var scale:Number=0.1+0.7*Math.min(1,elapsed/300);
            box.scaleX=box.scaleY=scale;reflection.scaleX=scale;reflection.scaleY=-scale;
        }
    }
    private static function hit(o:Object,e:MouseEvent):Boolean {
        var a:DisplayObject=o as DisplayObject;
        return a&&a.visible&&a.stage===stageRef&&a.getBounds(stageRef).contains(e.stageX,e.stageY);
    }
    private static function blockPointer(e:MouseEvent):void {
        if(!owner)return;
        try {if(!context(owner)){close();return;}e.stopImmediatePropagation();}
        catch(err:Error){close();}
    }
    private static function input(e:MouseEvent):void {
        try {
            if(!owner)return;
            if(!context(owner)){close();return;}
            // Consume all pointer events in this modal, including clicks on
            // the underlying lobby and repeated taps during an animation.
            e.stopImmediatePropagation();
            var now:int=getTimer();if(now>=lastAction&&now-lastAction<150)return;
            if(!active||!hit(step===2?active.btnClaim:active.btnContinue,e))return;
            lastAction=now;
            if(step<3){step++;render();return;}
            acknowledge();close();
        }catch(err:Error){close();trace("Local season ceremony closed",err.message);}
    }
    private static function acknowledge():void {
        if(!selected)return;
        var dm:Object=data(),root:Object=dm.guestSharedObject.data;
        if(!guest(dm)||!LocalArenaSeasonCeremonyDraft.same(candidate(dm),selected))return;
        var row:Object=LocalArenaSeasonCeremonyDraft.completionRow(root.mechLocalArena,dm.myProfile.freePackages,
            dm.rankPerLadderProgressList,new Date().time,selected,ignored);
        if(!row)return;
        // Only a presentation marker, and only after all three screens. Even
        // an uncertain flush cannot lose the box, loot, rank or wallet.
        ignored[selected.key]=true;
        if(!LocalArenaSeasonCeremonyDraft.markSeen(row,function():String{return dm.guestSharedObject.flush();}))
            trace("Season display marker deferred");
    }
    private static function ownerRemoved(e:Event):void {
        var view:Object=e.currentTarget;
        if(e.target!==view)return;
        view.removeEventListener(Event.REMOVED_FROM_STAGE,ownerRemoved);delete lobbySeen[view];
        if(view===owner)close();
    }
    private static function paneRemoved(e:Event):void {if(e.target===pane)close();}
    private static function close():void {
        var p:Sprite=pane,v:Object=owner;
        pane=null;owner=null;active=null;selected=null;shine=null;box=null;reflection=null;
        if(stageRef){
            stageRef.removeEventListener(MouseEvent.MOUSE_DOWN,blockPointer,true);
            stageRef.removeEventListener(MouseEvent.MOUSE_UP,blockPointer,true);
            stageRef.removeEventListener(MouseEvent.CLICK,input,true);
        }
        stageRef=null;
        if(p){p.removeEventListener(Event.ENTER_FRAME,animate);p.removeEventListener(Event.REMOVED_FROM_STAGE,paneRemoved);}
        if(v)v.isInteractive=prevInteractive;
        if(p&&p.parent)p.parent.removeChild(p);
    }
}
}
