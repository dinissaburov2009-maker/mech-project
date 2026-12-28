"""fix_admin.py с новым меню (scripts/AdminUI.as), затем мастерская возвращается к оригиналу."""
import struct
import zlib
from pathlib import Path


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Не найдено место для замены: ' + old)
    return text.replace(old, new)


src = Path('scripts/fix_admin.py').read_text(encoding='utf-8')
# Campaign WIN LOOT is presentation-only; the existing reward settlement stays authoritative.
src = once(src, 'public static function campaignValue(field:int, story:int=-1, location:int=-1, mode:int=0):Number {',
    'public static function campaignValue(field:int, story:int=-1, location:int=-1, mode:int=0):Number {\n        if(field>=9&&field<=13)return LocalCampaignMapLedger.value(field,story,location);')
# The native single terminal already prevents duplicate payout. Add only
# earned structure gold (not the displayed core ledger a second time).
src = once(src, 'if (field==5) return row[1]+Math.floor(Math.random()*(row[2]-row[1]+1));',
    'if (field==5) return row[1]+Math.floor(Math.random()*(row[2]-row[1]+1))+LocalCampaignMapLedger.value(14,-1,-1);')
# APK economy: exact initial-tier IDs, not the pre-v38 legacy pool.
shop_start = src.index('            var pool:Array=[];\n            for each(var it:Object in data.itemsDB)')
shop_end = src.index('            if (!pool.length)', shop_start)
src = src[:shop_start] + '            var pool:Array=OfflineCatalog.boxPool(free||unclaimed&&id==1000);\n' + src[shop_end:]
# Choose rarity first using documented local estimate, then uniform ID.
src = once(src, 'var itemID:int=pool[int(Math.random()*pool.length)];',
    'var itemID:int=earnedCampaign?int(earnedCampaign[j]):savedCards?int(savedCards[j]):timedFortune?OfflineCatalog.campaignFortunePick(Math.random(),Math.random()):unclaimed&&id==1000?OfflineCatalog.campaignMixPick(Math.random(),Math.random()):OfflineCatalog.boxPick(free,id==5,Math.random(),Math.random());')
# Extend only the APK's existing atomic native unclaimed-box transaction.
# Predetermined cards are queued with the season close (no claim reroll).
src = once(src, 'else if (unclaimed && id==1000) {}', 'else if (unclaimed && (id==1000||LocalArenaSeason.isRewardID(id)||LocalCampaignLoot.claimable(data,id)||LocalPendingBoxes.claimable(data,id))) {}')
src = once(src, 'if (unclaimed && prof.getFreePackageAmount(1000)<1) throw Error("No unclaimed MIX box");',
    'if (unclaimed && prof.getFreePackageAmount(id)<1) throw Error("No unclaimed box");')
src = once(src, 'var num:int=id==5 ? 5 : 1;', 'var seasonCards:Array=unclaimed&&LocalArenaSeason.isRewardID(id)?LocalArenaSeason.peekReward(data,id):null;\n            var seasonBackup:Array=seasonCards?LocalArenaSeason.backupRewards(data):null;\n            var earnedCampaign:Array=unclaimed?LocalCampaignLoot.cards(data,id):null;\n            var queueBefore:*=data.guestSharedObject.data.mechCampaignBoxQueue;\n            var arenaMixCards:Array=unclaimed&&!earnedCampaign&&id==1000?LocalArenaEconomy.peekMix(data):null;\n            var mixBackup:Array=arenaMixCards?LocalArenaEconomy.backupMix(data):null;\n            var pendingCards:Array=unclaimed&&!seasonCards&&!earnedCampaign&&!arenaMixCards?LocalPendingBoxes.peek(data,id):null;\n            var pendingBefore:*=LocalPendingBoxes.backup(data);\n            var savedCards:Array=seasonCards?seasonCards:earnedCampaign?earnedCampaign:arenaMixCards?arenaMixCards:pendingCards;\n            var num:int=savedCards?savedCards.length:unclaimed&&id==1000?3:id==5 ? 5 : 1;')
src = once(src, 'if(int(prof.freePackages[k])==1000){prof.freePackages.splice(k,1);break;}', 'if(int(prof.freePackages[k])==id){prof.freePackages.splice(k,1);break;}\n                    if(seasonCards)LocalArenaSeason.consumeReward(data,id);\n                    if(arenaMixCards)LocalArenaEconomy.consumeMix(data);\n                    if(earnedCampaign)LocalCampaignLoot.consume(data,id);\n                    if(pendingCards)LocalPendingBoxes.consume(data,id);')
src = once(src, 'prof.newItemsPurchased.length=oldNew;prof.freePackages=packages;', 'prof.newItemsPurchased.length=oldNew;prof.freePackages=packages;\n                LocalPendingBoxes.restore(data,pendingBefore);\n                if(seasonBackup)LocalArenaSeason.restoreRewards(data,seasonBackup);\n                if(mixBackup)LocalArenaEconomy.restoreMix(data,mixBackup);\n                if(queueBefore===undefined)delete data.guestSharedObject.data.mechCampaignBoxQueue;else data.guestSharedObject.data.mechCampaignBoxQueue=queueBefore;')
src = once(src, 'replace_method(start,end,header,code[:2]+guard+route+code[2:],rest)', """
    season=b''.join(b'\\xd1\\x25'+game.enc(i)+game.jump(len(route),0x14)+route for i in range(500,509))
    q,=[i for i,v in names.items() if v[2]=='localCampaignLootClaimable']
    fortune=b'\\x60'+game.enc(cls)+b'\\xd1\\x46'+game.enc(q)+b'\\x01'+game.jump(len(route),0x12)+route
    replace_method(start,end,header,code[:2]+guard+route+season+fortune+code[2:],rest)""".lstrip())

# Rewrite only the APK factory implementation. The web build keeps its
# original --base-only implementation until its own catalog is migrated.
src = once(src, 'local.replace("__BASE_RULES__"', 'apk_factory(local).replace("__BASE_RULES__"')

def apk_factory(local):
    first = local.index('        var pool:Array = [];', local.index('private static function craft('))
    last = local.index('        check(pool.length>0,', first)
    local = local[:first] + '        var pool:Array = OfflineCatalog.factoryPool(recipe);\n' + local[last:]
    return once(local, 'var pick:Object = pool[int(Math.random()*pool.length)];\n            result.push(pick.itemID);',
                'var pick:int = OfflineCatalog.factoryPick(recipe,Math.random());\n            check(pool.indexOf(pick)>=0&&dm.itemsDB[pick]!=null, "missing original factory item");\n            result.push(pick);')

# Native completion (tutorial 7 -> 8) writes the guest profile after granting
# the two base tutorial items. Capture the authored factory before that exact
# native save, retaining original control-flow and all other tutorial writes.
src = once(src, '    # Native saveGuestData used to clear/flush the whole SOL before writing', """    start,end,header,code,rest=method('BMTutorialManager','setTutorialLevel')
    save=bytes.fromhex('60852b2ca3454fd53a01')
    assert code.count(save)==1 and code.endswith(save+b'\\x47') and rest==b'\\x00' and names[7509][2]=='saveGuestData'
    at=code.index(save)
    replace_method(start,end,header,game.extend_at(code,at,at+len(save),dispatch(124,0),before=True),rest)
    # Native saveGuestData used to clear/flush the whole SOL before writing""")

src = once(src, 'import flash.display.Sprite;', 'import flash.display.Sprite;\nimport flash.desktop.Clipboard;\nimport flash.desktop.ClipboardFormats;')
# Original Titan preview uses an explicit, local-clan-gated candidate table.
src = once(src, '        var row:Array;\n        try {\n            if (!missions)', '        if(field==9){var titanData:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();return LocalTitanTicketBridge.preview(titanData,story,location,mode);}\n        var row:Array;\n        try {\n            if (!missions)')

src = once(src, '    private static const QUESTS:String', """    public static function get localEarlyPveInterface():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return dm.playingVSComputer && !(LocalArenaMatch.battleRunning && dm.player1PlayerID==dm.LOCAL_PLAYER_ID && dm.battleType=="regular");
    }
    public static function localUpgradeTarget(manager:Object):Array { return LocalUpgradeResult.target(manager); }
    public static function localTransformOutline(clip:Object,rarityColor:uint):Object { return LocalUpgradeResult.outline(clip,rarityColor); }
    public static function localUpgradeClick(manager:Object,event:MouseEvent):Boolean { return LocalUpgradeResult.click(manager,event); }
    public static function tripleNoop():void {}
    public static function tripleFilteredBonus(db:Object):Object { return TripleEclipse.bonusData(db); }
    public static function campaignBoss(story:int,location:int,name:String,mode:int):Object {
        return OfflineBosses.boss(story,location,name,mode);
    }
    public static function bossColor(name:String):int { return OfflineBosses.color(name); }
    public static function localRaidMapSaveGuard(dm:Object,caller:String):Boolean { return LocalRaidMapSession.beforeNativeSave(dm,caller); }
    public static function localRaidMapActive():Boolean { return LocalRaidMapSession.owns(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance()); }
    public static function localRaidMapTeam(dm:Object):uint { return LocalRaidMapSession.team(dm); }
    public static function localRaidMapBossLegacy(dm:Object):Boolean { return LocalRaidMapPilot.bossUsesLegacy(dm); }
    public static function localRaidMapWin(screen:Object):Boolean { return LocalRaidMapPilot.win(screen); }
    public static function localRaidEarnedPrizes(screen:Object):Boolean { return LocalRaidMapPilot.showEarnedPrizes(screen); }
    public static function localRaidResultScore():uint { return LocalRaidMapPilot.displayedScore(); }
    public static function tryCampaignOpponent(dm:Object,id:Number,mech:int):Boolean {
        if(LocalRaidMapSession.opponent(dm,id,mech))return true;
        if(LocalArenaMatch.wantsOpponent(dm,id,mech))return LocalArenaMatch.prepareOpponent(dm,id,mech);
        if(LocalCampaignTeam.beforeOpponent(dm,id,mech))return true;
        return OfflineOpponents.prepare(dm,id,mech)||LocalCampaignTeam.copyExtra(dm,id,mech);
    }
    public static function wrapLocalVS(screen:Object,callback:Function):Function {
        return LocalArenaReplay.isPlaying()?LocalArenaReplay.wrapVS(screen,callback):LocalVS.wrap(screen,callback);
    }
    public static function finishArenaLocal(screen:Object,result:String,report:Object=null):Boolean { return LocalRaidMapSession.battleResult(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),screen,result,report)||LocalArenaMatch.finishLocally(screen,result); }
    public static function returnArenaLobby(dm:Object):Boolean { return LocalArenaMatch.returnLobby(dm); }
    public static function continueArenaResult(screen:Object):Boolean { return LocalArenaMatch.continueResult(screen); }
    public static function upgradeLocalArenaSkill(id:uint,callback:Function):void { LocalArenaEconomy.upgrade(id,callback); }
    public static function localArenaVSPreview(dm:Object,min:Number,max:Number):Object { return LocalArenaMatch.vsPreview(dm,min,max); }
    public static function localArenaVSCancel(vs:Object):int {
        var replay:int=LocalArenaReplay.cancelVS(vs);return replay?replay:LocalArenaMatch.vsCancel(vs);
    }
    public static function localArenaVSTip(dm:Object):String { return LocalArenaMatch.vsTip(dm); }
    public static function localArenaResultIsRanked():Boolean { return LocalArenaMatch.rankedResult; }
    // Classify only the native end-event's PVP-bot branch; never alter
    // guest engine type or campaign mission analytics or settlement.
    public static function localArenaEndAnalyticsPvpBot(dm:Object):Boolean {
        var nativeData:Object=Object(getDefinitionByName(PKG+"BMDataManager"));
        return dm.gameType==nativeData.GAME_TYPE_PVP ||
            (LocalArenaMatch.rankedResult&&dm.gameType==2&&dm.battleType=="regular"&&
            dm.battleSubType=="mech"&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&
            dm.player2PlayerID==dm.LOCAL_OPPONENT_ID);
    }
    // Native end analytics expects a story/slot for ordinary PVE. Local
    // Raid practice is a regular guest fight with no campaign map. Original
    // active Raid already returns before mission analytics; do likewise
    // ONLY for the settled unranked local captured practice result.
    public static function localRaidPracticeSkipAnalytics():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return LocalArenaMatch.raidPracticeResult && dm.player1PlayerID==dm.LOCAL_PLAYER_ID &&
            dm.player2PlayerID==dm.LOCAL_OPPONENT_ID && dm.battleType=="regular" &&
            dm.myProfile!=null && dm.myProfile.missionID==0;
    }
    public static function localArenaFullCombat():Boolean {
        return LocalArenaMatch.fullCombat(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance());
    }
    // Camera invalidation only: no step/position or manual zoom mutation.
    public static function localBattleCameraRefresh():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        if(LocalArenaReplay.isPlaying())return false;
        if(LocalArenaMatch.battleRunning&&LocalArenaMatch.fullCombat(dm))return true;
        return dm.gameType==2&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.player2PlayerID==dm.LOCAL_OPPONENT_ID&&
            dm.battleType=="mission"&&dm.myProfile!=null&&dm.myProfile.missionID>0&&
            dm.raidData!=null&&!dm.raidData.isRaidInProgress()&&
            !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    // The original first-five-win HP overrides are training-era values. A
    // post-tutorial local team or high-level 1v1 replay can lack those wins (e.g. ADMIN).
    // Only the switch's read is normalized; the actual profile, mission damage
    // reduction, native difficulty multiplier and every other mode stay intact.
    // Only the three active-mech selection/view call sites read this getter. The global native resolver remains
    // unchanged because local guest saves deliberately use tutorial-PVE type.
    public static function get isCampaign():Boolean {
        var nativeResolver:Object=Object(getDefinitionByName("net.battleMechsMulti.data.BattleTypeResolver"));
        if(nativeResolver.isCampaign)return true;
        return LocalCampaignTeam.isMissionBattle(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance());
    }
    public static function get winsVSComputer():uint {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        var p:Object=dm.myProfile,wins:uint=uint(p.winsVSComputer);
        if(wins<5&&dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&dm.battleType=="mission"&&
           !dm.raidData.isRaidInProgress()&&!Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive()&&
           ((p.currentStoryID==1&&dm.battleMechsPerPlayer==2)||(p.currentStoryID==3&&dm.battleMechsPerPlayer==3)||
            (p.currentStoryID==0&&p.level>4&&p.currentMissionSlot>2&&dm.battleMechsPerPlayer==1)))return 5;
        return wins;
    }
    public static function localArenaSkipOpponentOverride():Boolean {
        return localArenaFullCombat() || Object(getDefinitionByName("net.battleMechsMulti.data.BattleTypeResolver")).isClanBoss;
    }
    public static function localArenaSkipDefenderFloor():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return LocalArenaMatch.fullCombat(dm) || dm.gameType!=2;
    }
    public static function localArenaSkipDamageFloor():Boolean {
        return localArenaFullCombat() || !Object(getDefinitionByName(PKG+"BMTutorialManager")).gi().isTutorialActive();
    }
    public static function localArenaSkipForcedMove():Boolean {
        // Native outer !userAutopilot branch has already checked that this
        // is the computer opponent. Its opponentProfile is dm.myProfile.
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return LocalArenaMatch.fullCombat(dm) || dm.myProfile.winsVSComputer!=0;
    }
    public static function localArenaRankedDumbRatio(pid:Number,battle:Object,own:Object,other:Object):int {return LocalArenaMatch.rankedDumbRatio(pid,battle,own,other);}
    public static function localArenaRankedWeapon(pid:Number,battle:Object):Object {return LocalArenaMatch.rankedWeapon(pid,battle);}
    public static function localArenaRankedSwitch(pid:Number,caller:String):Boolean {return LocalArenaMatch.rankedSwitch(pid,caller);}
    public static function localArenaTeamCount(dm:Object,type:String,subType:String):uint {
        return LocalArenaMatch.nativeTeamCount(dm,type,subType);
    }
    public static function localArenaPickSlots(vs:Object,player:int):Array {
        return LocalArenaMatch.pickSlots(vs,player);
    }
    public static function localArenaConfirmPick(dm:Object,slots:Array):Boolean {
        return LocalArenaMatch.confirmPick(dm,slots);
    }
    public static function localArenaSetPickLimit(vs:Object,count:int):Boolean {
        return LocalArenaMatch.setNativePickLimit(vs,count);
    }
    public static function localArenaOrder(positions:Array):Boolean {
        return LocalArenaOrder.reorder(positions);
    }
    public static function localArenaTooltipMech(pid:Number,player:Object):Object {
        return LocalArenaMatch.tooltipMech(pid,player);
    }
    public static function resumeLocalCampaign(screen:Object):Boolean { return LocalCampaignResume.open(screen); }
    public static function recordLocalCampaign(dm:Object):void { LocalCampaignTeam.prepareSoloMap(dm); LocalBossMap.prepare(dm); LocalCampaignResume.record(dm); LocalTitanTicketBridge.beginCreated(dm); }
    public static function localArenaEarnedPrizes(r:Object):Boolean {return LocalArenaMatch.showEarnedPrizes(r);}
    public static function localGhostAvatarPve():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return dm.playingVSComputer&&!LocalArenaMatch.ghostVisuals(dm);
    }
    public static function localGhostNameBitmap(top:Object,player:Number,texts:Array):Boolean {
        return LocalArenaMatch.ghostNameBitmap(top,player,texts);
    }
    public static function localArenaHudType():uint {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        if(LocalArenaReplay.isPlaying()&&!LocalArenaReplay.hasRecordedRanks())return 0; // hide unknown legacy replay badges
        return LocalArenaMatch.competitiveHud(dm)?6:dm.gameType;
    }
    public static function localArenaHudListRank():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return !LocalArenaMatch.competitiveHud(dm)&&dm.showRankingListPosition();
    }
    public static function localArenaRewardClass():Class {return LocalArenaMatch.resultClass();}
    public static function localArenaPremiumActive():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return LocalArenaMatch.rankedResult?LocalArenaMatch.paidPremium:dm.isPremiumAccountActive();
    }
    public static function localArenaBlockBonus():Boolean {return LocalArenaMatch.blockOfflineBonus();}
    public static function localArenaHidePveControls():void {LocalArenaMatch.hidePveControls();}
    public static function localArenaCloseSettled(screen:Object):Boolean {return LocalArenaMatch.closeSettledBattle(screen);}
    public static function localArenaSurrenderConfirmed(screen:Object):Boolean {return LocalArenaMatch.surrenderConfirmed(screen);}
    // Local guest Arena may swap native mech views while an emote is tapped.
    // Keep the authored message selection/bubble, skip only unavailable
    // visual body/animation access. Never suppress errors in unrelated modes.
    private static function localArenaTauntScope(battle:Object):Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        var sm:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance();
        return LocalArenaMatch.battleRunning&&LocalArenaMatch.fullCombat(dm)&&sm.screenBattle===battle;
    }
    public static function localArenaTauntView(battle:Object,row:Object):Object {
        if(!localArenaTauntScope(battle))return row.mechView;
        if(!row||!row.mechView||!row.mechView.parent||!row.mechView.torso)return null;
        return row.mechView;
    }
    public static function localArenaTauntAnimations(battle:Object,view:Object):Array {
        var local:Boolean=localArenaTauntScope(battle);
        if(local&&(!view||!view.parent||!view.torso))return ["local-view-unavailable"];
        var animations:Array=view.getActiveAnimations();
        return local&&!animations?["local-view-unavailable"]:animations;
    }


    public static function localArenaVisualReward(r:Object):Boolean {return LocalArenaMatch.isVisualReward(r);}
    public static function localCampaignLootBefore(dm:Object,story:int,loot:Array):void {LocalCampaignLoot.beforeCompletion(dm,story,loot);}
    public static function localCampaignLootStage(reward:Object):void {LocalCampaignLoot.stage(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),reward);}
    public static function localCampaignLootVisual(dm:Object,reward:Object):void {LocalCampaignLoot.addVisualPackages(dm,reward);}
    public static function localCampaignLootClaimable(id:int):Boolean {return LocalCampaignLoot.claimable(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),id);}
    public static function localCampaignOpenChapterBox(id:int):void {shop(51,{refresh:function():void{}},id,1);}
    public static function localCampaignChapterClaimed(screen:Object,loc:Object):Boolean {
        try {
            var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
            return dm.player1PlayerID==dm.LOCAL_PLAYER_ID&&loc.type==2&&dm.myProfile.getNormalMapProgress(screen.storyID)[loc.locationID]=="v";
        } catch(e:Error){}
        return false;
    }
    public static function localCampaignWorldBox(screen:Object,loc:Object):Boolean {
        try {return LocalCampaignLoot.worldBox(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),screen,loc);}
        catch(e:Error){LocalBase.status="Chapter error: "+e.message;}
        return true;
    }

    public static function localCampaignMapAssetName(library:String,name:String):String {return LocalCampaignTeam.mapAssetName(library,name);}
    public static function localCampaignFuelValue(field:int):uint {return LocalArenaEconomy.fuelValue(field);}
    public static function localArenaSkillAllowedID(pid:uint):uint {return LocalArenaEconomy.allowedPlayerID(pid);}
    public static function localArenaWorkshopSummary(panel:Object,structure:Object):void {LocalArenaEconomy.showWorkshopMech(panel,structure);}
    public static function localArenaTurnClockStart(battle:Object):void {LocalArenaTurnClock.start(battle);}
    public static function localArenaTurnClockExpired(battle:Object):Boolean {return LocalArenaTurnClock.expired(battle);}
    public static function localArenaTurnClockBoundary(battle:Object):Boolean {return LocalArenaTurnClock.boundary(battle);}
    public static function localReplayCaptureStart(b:Object,t:Object):void {LocalArenaReplay.start(b,t);}
    public static function localReplayCaptureAction(a:Object,t:Object,abilities:Array,turn:Number):void {LocalArenaReplay.action(a,t,abilities,turn);}
    public static function localReplayIsPlaying():Boolean {return LocalArenaReplay.isPlaying();}
    public static function localReplayPlay(id:uint):Boolean {return LocalArenaReplay.play(id);}
    public static function localReplayEnd(b:Object):Boolean {return LocalArenaReplay.end(b);}
    public static function localReplayList():Boolean {return LocalArenaReplay.localList();}
    public static function localArenaPickerTrace(vs:Object,step:int,a:*,b:*):void {LocalArenaMatch.traceNativePicker(vs,step,a,b);}
    // Native mobile pointer effects collect controls by screen/button name.
    // A screen transition can invalidate the receiver before the queue is
    // dispatched, especially a mouse-up from the previous screen. Retain the
    // actual owner/target/core identity, and skip only non-live receivers.
    private static function localNativeEffectTarget(sm:Object,ref:Object):Object {
        if(!sm||!ref||!ref.screen||!ref.button||!sm.isScreenOpened(ref.screen))return null;
        var owner:Object=sm[ref.screen];
        if(!owner||!owner.parent||!owner.stage||!(ref.button in owner))return null;
        var target:Object=owner[ref.button];
        if(!target||!target.parent||!target.stage||!("buttonCore" in target)||!target.buttonCore)return null;
        return {owner:owner,target:target,core:target.buttonCore};
    }
    public static function localNativeMouseDownEffect(sm:Object,ref:Object,tracked:Array):void {
        var hit:Object=localNativeEffectTarget(sm,ref);
        if(!hit)return;
        hit.core.hitAreaMouseDownSub();
        // A real native callback may close/rebuild the screen synchronously.
        var after:Object=localNativeEffectTarget(sm,ref);
        if(!after||after.owner!==hit.owner||after.target!==hit.target||after.core!==hit.core)return;
        tracked.push({screen:ref.screen,button:ref.button,owner:hit.owner,target:hit.target,core:hit.core});
    }
    public static function localNativeMouseUpEffect(sm:Object,ref:Object):void {
        var hit:Object=localNativeEffectTarget(sm,ref);
        if(!hit)return;
        // Fresh mouse-up hits have name-only descriptors. A pressed target
        // retained from mouse-down must never resolve to a replacement view.
        if(ref.hasOwnProperty("owner")&&(ref.owner!==hit.owner||ref.target!==hit.target||ref.core!==hit.core))return;
        hit.core.hitAreaMouseUpSub();
    }
    public static function localNativeTopBarXPTooltip(sm:Object,xp:Boolean):Boolean {
        var top:Object=sm.screenTopBar;
        if(!top||!top.parent||!top.stage)return false;
        var holder:Object=top.mcLevelAndXp;
        // Native TopBarClone2 (Base) intentionally has no XP holder.
        if(!holder||!holder.parent)return false;
        return sm.isSpriteInCoordinates(xp?holder.mcTooltip_XP:holder.mcTooltip_level,holder.x,holder.y);
    }
    public static function localLevelRewardClaim(row:Object):Boolean {return LocalLevelRewards.claim(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),row);}
    public static function get localRankedInitialPveAP():Boolean {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return dm.playingVSComputer&&!LocalArenaMatch.rankedOpeningActive(dm);
    }
    public static function localNewsPrepare():Boolean {
        return LocalNews.prepare(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance());
    }
    public static function localNewsGuest():Boolean {
        return LocalNews.guest(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance());
    }
    public static function get localNewsProfileID():Number {
        var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();
        return LocalNews.guest(dm)?dm.LOCAL_PLAYER_ID:dm.ONLINE_PLAYER_ID;
    }
    private static const QUESTS:String""")

