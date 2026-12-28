"""Подаёт клиенту запись сервера и гасит отправку на сервер.

1. BMDataManager.initializeLocalMode: ставит this.generalSettings и настоящую
   таблицу уровней, а в конце вызывает метод BMSocketManager (reconnect).
2. Этот метод превращается в загрузчик: разбирает reports/capture.zip (initial)
   и отдаёт его родным разборщикам клиента. Каждый шаг в try/catch, в лог пишется
   "local <шаг> ok" или текст ошибки.
3. sendObjectToSocket пустой, isDisconnected всегда false.
Запускать после local_campaign.py.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path('tools').resolve()))
import local_campaign as game

SM, DM, RM = 'BMSocketManager', 'BMDataManager', 'BMRemoteManager'
SOURCE = 'extracted/bmmClientCC/scripts/net/battleMechsMulti/managers/BMSocketManager.as'


def recorded():
    with zipfile.ZipFile('reports/capture.zip') as z:
        data = json.loads(z.read('original_capture_clean.json').decode('utf-8-sig'))
    from campaign_event_capture import conservative_native_initial
    return conservative_native_initial(data['initial'])


def server_levels():
    with open('original_server_data.json', encoding='utf-8-sig') as f:
        table = json.load(f)['experience']
    return [table[k] for k in sorted(table, key=int)]


def loader_method():
    """Публичный метод BMSocketManager, который можно занять, и число его аргументов."""
    text = open(SOURCE, encoding='utf-8', errors='replace').read()
    for name in ('reconnect', 'doSocketConnection'):
        m = re.search(r'public function %s\(([^)]*)\)' % name, text)
        if m:
            args = [a for a in m.group(1).split(',') if a.strip() and '=' not in a]
            return name, len(args)
    raise ValueError('Нет публичного метода для загрузчика')


def add_strings(abc, strings):
    """Дописывает строки в конец пула: старые номера не меняются."""
    r = game.Reader(abc, 4)
    for _ in range(2):
        r.many(max(r.u() - 1, 0))
    doubles = max(r.u() - 1, 0)
    r.p += 8 * doubles
    count_at = r.p
    count = max(r.u(), 1)
    data_at = r.p
    for _ in range(count - 1):
        size = r.u()
        r.p += size
    end = r.p
    ids = {v: count + i for i, v in enumerate(strings)}
    added = b''.join(game.enc(len(v.encode('utf-8'))) + v.encode('utf-8') for v in strings)
    return (abc[:count_at] + game.enc(count + len(strings)) + abc[data_at:end]
            + added + abc[end:]), ids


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


def drop_exceptions(rest):
    """Оставляет только traits: старая таблица исключений к новому коду не подходит."""
    r = game.Reader(rest, 0)
    for _ in range(r.u()):
        r.many(5)
    return rest[r.p:]


def method_code(abc, start):
    r = game.Reader(abc, start)
    r.many(4)
    length = r.u()
    return abc[r.p:r.p+length]


def find(names, codes, ops, name):
    """Номер мультиимени из настоящей инструкции клиента."""
    wanted = {i for i, info in names.items() if info[2] == name}
    for code in codes:
        for p, op in enumerate(code):
            if op in ops:
                i, v, shift = p + 1, 0, 0
                while i < len(code) and shift < 35:
                    v |= (code[i] & 127) << shift
                    if code[i] < 128:
                        break
                    i, shift = i + 1, shift + 7
                if v in wanted:
                    return op, v
    raise ValueError('Не найдено в коде: ' + name)


class Guarded:
    """Шаги вида try { ... } catch (e) { trace(e) }."""
    def __init__(self, base, trace, strings):
        self.base, self.trace, self.strings = base, trace, strings
        self.code, self.table = b'', []

    def step(self, label, body):
        t = game.enc(self.trace)
        body += (b'\x5d' + t + b'\x2c' + game.enc(self.strings['local %s ok' % label])
                 + b'\x4f' + t + b'\x01')
        # getlocal0 pushscope findpropstrict swap callpropvoid
        handler = (b'\xd0\x30\x5d' + t + b'\x2b\x2c'
                   + game.enc(self.strings['local %s error' % label])
                   + b'\x2b\x4f' + t + b'\x02')
        start = self.base + len(self.code)
        stop = start + len(body)
        self.code += body + game.jump(len(handler)) + handler
        self.table.append((start, stop, stop + 4, 0, 0))

    def exceptions(self):
        return game.enc(len(self.table)) + b''.join(
            game.enc(v) for row in self.table for v in row)


def patch(abc):
    data = recorded()
    settings = data['general']['generalSettings']
    # Both original captures agree on the real weight rules. The outer
    # server parser assigns these separately from generalSettings.
    general = data['general']
    # The guest inventory is deserialized before the deferred socket loader.
    # Native default is 3, but the original configuration permits 6 owned
    # mech slots. A valid equipped row in slots 4..6 otherwise indexes an
    # undefined structure in BMPlayerData.updateMechsWeight on cold startup.
    inventory_max = general.get('inventoryMaxMechs')
    if type(inventory_max) is not int or inventory_max != 6:
        raise ValueError('Review captured inventory mech capacity')
    weights = {'weightMax': 1000, 'weightOverload': 10, 'weightOverloadHPPenalty': 15}
    for key, expected in weights.items():
        if general.get(key) != expected or (key != 'weightMax' and settings.get(key) != expected):
            raise ValueError('Review captured weight rule: ' + key)
    # The real outer parser overwrites the client's provisional 0.5 with
    # the captured numeric zero. Without this, Normal first clears scale
    # up to half of the player's mech PR even in early chapters.
    ratio = 'minimalCampaignOpponentPowerRatingRatio'
    if general.get(ratio) != 0 or isinstance(general.get(ratio), bool):
        raise ValueError('Review captured campaign opponent PR ratio')
    # Official campaign changes to server-side battles at level 150.
    # This project has no server: keep the original local battle path at every
    # supported player level, without changing raid/clan requirements.
    requirements=json.loads(settings['pveOnServerRequirements'])
    if requirements['minXPLevelForCampaign']!=150:
        raise ValueError('Review captured campaign server threshold')
    requirements['minXPLevelForCampaign']=2147483647
    settings['pveOnServerRequirements']=json.dumps(requirements,separators=(',',':'))
    loader, argc = loader_method()
    labels = ['pointers', 'general', 'weights', 'campaignScaling', 'ranks', 'gacha', 'tokens', 'quests', 'base', 'raid', 'bosses', 'start']
    texts = {'data': json.dumps(data, separators=(',', ':')),
             'settings': json.dumps(settings, separators=(',', ':')),
             'levels': json.dumps(server_levels(), separators=(',', ':'))}
    abc, ids = add_strings(abc, list(texts.values()) + ['local %s %s' % (x, outcome) for x in labels for outcome in ('ok', 'error')])

    names, classes, bodies = game.parse(abc)
    every = [method_code(abc, body[0]) for body in bodies.values()]
    socket = [method_code(abc, bodies[t[1]][0]) for t in classes[SM].values() if t[1] in bodies]
    remote = [method_code(abc, bodies[t[1]][0]) for t in classes[RM].values() if t[1] in bodies]
    CALL, GET, SET, LEX = (0x46, 0x4f), (0x66,), (0x61, 0x68), (0x60,)

    def mn(ops, name, codes=socket):
        return game.enc(find(names, codes, ops, name)[1])

    trace = max((i for i, v in names.items() if v[2] == 'trace' and v[0] == 7),
                key=lambda i: abc.count(b'\x4f' + game.enc(i)))

    # JSON.parse(строка)
    json_class = mn(LEX, 'JSON')
    parse_name = mn((0x46,), 'parse')

    def parsed(key):
        return (b'\x60' + json_class + b'\x2c' + game.enc(ids[texts[key]])
                + b'\x46' + parse_name + b'\x01')

    # Как клиент сам получает dataM внутри BMSocketManager
    try:
        data_m = b'\x60' + mn(LEX, 'dataM')
    except ValueError:
        data_m = b'\xd0\x66' + mn(GET, 'dataM')

    # --- загрузчик в BMSocketManager ---
    start, end, header, _, rest = read(abc, SM, loader)
    reg = header[1]
    R = b'\x62' + game.enc(reg)

    def field(name):
        return R + b'\x66' + mn(GET, name)

    def own(method, value):
        return b'\xd0' + value + b'\x4f' + mn(CALL, method) + b'\x01'

    def manager(prop, method, value):
        return (data_m + b'\x66' + mn(GET, prop) + value
                + b'\x4f' + mn(CALL, method, every) + b'\x01')

    head = b'\xd0\x30\x20\x63' + game.enc(reg) + parsed('data') + b'\x63' + game.enc(reg)
    g = Guarded(len(head), trace, ids)
    # Offline startup skips bgSocketApp. Initialise only the manager references,
    # without invoking init(), registering network listeners or connecting.
    bg = read(abc, SM, 'bgSocketApp')[3]
    pointers = mn(CALL, 'generateSingletonClassesPointers', [bg])
    g.step('pointers', b'\xd0\x4f' + pointers + b'\x00')
    g.step('general', own('doGetInitialData_setGeneralParameters', R))
    # Restore the three captured native fields normally written by
    # continueGetInitialDataAfterItemLoad; do not bypass the weight/level/HP checks.
    g.step('weights', b''.join(data_m + field('general') + b'\x66' + mn(GET, key, socket)
                              + b'\x74\x61' + mn(SET, key, socket) for key in weights))
    # Match the native Number assignment, including zero as a valid value.
    g.step('campaignScaling', data_m + field('general') + b'\x66' + mn(GET, ratio, socket)
           + b'\x75\x61' + mn(SET, ratio, socket))
    # The original outer initial-data parser (not setGeneralParameters)
    # assigns the complete ladder table and computes its base/max/star
    # indices. Local mode intentionally bypasses the rest of that online
    # parser, so initialize just these native rank fields from the same
    # captured JSON. No account, season, or synthetic rank data is loaded.
    rank_field = mn(SET, 'rankPerLadderProgressList', socket)
    g.step('ranks', data_m + field('general') + b'\x66' + mn(GET, 'rankPerLadderProgressList', socket)
           + b'\x61' + rank_field + data_m + b'\x4f'
           + mn(CALL, 'createLadderProgressData', socket) + b'\x00')
    g.step('gacha', own('setGachaMachinesData', field('gachaMachinesData')))
    g.step('tokens', own('setTokenPackages', field('tokenPackages')))
    g.step('quests', own('doGetInitialData_loadQuests', R))
    g.step('base', manager('baseBuildingManager', 'updateState', field('baseState')))
    g.step('raid', manager('raidData', 'updateRaidData', field('raidData')))
    g.step('bosses', data_m + field('missionBossData')
           + b'\x61' + mn(SET + GET, 'missionBossData', every))
    header[0] = max(header[0], 6)
    header[1] = reg + 1
    header[3] = max(header[3], header[2] + 2)
    abc = write(abc, start, end, header, head + g.code + b'\x47',
                g.exceptions() + drop_exceptions(rest))

    # --- initializeLocalMode ---
    # У BMSocketManager нет синглтона: его создаёт BMRemoteManager.initialize().
    # Берём BMRemoteManager.getInstance().socketM.
    socket_ref = None
    pattern = re.compile(rb'\x60([\x80-\xff]{0,4}[\x00-\x7f])\x46([\x80-\xff]{0,4}[\x00-\x7f])\x00')
    for code in every:
        for m in pattern.finditer(code):
            a, b = (game.Reader(m.group(n), 0).u() for n in (1, 2))
            if names.get(a, (0, 0, ''))[2] == RM and names.get(b, (0, 0, ''))[2] == 'getInstance':
                socket_ref = m.group(0) + b'\x66' + mn(GET, 'socketM', remote)
                break
        if socket_ref:
            break
    if not socket_ref:
        raise ValueError('Не найден BMRemoteManager.getInstance()')

    getter = read(abc, DM, 'getGeneralSetting')[3]
    found = [i for i, info in names.items()
             if info[2] == 'generalSettings' and b'\x66' + game.enc(i) in getter]
    if len(found) != 1:
        raise ValueError("generalSettings: %s" % found)

    # Имя метода берём из таблицы класса: в коде клиента reconnect может никто не вызывать.
    loader_name = classes[SM][loader][0]
    start, end, header, code, rest = read(abc, DM, 'initializeLocalMode')
    if code[:2] != b'\xd0\x30' or code[-1:] != b'\x47' or rest[:1] != b'\x00':
        raise ValueError("Неожиданный initializeLocalMode")
    setter = b'\x4f' + game.enc(7410) + b'\x01'
    if code.count(setter) != 1:
        raise ValueError("Таблица уровней: %d вызовов" % code.count(setter))
    at = code.index(setter) + len(setter)
    code = code[:at] + b'\xd0' + parsed('levels') + setter + code[at:]
    # Apply the same native field before the guest load/createPlayerData, not
    # after it. Use the actual public multiname from the captured native
    # general-parameters setter. Leave the later setter and all saved rows
    # intact; no unlock change, no unequip, no inventory rewrite.
    capacity = b'\xd0\x24' + bytes([inventory_max]) + b'\x61' + mn(SET, 'inventoryMaxMechs', socket)
    code = code[:2] + capacity + b'\xd0' + parsed('settings') + b'\x61' + game.enc(found[0]) + code[2:-1]
    g = Guarded(len(code), trace, ids)
    g.step('start', socket_ref + b'\x20' * argc + b'\x4f' + game.enc(loader_name) + game.enc(argc))
    header[0] = max(header[0], 6 + argc)
    header[3] = max(header[3], header[2] + 2)
    abc = write(abc, start, end, header, code + g.code + b'\x47', g.exceptions() + rest[1:])

    start, end, header, _, _ = read(abc, SM, 'sendObjectToSocket')
    abc = write(abc, start, end, header, b'\xd0\x30\x47', game.enc(0))

    # getlocal0, pushscope, pushfalse, returnvalue
    start, end, header, code, rest = read(abc, 'BMLoginManager', 'isDisconnected')
    abc = write(abc, start, end, header, b'\xd0\x30\x27\x48', rest)
    game.parse(abc)

    print("настройки из записи сервера:", len(settings))
    print("загрузчик: %s(%d), данных %d КБ" % (loader, argc, len(texts['data']) // 1024))
    print("разделы initial:", ", ".join(data))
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
