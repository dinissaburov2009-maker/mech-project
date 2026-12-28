"""Offline 1v1 campaign for the bundled ABC, after patch_trace.py. Run from repo root."""
import hashlib, json, zipfile
from pathlib import Path

# Reuse the project's ABC reader without executing earlier transformations.
exec(Path("scripts/patch_unlock.py").read_text().split(
    "version, head, tags = read_swf(OUT_SWF)\nparts")[0])

BASE = "674ac77a8c38f7b886ee0c9754617e2f506c777c2d3c726ae8ea79483819b142"
with zipfile.ZipFile("reports/capture.zip") as capture:
    economy = json.loads(capture.read("original_capture_clean.json").decode("utf-8-sig"))["initial"]["general"]
CAPACITY = economy["battleCreditsMax"]
REGEN_SECONDS = economy["secondsForNewBattleCredit"]
REFILL_PRICE = economy["battleCreditsFillTokensCost"]
if (CAPACITY, REGEN_SECONDS, REFILL_PRICE) != (55, 300, 30):
    raise ValueError("Review updated fuel settings")
D, M = "BMDataManager", "BMScreenMissionBaseMap"
R = "BMMissionDefinitionRepository"
hexbytes = bytes.fromhex


def jump(distance, opcode=0x10):
    return bytes([opcode]) + distance.to_bytes(3, 'little', signed=True)


def pad(code, size):
    if len(code) > size:
        raise ValueError("AVM2 block too large")
    return code.ljust(size, b'\x02')  # nop


def extend_at(code, start, end, extra, before=False):
    # Move one straight-line assignment to the tail. Existing branch offsets
    # and exception ranges stay valid. A backward AVM2 jump requires a label.
    tail = extra + code[start:end] if before else code[start:end] + extra
    resume = start + 4
    return (code[:start] + pad(jump(len(code)-resume) + b'\x09', end-start)
            + code[end:] + tail + jump(resume-len(code)-len(tail)-4))


def add_names(abc):
    """Дописывает в пулы имена MechAdmin и start (публичные). Возвращает их номера."""
    r = Reader(abc, 4)
    for _ in range(2):
        r.many(max(r.u() - 1, 0))
    doubles = max(r.u() - 1, 0)
    r.p += 8 * doubles

    str_at = r.p
    strings = max(r.u(), 1)
    str_data = r.p
    for _ in range(strings - 1):
        size = r.u()
        r.p += size
    str_end = r.p
    for _ in range(max(r.u() - 1, 0)):  # namespaces
        r.byte()
        r.u()
    for _ in range(max(r.u() - 1, 0)):  # ns sets
        r.many(r.u())
    mn_at = r.p
    count = max(r.u(), 1)
    mn_data = r.p
    for _ in range(count - 1):
        kind = r.byte()
        if kind in (0x07, 0x0D, 0x09, 0x0E):
            r.many(2)
        elif kind in (0x0F, 0x10, 0x1B, 0x1C):
            r.u()
        elif kind == 0x1D:
            r.u()
            r.many(r.u())
    mn_end = r.p

    names = parse(abc)[0]
    public = next(v[1] for v in names.values() if v[0] == 7 and v[2] == 'JSON')
    new_strings = [b'MechAdmin', b'start', b'localBase', b'campaignValue', b'campaignBoss', b'bossColor', b'consumeQuestReward', b'tryCampaignOpponent', b'wrapLocalVS', b'finishArenaLocal', b'returnArenaLobby', b'continueArenaResult', b'upgradeLocalArenaSkill', b'resumeLocalCampaign', b'recordLocalCampaign', b'tripleNoop', b'tripleFilteredBonus', b'localUpgradeTarget', b'localUpgradeClick', b'localEarlyPveInterface', b'localColoredBitmap', b'localColorQuality', b'localArenaVSPreview', b'localArenaVSCancel', b'localArenaVSTip', b'localArenaResultIsRanked', b'localArenaFullCombat', b'localArenaSkipOpponentOverride', b'localArenaSkipDefenderFloor', b'localArenaSkipDamageFloor', b'localArenaSkipForcedMove', b'localArenaTeamCount', b'localArenaPickSlots', b'localArenaConfirmPick', b'localArenaSetPickLimit', b'localArenaOrder', b'localArenaTooltipMech', b'localArenaEarnedPrizes', b'localArenaVisualReward', b'localCampaignMapAssetName', b'localArenaHudType', b'localArenaHudListRank', b'localArenaRewardClass', b'localArenaPremiumActive', b'localArenaBlockBonus', b'localArenaHidePveControls', b'localArenaCloseSettled', b'localArenaSurrenderConfirmed', b'localArenaSkillAllowedID', b'localArenaWorkshopSummary', b'localArenaTurnClockStart', b'localArenaTurnClockExpired', b'localArenaTurnClockBoundary', b'localReplayCaptureStart', b'localReplayCaptureAction', b'localReplayIsPlaying', b'localReplayPlay', b'localReplayEnd', b'localReplayList', b'localArenaRankedDumbRatio', b'localArenaRankedWeapon', b'localCampaignLootBefore', b'localCampaignLootStage', b'localCampaignLootVisual', b'localCampaignLootClaimable', b'localCampaignWorldBox', b'localCampaignChapterClaimed', b'localBattleCameraRefresh', b'localArenaPickerTrace', b'localTransformOutline', b'localCampaignFuelValue', b'localNativeMouseDownEffect', b'localNativeMouseUpEffect', b'localNativeTopBarXPTooltip', b'localArenaEndAnalyticsPvpBot', b'localGhostAvatarPve', b'localGhostNameBitmap', b'localLevelRewardClaim', b'localRaidPracticeSkipAnalytics', b'localRaidMapSaveGuard', b'localRaidMapActive', b'localRaidMapTeam', b'localRaidMapBossLegacy', b'localRaidMapWin', b'localDailyFusion', b'bindQuestReward', b'localRankedInitialPveAP', b'localNewsPrepare', b'localNewsGuest', b'localNewsProfileID', b'localArenaRankedSwitch', b'localRaidEarnedPrizes', b'localRaidResultScore']
    added_s = b''.join(enc(len(s)) + s for s in new_strings)
    added_m = b''.join(b'\x07' + enc(public) + enc(strings + i)
                       for i in range(len(new_strings)))
    abc = (abc[:str_at] + enc(strings + len(new_strings)) + abc[str_data:str_end] + added_s
           + abc[str_end:mn_at] + enc(count + len(new_strings)) + abc[mn_data:mn_end] + added_m
           + abc[mn_end:])
    return abc, count