src = once(src, '    public static function consumeQuestReward(owner:Object,row:Object):Boolean {',
    '    public static function consumeQuestReward(owner:Object,row:Object):Boolean {\n        if(LocalDaily.consume(owner,row))return true;')
# Opt-in persistence/binder diagnostic only. The existing native op74 runs
# after raw profile construction and before its flush; op75 after the legacy
# load route sets bonus=tokens. Do not activate weekly settlement here.
src = once(src, '    public static function bindQuestReward(reward:Object,owner:Object,rows:Array):void {',
    '    public static function bindQuestReward(reward:Object,owner:Object,rows:Array):void {\n        if(LocalRaidPrepaidRewards.bind(reward,owner,rows))return;')
src = once(src, '        if(!owner||!row||!prepaidQuestOwners[owner]||prepaidQuestRows[row]!==prepaidQuestOwners[owner])return false;',
    '        if(!LocalRaidPrepaidRewards.consume(owner,row)&&(!owner||!row||!prepaidQuestOwners[owner]||prepaidQuestRows[row]!==prepaidQuestOwners[owner]))return false;')
src = once(src, '    private static const QUESTS:String', """    private static const RAID_WALLET_LAB:Boolean=__RAID_WALLET_LAB__;
    private static function raidBonusSnapshot(dm:Object,restore:Boolean):void {
        if(!RAID_WALLET_LAB||!dm||!dm.guestSharedObject||!dm.guestSharedObject.data.profile)return;
        var raw:Object=dm.guestSharedObject.data.profile,live:Object=dm["player"+dm.LOCAL_PLAYER_ID+"Profile"];
        if(!live)return;
        try {
            if(restore)LocalRaidDurableWallet.restoreBonus(raw,live);
            else LocalRaidDurableWallet.saveBonus(raw,live);
        }catch(e:Error){trace("Raid wallet LAB deferred: "+e.message);}
    }
    private static const QUESTS:String""")
src = src.replace('__RAID_WALLET_LAB__','true' if __import__('os').environ.get('MECH_RAID_WALLET_LAB')=='1' else 'false')
src = once(src, '    private static const RAID_WALLET_LAB:Boolean=', '    private static const RAID_CLAIM_LAB:Boolean=__RAID_CLAIM_LAB__;\n    private static const RAID_WALLET_LAB:Boolean=')
src = src.replace('__RAID_CLAIM_LAB__','true' if __import__('os').environ.get('MECH_RAID_WALLET_LAB')=='1' and __import__('os').environ.get('MECH_RAID_CLAIM_LAB')=='1' else 'false')



ui = Path('scripts/AdminUI.as').read_text(encoding='utf-8')
# Native ADMIN UI now resolves imported exact-level records directly.
src = once(src, '    local = Path("scripts/LocalBase.as")', """    from offline_catalog import generate
    from triple_eclipse import generate as generate_triple
    Path(work + "/admin/TripleEclipse.as").write_text(generate_triple(), encoding="utf-8")
    tripleArt=Path(work + "/admin/com/supermechs/itemsLibrary2")
    tripleArt.mkdir(parents=True,exist_ok=True)
    for symbol in ("topTripleEclipseD","topTripleEclipseE","topTripleEclipseD_mask","topTripleEclipseE_mask"):
        (tripleArt / (symbol+".as")).write_text(Path("scripts/triple_eclipse/"+symbol+".as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/OfflineCatalog.as").write_text(generate(), encoding="utf-8")
    from offline_bosses import generate as generate_bosses
    Path(work + "/admin/OfflineBosses.as").write_text(generate_bosses(), encoding="utf-8")
    from offline_vehicles import generate as generate_vehicles
    Path(work + "/admin/OfflineVehicles.as").write_text(generate_vehicles(),encoding="utf-8")
    Path(work + "/admin/OfflineOpponents.as").write_text(Path("scripts/OfflineOpponents.as").read_text(encoding="utf-8"), encoding="utf-8")
    Path(work + "/admin/LocalArena.as").write_text(Path("scripts/LocalArena.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaAchievements.as").write_text(Path("scripts/LocalArenaAchievements.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaOrder.as").write_text(Path("scripts/LocalArenaOrder.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaReplay.as").write_text(Path("scripts/LocalArenaReplay.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaReplayWatched.as").write_text(Path("scripts/LocalArenaReplayWatched.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaChat.as").write_text(Path("scripts/LocalArenaChat.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaGhost.as").write_text(Path("scripts/LocalArenaGhost.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaMatch.as").write_text(Path("scripts/LocalArenaMatch.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaTactics.as").write_text(Path("scripts/LocalArenaTactics.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaTurnClock.as").write_text(Path("scripts/LocalArenaTurnClock.as").read_text(encoding="utf-8"),encoding="utf-8")
    from offline_arena_bots import generate as generate_arena_bots
    Path(work + "/admin/LocalArenaBotData.as").write_text(generate_arena_bots(),encoding="utf-8")
    Path(work + "/admin/LocalArenaBots.as").write_text(Path("scripts/LocalArenaBots.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaGhostPanel.as").write_text(Path("scripts/LocalArenaGhostPanel.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaLeague.as").write_text(Path("scripts/LocalArenaLeague.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaPopulation.as").write_text(Path("scripts/LocalArenaPopulation.as").read_text(encoding="utf-8"),encoding="utf-8")
    seasonRules=json.loads(Path("data/local_arena_season_rewards.json").read_text(encoding="utf-8"))
    tiers=seasonRules["tiers"]
    assert seasonRules["version"]==1 and len(tiers)==9
    assert all(len(r)==5 and sum(r[2])==100 and sum(r[4])==100 and 0<=r[3]<=100 and min(r[2]+r[4])>=0 for r in tiers)
    Path(work + "/admin/LocalArenaSeason.as").write_text(Path("scripts/LocalArenaSeason.as").read_text(encoding="utf-8").replace("__SEASON_REWARD_TIERS__",json.dumps(tiers,separators=(",",":"))),encoding="utf-8")
    Path(work + "/admin/LocalArenaSeasonCeremonyDraft.as").write_text(Path("scripts/LocalArenaSeasonCeremonyDraft.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalArenaSeasonCeremony.as").write_text(Path("scripts/LocalArenaSeasonCeremony.as").read_text(encoding="utf-8").replace("ENABLED:Boolean=false;","ENABLED:Boolean="+("true" if os.environ.get("MECH_ARENA_SEASON_CEREMONY_LAB")=="1" else "false")+";"),encoding="utf-8")
    Path(work + "/admin/LocalBattleRecovery.as").write_text(Path("scripts/LocalBattleRecovery.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalCampaignFinish.as").write_text(Path("scripts/LocalCampaignFinish.as").read_text(encoding="utf-8"),encoding="utf-8")
    from offline_raid import generate as generate_raid
    Path(work + "/admin/OfflineRaid.as").write_text(generate_raid(),encoding="utf-8")
    from raid468_reference import generate as generate_raid468
    Path(work + "/admin/OfflineRaid468.as").write_text(generate_raid468(),encoding="utf-8")
    Path(work + "/admin/LocalRaidPanel.as").write_text(Path("scripts/LocalRaidPanel.as").read_text(encoding="utf-8").replace("MAP_PILOT:Boolean=false;", "MAP_PILOT:Boolean="+("true" if os.environ.get("MECH_RAID_MAP_LAB")=="1" else "false")+";").replace("MAP_PILOT_TIER4:Boolean=false;", "MAP_PILOT_TIER4:Boolean="+("true" if os.environ.get("MECH_RAID_MAP_LAB")=="1" and os.environ.get("MECH_RAID_MAP_LAB_CAPTURE")=="467" else "false")+";").replace("VISUAL_PILOT:Boolean=false;", "VISUAL_PILOT:Boolean="+("true" if os.environ.get("MECH_RAID_VISUAL_LAB")=="1" else "false")+";"),encoding="utf-8")
    for raidSource in ("LocalRaidMapPlan","LocalRaidNativeDraft","LocalRaidResumeDraft","LocalRaidMapSession","LocalRaidMapPilot","LocalRaidBattleReportEvidence","LocalRaidVisualCandidateDraft","OfflineRaidVisualCandidates","LocalRaidPrepaidRewards","LocalRaidDurableWallet","LocalRaidSettlementDraft","LocalRaidProgress","LocalRaidClaimPanel","LocalRaidWeeklyCoordinator","LocalRaidWeeklyDraft","LocalRaidCalendar","LocalRaidScoreEstimator","LocalRaidBenchmarkPolicy","LocalRaidFirstClearEconomy"):
        Path(work + "/admin/"+raidSource+".as").write_text(Path("scripts/"+raidSource+".as").read_text(encoding="utf-8"),encoding="utf-8")
    raid_weekly_enabled=all(os.environ.get(k)=="1" for k in ("MECH_RAID_WEEKLY_LAB","MECH_RAID_WALLET_LAB","MECH_RAID_CLAIM_LAB","MECH_RAID_VISUAL_LAB"))
    raid_first_display_enabled=raid_weekly_enabled and os.environ.get("MECH_RAID_FIRST_CLEAR_PRESENTATION_LAB")=="1"
    Path(work + "/admin/LocalRaidMapPilot.as").write_text(Path("scripts/LocalRaidMapPilot.as").read_text(encoding="utf-8").replace("FIRST_CLEAR_PRESENTATION:Boolean=false;","FIRST_CLEAR_PRESENTATION:Boolean="+("true" if raid_first_display_enabled else "false")+";"),encoding="utf-8")
    Path(work + "/admin/LocalRaidWeeklyNativeStore.as").write_text(Path("scripts/LocalRaidWeeklyNativeStore.as").read_text(encoding="utf-8").replace("ENABLED:Boolean=false;","ENABLED:Boolean="+("true" if raid_weekly_enabled else "false")+";"),encoding="utf-8")
    Path(work + "/admin/LocalDifficultyTouch.as").write_text(Path("scripts/LocalDifficultyTouch.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalClanPanel.as").write_text(Path("scripts/LocalClanPanel.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalClanNativeShell.as").write_text(Path("scripts/LocalClanNativeShell.as").read_text(encoding="utf-8").replace("ENABLED:Boolean=false;","ENABLED:Boolean="+("true" if os.environ.get("MECH_CLAN_NATIVE_LAB")=="1" else "false")+";"),encoding="utf-8")
    Path(work + "/admin/LocalClanShopCatalog.as").write_text(Path("scripts/LocalClanShopCatalog.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalClanShopPreview.as").write_text(Path("scripts/LocalClanShopPreview.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalClanRewards.as").write_text(Path("scripts/LocalClanRewards.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalCampaignResume.as").write_text(Path("scripts/LocalCampaignResume.as").read_text(encoding="utf-8"),encoding="utf-8")
    import csv
    observed={}
    with open("data/campaign_element_observations.csv",newline="",encoding="utf-8") as file:
        for record in csv.DictReader(file):
            story,chapter,number,element=(int(record[k]) for k in ("story","chapter","mission","damage_type"))
            path=record["path"]
            key=f"{story}:{chapter}:{path}:{number}"
            assert story in (1,3) and 1<=chapter<=7 and path in ("main","side") and number>0 and element in (1,2,3) and key not in observed
            observed[key]=element
    from campaign_map_observations import layouts as observed_layouts
    layout_table=observed_layouts()
    team=Path("scripts/LocalCampaignTeam.as").read_text(encoding="utf-8")
    Path(work + "/admin/LocalCampaignTeam.as").write_text(team.replace("__CAMPAIGN_ELEMENT_TABLE__",json.dumps(observed,separators=(",",":"))).replace("__CAMPAIGN_LAYOUT_TABLE__",json.dumps(layout_table,separators=(",",":"))),encoding="utf-8")
    Path(work + "/admin/LocalBossMap.as").write_text(Path("scripts/LocalBossMap.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/OfflineTitanTickets.as").write_text(Path("scripts/OfflineTitanTickets.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalTitanTicketLedger.as").write_text(Path("scripts/LocalTitanTicketLedger.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalTitanTicketBridge.as").write_text(Path("scripts/LocalTitanTicketBridge.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalCampaignLoot.as").write_text(Path("scripts/LocalCampaignLoot.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalCampaignMapLedger.as").write_text(Path("scripts/LocalCampaignMapLedger.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalLevelRewards.as").write_text(Path("scripts/LocalLevelRewards.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalNews.as").write_text(Path("scripts/LocalNews.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalTutorialStarter.as").write_text(Path("scripts/LocalTutorialStarter.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalCampaignRevive.as").write_text(Path("scripts/LocalCampaignRevive.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalGoldShop.as").write_text(Path("scripts/LocalGoldShop.as").read_text(encoding="utf-8"),encoding="utf-8")
    inventory_rules=json.loads(Path("data/local_inventory_expansion.json").read_text(encoding="utf-8"))
    assert inventory_rules["slots"]==inventory_rules["step_tokens"]==5 and 1<=inventory_rules["initial_tokens"]<=100 and inventory_rules["local_cap"]==1000
    Path(work + "/admin/LocalInventoryExpansion.as").write_text(Path("scripts/LocalInventoryExpansion.as").read_text(encoding="utf-8").replace("__INVENTORY_FIRST_COST__",str(inventory_rules["initial_tokens"])).replace("__INVENTORY_LOCAL_LIMIT__",str(inventory_rules["local_cap"])),encoding="utf-8")
    Path(work + "/admin/LocalTokenReferenceShop.as").write_text(Path("scripts/LocalTokenReferenceShop.as").read_text(encoding="utf-8"),encoding="utf-8")
    with zipfile.ZipFile("reports/capture.zip") as z:
        premium=json.loads(z.read("original_capture_clean.json"))["initial"]["general"]["premiumPackages"]
    premium=sorted(premium.values(), key=lambda row:row["sortID"])
    assert [(r["premiumPackageID"],r["durationHours"],r["tokens"]) for r in premium]==[(1,720,1250),(2,168,300),(3,72,140),(4,24,50),(5,8,22)]
    Path(work + "/admin/LocalPremiumShop.as").write_text(Path("scripts/LocalPremiumShop.as").read_text(encoding="utf-8").replace("__PREMIUM_PACKAGES__",json.dumps(premium,separators=(",",":"))),encoding="utf-8")
    mech_observations=json.loads(Path("data/shop_mech_observations.json").read_text(encoding="utf-8"))["mechs"]
    assert len(mech_observations)==9 and sum(len(r["cards"]) for r in mech_observations)==129
    Path(work + "/admin/LocalMechShop.as").write_text(Path("scripts/LocalMechShop.as").read_text(encoding="utf-8").replace("__OBSERVED_MECH_SHOP__",json.dumps(mech_observations,separators=(",",":"))),encoding="utf-8")
    localRules=json.loads(Path("data/local_arena_economy.json").read_text(encoding="utf-8"))
    assert 0<localRules["daily_win_coins"]<=100 and 0<localRules["daily_win_limit"]<=10
    Path(work + "/admin/LocalArenaEconomy.as").write_text(Path("scripts/LocalArenaEconomy.as").read_text(encoding="utf-8").replace("__DAILY_COINS__",str(localRules["daily_win_coins"])).replace("__DAILY_LIMIT__",str(localRules["daily_win_limit"])).replace("__HIGH_GOLD__",json.dumps(localRules["high_gold_by_rank"])).replace("__ORDINARY_GOLD__",json.dumps(localRules["ordinary_gold_by_rank"])).replace("__HIGH_XP__",json.dumps(localRules["high_xp_by_rank"])).replace("__COINS_BY_RANK__",json.dumps(localRules["coins_by_rank"])).replace("__MIX_CARDS_BY_RANK__",json.dumps(localRules["mix_cards_by_rank"])).replace("__MIX_RARITY__",json.dumps(localRules["mix_rarity_weights"])),encoding="utf-8")
    Path(work + "/admin/LocalDaily.as").write_text(Path("scripts/LocalDaily.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalDailyQuests.as").write_text(Path("scripts/LocalDailyQuests.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/LocalVS.as").write_text(Path("scripts/LocalVS.as").read_text(encoding="utf-8"),encoding="utf-8")
    Path(work + "/admin/MechGraphics.as").write_text(Path("scripts/MechGraphics.as").read_text(encoding="utf-8"), encoding="utf-8")
    Path(work + "/admin/LocalUpgradeResult.as").write_text(Path("scripts/LocalUpgradeResult.as").read_text(encoding="utf-8"), encoding="utf-8")
    Path(work + "/admin/LocalAdminBuildLibrary.as").write_text(Path("scripts/LocalAdminBuildLibrary.as").read_text(encoding="utf-8"), encoding="utf-8")
    local = Path("scripts/LocalBase.as")""")
