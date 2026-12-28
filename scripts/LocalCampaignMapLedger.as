// Restore native WIN LOOT; add only locally observed structure bonus to unchanged core payout.
// Core distribution is a deterministic presentation approximation except observed
// Dry Lands main3 Normal. No direct currency write; exclude tutorial, Raid or arena.
package {
import flash.utils.getDefinitionByName;
public class LocalCampaignMapLedger {
    public static function plan(layout:String,rows:int,cols:int,mode:int,gold:int,xp:int,early:Boolean):Object {
        if(rows<1||cols<1||rows>50||cols>50||mode<0||mode>2||gold<0||xp<0||!layout)return null;
        var tiles:Object={},enemies:Array=[],piles:Array=[],gTotal:int=0,lTotal:int=0;
        var structures:int=0,seen:Object={};
        for each(var token:String in layout.split("|")){
            var parts:Array=token.split("_"),label:String=String(parts.shift());
            if(!/^[A-Z][A-Z0-9]{1,3}$/.test(label)||!parts.length)return null;
            var w:int=0,l:int=0,kind:String="";
            if(/^(JP|J[1-3])$/.test(label)){w=1;kind="J";}
            else if(/^(TK|T[1-3])$/.test(label)){w=2;kind="T";}
            else if(/^(ME|M[1-3])$/.test(label)){w=3;kind="M";}
            else if(/^(BS|B[1-4])$/.test(label)){w=4;kind="B";}
            else if(/^L[1-3]$/.test(label))l=int(label.substr(1));
            for each(var raw:String in parts){
                var pos:int=int(raw);
                if(!/^\d+$/.test(raw)||pos<1||pos>rows*cols||seen[pos])return null;
                seen[pos]=true;
                var tile:Object={pos:pos,kind:kind,w:w,l:l,gold:0,xp:0,structure:0};
                tiles[pos]=tile;
                if(w){enemies.push(tile);gTotal+=w;}
                else if(l){piles.push(tile);lTotal+=l;}
                else if(/^S/.test(label)){tile.gold=tile.structure=25*(mode+1);structures+=tile.structure;}
            }
        }
        if(!enemies.length&&!piles.length)return null;
        // A 2022 DL3 Normal capture gives exact 40/10 (buggy), 50/15
        // (tank), 100/30 (mech), two 405G/222XP piles. Use 223 for one
        // pile to conserve the current captured 500XP preview.
        if(early&&mode==0&&gold==1000&&xp==500&&enemies.length==3&&piles.length==2&&lTotal==2){
            var kinds:Object={};
            for each(var e:Object in enemies)kinds[e.kind]=true;
            if(kinds.J&&kinds.T&&kinds.M){
                for each(e in enemies){
                    e.gold=e.kind=="J"?40:e.kind=="T"?50:100;
                    e.xp=e.kind=="J"?10:e.kind=="T"?15:30;
                }
                piles.sortOn("pos",Array.NUMERIC);
                piles[0].gold=piles[1].gold=405;piles[0].xp=222;piles[1].xp=223;
                return tiles;
            }
        }
        // Observed OD5 Insane allocation and other original maps support
        // large majority of gold and XP in piles. Exact unseen server
        // coefficients are unknown; preserve current min core totals.
        var eg:int=piles.length?int(Math.floor(gold*0.30)):gold;
        var ex:int=piles.length?int(Math.floor(xp*0.01)):xp;
        if(!enemies.length){eg=0;ex=0;}
        distribute(enemies,gTotal,eg,ex,"w");
        distribute(piles,lTotal,gold-eg,xp-ex,"l");
        return tiles;
    }
    private static function distribute(list:Array,total:int,gold:int,xp:int,key:String):void {
        if(!total)return;
        list.sortOn("pos",Array.NUMERIC);
        var before:int=0;
        for each(var t:Object in list){
            var after:int=before+int(t[key]);
            t.gold=int(Math.floor(gold*after/total)-Math.floor(gold*before/total));
            t.xp=int(Math.floor(xp*after/total)-Math.floor(xp*before/total));
            before=after;
        }
    }
    public static function sum(tiles:Object,progress:Array):Object {
        var result:Object={gold:0,xp:0,structure:0},seen:Object={};
        for each(var raw:* in progress){
            var pos:int=int(raw);
            if(seen[pos]||!tiles[pos])continue;
            seen[pos]=true;result.gold+=tiles[pos].gold;result.xp+=tiles[pos].xp;result.structure+=tiles[pos].structure;
        }
        return result;
    }
    public static function value(field:int,row:int,col:int):Number {
        var dm:Object,p:Object;
        try{
            dm=Object(getDefinitionByName("net.battleMechsMulti.managers.BMDataManager")).getInstance();
            p=dm.myProfile;
            var eligible:Boolean=p&&dm.guestSharedObject&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
                (dm.gameType==1||dm.gameType==2)&&p.missionID>0&&[0,1,3].indexOf(int(p.currentStoryID))>=0&&
                !dm.raidData.isRaidInProgress()&&
                !Object(getDefinitionByName("net.battleMechsMulti.managers.BMTutorialManager")).gi().isTutorialActive()&&
                dm.singlePlayerM.currentMissionDB&&p.mission_progress is Array;
            if(eligible){
                var loc:int=int(dm.singlePlayerM.currentMissionDB.campaignID);
                var tiles:Object=plan(String(p.mission_layout),int(p.mission_rows),int(p.mission_columns),int(p.currentMissionMode),
                    int(MechAdmin.campaignValue(1)),int(MechAdmin.campaignValue(3)),int(p.currentStoryID)==0&&loc==2);
                if(tiles){
                    if(field==13)return 1;
                    if(field>=11){
                        var all:Object=sum(tiles,p.mission_progress);
                        return field==14?all.structure:field==11?all.gold:all.xp;
                    }
                    var tile:Object=tiles[(row-1)*int(p.mission_columns)+col];
                    return tile?(field==9?tile.gold:tile.xp):0;
                }
            }
        }catch(e:Error){trace("Campaign map ledger",e.message);}
        if(field==9)return -1; // keep exact native structure/tutorial behavior
        if(field==11)return p?Number(p.mission_gold):0;
        if(field==12)return p?Number(p.mission_xp):0;
        return 0;
    }
}
}
