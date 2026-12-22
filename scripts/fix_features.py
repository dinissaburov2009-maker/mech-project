"""Включает функции, которые раньше включал сервер, и гасит отправку на сервер.

1. В начало BMDataManager.initializeLocalMode добавляется
   this.generalSettings = {...} из записи сервера (reports/capture.zip).
   Ключи разделов без данных и всё сетевое (реклама, внешние файлы) пропускаются (LATER).
2. BMSocketManager.sendObjectToSocket становится пустой: сокета нет, и обращение
   к нему падало с #1009 (задания, настройки).
3. BMLoginManager.isDisconnected всегда false: без сервера клиент остаётся в
   состоянии DISCONNECTED, и из-за этого не ходил автобой.
Запускать после local_campaign.py.
"""
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game

# Свои значения поверх записи. useShopIconTabs не включать: падал BMShopManager.showPremium
FORCED = ['enableAutopilot', 'newVisualEffectsEnabled', 'useItemComparison',
          'showSingleItemStats']

# Подключаются позже вместе с данными своих разделов; сетевое офлайн не нужно
LATER = re.compile(
    r'raid|clan|base|quest|arena|pvp|ladder|league|season|shop|offer|gacha|box|'
    r'daily|video|reward|kin|facebook|whales|tapjoy|ironsource|analytics|event|'
    r'tutorial|3v3|campaign|mission|boss|token|purchase|billing|social|chat|friend|'
    r'notification|useShopIconTabs|externalLibrary|adGeos|banner|interstitial|'
    r'multiplayer|pveOnServer|starterPacks', re.I)


def server_settings():
    with zipfile.ZipFile('reports/capture.zip') as z:
        data = json.loads(z.read('original_capture_clean.json').decode('utf-8-sig'))
    return data['initial']['general']['generalSettings']


def add_constants(abc, strings, doubles):
    """Дописывает строки и числа в конец пулов: старые номера не меняются."""
    r = game.Reader(abc, 4)
    for _ in range(2):
        r.many(max(r.u() - 1, 0))
    d_at = r.p
    d_count = max(r.u(), 1)
    d_data = r.p
    r.p += 8 * (d_count - 1)
    d_end = r.p
    s_count = max(r.u(), 1)
    s_data = r.p
    for _ in range(s_count - 1):
        size = r.u()
        r.p += size
    s_end = r.p
    d_ids = {v: d_count + i for i, v in enumerate(doubles)}
    s_ids = {v: s_count + i for i, v in enumerate(strings)}
    new_doubles = b''.join(struct.pack('<d', v) for v in doubles)
    new_strings = b''.join(game.enc(len(v.encode('utf-8'))) + v.encode('utf-8')
                           for v in strings)
    out = (abc[:d_at] + game.enc(d_count + len(doubles)) + abc[d_data:d_end]
           + new_doubles + game.enc(s_count + len(strings)) + abc[s_data:s_end]
           + new_strings + abc[s_end:])
    return out, s_ids, d_ids


def is_short(v):
    return float(v).is_integer() and 0 <= v <= 32767


def collect(v, strings, doubles):
    if isinstance(v, str):
        strings.add(v)
    elif isinstance(v, dict):
        for k, x in v.items():
            strings.add(k)
            collect(x, strings, doubles)
    elif isinstance(v, list):
        for x in v:
            collect(x, strings, doubles)
    elif isinstance(v, (int, float)) and not isinstance(v, bool) and not is_short(v):
        doubles.add(float(v))


def literal(v, s_ids, d_ids):
    """(байткод, глубина стека), оставляющий значение v на стеке."""
    if v is None:
        return b'\x20', 1
    if isinstance(v, bool):
        return (b'\x26' if v else b'\x27'), 1
    if isinstance(v, str):
        return b'\x2c' + game.enc(s_ids[v]), 1
    if isinstance(v, (int, float)):
        if is_short(v):
            return b'\x25' + game.enc(int(v)), 1
        return b'\x2f' + game.enc(d_ids[float(v)]), 1
    pairs = isinstance(v, dict)
    code, depth, below = b'', 1, 0
    for item in (v.items() if pairs else v):
        if pairs:
            code += b'\x2c' + game.enc(s_ids[item[0]])
            below += 1
            item = item[1]
        part, need = literal(item, s_ids, d_ids)
        code += part
        depth = max(depth, below + need)
        below += 1
    return code + (b'\x55' if pairs else b'\x56') + game.enc(len(v)), depth


def read(abc, cls, method):
    names, classes, bodies = game.parse(abc)
    start, end, header = bodies[classes[cls][method][1]]
    reader = game.Reader(abc, start)
    reader.many(4)
    length = reader.u()
    return start, end, header, abc[reader.p:reader.p+length], abc[reader.p+length:end]


def write(abc, start, end, header, code, rest):
    body = b''.join(map(game.enc, header)) + game.enc(len(code)) + code + rest
    return abc[:start] + body + abc[end:]


def patch(abc):
    recorded = server_settings()
    settings = {k: v for k, v in recorded.items() if not LATER.search(k)}
    settings.update({k: 1 for k in FORCED})

    strings, doubles = set(), set()
    collect(settings, strings, doubles)
    abc, s_ids, d_ids = add_constants(abc, sorted(strings), sorted(doubles))

    # Имя свойства берём из самого getGeneralSetting: this.generalSettings
    names = game.parse(abc)[0]
    getter = read(abc, 'BMDataManager', 'getGeneralSetting')[3]
    found = [i for i, info in names.items()
             if info[2] == 'generalSettings' and b'\x66' + game.enc(i) in getter]
    if len(found) != 1:
        raise ValueError("generalSettings: %s" % found)

    start, end, header, code, rest = read(abc, 'BMDataManager', 'initializeLocalMode')
    if code[:2] != b'\xd0\x30' or rest[:1] != b'\x00':
        raise ValueError("Неожиданный initializeLocalMode")
    value, depth = literal(settings, s_ids, d_ids)
    add = b'\xd0' + value + b'\x61' + game.enc(found[0])
    header[0] = max(header[0], depth + 1)
    abc = write(abc, start, end, header, code[:2] + add + code[2:], rest)

    start, end, header, code, rest = read(abc, 'BMSocketManager', 'sendObjectToSocket')
    abc = write(abc, start, end, header, b'\xd0\x30\x47', game.enc(0))

    # getlocal0, pushscope, pushfalse, returnvalue
    start, end, header, code, rest = read(abc, 'BMLoginManager', 'isDisconnected')
    abc = write(abc, start, end, header, b'\xd0\x30\x27\x48', rest)
    game.parse(abc)

    print("настройки из записи сервера: %d из %d" % (len(settings), len(recorded)))
    for k in sorted(settings):
        print("  + %s = %s" % (k, json.dumps(settings[k], ensure_ascii=False)[:60]))
    print("позже:", ", ".join(sorted(set(recorded) - set(settings))))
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
print("отправка на сервер отключена: 1")
print("isDisconnected всегда false (автобой): 1")
