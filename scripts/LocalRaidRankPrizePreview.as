package {
    /**
     * Display-only local Raid rank prize estimate. Public video observations,
     * not official reward formulas and never a settlement/payout authority.
     * Literal rows are from data/raid_public_replay_leaderboard_observations.json.
     * The logarithmic fit is an interpolation only between observed endpoints.
     */
    public final class LocalRaidRankPrizePreview {
        private static const ANCHORS:Array = [[1,340000,500],[2,300000,400],[3,260000,300],[4,245200,250],[5,236300,250],[6,229050,250],[7,222900,250],[8,217600,250],[9,212900,250],[32,162350,175],[33,161150,175],[34,159950,175],[35,158800,175],[36,157650,175],[37,156550,175],[38,155500,175],[39,154450,175],[40,153450,175],[41,152500,175],[42,151500,175],[43,150600,175],[44,149650,175],[45,148750,175],[46,147900,175],[47,147050,175],[48,146200,175],[49,145400,175],[55,140800,150],[56,140050,150],[57,139350,150],[58,138650,150],[59,138000,150],[60,137300,150],[62,136000,150],[63,135350,150],[72,130050,150],[73,129500,150],[74,128950,150],[75,128400,150],[76,127900,150],[77,127350,150],[78,126850,150],[79,126350,150],[80,125850,150]];
        public static function preview(rank:*):Object {
            if (typeof rank !== "number" || !isFinite(rank) || rank < 1 || Math.floor(rank) != rank) {
                return {rank:null, gold:null, tokens:null, evidence:"unavailable", claimable:false};
            }
            for (var i:int=0; i<ANCHORS.length; ++i) {
                var row:Array=ANCHORS[i];
                if (row[0] == rank) {
                    return {rank:rank, gold:row[1], tokens:row[2], evidence:"observed-public", claimable:false};
                }
            }
            if (rank >= 4 && rank <= 80) {
                // Empirical fit through 41 public gold anchors; unknown token
                // brackets are deliberately not inferred.
                var gold:Number=Math.round((300440 - 39843*Math.log(rank))/50)*50;
                return {rank:rank, gold:gold, tokens:null, evidence:"local-interpolation", claimable:false};
            }
            return {rank:rank, gold:null, tokens:null, evidence:"unavailable", claimable:false};
        }
    }
}
