"""Включает функции, которые раньше включал сервер через generalSettings.

В начало BMDataManager.initializeLocalMode добавляется
this.generalSettings = {ключ: 1, ...}. Запускать после local_campaign.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game

KEYS = ['enableAutopilot', 'newVisualEffectsEnabled', 'useItemComparison',
        'showSingleItemStats', 'useShopIconTabs']


def patch(abc):
    names, classes, bodies = game.parse(abc)
    strings = game.string_ids(abc)
    data = classes['BMDataManager']

    def read(method):
        start, end, header = bodies[data[method][1]]
        reader = game.Reader(abc, start)
        reader.many(4)
        length = reader.u()
        return start, end, header, abc[reader.p:reader.p+length], abc[reader.p+length:end]

    # Имя свойства берём из самого getGeneralSetting: this.generalSettings
    getter = read('getGeneralSetting')[3]
    found = [i for i, info in names.items()
             if info[2] == 'generalSettings' and b'\x66' + game.enc(i) in getter]
    if len(found) != 1:
        raise ValueError("generalSettings: %s" % found)
    missing = [k for k in KEYS if k not in strings]
    if missing:
        raise ValueError("Нет строк в ABC: %s" % missing)

    start, end, header, code, rest = read('initializeLocalMode')
    if code[:2] != b'\xd0\x30' or rest[:1] != b'\x00':
        raise ValueError("Неожиданный initializeLocalMode")
    add = b'\xd0' + b''.join(b'\x2c' + game.enc(strings[k]) + b'\x24\x01' for k in KEYS)
    add += b'\x55' + game.enc(len(KEYS)) + b'\x61' + game.enc(found[0])
    code = code[:2] + add + code[2:]
    header[0] = max(header[0], 1 + 2 * len(KEYS))
    body = b''.join(map(game.enc, header)) + game.enc(len(code)) + code + rest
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
print("включены настройки сервера:", len(KEYS), ", ".join(KEYS))
