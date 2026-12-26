    private static const ADMIN_BUILD:String="v__BUILD__";
    private var watchedEvents:Object;
    private var toast:TextField;
    private var diagnosticInfo:String="";
    // Preserve the original offline repair even with no visible ADMIN UI.
    private function check(st:Object):void {
        var info:String="";
        try {
            var dm:Object=manager("BMDataManager");
            var pd:Object=dm && dm.playersData ? dm.playersData[dm.player1PlayerID] : null;
            if (!pd || !pd.mechStructures) {
                info="Ожидание профиля";
            } else {
                var max:int=dm.inventoryMaxMechs;
                var have:int=0, made:int=0;
                for (var i:int=1;i<=max;i++) {
                    if (!pd.mechStructures[i]) {
                        var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
                        var s:Object=new C("playerItemID");
                        s.initialize(dm.player1PlayerID,i);
                        pd.mechStructures[i]=s;
                        made++;
                    }
                    have++;
                }
                if (made>0) pd.updateMechsWeight();
                info="Мехи "+have+"/"+max;
                if (pd.mechStructures[1]) info+=" вес "+pd.mechStructures[1].mechWeight;
                info+=MechGraphics.diagnostic(st);
            }
        } catch (e:Error) {
            info="Нет данных: "+e.message;
        }
        // Read only from the admin's explicitly opened diagnostics tab.
        diagnosticInfo=info;
    }
    private function watch(sm:Object,st:Object):void {
        check(st);
        // Do not rely on a permanently attached display object for loader info.
        var info:Object;
        try{if(sm.clientPointer)info=sm.clientPointer.loaderInfo;}catch(ignore:Error){}
        try{if(!info)info=sm.loaderInfo;}catch(ignoreScreen:Error){}
        if(!info||!info.uncaughtErrorEvents)return;
        var events:Object=info.uncaughtErrorEvents;
        if(events===watchedEvents)return;
        if(watchedEvents)watchedEvents.removeEventListener("uncaughtError",onCrash);
        watchedEvents=events;
        watchedEvents.addEventListener("uncaughtError",onCrash);
    }
    // Surface genuine unhandled errors on the active game stage, even when
    // settings and ADMIN have not been opened. No routine overlay or marker.
    private function onCrash(e:Event):void {
        var err:Object=Object(e).error;
        var s:String=String(err);
        var stack:String="";
        // Error(err) invokes the built-in Error function in AVM2 and can
        // replace the original TypeError with a new Error at onCrash().
        // Use the original reference so its actual error ID and stack survive.
        var original:Error=err as Error;
        if(original){s="ID "+original.errorID+" · "+original.name+": "+original.message;stack=original.getStackTrace();}
        var pick:String=LocalArenaMatch.pickerCrashContext();
        if(pick)s+="\n"+pick;
        if(stack)s+="\n"+stack;
        errors.push(s.substr(0,1200));
        if(errors.length>20)errors.shift();
        if (toast && toast.parent) return;
        var st:Object=manager("BMScreensManager").stagePointer;
        if(!st)return;
        var k:Number=Math.min(st.stageWidth/800,st.stageHeight/480);
        toast=label("",0,0,800,13);
        toast.height=230;
        toast.wordWrap=true;
        toast.mouseEnabled=true;
        toast.background=true;
        toast.backgroundColor=0x7A1F1F;
        toast.text="ОШИБКА ИГРЫ: сделай скрин, потом нажми сюда\n"+s.substr(0,1200);
        toast.addEventListener(MouseEvent.CLICK,function(c:MouseEvent):void {c.stopPropagation();if(toast.parent)toast.parent.removeChild(toast);});
        toast.scaleX=toast.scaleY=k;
        toast.x=(st.stageWidth-800*k)/2;
        toast.y=st.stageHeight-230*k;
        st.addChild(toast);
    }
