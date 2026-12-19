package net.battleMechsMulti.data
{
   public class BMDisplayRewardData
   {
       
      
      public var type:String = "";
      
      public var id:uint = 0;
      
      public var itemID:uint = 0;
      
      public var boostID:uint = 0;
      
      public var gachaMachineID:uint = 0;
      
      public var amount:uint = 0;
      
      public var fillAnim_amountBefore:uint = 0;
      
      public var fillAnim_amountMax:uint = 0;
      
      public var title:String = "";
      
      public var items:Array;
      
      public function BMDisplayRewardData()
      {
         this.items = new Array();
         super();
      }
   }
}
