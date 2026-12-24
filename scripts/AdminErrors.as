    private var watching:Boolean;
    private var toast:TextField;
    private function watch():void {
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
