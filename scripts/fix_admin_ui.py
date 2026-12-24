"""fix_admin.py с новым меню (scripts/AdminUI.as), затем мастерская возвращается к оригиналу."""
import struct
import zlib
from pathlib import Path


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Не найдено место для замены: ' + old)
    return text.replace(old, new)


# Старое, что не выдаём (ITEMS_AUDIT.md): склады и киты пуль и ракет, тестовые и вражеские детали.
OLD_ITEMS = r'''package {
public class OldItems {
    private static const RANGES:Array=[
        [56,56],[58,64],[83,90],[247,250],[273,278],[295,300],[309,314],[426,431],[722,722],
        [966,969],[976,978],[1086,1086],[1098,1098],[1101,1105],[1181,1181],
        [292,294],[718,721],[914,919],[1090,1090],[23071,24721]];
    public static function has(id:int):Boolean {
        for each (var r:Array in RANGES) if (id>=r[0] && id<=r[1]) return true;
        return false;
    }
}
}
'''

src = Path('scripts/fix_admin.py').read_text(encoding='utf-8')
# Боксы магазина и фабрика базы не выдают старое.
src = once(src, 'if (!it || it.itemID<=0 || [', 'if (!it || OldItems.has(it.itemID) || it.itemID<=0 || [')
src = once(src, 'local.replace("__BASE_RULES__"',
           'once(local, "if (!it || it.itemID <= 0 || !it.type) continue;", '
           '"if (!it || OldItems.has(it.itemID) || it.itemID <= 0 || !it.type) continue;")'
           '.replace("__BASE_RULES__"')
src = once(src, 'Path(work + "/admin/LocalBase.as").write_text(',
           'Path(work + "/admin/OldItems.as").write_text(OLD_ITEMS, encoding="utf-8")\n'
           '    Path(work + "/admin/LocalBase.as").write_text(')
ui = Path('scripts/AdminUI.as').read_text(encoding='utf-8')
# put() принимает не только кнопки, но и текст.
ui = ui.replace('put(c:Sprite,', 'put(c:DisplayObject,')
# Меню без старого и со щитами.
ui = once(ui, '"charge","hook"];', '"charge","hook","shield"];')
ui = once(ui, '"Таран","Крюк"];', '"Таран","Крюк","Щиты"];')
ui = once(ui, 'if (!d || d.itemID<=0 ||', 'if (!d || OldItems.has(d.itemID) || d.itemID<=0 ||')
# Перехват скрытых ошибок игры (scripts/AdminErrors.as).
ui = once(ui, 'st.addChild(button);',
          'st.addChild(button); watch(); if (toast && toast.parent) st.addChild(toast);')
errors = Path('scripts/AdminErrors.as').read_text(encoding='utf-8')
# Номер сборки на экране берётся из patches/rebuild.txt: по нему видно, обновилась ли игра.
build = Path('patches/rebuild.txt').read_text(encoding='utf-8').split()[-1]
if errors.count('__BUILD__') != 1 or not build.isdigit():
    raise ValueError('Не подставлен номер сборки')
ui = errors.replace('__BUILD__', build) + ui
print('номер на экране: v' + build)
start = src.index('    private var timer:Timer')
end = src.index("\n'''\n\n\ndef compile_admin")
src = src[:start] + ui + src[end:]
exec(compile(src, 'scripts/fix_admin.py', 'exec'),
     {'__name__': '__main__', 'once': once, 'OLD_ITEMS': OLD_ITEMS})
print('старые предметы исключены из ADMIN, боксов и фабрики')

# Мастерская как в оригинале: возвращаем тела методов, изменённые patch_code.drop_fix
# и patch_trace.py. Их нельзя просто не запускать: local_campaign.py сверяет отпечаток.
# Патчи только дописывают пулы констант, поэтому оригинальные тела остаются верными.
import local_campaign as game  # путь tools добавил fix_admin.py

METHODS = ['onInventoryItemDown', 'dragItem', 'dropItemAtClosestEquipment', 'equipItem',
           'refreshAfterEquip', 'onInventoryItemUp', 'onSlotUp', 'onMechItemHitAreaUp',
           'onDragItemHitAreaUp', 'onDragMouseLeave', 'stopDraggingItem']


def game_abc(tags):
    for tag, _, data in tags:
        if tag == 82:
            at = data.index(b'\0', 4) + 1
            if 'BMScreenWorkshop' in game.parse(data[at:])[1]:
                return data, at
    raise ValueError('Не найден код мастерской')


path = Path(game.OUT_SWF)
data, at = game_abc(game.read_swf('raw_assets/bmmClientCC.swf')[2])
original = data[at:]
_, old_classes, old_bodies = game.parse(original)
version, head, tags = game.read_swf(str(path))
target, at = game_abc(tags)
abc = target[at:]
_, classes, bodies = game.parse(abc)
edits = []
for name in METHODS:
    old_start, old_end, _ = old_bodies[old_classes['BMScreenWorkshop'][name][1]]
    new_start, new_end, _ = bodies[classes['BMScreenWorkshop'][name][1]]
    if abc[new_start:new_end] != original[old_start:old_end]:
        edits.append((new_start, new_end, original[old_start:old_end]))
for first, last, body in sorted(edits, reverse=True):
    abc = abc[:first] + body + abc[last:]
game.parse(abc)
parts = [head]
for tag, whole, data in tags:
    if data is target:
        data = data[:at] + abc
        whole = struct.pack('<HI', (82 << 6) | 63, len(data)) + data
    parts.append(whole)
body = b''.join(parts)
path.write_bytes(b'CWS' + bytes([version]) + struct.pack('<I', len(body) + 8) + zlib.compress(body, 9))
print('мастерская: возвращено оригинальных методов', len(edits))
