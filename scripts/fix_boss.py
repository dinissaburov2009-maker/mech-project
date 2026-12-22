"""BMWorldMapBossData.getColor() без серверной таблицы missionBossData.

Локальный getMissionBossData (tools/local_campaign.py) задаёт боссу имя, а цвет
по имени игра берёт из данных сервера. Офлайн их нет: #1009 при показе босса на
карте мира и в бою. Возвращаем штатный COLOR_ID. Запускать после local_campaign.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game

COLOR_ID = 21
# getlocal0, pushscope, pushbyte COLOR_ID, returnvalue
CODE = bytes([0xd0, 0x30, 0x24, COLOR_ID, 0x48])


def patch(abc):
    names, classes, bodies = game.parse(abc)
    start, end, header = bodies[classes['BMWorldMapBossData']['getColor'][1]]
    reader = game.Reader(abc, start)
    reader.many(4)
    length = reader.u()
    body = (b''.join(map(game.enc, header)) + game.enc(len(CODE)) + CODE
            + abc[reader.p+length:end])
    abc = abc[:start] + body + abc[end:]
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
print("правка цвета босса без сервера:", count)
