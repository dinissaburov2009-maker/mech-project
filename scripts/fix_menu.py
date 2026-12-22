"""Нижняя панель боя всегда с категориями (движение, оружие, спец., киты).

BMScreenBattleInterfaceBottom.refreshInterfaceType ставит _expendInterface = true,
когда действий не больше 10 (с автобоем 8), и тогда все кнопки идут в один ряд.
Обе такие записи меняются на false. Длина кода не меняется, переходы целы.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game


def patch(abc):
    names, classes, bodies = game.parse(abc)
    start, end, header = bodies[classes['BMScreenBattleInterfaceBottom']['refreshInterfaceType'][1]]
    reader = game.Reader(abc, start)
    reader.many(4)
    length = reader.u()
    code = bytearray(abc[reader.p:reader.p+length])
    found, seen = 0, []
    for i, info in names.items():
        if info[2] != '_expendInterface':
            continue
        for op in (0x61, 0x68):  # setproperty / initproperty
            tail = bytes([op]) + game.enc(i)
            at = bytes(code).find(tail)
            while at >= 0:
                seen.append(bytes(code[max(0, at-10):at+len(tail)]).hex(' '))
                if at and code[at-1] == 0x26:  # pushtrue -> pushfalse
                    code[at-1] = 0x27
                    found += 1
                at = bytes(code).find(tail, at+1)
    if found != 2:
        raise ValueError("Ожидалось 2 места, найдено %d; записи: %s" % (found, seen))
    abc = abc[:reader.p] + bytes(code) + abc[reader.p+length:]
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
print("панель боя всегда с категориями: мест 2")
