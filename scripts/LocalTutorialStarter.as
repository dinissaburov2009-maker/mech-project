package {
    // Two independent original first-post-name observations (2022 and 2025)
    // show Lv3 / 130T. Restore only the previously empty local wallet at that
    // exact native transition. Do not top up old/completed or edited saves.
    public class LocalTutorialStarter {
        private static const KEY:String="mechTutorialStarterV1";
        private static const AMOUNT:int=130;
        public static function grantAtCompletion(dm:Object):Boolean {
            var p:Object=null, root:Object=null;
            var staged:Boolean=false;
            try {
                if(!dm || dm.player1PlayerID!=dm.LOCAL_PLAYER_ID || (dm.gameType!=1&&dm.gameType!=2) ||
                   !dm.myProfile || !dm.guestSharedObject) return false;
                p=dm.myProfile; root=dm.guestSharedObject.data;
                // The native nickname callback calls setTutorialLevel(14),
                // whose assignment stores 114. The prior 13 is already saved.
                if(!root || !root.profile || root.hasOwnProperty(KEY) ||
                   root.profile.tutorialLevel!==13 || p.tutorialLevel!==114 ||
                   root.profile.level!==3 || p.level!==3 ||
                   !(p.playerName is String) || !/\S/.test(p.playerName)) return false;
                // Conservative: only a previously empty wallet. Existing
                // earned or ADMIN balances remain exactly as they are.
                if(root.profile.tokens!==0 || p.tokens!==0 ||
                   p.tokens_bonus!==0 || p.tokens_supporter!==0) return false;
                // Stage both currency fields and the marker in memory. The
                // caller's immediately following native save serializes the
                // completed tutorial and wallet with the marker in one flush.
                // No independent save/flush, no reload-time grant.
                staged=true;
                p.tokens=AMOUNT;
                p.tokens_bonus=AMOUNT;
                root[KEY]=true;
                return true;
            } catch(e:Error) {
                if(staged){
                    try {p.tokens=0;p.tokens_bonus=0;delete root[KEY];}
                    catch(rollback:Error) {trace("Tutorial starter rollback",rollback.message);}
                }
                trace("Tutorial starter skipped",e.message);
            }
            return false;
        }
    }
}