src = once(src, 'var gameData:Object=Object(getDefinitionByName(PKG+\"BMDataManager\")).getInstance();', 'var gameData:Object=Object(getDefinitionByName(PKG+\"BMDataManager\")).getInstance();\n            MechGraphics.applyPreferences(gameData);\n            LocalArenaEconomy.sync(gameData);\n            LocalDaily.maybeOpen();')
src = once(src, '        if (op==51 || (op>=11', """        if (op==15) { OfflineCatalog.install(menu); OfflineBosses.install(menu); return; }
        if (op==46) { TripleEclipse.install(menu[0],menu[1],menu[2]); OfflineVehicles.install(menu[0],menu[2]); return; }
        if (op==47) { TripleEclipse.removeFromOpponentPools(menu); return; }
        if (op==48) { LocalArenaMatch.vsOpened(menu); return; }
        if (op==49) { LocalArenaMatch.decorateRankedResult(menu); return; }
        if (op==50) { LocalArenaMatch.transitionFallback(menu); return; }
        if (op==16) { saveLocal(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),"workshop"); return; }
        if (op==22) { LocalArena.enter(menu); return; }
        if (op==23) { LocalArenaMatch.begin(menu); return; }
        if (op==24) { LocalArenaMatch.prepare(menu,p); return; }
        if (op==25) { LocalArenaMatch.showQuit(); LocalRaidMapPilot.showQuit(); return; }
        if (op==26) { LocalArenaMatch.surrender(); return; }
        if (op==28) { LocalDaily.claim(menu); return; }
        if (op==29) { MechGraphics.savePreference(String(menu)); return; }
        if (op==30) { LocalRaidPanel.prepare(); return; }
        if (op==41) { LocalRaidPanel.decorate(menu); return; }
        if (op==42) { LocalRaidPanel.practice(menu); return; }
        if (op==43) { LocalRaidPanel.leaderboard(); return; }
        if (op==44) { LocalRaidPanel.rules(); return; }
        if (op==45) { LocalRaidPanel.close(); return; }
        if (op==70) { LocalGoldShop.buy(menu,p); return; }
        if (op==71) { LocalGoldShop.insufficient(p); return; }
        if (op==72) { LocalGoldShop.prepare(); return; }
        if (op==105) { LocalPremiumShop.prepare(); return; }
        if (op==106) { LocalPremiumShop.buy(menu,p); return; }
        if (op==107) { LocalPremiumShop.insufficient(p); return; }
        if (op==108) { LocalPremiumShop.boostFreshStats(menu); return; }
        if (op==109) { LocalTokenReferenceShop.show(menu); return; }
        if (op==110) { LocalMechShop.prepare(); return; }
        if (op==111) { LocalMechShop.annotate(menu); return; }
        if (op==112) { LocalMechShop.buy(menu); return; }
        if (op==113) { LocalMechShop.restore(menu); return; }
        if (op==114) { LocalMechShop.manual(menu,p); return; }
        if (op==115) { LocalCampaignFinish.arm(menu); return; }
        if (op==116) { LocalCampaignFinish.chosen(menu); return; }
        if (op==117) { LocalCampaignFinish.armEarly(menu); return; }
        if (op==73) { LocalCampaignTeam.enter(menu); return; }
        if (op==118) { LocalInventoryExpansion.prepare(menu); return; }
        if (op==119) { LocalInventoryExpansion.buy(menu); return; }
        if (op==120) { LocalInventoryExpansion.direct(menu); return; }
        if (op==121) { LocalInventoryExpansion.levelUp(menu,null); return; }
        if (op==122) { if(RAID_CLAIM_LAB)LocalRaidClaimPanel.claim(menu); return; }
        if (op==123) { if(RAID_CLAIM_LAB)LocalRaidClaimPanel.decorate(menu); return; }
        if (op==127) { if(RAID_CLAIM_LAB)LocalRaidClaimPanel.openPending(menu); return; }
        if (op==125) { LocalNews.rendered(menu); return; }
        if (op==126) { LocalNews.closed(menu); return; }
        if (op==124) { var tutorialData:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(); LocalBase.captureTutorial(tutorialData); LocalTutorialStarter.grantAtCompletion(tutorialData); return; }
        if (op==74) { LocalCampaignTeam.save(menu); LocalInventoryExpansion.remember(menu); LocalTitanTicketBridge.beforeNativeSave(menu); raidBonusSnapshot(menu,false); return; }
        if (op==75) { LocalCampaignTeam.restore(menu); LocalMechShop.restore(menu); LocalInventoryExpansion.restore(menu); LocalLevelRewards.restore(menu); raidBonusSnapshot(menu,true); return; }
        if (op==76) { LocalCampaignTeam.completeOpponent(menu); return; }
        if (op==80) { LocalCampaignRevive.buy(menu); return; }
        if (op==81) { LocalCampaignRevive.arm(menu); return; }
        if (op==82) { LocalCampaignRevive.insufficient(menu); return; }
        if (op==84) { if(!LocalRaidMapPilot.abort(menu))LocalCampaignResume.abortLocal(menu); return; }
        if (op==86) { LocalArenaMatch.resultReady(menu); return; }
        if (op==90) { LocalArenaEconomy.refreshMainBadge(menu,true); return; }
        if (op==91) { LocalArenaEconomy.refreshMainBadge(menu); return; }
        if (op==92) { LocalArena.refreshDailyLobby(menu); return; }
        if (op==95) { LocalArenaSeason.refreshLeague(menu); return; }
        if (op==96) { LocalArenaSeason.openPrizes(menu); return; }
        if (op==97) { LocalArenaSeason.refreshPrizes(menu); return; }
        if (op==98) { LocalArenaSeason.rules(menu); return; }
        if (op==93) { LocalArenaReplay.open(); return; }
        if (op==94) { LocalArenaReplay.decorate(menu); return; }
        if (op==100) { LocalArenaChat.open(menu); return; }
        if (op==101) { LocalArenaChat.close(); return; }
        if (op==102) { LocalArenaChat.decorate(menu); return; }
        if (op==103) { LocalArenaChat.frame(menu); return; }
        if (op==104) { LocalArenaChat.unavailable(); return; }
        if (op==31) { var clanView:Object=Object(getDefinitionByName(PKG+"BMScreensManager")).getInstance().screenMainMenu; if(!LocalClanNativeShell.open(clanView))LocalClanPanel.open(clanView); return; }
        if (op==32) { LocalDifficultyTouch.install(menu,p); return; }
        if (op==33) { LocalClanPanel.createNative(menu); return; }
        if (op==34) { LocalArenaGhostPanel.open(menu); return; }
        if (op==35) { LocalArenaLeague.open(menu); return; }
        if (op==36) { LocalArenaLeague.decorate(menu); return; }
        if (op==37) { LocalArenaLeague.inspect(a); return; }
        if (op==51 || (op>=11""")
src = once(src, '    replace_method(start,end,header,code[:field.p]+guard+local+code[field.p:],rest)', """
    assert names[cls+35][2]=='localArenaOrder'
    editor=b'\\x60'+game.enc(cls)+b'\\xd1\\x46'+game.enc(cls+35)+b'\\x01\\x12\\x01\\x00\\x00\\x47'
    replace_method(start,end,header,code[:field.p]+editor+guard+local+code[field.p:],rest)""")
