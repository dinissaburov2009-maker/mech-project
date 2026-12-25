package {
import flash.display.StageQuality;
import flash.utils.getQualifiedClassName;
import flash.utils.getDefinitionByName;
import flash.utils.Dictionary;
import flash.utils.setTimeout;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.BitmapData;
import flash.events.Event;
import flash.geom.Rectangle;
import flash.display.Bitmap;
import flash.geom.Matrix;
import flash.net.SharedObject;

// Persist the native setting and let HIGH apply to thumbnails only.
// Native HIGH uses antialiased thumbnails at their display pixel density.
public class MechGraphics {
    private static var loaded:Boolean;
    private static var selected:int=-1;
    private static var disk:SharedObject;
    private static var refined:uint;
    private static var failed:uint;
    private static var lastDensity:Number=1;
    private static var mechCaches:uint=0;
    private static var mechDraws:uint=0;
    private static var mechFailures:uint=0;
    private static var queued:Dictionary=new Dictionary(true);
    public static function prepareMech(value:Object,st:Object):void {
        if(!high(st) || !(value is DisplayObjectContainer)) return;
        var view:DisplayObjectContainer=value as DisplayObjectContainer;
        if(view.stage) queueMech(view);
        else view.addEventListener(Event.ADDED_TO_STAGE,mechAdded,false,0,true);
    }
    private static function mechAdded(e:Event):void {
        var view:DisplayObjectContainer=e.currentTarget as DisplayObjectContainer;
        if(!view)return;
        view.removeEventListener(Event.ADDED_TO_STAGE,mechAdded);
        queueMech(view);
    }
    private static function queueMech(view:DisplayObjectContainer):void {
        if(queued[view])return;
        queued[view]=true;
        setTimeout(function():void {
            delete queued[view];
            if(view.stage && high(view.stage)) refreshMech(view,true,false);
        },0);
    }
    private static function refreshMech(view:DisplayObjectContainer,enhance:Boolean,freeze:Boolean):void {
        try {
            var v:Object=view;
            if(freeze)v.deactivateBreathing();
            for each(var holder:Object in v.getItemsHolder()) {
                if(holder && holder.item && holder.item.itemGrp is DisplayObjectContainer)
                    visitPart(holder.item.itemGrp,view.stage,enhance);
            }
        } catch(e:Error) {trace("mech cache",e.message);}
    }
    private static var snapshots:Dictionary=new Dictionary(true);
    public static function labScan(st:DisplayObjectContainer,enhance:Boolean):String {
        mechCaches=0;
        var views:uint=visitViews(st,enhance,true);
        return "views "+views+" caches "+mechCaches+" "+(enhance?"2x":"original");
    }
    private static function visitViews(root:DisplayObjectContainer,enhance:Boolean,freeze:Boolean=false):uint {
        var count:uint=0;
        if(getQualifiedClassName(root).indexOf("::BMMechView")>=0) {
            refreshMech(root,enhance,freeze);
            return 1;
        }
        for(var i:int=0;i<root.numChildren;i++) {
            var d:DisplayObject=root.getChildAt(i);
            if(d is DisplayObjectContainer) count+=visitViews(d as DisplayObjectContainer,enhance,freeze);
        }
        return count;
    }
    private static function visitPart(part:DisplayObject,st:Object,enhance:Boolean):void {
        try {
            if(part.cacheAsBitmap) {
                var m:Matrix=Object(part)["cacheAsBitmapMatrix"] as Matrix;
                if(!m || (m.b==0 && m.c==0 && m.tx==0 && m.ty==0 && m.a==m.d)) {
                    if(enhance) {
                        if(!snapshots[part]) snapshots[part]={matrix:m?m.clone():null};
                        var b:Rectangle=part.getBounds(part);
                        var d:Number=Math.min(3,Math.max(2,density(part,st,b.width,b.height)),1024/Math.max(1,b.width,b.height),Math.sqrt(1048576/Math.max(1,b.width*b.height)));
                        if(d>=1) {
                            Object(part)["cacheAsBitmapMatrix"]=new Matrix(d,0,0,d);
                            part.cacheAsBitmap=true;
                            mechCaches++;
                        }
                    } else if(snapshots[part]) {
                        Object(part)["cacheAsBitmapMatrix"]=snapshots[part].matrix;
                        part.cacheAsBitmap=true;
                        delete snapshots[part];
                        mechCaches++;
                    }
                }
            }
        } catch(e:Error) {}
        if(part is DisplayObjectContainer) {
            var c:DisplayObjectContainer=part as DisplayObjectContainer;
            for(var i:int=0;i<c.numChildren;i++) visitPart(c.getChildAt(i),st,enhance);
        }
    }

    public static function diagnostic():String {
        return " mechCache "+mechCaches+" draw "+mechDraws+"/"+mechFailures+" ico "+refined+"/"+failed+" @"+lastDensity.toFixed(2);
    }

    private static function load():void {
        if (loaded) return;
        loaded=true;
        try {
            disk=SharedObject.getLocal("mechOfflineGraphics1");
            if (disk.data.hasOwnProperty("quality")) {
                var q:int=int(disk.data.quality);
                if (q>=0 && q<=2) selected=q;
            }
        } catch (e:Error) { trace("Offline quality read",e.message); }
    }

    public static function apply(st:Object):void {
        if (!st) return;
        load();
        // Preserve the original startup quality until the player chooses.
        if (selected>=0) {
            var q:String=[StageQuality.LOW,StageQuality.MEDIUM,StageQuality.HIGH][selected];
            if (String(st.quality).toLowerCase()!=q.toLowerCase()) st.quality=q;
        }
    }

    public static function save(st:Object):void {
        if (!st) return;
        load();
        var value:String=String(st.quality).toLowerCase();
        selected=value=="low"?0:value=="medium"?1:2;
        try {
            if (disk) { disk.data.quality=selected; disk.flush(); }
        } catch (e:Error) { trace("Offline quality save",e.message); }
        if(st is DisplayObjectContainer) visitViews(st as DisplayObjectContainer,high(st),false);
    }
    // The original preferences screen sets these native fields immediately,
    // then tries to save through a server. Keep just visual preferences local.
    public static function savePreference(key:String):void {
        if(key!="breathing" && key!="particles")return;
        load();
        try {
            var dm:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMDataManager")).getInstance();
            if(!disk||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)return;
            var value:int=int(dm.myProfile.getSetting(key));
            if(value<0||value>(key=="breathing"?1:3))return;
            disk.data[key]=value;disk.flush();
        }catch(e:Error){trace("Local visual setting save",e.message);}
    }
    public static function applyPreferences(dm:Object):void {
        load();
        try {
            if(!disk||!dm.myProfile||dm.player1PlayerID!=dm.LOCAL_PLAYER_ID)return;
            for each(var key:String in ["breathing","particles"]) {
                if(!disk.data.hasOwnProperty(key))continue;
                var value:int=int(disk.data[key]);
                if(value<0||value>(key=="breathing"?1:3))continue;
                dm.myProfile.setSetting(key,value);
                if(key=="breathing")dm.breathingEffect=value==1;
                else {dm.movieClipParticleEffectsLevel=value;dm.movieClipParticleEffects=value>0;dm.refreshMovieClipParticlesRatio();}
            }
        }catch(e:Error){trace("Local visual setting restore",e.message);}
    }
    private static function high(st:Object):Boolean {
        if (!st) return false;
        var q:String=String(st.quality).toLowerCase();
        return q=="high" || q=="best";
    }

    // AIR uses logical SWF coordinates on a high-resolution Android
    // display. Match the cache to the physical size of this icon, not the
    // original identity matrix or a fixed 2x multiplier.
    private static function density(part:DisplayObject, st:Object, w:Number, h:Number):Number {
        var physical:Number=1;
        try {
            if (st.stageWidth>0 && st.stageHeight>0) {
                physical=Math.max(1,Math.min(st.fullScreenWidth/st.stageWidth,
                                             st.fullScreenHeight/st.stageHeight));
            }
            var cs:Number=Number(st.contentsScaleFactor);
            if (isFinite(cs) && cs>0) physical=Math.max(physical,cs);
        } catch (e:Error) {}
        var m:Matrix=part.transform.concatenatedMatrix;
        var scale:Number=Math.max(Math.sqrt(m.a*m.a+m.b*m.b),
                                  Math.sqrt(m.c*m.c+m.d*m.d));
        if (!isFinite(scale) || scale<=0) scale=1;
        // Never reduce original detail; bound memory for unusually large art.
        return Math.max(1,Math.min(3,physical*scale,1024/Math.max(1,w,h),
                                  Math.sqrt(1048576/Math.max(1,w*h))));
    }

    private static function refreshCache(part:DisplayObject, st:Object):void {
        if (!high(st) || !part.cacheAsBitmap) return;
        try {
            var m:Matrix=Object(part)["cacheAsBitmapMatrix"] as Matrix;
            if (m && (m.b!=0 || m.c!=0 || m.tx!=0 || m.ty!=0 || m.a!=m.d)) return;
            var bounds:Rectangle=part.getBounds(part);
            var d:Number=density(part,st,bounds.width,bounds.height);
            Object(part)["cacheAsBitmapMatrix"]=new Matrix(d,0,0,d);
            part.cacheAsBitmap=true;
        } catch (e:Error) { trace("Offline icon cache",e.message); }
    }

    // Only positive-size BMItem thumbnails are passed here. Re-evaluate the
    // native cache after the icon has been fitted and attached to its tile.
    public static function prepareIcon(value:Object, st:Object):void {
        if (!high(st) || !(value is DisplayObject)) return;
        try {
            if (value.hasOwnProperty("loading") && value.loading) return;
            var part:DisplayObject=value as DisplayObject;
            if (part.stage) refreshCache(part,st);
            else part.addEventListener(Event.ADDED_TO_STAGE,iconAdded,false,0,true);
        } catch (e:Error) { trace("Offline icon prepare",e.message); }
    }
    private static function iconAdded(e:Event):void {
        var part:DisplayObject=e.currentTarget as DisplayObject;
        if (!part) return;
        part.removeEventListener(Event.ADDED_TO_STAGE,iconAdded);
        refreshCache(part,part.stage);
    }

    // colorItemGrp creates a new low-resolution gpuImage AFTER BMItem.initialize
    // and resets the cache matrix. Redraw that exact native bitmap before the
    // original color layers are detached. Retain its geometry and all overlays.
    // Called only for the native true (icon) color path, on HIGH.
    public static function refineColoredIcon(value:Object, st:Object, mech:Boolean=false):void {
        if (!high(st) || !(value is DisplayObjectContainer)) return;
        var part:DisplayObjectContainer=value as DisplayObjectContainer;
        var bitmap:Bitmap=value.gpuImage as Bitmap;
        if (!bitmap || bitmap.parent!==part || !bitmap.bitmapData) return;
        var old:BitmapData=bitmap.bitmapData;
        var replacement:BitmapData;
        var w:Number=bitmap.width, h:Number=bitmap.height;
        var index:int=part.getChildIndex(bitmap);
        var wasCached:Boolean=part.cacheAsBitmap;
        var previous:Matrix=Object(part)["cacheAsBitmapMatrix"] as Matrix;
        try {
            var d:Number=density(part,st,old.width,old.height);
            if(mech) d=Math.max(1,Math.min(3,Math.max(2,d),1024/Math.max(1,old.width,old.height),Math.sqrt(1048576/Math.max(1,old.width*old.height))));
            part.removeChild(bitmap);
            Object(part)["cacheAsBitmapMatrix"]=null;
            part.cacheAsBitmap=false;
            replacement=new BitmapData(Math.ceil(old.width*d),Math.ceil(old.height*d),true,0);
            replacement.drawWithQuality(part,new Matrix(d,0,0,d),null,null,null,true,StageQuality.BEST);
            bitmap.bitmapData=replacement;
            bitmap.width=w;
            bitmap.height=h;
            bitmap.smoothing=true;
            old.dispose();
            replacement=null;
            if(mech) mechDraws++;else refined++;
            lastDensity=d;
        } catch (e:Error) {
            if(mech) mechFailures++;else failed++;
            if (replacement) {
                bitmap.bitmapData=old;
                bitmap.width=w;
                bitmap.height=h;
                replacement.dispose();
            }
            trace("Offline icon color quality",e.message);
        } finally {
            if (!bitmap.parent) part.addChildAt(bitmap,Math.min(index,part.numChildren));
            Object(part)["cacheAsBitmapMatrix"]=previous;
            part.cacheAsBitmap=wasCached;
            if(mech) visitPart(part,st,true);
            else {refreshCache(part,st);prepareIcon(part,st);}
        }
    }

    public static function smoothIcon(value:Object, st:Object):void {
        if (high(st) && value is Bitmap) Bitmap(value).smoothing=true;
    }
}
}
