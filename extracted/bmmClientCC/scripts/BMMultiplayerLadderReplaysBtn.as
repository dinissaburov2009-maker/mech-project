package
{
   import net.battleMechsMulti.mobiles.buttons.BMBasicButton;
   
   [Embed(source="/_assets/assets.swf", symbol="symbol2305")]
   public dynamic class BMMultiplayerLadderReplaysBtn extends BMBasicButton
   {
       
      
      public function BMMultiplayerLadderReplaysBtn()
      {
         super();
         addFrameScript(0,this.frame1);
      }
      
      internal function frame1() : *
      {
         stop();
      }
   }
}