src = once(src, '    for start,end,body in sorted(edits,reverse=True):', r"""
    # Inventory dialogs preserve all native layout but route their click through
    # the local transaction before native backClicked can lose dialog identity.
    for inventory_dialog in ('BMScreenInventoryExpand','BMScreenInventoryFull'):
        start,end,header,code,rest=method(inventory_dialog,'initialize')
        assert code.startswith(b'\xd0\x30') and rest==b'\x00'
        replace_method(start,end,header,code[:2]+dispatch(118,0)+code[2:],rest)
        start,end,header,code,rest=method(inventory_dialog,'onBuyClick')
        assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
        replace_method(start,end,header,code[:2]+dispatch(119,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMDataManager','inventoryBuyExpansion')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,code[:2]+dispatch(120,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMLevelUpManager','applyLevelUpData')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    claim_name, = [i for i,v in names.items() if v[2]=='localLevelRewardClaim']
    claim=b'\x60'+game.enc(cls)+b'\xd1\x46'+game.enc(claim_name)+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+claim+code[2:-1]+dispatch(121,0)+b'\x47',rest)
    # Install before guest inventory deserialization, not on opening ADMIN.
    start,end,header,code,rest = method('BMDataManager','createItemsDataBaseLocally')
    field, = [i for i,v in names.items() if v[2]=='itemsDB_local']
    if not code.endswith(b'\x68'+game.enc(field)+b'\x47') or rest!=b'\x00':
        raise ValueError('Local DB initialization changed')
    init = b'\x60'+game.enc(cls)+b'\x24\x0f\xd0\x66'+game.enc(field)+b'\x4f'+game.enc(cls+2)+b'\x02'
    # Custom record chain is separate from original catalog. Install before
    # native categories and saved inventory are built, just like original items.
    getfield=lambda n:next(i for i,v in names.items() if v[0]==7 and v[2]==n)
    data=b''.join(b'\xd0\x66'+game.enc(getfield(n)) for n in ('itemsDB_local','animationDB','itemIDsForbiddenForPC'))
    install=b'\x60'+game.enc(cls)+b'\x24\x2e'+data+b'\x56\x03\x4f'+game.enc(cls+2)+b'\x02'
    replace_method(start,end,header,code[:-1]+init+install+code[-1:],rest)
    # Native generator indexes types and power ratings separately from chain
    # records. Remove only custom IDs from its type buckets after every rebuild.
    start,end,header,code,rest=method('BMDataManager','createTierAndPowerRatingBasedData')
    assert code.endswith(b'\x47') and rest==b'\x00'
    remove=b'\x60'+game.enc(cls)+b'\x24\x2f\xd0\x66'+game.enc(getfield('itemsByTypeAndPowerRating'))+b'\x4f'+game.enc(cls+2)+b'\x02'
    replace_method(start,end,header,code[:-1]+remove+b'\x47',rest)
    # The legacy native bonus loop is not used by current local box/factory
    # code. Still explicitly exclude custom IDs if it is ever reached.
    start,end,header,code,rest=method('BMDataManager','getBonusItems')
    assert names[cls+16][2]=='tripleFilteredBonus'
    loop=b'\xd0\x66'+game.enc(getfield('itemsDB'))+b'\x82\x63\x1b'
    assert code.count(loop)==1 and rest==b'\x00'
    at=code.index(loop)
    # Move the loop's whole setup to trampoline tail; existing branch offsets remain intact.
    extra=b'\x60'+game.enc(cls)+b'\xd0\x66'+game.enc(getfield('itemsDB'))+b'\x46'+game.enc(cls+16)+b'\x01\x82\x63\x1b'
    rewritten=code[:at]+game.pad(game.jump(len(code)-at-4)+b'\x09',len(loop))+code[at+len(loop):]+extra+game.jump(at+4-len(code)-len(extra)-4)
    replace_method(start,end,header,rewritten,rest)
    # Use the engine's complete beam animation for all three native muzzle
    # markers only when the custom animation passes its distinct shape marker.
    # Secondary beams get NOOP callbacks, so the primary is the sole damage,
    # hit/sound/completion event. Existing weapon calls untouched.
    start,end,header,code,rest=method('BMEffecstManager','createFireBeam')
    assert len(code)==102 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    assert names[cls+15][2]=='tripleNoop'
    strings=game.string_ids(abc)
    # local2 shape, local5 chargeOnly, local10/11 callbacks.
    secondary=b'\x27\x63\x05'+b''.join(b'\x60'+game.enc(cls)+b'\x66'+game.enc(cls+15)+b'\x63'+bytes([i]) for i in (10,11))
    custom=b'\x2c'+game.enc(strings['straight'])+b'\xd6\x62\x05'+game.jump(len(secondary),0x12)+secondary
    guard=b'\xd2\x2c'+game.enc(strings['beamYellow2'])+game.jump(len(custom),0x14)+custom
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # Native server mech builds hard-code ONLINE_PLAYER_ID in lazy parse;
    # the local guest has a different inventory namespace (LOCAL_PLAYER_ID).
    # At high XP this online-only feature was enabled by captured settings,
    # causing Upgrade tile markers / battle initialization to throw #1009.
    # Preserve the client's six local mech slots and keep server behavior
    # byte-for-byte; no saved builds or inventory are created, cleared or remapped.
    start,end,header,code,rest=method('BMMechBuildsManager','isEnabled')
    dm=bytes.fromhex('d066ef0d')
    assert code.startswith(b'\xd0\x30') and code.count(dm)==2 and rest==b'\x00'
    assert names[1775][2]=='dataM'
    predicate=dm+b'\x66'+game.enc(getfield('player1PlayerID'))+dm+b'\x66'+game.enc(getfield('LOCAL_PLAYER_ID'))
    guard=predicate+game.jump(2,0x14)+b'\x27\x48'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # Keep weight/leg validation, comparison and the original completion callback.
    start,end,header,code,rest = method('BMScreenWorkshop','updateMech')
    queue = bytes.fromhex('110a000060862b66c43dd261cb7f')
    if code.count(queue)!=1 or rest!=b'\x00':
        raise ValueError('Workshop save branch changed')
    save = dispatch(16,0)
    replace_method(start,end,header,code.replace(queue,b'\x11'+len(save).to_bytes(3,'little')+save),rest)
    # Native reward recommendation directly equips a better item. The offline
    # socket's immediate acknowledgement arrives before its later pleaseWait,
    # leaving a modal forever and the equipped slot only in RAM. Save after
    # native weight/slot updates, skip only that server round trip and modal.
    start,end,header,code,rest=method('BMDataManager','equipSpecificItem')
    wait=bytes.fromhex('60832b265600d046c8390027d34fa0400560862b66e63c2c98a4024f975b01')
    if code.count(wait)!=1 or rest!=b'\x00' or names[8224][2]!='inventory_updateMechs' or names[11671][2]!='displayQuestionOrNotification':
        raise ValueError('Unexpected direct equip server wait')
    replace_method(start,end,header,code.replace(wait,dispatch(16,0)),rest)
    # Native mini panel used an unconditional transparent-text bitmap swap
    # after hiding the CLAIM label. On AIR the bitmap can remain visible.
    # Use the actual completed/unrewarded player record, not full bar ratio.
    start,end,header,code,rest=method('BMQuestsMiniPanelItem','setData')
    assert len(code)==259 and rest==b'\x00'
    assert [names[i][2] for i in (425,926,6051)]==['getPlayerQuestData','isReadyToClaim','setCompletedState']
    old=bytes.fromhex('d0d146ad03002401ab4fa32f01')
    swap=bytes.fromhex('262a110200002927120d000060f908d066b92ad04fef87010247')
    assert code.count(old)==1 and code.endswith(swap)
    prop=b'\x66'+game.enc(926)
    claimable=b'\xd0\xd1\x46'+game.enc(425)+b'\x00\x2a'+game.jump(len(prop),0x12)+prop+b'\x76\x4f'+game.enc(6051)+b'\x01'
    replace_method(start,end,header,code[:-len(swap)].replace(old,claimable)+b'\x47',rest)
    # LAB only: use native Arena screen without official server login.
    start,end,header,code,rest=method('BMScreenTransitionsManager','multiplayerLadderClicked')
    if len(code)!=145 or names[16358][2]!='openMultiplayerLadderSub':
        raise ValueError('Arena transition anchor changed')
    # Keep the original local skipBlackScreen parameter and button transition
    # machinery, but never switch servers or enter multiplayer chat.
    replace_method(start,end,header,bytes.fromhex('d030d02768d17fd0d168c27fd02768c37fd02cc5d9024fd67f0147'),rest)
    start,end,header,code,rest=method('BMScreenTransitionsManager','openMultiplayerLadder')
    assert len(code)==185 and rest==b'\x00'
    # Native no-offer branch only (the original starter-pack alternate is not local).
    tail=bytes.fromhex('d066c27f120e0000d04fe67f00d02768c27f10140000d02668c17fd05dbb01d066e67f4abb010168c87f')
    assert code.endswith(tail+b'\x47')
    already_open=bytes.fromhex('60862b602566dc9201469a3f01')
    replace_method(start,end,header,b'\xd0\x30'+already_open+game.jump(len(tail),0x11)+tail+b'\x47',rest)
    # The native screen has already initialized its artwork and handlers. Its
    # refresh path asks missing online-only managers before reaching the end.
    # Initialize only the local state and hide unavailable online controls.
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','refreshScreen')
    if len(code)!=1023 or not code.endswith(b'\x47'): raise ValueError('Arena screen anchor changed')
    # Keep the original one-time language setup and button HIT handlers.
    # The next native call starts the online winning-wall/skills/lobby path.
    prefix=code[:code.index(bytes.fromhex('d04ff35f00'))]
    assert prefix.startswith(bytes.fromhex('d030d066b15f12ca0200')) and prefix.endswith(bytes.fromhex('d04fc35f00'))
    # Restore only the native Arena one-time ray animation, not chat,
    # bet requests, server-side rank/season counters or other online work.
    ray=classes['BMScreenMultiPlayerLadder']['initSunRaysAnim'][0]
    assert names[ray][2]=='initSunRaysAnim'
    prefix=prefix+b'\xd0\x4f'+game.enc(ray)+b'\x00'+bytes.fromhex('d02768b15f')  # _firstRefresh=false
    prefix=prefix[:7]+(len(prefix)-10).to_bytes(3,'little',signed=True)+prefix[10:]
    replace_method(start,end,header,prefix+dispatch(22,0)+b'\x47',b'\x00')
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','refreshPlayersInLobbyText')
    replace_method(start,end,header,b'\xd0\x30\x47',b'\x00')
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','onEnterFrameTrigger')
    assert code==bytes.fromhex('d030609a960120130d0000d04fde5f00d066915f4f83050047')
    # Keep original rank stripe animation; omit chatAlertsHandler.
    stripes=code[16:-1]+dispatch(92,0)
    replace_method(start,end,header,code[:8]+len(stripes).to_bytes(3,'little',signed=True)+stripes+b'\x47',rest)
    # Stock ARENA badge reads absent live prediction data in the offline guest.
    # Reuse its original TextHolder; refresh at native screen init and tick.
    start,end,header,code,rest=method('BMScreenMainMenu','refreshPVPHighRewardsCounter')
    assert len(code)==110 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(90,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenMainMenu','onEnterFrameTrigger')
    assert len(code)==51 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,code[:2]+dispatch(91,0)+code[2:],rest)
    # Native local PvP bot clock on the actual Arena guest turn. Reuse its
    # original Timer display and shutDownLocally(AP) action, with a guarded
    # native action boundary when time expires during an animation.
    clk_start,clk_expired,clk_boundary=([i for i,v in names.items() if v[2]==n][0]
        for n in ('localArenaTurnClockStart','localArenaTurnClockExpired','localArenaTurnClockBoundary'))
    start,end,header,code,rest=method('BMScreenBattle','startNewTurn')
    at=bytes.fromhex('d02cf5d4022c83cf022cc05455014fbc5302')
    assert len(code)==552 and code.count(at)==1 and rest==b'\x00'
    # Native switch branches converge at this exact boundary, after AP reset.
    call=b'\x60'+game.enc(cls)+b'\xd0\x4f'+game.enc(clk_start)+b'\x01'
    replace_method(start,end,header,code.replace(at,call+at),rest)
    start,end,header,code,rest=method('BMScreenBattle','clientSideTimerEnded')
    assert len(code)==91 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    call=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(clk_expired)+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+call+code[2:],rest)
    call=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(clk_boundary)+b'\x01'+game.jump(1,0x12)+b'\x47'
    start,end,header,code,rest=method('BMScreenBattle','startNewActionSub')
    at=bytes.fromhex('d066e25160852b66a23614320100')
    assert len(code)==424 and code.count(at)==1 and rest==b'\x00'
    # Retain native socket/animation allowed-status reset preceding this gate.
    replace_method(start,end,header,code.replace(at,call+at),rest)
    start,end,header,code,rest=method('BMScreenBattle','enableInterface')
    assert len(code)==40 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,code[:2]+call+code[2:],rest)
    # Native VS search (symbol3564). Replace only its shadow generator source,
    # cancel network edge and tip provider. Native visuals/tween timings and
    # actual PVE preparation/callback remain original.
    preview, cancel, tip=(cls+22,cls+23,cls+24)
    assert [names[i][2] for i in (preview,cancel,tip)]==['localArenaVSPreview','localArenaVSCancel','localArenaVSTip']
    start,end,header,code,rest=method('BMScreenVS','createFakeMech')
    source=bytes.fromhex('60852bd3620446893902')
    assert len(code)==80 and rest==b'\x00' and code.count(source)==1 and names[7305][2]=='createSpecificMechStructure_ItemBased'
    replacement=b'\x60'+game.enc(cls)+bytes.fromhex('60852bd3620446')+game.enc(preview)+b'\x03'
    replace_method(start,end,header,code.replace(source,replacement),rest)
    start,end,header,code,rest=method('BMScreenVS','cancelClicked')
    assert len(code)==69 and rest==b'\x00'
    assert names[15193][2]=='_searchAborted' and names[12247][2]=='cancelSearchForBattleSuccess'
    # local helper result 0 -> original path, 1 -> mark aborted and native close,
    # 2 -> already resolving/closing, swallow repeated back without network.
    accepted=b'\x29\xd0\x26\x68'+game.enc(15193)+b'\xd0\x4f'+game.enc(12247)+b'\x00\x47'
    guard=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(cancel)+b'\x01\x2a\x24\x01\x14'+len(accepted).to_bytes(3,'little',signed=True)+accepted+b'\x12\x01\x00\x00\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # Native animation-complete callback executes after cancel is enabled.
    # This schedules only a local search; no server or Kin callback.
    start,end,header,code,rest=method('BMScreenVS','openScreenAnimationsDone')
    assert len(code)==183 and code.endswith(bytes.fromhex('d04ffa760047')) and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(48,0)+b'\x47',rest)
    # Native team pick and combat initialization. No PVP game-type or
    # official pick/search callback for an active local ranked team.
    assert [names[cls+i][2] for i in (31,32,33)]==[
        'localArenaTeamCount','localArenaPickSlots','localArenaConfirmPick']
    start,end,header,code,rest=method('BMDataManager','startBattleVSComputer')
    native_count=bytes.fromhex('d02401689808')
    assert len(code)==1510 and code.count(native_count)==1 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    assert names[1048][2]=='battleMechsPerPlayer'
    extra=header[1];assert extra<128;header[1]+=1
    # Cache requested count before original game-type setup.
    prefix=b'\x60'+game.enc(cls)+b'\xd0\xd1\xd2\x46'+game.enc(cls+31)+b'\x03\x74\x63'+game.enc(extra)
    count=b'\xd0\x62'+game.enc(extra)+b'\x68'+game.enc(1048)
    assert len(count)==len(native_count)
    replace_method(start,end,header,code[:2]+prefix+code[2:].replace(native_count,count),rest)
    # Native max picker is private and defaults to 2. Its authored
    # selection/center logic is generic; change only for local active team.
    assert names[cls+34][2]=='localArenaSetPickLimit' and names[15213][2]=='_maxMechs'
    start,end,header,code,rest=method('BMScreenVS','addSearchForBattleFunction')
    assert code==bytes.fromhex('d030d0d168de76d0d268e17647') and rest==b'\x00'
    set_max=bytes.fromhex('d0d268ed76')
    max_guard=b'\x60'+game.enc(cls)+b'\xd0\xd2\x46'+game.enc(cls+34)+b'\x02'+game.jump(len(set_max),0x12)
    replace_method(start,end,header,code[:-1]+max_guard+set_max+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenVS','getReadyForBattleMechIDs')
    assert len(code)==72 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    pick=b'\x60'+game.enc(cls)+b'\xd0\xd1\x46'+game.enc(cls+32)+b'\x02\x2a\x20'+game.jump(1,0x13)+b'\x48\x29'
    replace_method(start,end,header,code[:2]+pick+code[2:],rest)
    start,end,header,code,rest=method('BMDataManager','pickMechs')
    assert code==bytes.fromhex('d03060832bd0669535d14f8d400247') and rest==b'\x00'
    handled=b'\x60'+game.enc(cls)+b'\xd0\xd1\x46'+game.enc(cls+33)+b'\x02\x12\x01\x00\x00\x47'
    replace_method(start,end,header,code[:2]+handled+code[2:],rest)
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','transitionWarningPlay1V1')
    assert code==bytes.fromhex('d03060862b602566e692014f943f01d04fcf5f0047') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(50,0)+b'\x47',rest)
    assert names[cls+36][2]=='localArenaTooltipMech'
    start,end,header,code,rest=method('BMToolTip','displayMechEquipmentText')
    original=bytes.fromhex('d366a706d3669e27668cac01')
    assert len(code)==1063 and rest==b'\x00' and code.startswith(b'\xd0\x30') and code.count(original)==1
    extra=header[1];assert extra<128;header[1]+=1
    prefix=b'\x60'+game.enc(cls)+b'\x63'+game.enc(extra)
    mapped=b'\x62'+game.enc(extra)+b'\xd1\xd3\x46'+game.enc(cls+36)+b'\x02'
    replace_method(start,end,header,code[:2]+prefix+code[2:].replace(original,game.pad(mapped,len(original))),rest)
    # Arena HUD only: preserve the native avatar slot, rank icon, number
    # and display geometry, substituting only its two local receiver reads.
    def byname(n):
        found=[i for i,v in names.items() if v[2]==n]
        assert len(found)==1,(n,found)
        return found[0]
    def helper(n):
        return b'\x60'+game.enc(cls)+b'\x46'+game.enc(byname(n))+b'\x00'
    def cached_prefix(header,name):
        i=header[1];header[1]+=1
        return i,helper(name)+b'\x63'+game.enc(i)
    def replace_read(code,old,local,count=1):
        assert code.count(old)==count,(old.hex(),code.count(old),count)
        new=game.pad(b'\x62'+game.enc(local),len(old))
        return code.replace(old,new)
    # Restore native NEWS using only carefully authored local release notes.
    # The original server path is byte-for-byte unchanged after each guard.
    start,end,header,code,rest=method('BMScreenTransitionsManager','openCommunityNews')
    assert len(code)==73 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    ready=helper('localNewsPrepare')+game.jump(1,0x11)+b'\x47'
    replace_method(start,end,header,code[:2]+ready+code[2:],rest)
    start,end,header,code,rest=method('BMNewsHandler','setNews')
    online_read=bytes.fromhex('60852b669538')
    assert names[5509][2]=='dataM' and names[7189][2]=='ONLINE_PLAYER_ID'
    assert len(code)==209 and code.count(online_read)==1 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    extra=header[1];assert extra==6;header[1]+=1
    prefix=b'\x60'+game.enc(cls)+b'\x63'+game.enc(extra)
    scoped=b'\x62'+game.enc(extra)+b'\x66'+game.enc(byname('localNewsProfileID'))
    assert len(scoped)==len(online_read)
    replace_method(start,end,header,code[:2]+prefix+code[2:].replace(online_read,scoped,1),rest)
    # Explicit local browsing always returns both curated lists, including
    # already read notes. Do not send lobby_setLastNewsID to a live server.
    start,end,header,code,rest=method('BMNewsHandler','getNews')
    regular_return=bytes.fromhex('d066bd4bd066be4b560248')
    assert len(code)==144 and code.count(regular_return)==1 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    assert names[9661][2]=='_stickyNewsItems' and names[9662][2]=='_regularNewsItems'
    local_news=helper('localNewsGuest')+game.jump(len(regular_return),0x12)+regular_return
    replace_method(start,end,header,code[:2]+local_news+code[2:],rest)
    # No unsolicited local launch-time news; user opens it from Settings.
    start,end,header,code,rest=method('BMNewsHandler','hasNewNews')
    assert len(code)==62 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    replace_method(start,end,header,code[:2]+helper('localNewsGuest')+game.jump(2,0x12)+b'\x27\x48'+code[2:],rest)
    start,end,header,code,rest=method('BMScreenNews','refreshScreen')
    assert len(code)==520 and code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(125,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenNews','removeMe')
    assert len(code)==72 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,code[:2]+dispatch(126,0)+code[2:],rest)
    # Native class static private method is not indexed by the instance
    # trait parser. Its original method id and complete bytecode are checked.
    # Substitute only PVP-bot classification; keep both mission reads, all
    # other analytics cases, and native finish/reward operations unchanged.
    assert names[19035][2]=='sendEndBattleAnalyticsEvent'
    start,end,header=bodies[9374]
    r=game.Reader(abc,start); size=r.many(5)[-1]
    code,rest=abc[r.p:r.p+size],abc[r.p+size:end]
    assert size==283 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    native_condition=bytes.fromhex('d266ab36600a66e7910114140000')
    assert code.count(native_condition)==1 and code.count(bytes.fromhex('46b44800'))==2
    predicate=b'\x60'+game.enc(cls)+b'\xd2\x46'+game.enc(byname('localArenaEndAnalyticsPvpBot'))+b'\x01'
    replacement=game.pad(predicate,len(native_condition)-4)+game.jump(20,0x12)
    code=code.replace(native_condition,replacement)
    raid_practice_guard=helper('localRaidPracticeSkipAnalytics')+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+raid_practice_guard+code[2:],rest)
    # Native team-picker exit uses uint delay, truncating [0,.2,.4,.6,.8,1]
    # to [0,0,0,0,0,1] and leaving the last opposing card behind as VS closes.
    # Use common zero delay only in competitive local Arena. Native selection,
    # confirmation, timers, original online/Raid previews and AI remain intact.
    def local_ranked_visual_guard(action):
        ranked=helper('localArenaHudType')+b'\x24\x06'+game.jump(len(action),0x14)
        return helper('localArenaFullCombat')+game.jump(len(ranked)+len(action),0x12)+ranked+action
    start,end,header,code,rest=method('BMScreenVS','movePickMechOutOfScreen')
    assert len(code)==98 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    assert bytes.fromhex('2cd00dd32cbc0362052cd47f2755034fd81a0347') in code
    # Set only delay parameter (local3), then continue native card animation.
    visual=local_ranked_visual_guard(b'\x24\x00\xd7')
    replace_method(start,end,header,code[:2]+visual+code[2:],rest)
    # Native online PvP does not use this one-sided PvE entry request at all.
    # Leave both local competitive mechs visible through the same normal
    # createMechView path, keeping all later spawn/switch teleport effects.
    start,end,header,code,rest=method('BMScreenBattle','tryToAllowOpponentEntry')
    assert len(code)==123 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    visual=local_ranked_visual_guard(b'\x47')
    replace_method(start,end,header,code[:2]+visual+code[2:],rest)
    # Release AIR often strips the original stack. Add read-only bounded
    # milestones at actual native asynchronous picker callbacks, no guards
    # or error suppression in the native path itself.
    for native_picker_method,step,details in [
        ('createRestOfPickMechsSub',1,b'\xd1\x21'),
        ('moveMechToPickMechInterfaceCompleted',2,b'\xd1\xd2'),
        ('pickMechsReadyClickedSub',3,b'\x21\x21'),
        ('onPickMechsTimerTrigger',4,b'\x21\x21')]:
        start,end,header,code,rest=method('BMScreenVS',native_picker_method)
        assert rest==b'\x00' and code.startswith(b'\xd0\x30')
        trace=b'\x60'+game.enc(cls)+b'\xd0\x24'+bytes([step])+details+b'\x4f'+game.enc(byname('localArenaPickerTrace'))+b'\x04'
        replace_method(start,end,header,code[:2]+trace+code[2:],rest)
    # Native mobile input can hold references across screen replacement. Keep
    # the complete native detector/control search and click logic unchanged;
    # only replace the actual down/up effect queue receiver dereferences. The
    # real native effect callback still propagates genuine errors.
    start,end,header,code,rest=method('BMScreensManager','mouseDownDetector')
    assert len(code)==9884 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    assert names[8015][2]=='_buttonsActiveMouseDownEffect' and names[21989][2]=='hitAreaMouseDownSub'
    old_down=bytes.fromhex('d0620d66e2ab0166d9ab01620d66e3ab0166d9ab0166e4ab014fe5ab0100d066cf3e2cf20f620d66e2ab012c90c902620d66e3ab0155024ff3950101')
    down=b'\x60'+game.enc(cls)+b'\xd0\x62\x0d\xd0\x66'+game.enc(8015)+b'\x4f'+game.enc(byname('localNativeMouseDownEffect'))+b'\x03'
    assert code.count(old_down)==1
    code=code.replace(old_down,game.pad(down,len(old_down)))
    # TopBarClone2 is intentionally missing mcLevelAndXp; the stock top-bar
    # class guards this optional holder everywhere except this detector.
    for native_tooltip,flag in [('e0',b'\x26'),('e1',b'\x27')]:
        old_xp=bytes.fromhex('d0d066a03d66857666'+native_tooltip+'ab01d066a03d66857666d802d066a03d66857666d90246fb3e03')
        xp=b'\x60'+game.enc(cls)+b'\xd0'+flag+b'\x46'+game.enc(byname('localNativeTopBarXPTooltip'))+b'\x02'
        assert code.count(old_xp)==1
        code=code.replace(old_xp,game.pad(xp,len(old_xp)))
    replace_method(start,end,header,code,rest)
    start,end,header,code,rest=method('BMScreensManager','mouseUpDetectorSub')
    assert len(code)==8665 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    assert names[21990][2]=='hitAreaMouseUpSub'
    for ref,old in [(b'\xd2',bytes.fromhex('d0d266e2ab0166d9ab01d266e3ab0166d9ab0166e4ab014fe6ab0100')),
                    (b'\x62\x09',bytes.fromhex('d0620966e2ab0166d9ab01620966e3ab0166d9ab0166e4ab014fe6ab0100'))]:
        up=b'\x60'+game.enc(cls)+b'\xd0'+ref+b'\x4f'+game.enc(byname('localNativeMouseUpEffect'))+b'\x02'
        assert code.count(old)==1
        code=code.replace(old,game.pad(up,len(old)))
    replace_method(start,end,header,code,rest)
    # Ghost avatars need the same actual torso tint as the copied mech,
    # not stock campaign AI green difficulty paint. Keep normal PVE/ranked
    # avatars unchanged and all the native avatar creation/layout.
    start,end,header,code,rest=method('BMScreenBattleInterfaceTop','showAvatarImage')
    assert len(code)==1188 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    local,prefix=cached_prefix(header,'localGhostAvatarPve')
    code=replace_read(code,bytes.fromhex('60852b66ef38'),local)
    replace_method(start,end,header,code[:2]+prefix+code[2:],rest)
    # Native mobile text bitmap path, ghost non-ASCII opponent name only.
    # The helper bakes the same stock field list and restores its native font
    # immediately. Other callers continue into the untouched native call.
    start,end,header,code,rest=method('BMScreenBattleInterfaceTop','createTextsBitmapForMobile')
    assert len(code)==183 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    original=bytes.fromhex('60862b2cc0d602d1a02cc1d602a0d22c01d066d4504fa43f04')
    assert code.count(original)==1 and code.endswith(original+b'\x47')
    at=code.index(original)
    guard=b'\x60'+game.enc(cls)+b'\xd0\xd1\xd2\x46'+game.enc(byname('localGhostNameBitmap'))+b'\x03'+game.jump(len(original),0x11)
    code=game.extend_at(code,at,at+len(original),guard,before=True)
    replace_method(start,end,header,code,rest)
    start,end,header,code,rest=method('BMScreenBattleInterfaceTop','refreshLevelAndRank')
    assert len(code)==634 and rest==b'\x00'
    i,prefix=cached_prefix(header,'localArenaHudType')
    j,extra=cached_prefix(header,'localArenaHudListRank')
    code=replace_read(code,bytes.fromhex('60852b66ab36'),i,2)
    code=replace_read(code,bytes.fromhex('60852b46a33a00'),j)
    replace_method(start,end,header,code[:2]+prefix+extra+code[2:],rest)
    # No campaign-only speed/autoplay buttons or stale event access in Arena.
    for owner,name,size,early in [
        ('BMDataManager','isAutopilotAllowed',146,b'\x27\x48'),
        ('BMDataManager','setUserAutopilotOn',18,b'\x47'),
        ('BMDataManager','setGeneralSpeedRatioAsDouble',24,b'\x47')]:
        start,end,header,code,rest=method(owner,name)
        assert len(code)==size and rest==b'\x00'
        guard=helper('localArenaFullCombat')+game.jump(len(early),0x12)+early
        replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # In a local team swap, the selected mech row/view may not yet be built.
    # Preserve the original activateTaunt message/localization and its
    # native ready-view animation; make only the exact row/view accesses safe.
    # Follow-on chat bubble positioning has the same nullable row access.
    assert names[8749][2]=='mechView' and names[6719][2]=='getActiveAnimations'
    def taunt_access(code,old,helper_name,local,count,assign=False):
        assert len(old)>=5 and code.count(old)==count
        replacement=(b'\x63'+game.enc(local) if assign else b'')+b'\x60'+game.enc(cls)+b'\xd0\x62'+game.enc(local)+b'\x46'+game.enc(byname(helper_name))+b'\x02'
        # Jump out to the replacement expression, then resume at native
        # coerce/length/conditional. Preserve all original branch offsets.
        for _ in range(count):
            at=code.index(old)
            code=game.extend_at(code[:at]+b'\x02'*len(old)+code[at+len(old):],at,at+len(old),replacement,before=True)
        return code
    start,end,header,code,rest=method('BMScreenBattle','activateTaunt')
    assert len(code)==1554 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    code=taunt_access(code,bytes.fromhex('2a630766ad44'),'localArenaTauntView',7,1,True)
    code=taunt_access(code,bytes.fromhex('620846bf3400'),'localArenaTauntAnimations',8,1)
    replace_method(start,end,header,code,rest)
    start,end,header,code,rest=method('BMScreenBattle','chatBubblesHandler')
    assert len(code)==339 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    code=taunt_access(code,bytes.fromhex('2a630466ad44'),'localArenaTauntView',4,2,True)
    replace_method(start,end,header,code,rest)
    # Native emotes already implement a local-only message/taunt path in
    # BMScreenBattleInterfaceEmotes. Expose that authored panel in local
    # competitive Arena by substituting only the PVP UI checks, not gameType
    # globally. Both normal PVP and local campaign keep their existing paths.
    # Native cleanup removes the emotes screen unconditionally.
    hud_read=bytes.fromhex('60852b66ab36')
    pvp_test=bytes.fromhex('600a66e79101')
    for emote_method in ('startNewBattleSuccess','takeDamage'):
        start,end,header,code,rest=method('BMScreenBattle',emote_method)
        assert code.startswith(b'\xd0\x30') and rest==b'\x00' and code.count(hud_read+pvp_test)==1
        i,prefix=cached_prefix(header,'localArenaHudType')
        code=code.replace(hud_read+pvp_test,game.pad(b'\x62'+game.enc(i),len(hud_read))+pvp_test)
        replace_method(start,end,header,code[:2]+prefix+code[2:],rest)
    start,end,header,code,rest=method('BMScreenBattle','initTopInterfaceButtons')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00' and code.count(hud_read+pvp_test)==1
    i,prefix=cached_prefix(header,'localArenaHudType')
    code=code.replace(hud_read+pvp_test,game.pad(b'\x62'+game.enc(i),len(hud_read))+pvp_test)
    tail=b'\x60'+game.enc(cls)+b'\x4f'+game.enc(byname('localArenaHidePveControls'))+b'\x00'
    replace_method(start,end,header,code[:2]+prefix+code[2:-1]+tail+b'\x47',rest)
    # Native original ranked/PvP prize card only. Native settlement still
    # receives zero monetary deltas and never awards a second time.
    start,end,header,code,rest=method('BMScreenBattle','finishBattleVSComputerSuccess')
    assert len(code)==603 and rest==b'\x00'
    assert names[16759][2]=='BMScreenBattleResult'
    i,prefix=cached_prefix(header,'localArenaRewardClass')
    code=replace_read(code,b'\x60'+game.enc(16759),i)
    replace_method(start,end,header,code[:2]+prefix+code[2:],rest)
    # Premium result inherits base setPrizes. Do not change any other card.
    start,end,header,code,rest=method('BMScreenBattleResultBase','setPrizes')
    assert len(code)==36 and rest==b'\x00'
    guard=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(byname('localArenaEarnedPrizes'))+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # Keep the original two-column preview but never offer real ad or
    # premium purchase on a settled local battle. Premium is snapshotted at settlement.
    for name in ('initialize','doAnim'):
        start,end,header,code,rest=method('BMScreenBattleResultPremium',name)
        assert rest==b'\x00' and code.startswith(b'\xd0\x30')
        i,prefix=cached_prefix(header,'localArenaPremiumActive')
        code=replace_read(code,bytes.fromhex('60852b468f3b00'),i)
        replace_method(start,end,header,code[:2]+prefix+code[2:],rest)
    for name in ('onVideoClick','onPremiumClick'):
        start,end,header,code,rest=method('BMScreenBattleResultPremium',name)
        assert rest==b'\x00' and code.startswith(b'\xd0\x30')
        guard=helper('localArenaBlockBonus')+game.jump(1,0x12)+b'\x47'
        replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # Keep refreshTip entirely original/localized; no custom search prose.
    # Inject a UI-only native reward payload (recursion guard in helper).
    earned, = [i for i,v in names.items() if v[2]=='localArenaEarnedPrizes']
    visual, = [i for i,v in names.items() if v[2]=='localArenaVisualReward']
    start,end,header,code,rest=method('BMScreenMissionWorldMap','tryToOpenItemBox')
    loc=bytes.fromhex('d066987946af7901')
    assert len(code)==215 and code.count(loc)==1 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    assert names[15512][2]=='_clickedItemBoxSlot' and names[15535][2]=='getMissionDB'
    # The native screen owns the private marker. Only remove it after the
    # helper actually committed its progress flag; refused claims retain art.
    clear=b'\xd0\xd0\x66'+game.enc(15512)+b'\x4f'+game.enc(byname('removeMissionOverallView'))+b'\x01'
    handled=b'\x60'+game.enc(cls)+b'\xd0\xd0'+loc+b'\x46'+game.enc(byname('localCampaignChapterClaimed'))+b'\x02'+game.jump(len(clear),0x12)+clear+b'\x47'
    checked=b'\x60'+game.enc(cls)+b'\xd0\xd0'+loc+b'\x46'+game.enc(byname('localCampaignWorldBox'))+b'\x02'+game.jump(len(handled),0x12)+handled
    replace_method(start,end,header,code[:2]+checked+code[2:],rest)
    start,end,header,code,rest=method('BMDataManager','missionCompletedSuccess')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    pre=b'\x60'+game.enc(cls)+b'\xd0\xd1\xd2\x4f'+game.enc(byname('localCampaignLootBefore'))+b'\x03'
    replace_method(start,end,header,code[:2]+pre+code[2:],rest)
    start,end,header,code,rest=method('BMScreenBattleResult','setPrizes')
    assert len(code)==298 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    guard=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(earned)+b'\x01'+game.jump(1,0x12)+b'\x47'
    stage=b'\x60'+game.enc(cls)+b'\x62\x05\x4f'+game.enc(byname('localCampaignLootStage'))+b'\x01'
    raid_display=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(byname('localRaidEarnedPrizes'))+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+guard+raid_display+stage+code[2:],rest)
    # Native original score getter is untouched unless an exact, durably
    # committed local terminal is currently on the stock battle result.
    start,end,header,code,rest=method('BMRaidData','raidLastMissionScore')
    assert len(code)==36 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    score=helper('localRaidResultScore')+b'\x2a'+game.jump(1,0x12)+b'\x48\x29'
    replace_method(start,end,header,code[:2]+score+code[2:],rest)
    start,end,header,code,rest=method('BMScreenBattle','closeScreenSuccess')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    guard=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(byname('localArenaCloseSettled'))+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    start,end,header,code,rest=method('BMScreenBattleResultPremium','refreshScreen')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(86,0)+b'\x47',rest)
    # Display-only reward already credited to freePackages: avoid native grant twice.
    start,end,header,code,rest=method('BMDataManager','giveRewardPopup')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    guard=b'\x60'+game.enc(cls)+b'\xd1\x46'+game.enc(visual)+b'\x01'+game.jump(2,0x12)+b'\x21\x48'
    boxgrant=bytes.fromhex('d066f238d16682044f8e4801')
    assert code.count(boxgrant)==1 and names[9230][2]=='addFreePackages'
    grant=b'\x60'+game.enc(cls)+b'\xd0\xd1\x4f'+game.enc(byname('localCampaignLootVisual'))+b'\x02'
    # Exact original row binding occurs after native addScreen but before
    # refreshScreen of the newly allocated reward Array. Pass original reward
    # object identity (param1), exact screen owner, and exact Array-local6.
    tail=bytes.fromhex('60862b66863e6206d2274fbc510347')
    assert code.endswith(tail) and len(code)==1292 and names[7942][2]=='screenDisplayReward'
    binder=b'\x60'+game.enc(cls)+b'\xd1'+bytes.fromhex('60862b66863e6206')+b'\x4f'+game.enc(byname('bindQuestReward'))+b'\x03'
    assert code.count(tail)==1
    code=code[:-len(tail)]+binder+tail
    replace_method(start,end,header,code[:2]+guard+code[2:].replace(boxgrant,game.pad(grant,len(boxgrant))),rest)
    start,end,header,code,rest=method('BMScreenBattleResult','refreshScreen')
    tip=bytes.fromhex('d066ff820160852b66ee3526d146e70b0261ef05')
    assert len(code)==220 and rest==b'\x00' and code.count(tip)==1
    replace_method(start,end,header,code.replace(tip,tip+dispatch(49,0)),rest)
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','searchForBattleClicked')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(23,0)+b'\x47',rest)
    # Native Arena buttons retain original assets and open local features.
    for name,op in [('leagueClicked',35)]:
        start,end,header,code,rest=method('BMScreenMultiPlayerLadder',name)
        assert code.startswith(b'\xd0\x30') and rest==b'\x00'
        replace_method(start,end,header,b'\xd0\x30'+dispatch(op,0)+b'\x47',rest)
    # Prevent hidden/disabled online routes; ordinary back and native shop stay.
    for name in ['btn2v2Clicked','btn3v3Clicked','kinShopClicked','mechBuildsClicked']:
        start,end,header,code,rest=method('BMScreenMultiPlayerLadder',name)
        replace_method(start,end,header,b'\xd0\x30\x47',rest)
    # Native chat screen, read-only and no socket/frame polling. Preserve
    # stock refresh/art, buttons, channel dropdown and original search dialog.
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','chatRoomClicked')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(100,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenMultiPlayerChat','refreshScreen')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    # Force native enterChat argument false (including native reload).
    replace_method(start,end,header,code[:2]+b'\x27\xd5'+code[2:-1]+dispatch(102,0)+b'\x47',rest)
    for name,op in [('onEnterFrameTrigger',103),('backToLadderClicked',101),('backClicked',101),('sendChatMessage',104),('findPlayerClicked',104),('battleInvitationsEnabledClicked',104),('battleInvitationsDisabledClicked',104)]:
        start,end,header,code,rest=method('BMScreenMultiPlayerChat',name)
        replace_method(start,end,header,b'\xd0\x30'+dispatch(op,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenMultiPlayerChat','channelClickedSub')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47')
    replace_method(start,end,header,code[:-1]+dispatch(102,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenSearchForPlayer','searchClicked')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(104,0)+b'\x47',rest)
    # Genuine local Arena team replay: capture typed native state and actions,
    # never interpolate or recalculate damage. Keep the native renderer.
    start,end,header,code,rest=method('BMScreenBattle','initializeBattleReport')
    anchor=bytes.fromhex('d04ff2550047')
    assert len(code)==482 and code.endswith(anchor) and rest==b'\x00'
    assert names[10464][2]=='_battleTurnData' and names[10745][2]=='_localSpecialAbilitiesActivated' and names[10470][2]=='_turn'
    rc_start,rc_action,rc_playing,rc_play,rc_end,rc_list=[next(i for i,v in names.items() if v[2]==n) for n in ('localReplayCaptureStart','localReplayCaptureAction','localReplayIsPlaying','localReplayPlay','localReplayEnd','localReplayList')]
    capture=b'\x60'+game.enc(cls)+b'\xd0\xd0\x66'+game.enc(10464)+b'\x4f'+game.enc(rc_start)+b'\x02'
    replace_method(start,end,header,code[:-len(anchor)]+capture+anchor,rest)
    start,end,header,code,rest=method('BMScreenBattle','addBattleReportReplayAction')
    anchor=bytes.fromhex('d066b95266f2b60166dcb60124000e150000')
    assert len(code)==148 and code.count(anchor)==1 and rest==b'\x00'
    capture=b'\x60'+game.enc(cls)+b'\xd1\xd0\x66'+game.enc(10464)+b'\xd0\x66'+game.enc(10745)+b'\xd0\x66'+game.enc(10470)+b'\x4f'+game.enc(rc_action)+b'\x04'
    replace_method(start,end,header,code.replace(anchor,capture+anchor),rest)
    # Stock Replay tab and rows; no code lookup or online sharing for guest.
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','replaysClicked')
    assert len(code)==14 and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(93,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenReplays','refreshScreen')
    assert len(code)==297 and code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(94,0)+b'\x47',rest)
    for name in ['showReplayCode','loadReplayByCodeClicked']:
        start,end,header,code,rest=method('BMScreenReplays',name)
        assert code.startswith(b'\xd0\x30') and rest==b'\x00'
        guard=b'\x60'+game.enc(cls)+b'\x46'+game.enc(rc_list)+b'\x00'+game.jump(1,0x12)+b'\x47'
        replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    start,end,header,code,rest=method('BMScreenReplays','activateReplay')
    assert len(code)==37 and names[12613][2]=='_selectedReplayID' and rest==b'\x00'
    guard=b'\x60'+game.enc(cls)+b'\xd0\x66'+game.enc(12613)+b'\x46'+game.enc(rc_play)+b'\x01'+game.jump(1,0x12)+b'\x47'
    # Exact private QName is encoded in original getproperty, not another
    # class's identically named field.
    assert bytes.fromhex('d066c562') in code
    guard=b'\x60'+game.enc(cls)+bytes.fromhex('d066c562')+b'\x46'+game.enc(rc_play)+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # Native unpackReplay calls the campaign addInstantMultipleMechs even
    # for 1v1; never construct nonexistent slot2 for our recorded battle.
    start,end,header,code,rest=method('BMScreenVS','addInstantMultipleMechs')
    assert len(code)==359 and rest==b'\x00'
    guard=b'\x60'+game.enc(cls)+b'\x46'+game.enc(rc_playing)+b'\x00'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    start,end,header,code,rest=method('BMScreenBattle','endReplaySub')
    assert code==bytes.fromhex('d030d0274fa3550147') and rest==b'\x00'
    guard=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(rc_end)+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # Native league screen receives only locally typed rows, no network query.
    start,end,header,code,rest=method('BMScreenTransitionsManager','communityRankingListClicked')
    target=classes['BMScreenTransitionsManager']['openCommunityRankingListSub'][0]
    assert names[target][2]=='openCommunityRankingListSub' and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30\xd0\x4f'+game.enc(target)+b'\x00\x47',rest)
    for name in ['getRankingList','activateWeeklyCountdown','showOnlineClickedSub']:
        start,end,header,code,rest=method('BMScreenRankingList',name)
        replace_method(start,end,header,b'\xd0\x30\x47',rest)
    # Native reference prize page; no online prize/claim routes.
    start,end,header,code,rest=method('BMScreenRankingList','onPrizeListClick')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(96,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenRankingList','onEnterFrameTrigger')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,code[:2]+dispatch(95,0)+code[2:],rest)
    start,end,header,code,rest=method('BMScreenLadderSeasonInfo','refreshTournamentCountdown')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(97,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenLadderSeasonInfo','showStructureAndRules')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(98,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenRankingList','refreshScreen')
    assert code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(36,0)+b'\x47',rest)
    for name in ['playersClickedSub','clansClickedSub']:
        start,end,header,code,rest=method('BMScreenRankingList',name)
        assert code.endswith(b'\x47') and rest==b'\x00'
        replace_method(start,end,header,code[:-1]+dispatch(36,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenRankingList','rankingListItemClicked')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(37,2)+b'\x47',rest)
    # Do not open network replay banners from this local lobby.
    start,end,header,code,rest=method('BMScreenMultiPlayerLadder','refreshSpecialOffers')
    replace_method(start,end,header,b'\xd0\x30\x47',b'\x00')
    # Stage local opponent data before native createPlayerData deserializes it.
    start,end,header,code,rest=method('BMDataManager','createPlayerData')
    pre=b'\x60'+game.enc(cls)+b'\x24\x18\xd0\xd1\x4f'+game.enc(cls+2)+b'\x03'
    assert code.startswith(b'\xd0\x30')
    replace_method(start,end,header,code[:2]+pre+code[2:],rest)
    # Keep native quit confirmation and cleanup. Local Arena and completed-tutorial campaign expose quit
    # because the underlying local engine labels its game type tutorial-PVE.
    start,end,header,code,rest=method('BMScreenBattle','enableTopInterfaceButtons')
    assert code.endswith(b'\x47')
    replace_method(start,end,header,code[:-1]+dispatch(25,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenBattle','surrenderSuccess')
    assert code.startswith(b'\xd0\x30')
    guard=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(byname('localArenaSurrenderConfirmed'))+b'\x01'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    # AIR ships generalLibraryExt.swf in the APK. The mobile after-init
    # path instead tries an HTTP URL, unavailable in the offline package.
    # Use the original local pre-init asset chain, same path as generalLibrary.
    start,end,header,code,rest=method('BMExternalAssetsManager','shouldLoadGeneralLibraryExtensionAfterInit')
    assert code==bytes.fromhex('d0302648') and rest==b'\x00'
    replace_method(start,end,header,bytes.fromhex('d0302748'),rest)

    # Original gold storefront, local currency only; keep nonlocal native methods.
    for q,name in [(5509,'dataM'),(6946,'player1PlayerID'),(7187,'LOCAL_PLAYER_ID'),
                   (9406,'currentCategory'),(9517,'category_gold')]:
        assert names[q][2]==name
    dm=b'\x60'+game.enc(5509)
    local=dm+b'\x66'+game.enc(6946)+dm+b'\x66'+game.enc(7187)
    start,end,header,code,rest=method('BMShopManager','buyGold')
    assert len(code)==95 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    handled=b'\x60'+game.enc(cls)+b'\x24\x46\xd1\xd2\x4f'+game.enc(cls+2)+b'\x03\x47'
    replace_method(start,end,header,code[:2]+local+game.jump(len(handled),0x14)+handled+code[2:],rest)
    start,end,header,code,rest=method('BMShopManager','showBuyMoreTokensYesNoPopup')
    assert len(code)==131 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    category=b'\xd0\x66'+game.enc(9406)+b'\xd0\x66'+game.enc(9517)
    handled=dispatch(71,1)+b'\x47'
    premium_category=b'\xd0\x66'+game.enc(9406)+b'\xd0\x66'+game.enc(9520)
    assert names[9520][2]=='category_premium'
    premium_insufficient=dispatch(107,1)+b'\x47'
    both=category+game.jump(len(handled),0x14)+handled+premium_category+game.jump(len(premium_insufficient),0x14)+premium_insufficient
    guard=local+game.jump(len(both),0x14)+both
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    start,end,header,code,rest=method('BMShopManager','showGoldPackages')
    assert len(code)==257 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    prep=dispatch(72,0)
    replace_method(start,end,header,code[:2]+local+game.jump(len(prep),0x14)+prep+code[2:],rest)
    # Native typed vector initialization copied from settingsAndProfile.
    # Local mode bypasses that server parser; inject only the exact premium table.
    start,end,header,code,rest=method('BMShopManager','showPremium')
    assert len(code)==153 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    vector=bytes.fromhex('60852b60e4ae0160df015301420061e235')
    assert names[6882][2]=='premiumPackages' and names[223][2]=='BMPremiumPackageData' and names[22372][2]=='Vector'
    prep=vector+dispatch(105,0)
    replace_method(start,end,header,code[:2]+local+game.jump(len(prep),0x14)+prep+code[2:],rest)
    start,end,header,code,rest=method('BMShopManager','buyPremium')
    assert len(code)==75 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    handled=b'\x60'+game.enc(cls)+b'\x24\x6a\xd1\xd2\x4f'+game.enc(cls+2)+b'\x03\x47'
    replace_method(start,end,header,code[:2]+local+game.jump(len(handled),0x14)+handled+code[2:],rest)
    # Solo creation: just before updateMissionData, boost fresh native row16.
    start,end,header,code,rest=method('BMDataManager','createMissionLocally')
    at=bytes.fromhex('6204620f4f9b480147')
    assert code.endswith(at) and rest==b'\x00' and names[9243][2]=='updateMissionData'
    boost=b'\x60'+game.enc(cls)+b'\x24\x6c\x62\x10\x4f'+game.enc(cls+2)+b'\x02'
    replace_method(start,end,header,code[:-len(at)]+boost+at,rest)
    # Offline Tokens reference: retain native seven-tab navigation and art,
    # never enter the original platform store or rewarded-video dispatch.
    for q,name in [(9405,'shopView'),(9399,'_currentCategoryID'),(9401,'_screenSource'),(9515,'category_tokens')]:
        assert names[q][2]==name
    start,end,header,code,rest=method('BMShopManager','showTokens')
    assert len(code)==1067 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    handled=(b'\x60'+game.enc(cls)+b'\x24\x6d\xd0\x66'+game.enc(9405)+b'\x4f'+game.enc(cls+2)+b'\x02'
             +b'\xd0\xd0\x66'+game.enc(9515)+b'\x68'+game.enc(9399)
             +b'\xd0\x20\x68'+game.enc(9401)+b'\x47')
    replace_method(start,end,header,code[:2]+local+game.jump(len(handled),0x14)+handled+code[2:],rest)
    # Observed Mechs native preview: no server purchase/redeem or fabricated grant.
    start,end,header,code,rest=method('BMShopManager','useMechsShop')
    assert len(code)==56 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    prep=dispatch(110,0)
    replace_method(start,end,header,code[:2]+local+game.jump(len(prep),0x14)+prep+code[2:],rest)
    start,end,header,code,rest=method('BMShopManager','onMechSelect')
    assert len(code)==17 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    prep=b'\x60'+game.enc(cls)+b'\x24\x6f\xd1\x4f'+game.enc(cls+2)+b'\x02'
    replace_method(start,end,header,code[:2]+local+game.jump(len(prep),0x14)+prep+code[2:],rest)
    start,end,header,code,rest=method('BMShopManager','tryToBuyMech')
    assert len(code)==185 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    handled=b'\x60'+game.enc(cls)+b'\x24\x70\xd1\x4f'+game.enc(cls+2)+b'\x02\x47'
    replace_method(start,end,header,code[:2]+local+game.jump(len(handled),0x14)+handled+code[2:],rest)
    # Native workshop pending starter mech redeem: local only, old items preserved.
    start,end,header,code,rest=method('BMScreenWorkshop','onRedeemMechClicked')
    assert len(code)==31 and code.startswith(b'\xd0\x30') and rest==b'\x00' and names[15350][2]=='_currentMechID'
    handled=b'\x60'+game.enc(cls)+b'\x24\x72\xd0\xd0\x66'+game.enc(15350)+b'\x4f'+game.enc(cls+2)+b'\x03\x47'
    replace_method(start,end,header,code[:2]+local+game.jump(len(handled),0x14)+handled+code[2:],rest)
    # Original campaign revive: keep the native confirmation/dialog and
    # saving deferral. Replace only the old free local tutorial shortcut.
    start,end,header,code,rest=method('BMScreenMissionBaseMap','reviveClicked')
    saving=bytes.fromhex('d030d066f86f12060000d02668a57047')
    assert len(code)==78 and code.startswith(saving) and rest==b'\x00'
    replace_method(start,end,header,saving+dispatch(80,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenMissionBaseMap','openReviveDialog')
    assert len(code)==193 and code.endswith(bytes.fromhex('4fbc510947')) and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(81,0)+b'\x47',rest)
    # Native buy dialog otherwise redirects insufficient funds to tokens
    # store. Preserve affordability test and affordable original callback.
    start,end,header,code,rest=method('BMScreenBuyConfirmation','buyClicked')
    assert code==bytes.fromhex('d030d046fe5900d066f4590c11000060852b602566e092014fd83901100a0000d04ff55900d04fff590047') and rest==b'\x00'
    insufficient=dispatch(82,0)+b'\x47'
    replace_method(start,end,header,bytes.fromhex('d030d046fe5900d066f459')+game.jump(len(insufficient),0x0c)+insufficient+bytes.fromhex('d04ff55900d04fff590047'),rest)
    # Local abort originally returned synchronously before confirmation
    # installed pleaseWait. Keep native state transitions, defer result.
    start,end,header,code,rest=method('BMScreenMissionBaseMap','abortingMission')
    old_abort=bytes.fromhex('d024002400204f')+game.enc(14502)+b'\x03\x47'
    assert names[14502][2]=='missionAborted' and code.endswith(old_abort) and rest==b'\x00'
    replace_method(start,end,header,code[:-len(old_abort)]+dispatch(84,0)+b'\x47',rest)
    # Original RAID menu artwork and native transition; never switch servers.
    start,end,header,code,rest=method('BMScreenTransitionsManager','raidMenuClicked')
    assert len(code)==47 and names[16362][2]=='openRaidMenuSub' and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(30,0)+b'\xd0\x4f'+game.enc(16362)+b'\x00\x47',rest)
    # Offline weekly claim is only an opt-in LAB path for a durable pending
    # local record. Retain the native initTabs then no stock remote claim.
    start,end,header,code,rest=method('BMScreenRaidMenu','onAddedToStage')
    prefix=bytes.fromhex('d0305df01260466688a501d066dd7e4ff01202d04fe07e00')
    assert len(code)==52 and code.startswith(prefix) and rest==b'\x00'
    replace_method(start,end,header,prefix+dispatch(127,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenRaidClaimReward','initialize')
    assert len(code)==58 and code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(123,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenRaidClaimReward','onClaimClicked')
    assert len(code)==52 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(122,0)+b'\x47',rest)
    # Native menu initializes tabs and handlers; omit only the day/server gating.
    start,end,header,code,rest=method('BMScreenRaidMenu','initTabs')
    anchor=bytes.fromhex('60852b66ff3566cc4d24010f0d0000d060ca95014fe77e0110090000d060cb95014fe77e0147')
    assert len(code)==313 and code.endswith(anchor) and names[16228][2]=='selectBattleTab'
    battle_tab=b'\xd0\x4f'+game.enc(16228)+b'\x00\x47'
    replace_method(start,end,header,code[:-len(anchor)]+battle_tab,rest)
    start,end,header,code,rest=method('BMScreenRaidMenu','tab1Clicked')
    assert len(code)==45 and code.endswith(battle_tab)
    replace_method(start,end,header,b'\xd0\x30'+battle_tab,rest)
    # Rules are native static localized content: open the original tab and
    # retain its complete rules/layout, only mark the captured rules as reference.
    start,end,header,code,rest=method('BMScreenRaidMenu','tab3Clicked')
    assert code==bytes.fromhex('d030d04fe67e0047') and names[16230][2]=='selectRulesTab' and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(44,0)+b'\x47',rest)
    for name,length,op in [('tab2Clicked',8,43),('closeClickedSub',27,45)]:
        start,end,header,code,rest=method('BMScreenRaidMenu',name)
        assert len(code)==length and rest==b'\x00'
        replace_method(start,end,header,b'\xd0\x30'+dispatch(op,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenRaidMenu','initTimer')
    assert len(code)==24 and names[4582][2]=='mcTimer'
    replace_method(start,end,header,bytes.fromhex('d030d066e6232761cb840147'),rest)
    # No raid clocks/reloads or falsely completed days/rewards.
    # Battle.initialize retains original controls, theme preview and artwork;
    # after native initialization apply clearly marked practice-only labels.
    for owner,name,length in [('BMScreenRaidMenu','onTimeEnd',158),
                              ('BMScreenRaidBattle','initRewards',251),
                              ('BMScreenRaidBattle','initTimeLeft',80),
                              ('BMScreenRaidBattle','initDays',187)]:
        start,end,header,code,rest=method(owner,name)
        assert len(code)==length and rest==b'\x00'
        replace_method(start,end,header,b'\xd0\x30\x47',rest)
    start,end,header,code,rest=method('BMScreenRaidBattle','initialize')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    replace_method(start,end,header,code[:-1]+dispatch(41,0)+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenRaidBattle','battleClicked')
    assert len(code)==168 and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(42,0)+b'\x47',rest)
    # Offline roster, no official clan server transition.
    start,end,header,code,rest=method('BMScreenTransitionsManager','communityClanClicked')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(31,0)+b'\x47',rest)
    # The original call-to-action waits for a real multiplayer game, which
    # this offline APK deliberately never reports. Its arrow covers Clan.
    # Leave ordinary tutorial arrows intact; omit only this online nudge.
    start,end,header,code,rest=method('BMScreenMainMenu','refreshMultiplayerCallToActionTutorialArrow')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30\x47',rest)
    # Native clan name entry uses AIR's original input and mobile hit routing.
    start,end,header,code,rest=method('BMScreenClanCreate','createClicked')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    replace_method(start,end,header,b'\xd0\x30'+dispatch(33,0)+b'\x47',rest)
    # Native mobile input routes through getTargetScreens. Clan creation is
    # now above the hangar, not above the original online search screen.
    start,end,header,code,rest=method('BMScreensManager','getTargetScreens')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    get=lambda n:next(i for i,v in names.items() if v[0]==7 and v[1]==1 and v[2]==n)
    def opened(n):return b'\xd0\x60'+game.enc(get(n))+b'\x46'+game.enc(get('isScreenOpened'))+b'\x01'
    target=b'\x60'+game.enc(get('SCR_CLAN_CREATE'))+b'\x56\x01\x48'
    for n in ('SCR_CONFIRMATION','SCR_LOAD_EXTERNAL_LIBRARY','SCR_LOST_CONNECTION','SCR_SUPPORT_TICKET','SCR_RECONNECTING','SCR_DEBUGGER'):
        target=opened(n)+game.jump(len(target),0x11)+target
    target=opened('SCR_CLAN_CREATE')+game.jump(len(target),0x12)+target
    # Modal results must monopolize local AIR touch routing. Otherwise taps
    # are dispatched to the hidden upgrade screen, possibly re-running UI.
    assert names[cls+17][2]=='localUpgradeTarget' and names[cls+18][2]=='localUpgradeClick'
    result_target=b'\x60'+game.enc(cls)+b'\xd0\x46'+game.enc(cls+17)+b'\x01\x2a\x20'+game.jump(1,0x13)+b'\x48\x29'
    replace_method(start,end,header,code[:2]+result_target+target+code[2:],rest)
    start,end,header,code,rest=method('BMScreensManager','mouseClickDetector')
    assert code.startswith(b'\xd0\x30') and rest==b'\x00'
    result_click=b'\x60'+game.enc(cls)+b'\xd0\xd1\x46'+game.enc(cls+18)+b'\x02'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,code[:2]+result_click+code[2:],rest)
    # A direct BMBasicButton event can run the original backClicked before
    # the manager's bubbling click. Set native removeScreen's optional
    # disable-next-click flag only for the local guest (online false as before).
    for owner in ('BMScreenHangerBoostComplete','BMScreenHangerTransformComplete'):
        start,end,header,code,rest=method(owner,'backClicked')
        gate=b'\x96\x12\x14\x00\x00'
        assert code.count(gate)==1 and code.endswith(b'\x47') and rest==b'\x00'
        body=code[code.index(gate)+len(gate):-1]
        assert body.endswith(b'\x4f'+game.enc(get('removeScreen'))+b'\x01') and len(body)==20
        dm=b'\x60'+game.enc(5509)
        assert names[5509][2]=='dataM'
        local=dm+b'\x66'+game.enc(get('player1PlayerID'))+dm+b'\x66'+game.enc(get('LOCAL_PLAYER_ID'))+b'\xab'
        body=body[:-1-len(game.enc(get('removeScreen')))-1]+local+b'\x4f'+game.enc(get('removeScreen'))+b'\x02'
        pos=code.index(gate)
        replace_method(start,end,header,code[:pos]+b'\x96'+game.jump(len(body),0x12)+body+b'\x47',rest)
    # Independent local Arena/Raid uses regular-PVE mechanics but not its
    # first-two-win training menu. That menu inserts sideWeapon1 even when
    # absent (top-only mech), then dereferences the missing player item.
    # Preserve genuine campaign/tutorial and every other AI/PVE predicate.
    start,end,header,code,rest=method('BMScreenBattleInterfaceBottom','refreshInterfaceType')
    assert rest==b'\x00' and names[cls+19][2]=='localEarlyPveInterface'
    native=bytes.fromhex('60852b66ef38')
    assert names[5509][2]=='dataM' and names[7279][2]=='playingVSComputer' and code.count(native)==4
    # New names have three-byte U30 indices, so cache the class closure
    # in a fresh AVM2 local at method entry. getlocal (2) + getproperty (4)
    # exactly matches the original getlex (3) + getproperty (3) sequence.
    # Prefix follows pushscope; all native branch offsets and switch targets
    # remain unchanged because no native branch targets the initial prologue.
    extra=header[1];assert extra<128 and code.startswith(b'\xd0\x30')
    header[1]+=1
    prefix=b'\x60'+game.enc(cls)+b'\x63'+game.enc(extra)
    hook=b'\x62'+game.enc(extra)+b'\x66'+game.enc(cls+19)
    assert len(hook)==len(native)
    replace_method(start,end,header,code[:2]+prefix+code[2:].replace(native,hook),rest)
    # Arena shares the original guest tutorial-PVE item namespace, not
    # tutorial combat rules. Each exact native condition retains its original
    # behavior except when the active independent local Arena/ghost owns it.
    assert names[cls+26][2]=='localArenaFullCombat'
    arena_guard=b'\x60'+game.enc(cls)+b'\x46'+game.enc(cls+26)+b'\x00'
    # Ranked Arena bot skill: exact native private pointers and fire flags.
    # The helper returns a native legal weapon record or null. No direct
    # action calls, no AP/energy/heat writes and no global AI changes.
    dumb_name,=[i for i,v in names.items() if v[2]=='localArenaRankedDumbRatio']
    weapon_name,=[i for i,v in names.items() if v[2]=='localArenaRankedWeapon']
    for index,key in [(8876,'computerPlayerID'),(8867,'screenBattle'),(8875,'computerMechBattleData'),(8871,'opponentMechBattleData'),(8886,'fireWeapon'),(8887,'fireWeaponType'),(8888,'fireWeaponEquipmentID'),(22092,'type'),(22093,'equipmentID')]:
        assert names[index][2]==key
    def ai_read(i):return b'\xd0\x66'+game.enc(i)
    start,end,header,code,rest=method('BMComputerManager','getPlayDumbRatio')
    assert len(code)==362 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    call=b'\x60'+game.enc(cls)+b''.join(ai_read(i) for i in (8876,8867,8875,8871))+b'\x46'+game.enc(dumb_name)+b'\x04'
    # -1 is the untouched native path; otherwise return rank-specific uint.
    guard=call+b'\x2a\x24\xff'+game.jump(2,0x13)+b'\x74\x48\x29'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    start,end,header,code,rest=method('BMComputerManager','setAvailableMotionAndFiringActions')
    assert len(code)==3511 and rest==b'\x00' and code.startswith(b'\xd0\x30')
    native_flags=bytes.fromhex('d02668b645d0620e66ccac0168b745d0620e66cdac0168b845')
    assert code.count(native_flags)==1
    extra=header[1];assert extra==42;header[1]+=1
    call=b'\x60'+game.enc(cls)+ai_read(8876)+ai_read(8867)+b'\x46'+game.enc(weapon_name)+b'\x02'
    flags=native_flags.replace(b'\x62\x0e',b'\x62'+game.enc(extra))
    selected=b'\x63'+game.enc(extra)+flags+b'\x47'
    guard=call+b'\x2a\x20'+game.jump(len(selected),0x13)+selected+b'\x29'
    replace_method(start,end,header,code[:2]+guard+code[2:],rest)
    assert [names[cls+i][2] for i in range(27,31)]==[
        'localArenaSkipOpponentOverride','localArenaSkipDefenderFloor',
        'localArenaSkipDamageFloor','localArenaSkipForcedMove']
    def skip_training_branch(owner, name, size, anchor, predicate):
        start,end,header,code,rest=method(owner,name)
        anchor=bytes.fromhex(anchor)
        assert len(code)==size and rest==b'\x00' and code.count(anchor)==1
        pos=code.index(anchor)
        assert anchor[-4] in (0x12,0x14) and code.startswith(b'\xd0\x30')
        resume=pos+len(anchor)
        target=resume+int.from_bytes(anchor[-3:],'little',signed=True)
        assert resume<target<len(code)
        # No trampoline/backward jumps: AIR verifier requires a label at
        # backward destinations, which arbitrary original instructions lack.
        # Cache the admin closure in an unused register (same technique as
        # refreshInterfaceType), evaluate a mode-specific predicate at the
        # original condition, and keep the original forward skip distance.
        extra=header[1];assert extra<128
        header[1]+=1
        prefix=b'\x60'+game.enc(cls)+b'\x63'+game.enc(extra)
        if name=='executeTurn':
            # Before native AI decision/reset, queue only the scoped native
            # one-AP reserve switch. If accepted, clear the same private
            # desiredWeaponInfo as original full-AP turn and return once.
            # False resumes the exact previously-patched native AI.
            switch_name,=[i for i,v in names.items() if v[2]=='localArenaRankedSwitch']
            assert names[8879][2]=='desiredWeaponInfo'
            clear=b'\xd0\x20\x68'+game.enc(8879)+b'\x47'
            assert code.count(clear[:-1])==1
            dispatch_switch=b'\x60'+game.enc(cls)+b'\xd1\xd2\x46'+game.enc(switch_name)+b'\x02'
            prefix+=dispatch_switch+game.jump(len(clear),0x12)+clear
        check=b'\x62'+game.enc(extra)+b'\x46'+game.enc(cls+predicate)+b'\x00'
        check=game.pad(check,len(anchor)-4)+b'\x11'+anchor[-3:]
        assert len(check)==len(anchor)
        patched=code[:2]+prefix+code[2:pos]+check+code[resume:]
        if name=='createMechBattleData':
            # Reuse the already cached MechAdmin class and native public
            # winsVSComputer QName. Same-length receiver swap; all switch
            # destinations, HP assignment and damaged-enemy reduction remain.
            assert names[9083][2]=='winsVSComputer'
            counter_read=bytes.fromhex('620966fb46631e')
            assert patched.count(counter_read)==1
            replacement=b'\x62'+game.enc(extra)+counter_read[2:]
            assert len(replacement)==len(counter_read)
            patched=patched.replace(counter_read,replacement,1)
        replace_method(start,end,header,patched,rest)
    # Opponent HP must be the native setHPMax equipment value, not tutorial
    # win-count overrides or unrelated mission damaged-enemy reduction.
    skip_training_branch('BMScreenBattle','createMechBattleData',2346,
        '608e0a66d3890127148d0100',27)
    # Original createMyMech/initPlayerData select the map's active mech,
    # and spawnMech records a switch, only for Campaign/Raid. Local guest
    # uses tutorial-PVE type, so the global classifier reports false.
    # Replace ONLY these three getlex receivers; native branches, player
    # identity check, slot assignment, rendering and global resolver stay.
    for owner,name,size,expected_extra in [('BMScreenBattle','spawnMech',466,8),
        ('BMScreenBattle','initPlayerData',218,5),('BMScreenVS','createMyMech',132,2)]:
        start,end,header,code,rest=method(owner,name)
        assert len(code)==size and rest==b'\x00' and code.startswith(b'\xd0\x30')
        assert names[1294][2]=='BattleTypeResolver' and names[17615][2]=='isCampaign'
        old=b'\x60'+game.enc(1294)+b'\x66'+game.enc(17615)
        assert code.count(old)==1
        extra=header[1];assert extra==expected_extra
        header[1]+=1
        prefix=b'\x60'+game.enc(cls)+b'\x63'+game.enc(extra)
        new=b'\x62'+game.enc(extra)+b'\x02'+b'\x66'+game.enc(17615)
        assert len(new)==len(old)
        code=code.replace(old,new,1)
        if name=='initPlayerData':
            # Suppress the PVE human AP=1 exception only for ranked local
            # opening. Native current player AP=1, other AP=2, all formats.
            native_ap=bytes.fromhex('60852b66ef38')
            assert code.count(native_ap)==1
            ap_hook=b'\x62'+game.enc(extra)+b'\x66'+game.enc(byname('localRankedInitialPveAP'))
            assert len(ap_hook)==len(native_ap)
            code=code.replace(native_ap,ap_hook,1)
        replace_method(start,end,header,code[:2]+prefix+code[2:],rest)
    # Native zero-HP defender must stay zero to settle loss naturally.
    skip_training_branch('BMScreenBattle','setNewDataForDefender',703,
        '60852b66ab36600a66e3910114060000',28)
    # Skip only the tutorial fatal-shot floor; retain original damage.
    skip_training_branch('BMScreenBattle','fireLocallyCalculations',2754,
        '608e2b46b54300122b0000',29)
    # Preserve the original !userAutopilot branch; only bypass forced
    # tutorial movement for a real local Arena bot turn.
    skip_training_branch('BMComputerManager','executeTurn',789,
        'd066a44566fb46240014230000',30)
    # Reuse the native non-tutorial map generator by passing its default
    # win-count threshold in this invocation only. Actual profile counter,
    # player level, and the original map randomization stay untouched.
    start,end,header,code,rest=method('BMDataManager','getMapTotalStepsAndPlayerPositions')
    assert len(code)==800 and code.startswith(b'\xd0\x30') and rest==b'\x00'
    use_regular=bytes.fromhex('2405746304')
    replace_method(start,end,header,code[:2]+arena_guard+game.jump(len(use_regular),0x12)+use_regular+code[2:],rest)
    # Keep native difficulty selection and chapter requirements; route taps
    # on the opened panel before the world-map drag surface can consume them.
    start,end,header,code,rest=method('BMScreenMissionDifficulty','show')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47') and rest==b'\x00'
    assert names[14613][2]=='_startX' and code.count(b'\xd0\x66'+game.enc(14613))==1
    touch=b'\x60'+game.enc(cls)+b'\x24\x20\xd0\xd0\x66'+game.enc(14613)+b'\x4f'+game.enc(cls+2)+b'\x03'
    replace_method(start,end,header,code[:-1]+touch+b'\x47',rest)
    start,end,header,code,rest=method('BMScreenDailyLoginStreakBonus','mouseHitAreaClickedSub')
    assert code.startswith(b'\xd0\x30')
    replace_method(start,end,header,b'\xd0\x30'+dispatch(28,0)+b'\x47',rest)
    # The captured calendar is a Dictionary, not an Array. Its native
    # description reads .length (undefined); the exact capture has 21 days.
    start,end,header,code,rest=method('BMScreenDailyLoginStreakBonus','languageUpdate')
    length=bytes.fromhex('60852b66843766d4b701')
    if code.count(length)!=1 or rest!=b'\x00' or names[7044][2]!='dailyLoginStreakData' or names[23508][2]!='length':
        raise ValueError('Native calendar description changed')
    replace_method(start,end,header,code.replace(length,game.pad(b'\x24\x15',len(length))),rest)
    # Persist original visual toggles after their native profile setter.
    start,end,header,code,rest=method('BMScreenProfileOptions','refreshGameSettings')
    assert code.startswith(b'\xd0\x30') and code.endswith(b'\x47')
    pref=b'\x60'+game.enc(cls)+b'\x24\x1d\xd1\x4f'+game.enc(cls+2)+b'\x02'
    replace_method(start,end,header,code[:-1]+pref+b'\x47',rest)
    # When a from-back pull is interrupted, native endCurrentPush uses minus
    # although the normal pushMeHandler adds this same signed distance.
    # Scope the one arithmetic correction to local Arena only (no replay).
    # This leaves the native target coordinates, callback and cleanup intact.
    start,end,header,code,rest=method('BMMechBattleData','endCurrentPush')
    assert code==bytes.fromhex('d030d066ed44123d000060f7082cbecb02d066da04a04ffb1601d066ad44d066d744d066d844d066ad44668e9601a2a161d802d0240068d944d0d066db444fda4401d02768ed4447') and rest==b'\x00'
    assert names[8820][2]=='_pushMeFromBack'
    arithmetic=bytes.fromhex('a2a161d802')
    assert code.count(arithmetic)==1
    # At this point stack contains mechView, pre-push x, distance*scaleX.
    # False or non-Arena or replay runs original subtract instruction.
    add=b'\xa0'+game.jump(1)
    replay=helper('localReplayIsPlaying')+game.jump(len(add),0x11)+add
    scope=helper('localArenaFullCombat')+game.jump(len(replay),0x12)+replay
    from_back=b'\xd0\x66'+game.enc(8820)+game.jump(len(scope),0x12)+scope+b'\xa1'
    code=code.replace(arithmetic,b'\xa2'+from_back+b'\x61\xd8\x02')
    # The only native branch targets the final returnvoid.
    code=code[:6]+game.jump(len(code)-11,0x12)+code[10:]
    replace_method(start,end,header,code,rest)
    # Some original movement calls suppress camera refresh, and temporary
    # teleport zoom returns to auto with stale code-step markers. In local
    # active battles only, use the existing marker refresh and frame budget.
    # Native automatic zoom math, manual selection, actual coordinates, and
    # normal refresh=true paths remain intact.
    assert names[10737][2]=='_screenInitiated'
    camera_scope=b'\xd0\x66'+game.enc(10737)
    def camera_guard(body):
        local=helper('localBattleCameraRefresh')+game.jump(len(body),0x12)+body
        return camera_scope+game.jump(len(local),0x12)+local
    push_view=bytes.fromhex('d0d066c951d066a353a068c951d024014fab5501d024024fab5501')
    view=bytes.fromhex('d0d066c951d066a253a068c951d024014fab5501d024024fab5501')
    start,end,header,code,rest=method('BMScreenBattle','pushMech')
    ret=bytes.fromhex('62136212a248')
    assert len(code)==474 and code.endswith(ret) and code.count(push_view)==1 and rest==b'\x00'
    # Existing true branch already refreshes camera. Only false and actual
    # nonzero movement (_loc19_) get its exact same native +40/markers.
    local=camera_guard(push_view)
    positive=b'\x62\x13\x24\x00'+game.jump(len(local),0x0e)+local # ifngt => skip <=0/NaN
    extra=b'\x62\x07'+game.jump(len(positive),0x11)+positive
    replace_method(start,end,header,code[:-len(ret)]+extra+ret,rest)
    start,end,header,code,rest=method('BMScreenBattle','pushAnimEnded')
    assert len(code)==76 and code.startswith(b'\xd0\x30\xd1') and code.count(view)==1 and rest==b'\x00'
    local=camera_guard(view)
    extra=b'\xd1'+game.jump(len(local),0x11)+local
    replace_method(start,end,header,code[:2]+extra+code[2:],rest)
    start,end,header,code,rest=method('BMScreenBattle','teleportSuccessSub')
    # Only the temporary auto-zoom branch: native explicit zoomClicked call
    # remains first, then refresh both newly assigned code-step markers.
    old=bytes.fromhex('d066865212090000d04fad5500101b0000')
    assert len(code)==481 and code.count(old)==1 and rest==b'\x00'
    at=code.index(old)+8
    assert code[at:at+5]==bytes.fromhex('d04fad5500')
    replace_method(start,end,header,game.extend_at(code,at,at+5,camera_guard(view)),rest)
    # ORIGINAL MOBILE comparator: do not patch native renderer startup,
    # finalizeAsset, colorItemGrp, item initialization, mech assembly or
    # mobile quality controls. Keep only the offline breathing/particles save.
    print("ORIGINAL MOBILE comparator: native graphics/quality bytecode preserved")

    for start,end,body in sorted(edits,reverse=True):""")
