package {
import flash.display.Sprite;
import flash.display.DisplayObjectContainer;
import flash.display.DisplayObject;
import flash.events.MouseEvent;
import flash.events.Event;
import flash.events.KeyboardEvent;
import flash.events.SoftKeyboardEvent;
import flash.desktop.Clipboard;
import flash.desktop.ClipboardFormats;
import flash.text.TextField;
import flash.text.TextFieldType;
import flash.text.TextFormat;
import flash.utils.getDefinitionByName;
import flash.utils.setTimeout;

// Offline clan roster for the owner and voluntarily imported friend ghosts.
// Original captured create cost and capacity, no live clan or network chat.
public class LocalClanPanel {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static const COST:uint=5000;
    private static const MAX_MEMBERS:int=24;
    private static var panel:Sprite;
    private static var owner:Object;
    private static var message:TextField;
    private static var picker:TextField;
    private static var index:int=-1;
    private static var page:int=0;
    private static var rewardWeek:int=-1;
    private static var returnToNative:Boolean=false;
    private static var previewName:String=null;
    private static var selectedMember:int=-1;
    private static var selectedCode:String=null;
    private static function data():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function label(s:String,x:int,y:int,w:int,h:int,size:int=16,color:uint=0xFFFFFF):TextField {
        var t:TextField=new TextField();t.defaultTextFormat=new TextFormat("_sans",size,color,true);
        t.text=s;t.x=x;t.y=y;t.width=w;t.height=h;t.wordWrap=true;t.mouseEnabled=false;return t;
    }
    private static function button(value:String,x:int,y:int,w:int,fn:Function):Sprite {
        var b:Sprite=new Sprite();b.graphics.lineStyle(2,0x4AB3ED);b.graphics.beginFill(0x075986);
        b.graphics.drawRoundRect(0,0,w,38,10);b.graphics.endFill();b.x=x;b.y=y;b.buttonMode=true;
        var t:TextField=label(value,0,7,w,25,15);
        t.defaultTextFormat=new TextFormat("_sans",15,0xFFFFFF,true,null,null,null,null,"center");t.text=value;
        b.addChild(t);b.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void {fn();});return b;
    }
    public static function validState(s:Object):Boolean {
        return s&&s.version===1&&s.members is Array&&s.members.length<MAX_MEMBERS&&
            s.name is String&&validName(String(s.name))&&typeof s.createdAt=="number"&&isFinite(Number(s.createdAt))&&
            Number(s.createdAt)>0&&Number(s.createdAt)<=8640000000000&&Math.floor(Number(s.createdAt))===Number(s.createdAt);
    }
    private static function state(dm:Object):Object {
        var s:Object=dm.guestSharedObject.data.mechLocalClan;
        return validState(s)?s:null;
    }
    private static function saved(dm:Object):Array {
        var arena:Object=dm.guestSharedObject.data.mechLocalArena;
        return arena&&arena.ghosts is Array?arena.ghosts:[];
    }
    private static function identity(row:Object):String {
        var parts:Array=[];
        for each(var p:Object in row.parts)parts.push(p.slot+"="+p.item+":"+p.color);
        parts.sort();return JSON.stringify([row.nick,row.weight,parts]);
    }
    public static function open(screen:Object):void {
        if(LocalArenaMatch.active||LocalArenaReplay.isPlaying()||screens().isBattleOpened()||!screen||!screen.parent||
            screen!==screens().screenMainMenu||Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return;
        var dm:Object=data();
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!dm.guestSharedObject||!dm.myProfile||dm.myProfile.clanID!==0)return;
        close();
        if(dm.guestSharedObject.data.hasOwnProperty("mechLocalClan")&&!state(dm)){
            screens().screenConfirmation.displayCustomMessage("Local clan data is invalid; preserved for recovery.");return;
        }
        owner=screen;page=0;index=-1;previewName=null;selectedMember=-1;selectedCode=null;
        if(!state(dm)){
            var sm:Object=screens();
            sm.addScreen("screenClanCreate");sm.screenClanCreate.refreshScreen();sm.screenClanCreate.txtInputName.maxChars=24;
            sm.screenClanCreate.txtInputName.text="Local Clan";
            releaseKeyboardOnDismiss(sm.screenClanCreate);
            var c:DisplayObjectContainer=sm.screenClanCreate as DisplayObjectContainer;
            var note:TextField=label("LOCAL CLAN • OFFLINE — saved friend ghosts only",65,78,670,32,17,0x33C9E6);
            note.name="localClanOfflineNotice";
            var old:DisplayObject=c.getChildByName(note.name);if(old)c.removeChild(old);
            c.addChild(note);
            return;
        }
        render();
    }
    public static function openFromNative(screen:Object,action:String):void {
        open(screen);
        if(owner===screen&&panel&&state(data())){
            returnToNative=true;
            if(action=="rewards"){rewardWeek=-1;renderRewards();}
            else render();
        }
    }
    // AIR on older Android may retain the native text popup after the soft
    // keyboard disappears. Clear stage focus on the original extension's
    // deactivate event as well as AIR's textfield event, then let the user
    // press the native green create button. Never create merely on typing.
    private static function releaseKeyboardOnDismiss(screen:Object):void {
        var field:TextField=screen.txtInputName as TextField, keyboard:Object;
        if(!field)return;
        function release(event:Event=null):void {
            setTimeout(function():void{if(field.stage&&field.stage.focus==field)field.stage.focus=null;},80);
        }
        function key(event:KeyboardEvent):void {if(event.keyCode==13)release(event);}
        field.addEventListener(SoftKeyboardEvent.SOFT_KEYBOARD_DEACTIVATE,release);
        field.addEventListener(KeyboardEvent.KEY_DOWN,key);
        try {
            keyboard=Object(getDefinitionByName("com.distriqt.extension.application.Application")).service.keyboard;
            keyboard.addEventListener(SoftKeyboardEvent.SOFT_KEYBOARD_DEACTIVATE,release);
        }catch(e:Error){}
        field.addEventListener(Event.REMOVED_FROM_STAGE,function(event:Event):void{
            field.removeEventListener(SoftKeyboardEvent.SOFT_KEYBOARD_DEACTIVATE,release);
            field.removeEventListener(KeyboardEvent.KEY_DOWN,key);
            if(keyboard)try {keyboard.removeEventListener(SoftKeyboardEvent.SOFT_KEYBOARD_DEACTIVATE,release);}catch(e:Error){}
        });
    }
    private static function render():void {
        previewName=null;
        if(panel&&panel.parent)panel.parent.removeChild(panel);
        panel=new Sprite();panel.graphics.beginFill(0,0.87);panel.graphics.drawRect(0,0,800,500);panel.graphics.endFill();
        var box:Sprite=new Sprite();box.graphics.lineStyle(3,0x1B9ED7);box.graphics.beginFill(0x0B2137);box.graphics.drawRoundRect(35,42,730,416,10);box.graphics.endFill();panel.addChild(box);
        var dm:Object=data(),s:Object=state(dm);
        panel.addChild(label("LOCAL CLAN  •  OFFLINE",55,54,680,38,22,0x33C9E6));
        panel.addChild(button("CLAN SHOP",550,49,185,function():void{LocalClanShopPreview.open(panel);}));
        panel.addChild(label("Private saved ghosts. No live members or server rewards; local milestones below.",55,88,690,34,15));
        if(!s){close();return;}else{
            panel.addChild(label(s.name+"   •   Members "+(s.members.length+1)+"/"+MAX_MEMBERS,60,125,680,32,20,0xF5D17A));
            panel.addChild(label("OWNER  •  YOU",60,160,255,25,16));
            panel.addChild(button("REMOVE GHOST",330,145,145,removeGhost));
            panel.addChild(button("WEEKLY REWARDS",490,145,250,function():void{rewardWeek=-1;renderRewards();}));
            var pages:int=Math.max(1,Math.ceil(s.members.length/5));page=Math.max(0,Math.min(pages-1,page));
            if(selectedMember<page*5||selectedMember>=Math.min(s.members.length,page*5+5)||String(s.members[selectedMember])!==selectedCode){
                selectedMember=-1;selectedCode=null;
            }
            for(var i:int=page*5;i<Math.min(s.members.length,page*5+5);i++){
                var member:Object,title:String;
                try{member=LocalArenaGhost.validate(dm,String(s.members[i]));title="GHOST  •  "+member.nick+"  •  "+member.weight+" kg";}
                catch(e:Error){title="Unavailable saved ghost (remove or preserve)";}
                panel.addChild(memberRow(title,i,String(s.members[i]),187+(i-page*5)*25));
            }
            panel.addChild(button("<",60,316,45,function():void{page--;selectedMember=-1;selectedCode=null;render();}));
            panel.addChild(label("Roster "+(page+1)+"/"+pages,120,326,167,25,15));
            panel.addChild(button(">",290,316,45,function():void{page++;selectedMember=-1;selectedCode=null;render();}));
            panel.addChild(button("<",360,316,45,function():void{pick(-1);}));
            picker=label("",410,325,273,27,15);panel.addChild(picker);
            panel.addChild(button(">",695,316,45,function():void{pick(1);}));
            refreshPicker();
            panel.addChild(button("ADD SAVED GHOST",360,363,245,addGhost));
            // Old AIR keyboards can retain focus. Let the owner choose any
            // local name via explicit clipboard paste and a separate save.
            panel.addChild(button("PASTE NAME",60,363,135,pasteName));
            panel.addChild(button("SAVE NAME",205,363,135,saveName));
        }
        message=label("",60,408,512,37,14,0xD6E4EE);panel.addChild(message);
        panel.addChild(button(returnToNative?"BACK":"CLOSE",600,408,140,leave));
        (owner as DisplayObjectContainer).addChild(panel);
    }
    private static function memberRow(title:String,slot:int,code:String,y:int):Sprite {
        var row:Sprite=new Sprite();row.x=60;row.y=y;row.buttonMode=true;
        var chosen:Boolean=selectedMember==slot&&selectedCode===code;
        row.graphics.beginFill(chosen?0x185D7C:0x0B2137);row.graphics.drawRect(0,0,680,24);row.graphics.endFill();
        row.addChild(label((chosen?"> ":"  ")+title,5,0,670,24,16,chosen?0xF5D17A:0xFFFFFF));
        row.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void {
            event.stopImmediatePropagation();
            var d:Object=data(),c:Object=state(d);
            if(!c||slot>=c.members.length||String(c.members[slot])!==code)return;
            selectedMember=slot;selectedCode=code;render();
            if(message)message.text="Ghost selected. REMOVE GHOST only removes this roster copy.";
        });
        return row;
    }
    // Snapshot the exact roster reference; no wallet/inventory/ghost-library edits.
    // The local guest transaction is durable or restored as a unit.
    private static function persistRoster(dm:Object,s:Object,next:Array):void {
        if(!dm||!s||!next||next.length>=MAX_MEMBERS||!dm.myProfile||dm.myProfile.clanID!==0||
           dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||(dm.gameType!=1&&dm.gameType!=2)||LocalArenaMatch.active||
           LocalArenaReplay.isPlaying()||screens().isBattleOpened()||state(dm)!==s)throw Error("Local roster unavailable");
        var root:Object=dm.guestSharedObject.data,old:Array=s.members;
        try{
            s.members=next;dm.saveGuestData("local clan roster");
            if(dm.guestSharedObject.flush()!="flushed"||root.mechLocalClan!==s||JSON.stringify(root.mechLocalClan.members)!==JSON.stringify(next))throw Error("Clan storage unavailable");
        }catch(e:Error){
            s.members=old;
            try{dm.saveGuestData("local clan roster rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
    }
    private static function removeGhost():void {
        var dm:Object=data(),s:Object=state(dm);
        if(!s||selectedMember<0||selectedMember>=s.members.length||selectedCode===null||String(s.members[selectedMember])!==selectedCode){
            if(message)message.text="Select a member row first.";return;
        }
        try{
            var next:Array=s.members.concat();next.splice(selectedMember,1);persistRoster(dm,s,next);
            selectedMember=-1;selectedCode=null;render();
            if(message)message.text="Ghost removed from clan. Saved build remains in Arena.";
        }catch(e:Error){if(message)message.text=e.message;}
    }
    private static function renderRewards(notice:String=""):void {
        if(!panel||!owner)return;
        if(panel.parent)panel.parent.removeChild(panel);
        panel=new Sprite();panel.graphics.beginFill(0,0.87);panel.graphics.drawRect(0,0,800,500);panel.graphics.endFill();
        var box:Sprite=new Sprite();box.graphics.lineStyle(3,0x1B9ED7);box.graphics.beginFill(0x0B2137);box.graphics.drawRoundRect(35,42,730,416,10);box.graphics.endFill();panel.addChild(box);
        var dm:Object=data(),weeks:Array;
        panel.addChild(label("LOCAL CLAN  •  WEEKLY REWARDS",55,54,680,36,22,0x33C9E6));
        panel.addChild(label("Your ranked victories only. Friend ghosts do not contribute.",55,87,690,26,15));
        try {
            weeks=LocalClanRewards.weeks(dm);
            if(!weeks.length)throw Error("No local clan");
            if(rewardWeek<0)rewardWeek=weeks.length-1;
            rewardWeek=Math.max(0,Math.min(weeks.length-1,rewardWeek));
            var w:Object=weeks[rewardWeek],date:Date=new Date(Number(w.start));
            var stamp:String=date.getUTCFullYear()+"-"+(date.getUTCMonth()+1)+"-"+date.getUTCDate();
            panel.addChild(button("<",56,115,45,function():void{rewardWeek=Math.max(0,rewardWeek-1);renderRewards();}));
            panel.addChild(label(stamp+" UTC  •  "+LocalClanRewards.battleLabel(w)+"  •  "+(rewardWeek+1)+"/"+weeks.length,112,123,559,26,17,0xF5D17A));
            panel.addChild(button(">",690,115,45,function():void{rewardWeek++;renderRewards();}));
            for(var i:int=0;i<9;i++){
                var r:Array=LocalClanRewards.rule(i),y:int=158+i*24;
                var reached:Boolean=Number(w.wins)>=Number(r[0]),claimed:Boolean=w.claimed.indexOf(i)>=0;
                panel.addChild(label(r[0]+" wins  •  "+r[3],60,y,420,24,15,reached?0xFFFFFF:0x8195A6));
                if(claimed)panel.addChild(label("CLAIMED",535,y,185,24,15,0x65DA93));
                else if(r[1]=="box")panel.addChild(label(reached?"PENDING (unverified)":"Reference box",480,y,245,24,14,0xE2B370));
                else if(reached){
                    var b:Sprite=button("CLAIM",572,y-1,151,claimAction(Number(w.start),i));b.height=24;panel.addChild(b);
                }else panel.addChild(label(Math.max(0,Number(r[0])-Number(w.wins))+" to go",535,y,185,24,15,0x8195A6));
            }
        }catch(e:Error){notice=e.message;}
        panel.addChild(label(notice?notice:"Local rewards only. Box contents are not yet verified.",55,385,686,28,14,0xE2B370));
        panel.addChild(button("ROSTER",60,416,180,render));panel.addChild(button(returnToNative?"BACK":"CLOSE",600,416,140,leave));
        (owner as DisplayObjectContainer).addChild(panel);
    }
    private static function claimAction(start:Number,index:int):Function {
        return function():void {
            var note:String;
            try{LocalClanRewards.claim(data(),start,index);note="Reward saved.";}catch(e:Error){note=e.message;}
            renderRewards(note);
            try{if(screens().screenTopBar)screens().screenTopBar.refreshScreen(false,true);}catch(ui:Error){}
        };
    }
    public static function createNative(screen:Object):void {
        var dm:Object=data(),root:Object=dm.guestSharedObject.data,p:Object=dm.myProfile,sm:Object=screens();
        if(dm.player1PlayerID!=dm.LOCAL_PLAYER_ID||!owner||!owner.parent||owner!==sm.screenMainMenu||
            screen!==sm.screenClanCreate||!dm.myProfile||dm.myProfile.clanID!==0||LocalArenaMatch.active||
            LocalArenaReplay.isPlaying()||sm.isBattleOpened()||root.hasOwnProperty("mechLocalClan"))return;
        var name:String=String(screen.txtInputName.text).replace(/^\s+|\s+$/g,"");
        if(name.length<3||name.length>24||/[\x00-\x1f<>&]/.test(name)){sm.screenConfirmation.displayCustomMessage("Enter a valid clan name (3–24 characters).");return;}
        if(p.gold<COST){sm.screenConfirmation.displayCustomMessage("Not enough gold.");return;}
        var old:Number=p.gold,priorRewards:*=LocalClanRewards.backup(dm),createdNow:Number=new Date().time;
        if(priorRewards!==undefined&&priorRewards!==null){sm.screenConfirmation.displayCustomMessage("Previous clan reward data preserved; recovery required before creating a new clan.");return;}
        try{
            p.gold-=COST;root.mechLocalClan={version:1,name:name,createdAt:Math.floor(createdNow/1000),members:[]};
            root.mechLocalClanRewards=LocalClanRewards.newLedger(Number(root.mechLocalClan.createdAt),createdNow);
            dm.saveGuestData("local clan create");
            if(dm.guestSharedObject.flush()!="flushed"||root.profile.gold!=p.gold||!root.mechLocalClanRewards)throw Error("Clan storage unavailable");
        }catch(e:Error){
            p.gold=old;delete root.mechLocalClan;LocalClanRewards.restore(dm,priorRewards);
            try{dm.saveGuestData("local clan rollback");dm.guestSharedObject.flush();}catch(rollback:Error){}
            sm.screenConfirmation.displayCustomMessage(e.message);return;
        }
        if(sm.stagePointer)sm.stagePointer.focus=null;
        screen.backClicked();
        if(sm.screenTopBar)sm.screenTopBar.refreshScreen(false,true);
        var view:Object=owner;
        if(LocalClanNativeShell.open(view)){close();return;}
        render();message.text="Local clan created for 5,000 gold.";
    }
    private static function pick(delta:int):void {
        var rows:Array=saved(data());
        if(!rows.length){message.text="Import a friend ghost in Arena first.";return;}
        index=(index<0?(delta>0?0:rows.length-1):(index+delta+rows.length)%rows.length);
        refreshPicker();
    }
    private static function refreshPicker():void {
        if(!picker)return;
        var dm:Object=data(),rows:Array=saved(dm);
        picker.text="Saved ghosts  "+(index>=0?index+1:"–")+"/"+rows.length;
        if(index>=0&&index<rows.length)try{var r:Object=LocalArenaGhost.validate(dm,String(rows[index]));picker.text=r.nick+" • "+r.weight+" kg";}catch(e:Error){}
    }
    private static function addGhost():void {
        var dm:Object=data(),s:Object=state(dm),rows:Array=saved(dm);
        if(!s||index<0||index>=rows.length){message.text="Select a saved ghost first.";return;}
        if(s.members.length>=MAX_MEMBERS-1){message.text="Local clan full.";return;}
        try{
            var member:Object=LocalArenaGhost.validate(dm,String(rows[index])),key:String=identity(member);
            for each(var old:String in s.members)try{if(identity(LocalArenaGhost.validate(dm,old))==key){message.text="Already in local clan.";return;}}catch(e:Error){}
            var next:Array=s.members.concat();next.push(JSON.stringify(member));persistRoster(dm,s,next);
            render();message.text="Added "+member.nick+" as an offline ghost.";
        }catch(err:Error){message.text=err.message;}
    }
    private static function validName(name:String):Boolean {
        return name.length>=3&&name.length<=24&&!/[\x00-\x1f<>&]/.test(name);
    }
    private static function pasteName():void {
        previewName=null;
        try {
            var value:* = Clipboard.generalClipboard.getData(ClipboardFormats.TEXT_FORMAT);
            if(!(value is String))throw Error("Copy a clan name from another app first.");
            var name:String=String(value).replace(/^\s+|\s+$/g,"");
            if(!validName(name))throw Error("Copy a valid 3–24 character clan name.");
            previewName=name;message.text="New local name: "+name+". Tap SAVE NAME.";
        }catch(e:Error){message.text=e.message;}
    }
    private static function saveName():void {
        var dm:Object=data(),s:Object=state(dm);
        if(!s||!previewName||!validName(previewName)){message.text="Use PASTE NAME first.";return;}
        var old:String=String(s.name),name:String=previewName;
        if(old==name){previewName=null;message.text="Name is already saved.";return;}
        try {
            s.name=name;dm.saveGuestData("local clan rename");
            if(dm.guestSharedObject.flush()!="flushed")throw Error("Clan storage unavailable");
            previewName=null;render();message.text="Local clan name saved. No gold spent.";
        }catch(e:Error){s.name=old;dm.saveGuestData("local clan rename rollback");message.text=e.message;}
    }
    private static function leave():void {
        var view:Object=owner,back:Boolean=returnToNative;
        close();
        if(back&&view&&view.parent)LocalClanNativeShell.open(view);
    }
    private static function close():void {if(panel&&panel.parent)panel.parent.removeChild(panel);panel=null;owner=null;message=null;picker=null;previewName=null;returnToNative=false;selectedMember=-1;selectedCode=null;}
}
}
