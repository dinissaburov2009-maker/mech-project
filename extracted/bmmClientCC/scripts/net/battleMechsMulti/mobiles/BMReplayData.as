package net.battleMechsMulti.mobiles
{
   public class BMReplayData
   {
       
      
      public var replayID:Number;
      
      public var tsCreated:Number;
      
      public var playerID1:Number;
      
      public var playerID2:Number;
      
      public var playerName1:String;
      
      public var playerName2:String;
      
      public var level1:Number;
      
      public var level2:Number;
      
      public var flag1:String;
      
      public var flag2:String;
      
      public var mapStepsTotal:Number;
      
      public var player1MechStructures:Array;
      
      public var player2MechStructures:Array;
      
      public var actions:Array;
      
      public var status1:Array;
      
      public var status2:Array;
      
      public var statusBackup1:String;
      
      public var statusBackup2:String;
      
      public var floorBuffs:String = "";
      
      public var numberOfTurns:Number;
      
      public var wonPlayerID:Number = 0;
      
      public var quitPlayerID:Number = 0;
      
      public var watched:Boolean = false;
      
      public var database:Object;
      
      public var replayInverted:Boolean = false;
      
      public var battleMechsPerPlayer:Number = 1;
      
      public var player1Skills:Array;
      
      public var player2Skills:Array;
      
      public function BMReplayData()
      {
         this.player1MechStructures = new Array();
         this.player2MechStructures = new Array();
         this.actions = new Array();
         this.status1 = new Array();
         this.status2 = new Array();
         this.player1Skills = new Array();
         this.player2Skills = new Array();
         super();
      }
   }
}