# Settings-only ADMIN installs its native button as a ProfileOptions child.
# Genuine uncaught errors still display independently of ADMIN visibility.
errors = Path('scripts/AdminErrors.as').read_text(encoding='utf-8')
# Build string is shown only in the native ProfileOptions screen.
build = Path('patches/rebuild.txt').read_text(encoding='utf-8').split()[-1]
if errors.count('__BUILD__') != 1 or not build.isdigit():
    raise ValueError('Не подставлен номер сборки')
ui = errors.replace('__BUILD__', build) + ui
print('номер сборки в настройках: v' + build)
start = src.index('    private var timer:Timer')
end = src.index("\n'''\n\n\ndef compile_admin")
src = src[:start] + ui + src[end:]
# Queue valid paid or earned boxes atomically when native inventory has no room.
src = once(src, 'if (limit && limit.maxSize>0 && !limit.isInGracePeriod() &&\n                data.getNumOfInventoryItemsForInventorySize()+num>limit.maxSize) throw new Error("Inventory full");',
    'if (unclaimed && !savedCards && limit && limit.maxSize>0 && !limit.isInGracePeriod() &&\n                data.getNumOfInventoryItemsForInventorySize()+num>limit.maxSize) throw new Error("Inventory full");')
src = once(src, 'var cards:Array=[], ids:Array=[], packages:Array=prof.freePackages.concat();',
    'var cards:Array=[], ids:Array=[], packages:Array=prof.freePackages.concat();\n            var deferred:Boolean=false;')
