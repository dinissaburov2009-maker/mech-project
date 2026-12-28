package {
    import flash.display.Sprite;
    import flash.display.DisplayObject;
    import flash.events.MouseEvent;
    import flash.text.TextField;
    import flash.text.TextFormat;
    import flash.text.TextFormatAlign;

    // Native AIR overlay scoped to a local clan roster. Read-only captured
    // prices: no coin/kin wallet read, grant, save, network path or purchase
    // callback. A real authoritative receipt and delivery transaction must
    // first be implemented and independently tested.
    public final class LocalClanShopPreview {
        private static const PANEL:String="offlineClanShopReference";
        private static const WIDTH:int=800,HEIGHT:int=500;
        private static function label(value:String,x:int,y:int,w:int,h:int,size:int,color:uint,bold:Boolean=true,align:String="left"):TextField {
            var t:TextField=new TextField();
            t.defaultTextFormat=new TextFormat("_sans",size,color,bold,null,null,null,null,align);
            t.text=value;t.x=x;t.y=y;t.width=w;t.height=h;t.selectable=false;t.mouseEnabled=false;t.wordWrap=true;
            return t;
        }
        private static function rect(sprite:Sprite,x:int,y:int,w:int,h:int,fill:uint,line:uint=0):void {
            if(line)sprite.graphics.lineStyle(1.5,line);else sprite.graphics.lineStyle();
            sprite.graphics.beginFill(fill);sprite.graphics.drawRoundRect(x,y,w,h,8);sprite.graphics.endFill();sprite.graphics.lineStyle();
        }
        private static function tab(value:String,x:int,y:int,w:int,selected:Boolean,action:Function):Sprite {
            var b:Sprite=new Sprite();b.x=x;b.y=y;b.buttonMode=true;
            rect(b,0,0,w,32,selected?0x0B5B80:0x193449,selected?0x62D4EE:0x3B6984);
            b.addChild(label(value,0,5,w,26,15,0xF5F9FC,true,TextFormatAlign.CENTER));
            b.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void {e.stopPropagation();action();});
            return b;
        }
        private static function comma(n:int):String {
            var s:String=String(n);if(s.length<4)return s;
            return s.slice(0,s.length-3)+","+s.slice(-3);
        }
        private static function description(row:Object,kin:Boolean):String {
            if(kin)return "Original recorded exchange";
            if(row.id==1)return "50,000 gold";
            if(row.id==2)return "Epic · level 30 · 82,270 power";
            if(row.id==3)return "Original starter pack #7002";
            if(row.id==5)return "Premium account · 72 hours";
            if(row.id==6)return "5 item cards";
            if(row.id==7)return "Rare · level 20 · 25,840 power";
            return "";
        }
        private static function color(row:Object,kin:Boolean):uint {
            if(kin)return 0x8BCBFF;
            if(row.id==2)return 0xDA9CF7;
            if(row.id==7)return 0x81ACEE;
            if(row.id==5)return 0xFFC768;
            return 0xC6EAF4;
        }
        private static function card(host:Sprite,row:Object,kin:Boolean,x:int,y:int):void {
            var c:Sprite=new Sprite();c.x=x;c.y=y;
            rect(c,0,0,333,79,0x102C43,0x356681);
            var col:uint=color(row,kin);
            c.graphics.beginFill(col);c.graphics.drawRoundRect(7,8,4,63,3);c.graphics.endFill();
            c.addChild(label(String(row.name),18,6,296,27,17,col));
            c.addChild(label(description(row,kin),18,31,297,23,13,0xD4E5EE,false));
            c.graphics.beginFill(kin?0x295174:0x574069);
            c.graphics.drawRoundRect(17,54,151,20,7);c.graphics.endFill();
            c.addChild(label(comma(int(kin?row.kin:row.coins))+(kin?" Kin":" clan coins"),20,54,144,22,12,0xFFFFFF,true,TextFormatAlign.CENTER));
            c.addChild(label("REFERENCE ONLY",178,55,142,20,11,0xA7BEC9,true,TextFormatAlign.RIGHT));
            // No mouse input is attached to any offer card.
            c.mouseEnabled=false;c.mouseChildren=false;host.addChild(c);
        }
        public static function open(host:Sprite,kin:Boolean=false):void {
            if(!host||!host.parent)return;
            close(host);
            var layer:Sprite=new Sprite();layer.name=PANEL;
            // Opaque full-screen hit area prevents mouse-through to the clan
            // roster while the preview is open.
            layer.graphics.beginFill(0x061625);layer.graphics.drawRect(0,0,WIDTH,HEIGHT);layer.graphics.endFill();
            rect(layer,35,42,730,416,0x0B2137,0x1B9ED7);
            layer.addChild(label("CLAN STORE  •  OFFLINE REFERENCE",55,54,690,33,22,0x33C9E6));
            layer.addChild(tab("CLAN COINS",61,95,205,!kin,function():void{open(host,false);}));
            layer.addChild(tab("KIN",280,95,145,kin,function():void{open(host,true);}));
            layer.addChild(tab("BACK TO CLAN",546,95,193,false,function():void{close(host);}));
            var rows:Array=kin?LocalClanShopCatalog.kinRows():LocalClanShopCatalog.rows();
            for(var i:int=0;i<rows.length;i++)card(layer,rows[i],kin,61+(i%2)*345,139+int(i/2)*87);
            layer.addChild(label(kin?"Kin is a separate currency; not interchangeable with clan coins.":"All six prices and rewards match captured original metadata.",61,409,680,22,14,0xF5D17A,false));
            layer.addChild(label("Purchases unavailable: verified currency earning and delivery are not active.",61,432,680,22,13,0xC8DCE8,false));
            layer.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void {e.stopPropagation();});
            host.addChild(layer);
        }
        public static function close(host:Sprite):void {
            if(!host)return;
            var old:DisplayObject=host.getChildByName(PANEL);if(old&&old.parent==host)host.removeChild(old);
        }
    }
}
