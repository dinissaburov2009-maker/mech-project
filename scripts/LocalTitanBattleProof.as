package {
// Pure projection of the native actual 1v1 report. Only net HP loss can
// credit the pinned Titan ledger. No computed damage formula or teammate.
public class LocalTitanBattleProof {
    private static const MAX:Number=2147483647;
    private static function integral(n:*,lo:Number,hi:Number):Boolean {
        return typeof n==="number"&&isFinite(Number(n))&&Number(n)==Math.floor(Number(n))&&Number(n)>=lo&&Number(n)<=hi;
    }
    private static function hpStream(s:*,actions:int):Array {
        if(!(s is String)||s.length>4096*160)throw Error("Invalid Titan HP stream");
        var chunks:Array=s.split("X"),out:Array=[];
        if(chunks.length!==actions+2||chunks.pop()!=="")throw Error("Titan status count mismatch");
        for each(var chunk:String in chunks){
            var fields:Array=chunk.split("_");
            if(fields.length!==13||fields[12]!=="")throw Error("Titan status arity");
            for(var i:int=0;i<12;i++){
                if(!/^-?(0|[1-9][0-9]*)$/.test(fields[i]))throw Error("Titan status numeric token");
                var n:Number=Number(fields[i]),min:Number=i===1||i>=9?-MAX:0,max:Number=(i===7||i===8)?1:4294967295;
                if(!integral(n,min,max))throw Error("Titan status numeric bound");
            }
            out.push(Math.max(0,Number(fields[1])));
        }
        return out;
    }
    private static function exactEquipment(rows:*):Boolean {
        var pinned:Array=OfflineTitanBoss.parts(),seen:Object={};
        if(!(rows is Array)||rows.length!==pinned.length)return false;
        for(var i:int=0;i<rows.length;i++){
            var r:Object=rows[i];if(!r||r.equipped!==1||!integral(r.itemID,1,65535)||
                !(r.equipmentType is String)||!integral(r.equipmentID,0,8))return false;
            var key:String=String(r.equipmentType)+":"+r.equipmentID;
            if(seen[key])return false;seen[key]=true;
            var found:Boolean=false;
            for(var j:int=0;j<pinned.length;j++){
                var p:Array=pinned[j];
                if(r.itemID===p[0]&&r.equipmentType===p[1]&&r.equipmentID===p[2]){found=true;break;}
            }
            if(!found)return false;
        }
        return true;
    }
    public static function observe(report:Object,startHP:Number,liveBossHP:Number,result:String):Object {
        try {
            if(!report||!integral(startHP,1,OfflineTitanBoss.HP)||!integral(liveBossHP,-MAX,OfflineTitanBoss.HP)||
                ["youWon","youLost"].indexOf(result)<0||!exactEquipment(report.computerEquipment))return null;
            var evidence:Object=LocalRaidBattleReportEvidence.summarize(report,1);
            if(!evidence||evidence.completeActionStream!==true||!evidence.hpAttribution||
                !(report.pickedMechs is Array)||report.pickedMechs.length!==1||report.pickedMechs[0]!==1||
                !integral(report.difficultyMultiplier,1,1))return null;
            var actions:int=report.replay===""?0:report.replay.split("_").length;
            if(actions<1||actions>4096)return null;
            var hp:Array=hpStream(report.status2,actions);
            var endHP:Number=hp[hp.length-1];
            if(hp[0]!==startHP||endHP!==Math.max(0,liveBossHP)||endHP>startHP||
                (result==="youWon")!==(endHP===0)||
                (result==="youLost"&&evidence.hpAttribution.end!==0))return null;
            return {startHP:startHP,endHP:endHP,damage:startHP-endHP,actions:actions,
                result:result==="youWon"?"win":"loss"};
        }catch(e:Error){return null;}
        return null;
    }
}
}