"""BMUpgradeManager.doUpgarde() без сервера.

После обучения игра отправляет слияние на сервер (socketM, офлайн его нет: #1009).
Само слияние клиент умеет считать локально (onUpgardeComplete), этим пользуется
обучение. В начало doUpgarde добавляется:
    if (!tutorialM.isTutorialActive()) {
        _targetPlayerItemID = param1; _sourcePlayerItemIDs = param2;
        onUpgardeComplete(); return;
    }
В onUpgardeComplete после изменения предмета и расходования материалов
обновляем индекс предметов и фиксируем профиль до анимации результата.
Ветка обучения остаётся как была. Запускать после local_campaign.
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

    local = (b'\xd0\xd1\x61' + enc(target) + b'\xd0\xd2\x61' + enc(source)
             + b'\xd0\x4f' + enc(complete) + b'\x00\x47')
    check = (getter('tutorialM') + b'\x46' + enc(active) + b'\x00'
             + b'\x11' + len(local).to_bytes(3, 'little'))  # iftrue: в оригинал
    new = b'\xd0\x30' + check + local + code[2:]
    header[0] = max(header[0], 2)
    body = b''.join(map(enc, header)) + enc(len(new)) + new + rest
    # The original updateUpgradeChanges removes each source before changing
    # the target ID, so the existingItemsIDs index still points at the old
    # target. Save after fixing it, before onUpgradeSuccess can throw in UI.
    cstart,cend,cheader=bodies[classes['BMUpgradeManager']['onUpgardeComplete'][1]]
    cr=game.Reader(abc,cstart);cr.many(4);clen=cr.u()
    ccode=abc[cr.p:cr.p+clen];crest=abc[cr.p+clen:cend]
    anchor=bytes.fromhex('d0d066fa45d066fb454ffe4502')
    assert ccode.count(anchor)==1 and crest==b'\x00'
    assert names[7284][2]=='myPlayerData'
    assert names[9056][2]=='updateExistingPlayerItemIDs'
    player=getter('dataM')+b'\x66'+enc(7284)
    commit=(player+b'\x4f'+enc(9056)+b'\x00'
            +getter('dataM')+b'\x2c'+enc(strings['saveGuestData'])
            +b'\x4f'+enc(SAVE_GUEST_DATA)+b'\x01')
    skip=getter('tutorialM')+b'\x46'+enc(active)+b'\x00\x11'+len(commit).to_bytes(3,'little')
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