src = once(src, 'var added:uint=data.addPlayerItemDataToInventory(data.player1PlayerID,itemID,0,0,0,0);\n                    cards.push(itemID); ids.push(added);',
    'cards.push(itemID);')
src = once(src, '                if (free) {\n                    d.count--;',
    '                deferred=!LocalPendingBoxes.fits(data,cards);\n                if(deferred&&unclaimed)throw Error("Inventory full");\n                if(deferred)LocalPendingBoxes.enqueue(data,free?(timedFortune?701:1000):id,cards,free?"timed":"paid");\n                else for each(var card:int in cards)ids.push(data.addPlayerItemDataToInventory(data.player1PlayerID,card,0,0,0,0));\n                if (free) {\n                    d.count--;')
src = once(src, 'data.guestSharedObject.data.items.length!=player.items.length)',
    'data.guestSharedObject.data.items.length!=player.items.length||!LocalPendingBoxes.verify(data))')
src = once(src, '            screens.addScreen(screenClass.SCR_ITEM_CARDS);',
    '            if(deferred){owner.refresh();screens.addScreen(screenClass.SCR_GET_ITEMS_NO_SPACE);return;}\n            screens.addScreen(screenClass.SCR_ITEM_CARDS);')
src = once(src, 'return LocalCampaignLoot.claimable(Object(getDefinitionByName(PKG+"BMDataManager")).getInstance(),id);',
    'var dm:Object=Object(getDefinitionByName(PKG+"BMDataManager")).getInstance();return LocalCampaignLoot.claimable(dm,id)||LocalPendingBoxes.claimable(dm,id);')
