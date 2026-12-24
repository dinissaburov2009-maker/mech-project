"""fix_admin.py с новым меню (scripts/AdminUI.as), затем мастерская возвращается к оригиналу."""
import struct
import zlib
from pathlib import Path

src = Path('scripts/fix_admin.py').read_text(encoding='utf-8')
ui = Path('scripts/AdminUI.as').read_text(encoding='utf-8')
# put() принимает не только кнопки, но и текст.
ui = ui.replace('put(c:Sprite,', 'put(c:DisplayObject,')
# Перехват скрытых ошибок игры (scripts/AdminErrors.as).
hook_at = 'st.addChild(button);'
if ui.count(hook_at) != 1:
    raise ValueError('Не найдено место для перехвата ошибок')
ui = ui.replace(hook_at, hook_at + ' watch(); if (toast && toast.parent) st.addChild(toast);')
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
exec(compile(src, 'scripts/fix_admin.py', 'exec'), {'__name__': '__main__'})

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
