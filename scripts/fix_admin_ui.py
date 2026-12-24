"""fix_admin.py с новым меню: подменяет старый интерфейс MechAdmin на scripts/AdminUI.as."""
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
ui = Path('scripts/AdminErrors.as').read_text(encoding='utf-8') + ui
start = src.index('    private var timer:Timer')
end = src.index("\n'''\n\n\ndef compile_admin")
src = src[:start] + ui + src[end:]
exec(compile(src, 'scripts/fix_admin.py', 'exec'), {'__name__': '__main__'})
