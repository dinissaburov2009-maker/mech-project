    private var watching:Boolean;
    private var toast:TextField;
    private var diag:TextField;
    // Игра считает вес по всем inventoryMaxMechs (6), а офлайн создаёт только 3 меха:
    // updateMechsWeight падает на четвёртом. Создаём недостающих пустых.
    private function check():void {
        var version:String="v__BUILD__";
        var info:String=version+" ";
        try {
            var dm:Object=manager("BMDataManager");
            var pd:Object=dm && dm.playersData ? dm.playersData[dm.player1PlayerID] : null;
            if (!pd || !pd.mechStructures) {
                info+="ожидание профиля";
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
            info+="мехи "+have+"/"+max;
            if (pd.mechStructures[1]) info+=" вес "+pd.mechStructures[1].mechWeight;
            info+=MechGraphics.diagnostic(button.stage);
            }
        } catch (e:Error) {
            info+=" нет данных: "+e.message;
        }
        if (!diag) {
            diag=label("",0,0,420,12,0xFFE066);
            diag.height=90;
            diag.wordWrap=true;
            diag.background=true;
            diag.backgroundColor=0x000000;
        }
        // The build marker stays visible and noninteractive. Keep the full
        // repair/renderer information available in ADMIN or during error toast.
        var finish:String=LocalCampaignFinish.diagnostic();
        var expanded:Boolean=finish.length>0||(panel&&panel.visible)||(toast&&toast.parent);
        if(finish.length>0)info=version+finish;
        if(!expanded)info=version;
        if(diag.wordWrap!=expanded)diag.wordWrap=expanded;
        if(expanded&&diag.width!=(finish.length>0?710:420))diag.width=finish.length>0?710:420;
        if(diag.text!=info){diag.text=info;diag.height=diag.textHeight+6;}
        if(!expanded){
            var compactWidth:Number=Math.max(30,Math.ceil(diag.textWidth+6));
            if(diag.width!=compactWidth)diag.width=compactWidth;
        }
        var k:Number=button.scaleX, x:Number=finish.length>0?10*k:button.x-100*k,y:Number=finish.length>0?120*k:36*button.scaleY;
        if(diag.scaleX!=k)diag.scaleX=k;
        if(diag.scaleY!=k)diag.scaleY=k;
        if(diag.x!=x)diag.x=x;
        if(diag.y!=y)diag.y=y;
        // keepOnTop restores button/diagnostic/error/panel order as one suffix.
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
