"""Раскладывает предметы по папкам, выгружает фоны и анимации. Запускается из корня репо."""
import csv, glob, os, re, shutil, struct, subprocess, time, zlib

ITEMS = 'out/game/items'
ANIM = 'out/game/animations'
BACK = 'out/game/backgrounds'
LIBS = ['generalLibrary', 'generalLibraryExt', 'itemsLibrary1', 'itemsLibrary2', 'itemsLibrary3']
LIMIT = 350 * 1024 * 1024


def category(name, kind):
    if re.search(r'boss', name, re.I):
        return 'boss'
    if re.search(r'_(mask|shadow|back|front|straight)$', name) or name.startswith('grp'):
        return 'parts'
    if re.match(r'(subType_|interface_|mc|missing|missionAvatar)', name):
        return 'ui'
    if re.match(r'(torso|leg|laser)100[01]', name):
        return 'test'
    if name.startswith(('kit_', 'perk_', 'hatPerk', 'torsoPerk')):
        return 'kits_perks'
    if name.startswith('module_') or name.startswith('enhancer'):
        return 'player/module'
    types = {'TORSO': 'torso', 'LEGS': 'legs', 'SIDE_WEAPON': 'side', 'TOP_WEAPON': 'top', 'DRONE': 'drone'}
    if kind in types:
        return 'player/' + types[kind]
    for pattern, folder in [(r'torso', 'torso'), (r'(leg|wheels)', 'legs'), (r'(drone|superDrone)', 'drone'),
                            (r'(charge|harpoon|superHarpoon|teleport|superTeleport|shield)', 'special'),
                            (r'top', 'top'), (r'side', 'side')]:
        if re.match(pattern, name):
            return 'player/' + folder
    return 'player/weapon_other'


