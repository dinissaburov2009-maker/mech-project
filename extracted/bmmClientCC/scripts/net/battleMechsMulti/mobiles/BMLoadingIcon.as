package net.battleMechsMulti.mobiles
{
   import com.greensock.TimelineMax;
   import flash.display.MovieClip;
   
   public class BMLoadingIcon extends MovieClip
   {
       
      
      public var mcArrows:MovieClip;
      
      private var _timeLine:TimelineMax;
      
      public function BMLoadingIcon()
      {
         this._timeLine = new TimelineMax({
            "repeat":-1,
            "repeatDelay":0.5
         });
         super();
         this._timeLine.to(this.mcArrows,1.5,{"rotation":360});
      }
   }
}
