    private static const TYPES:Array=["","torso","leg","sideWeapon","topWeapon","drone","module","teleport","charge","hook"];
    private static const TYPE_RU:Array=["Все типы","Корпуса","Ноги","Боковые","Верхние","Дроны","Модули","Телепорт","Таран","Крюк"];
    private static const RARE_RU:Array=["Обычные","Редкие","Эпические","Легендарные","Мифические","Прочие"];
    private static const COLORS:Array=[0x9AA4AE,0x3D8BFF,0xB45CFF,0xFFB020,0xFF4D5E,0x2EC4B6];
    private var timer:Timer=new Timer(1000);
    private var button:Sprite;
    private var panel:Sprite=new Sprite();
    private var body:Sprite=new Sprite();
    private var footer:TextField;
    private var search:TextField;
    private var tab:int=0, rare:int=-1, kind:int=0, page:int=0, qty:int=1;
    private var query:String="";
    private var errors:Array=[];

    public function MechAdmin() {
        button=btn("★ ADMIN",90,34,0xE0662B,function():void { panel.visible=true; keepOnTop(null); draw(); });
        panel.visible=false;
        panel.graphics.beginFill(0x0D1117,0.98);
        panel.graphics.drawRect(0,0,800,480);
        panel.graphics.endFill();
        panel.addChild(body);
        footer=label("Готово",12,452,776,14,0x8BE9A8);
        panel.addChild(footer);
        timer.addEventListener(TimerEvent.TIMER,keepOnTop);
        timer.start();
    }
    private function manager(name:String):Object {
        return Object(getDefinitionByName(PKG+name)).getInstance();
    }
    private function keepOnTop(e:Event):void {
        try {
            var st:Object=manager("BMScreensManager").stagePointer;
            if (!st) return;
            var k:Number=Math.min(st.stageWidth/800,st.stageHeight/480);
            button.scaleX=button.scaleY=panel.scaleX=panel.scaleY=k;
            button.x=st.stageWidth*0.42;
            st.addChild(button);
            if (panel.visible) st.addChild(panel);
        } catch (err:Error) {}
    }
    private function label(s:String,x:int,y:int,w:int,size:int=15,color:uint=0xFFFFFF):TextField {
        var t:TextField=new TextField();
        t.defaultTextFormat=new TextFormat("_sans",size,color,true);
        t.x=x; t.y=y; t.width=w; t.height=size+9;
        t.selectable=false; t.mouseEnabled=false; t.text=s;
        return t;
    }
    private function btn(s:String,w:int,h:int,color:uint,action:Function):Sprite {
        var b:Sprite=new Sprite();
        b.graphics.beginFill(color);
        b.graphics.drawRoundRect(0,0,w,h,12,12);
        b.graphics.endFill();
        var t:TextField=label(s,3,(h-23)/2,w-6,14);
        var f:TextFormat=new TextFormat(); f.align="center"; t.setTextFormat(f);
        b.addChild(t);
        b.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void {
            e.stopPropagation();
            try { action(); }
            catch (err:Error) { errors.push(s+": "+err.message); say("Ошибка: "+err.message,0xFF6B6B); }
        });
        return b;
    }
    private function put(c:Sprite,x:int,y:int):void { c.x=x; c.y=y; body.addChild(c); }
    private function say(s:String,color:uint=0x8BE9A8):void { footer.text=s; footer.textColor=color; }

    private function draw():void {
        while (body.numChildren) body.removeChildAt(0);
        var names:Array=["Предметы","Ресурсы","Монеты арены","Статус"];
        for (var i:int=0;i<4;i++) put(tabButton(i,names[i]),10+i*163,8);
        put(btn("Закрыть ✕",110,36,0x7A2E2E,function():void { panel.visible=false; if (panel.parent) panel.parent.removeChild(panel); }),680,8);
        if (tab==0) items(); else if (tab==1) resources(); else if (tab==2) arenaCoins(); else statuses();
    }
    private function tabButton(i:int,s:String):Sprite {
        return btn(s,155,36,tab==i?0x2F6FED:0x222B36,function():void { tab=i; draw(); });
    }
    private function rarity(d:Object):int {
        var r:int=d.specialStatusForDisplay;
        return (r>=0 && r<5) ? r : 5;
    }
    private function filtered():Array {
        var out:Array=[];
        for each (var d:Object in manager("BMDataManager").itemsDB) {
            if (!d || d.itemID<=0 || TYPES.indexOf(String(d.type))<1) continue;
            if (kind>0 && d.type!=TYPES[kind]) continue;
            if (rare>=0 && rarity(d)!=rare) continue;
            if (query && String(d.fullName).toLowerCase().indexOf(query)<0) continue;
            out.push(d);
        }
        out.sortOn("itemID",Array.NUMERIC);
        return out;
    }
    private function items():void {
        put(rareButton(-1,"Все",0x55606E),10,52);
        for (var i:int=0;i<6;i++) put(rareButton(i,RARE_RU[i],COLORS[i]),90+i*117,52);
        put(btn(TYPE_RU[kind]+" ▸",130,32,0x222B36,function():void { kind=(kind+1)%TYPES.length; page=0; draw(); }),10,90);
        search=label(query,150,93,230,16,0x000000);
        search.type=TextFieldType.INPUT; search.selectable=true; search.mouseEnabled=true;
        search.background=true; search.backgroundColor=0xFFFFFF; search.height=26;
        body.addChild(search);
        put(btn("Найти по названию",150,32,0x2F6FED,function():void { query=search.text.toLowerCase(); page=0; draw(); }),390,90);
        put(btn("Брать: ×"+qty,110,32,0x1F8A5B,function():void { qty=qty==1?5:1; draw(); }),550,90);
        var list:Array=filtered();
        var pages:int=Math.max(1,Math.ceil(list.length/12));
        page=(page+pages)%pages;
        put(btn("◀",55,32,0x222B36,function():void { page--; draw(); }),672,90);
        put(btn("▶",55,32,0x222B36,function():void { page++; draw(); }),733,90);
        for (var n:int=0;n<12 && page*12+n<list.length;n++)
            put(card(list[page*12+n]),10+(n%6)*131,130+int(n/6)*160);
        say("Найдено "+list.length+" • страница "+(page+1)+"/"+pages+" • нажми на карточку, чтобы получить");
    }
    private function rareButton(value:int,s:String,color:uint):Sprite {
        var b:Sprite=btn(s,value<0?74:111,32,color,function():void { rare=value; page=0; draw(); });
        if (rare!=value) b.alpha=0.45;
        return b;
    }
    private function card(d:Object):Sprite {
        var c:Sprite=btn("",125,154,0x171E27,function():void { give(d); });
        c.graphics.lineStyle(3,COLORS[rarity(d)]);
        c.graphics.drawRoundRect(0,0,125,154,12,12);
        var pic:Sprite=new Sprite();
        pic.mouseEnabled=false; pic.mouseChildren=false;
        c.addChild(pic);
        var name:TextField=label(String(d.fullName),4,112,117,11);
        name.height=38; name.wordWrap=true;
        c.addChild(name);
        try {
            var dm:Object=manager("BMDataManager"), ext:Object=manager("BMExternalAssetsManager");
            var mc:Object=ext.getAsset(dm.itemTypeSourceDB[d.type],d.grp,0,0,false,true);
            if (mc.loading) ext.modifyExternalAssetDuplicationContainer(mc,true,0,fit,[pic]);
            else fit(mc,[pic]);
        } catch (e:Error) { pic.addChild(label("нет картинки",12,45,110,13,0xFF6B6B)); }
        return c;
    }
    private function fit(mc:Object,args:Array):void {
        var holder:Sprite=args[0];
        holder.addChild(mc as DisplayObject);
        var r:Object=mc.getBounds(holder);
        if (r.width<=0 || r.height<=0) return;
        var k:Number=Math.min(1,Math.min(112/r.width,100/r.height));
        mc.scaleX*=k; mc.scaleY*=k;
        r=mc.getBounds(holder);
        mc.x+=62-(r.x+r.width/2); mc.y+=58-(r.y+r.height/2);
    }
    private function give(d:Object):void {
        var dm:Object=manager("BMDataManager");
        for (var i:int=0;i<qty;i++) dm.addPlayerItemDataToInventory(dm.player1PlayerID,d.itemID,0,0,0,0);
        saveLocal(dm,"admin");
        say("Выдано: "+d.fullName+" ×"+qty+". Открой мастерскую; если нет, перезапусти игру.");
    }

    private function resources():void {
        var p:Object=manager("BMDataManager").myProfile;
        put(label("Уровень "+p.level+"   •   Золото "+p.gold+"   •   Токены "+p.tokens,0,0,760,18,0xFFD166),20,58);
        var rows:Array=[["gold",100000,1000000,100000000],["tokens",100,1000,100000],["level",1,10,100]];
        var titles:Array=["Золото","Токены","Уровень"];
        for (var i:int=0;i<3;i++) {
            put(label(titles[i],0,0,100,17),20,108+i*62);
            for (var j:int=1;j<4;j++) put(addButton(rows[i][0],rows[i][j]),130+(j-1)*170,100+i*62);
        }
        put(btn("Пропустить обучение",250,44,0x6B4FD8,function():void {
            profile().tutorialLevel=Object(getDefinitionByName(PKG+"BMTutorialManager")).TUTORIAL_LEVEL_COMPLETED;
            saveLocal(manager("BMDataManager"),"admin");
            say("Обучение пропущено. Перезапусти игру.");
        }),20,300);
        put(btn("Мехи друзей",215,44,0x23588C,function():void {
            var sm:Object=manager("BMScreensManager"), C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(!sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER)||LocalArenaMatch.active)throw Error("Сначала открой арену.");
            panel.visible=false;if(panel.parent)panel.parent.removeChild(panel);
            LocalArenaGhostPanel.open(sm.screenMultiPlayerLadder);
        }),290,300);
        put(btn("Формат топ-рангов 1/2/3",260,44,0x23588C,function():void {
            var dm:Object=manager("BMDataManager"),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(!sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER)||LocalArenaMatch.active)throw Error("Сначала открой арену.");
            var current:int=LocalArena.localTopFormat(dm),next:int=current==3?2:current==2?1:3;
            if(!LocalArena.setLocalTopFormat(dm,next))throw Error("Формат недоступен.");
            LocalArena.enter(sm.screenMultiPlayerLadder);
            say("Локальный формат топ-рангов: "+next+" VS "+next);
        }),515,300);
        var presets:Array=[25,15,5,1];
        for(var iRank:int=0;iRank<presets.length;iRank++)
            put(rankButton(int(presets[iRank])),20+iRank*111,362);
        put(btn("Ранг лучше",146,40,0x23588C,function():void{changeLocalRank(-1);}),472,362);
        put(btn("Ранг ниже",146,40,0x23588C,function():void{changeLocalRank(1);}),627,362);
    }
    private function arenaCoins():void {
        var dm:Object=manager("BMDataManager"),balance:Number=LocalArenaEconomy.adminBalance(dm);
        put(label("МОНЕТЫ МАГАЗИНА АРЕНЫ",0,0,760,18,0xFFD166),20,60);
        put(label("Баланс: "+(isFinite(balance)?String(balance):"недоступно"),0,0,760,24,0xFFFFFF),20,104);
        put(label("Добавить",0,0,120,16,0x8BE9A8),20,169);
        put(label("Убрать",0,0,120,16,0xFF6B6B),20,251);
        var amounts:Array=[10,100,1000,10000];
        for(var i:int=0;i<amounts.length;i++){
            put(arenaCoinButton(int(amounts[i])),140+i*158,150);
            put(arenaCoinButton(-int(amounts[i])),140+i*158,232);
        }
        put(label("Только локальный баланс. Ранг, победы и перки не меняются.",0,0,760,14),20,334);
        put(label("Если магазин открыт, закрой его и открой снова.",0,0,760,14),20,365);
    }
    private function arenaCoinButton(delta:int):Sprite {
        return btn((delta>0?"+":"")+delta,150,44,delta>0?0x1F8A5B:0x7A2E2E,function():void{
            var total:uint=LocalArenaEconomy.adjustAdminCoins(manager("BMDataManager"),delta);
            draw();
            say("Сохранено: "+total+" монет арены.");
        });
    }
    private function rankButton(rank:int):Sprite {
        return btn("Ранг "+rank,104,40,0x23588C,function():void{setLocalRank(rank);});
    }
    private function changeLocalRank(delta:int):void {
        var dm:Object=manager("BMDataManager");
        if(LocalArenaMatch.active)throw Error("Сначала закончи бой.");
        setLocalRank(Math.max(1,Math.min(25,LocalArena.localRank(dm)+delta)));
    }
    private function setLocalRank(rank:int):void {
        var dm:Object=manager("BMDataManager"),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        if(!LocalArena.setLocalRank(dm,rank))throw Error("Ранг недоступен. Закончи бой или открой арену.");
        if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER))LocalArena.enter(sm.screenMultiPlayerLadder);
        say("Локальный ранг: "+rank+". Без наград и изменения инвентаря.");
    }
    private function profile():Object { return manager("BMDataManager").myProfile; }
    private function addButton(key:String,v:Number):Sprite {
        return btn("+"+v,150,44,0x1F8A5B,function():void {
            var p:Object=profile();
            if (key=="level") {
                var level:int=Math.min(LEVELS.length,p.level+v);
                p.XP=LEVELS[level-1]; p.level=level;
            } else p[key]=Math.min(2000000000,Number(p[key])+v);
            saveLocal(manager("BMDataManager"),"admin");
            draw();
            say("Сохранено. Если игра показывает старое число, перезапусти её.");
        });
    }

    private function statuses():void {
        var rows:Array=[
            [1,"Raid: практика; локальный клан: сохранённые мехи"],
            [2,"База: шахта, очередь фабрики, отмена и сохранение"],
            [2,"Мастерская: экипировка и сохранение меха проверены"],
            [2,"Квесты и магазин: награды, ящики и сохранение"],
            [2,"Кампания: четыре миссии, выбор сложности проверен"],
            [2,"Арена: боты, перки, лига и сохранённые мехи друзей"],
            [2,"HIGH: контуры исходного меха проверены на 1280×800"],
            [2,"Ежедневный вход: исходный календарь на 21 день"]];
        try {
            var dm:Object=manager("BMDataManager");
            rows.push([dm.getGeneralSetting("enableBaseBuilding",0)?2:0,"Сейчас: настройка базы"]);
            rows.push([manager("BMRemoteManager").socketM?2:0,"Сейчас: локальный обработчик запросов"]);
        } catch (e:Error) { rows.push([0,"Сейчас: проверка не прошла, "+e.message]); }
        if (LocalBase.status) rows.push([1,"Последнее сообщение: "+LocalBase.status]);
        for each (var er:String in errors.slice(-3)) rows.push([0,er]);
        var marks:Array=["✖ НЕ РАБОТАЕТ / СБОЙ","● ПРОВЕРИТЬ","✔ ЕСТЬ"];
        var tint:Array=[0xFF6B6B,0xFFD166,0x8BE9A8];
        for (var i:int=0;i<rows.length && i<13;i++) {
            put(label(marks[rows[i][0]],0,0,200,13,tint[rows[i][0]]),20,56+i*29);
            put(label(rows[i][1],0,0,555,14),230,55+i*29);
        }
        say("v61: проверки в Android-эмуляторе; не все миссии и устройства проверены.");
    }
}
}