src = once(src, '    Path(work + "/admin/LocalCampaignLoot.as").write_text(Path("scripts/LocalCampaignLoot.as").read_text(encoding="utf-8"),encoding="utf-8")',
    '    Path(work + "/admin/LocalPendingBoxes.as").write_text(Path("scripts/LocalPendingBoxes.as").read_text(encoding="utf-8"),encoding="utf-8")\n    Path(work + "/admin/LocalCampaignLoot.as").write_text(Path("scripts/LocalCampaignLoot.as").read_text(encoding="utf-8"),encoding="utf-8")')
# Separate commit checks to identify actual runtime mismatches without suppressing any guard.
src = once(src, '                if(data.guestSharedObject.flush()!="flushed" ||\n                   data.guestSharedObject.data.profile.tokens!=prof.tokens ||\n                   data.guestSharedObject.data.profile.freePackages!=prof.getFreePackagesString() ||\n                   data.guestSharedObject.data.profile.itemBoxesBought!=prof.itemBoxesBought_guest ||\n                   data.guestSharedObject.data.mechBoxState.fortuneCount!=d.fortuneCount ||\n                   data.guestSharedObject.data.items.length!=player.items.length||!LocalPendingBoxes.verify(data))\n                    throw Error("Box guest transaction unavailable");',
    '                var flushResult:String=data.guestSharedObject.flush();\n                var root:Object=data.guestSharedObject.data;\n                if(flushResult!="flushed")throw Error("Box save flush: "+flushResult);\n                if(root.profile.tokens!=prof.tokens)throw Error("Box wallet: "+root.profile.tokens+" / "+prof.tokens);\n                if(root.profile.freePackages!=prof.getFreePackagesString())throw Error("Box package: "+root.profile.freePackages+" / "+prof.getFreePackagesString());\n                if(root.profile.itemBoxesBought!=prof.itemBoxesBought_guest)throw Error("Box counter: "+root.profile.itemBoxesBought+" / "+prof.itemBoxesBought_guest);\n                if(root.mechBoxState.fortuneCount!=d.fortuneCount)throw Error("Box fortune count");\n                if(root.items.length!=player.items.length)throw Error("Box items: "+root.items.length+" / "+player.items.length);\n                if(!LocalPendingBoxes.verify(data))throw Error("Box pending queue invalid");')
