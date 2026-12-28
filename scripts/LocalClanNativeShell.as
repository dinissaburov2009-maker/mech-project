package {
import flash.utils.getDefinitionByName;
import flash.display.DisplayObject;
import flash.display.DisplayObjectContainer;
import flash.display.Sprite;
import flash.display.Stage;
import flash.events.Event;
import flash.events.MouseEvent;
import flash.geom.Rectangle;
import flash.text.TextField;
import flash.text.TextFormat;
public class LocalClanNativeShell {
 public static const ENABLED:Boolean=false;
 private static const PKG:String="net.battleMechsMulti.managers.";
 private static const SCREEN:String="net.battleMechsMulti.screens.clan.";
 private static var pane:Sprite,tabHost:Sprite,owner:Object,menu:Object,active:Object,stageRef:Stage;
 private static var prevInteractive:Boolean,selected:int,page:int;
 private static function dm():Object {return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
 private static function sm():Object {return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
 private static function make(n:String):Object {var C:Class=getDefinitionByName(n) as Class;return new C();}
 private static function lang(k:String):String {return String(Object(getDefinitionByName(PKG+"BMLanguageManager")).getInstance().getText(k));}
 private static function clan():Object {
  var d:Object=dm(),c:Object=d&&d.guestSharedObject?d.guestSharedObject.data.mechLocalClan:null;
  if(!ENABLED||!d||!d.myProfile||d.player1PlayerID!==d.LOCAL_PLAYER_ID||(d.gameType!==1&&d.gameType!==2)||d.myProfile.clanID!==0||!LocalClanPanel.validState(c))return null;
  return c;
 }
 private static function note(t:String):void {sm().screenConfirmation.displayCustomMessage(t);}
 private static function field(o:Object,name:String,value:String):void {var f:TextField=o[name] as TextField;if(!f)throw Error("Missing native clan field "+name);f.text=value;}
 private static function hide(o:Object,name:String):void {var d:DisplayObject=o[name] as DisplayObject;if(d)d.visible=false;}
 private static function caption(text:String,x:Number,y:Number,w:Number,h:Number,size:Number=18):TextField {
  var f:TextField=new TextField();f.defaultTextFormat=new TextFormat("_sans",size,0xF5D17A,true,null,null,null,null,"center");f.text=text;f.wordWrap=true;f.mouseEnabled=false;f.x=x;f.y=y;f.width=w;f.height=h;return f;
 }
 public static function open(view:Object):Boolean {
  try {
   if(!ENABLED||!clan()||!view||!view.parent||view!==sm().screenMainMenu||LocalArenaMatch.active||LocalArenaReplay.isPlaying()||sm().isBattleOpened()||Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive())return false;
   close();owner=view;prevInteractive=view.isInteractive;owner.isInteractive=false;selected=1;page=0;
   pane=new Sprite();pane.graphics.beginFill(0,0.93);pane.graphics.drawRect(0,0,800,500);pane.graphics.endFill();pane.addEventListener(Event.REMOVED_FROM_STAGE,removed);
   menu=make(SCREEN+"BMScreenClanMenu");pane.addChild(menu as DisplayObject);tabHost=new Sprite();pane.addChild(tabHost);
   (owner as DisplayObjectContainer).addChild(pane);stageRef=pane.stage;stageRef.addEventListener(MouseEvent.CLICK,input,true,10000);
   stageRef.addEventListener(MouseEvent.MOUSE_DOWN,blockPointer,true,10000);
   stageRef.addEventListener(MouseEvent.MOUSE_UP,blockPointer,true,10000);
   pane.addEventListener(MouseEvent.CLICK,swallow);
   menu.mcTabs.visible=false;menu.mcTabs5.visible=true;hide(menu,"mcClanWarAttacksCounter");hide(menu,"mcClanWarJoinBadge");
   for(var i:int=1;i<=5;i++){if(i<=4)menu["mcTab"+i+"HitArea"].visible=false;menu["mcTabB"+i+"HitArea"].visible=true;}
   var labels:Array=[lang("multiplayerLadder_chat"),lang("rankingList_members"),lang("clanBoss_title"),lang("clan_warCaps"),lang("packages_title")];
   for(i=1;i<=5;i++)for(var j:int=1;j<=5;j++)field(menu.mcTabs5["mcTab"+i+"Selected"],"txtTab"+j,labels[j-1]);
   render();return true;
  }catch(e:Error){close();trace("Native local clan preview unavailable",e.message);}
  return false;
 }
 private static function swallow(e:MouseEvent):void {e.stopImmediatePropagation();}
 private static function blockPointer(e:MouseEvent):void {
  if(!pane||!pane.parent||owner!==sm().screenMainMenu)return;
  var d:DisplayObject=e.target as DisplayObject;
  if(d&&(d===pane||pane.contains(d)))e.stopImmediatePropagation();
 }
 private static function removed(e:Event):void {if(e.target===pane)close();}
 private static function close():Object {
  var v:Object=owner,p:Sprite=pane;pane=null;owner=null;menu=null;active=null;tabHost=null;
  if(stageRef){stageRef.removeEventListener(MouseEvent.CLICK,input,true);stageRef.removeEventListener(MouseEvent.MOUSE_DOWN,blockPointer,true);stageRef.removeEventListener(MouseEvent.MOUSE_UP,blockPointer,true);}stageRef=null;
  if(v)v.isInteractive=prevInteractive;
  if(p&&p.parent)p.parent.removeChild(p);return v;
 }
 private static function hit(o:Object,e:MouseEvent):Boolean {var a:DisplayObject=o as DisplayObject;return a&&a.visible&&a.stage===stageRef&&a.getBounds(stageRef).contains(e.stageX,e.stageY);}
 private static function input(e:MouseEvent):void {
  try {
   if(!pane||!pane.parent||owner!==sm().screenMainMenu||sm().isBattleOpened()||sm().isScreenOpened("screenConfirmation")||sm().screenBlack.isActive())return;
   if(pane.getChildByName("offlineClanShopReference"))return;
   if(hit(menu.btnClose,e)){e.stopImmediatePropagation();close();return;}
   for(var i:int=1;i<=5;i++)if(hit(menu["mcTabB"+i+"HitArea"],e)){e.stopImmediatePropagation();if(i!=selected||i==5){selected=i;page=0;render();}return;}
   if(selected==1&&active){
    if(hit(active.btnSettings,e)){e.stopImmediatePropagation();legacy("settings");return;}
    if(hit(active.btnClaimRewards,e)){e.stopImmediatePropagation();legacy("rewards");return;}
    if(hit(active.btnClanRankingList,e)){e.stopImmediatePropagation();note("Global clan rankings unavailable offline.");return;}
   }
   if(selected==3&&active&&LocalTitanCombatBridge.ENABLED&&hit(active.btnBattle,e)){
    e.stopImmediatePropagation();var titanView:Object=close();LocalTitanCombatBridge.launch(titanView);return;
   }
  }catch(err:Error){var v:Object=close();if(v&&v.parent)LocalClanPanel.open(v);}
 }
 private static function legacy(action:String):void {var v:Object=close();if(v&&v.parent)LocalClanPanel.openFromNative(v,action);}
 private static function render():void {
  for(var i:int=1;i<=5;i++)menu.mcTabs5["mcTab"+i+"Selected"].visible=i==selected;
  while(tabHost.numChildren)tabHost.removeChildAt(tabHost.numChildren-1);active=null;
  if(selected==1){overview();return;}
  if(selected==2){members();return;}
  if(selected==5){active=make("BMScreenClanShop");tabHost.addChild(active as DisplayObject);tabHost.addChild(caption("Offline reference only. Purchases unavailable.",65,200,670,85));LocalClanShopPreview.open(pane);return;}
  if(selected==3){titan();return;}
  tabHost.addChild(caption("Clan War requires live authenticated members. Offline unavailable.",65,210,670,85));
 }
 // Read-only native Titan artwork, with the existing local campaign-ticket
 // ledger. No boss initialization, battle attempt, leaderboard or reward.
 private static function titan():void {
  var d:Object=dm(),clock:Object=LocalTitanTicketBridge.clockAt(Math.floor(new Date().time/1000));
  active=make("BMScreenClanBoss");tabHost.addChild(active as DisplayObject);
  for each(var name:String in ["mcFingerWheeling","mcTileListHolder","mcSizer_tileList","getBattle","getTickets","mcBossLevel","mcBossThumb","mcTimer","bossHPBar","btnGetTickets","btnBattle","mcInactiveBlock"])hide(active,name);
  field(active,"txtBossName","LOCAL TITAN");
  field(active,"txtTickets",String(LocalTitanTicketBridge.balance(d))+" / "+String(LocalTitanTicketLedger.REQUIRED)+" local tickets");
  field(active,"txtBossHP","");
  field(active,"txtTimerTitle",!clock?"Local cycle unavailable":clock.phase===3?"Local cycle inactive":"Local cycle day "+(clock.phase+1)+" / 3");
  var v:Object=LocalTitanCombatBridge.preview(d);
  if(v){
   field(active,"txtBossName",v.boss.name);
   field(active,"txtBossHP",String(v.hp)+" / "+String(v.boss.HP));
   active.mcBossLevel.gotoAndStop(v.boss.level);active.mcBossLevel.visible=true;
   active.mcBossThumb.initialize_avatarThumb(v.boss.battleAvatar);active.mcBossThumb.visible=true;
   active.bossHPBar.initialize("yellow");active.bossHPBar.addSeparateorLines(5);
   active.bossHPBar.setFill(v.hp/v.boss.HP,false);active.bossHPBar.visible=true;
   active.btnBattle.visible=v.available;
   tabHost.addChild(caption("LOCAL • Attempts "+v.used+" / 3 • No prizes",65,240,670,40));
   return;
  }
  tabHost.addChild(caption("Campaign victories earn local tickets. Titan battles and prizes are not activated in this build.",65,240,670,85));
 }
 private static function safeWeeks(d:Object):Array {try{return LocalClanRewards.weeks(d);}catch(e:Error){}return [];}
 private static function overview():void {
  var d:Object=dm(),c:Object=clan(),weeks:Array=safeWeeks(d),current:Number=LocalClanRewards.startAt(new Date().time),wins:int=-1;
  for each(var w:Object in weeks)if(Number(w.start)===current)wins=int(w.wins);
  active=make(SCREEN+"BMScreenClanChat");tabHost.addChild(active as DisplayObject);
  field(active,"txtTitle",String(c.name)+" • OFFLINE");field(active,"txtMembers",(1+c.members.length)+" / 24");field(active,"txtArenaPoints","—");
  field(active,"txtWinsValue",wins<0?"Weekly wins unavailable":"Weekly wins: "+wins);
  hide(active,"mcReward");hide(active,"mcRewardsCounter");hide(active,"mcMedalsHolder");hide(active,"mcTooltipMedals");hide(active,"mcSizer_rank");hide(active,"mcSizer_flag");
  active.btnSettings.visible=true;active.btnClaimRewards.visible=true;active.btnClanRankingList.visible=true;
  if(wins>=0){
   var prior:int=0,next:int=20000,j:int,r:Array;for(j=0;j<9;j++){r=LocalClanRewards.rule(j);next=int(r[0]);if(wins<next)break;prior=next;}
   field(active,"txtWinsValue",wins+" / "+next+" weekly wins");
   active.winsBar.initialize("blue");active.winsBar.addSeparateorLines(4);
   active.winsBar.setFill(next===prior?1:Math.max(0,Math.min(1,(wins-prior)/(next-prior))),false);
   if(j<9)nextReward(d,j,r);
  }else active.winsBar.visible=false;
  // A badge counts only manually claimable known milestones, including
  // older eligible weeks. Unknown boxes are still reachable in ledger,
  // but cannot be mistaken for claimable native reward packages.
  var count:int=0;
  for each(w in weeks)for(j=0;j<9;j++){r=LocalClanRewards.rule(j);if(r[1]!="box"&&Number(w.wins)>=Number(r[0])&&w.claimed.indexOf(j)<0)count++;}
  if(count>0){active.mcRewardsCounter.text=String(count);active.mcRewardsCounter.visible=true;}
  var chat:DisplayObject=active.chatInterface as DisplayObject;if(chat){var rct:Rectangle=chat.getBounds(tabHost);chat.visible=false;tabHost.addChild(caption("Local clan only. Live chat is unavailable offline.",rct.x+5,rct.y+5,rct.width-10,70));}
 }
 // Read-only native MissionReward preview from the exact authored
 // clan reward metadata. Never synthesize item assets or grant currency.
 private static function nextReward(d:Object,index:int,r:Array):void {
  try {
   if(!d.clanRewards||d.clanRewards.length!==9)return;
   var nativeRow:Object=d.clanRewards[index];if(!nativeRow||Number(nativeRow.winsRequired)!==Number(r[0]))return;
   var reward:Object=nativeRow.rewardData,kind:String=String(r[1]),amount:int=int(r[2]);
   if(!reward)return;
   if(kind=="gold"||kind=="tokens"){
    if(Number(reward[kind])!==amount)return;
    active.mcReward.setIconByType(kind);active.mcReward.text=String(amount);
   }else if(kind=="box"){
    if(!reward.hasBoxes||!reward.boxes||reward.boxes.length!==1||Number(reward.boxes[0])!==amount)return;
    active.mcReward.setIconByType("boxes");active.mcReward.text="";
   }else if(kind=="item"){
    if(!reward.hasItems||!reward.items||reward.items.length!==1||Number(reward.items[0].itemID)!==amount)return;
    active.mcReward.setIconByType("items",reward.items);active.mcReward.text="x 1";
   }else return;
   active.mcReward.visible=true;
  }catch(e:Error){active.mcReward.visible=false;}
 }
 private static function members():void {
  var d:Object=dm(),c:Object=clan(),rows:Array=[{level:String(d.myProfile.level),name:String(d.myProfile.playerName)+" • YOU",build:"—",wins:"—",status:"LOCAL OWNER"}];
  var now:Number=LocalClanRewards.startAt(new Date().time);for each(var w:Object in safeWeeks(d))if(Number(w.start)===now)rows[0].wins=String(w.wins);
  for each(var code:* in c.members){try{var g:Object=LocalArenaGhost.validate(d,String(code));rows.push({level:"—",name:g.nick,build:g.weight+" kg",wins:"—",status:"SAVED GHOST"});}catch(e:Error){rows.push({level:"—",name:"Unavailable saved ghost",build:"—",wins:"—",status:"INVALID"});}}
  active=make(SCREEN+"BMScreenClanMembers");tabHost.addChild(active as DisplayObject);hide(active,"mcFingerWheeling");
  var holder:DisplayObjectContainer=active.mcButtonsHolder as DisplayObjectContainer,sizer:DisplayObject=active.mcSizer_tileList as DisplayObject;if(!holder||!sizer)throw Error("Native members list unavailable");
  var box:Rectangle=new Rectangle(sizer.x-(d.runAsMobile?4:0),sizer.y,0,0),header:Object=make(d.runAsMobile?"mcClanMemberHeader_mobile":"mcClanMemberHeader"),rh:int=d.runAsMobile?33:30,limit:int=d.runAsMobile?8:9;
  page=Math.max(0,Math.min(Math.ceil(rows.length/limit)-1,page));header.initialize("LEVEL","NAME","BUILD","WEEKLY WINS","STATUS");header.x=box.x;header.y=box.y;holder.addChild(header as DisplayObject);
  for(var i:int=page*limit;i<Math.min(rows.length,(page+1)*limit);i++){var v:Object=rows[i],row:Object=make("mcClanMemberRow");field(row,"txtLevel",v.level);field(row,"txtName",v.name);field(row,"txtArenaPoints",v.build);field(row,"txtWins",v.wins);field(row,"txtLastOnline",v.status);hide(row,"mcSizer_rank");hide(row,"mcSizer_flag");row.setBackground(i===0?"self":i%2?"regular1":"regular2");row.x=box.x;row.y=box.y+(i-page*limit+1)*rh;holder.addChild(row as DisplayObject);}
  var manage:TextField=caption("MANAGE LOCAL CLAN",450,426,275,32,17);manage.mouseEnabled=true;manage.selectable=false;manage.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void{e.stopImmediatePropagation();legacy("manage");});tabHost.addChild(manage);
  if(rows.length>limit){var prev:TextField=caption("<",75,426,60,30),next:TextField=caption(">",180,426,60,30);prev.mouseEnabled=next.mouseEnabled=true;prev.selectable=next.selectable=false;prev.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void{e.stopImmediatePropagation();if(page>0){page--;render();}});next.addEventListener(MouseEvent.CLICK,function(e:MouseEvent):void{e.stopImmediatePropagation();if((page+1)*limit<rows.length){page++;render();}});tabHost.addChild(prev);tabHost.addChild(next);tabHost.addChild(caption((page+1)+"/"+Math.ceil(rows.length/limit),135,426,45,30));}
 }
}
}
