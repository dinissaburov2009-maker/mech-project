package {
import flash.display.StageQuality;
import flash.display.Stage;
import flash.display.Bitmap;
import flash.display.BitmapData;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.MovieClip;
import flash.events.Event;
import flash.geom.Matrix;
import flash.geom.Rectangle;
import flash.utils.Dictionary;
import flash.utils.getQualifiedClassName;
import flash.filters.GlowFilter;
import flash.text.TextField;
import flash.utils.setTimeout;
import flash.utils.getDefinitionByName;
import flash.net.SharedObject;

// Physical-density HIGH assets. Native layers, colors, transforms, clipping
// and animations remain authoritative; mobile battle renderer is separate.
public class MechGraphics {
    private static var loaded:Boolean;
    private static var selected:int=-1;
    private static var disk:SharedObject;
    private static const ACTIVE:Boolean=true;
    private static const CACHE_COLORED_PARENT:Boolean=true;
    private static const CACHE_BATTLE_PARENT:Boolean=false;
    private static const REUSE_STATIC_MECHS:Boolean=true;
    private static const REUSE_STATIC_ICONS:Boolean=true;
    private static var currentMech:Object;
    private static var stageRef:Stage;
    private static var failures:uint=0;
    private static var pending:Dictionary=new Dictionary(true);
    private static var matrices:Dictionary=new Dictionary(true);
    private static var ready:Array=[];private static var scheduled:Boolean=false;
    private static var icons:Dictionary=new Dictionary(true),baked:Dictionary=new Dictionary(true);
    private static var cache:Object={},cacheOrder:Array=[],cachePixels:Number=0,seen:Object={},seenOrder:Array=[];
    private static var sceneParts:Dictionary=new Dictionary(true),observed:Object={};
    private static var currentScene:String="";



    // Selected HIGH asset quality is independent of native mobile battle
    // renderer. Never persist the temporary renderer override.
    private static const BATTLE_RENDERER:String=StageQuality.MEDIUM;
    private static var rendererOverride:Boolean=false;
    private static function assetHigh(q:String):Boolean {return high(q)||(rendererOverride&&selected==2);}
    private static function battleRendererAllowed():Boolean {
        if(selected!=2)return false;
        try{var sm:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMScreensManager")).getInstance();
            var dm:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMDataManager")).getInstance();
            return dm.runAsMobile&&!dm.battle_gamePaused&&sm.isScreenOpened("screenBattle")&&sm.screenBattle&&sm.screenBattle.parent&&sm.screenBattle.opponentAvailable&&
                !sm.secondaryBattleScreensOpenedIgnoringBattleBonus&&!sm.isScreenOpened("screenBattleOptions")&&!sm.isScreenOpened("screenProfileOptions");
        }catch(e:Error){return false;}return false;
    }
    private static function restoreRenderer():void {
        if(!rendererOverride)return;rendererOverride=false;
        try{var st:Stage=stageRef||stageFor();var q:String=[StageQuality.LOW,StageQuality.MEDIUM,StageQuality.HIGH][selected];if(st&&selected>=0&&String(st.quality).toLowerCase()!=q.toLowerCase()){st.quality=q;}}catch(e:Error){}
    }
    // Native add/remove-screen hooks run before screen creation/removal;
    // options and results must see the real selected stage quality.
    public static function screenTransition(op:int,name:String):void {
        if(!rendererOverride)return;
        if(op==57&&name=="screenBattle")restoreRenderer();
        if(op==56&&(name=="screenBattleOptions"||name=="screenProfileOptions"||name=="screenBattleResult"||name=="screenVS"||name=="screenConfirmation"||name=="screenPopUp"||name=="screenMainMenu"||name=="screenWorkshop"))restoreRenderer();
    }
    private static function high(q:String):Boolean {q=q.toLowerCase();return q=="high"||q=="best";}
    private static function stageFor():Stage {
        return Object(getDefinitionByName("net.battleMechsMulti.managers.BMScreensManager")).getInstance().stagePointer as Stage;
    }
    public static function diagnostic():String {
        var actual:String=stageRef?String(stageRef.quality).toUpperCase():"?";
        var assets:String=selected>=0?["LOW","MEDIUM","HIGH"][selected]:actual;
        return " • assets "+assets+" • render "+actual+(failures?" • gfx err "+failures:"");
    }
    public static function temporaryColorQuality(st:Object,medium:Boolean):void {
        // Same requested native values outside HIGH, including desktop path.
        if(ACTIVE && assetHigh(String(st.quality))) {
            try{var dm:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMDataManager")).getInstance();
                if(dm.runAsMobile)return;}catch(e:Error){}
        }
        st.quality=medium?StageQuality.MEDIUM:StageQuality.LOW;
    }
    private static function physical(st:Stage):Number {
        var d:Number=1;
        if(!st)return d;
        try {
            if(st.stageWidth>0&&st.stageHeight>0)d=Math.max(1,Math.min(st.fullScreenWidth/st.stageWidth,st.fullScreenHeight/st.stageHeight));
            var cs:Number=Number(Object(st)["contentsScaleFactor"]);
            if(isFinite(cs)&&cs>0)d=Math.max(d,cs);
        }catch(e:Error){}
        return d;
    }
    private static function scale(o:DisplayObject):Number {
        var m:Matrix=o.transform.concatenatedMatrix;
        var d:Number=Math.max(Math.sqrt(m.a*m.a+m.b*m.b),Math.sqrt(m.c*m.c+m.d*m.d));
        return isFinite(d)&&d>0?d:1;
    }
    private static function bounded(d:Number,w:Number,h:Number):Number {
        // Round upward to quarter-density buckets, not blanket 2x/3x.
        d=Math.ceil(Math.max(1,d)*4)/4;
        return Math.max(1,Math.min(3,d,1024/Math.max(1,w,h),Math.sqrt(1048576/Math.max(1,w*h))));
    }
    // Only positive-size inventory art is eligible. Its final apparent size is
    // bounded by native tile dimensions in the game's 800x480 design space.
    private static function iconCap(st:Stage,part:MovieClip,info:Object,w:Number,h:Number):Number {
        var design:Number=physical(st);
        if(st)try{var x:Number=st.fullScreenWidth,y:Number=st.fullScreenHeight;if(x>0&&y>0)design=Math.max(1,Math.min(x/800,y/480));}catch(e:Error){}
        var bw:Number=Number(info.w),bh:Number=Number(info.h);
        // Prefer actual fitted bounds within BMItem when available.
        try{var parent:DisplayObject=part.parent;while(parent&&getQualifiedClassName(parent).indexOf("::BMItem")<0)parent=parent.parent;
            if(parent){var b:Rectangle=part.getBounds(parent);bw=Math.min(bw,b.width);bh=Math.min(bh,b.height);}
        }catch(e2:Error){}
        return Math.max(1,design*Math.max(bw/Math.max(1,w),bh/Math.max(1,h)));
    }
    private static function signature(o:DisplayObject,out:Array,limits:Object,depth:int):Boolean {
        if(++limits.n>100||depth>12||o.mask||o is Bitmap||o is TextField)return false;
        var m:Matrix=o.transform.matrix,ct:Object=o.transform.colorTransform;
        if(!m||!ct)return false;
        var frame:int=0;
        if(o is MovieClip){var clip:MovieClip=o as MovieClip;frame=clip.currentFrame;
            if(o.visible&&o.alpha>0&&clip.totalFrames>1)return false;}
        var b:Rectangle=o.getBounds(o);out.push([getQualifiedClassName(o),frame,o.visible,o.alpha,o.blendMode,m.a,m.b,m.c,m.d,m.tx,m.ty,ct.redMultiplier,ct.greenMultiplier,ct.blueMultiplier,ct.alphaMultiplier,ct.redOffset,ct.greenOffset,ct.blueOffset,ct.alphaOffset,b.x,b.y,b.width,b.height].join(","));
        for each(var f:Object in o.filters){if(!(f is GlowFilter))return false;out.push(["glow",f.color,f.alpha,f.blurX,f.blurY,f.strength,f.quality,f.inner,f.knockout].join(","));}
        if(o is DisplayObjectContainer){var c:DisplayObjectContainer=o as DisplayObjectContainer;out.push("children="+c.numChildren);for(var i:int=0;i<c.numChildren;i++)if(!signature(c.getChildAt(i),out,limits,depth+1))return false;}
        return true;
    }
    private static function reusableKey(part:MovieClip,color:Number,w:int,h:int,pw:int,ph:int,scene:String):String {
        var icon:Boolean=icons[part]!=null;
        if((icon?!REUSE_STATIC_ICONS:(!REUSE_STATIC_MECHS||(scene!="hangar"&&scene!="workshop")))||pw*ph<12000||part.gpuImage||part.camoHolder)return null;
        var name:String=getQualifiedClassName(part);
        if(name.indexOf("com.supermechs.itemsLibrary")!=0||name.indexOf("TripleEclipse")>=0)return null;
        // Two-encounter admission. Avoid costly signatures for unique one-off art.
        var preliminary:String=(icon?"Icon|":"Mech|"+scene+"|")+name+"|"+color+"|"+w+"x"+h+"|"+pw+"x"+ph;
        if(!seen[preliminary]){seen[preliminary]=true;seenOrder.push(preliminary);if(seenOrder.length>128)delete seen[seenOrder.shift()];return null;}
        var out:Array=[preliminary];if(!signature(part,out,{n:0},0))return null;
        return out.join(";");
    }
    private static function dropMaster(key:String):void {
        var e:Object=cache[key];if(!e)return;cachePixels-=e.pixels;e.data.dispose();delete cache[key];
        var i:int=cacheOrder.indexOf(key);if(i>=0)cacheOrder.splice(i,1);
    }
    private static function cloneMaster(key:String):BitmapData {
        if(!key||!cache[key])return null;
        try{var copy:BitmapData=cache[key].data.clone();var i:int=cacheOrder.indexOf(key);if(i>=0)cacheOrder.splice(i,1);cacheOrder.push(key);return copy;}
        catch(e:Error){dropMaster(key);return null;}return null;
    }
    private static function storeMaster(key:String,data:BitmapData):void {
        if(!key||cache[key])return;
        var p:Number=data.width*data.height;if(p>2097152)return;
        while(cacheOrder.length&&(cacheOrder.length>=32||cachePixels+p>2097152))dropMaster(cacheOrder[0]);
        try{cache[key]={data:data.clone(),pixels:p};cacheOrder.push(key);cachePixels+=p;}catch(e:Error){}
    }
    private static function clearMasters():void {while(cacheOrder.length)dropMaster(cacheOrder[0]);seen={};seenOrder=[];}
    private static function highNow(part:DisplayObject=null):Boolean {
        try{var st:Stage=(part&&part.stage)?part.stage:stageRef||stageFor();return st&&assetHigh(String(st.quality));}catch(e:Error){return false;}return false;
    }
    private static function sceneKind(view:Object):String {
        if(view&&view.useDamageDecals)return "battle";
        try{var sm:Object=Object(getDefinitionByName("net.battleMechsMulti.managers.BMScreensManager")).getInstance();
            // Native refreshMechView inserts its view in this exact public
            // holder before buildMech, including first screen transition.
            if(sm.screenWorkshop&&view.parent===sm.screenWorkshop.mechViewHolder&&Math.abs(Number(view.sizeRatio)-0.58)<0.001)return "workshop";
            if(sm.isScreenOpened("screenMainMenu")&&!sm.isScreenOpened("screenVS")&&Math.abs(Number(view.sizeRatio)-0.8)<0.001)return "hangar";
        }catch(e:Error){}
        return "other";
    }
    private static function sceneKey(scene:String,ratio:Number,st:Stage):String {
        return scene+"|"+ratio.toFixed(3)+"|"+(st?st.stageWidth+"x"+st.stageHeight+"|"+st.fullScreenWidth+"x"+st.fullScreenHeight:"none");
    }
    private static function predictedSceneScale(scene:String,ratio:Number,st:Stage):Number {
        // Native Workshop 0.58 and regular Battle 0.7 already include their
        // intended view shrink. Main-menu carousel has an enlarged front platform.
        var estimated:Number=ratio*(scene=="hangar"?1.9:1.0)*1.05;
        var key:String=sceneKey(scene,ratio,st),last:Number=Number(observed[key]);
        if(isFinite(last)&&last>0)estimated=Math.max(estimated,last*1.05);
        return estimated;
    }
    public static function beginMech(view:Object):void {
        if(!ACTIVE||!highNow(view as DisplayObject))return;
        currentMech=view;currentScene=sceneKind(view);
        // A failed native build cannot retain a stale context across frames.
        setTimeout(function():void{if(currentMech===view){currentMech=null;currentScene="";}},0);
    }
    public static function endMech(view:Object):void {
        var scene:String=currentMech===view?currentScene:sceneKind(view),ratio:Number=Number(view.sizeRatio);
        if(currentMech===view){currentMech=null;currentScene="";}
        if(!ACTIVE||!highNow(view as DisplayObject))return;
        try {for each(var holder:Object in view.getItemsHolder())if(holder&&holder.item&&holder.item.itemGrp){
            var p:DisplayObject=holder.item.itemGrp as DisplayObject;if(p){sceneParts[p]={scene:scene,ratio:ratio};queue(p);}
        }}catch(e:Error){failures++;}
    }
    public static function coloredBitmap(partObject:Object,bitmapObject:Object,originalQuality:String,icon:Boolean,color:Number=0):Bitmap {
        var part:MovieClip=partObject as MovieClip;var original:BitmapData=bitmapObject as BitmapData;
        var info:Object=icons[part];icon=icon||info!=null;
        var replacement:BitmapData=null,result:Bitmap=null;
        if(ACTIVE&&assetHigh(originalQuality)) {
            var previous:Object=null,wasCached:Boolean=part.cacheAsBitmap,changed:Boolean=false;
            try {
                var st:Stage=part.stage||stageRef||stageFor();
                var ps:Number=physical(st),partScale:Number=scale(part),viewScale:Number=1,ratio:Number=1;
                var scene:String=(!icon&&currentMech)?currentScene:"",d:Number=ps*partScale;
                if(!icon&&currentMech is DisplayObject){
                    var v:DisplayObject=currentMech as DisplayObject;
                    ratio=Number(currentMech.sizeRatio);
                    if(scene=="hangar"||scene=="workshop"||scene=="battle") {
                        // Detached AIR concatenated matrices are not the final
                        // screen fit (observed sentinel-like 5x); use native
                        // sizeRatio/known scene fit plus real attached samples.
                        viewScale=predictedSceneScale(scene,ratio,st);d=ps*viewScale;
                    }else if(!(v is DisplayObjectContainer)||!(v as DisplayObjectContainer).contains(part)){viewScale=scale(v);d*=ratio*viewScale*1.05;}
                }
                if(!isFinite(d)||d<1)d=1;
                var w:int=original.width,h:int=original.height;
                var cap:Number=info?iconCap(st,part,info,w,h):3;
                d=bounded(Math.min(d,cap),w,h);
                var pw:int=Math.ceil(w*d),ph:int=Math.ceil(h*d),key:String=reusableKey(part,color,w,h,pw,ph,scene);
                replacement=cloneMaster(key);
                // The native BitmapData exists but has not been drawn yet.
                // Render original unmodified composition exactly once, at useful
                // display density with explicit BEST AA. Keep native dimensions.
                if(!replacement){
                    previous=Object(part)["cacheAsBitmapMatrix"];changed=true;
                    Object(part)["cacheAsBitmapMatrix"]=null;part.cacheAsBitmap=false;
                    if(d>1)replacement=new BitmapData(pw,ph,true,0);else replacement=original;
                    // Cancel exact allocated pixel ratio, including rounding.
                    var dx:Number=replacement.width/w,dy:Number=replacement.height/h;
                    replacement.drawWithQuality(part,new Matrix(dx,0,0,dy),null,null,null,true,StageQuality.BEST);
                    storeMaster(key,replacement);
                }
                result=new Bitmap(replacement,"auto",true);result.width=w;result.height=h;
                baked[part]=Math.max(replacement.width/w,replacement.height/h);
            }catch(e:Error){
                failures++;
                if(replacement&&replacement!==original)replacement.dispose();
                result=null;
            }finally{
                if(changed){try{Object(part)["cacheAsBitmapMatrix"]=previous;part.cacheAsBitmap=wasCached;}catch(restoreError:Error){failures++;}}
            }
        }
        if(!result){if(replacement===original)original.fillRect(original.rect,0);original.draw(part);result=new Bitmap(original,"auto",true);}
        else if(replacement!==original){try{original.dispose();}catch(disposeError:Error){failures++;}}
        if(ACTIVE&&assetHigh(originalQuality))queue(part); // native sets cache identity just after this return
        return result;
    }
    public static function prepareIcon(part:Object,w:Number,h:Number):void {
        if(ACTIVE&&w>0&&h>0&&part is DisplayObject){icons[part]={w:w,h:h};if(highNow(part as DisplayObject))queue(part as DisplayObject);}
    }
    private static function queue(part:DisplayObject):void {
        if(pending[part])return;pending[part]=true;
        if(part.stage)schedulePart(part);
        else part.addEventListener(Event.ADDED_TO_STAGE,added,false,0,true);
    }
    private static function added(e:Event):void {
        var part:DisplayObject=e.currentTarget as DisplayObject;if(!part)return;
        part.removeEventListener(Event.ADDED_TO_STAGE,added);
        schedulePart(part);
    }
    private static function schedulePart(part:DisplayObject):void {
        ready.push(part);if(scheduled)return;scheduled=true;setTimeout(flush,0);
    }
    private static function flush():void {
        var list:Array=ready;ready=[];scheduled=false;for each(var part:DisplayObject in list){delete pending[part];
            if(part.stage)adjust(part);else if(highNow())queue(part);
        }
    }
    private static function adjust(part:DisplayObject):void {
        if(!part.stage||!part.cacheAsBitmap||!assetHigh(String(part.stage.quality)))return;
        try {
            var m:Matrix=Object(part)["cacheAsBitmapMatrix"] as Matrix;
            if(m&&(m.b!=0||m.c!=0||m.tx!=0||m.ty!=0||m.a!=m.d||m.a<=0))return;
            var b:Rectangle=part.getBounds(part);
            var actualScale:Number=scale(part);var factor:Number=physical(part.stage)*actualScale;var d:Number=bounded(factor,b.width,b.height);
            var meta:Object=sceneParts[part];if(meta){var key:String=sceneKey(meta.scene,meta.ratio,part.stage),last:Number=Number(observed[key]);if(!isFinite(last)||last<actualScale)observed[key]=actualScale;
                if(meta.scene=="battle"&&!CACHE_BATTLE_PARENT)return;
            }
            if(baked[part]&&!CACHE_COLORED_PARENT)return;
            if(icons[part]&&baked[part])d=Math.min(d,Number(baked[part]));
            // No recursive cache overhaul. Respect higher native resolutions,
            // and avoid a second write when the matrix already matches.
            if(m&&m.a>d&&(!matrices[part]||matrices[part].density!=m.a))d=m.a;
            if(m&&Math.abs(m.a-d)<0.001)return;
            if(!m&&d<=1)return;
            if(!matrices[part])matrices[part]={matrix:m?m.clone():null};
            matrices[part].density=d;Object(part)["cacheAsBitmapMatrix"]=new Matrix(d,0,0,d);part.cacheAsBitmap=true;
        }catch(e:Error){failures++;}
    }
    private static function restoreMatrices():void {
        for(var part:Object in matrices){try{var m:Matrix=part["cacheAsBitmapMatrix"] as Matrix;
            if(part.cacheAsBitmap&&m&&m.b==0&&m.c==0&&m.tx==0&&m.ty==0&&m.a==m.d&&m.a==matrices[part].density)part["cacheAsBitmapMatrix"]=matrices[part].matrix;
            }catch(e:Error){}delete matrices[part];}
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
        if(st is Stage)stageRef=st as Stage;
        load();
        // Preserve the original startup quality until the player chooses.
        if (selected>=0) {
            var canLower:Boolean=battleRendererAllowed();
            var q:String=canLower?BATTLE_RENDERER:[StageQuality.LOW,StageQuality.MEDIUM,StageQuality.HIGH][selected];
            rendererOverride=canLower;
            if(String(st.quality).toLowerCase()!=q.toLowerCase()){st.quality=q;}
        }
    }

    public static function save(st:Object):void {
        if (!st) return;
        load();
        if(rendererOverride){restoreRenderer();return;} // internal renderer is never a user preference
        var value:String=String(st.quality).toLowerCase();
        selected=value=="low"?0:value=="medium"?1:2;
        if(selected<2){restoreMatrices();clearMasters();}
        try {
            if (disk) { disk.data.quality=selected; disk.flush(); }
        } catch (e:Error) { trace("Offline quality save",e.message); }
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
}
}
