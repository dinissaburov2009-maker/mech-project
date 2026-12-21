"""Offline 1v1 campaign for the bundled ABC, after patch_trace.py. Run from repo root."""
import hashlib
from pathlib import Path

# Reuse the project's ABC reader without executing earlier transformations.
exec(Path("scripts/patch_unlock.py").read_text().split(
    "version, head, tags = read_swf(OUT_SWF)\nparts")[0])

BASE = "674ac77a8c38f7b886ee0c9754617e2f506c777c2d3c726ae8ea79483819b142"
GOLD, XP = 1800, 75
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


def patch(abc):
    if hashlib.sha256(abc).hexdigest() != BASE:
        raise ValueError("Unexpected client ABC. Check the build order and offsets.")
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

    # Construct an empty repository. Local getters use the same amounts as settlement.
    init = b'\xd0\x5d' + enc(1714) + b'\x4a' + enc(1714) + b'\x00\x61' + enc(7127)
    # Preserve the four guest thresholds. Add provisional levels through 50.
    levels = [0,100,200,500] + [500+500*i for i in range(1,47)]
    init += b'\xd0'+b''.join(map(number,levels))+b'\x56'+enc(len(levels))+b'\x4f'+enc(7410)+b'\x01'
    edit(D, 'initializeLocalMode', lambda z: z[:2]+init+z[2:], len(levels)+1)
    for manager, method in [('BMSocketManager','doSocketConnection'),
                            ('BMSocketManager','reconnect'), ('BMMSocketManager','connect')]:
        edit(manager, method, lambda z: b'\xd0\x30\x47')
    reward = string('gold')+number(GOLD)+string('xp')+number(XP)+b'\x55\x02'
    limits = string('min')+reward+string('max')+reward+b'\x55\x02'
    for key, value in {
        'Rewards': b'\x5d'+enc(76)+limits+b'\x4a'+enc(76)+b'\x01',
        'BattleCreditsCost': number(0), 'EnemyPowerRating': number(1),
        'FirstClearRewardTokens': number(0), 'DifficultyMultiplier': number(1),
        'ClanBossTickets': number(0), 'BoxFragmentsData': b'\x20',
    }.items():
        edit(R, 'getMission'+key, lambda z: b'\xd0\x30'+value+b'\x48', 9)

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
    # Crates choose an upgrade locally, so createAvailableUpgrades must run after the tutorial too.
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
        check = z[687:693]+hexbytes('d0 66 f3 71 46')+enc(9265)+hexbytes('01 60 2c 66')+enc(17408)
        def item(key, amount):
            return string('type')+string(key)+string('amount')+number(amount)+b'\x55\x02'
        loot = item('gold', GOLD)+item('xp', XP)+hexbytes('56 02 d6')+number(XP)+hexbytes('74 63 04')
        # Original ++missionsCompleted and missionCompletedSuccess(loot, calcLevelUp(xp)).
        payout = loot+z[687:728]
        block = check+jump(len(payout)+4,0x13)+payout+jump(5)+code_flag
        return z[:732]+pad(block,1015-732)+z[1015:]
    code_flag = hexbytes('d0 26 68 84 70')
    edit(M, 'missionCompletedHandler', settle, 8)

    # SharedObject.profile is dynamic, guestProfile is a typed BMPlayerProfile.
    fields = [9101, 9143, 9125]  # missionsCompleted, mission_xp, currentStoryID
    def save(z):
        extra = b''.join(z[1464:1479]+b'\x66'+enc(i)+b'\x61'+enc(i) for i in fields)
        return extend_at(z,1464,1486,extra)
    edit(D, 'saveGuestData', save)

    def sync_level(profile):
        # profile.level = getLevelForXp(profile.XP), then update the top bar baseline.
        return (profile+b'\xd0'+profile+b'\x66'+enc(1944)+b'\x46'+enc(7565)+b'\x01\x61'+enc(319)
                +profile+profile+b'\x66'+enc(319)+b'\x61'+enc(9079))

    # Update the level before writing the post-tutorial victory save.
    edit(D, 'missionCompletedSuccess', lambda z: extend_at(
        z, 496, 505, sync_level(hexbytes('d0 66 f2 38')), before=True))

    def load(z):
        extra = b''
        for i in fields:
            assignment = b'\xd2\xd3\x66'+enc(i)+b'\x61'+enc(i)
            extra += b'\xd3\x66'+enc(i)+b'\x20'+jump(len(assignment),0x13)+assignment
        # Read mission_playerPosition instead of mission_startingPosition.
        z = z[:706]+enc(21691)+z[709:]
        # If interrupted on the reward screen, resume on the world map.
        clear = b'\xd2\x4f'+enc(9247)+b'\x00'
        completed = (b'\xd2\xd2\x66'+enc(9125)+b'\x46'+enc(9265)+b'\x01\x60\x2c\x66'
                     +enc(17408)+jump(len(clear),0x14)+clear)
        extra += b'\xd2\x66'+enc(1870)+jump(len(completed),0x12)+completed
        return extend_at(z,1017,1027,extra+sync_level(b'\xd2'))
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
