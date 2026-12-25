package {
import flash.display.Sprite;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.events.MouseEvent;
import flash.geom.Rectangle;
import flash.utils.getDefinitionByName;

// Native mission tabs use MouseEvent listeners, but the world-map drag hit
// area can receive mobile touches first and unselect the mission. Bring the
// existing panel forward and route only the three tab taps to original
// handlers, retaining every unlock condition and reward calculation.
public class LocalDifficultyTouch {
    public static function install(panel:Object,nativeX:Number):void {
        try {
            var c:DisplayObjectContainer=panel as DisplayObjectContainer;
            if(!c||!c.parent)return;
            // The original show() has just scheduled its slide to _startX.
            // Use that exact native destination immediately; overlapping
            // map hide/show tweens otherwise move the tab hit area mid-tap.
            Object(getDefinitionByName("com.greensock.TweenMax")).killTweensOf(c);
            c.x=nativeX;
            c.parent.setChildIndex(c,c.parent.numChildren-1);
            c.mouseEnabled=true;c.mouseChildren=true;
            var old:DisplayObject=c.getChildByName("localDifficultyTabs");
            if(old)c.removeChild(old);
            var holder:Sprite=new Sprite();holder.name="localDifficultyTabs";
            for(var i:int=0;i<3;i++)addTab(holder,c,panel["btnTab"+i] as DisplayObject);
            c.addChild(holder);
        }catch(e:Error){trace("Local mission touch",e.message);}
    }
    private static function addTab(holder:Sprite,panel:DisplayObjectContainer,tab:DisplayObject):void {
        if(!tab)return;
        var r:Rectangle=tab.getBounds(panel),hit:Sprite=new Sprite();
        hit.graphics.beginFill(0,0);hit.graphics.drawRect(r.x,r.y,r.width,r.height);hit.graphics.endFill();hit.buttonMode=true;
        hit.addEventListener(MouseEvent.MOUSE_DOWN,function(event:MouseEvent):void {event.stopImmediatePropagation();});
        hit.addEventListener(MouseEvent.MOUSE_UP,function(event:MouseEvent):void {event.stopImmediatePropagation();});
        hit.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void{
            event.stopImmediatePropagation();
            tab.dispatchEvent(new MouseEvent(MouseEvent.CLICK,false,false));
        });
        holder.addChild(hit);
    }
}
}