# Native level-up direct-item ceremony uses CUSTOM_ITEMS_BOX_ID (1001).
src = once(src, 'screens.screenItemCards.refreshScreen(cards,ids,id);', 'screens.screenItemCards.refreshScreen(cards,ids,pendingCards&&id==3?1001:id);')
# Preserve the native save exception offsets: the original reset call is
# already replaced with NOPs in v110. Redirect just those bytes to a tail
# guard BEFORE native raw profile writes. Dormant while no local map is bound.
src = once(src, "    replace_method(start,end,header,code.replace(reset,b'\\x02'*len(reset)),rest)", r"""    q,=[i for i,v in names.items() if v[2]=='localRaidMapSaveGuard']
    resetAt=code.index(reset);clean=code.replace(reset,b'\x02'*len(reset))
    guard=b'\x60'+game.enc(cls)+b'\xd0\xd1\x46'+game.enc(q)+b'\x02'+game.jump(1,0x12)+b'\x47'
    replace_method(start,end,header,game.extend_at(clean,resetAt,resetAt+len(reset),guard,before=True),rest)""")
exec(compile(src, 'scripts/fix_admin.py', 'exec'),
     {'__name__': '__main__', 'once': once, 'apk_factory': apk_factory})
print('ADMIN, магазин и фабрика используют ItemCache; старый пул не выдаётся')

# Мастерская как в оригинале: возвращаем тела методов, изменённые patch_code.drop_fix
# и patch_trace.py. Их нельзя просто не запускать: local_campaign.py сверяет отпечаток.
# Патчи только дописывают пулы констант, поэтому оригинальные тела остаются верными.
import local_campaign as game  # путь tools добавил fix_admin.py

METHODS = ['onInventoryItemDown', 'dragItem', 'dropItemAtClosestEquipment', 'equipItem',
           'refreshAfterEquip', 'onInventoryItemUp', 'onSlotUp', 'onMechItemHitAreaUp',
           'onDragItemHitAreaUp', 'onDragMouseLeave', 'stopDraggingItem']


def game_abc(tags):
    for tag, _, data in tags:
        if tag == 82:
            at = data.index(b'\0', 4) + 1
            if 'BMScreenWorkshop' in game.parse(data[at:])[1]:
                return data, at
    raise ValueError('Не найден код мастерской')


path = Path(game.OUT_SWF)
data, at = game_abc(game.read_swf('raw_assets/bmmClientCC.swf')[2])
original = data[at:]
_, old_classes, old_bodies = game.parse(original)
version, head, tags = game.read_swf(str(path))
target, at = game_abc(tags)
abc = target[at:]
_, classes, bodies = game.parse(abc)
edits = []
for name in METHODS:
    old_start, old_end, _ = old_bodies[old_classes['BMScreenWorkshop'][name][1]]
    new_start, new_end, _ = bodies[classes['BMScreenWorkshop'][name][1]]
    if abc[new_start:new_end] != original[old_start:old_end]:
        edits.append((new_start, new_end, original[old_start:old_end]))
workshop_edits=len(edits)
# Campaign bosses: use captured profiles if available, otherwise leave the
# prior local fallback intact. Both hooks are APK-only.
names=game.parse(abc)[0]
admin,=[i for i,v in names.items() if v[2]=='MechAdmin']
assert [names[admin+i][2] for i in (4,5)]==['campaignBoss','bossColor']
def rewrite(owner,method,transform):
    start,end,header=bodies[classes[owner][method][1]]
    r=game.Reader(abc,start);r.many(4);size=r.u()
    code=abc[r.p:r.p+size];rest=abc[r.p+size:end]
    assert rest==b'\x00' and code.startswith(b'\xd0\x30')
    code=transform(code)
    header[0]=max(header[0],9 if owner=='BMScreenHangerTransformComplete' and method=='createItemImage' else 6)
    edits.append((start,end,b''.join(map(game.enc,header))+game.enc(len(code))+code+rest))
# The native Transform/Ascend result calls colorItemGrp only for explicit
# paint, so unpainted MAX items revert to level-1 artwork during the reveal.
# Match native inventory/Boost color selection: preserve manual paint,
# otherwise ask the native data manager for this exact old/new record's
# power-level color. Retain original rarity GlowFilter and animation.
def transform_level_color(code):
    for i,n in ((5509,'dataM'),(13676,'_colorID'),(454,'itemID'),
                (7339,'getItemIDPowerColorID'),(7373,'colorItemGrp')):
        assert names[i][2]==n
    dm=b'\x60'+game.enc(5509)
    paint=b'\xd0\x66'+game.enc(13676)
    apply=b'\x4f'+game.enc(7373)+b'\x02'
    old=paint+b'\x24\x00'+game.jump(len(dm+b'\x62\x04'+paint+apply),0x13)+dm+b'\x62\x04'+paint+apply
    fallback=b'\x29'+dm+b'\xd1\x66'+game.enc(454)+b'\x46'+game.enc(7339)+b'\x01'
    replacement=dm+b'\x62\x04'+paint+b'\x2a\x24\x00'+game.jump(len(fallback),0x14)+fallback+apply
    assert len(code)==124 and code.count(old)==1
    code=code.replace(old,replacement)
    # Native createItemShadowImage still builds the exact outline with its
    # original rarity color. Only a local mobile GPU renderer needs software
    # realization; helper otherwise returns the unmodified native wrapper.
    original_return=bytes.fromhex('60de0a6204d227240062052660852b66da3446b88b010748')
    assert code.endswith(original_return)
    outline,=[i for i,v in names.items() if v[2]=='localTransformOutline']
    movieclip,=[i for i,v in names.items() if v[0]==7 and v[2]=='MovieClip']
    call=b'\x60'+game.enc(admin)+original_return[:-1]+b'\x62\x05\x46'+game.enc(outline)+b'\x02\x80'+game.enc(movieclip)+b'\x48'
    return code[:-len(original_return)]+call
rewrite('BMScreenHangerTransformComplete','createItemImage',transform_level_color)
# Call returns null for an unavailable boss. Retain the old fallback then.
find=b'\x60'+game.enc(admin)+b'\xd1\xd2\xd3\x62\x04\x46'+game.enc(admin+4)+b'\x04'
find+=b'\x2a\x20'+game.jump(1,0x13)+b'\x48\x29'
rewrite('BMSinglePlayerManager','getMissionBossData',lambda code:code[:2]+find+code[2:])
old_color=game.Reader(original,old_bodies[old_classes['BMWorldMapBossData']['getColor'][1]][0])
color_size=old_color.many(5)[-1]
color_code=original[old_color.p:old_color.p+color_size]
name,=[i for i,v in names.items() if v[0]==7 and v[2]=='name' and b'\x66'+game.enc(i) in color_code]
rewrite('BMWorldMapBossData','getColor',lambda code:code[:2]+b'\x60'+game.enc(admin)+b'\xd0\x66'+game.enc(name)+b'\x46'+game.enc(admin+5)+b'\x01\x48')
assert names[admin+7][2]=='tryCampaignOpponent'
# Try the native, validated local procedural generator before the legacy
# campaign fallback resets/creates the opponent inventory.
find_opponent=b'\x60'+game.enc(admin)+b'\xd0\xd1\xd2\x46'+game.enc(admin+7)+b'\x03\x12\x01\x00\x00\x47'
rewrite('BMDataManager','createComputerOpponentInventoryLocally',lambda code:code[:2]+find_opponent+code[2:])
# Captured Raid maps use native team count, local guest combat and exact
# inventory path even for a boss. Nonowned sessions retain native branches.
def raid_q(name):
    q,=[i for i,v in names.items() if v[2]==name];return q
def raid_helper(name,arguments=b'',argc=0):
    return b'\x60'+game.enc(admin)+arguments+b'\x46'+game.enc(raid_q(name))+game.enc(argc)
team=raid_helper('localRaidMapTeam',b'\xd0',1)+b'\x2a'+game.jump(1,0x12)+b'\x48\x29'
rewrite('BMDataManager','getCurrentMissionMechsPerPlayer',lambda code:code[:2]+team+code[2:])
def raid_boss(code):
    assert names[7018][2]=='computerMechStructures'
    old=bytes.fromhex('d066ea3620ab')
    assert code.count(old)==1 and code[code.index(old)+len(old)]==0x12
    at=code.index(old)
    # Redirect the null test, not the native control flow or existing phase2
    # companion insertion. Preserve same branch destination, replace test.
    tail=raid_helper('localRaidMapBossLegacy',b'\xd0',1)
    # extend_at normally replays displaced original bytes. Here only the new
    # expression must remain on stack, therefore displace equal-length NOPs.
    return game.extend_at(code[:at]+b'\x02'*len(old)+code[at+len(old):],at,at+len(old),tail,before=True)
rewrite('BMDataManager','startBattleVsComputer_phase2',raid_boss)
local_flag=raid_helper('localRaidMapActive')+game.jump(3,0x12)+b'\x27\x63\x05'
rewrite('BMSinglePlayerManager','startBattle_phase1',lambda code:code[:2]+local_flag+code[2:])
recommend=raid_helper('localRaidMapActive')+game.jump(3,0x12)+b'\x24\xff\x48'
rewrite('BMScreenMissionBaseMap','getNextMissionRecommendationSlot',lambda code:code[:2]+recommend+code[2:])
# Captured Raid deliberately uses the native local PVE engine, not the
# campaign tutorial. Its frozen profile may have winsVSComputer==1, so the
# normal initStompUnlocked incorrectly opens the tutorial on every Raid run.
# Clear only this battle-local display flag for our exact owned Raid map.
def raid_no_stomp_tutorial(code):
    flag=raid_q('_stompUnlocked_displayNow')
    reset=b'\xd0\x27\x68'+game.enc(flag)
    assert len(code)==103 and code.count(reset)==2
    scoped=raid_helper('localRaidMapActive')+game.jump(len(reset)+1,0x12)+reset+b'\x47'
    return code[:2]+scoped+code[2:]
rewrite('BMScreenBattle','initStompUnlocked',raid_no_stomp_tutorial)


assert names[admin+8][2]=='wrapLocalVS'
def wrap_vs(code):
    # Original assignment: this._startPVEBattleFunction=param1.
    field,=[i for i,v in names.items() if v[2]=='_startPVEBattleFunction' and b'\x68'+game.enc(i) in code]
    assert code == b'\xd0\x30\xd0\xd1\x68'+game.enc(field)+b'\x47'
    return code[:3]+b'\x60'+game.enc(admin)+b'\xd0\xd1\x46'+game.enc(admin+8)+b'\x02\x80'+game.enc(function_type)+code[4:]
function_type,=[i for i,v in names.items() if v[0]==7 and v[2]=='Function']
rewrite('BMScreenVS','addStartPVEBattleFunction',wrap_vs)
# A skipped/completed tutorial must not grant the two original legacy reward
# items after unrelated first/second regular campaign battles. Real tutorial
# grants remain untouched. Clear only these native pending flags on cleanup.
def no_late_tutorial_grants(code):
    assert names[5518][2]=='tutorialM' and names[8629][2]=='isTutorialActive'
    assert names[10589][2]=='_giveTutorialItemAfterBattle1' and names[10590][2]=='_giveTutorialItemAfterBattle2'
    assert bytes.fromhex('d02768dd52d02768de52') in code
    clear=bytes.fromhex('d02768dd52d02768de52')
    guard=bytes.fromhex('608e2b46b54300')+game.jump(len(clear),0x11)+clear
    return code[:2]+guard+code[2:]
rewrite('BMScreenBattle','cleanBattle',no_late_tutorial_grants)
# The native flying-drone color branch ignores displayLevel==1. Divine is
# stored at level 1 too, but the native power-color resolver returns black
# (21) based on rarity. Remove only the redundant level guard in the
# automatic paint branch; explicit paint and native ID/preview path remain.
def drone_power_color(code):
    assert names[7332][2]=='getItemPowerLevel' and names[7338][2]=='getItemPowerColorID'
    old=bytes.fromhex('60852bd246a43901742a630624010e140000')
    follow=bytes.fromhex('60852bd066da04d066d60366c40546aa390274d7')
    assert len(code)==283 and code.count(old+follow)==1
    # Equal-sized nops preserve the native switch and branch targets.
    return code.replace(old+follow,b'\x02'*len(old)+follow)
rewrite('BMMechBattleData','createDrone',drone_power_color)



assert [names[admin+i][2] for i in [9,10]]==['finishArenaLocal','returnArenaLobby']
assert names[10503][2]=='_battleResult' and names[10553][2]=='_battleReport'
finish=b'\x60'+game.enc(admin)+b'\xd0\xd0\x66'+game.enc(10503)+b'\xd0\x66'+game.enc(10553)+b'\x46'+game.enc(admin+9)+b'\x03\x12\x01\x00\x00\x47'
rewrite('BMScreenBattle','finishBattleVSComputerLocally',lambda code:code[:2]+finish+code[2:])
ret=b'\x60'+game.enc(admin)+b'\xd0\x46'+game.enc(admin+10)+b'\x01\x12\x01\x00\x00\x47'
rewrite('BMDataManager','battle_afterBattleFunctions',lambda code:code[:2]+ret+code[2:])
assert names[admin+11][2]=='continueArenaResult'
continue_local=b'\x60'+game.enc(admin)+b'\xd0\x46'+game.enc(admin+11)+b'\x01\x12\x01\x00\x00\x47'
rewrite('BMScreenBattleResult','doContinue',lambda code:code[:2]+continue_local+code[2:])
rewrite('BMScreenBattleResultPremium','doContinue',lambda code:code[:2]+continue_local+code[2:])
assert names[admin+12][2]=='upgradeLocalArenaSkill'
rewrite('BMPlayerSkillsManager','upgradeSkill',lambda code:b'\xd0\x30\x60'+game.enc(admin)+b'\xd1\xd2\x4f'+game.enc(admin+12)+b'\x02\x47')
assert [names[admin+i][2] for i in [13,14]]==['resumeLocalCampaign','recordLocalCampaign']
# The native createMapObject passes generic team symbol names to getAsset.
# Only this lookup argument changes; keep the map parser, tokens and physics native.
map_asset,=[i for i,v in names.items() if v[2]=='localCampaignMapAssetName']
map_name=b'\x60'+game.enc(admin)+b'\xd1\xd2\x46'+game.enc(map_asset)+b'\x02\xd6'
rewrite('BMExternalAssetsManager','getAsset',lambda code:code[:2]+map_name+code[2:])
# Native BMMechStatsResolver.getValueSub is static (method id 772 in
# the fingerprinted ABC). Extend its existing allowed-player array and leave
# the captured native reduction/additive/percentage/ceil formulas untouched.
assert names[17553][2]=='getValueSub' and [names[k][2] for k in range(7189,7193)]==['ONLINE_PLAYER_ID','ONLINE_OPPONENT_ID','REPLAY_PLAYER1_ID','REPLAY_PLAYER2_ID']
skill_allow,=[i for i,v in names.items() if v[2]=='localArenaSkillAllowedID']
start,end,header=bodies[772]
r=game.Reader(abc,start);r.many(4);size=r.u();code=abc[r.p:r.p+size];rest=abc[r.p+size:end]
assert header==[4,11,3,4] and rest==b'\x00'
assert code.hex()=='d030600a469f860100800a2a630566873666c80d2714020000d24862056695386205669638620566973862056698385604800e2a6306d3468a96010124ff14020000d2486205668736d146c50d017463075d928901d3469289010166a806620766d298017463086205668736d3620746cc0d0275630960da08d146ba87010112080000620924ffa2756309d273630a62041214000060d99601d26209a046ea96010173630a1016000060d99601d224646209a0a22464a346ea96010173630a620a48'
array=bytes.fromhex('62056695386205669638620566973862056698385604')
extra=b'\x60'+game.enc(admin)+b'\xd3\x46'+game.enc(skill_allow)+b'\x01'
assert code.count(array)==1
code=code.replace(array,array[:-2]+extra+b'\x56\x05')
header[0]=6
edits.append((start,end,b''.join(map(game.enc,header))+game.enc(len(code))+code+rest))
# Native Workshop initializes its summary before the opened-screen flag.
# Wrap only this exact synchronous showMech call in a bounded preview scope.
workshop_summary,=[i for i,v in names.items() if v[2]=='localArenaWorkshopSummary']
assert names[13705][2]=='itemInfo' and names[15463][2]=='currentMechStructure' and names[4362][2]=='showMech'
def scoped_workshop_summary(code):
    assert code.hex()=='d030d066de772761cb8401d066896bd066e7784f8a220160ee0146ae88010024ff61f945d04fa6780047'
    call=bytes.fromhex('d066896bd066e7784f8a2201')
    scoped=b'\x60'+game.enc(admin)+bytes.fromhex('d066896bd066e778')+b'\x4f'+game.enc(workshop_summary)+b'\x02'
    assert code.count(call)==1
    return code.replace(call,scoped)
rewrite('BMScreenWorkshop','showCurrentMechData',scoped_workshop_summary)
resume=b'\x60'+game.enc(admin)+b'\xd0\x46'+game.enc(admin+13)+b'\x01\x12\x01\x00\x00\x47'
rewrite('BMScreenMainMenu','onCampaignButtonHitSub',lambda code:code[:2]+resume+code[2:])

# Do not skip lethal or the finish action. Arm only at the original final
# opponent's finish announcement boundary; cancel on original action choice.
def campaign_finish_watchdog(op):
    pre=b'\x60'+game.enc(admin)+b'\x25'+game.enc(op)+b'\xd0\x4f'+game.enc(admin+2)+b'\x02'
    return lambda code:code[:2]+pre+code[2:]
rewrite('BMScreenBattle','activateFinishBackgroundDarkness',campaign_finish_watchdog(115))
rewrite('BMScreenBattle','activateFinishMove',campaign_finish_watchdog(116))
rewrite('BMMechView','activateDefeated',campaign_finish_watchdog(117))

for first, last, body in sorted(edits, reverse=True):
    abc = abc[:first] + body + abc[last:]
game.parse(abc)
parts = [head]
for tag, whole, data in tags:
    if data is target:
        data = data[:at] + abc
        whole = struct.pack('<HI', (82 << 6) | 63, len(data)) + data
    parts.append(whole)
body = b''.join(parts)
path.write_bytes(b'CWS' + bytes([version]) + struct.pack('<I', len(body) + 8) + zlib.compress(body, 9))
print('мастерская: возвращено оригинальных методов', workshop_edits)
print('боссы: оригинальные записи с безопасным локальным fallback',2)
print('кампания: нативный процедурный генератор с сохранением fallback',len(edits)-workshop_edits-2)
