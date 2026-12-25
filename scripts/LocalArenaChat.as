package {
import flash.utils.getDefinitionByName;

// Native chat screen, offline preview. No simulated humans, fabricated live
// count, online lookup, real messages or server login. The private server will
// supply these features later; this keeps the original screen and navigation.
public class LocalArenaChat {
    private static const PKG:String="net.battleMechsMulti.managers.";
    private static var ladder:Object,oldLaunch:String,addedTop:Boolean=false,opening:Boolean=false;
    private static function data():Object{return Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();}
    private static function screens():Object{return Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();}
    private static function guest(dm:Object):Boolean{return dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.myProfile&&!LocalArenaMatch.active&&!LocalArenaReplay.isPlaying();}
    public static function open(screen:Object):void {
        var dm:Object=data(),sm:Object=screens();
        if(!guest(dm)||opening||ladder||!screen||screen!==sm.screenMultiPlayerLadder)return;
        ladder=screen;opening=true;oldLaunch=String(dm.battleLaunchScreen);
        try {
            // The mobile router prioritizes an opened Ladder over Chat even if hidden.
            sm.removeScreen("screenMultiPlayerLadder");
            dm.chatData.initialize(); // original local channel metadata, no enterChat
            if(!sm.isScreenOpened("screenTopBar")){
                sm.addScreen("screenTopBar");addedTop=true;sm.screenTopBar.refreshScreen(false,false);
            }
            sm.addScreen("screenMultiPlayerChat");
            sm.screenMultiPlayerChat.refreshScreen(false);
            decorate(sm.screenMultiPlayerChat);
        }catch(e:Error){close();sm.screenConfirmation.displayCustomMessage("Offline chat preview unavailable.");trace("Local chat preview",e.message);}
        finally {opening=false;}
    }
    public static function decorate(screen:Object):void {
        if(!ladder||!screen)return;
        var dm:Object=data(),sm:Object=screens(),chat:Object=screen.chatInterface;
        try {
            screen.txtPlayersInLobby.text="Offline - no server";
            screen.txtBattleInvitationsStatus.text="Battle invitations offline";
            screen.btnBattleInvitationsEnabled.visible=false;
            screen.btnBattleInvitationsDisabled.visible=true;
            screen.btnBattleInvitationsDisabled.disableMe();screen.btnBattleInvitationsEnabled.disableMe();
            screen.mcSandClock.gotoAndStop("animOff");
            chat.txtChatInput.text="";chat.txtChatInput.type="dynamic";chat.txtChatInput.selectable=false;chat.txtChatInput.needsSoftKeyboard=false;
            chat.disableAllButtons();chat.txtChatHistory.htmlText="<FONT COLOR='#E0AE00'>Offline mode. Chat and players will be available on the private server.</FONT>";
            if(dm.runAsMobile){
                sm.createMultipleTextsBitmap("menuMultiPlayerChat_txtPlayersInLobby",[screen.txtPlayersInLobby],"",screen);
                sm.createMultipleTextsBitmap("menuMultiPlayerChat_battleInvitationsStatus",[screen.txtBattleInvitationsStatus],"",screen);
                sm.createTextBitmap("txtChatHistory",chat.txtChatHistory," ",chat.mcTextBitmapHolder);
            }
        }catch(e:Error){trace("Local chat decorator",e.message);}
    }
    public static function frame(screen:Object):void {
        if(!ladder||!screen)return;
        // Retain original channel-dropdown scrolling without its online frame
        // poll or the chat input focus/enable loop.
        try{screen.channelsList.onEnterFrameTrigger();screen.channelsVisibleOnLastFrame=screen.channelsList.visible;}catch(e:Error){}
    }
    public static function unavailable():void {try {screens().screenConfirmation.displayCustomMessage("Private server not connected.");}catch(e:Error){}}
    public static function close():void {
        if(!ladder)return;
        var sm:Object=screens(),dm:Object=data();ladder=null;
        try{if(sm.isScreenOpened("screenMultiPlayerChat"))sm.screenMultiPlayerChat.removeMe();}
        catch(e:Error){try{sm.removeScreen("screenMultiPlayerChat");}catch(ignored:Error){}}
        finally{
            if(addedTop){try{sm.removeScreen("screenTopBar");}catch(topError:Error){}addedTop=false;}
            dm.battleLaunchScreen=oldLaunch;
            if(!sm.isScreenOpened("screenMultiPlayerLadder")){
                sm.addScreen("screenMultiPlayerLadder");sm.screenMultiPlayerLadder.refreshScreen(false);
            }
        }
    }
}
}
