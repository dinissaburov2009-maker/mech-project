package {
import flash.display.Sprite;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;

// Only the single captured raid preview is available offline. Practice one
// captured active mech with the native battle engine; never award server loot.
public class LocalRaidPanel {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var panel:Sprite;
    private static var owner:Object;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function text(s:String,x:int,y:int,w:int,h:int,size:int=16,color:uint=0xFFFFFF):TextField {
        var t:TextField=new TextField();t.defaultTextFormat=new TextFormat("_sans",size,color,true);
        t.text=s;t.x=x;t.y=y;t.width=w;t.height=h;t.wordWrap=true;t.mouseEnabled=false;return t;
    }
    private static function button(value:String,x:int,y:int,w:int,fn:Function):Sprite {
        var b:Sprite=new Sprite();b.graphics.lineStyle(2,0x4AB3ED);b.graphics.beginFill(0x075986);
        b.graphics.drawRoundRect(0,0,w,38,10);b.graphics.endFill();b.x=x;b.y=y;b.buttonMode=true;
        var t:TextField=text(value,0,7,w,25,15);
        t.defaultTextFormat=new TextFormat("_sans",15,0xFFFFFF,true,null,null,null,null,"center");t.text=value;
        b.addChild(t);b.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void {fn();});return b;
    }
    private static function tileColor(kind:String):uint {
        if(kind=="START")return 0x287B49;
        if(kind.charAt(0)=="B")return 0x8B383B;
        if(kind.charAt(0)=="M")return 0x135C8C;
        if(kind.charAt(0)=="T")return 0x8B692D;
        if(kind=="XX")return 0x152636;
        return 0x234258;
    }
    public static function open(screen:Object):void {
        if(LocalArenaMatch.active || !screen || !screen.parent)return;
        close();owner=screen;
        var row:Object=OfflineRaid.snapshot(), lay:Object=row.mapLayout.layout;
        panel=new Sprite();panel.graphics.beginFill(0,0.87);panel.graphics.drawRect(0,0,800,500);panel.graphics.endFill();
        var box:Sprite=new Sprite();box.graphics.lineStyle(3,0x1B9ED7);box.graphics.beginFill(0x0B2137);box.graphics.drawRoundRect(35,42,730,416,10);box.graphics.endFill();panel.addChild(box);
        panel.addChild(text("RAID PRACTICE  •  OFFLINE",55,54,680,38,22,0x33C9E6));
        panel.addChild(text("Captured raid #"+row.raidID+"  |  Day "+row.raidDay+"  |  Capture level "+row.currentLevel+"  |  2 mechs per player",55,88,690,30,16));
        var tiles:Object={};var groups:Array=String(lay.layout).split("|");
        for each(var group:String in groups){var values:Array=group.split("_");var kind:String=String(values.shift());for each(var id:String in values)tiles[int(id)]=kind;}
        tiles[int(lay.startLocation)]="START";
        for(var i:int=1;i<=int(lay.rows)*int(lay.columns);i++){
            var k:String=tiles[i]||"·",x:int=55+(i-1)%7*47,y:int=125+int((i-1)/7)*42;
            var t:Sprite=new Sprite();t.graphics.lineStyle(1,0x4D6F86);t.graphics.beginFill(tileColor(k));t.graphics.drawRect(x,y,44,39);t.graphics.endFill();panel.addChild(t);
            panel.addChild(text(String(i)+"\n"+k,x+3,y+1,41,38,12,k=="START"?0xB9F2C2:0xFFFFFF));
        }
        panel.addChild(text("ORIGINAL CAPTURE",405,125,325,27,17,0xF5D17A));
        panel.addChild(text("Map theme "+row.mapLayout.themeID+" • 6 × 7\nCaptured enemy pairs: ME / JP / TK / BS\nRecorded reward: 9,000 gold + 4 tokens",405,157,325,95,16));
        panel.addChild(text("Practice: one captured raid mech, 773 kg, 13 original parts.\nNo actual raid score, online leaderboard or reward.",405,252,325,100,16,0xD6E4EE));
        panel.addChild(button("PRACTICE VS CAPTURED MECH",407,365,333,practice));
        panel.addChild(button("CLOSE",600,408,140,close));
        (screen as DisplayObjectContainer).addChild(panel);
    }
    private static function practice():void {
        var screen:Object=owner;
        try {
            var dm:Object=data(), row:Object=OfflineRaid.snapshot();
            var valid:Object=LocalArenaGhost.validate(dm,JSON.stringify(row.practice));
            close();LocalArenaMatch.beginRaidPractice(screen,valid);
        }catch(e:Error){close();Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().screenConfirmation.displayCustomMessage(e.message);}
    }
    private static function close():void {if(panel&&panel.parent)panel.parent.removeChild(panel);panel=null;owner=null;}
}
}
