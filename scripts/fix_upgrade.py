"""BMUpgradeManager.doUpgarde() без сервера.

Вне обучения первый короткий путь передаёт private bound updateUpgradeChanges
в MechAdmin.localDailyFusion. Снимок предметов/золота и счётчик реально
потраченных материалов фиксируются вместе; ошибки откатываются. Затем
сбрасываются исходные private fields, а штатный success UI вызывается только
при успешном результате. Оригинальный tutorial path и native calculations
остаются неизменными. Запускать после local_campaign, до fix_admin_ui.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game

SAVE_GUEST_DATA = 7509  # тот же multiname, что в local_campaign


def patch(abc):
    names, classes, bodies = game.parse(abc)
    strings = game.string_ids(abc)
    enc = game.enc
    start, end, header = bodies[classes['BMUpgradeManager']['doUpgarde'][1]]
    reader = game.Reader(abc, start)
    reader.many(4)
    length = reader.u()
    code = abc[reader.p:reader.p+length]
    rest = abc[reader.p+length:end]
    # без обработчиков исключений: иначе вставка в начало сдвинет их границы
    if code[:2] != b'\xd0\x30' or rest[0] != 0:
        raise ValueError("Неожиданный doUpgarde")
    if names[SAVE_GUEST_DATA][2] != 'saveGuestData':
        raise ValueError("Неожиданный номер saveGuestData")

    def used(name, opcodes):
        # номера имён и опкоды берём из самого doUpgarde
        for i, info in names.items():
            if info[2] == name:
                for op in opcodes:
                    if bytes([op]) + enc(i) in code:
                        return op, i
        raise ValueError("В doUpgarde нет " + name)

    def getter(name):
        op, i = used(name, (0x60, 0x66))  # getlex или this.getproperty
        return (b'' if op == 0x60 else b'\xd0') + bytes([op]) + enc(i)

    target = used('_targetPlayerItemID', (0x61, 0x68))[1]
    source = used('_sourcePlayerItemIDs', (0x61, 0x68))[1]
    complete = used('onUpgardeComplete', (0x4f, 0x46))[1]
    active = used('isTutorialActive', (0x46,))[1]

    # Build offline transaction before the native field reset, using a private bound
    # MethodClosure. No execution of onUpgardeComplete (would mutate twice).
    cstart,cend,cheader=bodies[classes['BMUpgradeManager']['onUpgardeComplete'][1]]
    cr=game.Reader(abc,cstart);cr.many(4);clen=cr.u()
    ccode=abc[cr.p:cr.p+clen];crest=abc[cr.p+clen:cend]
    anchor=bytes.fromhex('d0d066fa45d066fb454ffe4502')
    reset=bytes.fromhex('d024ff68fa45d02068fb45')
    assert ccode.count(anchor+reset)==1 and crest==b'\x00'
    mutation=8958
    assert names[mutation][2]=='updateUpgradeChanges' and names[mutation][1]==names[target][1]==names[source][1]
    assert enc(mutation)==bytes.fromhex('fe45')
    tail=ccode[ccode.index(anchor+reset)+len(anchor+reset):]
    assert tail==bytes.fromhex('60862b6025668f9301469a3f01120a000060862b66da3d4fc16a0047')
    cls,=[i for i,v in names.items() if v[2]=='MechAdmin']
    helper,=[i for i,v in names.items() if v[2]=='localDailyFusion']
    assert names[cls][:2]==names[helper][:2]
    bind=(b'\x60'+enc(cls)+getter('dataM')+b'\xd1\xd2\xd3\xd0\x66'+enc(mutation)
          +b'\x46'+enc(helper)+b'\x05')
    # Boolean return remains beneath reset assignments; false skips success UI.
    local=(b'\xd0\xd1\x61'+enc(target)+b'\xd0\xd2\x61'+enc(source)+bind+reset
           +game.jump(len(tail),0x12)+tail+b'\x47')
    check=(getter('tutorialM')+b'\x46'+enc(active)+b'\x00'+game.jump(len(local),0x11))
    new=b'\xd0\x30'+check+local+code[2:]
    header[0]=max(header[0],6)
    body=b''.join(map(enc,header))+enc(len(new))+new+rest
    # Existing native completion hook remains untouched for tutorial and any
    # legacy direct caller. The non-tutorial doUpgarde no longer calls it.
    assert names[7284][2]=='myPlayerData'
    assert names[9056][2]=='updateExistingPlayerItemIDs'
    player=getter('dataM')+b'\x66'+enc(7284)
    commit=(player+b'\x4f'+enc(9056)+b'\x00'
            +getter('dataM')+b'\x2c'+enc(strings['saveGuestData'])
            +b'\x4f'+enc(SAVE_GUEST_DATA)+b'\x01')
    skip=getter('tutorialM')+b'\x46'+enc(active)+b'\x00'+game.jump(len(commit),0x11)
    ccode=ccode.replace(anchor,anchor+skip+commit)
    cheader[0]=max(cheader[0],3)
    cbody=b''.join(map(enc,cheader))+enc(len(ccode))+ccode+crest
    for a,b,v in sorted([(start,end,body),(cstart,cend,cbody)],reverse=True):
        abc=abc[:a]+v+abc[b:]
    game.parse(abc)
    return abc


path = Path(game.OUT_SWF)
version, head, tags = game.read_swf(str(path))
parts, count = [head], 0
for tag, whole, data in tags:
    if tag == 82:
        at = data.index(b'\0', 4) + 1
        if game.D in game.parse(data[at:])[1]:
            data = data[:at] + patch(data[at:])
            whole = game.struct.pack('<HI', (82 << 6) | 63, len(data)) + data
            count += 1
    parts.append(whole)
if count != 1:
    sys.exit("Expected one game ABC")
body = b''.join(parts)
path.write_bytes(b'CWS' + bytes([version]) + game.struct.pack('<I', len(body) + 8)
                 + game.zlib.compress(body, 9))
print("правка улучшения без сервера:", count)