def sort_items():
    if os.path.exists(ITEMS + '/.sorted'):
        return
    kinds = {}
    with open(ITEMS + '/database.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            kinds.setdefault(r['class'], r['type'])
    with open(ITEMS + '/list.csv', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    moved, count = {}, {}
    for r in rows:
        old = '%s/%s.png' % (r['library'], r['name'])
        r['path'] = ''
        if not os.path.exists(ITEMS + '/' + old):
            continue
        folder = category(r['name'], kinds.get(r['name']))
        new = '%s/%s.png' % (folder, r['name'])
        if os.path.exists(ITEMS + '/' + new):
            new = '%s/%s__%s.png' % (folder, r['name'], r['library'])
        os.makedirs(ITEMS + '/' + folder, exist_ok=True)
        shutil.move(ITEMS + '/' + old, ITEMS + '/' + new)
        r['path'] = new
        moved[old] = new
        count[folder] = count.get(folder, 0) + 1
    with open(ITEMS + '/list.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, ['library', 'id', 'name', 'picture', 'path'])
        w.writeheader()
        w.writerows(rows)
    for name in ('database.csv', 'index.html'):
        text = open(ITEMS + '/' + name, encoding='utf-8').read()
        text = re.sub(r'itemsLibrary[123]/[\w.\-]+?\.png', lambda m: moved.get(m.group(0), m.group(0)), text)
        open(ITEMS + '/' + name, 'w', encoding='utf-8').write(text)
    for lib in ('itemsLibrary1', 'itemsLibrary2', 'itemsLibrary3'):
        if os.path.isdir(ITEMS + '/' + lib) and not os.listdir(ITEMS + '/' + lib):
            os.rmdir(ITEMS + '/' + lib)
    open(ITEMS + '/.sorted', 'w').close()
    print('Папки предметов:', sorted(count.items()))


def frame_counts(lib):
    data = open('raw_assets/%s.swf' % lib, 'rb').read()
    body = zlib.decompress(data[8:]) if data[:3] == b'CWS' else data[8:]
    p = (5 + 4 * (body[0] >> 3) + 7) // 8 + 4
    result = {}
    while p + 2 <= len(body):
        head = struct.unpack_from('<H', body, p)[0]
        p += 2
        tag, size = head >> 6, head & 63
        if size == 63:
            size = struct.unpack_from('<I', body, p)[0]
            p += 4
        if tag == 39:
            sprite, frames = struct.unpack_from('<HH', body, p)
            result[str(sprite)] = frames
        p += size
    return result


def names_of(lib):
    with open('out/game/%s/symbolClass/symbols.csv' % lib, encoding='utf-8') as f:
        return {r[0]: r[1].split('.')[-1] for r in csv.reader(f, delimiter=';') if len(r) >= 2 and r[0] != '0'}


def export(lib, ids, extra):
    tmp = '/tmp/assets_tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    cmd = ['timeout', '240', 'java', '-Djava.awt.headless=true', '-Xmx4g', '-jar', 'ffdec/ffdec.jar',
           '-format', 'sprite:png'] + extra + ['-selectid', ','.join(ids), '-export', 'sprite', tmp,
           'raw_assets/%s.swf' % lib]
    code = subprocess.run(cmd, capture_output=True).returncode
    found = {}
    for folder in glob.glob(tmp + '/**/DefineSprite_*', recursive=True):
        m = re.match(r'DefineSprite_(\d+)', os.path.basename(folder))
        if m:
            found[m.group(1)] = folder
    return code, found


def backgrounds():
    if os.path.exists(BACK + '/.done'):
        return
    total = 0
    for lib in ('generalLibrary', 'generalLibraryExt'):
        names = {i: n for i, n in names_of(lib).items() if re.search(r'background|(^|_)bg|Bg[A-Z_0-9]', n, re.I)}
        if not names:
            continue
        _, found = export(lib, list(names), ['-select', '1'])
        for i, folder in found.items():
            if i in names and os.path.exists(folder + '/1.png'):
                os.makedirs(BACK, exist_ok=True)
                shutil.copy(folder + '/1.png', '%s/%s.png' % (BACK, names[i]))
                total += 1
    os.makedirs(BACK, exist_ok=True)
    open(BACK + '/.done', 'w').close()
    print('Фонов:', total)


def animations():
    if os.path.exists(ANIM + '/.done'):
        return
    start, size, rows, skipped = time.time(), 0, [], []
    for lib in LIBS:
        names, frames = names_of(lib), frame_counts(lib)
        ids = [i for i in names if frames.get(i, 0) > 1]
        print(lib, 'анимаций:', len(ids), 'кадров:', sum(frames[i] for i in ids), flush=True)
        for k in range(0, len(ids), 10):
            part = ids[k:k + 10]
            if size > LIMIT or time.time() - start > 2400:
                skipped += ['%s/%s' % (lib, names[i]) for i in part]
                continue
            code, found = export(lib, part, [])
            for i in part:
                pngs = glob.glob(found[i] + '/*.png') if i in found else []
                weight = sum(os.path.getsize(p) for p in pngs)
                if not pngs or (code != 0 and len(pngs) < frames[i]) or size + weight > LIMIT:
                    skipped.append('%s/%s' % (lib, names[i]))
                    continue
                dest = '%s/%s/%s' % (ANIM, lib, names[i])
                shutil.rmtree(dest, ignore_errors=True)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copytree(found[i], dest)
                size += weight
                rows.append((lib, i, names[i], len(pngs)))
    os.makedirs(ANIM, exist_ok=True)
    with open(ANIM + '/list.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(('library', 'id', 'name', 'frames'))
        w.writerows(rows)
    with open(ANIM + '/skipped.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(skipped))
    open(ANIM + '/.done', 'w').close()
    print('Выгружено:', len(rows), 'кадров:', sum(r[3] for r in rows), 'МБ:', size // 1048576, 'пропущено:', len(skipped))
    print('\n'.join(skipped[:40]))


sort_items()
backgrounds()
animations()
