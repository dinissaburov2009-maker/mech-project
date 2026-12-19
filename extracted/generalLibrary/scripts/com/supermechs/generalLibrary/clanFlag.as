package com.supermechs.generalLibrary
{
   import flash.display.MovieClip;
   
   [Embed(source="/_assets/assets.swf", symbol="symbol1344")]
   public dynamic class clanFlag extends MovieClip
   {
       
      
      public var mcBackground:MovieClip;
      
      public var mcCenter:MovieClip;
      
      public var mcSides:MovieClip;
      
      public function clanFlag()
      {
         super();
         addFrameScript(0,this.frame1);
      }
      
      internal function frame1() : *
      {
      }
   }
}
