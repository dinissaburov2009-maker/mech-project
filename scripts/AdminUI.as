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
    private var settingsPressed:Boolean=false;
    private var settingsStage:Object;
    private var settingsToggle:Sprite;
    private var floatingButton:Sprite;
    private var preferenceDisk:SharedObject;
    private var floatingEnabled:Boolean=false,preferenceLoaded:Boolean=false;
    private var panelOrigin:String="";
    private var filtersOpen:Boolean=false;
    private var diagnosticPage:int=0;
    private var campaignStory:int=0,campaignMode:int=0,campaignIndex:int=0;
    private var pendingGhostUntil:Number=0;
    private var pendingBuildGhost:Object;
    private var buildIndex:int=-1,buildPage:int=0,buildSlot:int=1;
    private var buildName:TextField,buildCode:TextField;
    private var buildEditor:Boolean=false,buildEditorCode:String="",buildConfirm:String="";
    private var buildMessage:String="";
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
        panel.graphics.beginFill(0x0B1722,1);
        panel.graphics.drawRoundRect(0,0,800,480,12,12);
        panel.graphics.endFill();
        panel.graphics.lineStyle(2,0x218AD7,0.9);
        panel.graphics.drawRoundRect(2,2,796,476,10,10);
        panel.graphics.lineStyle();
        panel.graphics.beginFill(0x132A3B);
        panel.graphics.drawRect(5,445,790,30);
        panel.graphics.endFill();
        panel.addChild(body);
        footer=label("Готово",14,449,772,12,0xA7E6C1);
        footer.height=25;footer.wordWrap=true;
        panel.addChild(footer);
        timer.addEventListener(TimerEvent.TIMER,keepOnTop);
        timer.start();
    }
    private function manager(name:String):Object {
        return Object(getDefinitionByName(PKG+name)).getInstance();
    }
    // Settings is always the primary entry point. The small edge shortcut
    // is opt-in, belongs to its own hit target, and never appears in battle.
    private function getSettingsScreen(sm:Object,C:Object):DisplayObjectContainer {
        if(!sm.isScreenOpened(C.SCR_PROFILE_OPTIONS)||!sm.screenProfileOptions||sm.screenProfileOptions.stage==null||!sm.screenProfileOptions.visible)return null;
        if(sm.isScreenOpened(C.SCR_LANGUAGE_SELECTION)||sm.getTargetScreens().indexOf(C.SCR_PROFILE_OPTIONS)<0)return null;
        return sm.screenProfileOptions as DisplayObjectContainer;
    }
    private function makeSettingsButton():void {
        if(button)return;
        // Use the identical plain Sprite path already verified on Android for
        // Settings edge toggle and floating ADMIN. Native BMButton art can
        // swallow mobile events even when placed inside a wrapper.
        button=smallButton("ADMIN",118,36,0x19547A,function():void{attemptSettingsAdmin("button-click");},15);
        button.addEventListener(MouseEvent.MOUSE_DOWN,stopNativeSettingsTap);
        button.addEventListener(MouseEvent.MOUSE_UP,stopNativeSettingsTap);
        button.x=650;button.y=18;button.name="offlineSettingsAdmin";
        settingsVersion=label("Version "+ADMIN_BUILD,574,16,72,9,0xBCD7E9);
        var f:TextFormat=new TextFormat();f.align="center";settingsVersion.setTextFormat(f);
        settingsVersion.name="offlineSettingsVersion";
    }
    private function stopNativeSettingsTap(e:MouseEvent):void {e.stopPropagation();}
    private function syncSettingsStage(st:Object):void {
        if(settingsStage===st)return;
        if(settingsStage){
            settingsStage.removeEventListener(MouseEvent.MOUSE_DOWN,settingsStageDown,true);
            settingsStage.removeEventListener(MouseEvent.MOUSE_UP,settingsStageUp,true);
        }
        settingsStage=st;settingsPressed=false;
        if(settingsStage){
            // Backup: only the exact visible ADMIN rectangle in the active
            // native Settings screen can be intercepted. No global input hook.
            settingsStage.addEventListener(MouseEvent.MOUSE_DOWN,settingsStageDown,true,1000);
            settingsStage.addEventListener(MouseEvent.MOUSE_UP,settingsStageUp,true,1000);
        }
    }
    private function settingsHeaderHit(e:MouseEvent):Boolean {
        if(!settingsStage||!button||button.stage!==settingsStage||!button.visible||panel.visible)return false;
        var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        if(sm.isBattleOpened()||sm.isScreenOpened(C.SCR_BATTLE))return false;
        var screen:DisplayObjectContainer=getSettingsScreen(sm,C);
        if(!screen||button.parent!==screen)return false;
        return button.getBounds(settingsStage as DisplayObject).contains(e.stageX,e.stageY);
    }
    private function settingsStageDown(e:MouseEvent):void {
        settingsPressed=settingsHeaderHit(e);
        if(settingsPressed){e.stopImmediatePropagation();trace("ADMIN settings header down",e.stageX,e.stageY);}
    }
    private function settingsStageUp(e:MouseEvent):void {
        var hit:Boolean=settingsHeaderHit(e),pressed:Boolean=settingsPressed;settingsPressed=false;
        if(hit&&pressed){e.stopImmediatePropagation();attemptSettingsAdmin("stage-up");}
    }
    private function attemptSettingsAdmin(source:String):void {
        if(panel.visible)return;
        trace("ADMIN settings header attempted",source);
        if(settingsVersion)settingsVersion.text="ADMIN: tap";
        openFromSettings();
        if(settingsVersion)settingsVersion.text=panel.visible?"Version "+ADMIN_BUILD:"ADMIN: ошибка";
        trace("ADMIN settings header opened",panel.visible,source);
    }
    private function loadPreference():void {
        if(preferenceLoaded)return;preferenceLoaded=true;
        try{preferenceDisk=SharedObject.getLocal("mechOfflineAdminUI1");floatingEnabled=preferenceDisk.data.edgeShortcut===true;}
        catch(e:Error){floatingEnabled=false;trace("Admin shortcut preference",e.message);}
    }
    private function updateSettingsToggle():void {
        var prior:DisplayObjectContainer=settingsToggle?settingsToggle.parent:null;
        if(prior)prior.removeChild(settingsToggle);
        settingsToggle=smallButton(floatingEnabled?"Край: ВКЛ":"Край: ВЫКЛ",72,20,floatingEnabled?0x28684C:0x23394A,toggleFloatingPreference,9);
        settingsToggle.x=574;settingsToggle.y=34;settingsToggle.name="offlineSettingsAdminEdge";
        settingsToggle.addEventListener(MouseEvent.MOUSE_DOWN,stopNativeSettingsTap);
        settingsToggle.addEventListener(MouseEvent.MOUSE_UP,stopNativeSettingsTap);
        if(prior)prior.addChild(settingsToggle);
    }
    private function toggleFloatingPreference():void {
        var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        if(!getSettingsScreen(sm,C))return;
        loadPreference();if(!preferenceDisk)return;
        var old:Boolean=floatingEnabled,next:Boolean=!floatingEnabled,raw:*=preferenceDisk.data.edgeShortcut;
        try{preferenceDisk.data.edgeShortcut=next;if(preferenceDisk.flush()!="flushed")throw Error("Preference storage unavailable");floatingEnabled=next;}
        catch(e:Error){floatingEnabled=old;if(raw===undefined)delete preferenceDisk.data.edgeShortcut;else preferenceDisk.data.edgeShortcut=raw;try{preferenceDisk.flush();}catch(ignored:Error){}trace("Admin shortcut save",e.message);}
        updateSettingsToggle();keepOnTop(null);
    }
    private function openFromSettings():void {
        var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        var screen:DisplayObjectContainer=getSettingsScreen(sm,C);
        if(!screen||!button||button.parent!==screen)return;
        openPanel("settings");
    }
    private function openPanel(origin:String):void {
        try{localOutsideBattle();panelOrigin=origin;panel.visible=true;keepOnTop(null);draw();}
        catch(err:Error){errors.push("ADMIN: "+err.message);closePanel();}
    }
    private function closePanel():void {panelOrigin="";panel.visible=false;if(panel.parent)panel.parent.removeChild(panel);}
    private function syncSettings(sm:Object,C:Object):void {
        var screen:DisplayObjectContainer=getSettingsScreen(sm,C);
        if(screen){
            makeSettingsButton();loadPreference();if(!settingsToggle)updateSettingsToggle();
            if(button.parent!==screen)screen.addChild(button);
            if(settingsVersion.parent!==screen)screen.addChild(settingsVersion);
            if(settingsToggle.parent!==screen)screen.addChild(settingsToggle);
            syncSettingsStage(screen.stage);
        }else{
            syncSettingsStage(null);
            if(button&&button.parent)button.parent.removeChild(button);settingsPressed=false;
            if(settingsVersion&&settingsVersion.parent)settingsVersion.parent.removeChild(settingsVersion);
            if(settingsToggle&&settingsToggle.parent)settingsToggle.parent.removeChild(settingsToggle);
        }
        if(panel.visible&&panelOrigin=="settings"&&!screen)closePanel();
    }
    // Native target list excludes confirmations, transforms, VS, store and
    // reward screens. The allow-list is deliberately only three ordinary
    // screens with clear right-edge/header space; no global invisible hitbox.
    private function floatingTarget(sm:Object,C:Object):String {
        if(!floatingEnabled||sm.isBattleOpened()||sm.isScreenOpened(C.SCR_BATTLE)||LocalArenaMatch.active||LocalArenaReplay.isPlaying())return "";
        if(sm.screenBlack&&sm.screenBlack.isActive())return "";
        var dm:Object=manager("BMDataManager");
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.myProfile||Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return "";
        var allowed:Array=[C.SCR_MAIN_MENU,C.SCR_WORKSHOP,C.SCR_HANGER_UPGRADE],targets:Array=sm.getTargetScreens();
        for each(var name:String in allowed){
            if(!sm.isScreenOpened(name)||targets.indexOf(name)<0||!sm[name]||!sm[name].stage||!sm[name].visible)continue;
            var clean:Boolean=true;
            for each(var target:String in targets)if(target!=name&&target!=C.SCR_TOP_BAR){clean=false;break;}
            if(clean)return name;
        }
        return "";
    }
    private function makeFloatingButton():void {
        if(floatingButton)return;
        floatingButton=smallButton("A",24,30,0x17394D,function():void {
            var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            var current:String=floatingTarget(sm,C);
            if(current)openPanel(current);
        },13);
        floatingButton.name="offlineAdminEdge";floatingButton.alpha=.58;
        floatingButton.addEventListener(MouseEvent.MOUSE_DOWN,stopNativeSettingsTap);
        floatingButton.addEventListener(MouseEvent.MOUSE_UP,stopNativeSettingsTap);
        floatingButton.addEventListener(Event.ENTER_FRAME,hideFloatingOnTransition);
    }
    private function hideFloatingOnTransition(e:Event):void {
        if(!floatingButton||!floatingButton.parent)return;
        try{var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(panel.visible||!floatingTarget(sm,C)||(toast&&toast.parent))floatingButton.parent.removeChild(floatingButton);
        }catch(ignored:Error){if(floatingButton.parent)floatingButton.parent.removeChild(floatingButton);}
    }
    private function syncFloating(sm:Object,C:Object,st:Object,k:Number):void {
        loadPreference();var current:String=floatingTarget(sm,C);
        if(panel.visible&&panelOrigin!="settings"&&panelOrigin!=current)closePanel();
        if(current&&!panel.visible&&!(toast&&toast.parent)){
            makeFloatingButton();floatingButton.scaleX=floatingButton.scaleY=k;
            floatingButton.x=st.stageWidth-24*k;floatingButton.y=(st.stageHeight-480*k)/2+(current==C.SCR_MAIN_MENU?82:9)*k;
            if(floatingButton.parent!==st||st.getChildIndex(floatingButton)!=st.numChildren-1)st.addChild(floatingButton);
        }else if(floatingButton&&floatingButton.parent)floatingButton.parent.removeChild(floatingButton);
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
            syncSettings(sm,C);syncFloating(sm,C,st,k);
            pendingGhost(sm,C);
            if(panel.visible&&(panel.parent!==st||st.getChildIndex(panel)!=st.numChildren-1)&&!(toast&&toast.parent))st.addChild(panel);
            if(panel.visible&&panel.parent!==st)st.addChild(panel);
            if(toast&&toast.parent&&st.getChildAt(st.numChildren-1)!==toast)st.addChild(toast);
        } catch (err:Error) {}
    }
    private function openGhostViaArena():void {
        localOutsideBattle();var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        pendingBuildGhost=null;closePanel();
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
        if(new Date().time>pendingGhostUntil||LocalArenaMatch.active){pendingGhostUntil=0;pendingBuildGhost=null;return;}
        if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER)&&sm.screenMultiPlayerLadder.stage&&(!sm.screenBlack||!sm.screenBlack.isActive())){
            pendingGhostUntil=0;
            var ghost:Object=pendingBuildGhost;pendingBuildGhost=null;
            if(ghost)LocalArenaMatch.beginGhost(sm.screenMultiPlayerLadder,ghost);else LocalArenaGhostPanel.open(sm.screenMultiPlayerLadder);
        }
    }
    private function label(s:String,x:int,y:int,w:int,size:int=15,color:uint=0xFFFFFF):TextField {
        var t:TextField=new TextField();
        t.defaultTextFormat=new TextFormat("_sans",size,color,true);
        t.x=x; t.y=y; t.width=w; t.height=size+9;
        t.selectable=false; t.mouseEnabled=false; t.text=s;
        return t;
    }
    private function btn(s:String,w:int,h:int,color:uint,action:Function):Sprite {return smallButton(s,w,h,color,action,13);}
    private function smallButton(s:String,w:int,h:int,color:uint,action:Function,size:int):Sprite {
        var b:Sprite=new Sprite();
        b.graphics.beginFill(color);
        b.graphics.drawRoundRect(0,0,w,h,7,7);
        b.graphics.endFill();
        b.graphics.lineStyle(1,0xA9D6F1,0.26);
        b.graphics.drawRoundRect(1,1,w-2,h-2,7,7);
        b.graphics.lineStyle();
        var t:TextField=label(s,3,Math.max(0,int((h-size-9)/2)),w-6,size);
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
        var names:Array=["Предметы","Ресурсы","Арена","Кампания","Диагностика","Сборки"];
        for (var i:int=0;i<names.length;i++) put(tabButton(i,names[i]),12+i*110,9);
        put(btn("Закрыть ✕",118,34,0x65333D,closePanel),670,9);
        if (tab==0) {if(selected) details();else if(filtersOpen)drawFilters();else items();} else if (tab==1) resources(); else if (tab==2) arenaCoins(); else if(tab==3)campaignSettings();else if(tab==4)statuses();else builds();
    }
    private function tabButton(i:int,s:String):Sprite {
        return btn(s,104,34,tab==i?0x176EBB:0x183648,function():void { tab=i;selected=null;filtersOpen=false;buildConfirm="";buildMessage="";draw(); });
    }
    private function buildSelected():Object {
        var rows:Array=LocalAdminBuildLibrary.entries(localOutsideBattle());
        if(buildIndex<0||buildIndex>=rows.length)throw Error("Выбери сборку.");return rows[buildIndex];
    }
    private function buildRedraw(message:String=""):void {buildMessage=message;draw();if(message)say(message);}
    private function battleBuild(row:Object):void {
        var dm:Object=localOutsideBattle(),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
        var ghost:Object=LocalAdminBuildLibrary.ghost(dm,row);
        closePanel();
        if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER)){LocalArenaMatch.beginGhost(sm.screenMultiPlayerLadder,ghost);return;}
        pendingBuildGhost=ghost;pendingGhostUntil=new Date().time+12000;sm.screenTransitionsManager.multiplayerLadderClicked();
    }
    private function refreshBuildWorkshop():void {
        try{var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(sm.isScreenOpened(C.SCR_WORKSHOP))sm.screenWorkshop.onRedeemMechComplete(true);
            else if(sm.isScreenOpened(C.SCR_HANGER_UPGRADE))sm.screenHangerUpgrade.onInventoryChanged();
        }catch(e:Error){trace("Build library native refresh",e.message);}
    }
    private function builds():void {
        var dm:Object=localOutsideBattle(),rows:Array=LocalAdminBuildLibrary.entries(dm),maxSlot:int=LocalAdminBuildLibrary.slots(dm);
        buildSlot=Math.min(maxSlot,Math.max(1,buildSlot));
        buildIndex=Math.min(rows.length-1,buildIndex);buildPage=Math.min(Math.max(0,Math.ceil(rows.length/5)-1),Math.max(0,buildPage));
        if(buildEditor){
            put(label("Код сборки • точные ID / Power / цвет",0,0,760,19,0x80C6F2),20,56);
            put(label("Фотография → список ID вручную; неизвестное впиши в unknown. Черновики не загружаются в бой.",0,0,760,12),20,86);
            buildCode=inputField(buildEditorCode,20,110,760);buildCode.height=207;buildCode.multiline=true;buildCode.wordWrap=true;buildCode.maxChars=16384;
            put(btn("Вставить",133,38,0x23588C,function():void{var raw:*=Clipboard.generalClipboard.getData(ClipboardFormats.TEXT_FORMAT);if(!(raw is String)||String(raw).length>16384)throw Error("Нет допустимого текста.");buildCode.text=String(raw);}),20,327);
            put(btn("Копировать",133,38,0x23588C,function():void{Clipboard.generalClipboard.setData(ClipboardFormats.TEXT_FORMAT,buildCode.text);say("Код скопирован.");}),161,327);
            put(btn("Добавить",144,38,0x28684C,function():void{buildIndex=LocalAdminBuildLibrary.add(dm,LocalAdminBuildLibrary.parse(dm,buildCode.text));buildPage=int(buildIndex/5);buildEditor=false;buildConfirm="";buildRedraw("Сборка сохранена.");}),302,327);
            put(btn("Заменить",144,38,0x77533A,function():void{if(buildIndex<0)throw Error("Сначала выбери сборку.");if(buildConfirm!="replace"){buildConfirm="replace";say("Ещё раз Заменить: старый шаблон будет заменён, инвентарь не изменится.");return;}LocalAdminBuildLibrary.replace(dm,buildIndex,LocalAdminBuildLibrary.parse(dm,buildCode.text));buildEditor=false;buildConfirm="";buildRedraw("Шаблон обновлён.");}),454,327);
            put(btn("Назад",144,38,0x183648,function():void{buildEditor=false;buildConfirm="";buildRedraw();}),606,327);
            put(label("Код хранит только сборку, не профиль и не предметы. Указывай точные ID из ADMIN.",0,0,760,13,0xBCD7E9),20,380);return;
        }
        put(label("Локальная библиотека • "+rows.length+"/60",0,0,460,18,0x80C6F2),20,56);
        put(btn("Мех ◀",76,30,0x183648,function():void{buildSlot=Math.max(1,buildSlot-1);buildConfirm="";buildRedraw();}),550,52);
        put(label(buildSlot+" / "+maxSlot,0,0,70,17),637,55);
        put(btn("▶",54,30,0x183648,function():void{buildSlot=Math.min(maxSlot,buildSlot+1);buildConfirm="";buildRedraw();}),726,52);
        for(var i:int=0;i<5;i++){
            var index:int=buildPage*5+i;if(index>=rows.length)break;
            put(buildRowButton(index,rows[index]),20,92+i*42);
        }
        put(btn("◀",53,32,0x183648,function():void{buildPage=Math.max(0,buildPage-1);buildConfirm="";buildRedraw();}),20,309);
        put(label((buildPage+1)+" / "+Math.max(1,Math.ceil(rows.length/5)),0,0,96,15),82,314);
        put(btn("▶",53,32,0x183648,function():void{buildPage=Math.min(Math.max(0,Math.ceil(rows.length/5)-1),buildPage+1);buildConfirm="";buildRedraw();}),181,309);
        var chosen:Object=buildIndex>=0?rows[buildIndex]:null;
        buildName=inputField(chosen?String(chosen.name):"Мех "+buildSlot,260,93,520);buildName.maxChars=24;
        put(btn("Сохранить текущий мех",250,36,0x28684C,function():void{buildIndex=LocalAdminBuildLibrary.add(dm,LocalAdminBuildLibrary.snapshot(dm,buildSlot,buildName.text));buildPage=int(buildIndex/5);buildConfirm="";buildRedraw("Текущая сборка сохранена. Предметы остаются на месте.");}),260,128);
        put(btn("Переименовать",246,36,0x23588C,function():void{LocalAdminBuildLibrary.rename(dm,buildIndex,buildName.text);buildConfirm="";buildRedraw("Название обновлено.");}),534,128);
        if(chosen){
            try{
                var clean:Object=LocalAdminBuildLibrary.validate(dm,chosen);
                put(label(clean.parts.length+" деталей • "+clean.weight+" кг • неизвестно: "+clean.unknown.length,0,0,520,16,0xFFD166),260,178);
                var txt:String="";for each(var part:Object in clean.parts){var d:Object=dm.itemsDB[part.item];if(txt.length<130)txt+=(txt.length?" · ":"")+d.fullName+" Lv"+part.level;}
                var preview:TextField=label(txt,0,0,520,12);preview.wordWrap=true;preview.height=40;put(preview,260,205);
            }catch(incompatible:Error){put(label("Шаблон несовместим. Можно исправить код или удалить.",0,0,520,14,0xFF6B6B),260,178);}
        }else put(label("Выбери сохранённую сборку слева.",0,0,520,16),260,180);
        put(btn("Загрузить в мех "+buildSlot,250,42,0x176EBB,function():void{
            var row:Object=buildSelected(),plan:Object=LocalAdminBuildLibrary.plan(dm,row,buildSlot);
            if(buildConfirm!="load"&&buildConfirm!="grant"){buildConfirm=plan.missing.length?"grant":"load";say(plan.missing.length?"Не хватает "+plan.missing.length+" деталей. Подтверди кнопкой Выдать + загрузить.":"Ещё раз Загрузить: прежние детали останутся в инвентаре.");return;}
            if(buildConfirm!="load"||plan.missing.length)throw Error("Нужна отдельная выдача недостающего.");
            var result:Object=LocalAdminBuildLibrary.load(dm,row,buildSlot,false);buildConfirm="";refreshBuildWorkshop();buildRedraw("Сборка загружена; использовано "+result.reused+", выдано 0.");
        }),260,250);
        put(btn("Выдать + загрузить",246,42,0x77533A,function():void{
            var row:Object=buildSelected(),plan:Object=LocalAdminBuildLibrary.plan(dm,row,buildSlot);
            if(buildConfirm!="grant"){buildConfirm="grant";say("Будет выдано "+plan.missing.length+" недостающих деталей. Старые не удаляются. Повтори для подтверждения.");return;}
            var result:Object=LocalAdminBuildLibrary.load(dm,row,buildSlot,true);buildConfirm="";refreshBuildWorkshop();buildRedraw("Сборка загружена; использовано "+result.reused+", выдано "+result.granted+".");
        }),534,250);
        put(btn("Бой против копии",250,42,0x28684C,function():void{battleBuild(buildSelected());}),260,302);
        put(btn("Удалить шаблон",246,42,0x65333D,function():void{buildSelected();if(buildConfirm!="delete"){buildConfirm="delete";say("Повтори Удалить: исчезнет только шаблон, не предметы.");return;}LocalAdminBuildLibrary.remove(dm,buildIndex);buildIndex=-1;buildConfirm="";buildRedraw("Шаблон удалён. Инвентарь не тронут.");}),534,302);
        put(btn("Код / импорт / фото",250,42,0x23588C,function():void{buildEditor=true;buildConfirm="";buildEditorCode=buildIndex>=0?JSON.stringify(buildSelected(),null,2):JSON.stringify({format:"MECH-BUILD-1",name:"Новая сборка",parts:[],unknown:[{slot:"torso",note:"Уточнить ID, Power и цвет"}]},null,2);buildRedraw();}),260,354);
        put(label("Тренировка без рейтинга и призов. Твой мех №1 сражается с сохранённой копией.",0,0,757,12,0xBCD7E9),20,411);
        if(buildMessage)say(buildMessage);
    }
    private function buildRowButton(index:int,row:Object):Sprite {return btn((index+1)+". "+String(row.name),214,37,index==buildIndex?0x176EBB:0x183648,function():void{buildIndex=index;buildConfirm="";buildRedraw();});}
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
        search=inputField(query,12,52,312);search.maxChars=70;
        put(label("Уровень",0,0,59,11,0xBCD7E9),335,57);
        levelInput=inputField(String(levelMode),394,52,40);levelInput.restrict="0-9";levelInput.maxChars=2;
        put(btn("Найти",91,30,0x176EBB,applyInputs),444,50);
        put(btn("MAX",55,30,levelMode==0?0x207B8C:0x183648,function():void {levelMode=page=0;query=search.text.toLowerCase();draw();}),545,50);
        put(btn("Lv 1",54,30,levelMode==1?0x207B8C:0x183648,function():void {levelMode=1;page=0;query=search.text.toLowerCase();draw();}),610,50);
        put(btn("Фильтры ▸",114,30,0x234A63,function():void{applyInputs();filtersOpen=true;draw();}),674,50);
        put(rareButton(-1,"ALL",0x40586B),12,88);
        for (var i:int=0;i<6;i++) put(rareButton(i,RARE_RU[i],COLORS[i]),92+i*116,88);
        put(btn("⚡ Power",104,29,kind==10?0x236A78:0x183648,function():void {rare=firstTier=lastTier=-1;kind=10;elementFilter=levelMode=page=0;query="";draw();}),12,122);
        put(btn("Relics",86,29,kind>=11?0x765286:0x183648,function():void {rare=firstTier=lastTier=-1;kind=11;elementFilter=levelMode=page=0;query="";draw();}),124,122);
        put(btn("Сброс",72,29,0x32404A,function():void{resetFilters();}),218,122);
        var list:Array=filtered(),pages:int=Math.max(1,Math.ceil(list.length/8));page=Math.max(0,Math.min(pages-1,page));
        var summary:TextField=label(TYPE_RU[kind]+" · "+ELEMENT_RU[elementFilter]+" · "+(levelMode?"Lv "+levelMode:"MAX"),0,0,286,12,0xBCD7E9);put(summary,300,126);
        put(btn("◀",38,29,0x183648,function():void {page=Math.max(0,page-1);draw();}),603,122);
        var count:TextField=label(String(page+1)+" / "+pages,0,0,90,12,0xBCE7FF);var f:TextFormat=new TextFormat();f.align="center";count.setTextFormat(f);put(count,647,126);
        put(btn("▶",38,29,0x183648,function():void {page=Math.min(pages-1,page+1);draw();}),750,122);
        for (var n:int=0;n<8 && page*8+n<list.length;n++)put(card(list[page*8+n]),12+(n%4)*196,159+int(n/4)*139);
        if(!list.length){put(label("Ничего не найдено. Проверь редкость и уровень.",0,0,752,19,0xBCD7E9),24,223);}
        say("Найдено "+list.length+" · "+(levelMode?"Точный Lv "+levelMode:"MAX каждого тира")+" · поиск по имени / ID · выбери предмет");
    }
    private function filterSet(values:Array,current:int,x:int,y:int,width:int,apply:Function):void {
        // Explicit choices rather than one crowded cycling control.
        for(var i:int=0;i<values.length;i++)put(filterChoice(values[i],i,current,width,apply),x+i*(width+6),y);
    }
    private function filterChoice(title:String,value:int,selected:int,width:int,apply:Function):Sprite {
        return smallButton(title,width,30,value==selected?0x176EBB:0x183648,function():void {apply(value);page=0;draw();},12);
    }
    private function drawFilters():void {
        put(label("Тип предмета",0,0,760,16,0x80C6F2),16,52);
        for(var i:int=0;i<TYPES.length;i++)put(filterChoice(TYPE_RU[i],i,kind,146,function(v:int):void {kind=v;}),16+(i%5)*155,79+int(i/5)*36);
        put(label("Стихия",0,0,760,16,0x80C6F2),16,187);
        filterSet(ELEMENT_RU,elementFilter,16,213,146,function(v:int):void{elementFilter=v;});
        var grades:Array=["Все","Common","Rare","Epic","Legendary","Mythical","Divine"];
        put(label("Начальная редкость",0,0,760,16,0x80C6F2),16,251);
        filterSet(grades,firstTier+1,16,278,104,function(v:int):void{firstTier=v-1;});
        put(label("Финальная редкость",0,0,760,16,0x80C6F2),16,315);
        filterSet(grades,lastTier+1,16,342,104,function(v:int):void{lastTier=v-1;});
        put(btn("Сбросить всё",164,38,0x32404A,function():void{resetFilters();}),16,394);
        put(btn("Показать предметы",254,38,0x176EBB,function():void{filtersOpen=false;page=0;draw();}),534,394);
        say("Выбери фильтры, затем вернись к предметам. Можно сочетать редкости и стихии.");
    }
    private function rareButton(value:int,s:String,color:uint):Sprite {
        var b:Sprite=btn(s,value<0?74:109,29,rare==value?0x315A74:0x132A3B,function():void {rare=value;page=0;draw();});
        b.graphics.lineStyle(3,color,rare==value?1:.5);b.graphics.moveTo(5,26);b.graphics.lineTo(value<0?69:104,26);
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
        var c:Sprite=btn("",188,132,0x112A3A,function():void {selected=d;draw();});
        c.graphics.lineStyle(2,COLORS[rarity(d)]);c.graphics.drawRoundRect(1,1,186,130,7,7);
        c.graphics.lineStyle();c.graphics.beginFill(COLORS[rarity(d)],.20);c.graphics.drawRect(4,4,180,18);c.graphics.endFill();
        c.addChild(label("Lv "+d.displayLevel+" · "+RARE_RU[rarity(d)]+" · "+chainText(d),7,3,174,11,0xFFFFFF));
        var pic:Sprite=new Sprite();pic.mouseEnabled=false;pic.mouseChildren=false;c.addChild(pic);
        artwork(d,pic,94,53,132,57);
        var name:TextField=label(String(d.fullName),7,82,174,11);name.height=29;name.wordWrap=true;c.addChild(name);
        c.addChild(label(simpleStat(d),7,112,174,10,0xFFDA81));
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
        var title:TextField=label(String(d.fullName),0,0,615,20,0xFFFFFF);title.height=43;title.wordWrap=true;put(title,157,48);
        var b:Sprite=new Sprite();b.graphics.beginFill(0x152D3F);b.graphics.drawRoundRect(0,0,260,271,10,10);b.graphics.endFill();b.graphics.lineStyle(3,COLORS[rarity(d)]);b.graphics.drawRoundRect(1,1,258,269,10,10);put(b,14,95);
        artwork(d,b,130,116,220,184);
        b.addChild(label("Lv "+d.displayLevel+"  /  "+maxLevels[groupKey(d)],10,218,240,15,COLORS[rarity(d)]));
        b.addChild(label(RARE_RU[rarity(d)]+"  •  "+chainText(d),10,245,240,13,0xFFFFFF));
        var rows:Array=["ID "+d.itemID+" · цепочка "+d.chainID,TYPE_RU[TYPES.indexOf(String(d.type))]+" · "+ELEMENT_NAMES[nativeElement(d)],"Вес "+d.weight+" кг  ·  Power "+d.materialPowerContribution,"HP "+d.HPBase+"  ·  Energy "+d.energyBase+" / Regen "+d.energyAddon,"Heat "+d.heatBase+" / Cooling "+d.heatAddon,"Damage "+d.damageBase+"–"+(d.damageBase+d.damageAddon)+"  ·  Energy dmg "+d.damageEnergy,"Heat dmg "+d.damageHeat+"  ·  Cost E/H "+d.costEnergy+" / "+d.costHeat,"Resist "+d.resist1+" / "+d.resist2+" / "+d.resist3,"Range: "+(d.rangeAddon>0?String(d.rangeBase+1)+"–"+String(d.rangeBase+d.rangeAddon):"—")+"  ·  Push "+d.push+" / Self "+d.pushSelf];
        if(relicType(d)){
            rows=["ID "+d.itemID+" · цепочка "+d.chainID,d.subType=="ascension"?"Ascension Relic · "+RARE_RU[rarity(d)]:"Transform Relic · "+RARE_RU[rarity(d)],"Оригинальная реликвия · Lv "+d.displayLevel];
            if(d.subType=="ascension"){
                rows.push("Mythical → Divine: родная редкость "+RARE_RU[rarity(d)]);
                if(rarity(d)==3)rows.push("Также для предметов, начинающихся с Mythical.");
            }else rows.push("Нативный материал трансформации, не Ascension.");
            rows.push("Точный предмет, требования проверяет игра.");
        }else if(d.type=="kit")rows=["ID "+d.itemID+" · цепочка "+d.chainID,"Power Unit · "+RARE_RU[rarity(d)],"Материал: "+d.materialPowerContribution+" power","Уровень "+d.displayLevel+" / "+maxLevels[groupKey(d)],"Нативный Power Unit; выдача как обычный предмет."];
        for(var i:int=0;i<rows.length;i++){
            var stat:TextField=label(String(rows[i]),0,0,486,13,i==0?0x73C8FF:0xFFFFFF);stat.height=28;stat.wordWrap=true;put(stat,289,94+i*29);
        }
        put(label("Количество",0,0,190,12,0xBCD7E9),15,374);
        for each(var amount:int in [1,5,10])put(quantityButton(amount),15+([1,5,10].indexOf(amount))*73,395);
        put(btn("ВЫДАТЬ ×"+qty+" · Lv "+d.displayLevel,530,43,0x1D7C54,function():void {give(d);}),254,383);
        say("Точный нативный ID "+d.itemID+". Выдача только локально, в инвентарь.");
    }
    private function quantityButton(amount:int):Sprite {return btn("×"+amount,66,34,qty==amount?0x207B8C:0x183648,function():void {qty=amount;draw();});}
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
        if(!pd||!pd.items||!p.newItemsPurchased||!dm.guestSharedObject)throw Error("Инвентарь не готов.");
        var root:Object=dm.guestSharedObject.data,priorOffset:*=root.mechDailyAdminOffset,oldPerks:*=p.hasPerks;
        var oldLength:int=pd.items.length,oldCounter:Number=pd.playerItemIDCounter,oldNew:int=p.newItemsPurchased.length;
        var oldOffset:Number=LocalDailyQuests.adminOffset(root);
        if(!isFinite(oldCounter)||oldCounter!=Math.floor(oldCounter)||oldCounter<1||oldCounter+qty>4294967295)throw Error("Неверный счётчик инвентаря.");
        try {
            for(var i:int=0;i<qty;i++){
                var expected:Number=oldCounter+i;
                if(dm.getPlayerItemData(dm.player1PlayerID,expected))throw Error("Повторный ID выдачи.");
                var added:uint=dm.addPlayerItemDataToInventory(dm.player1PlayerID,d.itemID,0,0,0,d.minPowerToHave);
                if(added!=expected)throw Error("Неверный ID выдачи.");
                var item:Object=dm.getPlayerItemData(dm.player1PlayerID,added);
                if(!item||item.itemID!=d.itemID)throw Error("Неверный предмет выдачи.");
            }
            if(pd.items.length!=oldLength+qty||pd.playerItemIDCounter!=oldCounter+qty)throw Error("Неполная выдача.");
            // Exclude only the actual newly allocated ADMIN rows, in the
            // same durable inventory save. Collector's earned path is unchanged.
            LocalDailyQuests.stageAdminGrant(root,qty);
            saveLocal(dm,"admin");
            if(dm.guestSharedObject.flush()!="flushed"||root.items.length!=pd.items.length||
               LocalDailyQuests.adminOffset(root)!=oldOffset+qty)throw Error("Не удалось сохранить выдачу.");
        }catch(e:Error){
            pd.items.length=oldLength;pd.playerItemIDCounter=oldCounter;p.newItemsPurchased.length=oldNew;p.hasPerks=oldPerks;
            if(priorOffset===undefined)delete root.mechDailyAdminOffset;else root.mechDailyAdminOffset=priorOffset;
            pd.updateExistingPlayerItemIDs();
            try{saveLocal(dm,"admin grant rollback");dm.guestSharedObject.flush();}catch(rollback:Error){trace("Admin grant rollback",rollback.message);}
            throw e;
        }
        // The new edge entry may leave the native inventory screen mounted.
        // Refresh only after a successful save, not while mutating the data.
        try{var sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(panelOrigin==C.SCR_WORKSHOP&&sm.isScreenOpened(C.SCR_WORKSHOP))sm.screenWorkshop.refreshInventory(true);
            else if(panelOrigin==C.SCR_HANGER_UPGRADE&&sm.isScreenOpened(C.SCR_HANGER_UPGRADE))sm.screenHangerUpgrade.onInventoryChanged();
        }catch(refreshError:Error){trace("Admin inventory refresh",refreshError.message);}
        say("Выдано: "+d.fullName+" Lv "+d.displayLevel+" ×"+qty+". Сохранено в инвентаре.");
    }

    private function resources():void {
        var p:Object=manager("BMDataManager").myProfile;
        put(label("Уровень "+p.level+"   •   Золото "+p.gold+"   •   Токены "+p.tokens,0,0,760,18,0xFFD166),20,58);
        var rows:Array=[["gold",100000,1000000,100000000],["tokens",100,1000,100000],["level",1,10,100]];
        var titles:Array=["Золото","Токены","Уровень"];
        for (var i:int=0;i<3;i++) {
            put(label(titles[i],0,0,100,17),20,106+i*51);
            for (var j:int=1;j<4;j++) put(addButton(rows[i][0],rows[i][j]),130+(j-1)*170,94+i*51);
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
            finishProfileLevel(setProfileLevel(int(s)));
        }),474,257);
        put(label("с наградами",0,0,128,12,0xBCD7E9),644,267);
        put(btn("Пропустить обучение",250,44,0x6B4FD8,function():void {
            var dm:Object=localOutsideBattle();dm.myProfile.tutorialLevel=Object(getDefinitionByName(PKG+"BMTutorialManager")).TUTORIAL_LEVEL_COMPLETED;
            saveLocal(dm,"admin");
            say("Обучение пропущено. Перезапусти игру.");
        }),20,300);
        put(label("Новые уровни дают награды один раз. Для получения вернись в главное меню.",0,0,730,13,0xBCD7E9),20,360);
        put(label("Ресурсы сохраняются в локальном профиле.",0,0,730,13,0xBCD7E9),20,384);
    }
    private function arenaCoins():void {
        var dm:Object=manager("BMDataManager"),balance:Number=LocalArenaEconomy.adminBalance(dm);
        put(label("Монеты арены",0,0,340,19,0xFFD166),20,56);
        put(label("Баланс: "+(isFinite(balance)?String(balance):"недоступно"),0,0,420,17,0xFFFFFF),370,58);
        put(label("Добавить",0,0,110,15,0x8BE9A8),20,103);
        put(label("Убрать",0,0,110,15,0xFF6B6B),20,154);
        var amounts:Array=[10,100,1000,10000];
        for(var i:int=0;i<amounts.length;i++){
            put(arenaCoinButton(int(amounts[i])),135+i*162,91);
            put(arenaCoinButton(-int(amounts[i])),135+i*162,143);
        }
        put(label("Ранг",0,0,125,17,0x80C6F2),20,207);
        var presets:Array=[25,15,5,1];
        for(var iRank:int=0;iRank<presets.length;iRank++)put(rankButton(int(presets[iRank])),20+iRank*111,237);
        put(btn("Ранг лучше",146,40,0x23588C,function():void{changeLocalRank(-1);}),472,237);
        put(btn("Ранг ниже",146,40,0x23588C,function():void{changeLocalRank(1);}),627,237);
        put(btn("Мехи друзей",250,42,0x23588C,openGhostViaArena),20,304);
        put(btn("Формат топ-рангов 1/2/3",280,42,0x23588C,function():void {
            var dm:Object=localOutsideBattle(),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            var current:int=LocalArena.localTopFormat(dm),next:int=current==3?2:current==2?1:3;
            if(!LocalArena.setLocalTopFormat(dm,next))throw Error("Формат недоступен.");
            if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER))LocalArena.enter(sm.screenMultiPlayerLadder);
            say("Локальный формат топ-рангов: "+next+" VS "+next);
        }),280,304);
        var manualFormat:int=LocalArena.adminFormat(dm);
        put(label("Лок. тест:",0,0,111,15,0xFFD166),20,359);
        for(var mode:int=0;mode<=3;mode++)put(adminFormatButton(mode,manualFormat),135+mode*162,348);
        put(label(manualFormat?"Ручной режим: обычные местные звёзды и награды. После перезапуска AUTO.":"AUTO: обычный формат по рангу/сезону. Ручной выбор только локально.",0,0,760,13,0xBCD7E9),20,399);
        if(manualFormat)put(label("Активный формат: "+manualFormat+" VS "+manualFormat,0,0,200,13,0xFFD166),567,317);
    }
    private function adminFormatButton(mode:int,activeMode:int):Sprite {
        return btn(mode?mode+" VS "+mode:"AUTO",150,38,mode==activeMode?0x176EBB:0x183648,function():void{
            var dm:Object=localOutsideBattle(),sm:Object=manager("BMScreensManager"),C:Object=getDefinitionByName(PKG+"BMScreensManager");
            if(mode&&LocalArena.firstUnavailable(dm,mode)>0)
                throw Error("Сначала подготовь "+mode+" доступных меха.");
            if(!LocalArena.setAdminFormat(dm,mode))throw Error("Режим недоступен.");
            if(sm.isScreenOpened(C.SCR_MULTIPLAYER_LADDER))LocalArena.enter(sm.screenMultiPlayerLadder);
            draw();
            say(mode?"Ручной местный режим "+mode+" VS "+mode+"; обычные звёзды и награды.":"AUTO восстановлен.");
        });
    }
    private function campaignStoryID():int {return [0,1,3][campaignStory];}
    private function campaignSlots(dm:Object,story:int):Array {
        var missions:Object=dm.singlePlayerM.getMissionsDB(story),slots:Array=[];
        if(missions)for(var j:int=0;j<missions.length;j++){
            var loc:Object=missions[j];
            if(loc&&int(loc.type)==1&&int(loc.subType)!=3)slots.push(j);
        }
        return slots;
    }
    private function campaignChoice(i:int,isMode:Boolean):Sprite {
        var name:String=isMode?["Normal","Hard","Insane"][i]:(i+1)+" VS "+(i+1);
        return btn(name,240,40,(isMode?campaignMode:campaignStory)==i?0x176EBB:0x183648,function():void{
            if(isMode)campaignMode=i;else{campaignStory=i;campaignIndex=0;}
            draw();
        });
    }
    private function campaignSettings():void {
        var dm:Object=manager("BMDataManager"),p:Object=dm.myProfile;
        if(!p){put(label("Локальный профиль ещё не готов.",0,0,750,17),20,64);return;}
        var story:int=campaignStoryID(),slots:Array=campaignSlots(dm,story);
        campaignIndex=Math.max(0,Math.min(campaignIndex,slots.length-1));
        put(label("КАМПАНИЯ • Обычные миссии",0,0,760,20,0x80C6F2),20,56);
        put(label("Формат",0,0,760,14),20,86);
        for(var k:int=0;k<3;k++)put(campaignChoice(k,false),20+k*260,108);
        put(label("Сложность",0,0,760,14),20,160);
        for(k=0;k<3;k++)put(campaignChoice(k,true),20+k*260,182);
        if(!slots.length){put(label("Миссии этой кампании не загружены.",0,0,760,16),20,246);return;}
        var slot:int=slots[campaignIndex],loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot);
        var pending:Object=LocalCampaignResume.pending(dm);
        var hasSave:Boolean=p.missionID>0&&p.mission_layout!=null;
        var gate:int=dm.singlePlayerM.getMissionStartState(story,slot,campaignMode);
        var blocked:Boolean=hasSave||pending!=null||dm.singlePlayerM.isStoryLocked(story)||dm.singlePlayerM.isChapterLocked(story,loc.chapterID)||gate!=0;
        var reason:String=hasSave||pending!=null?"Сначала закончи или покинь сохранённую миссию.":blocked?"Закрыто родной прогрессией.":"Доступно по родной прогрессии.";
        var title:String="Глава "+loc.chapterID+" • миссия "+loc.displayNumber+" • "+(loc.name?String(loc.name):"");
        put(btn("◀",68,42,0x183648,function():void{campaignIndex=Math.max(0,campaignIndex-1);draw();}),20,238);
        put(label((campaignIndex+1)+"/"+slots.length+"  "+title,0,0,595,17,0xFFD166),100,247);
        put(btn("▶",68,42,0x183648,function():void{campaignIndex=Math.min(slots.length-1,campaignIndex+1);draw();}),712,238);
        put(label(reason,0,0,760,16,blocked?0xFFB32E:0x8BE9A8),20,296);
        put(btn("Открыть выбранную миссию",350,50,blocked?0x32404A:0x206C56,openCampaignSelection),20,328);
        put(label("Откроется обычная карта и окно сложности.",0,0,760,14,0xBCD7E9),20,390);
        put(label("Без автозапуска, разблокировки, топлива, выдачи или изменения баланса.",0,0,760,13,0xBCD7E9),20,414);
    }
    private function openCampaignSelection():void {
        var dm:Object=localOutsideBattle(),p:Object=dm.myProfile,sm:Object=manager("BMScreensManager");
        if(Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())
            throw Error("Сначала закончи обучение.");
        if(LocalCampaignResume.pending(dm)!=null||(p.missionID>0&&p.mission_layout!=null))
            throw Error("Сначала закончи или покинь сохранённую миссию.");
        var story:int=campaignStoryID(),slots:Array=campaignSlots(dm,story);
        if(campaignIndex>=slots.length||campaignMode<0||campaignMode>2)throw Error("Миссия недоступна.");
        var slot:int=slots[campaignIndex],loc:Object=dm.singlePlayerM.getSpecificMissionDB(story,slot);
        if(!loc||dm.singlePlayerM.isStoryLocked(story)||dm.singlePlayerM.isChapterLocked(story,loc.chapterID)||
           dm.singlePlayerM.getMissionStartState(story,slot,campaignMode)!=0)throw Error("Миссия закрыта родной прогрессией.");
        var required:int=campaignStory+1;
        if(!dm.areMechsReadyForBattle(required))throw Error("Подготовь "+required+" доступных меха.");
        closePanel();
        // Native navigation selects the slot/difficulty, never starts a battle.
        sm.screenTransitionsManager.singlePlayerClicked(false,story,slot,campaignMode,false,true);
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
    private function setProfileLevel(level:int):int {
        var dm:Object=localOutsideBattle(),p:Object=dm.myProfile;
        if(level<p.level||level>LEVELS.length)throw Error("Нельзя уменьшить уровень.");
        // Same-level button remains a no-op, preserving partial earned XP.
        if(level==p.level)return 0;
        return LocalLevelRewards.adminSetLevel(dm,level,Number(LEVELS[level-1]));
    }
    private function finishProfileLevel(due:int):void {
        draw();
        say(due>0?"Уровень сохранён. Наград: "+due+". Вернись в меню для получения.":"Уровень сохранён. Новых наград нет.");
        try{var sm:Object=manager("BMScreensManager");if(sm.screenTopBar)sm.screenTopBar.refreshScreen(false,true);}
        catch(uiError:Error){trace("Admin level display",uiError.message);}
        // A floating panel may cover the normal level-up modal in the lobby.
        // Leave the settings panel with its instructions; it closes normally.
        if(due>0&&panelOrigin!="settings")closePanel();
    }
    private function addButton(key:String,v:Number):Sprite {
        return btn("+"+v,150,44,0x1F8A5B,function():void {
            var dm:Object=localOutsideBattle(),p:Object=dm.myProfile;
            if(key=="level"){finishProfileLevel(setProfileLevel(Math.min(LEVELS.length,p.level+v)));return;}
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
        var linesPerPage:int=7,pages:int=Math.max(1,Math.ceil(rows.length/linesPerPage));diagnosticPage=Math.max(0,Math.min(pages-1,diagnosticPage));
        for(var i:int=0;i<linesPerPage&&diagnosticPage*linesPerPage+i<rows.length;i++){
            var bar:Sprite=new Sprite();bar.graphics.beginFill(i%2?0x122B3B:0x183648);bar.graphics.drawRoundRect(0,0,760,39,5,5);bar.graphics.endFill();
            var row:TextField=label(String(rows[diagnosticPage*linesPerPage+i]),10,3,740,13,i<4?0xFFFFFF:0xBCD7E9);row.height=34;row.wordWrap=true;bar.addChild(row);put(bar,20,89+i*43);
        }
        put(btn("◀",45,32,0x183648,function():void{diagnosticPage=Math.max(0,diagnosticPage-1);draw();}),561,404);
        put(label(String(diagnosticPage+1)+" / "+pages,0,0,95,13,0xBCD7E9),620,410);
        put(btn("▶",45,32,0x183648,function():void{diagnosticPage=Math.min(pages-1,diagnosticPage+1);draw();}),735,404);
        say("Состояние локального профиля. Эти данные не подтверждают точное совпадение с оригиналом.");
    }
}
}
