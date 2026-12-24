package {
import flash.display.Sprite;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.desktop.Clipboard;
import flash.desktop.ClipboardFormats;
import flash.text.TextField;
import flash.text.TextFieldType;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;

// Manual, private exchange. A friend ghost is never represented as a live
// player, and no data is sent anywhere by the game.
public class LocalArenaGhostPanel {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var panel:Sprite;
    private static var code:TextField;
    private static var nick:TextField;
    private static var info:TextField;
    private static var owner:Object;
    private static var selected:Object;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function label(s:String,x:int,y:int,w:int,h:int,size:int=16):TextField {
        var t:TextField=new TextField();t.defaultTextFormat=new TextFormat("_sans",size,0xFFFFFF,true);
        t.text=s;t.x=x;t.y=y;t.width=w;t.height=h;t.wordWrap=true;t.mouseEnabled=false;return t;
    }
    private static function input(x:int,y:int,w:int,h:int,multi:Boolean,max:int):TextField {
        var t:TextField=new TextField();t.type=TextFieldType.INPUT;
        t.defaultTextFormat=new TextFormat("_sans",15,0xFFFFFF);
        t.background=true;t.backgroundColor=0x102F48;t.border=true;t.borderColor=0x5FA9E8;
        t.x=x;t.y=y;t.width=w;t.height=h;t.multiline=multi;t.wordWrap=multi;t.maxChars=max;return t;
    }
    private static function button(s:String,x:int,y:int,w:int,fn:Function):Sprite {
        var b:Sprite=new Sprite();b.graphics.lineStyle(2,0x4AB3ED);b.graphics.beginFill(0x075986);
        b.graphics.drawRoundRect(0,0,w,38,10);b.graphics.endFill();b.x=x;b.y=y;b.buttonMode=true;
        var t:TextField=label(s,0,7,w,25,15);t.defaultTextFormat=new TextFormat("_sans",15,0xFFFFFF,true,null,null,null,null,"center");t.text=s;
        b.addChild(t);b.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void {fn();});return b;
    }
    public static function install(screen:Object):void {
        var c:DisplayObjectContainer=screen as DisplayObjectContainer;
        var previous:DisplayObject=c.getChildByName("offlineGhostButton");
        if(previous)c.removeChild(previous);
        var b:Sprite=button("FRIEND GHOST",510,126,185,function():void {open(screen);});
        b.name="offlineGhostButton";c.addChild(b);
    }
    public static function open(screen:Object):void {
        if(LocalArenaMatch.active)return;
        close();owner=screen;selected=null;
        panel=new Sprite();panel.graphics.beginFill(0,0.87);panel.graphics.drawRect(0,0,800,500);panel.graphics.endFill();
        var box:Sprite=new Sprite();box.graphics.lineStyle(3,0x1B9ED7);box.graphics.beginFill(0x0B2137);
        box.graphics.drawRoundRect(40,42,720,416,10);box.graphics.endFill();panel.addChild(box);
        panel.addChild(label("FRIEND GHOST  •  OFFLINE",60,58,620,30,22));
        panel.addChild(label("Share only a mech code. Your friend's mech is controlled by a bot.",60,96,680,35,15));
        panel.addChild(label("Optional nickname:",60,137,170,26));
        nick=input(235,136,260,30,false,24);nick.text="Pilot";panel.addChild(nick);
        code=input(60,175,680,130,true,8192);panel.addChild(code);
        info=label("Paste a friend's code or export your first mech.",60,310,680,48);panel.addChild(info);
        panel.addChild(button("EXPORT MY MECH",60,365,160,function():void {try {code.text=LocalArenaGhost.exportMech(data(),1,nick.text);info.text="Code ready. Copy it and send it yourself.";selected=null;}catch(e:Error){info.text=e.message;}}));
        panel.addChild(button("COPY",230,365,100,function():void {try {if(code.text.length)Clipboard.generalClipboard.setData(ClipboardFormats.TEXT_FORMAT,code.text);info.text="Code copied to clipboard.";}catch(e:Error){info.text="Select and copy the code manually.";}}));
        panel.addChild(button("IMPORT CODE",341,365,140,importCode));
        panel.addChild(button("PLAY VS GHOST",492,365,180,play));
        panel.addChild(button("CLOSE",600,408,140,close));
        (screen as DisplayObjectContainer).addChild(panel);
    }
    private static function importCode():void {
        try {
            var dm:Object=data();
            selected=LocalArenaGhost.validate(dm,code.text);
            // Store just the validated code, never the source account.
            var state:Object=dm.guestSharedObject.data.mechLocalArena;
            if(!state) throw Error("Open local arena first");
            if(!(state.ghosts is Array))state.ghosts=[];
            var clean:String=JSON.stringify(selected);
            if(state.ghosts.indexOf(clean)<0) {state.ghosts.push(clean);if(state.ghosts.length>20)state.ghosts.shift();}
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Unable to save ghost");
            info.text="Saved: "+selected.nick+" • "+selected.weight+" kg • "+selected.parts.length+" parts. Practice only.";
        } catch(e:Error) {selected=null;info.text=e.message;}
    }
    private static function play():void {
        if(!selected)importCode();
        if(!selected)return;
        var c:Object=owner,g:Object=selected;
        close();
        LocalArenaMatch.beginGhost(c,g);
    }
    private static function close():void {
        if(panel && panel.parent)panel.parent.removeChild(panel);
        panel=null;owner=null;selected=null;code=null;nick=null;info=null;
    }
}
}
