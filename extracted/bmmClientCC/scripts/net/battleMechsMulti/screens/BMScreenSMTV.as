package net.battleMechsMulti.screens
{
   import flash.display.MovieClip;
   import flash.display.Sprite;
   import flash.events.MouseEvent;
   import flash.text.TextField;
   import net.battleMechsMulti.managers.BMDataManager;
   import net.battleMechsMulti.managers.BMScreensManager;
   import net.battleMechsMulti.mobiles.BMMechStructure;
   import net.battleMechsMulti.mobiles.BMMechView;
   import net.battleMechsMulti.mobiles.BMPlayerProfile;
   import net.battleMechsMulti.mobiles.BMPlayerRankingListData;
   import net.battleMechsMulti.mobiles.BMReplayData;
   import net.tacticsoft.global.BMMClientFlashVars;
   
   [Embed(source="/_assets/assets.swf", symbol="symbol2048")]
   public class BMScreenSMTV extends BMBaseScreen
   {
       
      
      public var mcSMTVHolder:MovieClip;
      
      public var mcSizer_SMTV:Sprite;
      
      public var mcSMTV:MovieClip;
      
      public var txtSMTVLink:TextField;
      
      private var _watchReplayPlayerID:Number = 0;
      
      private var _watchReplayReplayID:Number = 0;
      
      private var _watchReplayGotList:Boolean = false;
      
      private var _watchReplaySearchAttemps:Number = 0;
      
      private var _watchReplaySkipPlayerIDs:Object;
      
      private var _TVScreensFrameCounter:Number = 0;
      
      private var _TVScreensCurrentFrame:String = "";
      
      private var _type:String;
      
      private var _adsCounter:uint = 0;
      
      private var _firstRefresh:Boolean = true;
      
      private var watchReplayMech1:BMMechView;
      
      private var watchReplayMech2:BMMechView;
      
      private const TV_SCREEN_FRAMES:Number = 150;
      
      public function BMScreenSMTV()
      {
         this._watchReplaySkipPlayerIDs = new Object();
         super();
      }
      
      public function initialize() : void
      {
         generateSingletonClassesPointers("");
         setLanguageManagerScreenName("smtv");
      }
      
      public function onEnterFrameTrigger() : void
      {
         if(parent != null)
         {
            this.SMTVScreensHandler();
         }
      }
      
      public function addMe(param1:String) : void
      {
         if(this._firstRefresh)
         {
            if(false)
            {
               this._TVScreensCurrentFrame = "youtube";
            }
            else
            {
               this._TVScreensCurrentFrame = "vsBattles";
            }
            this.mcSMTV = externalAssetsM.getAsset("general","newInterfaceSMTV2",0,0,false,false);
            if(dataM.runAsMobile == false)
            {
               this.mcSMTV.mcHitAreaGeneral.addEventListener(MouseEvent.CLICK,this.SMTVClicked);
               this.mcSMTV.mcHitAreaGeneral.addEventListener(MouseEvent.MOUSE_OVER,this.SMTVMouseOver);
               this.mcSMTV.mcHitAreaGeneral.addEventListener(MouseEvent.MOUSE_OUT,this.SMTVMouseOut);
            }
            this.mcSMTV.mcMouseEffect.alpha = 0;
            this.mcSMTV.width = this.mcSizer_SMTV.width;
            this.mcSMTV.height = this.mcSizer_SMTV.height;
            this.txtSMTVLink.mouseEnabled = false;
            this.mcSMTVHolder.addChild(this.mcSMTV);
            this._firstRefresh = false;
         }
         this._type = param1;
         if(parent != null)
         {
            screensM.removeScreen(BMScreensManager.SCR_SMTV);
         }
         screensM.addScreen(BMScreensManager.SCR_SMTV);
         switch(this._type)
         {
            case "multiplayerLadder":
               x = screensM.screenMultiPlayerLadder.mcSizer_SMTV.x;
               y = screensM.screenMultiPlayerLadder.mcSizer_SMTV.y;
               width = screensM.screenMultiPlayerLadder.mcSizer_SMTV.width;
               height = screensM.screenMultiPlayerLadder.mcSizer_SMTV.height;
               this.moveToNextTVScreen();
               break;
            case "replays":
         }
      }
      
      private function SMTVScreensHandler() : void
      {
         var _loc1_:Number = NaN;
         switch(this._type)
         {
            case "multiplayer":
            case "multiplayerLadder":
               if(this.mcSMTV.visible)
               {
                  ++this._TVScreensFrameCounter;
                  _loc1_ = this.TV_SCREEN_FRAMES;
                  if(this._TVScreensFrameCounter == _loc1_)
                  {
                     this.moveToNextTVScreen();
                     this.mcSMTV.mcScreens.mcBlackScreen.gotoAndPlay("animOn");
                  }
               }
         }
      }
      
      public function refreshWatchReplay() : void
      {
         var _loc2_:BMPlayerRankingListData = null;
         this.showSMTV();
         var _loc1_:BMPlayerProfile = dataM["player" + dataM.player1PlayerID + "Profile"];
         if(dataM.rankingList_allTime == null)
         {
            remoteM.lobby_rankingList();
         }
         else if(this._watchReplaySearchAttemps < 4)
         {
            this._watchReplayPlayerID = 0;
            for each(_loc2_ in dataM.rankingList_allTime)
            {
               if(this._watchReplayPlayerID == 0)
               {
                  if(this._watchReplaySkipPlayerIDs[_loc2_.playerID] == null && dataM.getLadderRankByProgress(_loc2_.ladderProgress) <= 6 && _loc2_.playerID != dataM.userID)
                  {
                     this._watchReplayPlayerID = _loc2_.playerID;
                  }
               }
            }
            if(this._watchReplayPlayerID > 0)
            {
               if(this._watchReplayGotList)
               {
                  this.gotOnlinePlayerReplays("refreshWatchReplay");
               }
               else
               {
                  remoteM.lobby_getPlayerReplays(this._watchReplayPlayerID);
               }
            }
         }
      }
      
      public function gotOnlinePlayerReplays(param1:String = "") : void
      {
         var _loc3_:BMReplayData = null;
         this._watchReplayGotList = true;
         this._watchReplayReplayID = 0;
         var _loc2_:Number = 0;
         for each(_loc3_ in dataM.replaysDB_inspect)
         {
            if(this._watchReplayReplayID == 0)
            {
               if(_loc3_.numberOfTurns >= 10 && _loc3_.quitPlayerID == 0 && _loc3_.watched == false)
               {
                  _loc2_++;
                  this._watchReplayReplayID = _loc3_.replayID;
                  this.createReplayMechs(dataM.replaysDB_inspect);
               }
            }
         }
         if(_loc2_ == 0)
         {
            this._watchReplaySkipPlayerIDs[this._watchReplayPlayerID] = true;
            this._watchReplayPlayerID = 0;
            this._watchReplayReplayID = 0;
            this._watchReplayGotList = false;
            ++this._watchReplaySearchAttemps;
            this.refreshWatchReplay();
         }
      }
      
      public function resetWatchReplayReplayID() : void
      {
         this._watchReplayReplayID = 0;
      }
      
      public function getRankingListSuccess() : void
      {
         this.refreshWatchReplay();
      }
      
      private function removeMechs() : void
      {
         if(this.watchReplayMech1 != null)
         {
            this.watchReplayMech1.removeMe();
         }
         if(this.watchReplayMech2 != null)
         {
            this.watchReplayMech2.removeMe();
         }
      }
      
      public function createReplayMechs(param1:Object, param2:Number = -1) : void
      {
         if(this._type == "replays" && this.mcSMTV.mcScreens.currentLabel != "vsBattles")
         {
            this.mcSMTV.mcScreens.gotoAndStop("vsBattles");
            this.txtSMTVLink.visible = false;
         }
         var _loc3_:Number = this._watchReplayReplayID;
         if(param2 > -1)
         {
            _loc3_ = param2;
         }
         this.removeMechs();
         var _loc4_:BMReplayData = param1[_loc3_];
         var _loc5_:Number = 0.4;
         this.watchReplayMech1 = new BMMechView();
         this.watchReplayMech1.initialize(dataM.REPLAY_PLAYER1_ID,"battle",BMMechStructure.ITEM_TYPE_ITEM_ID,_loc5_,false);
         this.watchReplayMech1.buildMech(_loc4_.player1MechStructures[1],this.handleFinishedBuildingMech1);
         this.watchReplayMech2 = new BMMechView();
         this.watchReplayMech2.initialize(dataM.REPLAY_PLAYER2_ID,"battle",BMMechStructure.ITEM_TYPE_ITEM_ID,_loc5_,false);
         this.watchReplayMech2.buildMech(_loc4_.player2MechStructures[1],this.handleFinishedBuildingMech2);
         this.mcSMTV.mcBackgrounds.gotoAndStop(dataM.battle_backgroundID);
      }
      
      private function handleFinishedBuildingMech1() : *
      {
         this.watchReplayMech1.x = this.mcSMTV.mcMech1Pos.x;
         this.watchReplayMech1.y = -(this.watchReplayMech1.mechSizer.height + this.watchReplayMech1.mechSizer.y) + this.mcSMTV.mcMech1Pos.y;
         this.mcSMTV.mcMechsHolder.addChild(this.watchReplayMech1);
      }
      
      private function handleFinishedBuildingMech2() : *
      {
         this.watchReplayMech2.x = this.mcSMTV.mcMech2Pos.x;
         this.watchReplayMech2.y = -(this.watchReplayMech2.mechSizer.height + this.watchReplayMech2.mechSizer.y) + this.mcSMTV.mcMech2Pos.y;
         this.mcSMTV.mcMechsHolder.addChild(this.watchReplayMech2);
         this.watchReplayMech2.scaleX *= -1;
      }
      
      public function moveToNextTVScreen() : void
      {
         var _loc1_:BMPlayerProfile = null;
         this._TVScreensFrameCounter = 0;
         this.txtSMTVLink.visible = false;
         if(true)
         {
            switch(this._TVScreensCurrentFrame)
            {
               case "youtube":
                  if(this._watchReplayReplayID > 0)
                  {
                     this._TVScreensCurrentFrame = "vsBattles";
                  }
                  else
                  {
                     this._TVScreensCurrentFrame = "youtube";
                  }
                  break;
               case "vsBattles":
                  this._TVScreensCurrentFrame = "youtube";
            }
         }
         else
         {
            _loc1_ = dataM["player" + dataM.player1PlayerID + "Profile"];
            switch(this._TVScreensCurrentFrame)
            {
               case "apple":
                  this._TVScreensCurrentFrame = "google";
                  break;
               case "google":
                  this._TVScreensCurrentFrame = "youtube";
                  break;
               case "youtube":
                  if(this._watchReplayReplayID > 0)
                  {
                     this._TVScreensCurrentFrame = "vsBattles";
                  }
                  else
                  {
                     this._TVScreensCurrentFrame = "apple";
                  }
                  break;
               case "vsBattles":
                  this._TVScreensCurrentFrame = "apple";
            }
         }
         this.mcSMTV.mcScreens.gotoAndStop(this._TVScreensCurrentFrame);
      }
      
      private function SMTVClicked(param1:MouseEvent) : void
      {
         this.SMTVClickedSub();
      }
      
      public function SMTVClickedSub() : void
      {
         var _loc1_:String = null;
         var _loc2_:BMMClientFlashVars = null;
         switch(this._type)
         {
            case "multiplayer":
            case "multiplayerLadder":
               switch(this._TVScreensCurrentFrame)
               {
                  case "apple":
                     _loc1_ = "flash_0";
                     _loc2_ = new BMMClientFlashVars(screensM.clientPointer.stage);
                     if(_loc2_ != null)
                     {
                        if(_loc2_.mcamp_id != null)
                        {
                           if(_loc2_.mcamp_id != "")
                           {
                              _loc1_ = "flash_" + _loc2_.mcamp_id;
                           }
                        }
                     }
                     dataM.openURL("https://itunes.apple.com/app/apple-store/id864103912?pt=1225303&ct=" + _loc1_ + "&mt=8","_blank");
                     break;
                  case "google":
                     dataM.openURL("https://play.google.com/store/apps/details?id=air.com.supermechs.superapp&hl=en","_blank");
                     break;
                  case "youtube":
                     screensM.addScreen(BMScreensManager.SCR_YOUTUBE_VIDS_GUID);
                     screensM.screenYouTubeVidsGuide.refreshScreen();
                     break;
                  case "vsBattles":
                     if(screensM.screenBlack.isActive() == false)
                     {
                        if(screensM.screenMultiPlayerLadder.searchingForBattleInProgress())
                        {
                           screensM.screenConfirmation.displayQuestionOrNotification("mustExitSearchForBattle",-1,-1);
                        }
                        else
                        {
                           screensM.screenBlack.activateBlackScreen(this.activateReplay,true,true,null,0);
                        }
                     }
               }
               break;
            case "replays":
         }
         this.mcSMTV.mcMouseEffect.alpha = 0;
      }
      
      private function activateReplay() : void
      {
         if(this._watchReplayReplayID > 0)
         {
            dataM.setGameTypeAndPlayers(BMDataManager.GAME_TYPE_REPLAY,BMDataManager.GAME_SUB_TYPE_REPLAY_SMTV,"smtv");
            dataM.unpackReplay(this._watchReplayReplayID);
         }
      }
      
      private function SMTVMouseOver(param1:MouseEvent) : void
      {
         var _loc2_:String = null;
         var _loc3_:Boolean = false;
         var _loc4_:BMReplayData = null;
         switch(this._type)
         {
            case "multiplayer":
            case "multiplayerLadder":
               _loc3_ = false;
               switch(this._TVScreensCurrentFrame)
               {
                  case "apple":
                     _loc2_ = getScreenText("apple");
                     break;
                  case "google":
                     _loc2_ = getScreenText("google");
                     break;
                  case "youtube":
                     _loc2_ = getScreenText("youtube");
                     break;
                  case "vsBattles":
                     _loc2_ = getSpecificText("tooltip_topPlayersReplays");
                     if(this._watchReplayPlayerID > 0 && this._watchReplayReplayID > 0)
                     {
                        _loc4_ = dataM.replaysDB_inspect[this._watchReplayReplayID];
                        _loc2_ = _loc2_ + "<BR>" + _loc4_.playerName1 + " VS " + _loc4_.playerName2;
                     }
               }
               tooltip.showToolTip("regularText",_loc2_,0,0);
               this.mcSMTV.mcMouseEffect.alpha = 0.3;
               break;
            case "replays":
         }
      }
      
      private function SMTVMouseOut(param1:MouseEvent) : void
      {
         tooltip.hideToolTip();
         this.mcSMTV.mcMouseEffect.alpha = 0;
      }
      
      public function hideSMTV() : void
      {
         visible = false;
      }
      
      public function showSMTV() : void
      {
         visible = true;
      }
      
      public function removeMe() : void
      {
         this.removeMechs();
         screensM.removeScreen(BMScreensManager.SCR_SMTV);
      }
   }
}