def patch(abc):
    if hashlib.sha256(abc).hexdigest() != BASE:
        raise ValueError("Unexpected client ABC. Check the build order and offsets.")
    abc, admin = add_names(abc)
    names, classes, bodies = parse(abc)
    strings = string_ids(abc)
    changes = []

    def edit(cls, method, transform, stack=0):
        start, end, header = bodies[classes[cls][method][1]]
        reader = Reader(abc, start)
        reader.many(4)
        length = reader.u()
        code = abc[reader.p:reader.p+length]
        result = transform(code)
        if not result or result == code:
            raise ValueError(method)
        header[0] = max(stack, header[0])
        body = b''.join(map(enc, header)) + enc(len(result)) + result + abc[reader.p+length:end]
        changes.append((start, end, body))

    def string(key):
        return b'\x2c' + enc(strings[key])

    def number(value):
        if not 0 <= value <= 32767:
            raise ValueError(value)
        return b'\x25' + enc(value)

    # Public multinames in the fingerprinted ABC. Use the same values for
    # previews, mission creation, refill and the original guest profile.
    def get(i):
        return b'\x66'+enc(i)

    def put(i):
        return b'\x61'+enc(i)

    def call(i, argc=0, void=False):
        return (b'\x4f' if void else b'\x46')+enc(i)+enc(argc)

    this = b'\xd0'
    dm = b'\x60'+enc(5509)
    profile = dm+get(7282)
    manager = dm+get(6937)
    credits = profile+get(507)
    tokens = profile+get(506)
    assert names[529][2]=='battleCreditsMax' and names[7047][2]=='secondsForNewBattleCredit'
    capacity = manager+get(529)
    interval = manager+get(7047)
    fuel_value=next(i for i,v in names.items() if v[2]=='localCampaignFuelValue')
    last = dm+get(7028)
    # Whole Unix seconds, independent of server time and frame rate.
    now = hexbytes('5d 50 4a 50 00')+call(20205)+number(1000)+b'\xa3\x74'
    save_profile = dm+string('createMissionLocally')+call(7509,1,True)

    # Preview callers pass story, location and difficulty. In-game actions
    # resolve the active location through singlePlayerM.currentMissionDB.
    def value_for(field, preview=False):
        args = number(field) + (b'\xd1\xd2\xd3' if preview else b'')
        return b'\x60'+enc(admin)+args+call(admin+3,4 if preview else 1)

    def timer(_):
        # local2 = now, local3 = elapsed, local4 = whole points.
        # Save the timestamp alongside the balance on every profile write.
        # A reload recalculates from that pair without duplicating points.
        stamp = dm+b'\xd2'+put(7028)
        reset = stamp+this+interval+put(9893)+b'\x47'
        body = b'\xd0\x30'+profile+jump(1,0x11)+b'\x47'+now+b'\xd6'
        for condition, skip in [(credits+capacity,0x15), (last+number(0),0x17),
                                (last+b'\xd2',0x16)]:
            body += condition+jump(len(reset),skip)+reset
        body += b'\xd2'+last+b'\xa1\xd7'
        body += this+interval+b'\xd3'+interval+b'\xa4\xa1'+put(9893)
        body += b'\xd3'+interval+jump(1,0x18)+b'\x47'
        body += b'\xd3'+interval+b'\xa3\x74\x63\x04'
        increment = (dm+last+b'\x62\x04'+interval+b'\xa2\xa0'+put(7028)
                     +this+credits+b'\x62\x04\xa0'+call(9259,1,True)+b'\x47')
        full = stamp+this+capacity+call(9259,1,True)+b'\x47'
        return body+credits+b'\x62\x04\xa0'+capacity+jump(len(full),0x15)+full+increment

    energy_class = 'BMBattleCreditsManager'
    edit(energy_class,'battleCreditsTimerHandler',timer,6)
    for key, field in [('battleCreditsMax',0),('secondsForNewBattleCredit',1)]:
        edit(energy_class,key,lambda z: b'\xd0\x30\x60'+enc(admin)+number(field)+call(fuel_value,1)+b'\x74\x48',2)

    def refill(z):
        # A full tank or insufficient funds must never spend tokens or
        # navigate to the online store. setBattleCredits notifies the UI.
        cost = dm+get(7046)
        close = z[70:75]
        if close != this+call(13324,0,True):
            raise ValueError('Unexpected refill screen')
        guard = close+b'\x47'
        return (b'\xd0\x30'+credits+capacity+jump(len(guard),0x15)+guard
                +tokens+cost+jump(len(guard),0x18)+guard
                +profile+tokens+cost+b'\xa1'+put(506)
                +profile+tokens+put(9075)+dm+now+put(7028)
                +manager+capacity+call(9259,1,True)+save_profile+b'\x47')
    edit('BMScreenFillBattleCredits','onRefillButtonHit',refill,6)

    # Local native multi-story creation has a separate validated transaction.
    # No new QName; existing MechAdmin.localBase carries operations 73–75.
    def team_dispatch(op):
        return b'\x60'+enc(admin)+number(op)+this+call(admin+2,2,True)

    def enter(z):
        # The first three slots are free until the mode picker is unlocked.
        # Both normal selection and auto-start go through this guard.
        cost = value_for(0)
        deny = this+call(15560,0,True)+b'\x47'
        charge = credits+cost+jump(len(deny),0x18)+deny
        stamp = dm+now+put(7028)
        charge += credits+capacity+jump(len(stamp),0x15)+stamp
        charge += manager+credits+cost+b'\xa1'+call(9259,1,True)
        guard = dm+get(6907)+call(1199)+jump(len(charge),0x12)+charge
        # Preserve hasClanBossReward, local creation and the replay flag.
        # No branch in this method spans either insertion point.
        record = b'\x60'+enc(admin)+dm+call(admin+14,1,True)
        ordinary=z[:89]+guard+z[89:211]+record+save_profile+z[211:]
        # Native storyID QName is the one already used by enterMission.
        assert names[410][2]=='storyID' and names[6946][2]=='player1PlayerID' and names[7187][2]=='LOCAL_PLAYER_ID' and z.count(this+get(410))==5
        handled=team_dispatch(73)+b'\x47'
        second=this+get(410)+number(3)+jump(len(handled),0x14)
        stories=this+get(410)+number(1)+jump(len(second),0x13)+second+handled
        local=dm+get(6946)+dm+get(7187)+jump(len(stories),0x14)
        return ordinary[:2]+local+stories+ordinary[2:]
    edit('BMScreenMissionWorldMap','enterMission',enter,7)
    # Save once, after the new map and its progress flag have both been set.
    def create(z):
        # updateMissionData copies mode and theme from the stats object.
        # Without these assignments a paid Hard/Insane run becomes Normal.
        stats, owner = hexbytes('62 0f'), hexbytes('62 04')
        setup = stats+owner+get(9271)+put(1876)+stats+b'\xd3'+put(488)
        return z[:-17]+setup+z[-17:-9]+b'\x47'
    edit(D,'createMissionLocally',create)

    # The original local mission caller passes the entire inventory to this
    # legacy helper, whose loop sums even unequipped items. Once the captured
    # overload penalty is restored that would subtract HP for other mech slots
    # and spare items. Only this one native caller uses the helper.
    def selected_overload(z):
        assert len(z)==69 and z.startswith(b'\xd0\x30') and z.endswith(b'\x48')
        assert [names[i][2] for i in (7284,807,5022,7607,7312)]==[
            'myPlayerData','mechStructures','selectedMechID','mechWeight','getOverloadHPPenaltyForWeight']
        # The array's public runtime multiname is the original one used in
        # doesMechHaveInvalidHPDueToOverload. Select the active native structure.
        index=bytes.fromhex('6693a901')
        body=(this+this+get(7284)+get(807)+this+get(7284)+get(5022)+
              index+get(7607)+call(7312,1)+b'\x48')
        return b'\xd0\x30\xd2'+jump(len(body),0x12)+body+b'\x24\x00\x48'
    edit(D,'getOverloadHPPenalty',selected_overload,4)

    # Persist clearMissionData even on abort, before the map transition.
    edit(M,'exitScreenSub',lambda z: z[:12]+save_profile+z[12:])

    # Construct an empty repository. Local getters use the same amounts as settlement.
    init = b'\xd0\x5d' + enc(1714) + b'\x4a' + enc(1714) + b'\x00\x61' + enc(7127)
    # Preserve the four guest thresholds. Add provisional levels through 50.
    levels = [0,100,200,500] + [500+500*i for i in range(1,47)]
    init += b'\xd0'+b''.join(map(number,levels))+b'\x56'+enc(len(levels))+b'\x4f'+enc(7410)+b'\x01'
    init += this+number(CAPACITY)+put(529)+this+number(REGEN_SECONDS)+put(7047)+this+number(REFILL_PRICE)+put(7046)
    edit(D, 'initializeLocalMode', lambda z: z[:2]+init+z[2:], len(levels)+1)
    for manager, method in [('BMSocketManager','doSocketConnection'),
                            ('BMSocketManager','reconnect'), ('BMMSocketManager','connect')]:
        edit(manager, method, lambda z: b'\xd0\x30\x47')
    def reward(field):
        # Original native preview displays the *number* of possible boxes.
        # The captured regular eligibility is exact; odds remain local.
        none=b'\x56\x00'
        one=number(25)+b'\x56\x01'
        boxes=none if field==1 else value_for(8,True)+jump(len(one)+4,0x12)+one+jump(len(none))+none
        return string('gold')+value_for(field,True)+string('xp')+value_for(3,True)+string('boxes')+boxes+b'\x55\x03'
    limits = string('min')+reward(1)+string('max')+reward(2)+b'\x55\x02'
    for key, value in {
        'Rewards': b'\x5d'+enc(76)+limits+b'\x4a'+enc(76)+b'\x01',
        'BattleCreditsCost': value_for(0,True), 'EnemyPowerRating': value_for(6,True),
        'FirstClearRewardTokens': value_for(4,True), 'DifficultyMultiplier': value_for(7,True),
        'ClanBossTickets': value_for(9,True), 'BoxFragmentsData': b'\x20',
    }.items():
        edit(R, 'getMission'+key, lambda z: b'\xd0\x30'+value+b'\x48', 16 if key=='Rewards' else 12)

    # The offline ticket preview already returns zero for no eligible local
    # clan/day/level. The original server-only profile phase gate would hide
    # that computed value. Change ONLY this display helper; never pretend the
    # native online clan profile is active. Original positive and row-limit
    # checks still apply.
    def titan_preview(z):
        anchor=bytes.fromhex('60852b66f23866f847')
        assert len(z)==114 and z.count(anchor)==1
        assert [names[i][2] for i in (5509,7282,9208)]==[
            'dataM','myProfile','isClanBossCollectingTicketsPhase']
        return z.replace(anchor,pad(b'\x26',len(anchor)))
    edit('BMScreenMissionDifficulty','shouldAddReward',titan_preview)

    # Crates also need createAvailableUpgrades after the tutorial.
    # Select the guest path only at these call sites. Do not restart the tutorial.
    test = hexbytes('46 b5 43 00')  # callproperty isTutorialActive, 0
    local = hexbytes('29 26 02 02')  # pop receiver, push true
    for cls, methods in [
        (D, ['setGameTypeAndPlayersToDefault']),
        (M, ['createAvailableUpgrades','activateSaving','addProgress','upgradesClickedSub','reviveClicked',
             'handleBattleEndedPlayerLostOrQuit','getNextMissionRecommendationSlot'])
    ]:
        for method in methods:
            edit(cls, method, lambda z: z.replace(test, local))
    # Damage spread uses local RNG only. Leave the tutorial HP floor disabled.
    edit('BMScreenBattle', 'fireLocallyCalculations', lambda z: z.replace(test, local, 1))
    edit(M, 'destroyMapObject', lambda z: z.replace(test, local, 1))
    # Resolve abort locally with zero loot. Chain tiles already pass through destroyMapObject.
    edit(M, 'abortingMission', lambda z: z[:-12]+hexbytes('d0 24 00 24 00 20 4f')+enc(14502)+b'\x03\x47', 4)
    edit(M, 'explosionChainHandler', lambda z: z[:242]+pad(b'',18)+z[260:])

    def opponent(z):
        # Reuse the second built-in mech for normal encounters. Tanks and jeeps
        # use the existing item-based generators. Boss data is chosen upstream.
        # The random level-1 pool includes laser16, whose mask is absent.
        # Supply known compatible side and top weapons to both generators.
        guns = number(15245)+number(29655)+hexbytes('56 02 63 0f')
        guns += number(19295)+hexbytes('56 01 63 10')
        return (z[:582]+pad(z[484:504],21)+z[603:611]+local+z[615:658]
                +pad(guns,55)+z[713:])
    edit(D, 'createComputerOpponentInventoryLocally', opponent)
    def complete_opponent(z):
        anchor=bytes.fromhex('d0d12c813b4ff83802')
        assert z.count(anchor)==1 and names[7288][2]=='createPlayerData'
        at=z.index(anchor)
        # Native boss branch creates only equipped=1. Complete missing local
        # campaign companion slots immediately before native playerData build.
        return extend_at(z,at,at+len(anchor),team_dispatch(76),before=True)
    edit(D,'startBattleVsComputer_phase2',complete_opponent)


    def boss(z):
        # Keep the null-name fallback, construct BMWorldMapBossData and use
        # a local loadout for the map dialogue and the actual encounter.
        body = z[:26]+hexbytes('5d 2d 4a 2d 00 2a d3 4f')+enc(979)+b'\x01'
        for prop, item in [(330,25607),(331,9355),(334,15245),(335,29655),
                           (338,19295),(708,11555)]:
            body += b'\x2a'+number(item)+b'\x61'+enc(prop)
        return body+b'\x48'
    edit('BMSinglePlayerManager','getMissionBossData',boss,3)

    def settle(z):
        # Keep tutorial intact. Completed slots ('v') must be re-entered as
        # replay ('r') before another payout. A duplicate just ends the animation.
        progress = profile+this+get(14579)+call(9265,1)+hexbytes('60 2c')
        check = progress+get(17408)
        def item(key, amount):
            return string('type')+string(key)+string('amount')+amount+b'\x55\x02'
        # Only a first clear earns tokens. The existing reward converter
        # applies all three amounts before missionCompletedSuccess saves.
        xp = value_for(3)
        first = value_for(4)
        token_amount = (progress+get(17410)+jump(len(first)+4,0x14)
                        +first+jump(len(number(0)))+number(0))
        loot = (item('gold',value_for(5))+item('xp',xp)
                +item('tokens',token_amount)+hexbytes('56 03 d6')+xp+hexbytes('74 63 04'))
        # Original ++missionsCompleted and missionCompletedSuccess(loot, calcLevelUp(xp)).
        payout = loot+z[687:728]
        block = check+jump(len(payout)+4,0x13)+payout+jump(5)+code_flag
        # Skip campaign payout if this exact owned captured Raid map handled
        # terminal locally. Native animation continuation remains unchanged.
        win,=[i for i,v in names.items() if v[2]=='localRaidMapWin']
        raid=b'\x60'+enc(admin)+this+b'\x46'+enc(win)+b'\x01'
        block=raid+jump(1015-732-len(raid)-4,0x11)+block
        return z[:732]+pad(block,1015-732)+z[1015:]
    code_flag = hexbytes('d0 26 68 84 70')
    edit(M, 'missionCompletedHandler', settle, 12)

    # SharedObject.profile is dynamic, guestProfile is a typed BMPlayerProfile.
    # Completed count, pending XP, story, mode and the two extra 1v1 maps.
    fields = [9101, 9143, 9125, 9271, 9115, 9116, 9117, 9118, 9119, 9120, 9121, 9122]
    def save(z):
        extra = b''.join(z[1464:1479]+b'\x66'+enc(i)+b'\x61'+enc(i) for i in fields)
        return extend_at(z,1464,1486,extra+team_dispatch(74))
    edit(D, 'saveGuestData', save)

    def sync_level(profile):
        # profile.level = getLevelForXp(profile.XP), then update the top bar baseline.
        return (profile+b'\xd0'+profile+b'\x66'+enc(1944)+b'\x46'+enc(7565)+b'\x01\x61'+enc(319)
                +profile+profile+b'\x66'+enc(319)+b'\x61'+enc(9079))

    def victory_stats():
        p = this+get(7282)
        return (sync_level(p)+p+p+get(9090)+p+get(9171)+b'\xa0'+put(9090)
                +p+p+get(9091)+p+get(9173)+b'\xa0'+put(9091))

    # Update the level before writing the post-tutorial victory save.
    edit(D, 'missionCompletedSuccess', lambda z: extend_at(
        z, 496, 505, victory_stats(), before=True))

    def load(z):
        extra = b''
        for i in fields:
            assignment = b'\xd2\xd3\x66'+enc(i)+b'\x61'+enc(i)
            if i == 9271:
                assignment = (b'\xd2\xd3'+get(i)+call(9272,1,True)
                              +b'\xd2\xd3'+get(i)+put(9148))
            extra += b'\xd3\x66'+enc(i)+b'\x20'+jump(len(assignment),0x13)+assignment
        # Read mission_playerPosition instead of mission_startingPosition.
        z = z[:706]+enc(21691)+z[709:]
        # If interrupted on the reward screen, resume on the world map.
        clear = b'\xd2\x4f'+enc(9247)+b'\x00'
        completed = (b'\xd2\xd2\x66'+enc(9125)+b'\x46'+enc(9265)+b'\x01\x60\x2c\x66'
                     +enc(17408)+jump(len(clear),0x14)+clear)
        extra += b'\xd2\x66'+enc(1870)+jump(len(completed),0x12)+completed
        extra += b'\xd2\xd2'+get(506)+put(9075)
        return extend_at(z,1017,1027,extra+sync_level(b'\xd2')+team_dispatch(75))
    edit(D, 'loadSharedObjectGuestData', load)
    for start, end, body in sorted(changes, reverse=True):
        abc = abc[:start]+body+abc[end:]
    parse(abc)
    print("Local campaign methods:", len(changes))
    return abc


def build(path):
    version, head, tags = read_swf(str(path))
    parts = [head]
    count = 0
    for tag, whole, data in tags:
        if tag == 82:
            start = data.index(b'\0',4)+1
            if D in parse(data[start:])[1]:
                data = data[:start]+patch(data[start:])
                whole = struct.pack('<HI', (82<<6)|63,len(data))+data
                count += 1
        parts.append(whole)
    if count != 1:
        raise ValueError("Expected one game ABC")
    body = b''.join(parts)
    output = b'CWS'+bytes([version])+struct.pack('<I',len(body)+8)+zlib.compress(body,9)
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(output)
    tmp.replace(path)


if __name__ == '__main__':
    build(Path(OUT_SWF))
