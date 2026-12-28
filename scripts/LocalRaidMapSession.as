// Internal captured-map practice transaction. This is intentionally NOT the
// ranked Raid ledger. No score, prize, fuel debit, or server request. Native
// activation is gated until all map/battle/exit hooks have been verified.
package {
public class LocalRaidMapSession {
    private static const KEY:String="mechLocalRaidMapPractice";
    private static const LIMIT:int=1000000000;
    private static const FIELDS:Array=["missionID","mission_layout","mission_mechStats","mission_startingPosition",
        "mission_playerPosition","mission_themeID","mission_flag","mission_rows","mission_columns","mission_progress",
        "mission_upgrades","mission_loot","mission_gold","mission_xp","mission_difficulty","mission_colorID",
        "mission_startPositions","mission_computerItems","mission_mode","mission_damagedEnemies","missionCurrentMechID","currentStoryID",
        "battlesVSComputer","winsVSComputer","campaignWins","campaignLosesStreak","winningStreakVSComputer","losingStreakVSComputer",
        "missionsCompleted","lastBattleResult","lastXPGained","gold","tokens","tokens_bonus","XP","level","lastLevel","totalGoldGained","totalXPGained","battleCredits",
        "levelByItems","levelByItems_noLimitation","abortCurrentMission","wonLastBattleVSComputer"];
    private static const RAID:Array=["day","currentLevel","attemptedLevel","currentLevelHighestScore","missionStatus","themeID","layout","mechsPerPlayer","lastRaidReward"];
    private static var owner:Object, plan:Object, ticket:Object, baseline:Object;
    private static var settled:Boolean=false;
    private static const VISUAL_SCOPE:String="public-visual-practice";
    private static var pendingReport:Object;
    private static var weeklyRotation:Object;
    private static var weeklyDisplayTx:Object;
    private static var weeklyDisplayTaken:Boolean=false;
    public static var checkpointError:Function;
    private static function need(ok:Boolean,msg:String):void {if(!ok)throw Error(msg);}
    private static function integer(v:*,lo:int,hi:int):Boolean {return typeof v=="number"&&isFinite(v)&&Math.floor(v)==v&&v>=lo&&v<=hi;}
    private static function guest(dm:Object):Boolean {return dm&&dm.myProfile&&dm.guestSharedObject&&dm.raidData&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&(dm.gameType==1||dm.gameType==2);}
    private static function rawIdle(dm:Object):Boolean {
        return guest(dm)&&dm.guestSharedObject.data.profile&&dm.guestSharedObject.data.profile.missionID==0&&!dm.guestSharedObject.data.profile.mission_layout;
    }
    private static function idle(dm:Object):Boolean {
        return rawIdle(dm)&&dm.myProfile.missionID==0&&!dm.myProfile.mission_layout&&!dm.raidData.isRaidInProgress();
    }
    private static function matches(a:Object,b:Object):Boolean {
        return a&&b&&a.id===b.id&&a.week===b.week&&a.day===b.day&&a.tier===b.tier&&a.mapKey===b.mapKey&&a.missionID===b.missionID&&a.scope===b.scope&&a.rotationId===b.rotationId;
    }
    private static function record(dm:Object):Object {
        var r:Object=dm.guestSharedObject.data[KEY];
        if(r==null)return {version:1,sequence:0,pending:null,last:null};
        need(r.version===1&&integer(r.sequence,0,LIMIT)&&r.hasOwnProperty("pending")&&r.hasOwnProperty("last"),"Invalid saved Raid practice; preserve it");
        if(r.pending!==null){
            var t:Object=r.pending.ticket;
            need(t&&t.id===r.sequence&&t.missionID===LIMIT+t.id&&t.week===0&&integer(t.day,0,5)&&
                integer(t.tier,0,5)&&t.mapKey is String&&t.mapKey.length>0&&t.mapKey.length<=128&&r.pending.version===1,
                "Invalid saved Raid practice identity");
        }
        if(r.last!==null)need(integer(r.last.id,1,r.sequence)&&["win","abort","loss"].indexOf(r.last.outcome)>=0&&r.last.mapKey is String&&r.last.mapKey.length<=128,"Invalid Raid practice history");
        return r;
    }
    // A selector may inspect a pending capture without binding or writing.
    public static function selectorIdle(dm:Object):Boolean {return !owner&&idle(dm);}
    public static function pendingTier(dm:Object,statsCtor:Class,missionCtor:Class):int {
        need(selectorIdle(dm),"Finish the current mission first");
        var r:Object=record(dm);
        if(r.pending===null)return 0;
        var s:Object=r.pending,t:Object=s.ticket;
        need((t.tier===0||t.tier===3)&&!t.hasOwnProperty("scope"),"Unknown saved Raid tier; preserve it");
        var c:Object=t.tier===0?OfflineRaid468.snapshot():OfflineRaid.snapshot(),pn:Object=LocalRaidMapPlan.build(c);
        need(pn.tier===t.tier&&pn.raidID===(t.tier===0?468:467)&&pn.team===(t.tier===0?1:2)&&
            t.day===c.raidDay-1&&t.mapKey===pn.key&&s.raidID===pn.raidID&&s.team===pn.team,"Unknown saved Raid map; preserve it");
        if(s.equipment===LocalRaidResumeDraft.equipment(dm,pn.team))LocalRaidResumeDraft.restore(dm,pn,t,s,statsCtor,missionCtor);
        else need(LocalRaidResumeDraft.incompatible(dm,pn,t,s,statsCtor,missionCtor),"Invalid saved Raid practice; preserve it");
        return pn.tier+1;
    }
    // Observations only. No original score formula, hit source, reward or
    // ranking is implied. HP is clipped at zero (overkill is not remaining HP).
    // Only the same atomic stable checkpoint as the practice map can append
    // a sample. Earlier v111 saves without a journal start partial evidence.
    private static function evidenceHP(rows:Array,team:int):Array {
        need(rows is Array&&rows.length===team,"Invalid Raid evidence rows");
        var out:Array=[];
        for each(var row:Object in rows){
            need(row&&integer(row.hp,-2147483647,2147483647)&&integer(row.hpMax,1,2147483647)&&row.hp<=row.hpMax,"Invalid Raid evidence HP");
            out.push([Math.max(0,row.hp),row.hpMax]);
        }
        return out;
    }
    private static function evidenceCells(progress:Array,pn:Object):Array {
        need(progress is Array,"Invalid Raid evidence progress");
        var out:Array=[];
        for each(var cell:int in pn.required)if(progress.indexOf(cell)>=0)out.push(cell);
        return out;
    }
    private static function evidenceCopy(a:Object):Object {return JSON.parse(JSON.stringify(a));}
    private static function evidenceEqual(a:Object,b:Object):Boolean {return JSON.stringify(a)===JSON.stringify(b);}
    private static function evidenceVector(a:Array,origin:Array,team:int):Boolean {
        if(!(a is Array)||a.length!==team||!(origin is Array)||origin.length!==team)return false;
        for(var i:int=0;i<team;i++){
            if(!(a[i] is Array)||!(origin[i] is Array)||a[i].length!==2||origin[i].length!==2||
                !integer(a[i][1],1,2147483647)||!integer(a[i][0],0,a[i][1])||a[i][1]!==origin[i][1])return false;
        }
        return true;
    }
    private static function evidenceValid(e:Object,pn:Object,t:Object,old:Object):Boolean {
        if(!e||e.version!==1||e.id!==t.id||e.mapKey!==t.mapKey||e.team!==pn.team||
            !(e.partial is Boolean)||!(e.events is Array)||e.events.length>128||
            !(e.initialClears is Array)||!evidenceVector(e.origin,e.origin,pn.team)||
            !evidenceVector(e.current,e.origin,pn.team))return false;
        var seen:Array=[],hp:Array=e.origin;
        for each(var cell:* in e.initialClears){
            if(!integer(cell,1,pn.rows*pn.columns)||pn.required.indexOf(cell)<0||seen.indexOf(cell)>=0)return false;
            seen.push(cell);
        }
        if(!e.partial&&(seen.length!==0))return false;
        for each(var event:Object in e.events){
            if(!event||event.kind!=="stable"||!(event.added is Array)||
                !evidenceEqual(event.before,hp)||!evidenceVector(event.after,e.origin,pn.team)||
                (evidenceEqual(event.before,event.after)&&event.added.length===0))return false;
            for each(cell in event.added){
                if(!integer(cell,1,pn.rows*pn.columns)||pn.required.indexOf(cell)<0||seen.indexOf(cell)>=0)return false;
                seen.push(cell);
            }
            if(event.hasOwnProperty("report")){
                var rr:Object=event.report;
                if(!rr||!integer(rr.cell,1,pn.rows*pn.columns)||pn.required.indexOf(rr.cell)<0||
                    ["youWon","youLost","playerQuit"].indexOf(rr.result)<0||
                    !LocalRaidBattleReportEvidence.validSummary(rr.summary,pn.team)||
                    (rr.result==="youWon"?event.added.indexOf(rr.cell)<0:event.added.length!==0))return false;
            }
            hp=event.after;
        }
        var canonical:Array=[];
        for each(cell in pn.required)if(seen.indexOf(cell)>=0)canonical.push(cell);
        return evidenceEqual(hp,e.current)&&evidenceEqual(hp,evidenceHP(old.stats,pn.team))&&
            evidenceEqual(canonical,evidenceCells(old.progress,pn));
    }
    private static function freshEvidence(pn:Object,t:Object,snap:Object,partial:Boolean):Object {
        var hp:Array=evidenceHP(snap.stats,pn.team);
        return {version:1,id:t.id,mapKey:t.mapKey,team:pn.team,partial:partial,
            origin:hp,current:evidenceCopy(hp),initialClears:evidenceCells(snap.progress,pn),events:[]};
    }
    private static function nextEvidence(pn:Object,t:Object,old:Object,now:Object,kind:String):Object {
        var e:Object=old.evidence;
        if(!evidenceValid(e,pn,t,old))e=freshEvidence(pn,t,old,true);
        else e=evidenceCopy(e);
        var before:Array=evidenceHP(old.stats,pn.team),after:Array=evidenceHP(now.stats,pn.team);
        var oldCells:Array=evidenceCells(old.progress,pn),newCells:Array=evidenceCells(now.progress,pn),added:Array=[];
        // A missing/mutated native state is evidence unavailable, never
        // manufactured HP or a silently cleared opponent.
        if(!evidenceVector(after,e.origin,pn.team))return null;
        for each(var cell:int in oldCells)if(newCells.indexOf(cell)<0)return null;
        for each(cell in newCells)if(oldCells.indexOf(cell)<0)added.push(cell);
        if(evidenceEqual(before,after)&&added.length===0)return e;
        if(e.events.length>=128)return freshEvidence(pn,t,now,true);
        if(added.length>1)e.partial=true; // Missing individual intermediate checkpoints.
        e.events.push({kind:kind,before:before,after:after,added:added});
        e.current=evidenceCopy(after);
        return e;
    }
    // Telemetry must never prevent an otherwise legal existing practice save.
    private static function observed(pn:Object,t:Object,old:Object,now:Object,kind:String):Object {
        try{return nextEvidence(pn,t,old,now,kind);}catch(e:Error){trace("Raid evidence unavailable: "+e.message);return null;}
        return null;
    }
    // A native result may precede the map HP/checkpoint callback. Keep its
    // summary in memory only, scoped to this ticket and hostile cell; append
    // only once the same atomic stable checkpoint proves the transition.
    private static function stageReport(dm:Object,result:String,report:Object):void {
        pendingReport=null;
        if(!report)return;
        var cell:int=(dm.mission_battleRow-1)*plan.columns+dm.mission_battleColumn;
        if(plan.required.indexOf(cell)<0||dm.myProfile.mission_progress.indexOf(cell)>=0)return;
        try{
            var m:Object=LocalRaidBattleReportEvidence.summarize(report,plan.team);
            if(LocalRaidBattleReportEvidence.validSummary(m,plan.team))
                pendingReport={id:ticket.id,mapKey:ticket.mapKey,cell:cell,result:result,summary:m};
        }catch(e:Error){trace("Raid native report unavailable: "+e.message);}
    }
    private static function linkReport(e:Object,old:Object,now:Object,returned:Boolean):Boolean {
        var rr:Object=pendingReport;
        if(!rr||!e||rr.id!==ticket.id||rr.mapKey!==ticket.mapKey||e.events.length===0)return false;
        var event:Object=e.events[e.events.length-1];
        if(event.hasOwnProperty("report")||!evidenceEqual(event.before,evidenceHP(old.stats,plan.team))||
            !evidenceEqual(event.after,evidenceHP(now.stats,plan.team)))return false;
        if(rr.result==="youWon"){
            if(old.progress.indexOf(rr.cell)>=0||now.progress.indexOf(rr.cell)<0||event.added.indexOf(rr.cell)<0)return false;
        }else if(!returned||event.added.length!==0||evidenceEqual(event.before,event.after))return false;
        event.report={cell:rr.cell,result:rr.result,summary:evidenceCopy(rr.summary)};
        return true;
    }
    // All writes are to one independent root key; the raw campaign stays idle.
    // No calls to native saveGuestData (which would serialize story 2).
    private static function commit(dm:Object,next:Object):void {
        need(rawIdle(dm),"Existing campaign save must be preserved");
        var root:Object=dm.guestSharedObject.data,old:*=root[KEY],had:Boolean=root.hasOwnProperty(KEY);
        root[KEY]=next;
        try {need(dm.guestSharedObject.flush()==="flushed","Raid checkpoint not saved");}
        catch(e:Error){
            if(had)root[KEY]=old;else delete root[KEY];
            try{dm.guestSharedObject.flush();}catch(rollback:Error){}
            throw e;
        }
    }
    private static function preserve(dm:Object):Object {
        var copy:Object={profile:{},raid:{},slot:dm.myProfile.currentMissionSlot,mode:dm.myProfile.currentMissionMode,refuel:dm.lastBattleCreditAddon,multiplier:dm.computerDifficultyMultiplier};
        for each(var k:String in FIELDS)copy.profile[k]=dm.myProfile[k];
        for each(k in RAID)copy.raid[k]=dm.raidData[k];
        return copy;
    }
    private static function unbind():void {
        if(owner&&baseline){
            var p:Object=owner.myProfile;
            for each(var k:String in FIELDS)p[k]=baseline.profile[k];
            p.setCurrentMissionSlot(baseline.slot);p.setCurrentMissionMode(baseline.mode);
            owner.lastBattleCreditAddon=baseline.refuel;
            if(plan&&plan.captureEquivalent===false)owner.computerDifficultyMultiplier=baseline.multiplier;
            for each(k in RAID)owner.raidData[k]=baseline.raid[k];
        }
        owner=null;plan=null;ticket=null;baseline=null;settled=false;checkpointError=null;pendingReport=null;weeklyRotation=null;weeklyDisplayTx=null;weeklyDisplayTaken=false;
    }
    private static function bind(dm:Object,pn:Object,t:Object,m:Object,extra:Object=null):void {
        baseline=preserve(dm);owner=dm;plan=pn;ticket=t;
        var p:Object=dm.myProfile,rd:Object=dm.raidData;
        rd.day=t.day+1;rd.currentLevel=pn.tier;rd.attemptedLevel=-1;rd.currentLevelHighestScore=0;
        rd.missionStatus="c";rd.themeID=pn.theme;rd.layout=pn.layout;rd.mechsPerPlayer=pn.team;rd.lastRaidReward=null;
        need(rd.isRaidInProgress(),"Native Raid not available");
        p.updateMissionData(m);p.currentStoryID=2;p.setCurrentMissionSlot(-1);p.setCurrentMissionMode(m.mode);
        p.mission_startingPosition=pn.start;p.missionCurrentMechID=extra?extra.activeMech:1;
        p.mission_colorID=m.colorID;p.mission_damagedEnemies=extra?extra.damaged:[];
        p.mission_startPositions=extra?extra.startPositions:[];p.mission_computerItems={};
    }
    private static function weeklyActive():Boolean {
        return ticket&&ticket.scope==="weekly-local"&&weeklyRotation&&ticket.rotationId===weeklyRotation.id;
    }
    private static function blockPractice(dm:Object):void {
        if(dm.guestSharedObject.data.hasOwnProperty("mechLocalRaidWeeklyV1"))
            need(!LocalRaidWeeklyNativeStore.practiceBlockedByWeekly(dm),"Resume or discard saved weekly Raid first");
    }
    // Read-only plan/typed checkpoint validation for the disabled weekly UI.
    // The local day can differ from tier after a missed day; never reinterpret
    // old practice tickets or use the visible tile as a weekly reservation.
    public static function weeklyStatus(dm:Object,statsCtor:Class,missionCtor:Class):Object {
        need(LocalRaidWeeklyNativeStore.ENABLED&&selectorIdle(dm),"Weekly Raid unavailable; finish current activity");
        var now:Number=new Date().time,base:Object=LocalRaidWeeklyNativeStore.read(dm,now);
        var s:Object=base.session,p:Object=s.weekly.progress,pn:Object=base.plans[p.tier],pending:Boolean=s.checkpoint!==null,changed:Boolean=false;
        if(pending){
            var restored:Object=LocalRaidWeeklyCoordinator.resume(s,base.rotation,LocalRaidResumeDraft.equipment(dm,pn.team));
            need(restored&&restored.ticket&&restored.ticket.tier===p.tier&&restored.ticket.mapKey===pn.key,"Foreign weekly Raid checkpoint");
            if(restored.incompatible){
                changed=LocalRaidResumeDraft.incompatible(dm,pn,restored.ticket,s.checkpoint,statsCtor,missionCtor);
                need(changed,"Invalid weekly Raid equipment checkpoint; preserve it");
            }else LocalRaidResumeDraft.restore(dm,pn,restored.ticket,s.checkpoint,statsCtor,missionCtor);
        }
        // Only after native typed validation may the pending clock advance.
        base=LocalRaidWeeklyNativeStore.observe(dm,now);s=base.session;p=s.weekly.progress;pn=base.plans[p.tier];
        return {week:p.week,day:p.day,tier:p.tier,best:p.best.concat(),wonDay:p.wonDay.concat(),total:LocalRaidProgress.total(p),
            pending:pending,incompatible:changed,canStart:LocalRaidProgress.canStart(p),plan:pn,
            revision:s.revision,ticket:pending?JSON.parse(JSON.stringify(s.checkpoint.ticket)):null,
            last:s.weekly.last?JSON.parse(JSON.stringify(s.weekly.last)):null};
    }
    // Actual typed native weekly reservation: stage ticket in memory, bind
    // map, snapshot exact starter HP/equipment/evidence; one commit of the
    // coordinator session + settlement, no practice key or native raw save.
    public static function beginWeekly(dm:Object,statsCtor:Class,missionCtor:Class):Object {
        need(LocalRaidWeeklyNativeStore.ENABLED&&selectorIdle(dm),"Weekly Raid unavailable; finish current activity");
        var now:Number=new Date().time,base:Object=LocalRaidWeeklyNativeStore.read(dm,now);
        var a:Object=LocalRaidWeeklyCoordinator.prepareReserve(base.session,base.settlement,base.rotation,now);
        need(a&&a.ticket,"No local weekly Raid attempt available");
        var t:Object=a.ticket,pn:Object=base.plans[t.tier],m:Object=LocalRaidNativeDraft.mission(dm,pn,t.missionID,int(pn.tier/2),statsCtor,missionCtor);
        try{
            bind(dm,pn,t,m);weeklyRotation=base.rotation;
            var snap:Object=LocalRaidResumeDraft.snapshot(dm,pn,t);
            snap.evidence=freshEvidence(pn,t,snap,false);
            var tx:Object=LocalRaidWeeklyCoordinator.reserve(base.session,base.settlement,base.rotation,new Date().time,snap);
            need(tx&&matches(tx.ticket,t),"Local weekly Raid day changed; reopen menu");
            LocalRaidWeeklyNativeStore.commit(dm,base,tx,baseline.profile);
            return JSON.parse(JSON.stringify(t));
        }catch(e:Error){unbind();throw e;}
        return null;
    }
    public static function resumeWeekly(dm:Object,statsCtor:Class,missionCtor:Class):Boolean {
        need(LocalRaidWeeklyNativeStore.ENABLED&&selectorIdle(dm),"Weekly Raid unavailable; finish current activity");
        var now:Number=new Date().time,base:Object=LocalRaidWeeklyNativeStore.read(dm,now),s:Object=base.session;
        if(!s.checkpoint)return false;
        var pn:Object=base.plans[s.checkpoint.ticket.tier],a:Object=LocalRaidWeeklyCoordinator.resume(s,base.rotation,LocalRaidResumeDraft.equipment(dm,pn.team));
        need(a&&!a.incompatible,"Weekly Raid equipment changed; confirm discard before starting again");
        var restored:Object=LocalRaidResumeDraft.restore(dm,pn,a.ticket,a.checkpoint,statsCtor,missionCtor);
        // Do not write a clock observation before full typed validation.
        base=LocalRaidWeeklyNativeStore.observe(dm,now);
        need(base.session.checkpoint&&matches(base.session.checkpoint.ticket,a.ticket),"Weekly Raid checkpoint changed");
        try{bind(dm,pn,a.ticket,restored.mission,restored);weeklyRotation=base.rotation;return true;}
        catch(e:Error){unbind();throw e;}
        return false;
    }
    // Only the exact revision/ticket plus independently validated typed
    // incompatible checkpoint may be explicitly abandoned; no reward.
    public static function discardWeeklyIncompatible(dm:Object,expected:Object,statsCtor:Class,missionCtor:Class):Boolean {
        need(LocalRaidWeeklyNativeStore.ENABLED&&selectorIdle(dm),"Weekly Raid unavailable; finish current activity");
        if(!expected||!expected.ticket||expected.incompatible!==true)return false;
        var now:Number=new Date().time,base:Object=LocalRaidWeeklyNativeStore.read(dm,now),s:Object=base.session;
        if(!s.checkpoint||s.revision!==expected.revision||!matches(s.checkpoint.ticket,expected.ticket))return false;
        var pn:Object=base.plans[s.checkpoint.ticket.tier];
        var equipment:String=LocalRaidResumeDraft.equipment(dm,pn.team);
        if(!LocalRaidResumeDraft.incompatible(dm,pn,s.checkpoint.ticket,s.checkpoint,statsCtor,missionCtor))return false;
        var tx:Object=LocalRaidWeeklyCoordinator.discardIncompatible(s,base.settlement,LocalRaidWeeklyNativeStore.wallet(dm),
            base.rotation,now,expected.ticket,expected.revision,equipment,true,true);
        if(!tx)return false;
        LocalRaidWeeklyNativeStore.commit(dm,base,tx);return true;
    }
    // Called only at the explicit captured-map practice entry, after screen,
    // guest and local-Arena guards. No active calendar week is fabricated.
    public static function begin(dm:Object,capture:Object,statsCtor:Class,missionCtor:Class):Object {
        need(capture&&integer(capture.raidDay,1,6),"Invalid captured Raid day");
        return beginPlan(dm,LocalRaidMapPlan.build(capture),capture.raidDay-1,false,statsCtor,missionCtor);
    }
    // Explicit isolated LAB driver. Current production selector does not call
    // this; no visual candidate ever silently replaces an exact capture.
    public static function beginVisualPractice(dm:Object,key:String,statsCtor:Class,missionCtor:Class):Object {
        need(selectorIdle(dm),"Finish the current mission first");
        var review:Object=OfflineRaidVisualCandidates.review(dm,key);
        return beginPlan(dm,review.plan,review.plan.tier,true,statsCtor,missionCtor);
    }
    private static function beginPlan(dm:Object,pn:Object,day:int,visual:Boolean,statsCtor:Class,missionCtor:Class):Object {
        need(!owner&&idle(dm),"Finish the current mission first");
        blockPractice(dm);
        var r:Object=record(dm);
        need(r.pending===null&&r.sequence<LIMIT&&integer(day,0,5),"Resume saved Raid practice first");
        var id:int=r.sequence+1,t:Object={id:id,week:0,day:day,tier:pn.tier,mapKey:pn.key,missionID:LIMIT+id};
        if(visual)t.scope=VISUAL_SCOPE;
        var m:Object=LocalRaidNativeDraft.mission(dm,pn,t.missionID,int(pn.tier/2),statsCtor,missionCtor);
        try {
            bind(dm,pn,t,m);
            var snap:Object=LocalRaidResumeDraft.snapshot(dm,pn,t);
            snap.evidence=freshEvidence(pn,t,snap,false);
            commit(dm,{version:1,sequence:id,pending:snap,last:r.last});
            return JSON.parse(JSON.stringify(t));
        }catch(e:Error){unbind();throw e;}
        return null;
    }
    // Explicit re-entry only, never raw native campaign load or auto-scoring.
    public static function resume(dm:Object,capture:Object,statsCtor:Class,missionCtor:Class):Boolean {
        need(capture&&integer(capture.raidDay,1,6),"Invalid captured Raid day");
        return resumePlan(dm,LocalRaidMapPlan.build(capture),capture.raidDay-1,false,statsCtor,missionCtor);
    }
    public static function resumeVisualPractice(dm:Object,key:String,statsCtor:Class,missionCtor:Class):Boolean {
        need(selectorIdle(dm),"Finish the current mission first");
        var review:Object=OfflineRaidVisualCandidates.review(dm,key);
        return resumePlan(dm,review.plan,review.plan.tier,true,statsCtor,missionCtor);
    }
    private static function resumePlan(dm:Object,pn:Object,day:int,visual:Boolean,statsCtor:Class,missionCtor:Class):Boolean {
        need(!owner&&idle(dm),"Finish the current mission first");
        blockPractice(dm);
        var r:Object=record(dm);
        if(r.pending===null)return false;
        var t:Object=r.pending.ticket;
        need(t.day===day&&(visual?t.scope===VISUAL_SCOPE:!t.hasOwnProperty("scope")),"Different Raid day or scope");
        var restored:Object=LocalRaidResumeDraft.restore(dm,pn,t,r.pending,statsCtor,missionCtor);
        try{bind(dm,pn,t,restored.mission,restored);return true;}catch(e:Error){unbind();throw e;}
        return false;
    }
    // Explicit candidate-only selector read. A capture (or malformed record)
    // is never implicitly resumed, cleared or reinterpreted as a visual map.
    public static function pendingVisualKey(dm:Object,statsCtor:Class,missionCtor:Class):String {
        need(selectorIdle(dm),"Finish the current mission first");
        var r:Object=record(dm);
        if(r.pending===null)return null;
        var t:Object=r.pending.ticket,s:Object=r.pending;
        need(t.scope===VISUAL_SCOPE,"Saved practice belongs to a different scope");
        var pn:Object=OfflineRaidVisualCandidates.review(dm,t.mapKey).plan;
        need(t.day===pn.tier&&t.tier===pn.tier&&s.raidID===pn.raidID&&s.team===pn.team,"Unknown visual Raid map");
        if(s.equipment===LocalRaidResumeDraft.equipment(dm,pn.team))
            LocalRaidResumeDraft.restore(dm,pn,t,s,statsCtor,missionCtor);
        else need(LocalRaidResumeDraft.incompatible(dm,pn,t,s,statsCtor,missionCtor),"Invalid saved visual practice");
        return pn.key;
    }
    // Only the same exact captured map can offer discard, and only when
    // current legal equipment differs from the previously frozen selection.
    // Unknown/corrupt/other-map records are not silently erased.
    public static function incompatible(dm:Object,capture:Object,statsCtor:Class,missionCtor:Class):String {
        need(!owner&&idle(dm),"Finish the current mission first");
        var pn:Object=LocalRaidMapPlan.build(capture),r:Object=record(dm);
        if(r.pending===null)return null;
        var t:Object=r.pending.ticket,s:Object=r.pending;
        if(t.hasOwnProperty("scope")||t.day!==capture.raidDay-1||t.tier!==pn.tier||t.mapKey!==pn.key||s.raidID!==pn.raidID||s.team!==pn.team)return null;
        // Full geometry, progress, typed rows and fingerprint shape validated
        // without applying anything or relaxing the normal resume entry.
        if(!LocalRaidResumeDraft.incompatible(dm,pn,t,s,statsCtor,missionCtor))return null;
        return JSON.stringify(s);
    }
    public static function discardIncompatible(dm:Object,capture:Object,proof:String,statsCtor:Class,missionCtor:Class):Boolean {
        if(!proof||incompatible(dm,capture,statsCtor,missionCtor)!==proof)return false;
        var r:Object=record(dm),t:Object=r.pending.ticket;
        commit(dm,{version:1,sequence:r.sequence,pending:null,last:{id:t.id,mapKey:t.mapKey,outcome:"abort"}});
        return true;
    }
    public static function visualIncompatible(dm:Object,key:String,statsCtor:Class,missionCtor:Class):String {
        if(pendingVisualKey(dm,statsCtor,missionCtor)!==key)return null;
        var r:Object=record(dm),s:Object=r.pending,pn:Object=OfflineRaidVisualCandidates.review(dm,key).plan;
        if(!LocalRaidResumeDraft.incompatible(dm,pn,s.ticket,s,statsCtor,missionCtor))return null;
        return JSON.stringify(s);
    }
    public static function discardVisualIncompatible(dm:Object,key:String,proof:String,statsCtor:Class,missionCtor:Class):Boolean {
        if(!proof||visualIncompatible(dm,key,statsCtor,missionCtor)!==proof)return false;
        var r:Object=record(dm),t:Object=r.pending.ticket;
        commit(dm,{version:1,sequence:r.sequence,pending:null,last:{id:t.id,mapKey:t.mapKey,outcome:"abort"}});
        return true;
    }
    public static function owns(dm:Object):Boolean {
        return owner===dm&&guest(dm)&&ticket!=null&&plan!=null&&dm.myProfile.missionID===ticket.missionID&&
            dm.myProfile.currentStoryID===2&&dm.myProfile.mission_layout===plan.layout&&dm.raidData.isRaidInProgress();
    }
    // Prefix of native saveGuestData, not after the native raw profile rewrite.
    // Native visible refresh orders battleEnded (HP) before handleBattleEnded
    // (progress), while hidden base orders them the other way. Accept either
    // native call only when the exact hostile cell and final HP/ammo agree.
    // Never persist half a battle merely because an animation called save.
    public static function beforeNativeSave(dm:Object,caller:String):Boolean {
        if(owner!==dm||!guest(dm))return false;
        if(!owns(dm)||!rawIdle(dm)||settled)return true;
        var battleSave:Boolean=caller==="missionBaseMap battleEnded"||caller==="missionBaseMap addProgress";
        if(!battleSave&&caller!=="missionBaseMap destroyMapObject")return true;
        var ended:Array=dm.mission_battleEnded_mechsStats,live:Array=dm.myProfile.mission_mechStats;
        if(battleSave){
            // A victory requires its hostile cell to have been committed.
            // Original handleBattleEndedPlayerLostOrQuit copies final HP/ammo
            // and then clears row/column/type only on a changed, returned
            // failed/quit battle. A surviving team must keep that damage,
            // not resurrect on cold resume. Do not mark the enemy defeated.
            var pos:int=(dm.mission_battleRow-1)*plan.columns+dm.mission_battleColumn;
            var completed:Boolean=plan.required.indexOf(pos)>=0&&dm.myProfile.mission_progress.indexOf(pos)>=0;
            var returned:Boolean=caller==="missionBaseMap battleEnded"&&dm.mission_battleEnded===true&&
                dm.mission_battleEnded_playerWon===false&&dm.mission_battleRow===0&&dm.mission_battleColumn===0&&
                dm.mission_battleEnemyType===""&&dm.myProfile.missionMechsAlive()>0;
            if(!ended||(!completed&&!returned))return true;
        }
        if(ended){
            if(ended.length!=live.length)return true;
            for(var i:int=0;i<ended.length;i++)if(ended[i].hp!=live[i].hp||ended[i].bullets!=live[i].bullets||ended[i].rockets!=live[i].rockets)return true;
        }
        try {
            var weekly:Boolean=weeklyActive(),base:Object=weekly?LocalRaidWeeklyNativeStore.read(dm,new Date().time):null;
            var r:Object=weekly?null:record(dm),old:Object=weekly?base.session.checkpoint:r.pending;
            need(old&&matches(old.ticket,ticket),"Foreign Raid checkpoint");
            var s:Object=LocalRaidResumeDraft.snapshot(dm,plan,ticket);
            s.evidence=observed(plan,ticket,old,s,"stable");
            var linked:Boolean=linkReport(s.evidence,old,s,battleSave&&returned);
            if(weekly){
                var tx:Object=LocalRaidWeeklyCoordinator.checkpoint(base.session,base.settlement,base.rotation,new Date().time,s);
                need(tx!==null,"Invalid local weekly Raid checkpoint");
                LocalRaidWeeklyNativeStore.commit(dm,base,tx,baseline.profile);
            }else commit(dm,{version:1,sequence:r.sequence,pending:s,last:r.last});
            if(linked)pendingReport=null;
        }catch(e:Error){
            trace("Raid stable map checkpoint held: "+e.message);
            if(checkpointError!=null)checkpointError(e.message);
        }
        return true;
    }
    // A complete scratch inventory is inserted at the existing per-slot
    // generator hook. It is never allowed to fall through to tutorial pools
    // when an owned native map's identity fails validation.
    public static function opponent(dm:Object,id:Number,slot:int):Boolean {
        if(owner!==dm)return false;
        need(owns(dm)&&!settled&&id==dm.LOCAL_OPPONENT_ID&&slot>=1&&slot<=plan.team,"Unexpected Raid opponent route");
        var position:int=(dm.mission_battleRow-1)*plan.columns+dm.mission_battleColumn;
        var draft:Object=LocalRaidNativeDraft.inventoryForActiveEncounter(dm,plan,ticket,position,dm.battleSubType);
        if(plan.captureEquivalent===false){
            need(weeklyActive()||ticket.scope===VISUAL_SCOPE,"Foreign visual Raid ticket");
            var review:Object=OfflineRaidVisualCandidates.review(dm,ticket.mapKey);
            need(review.plan.key===plan.key&&review.plan.nativeShapeKey===plan.nativeShapeKey&&(review.multiplier===1.5||review.multiplier===2)&&
                (weeklyActive()?weeklyRotation.maps[plan.tier].multiplier===review.multiplier:ticket.day===plan.tier)&&draft.multiplier===1,
                "Untrusted visual Raid multiplier");
            draft.multiplier=review.multiplier;
        }else need((weeklyActive()?weeklyRotation.maps[plan.tier].multiplier===1:!ticket.hasOwnProperty("scope"))&&draft.multiplier===1,
            "Invalid captured Raid multiplier");
        dm["playerData"+id+"Inventory"]=draft.inventory;dm["player"+id+"playerItemIDCounter"]=draft.nextID;
        dm.computerDifficultyMultiplier=draft.multiplier;
        return true;
    }
    public static function team(dm:Object):uint {return owns(dm)?uint(plan.team):0;}
    public static function isSettled(dm:Object):Boolean {return owns(dm)&&settled;}
    // Native local per-fight settlement can otherwise index story 2 in the
    // campaign reward table. The original success callback still owns battle
    // HP/result animation and map return. This is practice: all rewards zero.
    public static function battleResult(dm:Object,screen:Object,result:String,report:Object=null):Boolean {
        if(owner!==dm)return false;
        need(owns(dm)&&!settled&&dm.gameType==2&&dm.battleType=="mission"&&dm.player2PlayerID==dm.LOCAL_OPPONENT_ID,
            "Foreign map fight result");
        need(["youWon","youLost","playerQuit"].indexOf(result)>=0,"Unsupported map fight result");
        stageReport(dm,result,report);
        screen.finishBattleVSComputerSuccess(0,0,0,0,null,dm.myProfile.ladderProgress,null);
        return true;
    }
    // Terminal commit before display; keep native raid status until the map
    // result's Continue callback. Cold restart after terminal returns idle.
    public static function settle(dm:Object,outcome:String,nativeTotal:int=0,nativeRemaining:int=0):Boolean {
        if(!owns(dm)||settled||!rawIdle(dm)||["win","abort","loss"].indexOf(outcome)<0)return false;
        if(outcome==="win"&&!LocalRaidMapPlan.proof(plan,ticket,dm.myProfile,nativeTotal,nativeRemaining))return false;
        var weekly:Boolean=weeklyActive(),base:Object=weekly?LocalRaidWeeklyNativeStore.read(dm,new Date().time):null;
        var r:Object=weekly?null:record(dm),old:Object=weekly?base.session.checkpoint:r.pending;
        if(!old||!matches(old.ticket,ticket))return false;
        // Only native map stats present at terminal, never estimated damage.
        // The native win proof above is independent of evidence completeness.
        var observedState:Object={stats:dm.myProfile.mission_mechStats,progress:dm.myProfile.mission_progress};
        var evidence:Object=observed(plan,ticket,old,observedState,"terminal");
        var linked:Boolean=linkReport(evidence,old,observedState,outcome!=="win");
        if(weekly){
            var terminal:Object=JSON.parse(JSON.stringify(ticket));terminal.outcome=outcome;terminal.evidence=evidence;
            var tx:Object=LocalRaidWeeklyCoordinator.finish(base.session,base.settlement,LocalRaidWeeklyNativeStore.wallet(dm),
                base.rotation,new Date().time,terminal,dm.myProfile,nativeTotal,nativeRemaining);
            need(tx!==null,"Unproved weekly Raid terminal");
            // Shared wallet commit updates baseline.profile after synchronous
            // persistence. Native map result remains zero-grant; never
            // unbind a successful weekly terminal to its older wallet.
            weeklyDisplayTx=LocalRaidWeeklyNativeStore.commit(dm,base,tx,baseline.profile);
            weeklyDisplayTaken=false;
        }else commit(dm,{version:1,sequence:r.sequence,pending:null,last:{id:ticket.id,mapKey:plan.key,outcome:outcome,evidence:evidence}});
        if(linked)pendingReport=null;
        settled=true;return true;
    }
    // Ephemeral display handoff only AFTER commitWeekly returned success.
    // Never reconstruct a receipt from a history entry or from a preview.
    // Root identity and both live/raw wallet must STILL match this committed
    // transaction; no stale/replayed reward, no screen-triggered credits.
    public static function committedWeeklyDisplay(dm:Object,take:Boolean=false):Object {
        if(!owns(dm)||!settled||!weeklyActive()||!weeklyDisplayTx||!rawIdle(dm))return null;
        var tx:Object=weeklyDisplayTx,root:Object=dm.guestSharedObject.data,r:Object=tx.result,w:Object=tx.wallet;
        if(!r||!w||r.outcome!=="win"||r.scored!==true||r.id!==ticket.id||r.week!==ticket.week||
           r.tier!==ticket.tier||r.mapKey!==ticket.mapKey||tx.network!==false||
           root.mechLocalRaidWeeklyV1!==tx.session||root.mechLocalRaidSettlementV1!==tx.settlement||
           !tx.session.weekly.last||tx.session.weekly.last.id!==r.id||tx.session.weekly.last.score!==r.score||
           tx.session.checkpoint!==null||!integer(r.score,1,1000000))return null;
        var live:Object=dm.myProfile,raw:Object=root.profile,f:Object=baseline.profile;
        for each(var k:String in ["gold","tokens","tokens_bonus"]){
            if(w[k]!==live[k]||w[k]!==raw[k]||w[k]!==f[k])return null;
        }
        if(take){
            if(weeklyDisplayTaken||!tx.receipt||tx.displayOnly!==true)return null;
            weeklyDisplayTaken=true;
        }
        return JSON.parse(JSON.stringify(tx));
    }
    public static function release(dm:Object):Boolean {
        if(!isSettled(dm))return false;
        unbind();return true;
    }
    // Native exitScreenSub clears the map before returning to Raid menu.
    // Release only after the terminal committed and the exact native clear;
    // this keeps original raid branch, sound and map/battle cleanup intact.
    public static function releaseAfterNativeClear(dm:Object):Boolean {
        if(owner!==dm||!settled||!rawIdle(dm)||dm.myProfile.missionID!=0||dm.myProfile.mission_layout)return false;
        if(weeklyActive()){
            var base:Object=LocalRaidWeeklyNativeStore.read(dm,new Date().time),s:Object=base.session;
            need(s.checkpoint===null&&s.weekly.last&&s.weekly.last.id===ticket.id&&s.weekly.last.mapKey===ticket.mapKey&&
                s.weekly.last.week===ticket.week&&s.weekly.last.tier===ticket.tier,"Incomplete weekly Raid terminal record");
        }else {
            var r:Object=record(dm);
            need(r.pending===null&&r.last&&r.last.id===ticket.id&&r.last.mapKey===ticket.mapKey,"Incomplete Raid terminal record");
        }
        unbind();return true;
    }
    // Tests and non-UI rollback can use immediate zero-reward finish.
    public static function finish(dm:Object,outcome:String,nativeTotal:int=0,nativeRemaining:int=0):Boolean {
        return settle(dm,outcome,nativeTotal,nativeRemaining)&&release(dm);
    }
}
}
