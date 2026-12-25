package {
import flash.display.Sprite;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;

// A local simulated ranking table, never an official leaderboard.
// Rival records are based only on matches against this local guest.
public class LocalArenaLeague {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const NAMES:Array=["Raven","Atlas","Copper","Echo","Nova","Valkyrie","Circuit","Granite"];
    private static var panel:Sprite;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function bound(v:Number):int {return Math.max(1,Math.min(125,int(v)));}
    public static function ensure(s:Object):void {
        if(s.rivals && s.rivals.version==1)return;
        var rows:Object={};
        for(var i:int=0;i<NAMES.length;i++)rows[NAMES[i]]={progress:bound(s.progress+2*(i-3)),wins:0,losses:0};
        s.rivals={version:1,rows:rows};
        if(s.history is Array)for each(var h:Object in s.history) {
            if(h && (h.result=="win"||h.result=="loss"))applyResult(s,String(h.opponent),h.result=="win");
        }
    }
    private static function applyResult(s:Object,opponent:String,playerWon:Boolean):void {
        var match:Array=/^BOT: ([A-Za-z]+) \d+$/.exec(opponent);
        if(!match || NAMES.indexOf(match[1])<0)return;
        var r:Object=s.rivals.rows[match[1]];
        if(playerWon){r.losses++;r.progress=bound(r.progress-1);}
        else {r.wins++;r.progress=bound(r.progress+1);}
    }
    // Called after the existing high-water match ID guard, before guest save.
    public static function record(s:Object,opponent:String,playerWon:Boolean):void {
        // Initial migration includes the new last history row, so do not
        // count it again when this is the first result after an upgrade.
        if(!s.rivals||s.rivals.version!=1){ensure(s);return;}
        applyResult(s,opponent,playerWon);
    }
    private static function text(value:String,x:int,y:int,w:int,h:int,size:int=16,color:uint=0xFFFFFF):TextField {
        var t:TextField=new TextField();t.defaultTextFormat=new TextFormat("_sans",size,color,true);
        t.text=value;t.x=x;t.y=y;t.width=w;t.height=h;t.mouseEnabled=false;return t;
    }
    private static function button(value:String,x:int,y:int,w:int,fn:Function):Sprite {
        var b:Sprite=new Sprite();b.graphics.lineStyle(2,0x4AB3ED);b.graphics.beginFill(0x075986);
        b.graphics.drawRoundRect(0,0,w,38,10);b.graphics.endFill();b.x=x;b.y=y;b.buttonMode=true;
        var t:TextField=text(value,0,7,w,25,15);
        t.defaultTextFormat=new TextFormat("_sans",15,0xFFFFFF,true,null,null,null,null,"center");t.text=value;
        b.addChild(t);b.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void {fn();});return b;
    }
    public static function install(screen:Object):void {
        var c:DisplayObjectContainer=screen as DisplayObjectContainer;
        var previous:DisplayObject=c.getChildByName("offlineLeagueButton");if(previous)c.removeChild(previous);
        var b:Sprite=button("LOCAL LEAGUE",510,270,185,function():void{open(screen);});
        b.name="offlineLeagueButton";c.addChild(b);
    }
    public static function open(screen:Object):void {
        if(LocalArenaMatch.active)return;
        close();
        var dm:Object=data(),s:Object=dm.guestSharedObject.data.mechLocalArena;
        if(!s)return;
        ensure(s);dm.guestSharedObject.flush();
        var rows:Array=[{nick:"YOU",progress:int(s.progress),wins:int(s.wins),losses:int(s.losses),local:true}];
        for each(var name:String in NAMES) {
            var r:Object=s.rivals.rows[name];rows.push({nick:"BOT: "+name,progress:int(r.progress),wins:int(r.wins),losses:int(r.losses),local:false});
        }
        rows.sort(function(a:Object,b:Object):Number {
            if(a.progress!=b.progress)return b.progress-a.progress;
            return a.nick<b.nick?-1:a.nick>b.nick?1:0;
        });
        panel=new Sprite();panel.graphics.beginFill(0,0.87);panel.graphics.drawRect(0,0,800,500);panel.graphics.endFill();
        var box:Sprite=new Sprite();box.graphics.lineStyle(3,0x1B9ED7);box.graphics.beginFill(0x0B2137);box.graphics.drawRoundRect(35,42,730,416,10);box.graphics.endFill();panel.addChild(box);
        panel.addChild(text("LOCAL LEAGUE  •  SIMULATED RIVALS",55,54,680,38,22,0x33C9E6));
        panel.addChild(text("Original rank table; rival records are only matches against you.",55,88,680,26,15));
        panel.addChild(text("POS",63,118,55,26,15,0xF5D17A));
        panel.addChild(text("PILOT",120,118,224,26,15,0xF5D17A));
        panel.addChild(text("RANK",350,118,100,26,15,0xF5D17A));
        panel.addChild(text("PROGRESS",450,118,140,26,15,0xF5D17A));
        panel.addChild(text("W / L",600,118,140,26,15,0xF5D17A));
        for(var i:int=0;i<rows.length;i++){
            var row:Object=rows[i],y:int=145+i*28;
            var bg:Sprite=new Sprite();bg.graphics.beginFill(row.local?0x176180:0x102F48);bg.graphics.drawRect(55,y,690,25);bg.graphics.endFill();panel.addChild(bg);
            panel.addChild(text(String(i+1),63,y,55,26));
            panel.addChild(text(row.nick,120,y,224,26));
            panel.addChild(text(String(dm.getLadderRankByProgress(row.progress)),350,y,100,26));
            panel.addChild(text(row.progress+"/125",450,y,140,26));
            panel.addChild(text(row.wins+" / "+row.losses,600,y,140,26));
        }
        panel.addChild(button("CLOSE",600,408,140,close));
        (screen as DisplayObjectContainer).addChild(panel);
    }
    private static function close():void {if(panel&&panel.parent)panel.parent.removeChild(panel);panel=null;}
}
}
