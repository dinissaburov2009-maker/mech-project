    private var watching:Boolean;
    private var toast:TextField;
    private var diag:TextField;
    // Игра считает вес по всем inventoryMaxMechs (6), а офлайн создаёт только 3 меха:
    // updateMechsWeight падает на четвёртом. Создаём недостающих пустых.
    private function check():void {
        try {
            var dm:Object=manager("BMDataManager");
            var pd:Object=dm.playersData[dm.player1PlayerID];
            var max:int=dm.inventoryMaxMechs;
            var made:int=0;
            for (var i:int=1;i<=max;i++) {
                if (!pd.mechStructures[i]) {
                    var C:Class=getDefinitionByName("net.battleMechsMulti.mobiles.BMMechStructure") as Class;
                    var s:Object=new C("playerItemID");
                    s.initialize(dm.player1PlayerID,i);
                    pd.mechStructures[i]=s;
                    made++;
                }
            }
            if (made>0) pd.updateMechsWeight();
        } catch (e:Error) {
            trace("mechs check",e.message);
        }
    }
    private function watch():void {
        check();
        if (watching) return;
        var info:Object=button.loaderInfo;
        if (!info || !info.uncaughtErrorEvents) return;
        info.uncaughtErrorEvents.addEventListener("uncaughtError",onCrash);
        watching=true;
    }
    // Показывает скрытую ошибку игры поверх экрана, чтобы её можно было заскринить.
    private function onCrash(e:Event):void {
        var err:Object=Object(e).error;
        var s:String=String(err);
        if (err is Error) s=Error(err).message+"\n"+Error(err).getStackTrace();
        errors.push(s.substr(0,70));
        if (toast && toast.parent) return; // первая ошибка важнее следующих
        toast=label("",0,0,800,13);
        toast.height=230;
        toast.wordWrap=true;
        toast.mouseEnabled=true;
        toast.background=true;
        toast.backgroundColor=0x7A1F1F;
        toast.text="ОШИБКА ИГРЫ: сделай скрин, потом нажми сюда\n"+s.substr(0,900);
        toast.addEventListener(MouseEvent.CLICK,function(c:MouseEvent):void { toast.parent.removeChild(toast); });
        toast.scaleX=toast.scaleY=button.scaleX;
        toast.y=button.stage.stageHeight-230*button.scaleY;
        button.stage.addChild(toast);
    }
