    private static const TYPES:Array=["","torso","leg","sideWeapon","topWeapon","drone","module","teleport","charge","harpoon","kit","relics","ascension","transform"];
    private static const TYPE_RU:Array=["Все типы","Корпуса","Ноги","Боковые","Верхние","Дроны","Модули","Телепорт","Таран","Крюк","Power Units","Relics","Ascension","Transform"];
    private static const RARE_RU:Array=["Common","Rare","Epic","Legendary","Mythical","Divine"];
    private static const RARE_SHORT:Array=["C","R","E","L","M","D"];
    private static const COLORS:Array=[0xADB7BE,0x378EFF,0xC95BFF,0xFFB32E,0xFF653F,0xECECEC];
    private static const ELEMENT_RU:Array=["Все стихии","Без стихии","Phys","Heat","Energy"];
    private static const ELEMENT_NAMES:Array=["Без стихии","Physical","Heat","Energy"];
    private var timer:Timer=new Timer(1000);
    private var button:Sprite;
    private var settingsVersion:TextField;
    private var pendingGhostUntil:Number=0;
    private var panel:Sprite=new Sprite();
    private var body:Sprite=new Sprite();
    private var footer:TextField;
    private var search:TextField;
    private var levelInput:TextField;
    private var profileLevelInput:TextField;
    private var tab:int=0, rare:int=-1, kind:int=0, elementFilter:int=0, firstTier:int=-1, lastTier:int=-1, page:int=0, qty:int=1;
    private var query:String="", levelMode:int=0; // 0=highest level of each tier; >0=exact native displayLevel
    private var errors:Array=[];
    private var selected:Object;
    private var dbCache:Object, lookup:Array=[], chains:Object={}, maxLevels:Object={};

    public function MechAdmin() {
        panel.visible=false;
        panel.graphics.beginFill(0x07121C,1);
        panel.graphics.drawRoundRect(0,0,800,480,12,12);
        panel.graphics.endFill();
        panel.graphics.lineStyle(2,0x218AD7,0.9);
        panel.graphics.drawRoundRect(2,2,796,476,10,10);
        panel.graphics.lineStyle();
        panel.graphics.beginFill(0x102838);
        panel.graphics.drawRect(5,445,790,30);
        panel.graphics.endFill();
        panel.addChild(body);
        footer=label("Готово",12,451,776,13,0x8BE9A8);
        panel.addChild(footer);
        timer.addEventListener(TimerEvent.TIMER,keepOnTop);
        timer.start();
    }
    private function manager(name:String):Object {
        return Object(getDefinitionByName(PKG+name)).getInstance();
    }
    // Keep ADMIN entirely inside profile options. Native settings can be
    // removed by navigation at any time: child controls disappear with it.
    private function getSettingsScreen(sm:Object,C:Object):DisplayObjectContainer {
        if(!sm.isScreenOpened(C.SCR_PROFILE_OPTIONS)||!sm.screenProfileOptions||sm.screenProfileOptions.stage==null||!sm.screenProfileOptions.visible)return null;
        if(sm.isScreenOpened(C.SCR_LANGUAGE_SELECTION)||sm.getTargetScreens().indexOf(C.SCR_PROFILE_OPTIONS)<0)return null;
        return sm.screenProfileOptions as DisplayObjectContainer;
    }
    private function makeSettingsButton():void {
        if(button)return;
        // Actual native blue BMButton art and typography, same as settings toggles.
        try {
            var B:Class=getDefinitionByName("net.battleMechsMulti.mobiles.buttons.BMButton") as Class;
            var nativeButton:Object=new B();
            nativeButton.setLanguageID(manager("BMDataManager").languageID);
            nativeButton.initialize("ADMIN","blue",null,[],null,true);
            button=nativeButton as Sprite;
            button.width=118;button.height=36;button.mouseChildren=false;button.mouseEnabled=true;button.buttonMode=true;
        }catch(e:Error){
            // Same unobtrusive geometry if a native asset is not available yet.
            button=btn("ADMIN",118,36,0x183648,openFromSettings);
        }
        if(!button.hasEventListener(MouseEvent.CLICK))button.addEventListener(MouseEvent.CLICK,settingsAdminClicked);
        button.addEventListener(MouseEvent.MOUSE_DOWN,stopNativeSettingsTap);
        button.addEventListener(MouseEvent.MOUSE_UP,stopNativeSettingsTap);
        // Original ProfileOptions sprite local bounds: title ends at x570;
        // Native header is y16..64. Keep button and version side by side
        // completely inside its right-hand unused space.
        button.x=650;button.y=18;button.name="offlineSettingsAdmin";
        settingsVersion=label("Version "+ADMIN_BUILD,574,26,72,10,0xBCD7E9);
        var f:TextFormat=new TextFormat();f.align="center";settingsVersion.setTextFormat(f);
        settingsVersion.name="offlineSettingsVersion";
    }
    private function stopNativeSettingsTap(e:MouseEvent):void {e.stopPropagation();}
    private function settingsAdminClicked(e:MouseEvent):void {e.stopPropagation();openFromSettings();}
    private function openFromSettings():void {
        var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        var screen:DisplayObjectContainer=getSettingsScreen(sm,C);
        if(!screen||!button||button.parent!==screen)return;
        try{localOutsideBattle();panel.visible=true;keepOnTop(null);draw();}
        catch(err:Error){errors.push("ADMIN: "+err.message);closePanel();}
    }
    private function closePanel():void {panel.visible=false;if(panel.parent)panel.parent.removeChild(panel);}
    private function syncSettings(sm:Object,C:Object):void {
        var screen:DisplayObjectContainer=getSettingsScreen(sm,C);
        if(screen){
            makeSettingsButton();
            if(button.parent!==screen)screen.addChild(button);
            if(settingsVersion.parent!==screen)screen.addChild(settingsVersion);
        }else{
            if(button&&button.parent)button.parent.removeChild(button);
            if(settingsVersion&&settingsVersion.parent)settingsVersion.parent.removeChild(settingsVersion);
            closePanel();
        }
    }
    private function keepOnTop(e:Event):void {
        try {
            var sm:Object=manager("BMScreensManager"),st:Object=sm.stagePointer,C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(!st)return;
            var k:Number=Math.min(st.stageWidth/800,st.stageHeight/480);
            if(panel.scaleX!=k)panel.scaleX=k;
            if(panel.scaleY!=k)panel.scaleY=k;
            if(panel.x!=(st.stageWidth-800*k)/2)panel.x=(st.stageWidth-800*k)/2;
            if(panel.y!=(st.stageHeight-480*k)/2)panel.y=(st.stageHeight-480*k)/2;
            watch(sm,st);
            syncSettings(sm,C);
            pendingGhost(sm,C);
            // No persistent overlay. Only the deliberately opened panel and
            // genuine critical error toast may be children of the stage.
            if(panel.visible&&(panel.parent!==st||st.getChildIndex(panel)!=st.numChildren-1)&&!(toast&&toast.parent))st.addChild(panel);
            if(panel.visible&&panel.parent!==st)st.addChild(panel);
            if(toast&&toast.parent&&st.getChildAt(st.numChildren-1)!==toast)st.addChild(toast);
        } catch (err:Error) {}
    }
    private function openGhostViaArena():void {
        localOutsideBattle();var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        closePanel();
        if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER))LocalArenaGhostPanel.open(sm.screenMultiPlayerLadder);
        else{
            // Settings replaces the previous native screen. Follow the user's
            // explicit Ghost action to Arena, then open its existing panel.
            pendingGhostUntil=new Date().time+12000;
            sm.screenTransitionsManager.multiplayerLadderClicked();
        }
    }
    private function pendingGhost(sm:Object,C:Object):void {
        if(!pendingGhostUntil)return;
        if(new Date().time>pendingGhostUntil||LocalArenaMatch.active){pendingGhostUntil=0;return;}
        if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER)&&sm.screenMultiPlayerLadder.stage&&(!sm.screenBlack||!sm.screenBlack.isActive())){
            pendingGhostUntil=0;LocalArenaGhostPanel.open(sm.screenMultiPlayerLadder);
        }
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
        b.graphics.drawRoundRect(0,0,w,h,7,7);
        b.graphics.endFill();
        b.graphics.lineStyle(1,0xA9D6F1,0.26);
        b.graphics.drawRoundRect(1,1,w-2,h-2,7,7);
        b.graphics.lineStyle();
        var t:TextField=label(s,3,(h-23)/2,w-6,13);
        var f:TextFormat=new TextFormat(); f.align="center"; t.setTextFormat(f);
        b.addChild(t);b.buttonMode=true;b.mouseChildren=false;
        b.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void {
            e.stopPropagation();
            try { action(); }
            catch (err:Error) { errors.push(s+": "+err.message); say("Ошибка: "+err.message,0xFF6B6B); }
        });
        return b;
    }
    private function put(c:DisplayObject,x:int,y:int):void { c.x=x; c.y=y; body.addChild(c); }
    private function say(s:String,color:uint=0x8BE9A8):void { footer.text=s; footer.textColor=color; }
    private function inputField(s:String,x:int,y:int,w:int):TextField {
        var t:TextField=label(s,x,y,w,14,0xFFFFFF);
        t.type=TextFieldType.INPUT;t.selectable=true;t.mouseEnabled=true;t.background=true;t.backgroundColor=0x1B3546;t.border=true;t.borderColor=0x427B9A;t.height=27;
        body.addChild(t);return t;
    }
    private function draw():void {
        while (body.numChildren) body.removeChildAt(0);
        var names:Array=["Предметы","Ресурсы","Монеты арены","Диагностика"];
        for (var i:int=0;i<4;i++) put(tabButton(i,names[i]),10+i*163,8);
        put(btn("Закрыть ✕",110,36,0x7A2E2E,closePanel),680,8);
        if (tab==0) {if(selected) details();else items();} else if (tab==1) resources(); else if (tab==2) arenaCoins(); else statuses();
    }
    private function tabButton(i:int,s:String):Sprite {
        return btn(s,155,36,tab==i?0x176EBB:0x183648,function():void { tab=i;selected=null;draw(); });
    }
    private function rarity(d:Object):int {
        var r:int=d.specialStatusForDisplay;
        return (r>=0 && r<5) ? r : 5;
    }
    private function eligible(d:Object):Boolean {
        if(!d||d.itemID<=0||d.isDeprecated)return false;
        if(!OfflineCatalog.imported(d.itemID)&&!TripleEclipse.admin(d.itemID))return false;
        if(d.type=="kit")return d.subType=="power"||relicType(d);
        return TYPES.indexOf(String(d.type))>0;
    }
    private function relicType(d:Object):Boolean {return d.type=="kit"&&(d.subType=="ascension"||d.subType=="transform");}
    private function matchesType(d:Object):Boolean {
        if(kind==0)return true;
        if(kind==10)return d.type=="kit"&&d.subType=="power";
        if(kind==11)return relicType(d);
        if(kind==12)return d.type=="kit"&&d.subType=="ascension";
        if(kind==13)return d.type=="kit"&&d.subType=="transform";
        return d.type==TYPES[kind];
    }
    private function groupKey(d:Object):String {return String(d.chainID)+":"+rarity(d);}
    private function refreshCatalogue():void {
        var db:Object=manager("BMDataManager").itemsDB;
        if(dbCache===db&&lookup.length)return;
        dbCache=db;lookup=[];chains={};maxLevels={};
        for each(var d:Object in db){
            if(!eligible(d))continue;
            lookup.push(d);
            var chain:String=String(d.chainID),r:int=rarity(d),key:String=groupKey(d);
            if(!chains[chain])chains[chain]=[r,r];
            else {chains[chain][0]=Math.min(chains[chain][0],r);chains[chain][1]=Math.max(chains[chain][1],r);}
            if(!maxLevels[key]||d.displayLevel>maxLevels[key])maxLevels[key]=d.displayLevel;
        }
        lookup.sortOn(["fullName","specialStatus","displayLevel","itemID"],[Array.CASEINSENSITIVE,Array.NUMERIC,Array.NUMERIC,Array.NUMERIC]);
    }
    private function nativeElement(d:Object):int {
        var e:int=d.getItemElement();return e>=1&&e<=3?e:0;
    }
    private function chainText(d:Object):String {
        var ch:Array=chains[String(d.chainID)] as Array;
        return ch?RARE_SHORT[ch[0]]+"→"+RARE_SHORT[ch[1]]:"?";
    }
    private function filterCaption(value:int):String {return value<0?"Все":RARE_SHORT[value];}
    private function filtered():Array {
        refreshCatalogue();var out:Array=[];
        for each (var d:Object in lookup) {
            if(!matchesType(d))continue;
            if (rare>=0 && rarity(d)!=rare) continue;
            if (elementFilter>0 && nativeElement(d)!=elementFilter-1)continue;
            var ch:Array=chains[String(d.chainID)] as Array;
            if(firstTier>=0&&ch[0]!=firstTier)continue;
            if(lastTier>=0&&ch[1]!=lastTier)continue;
            if(levelMode==0 && d.displayLevel!=maxLevels[groupKey(d)] && !TripleEclipse.admin(d.itemID))continue;
            if(levelMode>0 && d.displayLevel!=levelMode)continue;
            if(query&&String(d.fullName).toLowerCase().indexOf(query)<0&&String(d.itemID)!=query&&String(d.chainID)!=query)continue;
            out.push(d);
        }
        return out;
    }
    private function resetFilters():void {rare=firstTier=lastTier=-1;kind=elementFilter=levelMode=page=0;query="";selected=null;draw();}
    private function applyInputs():void {
        var s:String=levelInput.text.replace(/^\s+|\s+$/g,"");
        if(!/^\d+$/.test(s)||Number(s)<0||Number(s)>50)throw Error("Уровень: 0 (MAX) или 1–50");
        query=search.text.toLowerCase().replace(/^\s+|\s+$/g,"");levelMode=int(s);page=0;draw();
    }
    private function items():void {
        put(rareButton(-1,"ALL",0x40586B),10,51);
        for (var i:int=0;i<6;i++) put(rareButton(i,RARE_RU[i],COLORS[i]),90+i*117,51);
        put(btn(TYPE_RU[kind]+" ▸",148,30,0x183648,function():void {kind=(kind+1)%TYPES.length;page=0;draw();}),10,85);
        put(btn(ELEMENT_RU[elementFilter]+" ▸",137,30,0x183648,function():void {elementFilter=(elementFilter+1)%ELEMENT_RU.length;page=0;draw();}),163,85);
        put(btn("Старт: "+filterCaption(firstTier)+" ▸",128,30,0x183648,function():void {firstTier=firstTier==5?-1:firstTier+1;page=0;draw();}),305,85);
        put(btn("Финал: "+filterCaption(lastTier)+" ▸",128,30,0x183648,function():void {lastTier=lastTier==5?-1:lastTier+1;page=0;draw();}),438,85);
        put(btn("⚡ Power",88,30,0x236A78,function():void {rare=firstTier=lastTier=-1;kind=10;elementFilter=levelMode=page=0;query="";draw();}),571,85);
        put(btn("Relics",70,30,0x765286,function():void {rare=firstTier=lastTier=-1;kind=11;elementFilter=levelMode=page=0;query="";draw();}),664,85);
        put(btn("Сброс",51,30,0x4A3F42,resetFilters),739,85);
        search=inputField(query,10,122,225);search.maxChars=70;
        put(label("Lvl",0,0,35,13,0xBCD7E9),241,122);
        levelInput=inputField(String(levelMode),274,122,42);levelInput.restrict="0-9";levelInput.maxChars=2;
        put(btn("Поиск / OK",104,30,0x176EBB,applyInputs),321,120);
        put(btn("MAX",55,30,levelMode==0?0x207B8C:0x183648,function():void {levelMode=page=0;query=search.text.toLowerCase();draw();}),430,120);
        put(btn("Lv1",48,30,levelMode==1?0x207B8C:0x183648,function():void {levelMode=1;page=0;query=search.text.toLowerCase();draw();}),490,120);
        put(btn("×"+qty,62,30,0x206C56,function():void {qty=qty==1?5:qty==5?10:1;draw();}),543,120);
        var list:Array=filtered(),pages:int=Math.max(1,Math.ceil(list.length/10));page=Math.max(0,Math.min(pages-1,page));
        put(btn("◀",43,30,0x183648,function():void {page=Math.max(0,page-1);draw();}),610,120);
        put(label(String(page+1)+"/"+pages,0,0,87,12,0xBCE7FF),658,123);
        put(btn("▶",43,30,0x183648,function():void {page=Math.min(pages-1,page+1);draw();}),747,120);
        for (var n:int=0;n<10 && page*10+n<list.length;n++)put(card(list[page*10+n]),10+(n%5)*157,157+int(n/5)*141);
        if(!list.length){put(label("Ничего не найдено. Проверь редкость и уровень.",0,0,760,19,0xBCD7E9),20,221);}
        say("Найдено "+list.length+" • "+(levelMode?"Точный Lv "+levelMode:"MAX каждого тира")+" • поиск по имени / ID • выбери карточку");
    }
    private function rareButton(value:int,s:String,color:uint):Sprite {
        var b:Sprite=btn(s,value<0?74:111,29,rare==value?0x315A74:0x132A3B,function():void {rare=value;page=0;draw();});
        b.graphics.lineStyle(3,color,rare==value?1:.5);b.graphics.moveTo(5,26);b.graphics.lineTo(value<0?69:106,26);
        return b;
    }
    private function simpleStat(d:Object):String {
        if(relicType(d))return d.subType=="ascension"?"Ascension · Lv 1":"Transform · Lv 1";
        if(d.type=="kit")return "+"+d.materialPowerContribution+" power";
        var stat:String=d.weight+" кг";
        if(d.damageBase>0)stat+="  "+d.damageBase+"–"+(d.damageBase+d.damageAddon);
        else if(d.HPBase>0)stat+="  "+d.HPBase+" HP";
        return stat;
    }
    private function card(d:Object):Sprite {
        var c:Sprite=btn("",151,135,0x112A3A,function():void {selected=d;draw();});
        c.graphics.lineStyle(2,COLORS[rarity(d)]);c.graphics.drawRoundRect(1,1,149,133,7,7);
        c.graphics.lineStyle();c.graphics.beginFill(COLORS[rarity(d)],.25);c.graphics.drawRect(4,4,143,19);c.graphics.endFill();
        c.addChild(label("Lv "+d.displayLevel+"   "+RARE_SHORT[rarity(d)]+"   "+chainText(d),6,4,140,11,0xFFFFFF));
        var pic:Sprite=new Sprite();pic.mouseEnabled=false;pic.mouseChildren=false;c.addChild(pic);
        artwork(d,pic,76,51,100,67);
        c.addChild(label(simpleStat(d),5,84,143,11,0xFFDA81));
        var name:TextField=label(String(d.fullName),5,100,143,11);name.height=33;name.wordWrap=true;c.addChild(name);
        return c;
    }
    private function artwork(d:Object,holder:Sprite,cx:Number,cy:Number,w:Number,h:Number):void {
        try {
            var dm:Object=manager("BMDataManager"), ext:Object=manager("BMExternalAssetsManager");
            var mc:Object=ext.getAsset(dm.itemTypeSourceDB[d.type],d.grp,0,0,false,true);
            if(mc.loading)ext.modifyExternalAssetDuplicationContainer(mc,true,0,fit,[holder,cx,cy,w,h]);
            else fit(mc,[holder,cx,cy,w,h]);
        }catch(e:Error){holder.addChild(label("нет картинки",10,42,130,12,0xFF6B6B));}
    }
    private function fit(mc:Object,args:Array):void {
        var holder:Sprite=args[0];holder.addChild(mc as DisplayObject);
        var r:Object=mc.getBounds(holder);if(r.width<=0||r.height<=0)return;
        var k:Number=Math.min(1,Math.min(args[3]/r.width,args[4]/r.height));mc.scaleX*=k;mc.scaleY*=k;
        r=mc.getBounds(holder);mc.x+=args[1]-(r.x+r.width/2);mc.y+=args[2]-(r.y+r.height/2);
    }
    private function details():void {
        var d:Object=selected;if(!eligible(d)){selected=null;draw();return;}
        put(btn("◀ Каталог",135,34,0x183648,function():void {selected=null;draw();}),12,52);
        put(label(String(d.fullName),0,0,620,21,0xFFFFFF),157,53);
        var b:Sprite=new Sprite();b.graphics.beginFill(0x152D3F);b.graphics.drawRoundRect(0,0,260,271,10,10);b.graphics.endFill();b.graphics.lineStyle(3,COLORS[rarity(d)]);b.graphics.drawRoundRect(1,1,258,269,10,10);put(b,14,95);
        artwork(d,b,130,123,220,210);
        b.addChild(label("Lv "+d.displayLevel+"  /  "+maxLevels[groupKey(d)],10,227,240,15,COLORS[rarity(d)]));
        b.addChild(label(RARE_RU[rarity(d)]+"  •  "+chainText(d),10,246,240,13,0xFFFFFF));
        var rows:Array=["ID "+d.itemID+" · цепочка "+d.chainID,TYPE_RU[TYPES.indexOf(String(d.type))]+" · "+ELEMENT_NAMES[nativeElement(d)],"Вес "+d.weight+" кг  ·  Power "+d.materialPowerContribution,"HP "+d.HPBase+"  ·  Energy "+d.energyBase+" / Regen "+d.energyAddon,"Heat "+d.heatBase+" / Cooling "+d.heatAddon,"Damage "+d.damageBase+"–"+(d.damageBase+d.damageAddon)+"  ·  Energy dmg "+d.damageEnergy,"Heat dmg "+d.damageHeat+"  ·  Cost E/H "+d.costEnergy+" / "+d.costHeat,"Resist "+d.resist1+" / "+d.resist2+" / "+d.resist3,"Range: "+(d.rangeAddon>0?String(d.rangeBase+1)+"–"+String(d.rangeBase+d.rangeAddon):"—")+"  ·  Push "+d.push+" / Self "+d.pushSelf];
        if(relicType(d)){
            rows=["ID "+d.itemID+" · цепочка "+d.chainID,d.subType=="ascension"?"Ascension Relic · "+RARE_RU[rarity(d)]:"Transform Relic · "+RARE_RU[rarity(d)],"Оригинальная реликвия · Lv "+d.displayLevel];
            if(d.subType=="ascension"){
                rows.push("Mythical → Divine: родная редкость "+RARE_RU[rarity(d)]);
                if(rarity(d)==3)rows.push("Также для предметов, начинающихся с Mythical.");
            }else rows.push("Нативный материал трансформации, не Ascension.");
            rows.push("Точный предмет, требования проверяет игра.");
        }else if(d.type=="kit")rows=["ID "+d.itemID+" · цепочка "+d.chainID,"Power Unit · "+RARE_RU[rarity(d)],"Материал: "+d.materialPowerContribution+" power","Уровень "+d.displayLevel+" / "+maxLevels[groupKey(d)],"Нативный Power Unit; выдача как обычный предмет."];
        for(var i:int=0;i<rows.length;i++)put(label(String(rows[i]),0,0,490,15,i==0?0x73C8FF:0xFFFFFF),289,94+i*29);
        put(btn("Количество ×"+qty,216,39,0x183648,function():void {qty=qty==1?5:qty==5?10:1;draw();}),15,385);
        put(btn("ВЫДАТЬ ×"+qty+" · Lv "+d.displayLevel,530,43,0x1D7C54,function():void {give(d);}),254,383);
        say("Точный нативный ID "+d.itemID+". Выдача только локально, в инвентарь.");
    }
    private function localOutsideBattle():Object {
        var dm:Object=manager("BMDataManager"),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.myProfile||LocalArenaMatch.active||LocalArenaReplay.isPlaying())throw Error("Доступно только локально вне боя.");
        if(sm.isBattleOpened()||sm.isScreenOpened(C.SCR_BATTLE))throw Error("Сначала закончи бой.");
        return dm;
    }
    private function give(d:Object):void {
        var dm:Object=localOutsideBattle();
        if(!eligible(d)||dm.itemsDB[d.itemID]!==d)throw Error("Недоступный ID.");
        if(qty!=1&&qty!=5&&qty!=10)throw Error("Неверное количество.");
        var pd:Object=dm.playersData[dm.player1PlayerID],p:Object=dm.myProfile;
        if(!pd||!pd.items||!p.newItemsPurchased)throw Error("Инвентарь не готов.");
        var oldLength:int=pd.items.length,oldCounter:Number=pd.playerItemIDCounter,oldNew:int=p.newItemsPurchased.length;
        try {
            for(var i:int=0;i<qty;i++)dm.addPlayerItemDataToInventory(dm.player1PlayerID,d.itemID,0,0,0,d.minPowerToHave);
            saveLocal(dm,"admin");
        }catch(e:Error){pd.items.length=oldLength;pd.playerItemIDCounter=oldCounter;p.newItemsPurchased.length=oldNew;pd.updateExistingPlayerItemIDs();throw e;}
        say("Выдано: "+d.fullName+" Lv "+d.displayLevel+" ×"+qty+". Открой мастерскую / прокачку.");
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
        put(label("Топливо: "+p.battleCredits,0,0,130,15,0x8BE9A8),20,266);
        put(btn("Топливо MAX",145,38,0x206C56,function():void {
            var dm:Object=localOutsideBattle(),p:Object=dm.myProfile,old:uint=p.battleCredits;
            try{dm.battleCreditsManager.setBattleCreditsToMax();saveLocal(dm,"admin fuel");}
            catch(e:Error){dm.battleCreditsManager.setBattleCredits(old);throw e;}
            draw();say("Топливо восстановлено до текущего лимита: "+p.battleCredits);
        }),150,257);
        put(label("Игрок Lv:",0,0,93,15),312,265);
        profileLevelInput=inputField(String(p.level),405,263,58);profileLevelInput.restrict="0-9";profileLevelInput.maxChars=3;
        put(btn("Уровень OK",160,38,0x176EBB,function():void {
            var s:String=profileLevelInput.text;
            if(!/^\d+$/.test(s)||Number(s)<profile().level||Number(s)>LEVELS.length)throw Error("Только повышение до Lv "+LEVELS.length);
            setProfileLevel(int(s));draw();say("Уровень сохранён. Без дополнительных наград.");
        }),474,257);
        put(label("без наград",0,0,128,12,0xBCD7E9),644,267);
        put(btn("Пропустить обучение",250,44,0x6B4FD8,function():void {
            var dm:Object=localOutsideBattle();dm.myProfile.tutorialLevel=Object(getDefinitionByName(PKG+"BMTutorialManager")).TUTORIAL_LEVEL_COMPLETED;
            saveLocal(dm,"admin");
            say("Обучение пропущено. Перезапусти игру.");
        }),20,300);
        put(btn("Мехи друзей",215,44,0x23588C,openGhostViaArena),290,300);
        put(btn("Формат топ-рангов 1/2/3",260,44,0x23588C,function():void {
            var dm:Object=localOutsideBattle(),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            var current:int=LocalArena.localTopFormat(dm),next:int=current==3?2:current==2?1:3;
            if(!LocalArena.setLocalTopFormat(dm,next))throw Error("Формат недоступен.");
            if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER))LocalArena.enter(sm.screenMultiPlayerLadder);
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
    private function setProfileLevel(level:int):void {
        var dm:Object=localOutsideBattle(),p:Object=dm.myProfile;
        if(level<p.level||level>LEVELS.length)throw Error("Нельзя уменьшить уровень.");
        if(level==p.level)return;
        var oldLevel:int=p.level,oldLast:int=p.lastLevel,oldXp:Number=p.XP;
        try{p.XP=LEVELS[level-1];p.level=level;p.lastLevel=level;saveLocal(dm,"admin level");}
        catch(e:Error){p.XP=oldXp;p.level=oldLevel;p.lastLevel=oldLast;throw e;}
    }
    private function addButton(key:String,v:Number):Sprite {
        return btn("+"+v,150,44,0x1F8A5B,function():void {
            var dm:Object=localOutsideBattle(),p:Object=dm.myProfile;
            if(key=="level")setProfileLevel(Math.min(LEVELS.length,p.level+v));
            else {
                var before:Number=Number(p[key]);
                try{p[key]=Math.min(2000000000,before+v);saveLocal(dm,"admin");}
                catch(e:Error){p[key]=before;throw e;}
            }
            draw();
            say("Сохранено. Если игра показывает старое число, перезапусти её.");
        });
    }

    private function statuses():void {
        put(label("ЛОКАЛЬНАЯ ДИАГНОСТИКА",0,0,760,21,0x73C8FF),20,56);
        var rows:Array=[];
        try {
            var dm:Object=manager("BMDataManager"),p:Object=dm.myProfile,pd:Object=dm.playersData[dm.player1PlayerID];
            refreshCatalogue();var powerUnits:int=0,relics:int=0,maxima:int=0,powerOwned:int=0,relicOwned:int=0;
            for each(var d:Object in lookup){if(d.type=="kit"&&d.subType=="power")powerUnits++;else if(relicType(d))relics++;if(d.displayLevel==maxLevels[groupKey(d)])maxima++;}
            if(pd&&pd.items)for each(var pi:Object in pd.items){var item:Object=dm.itemsDB[pi.itemID];if(item&&item.type=="kit"&&item.subType=="power")powerOwned++;else if(item&&relicType(item))relicOwned++;}
            rows.push("Профиль: Lv "+p.level+" · XP "+p.XP+" · Золото "+p.gold+" · Токены "+p.tokens);
            rows.push("Инвентарь: "+(pd&&pd.items?pd.items.length:0)+" предметов · Power Units: "+powerOwned+" · Relics: "+relicOwned);
            rows.push("Каталог выдачи: "+lookup.length+" точных ID · MAX вариантов: "+maxima);
            rows.push("Power Units: "+powerUnits+" уровней · Relics: "+relics+" нативных ID");
            rows.push("Арена: ранг "+LocalArena.localRank(dm)+" · монеты "+LocalArenaEconomy.adminBalance(dm));
            rows.push("База: "+(dm.getGeneralSetting("enableBaseBuilding",0)?"доступна":"отключена"));
            rows.push("Бой: "+(manager("BMScreensManager").isBattleOpened()?"активен":"не открыт"));
            rows.push("Выдача: только в локальный инвентарь. Не влияет на шансы выпадений.");
        }catch(e:Error){rows.push("Профиль не готов: "+e.message);}
        if(diagnosticInfo)rows.push(diagnosticInfo);
        if(LocalBase.status)rows.push("База: "+LocalBase.status);
        for each(var er:String in errors.slice(-2))rows.push("Ошибка: "+er);
        for(var i:int=0;i<rows.length&&i<12;i++){
            var bar:Sprite=new Sprite();bar.graphics.beginFill(i%2?0x122B3B:0x183648);bar.graphics.drawRoundRect(0,0,760,25,5,5);bar.graphics.endFill();
            bar.addChild(label(String(rows[i]),10,2,740,13,i<4?0xFFFFFF:0xBCD7E9));put(bar,20,90+i*28);
        }
        say("Состояние локального профиля. Эти данные не подтверждают точное совпадение с оригиналом.");
    }
}
}
