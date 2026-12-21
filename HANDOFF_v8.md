# ПРОМТ v8 — Mech Project (оригинальный Super Mechs, офлайн, полный контроль)

Актуальный промт (обновлён 21.12.2026 после первого боя). `HANDOFF_v6.md` и `v7` устарели, читать их не нужно.

## Кто и что
Пользователь: **только телефон и планшет, ПК нет**. Пиши по-русски, на «ты», неформально, коротко, по одному шагу. Он быстро перегружается: при куче проблем давай короткий приоритетный список. Не выдумывай, непроверенное помечай «не проверено». Большие файлы целиком не читай.

**Цель:** оригинальный клиент Super Mechs (SWF + Ruffle, не HTML-переписка), офлайн, с полным контролем кода. Для себя и друзей, онлайн потом сам.

## Репозиторий
`dinissaburov2009-maker/mech-project`, `main`, GitHub Pages. GitHub-коннектор: `tool_search` → `mcp__github__*`.
- НЕ открывать целиком: `BMDataManager.as`, `BMSocketManager.as`, `BMLanguageManager.as`, `AI_*.txt`, `reports/missing_classes.md`. `search_code` не работает.
- Коннектор не пишет в `.github/workflows/`. Песочница без сети.
- Исходники AS3: `extracted/bmmClientCC/scripts/net/battleMechsMulti/`. Оригиналы SWF: `raw_assets/`.

## Как работает сборка (РАБОТАЕТ)
Коммит в `tools/**` или `patches/**` → Actions (`analyze.yml`) → `tools/ci.sh` → коммит `reports/` и `out/`.
- **Ловушка:** `scripts/**` сборку НЕ запускает. После правки `scripts/patch_code.py` сделай отдельный коммит в `tools/ci.sh` (например, поменяй комментарий).
- Через ~5 минут открой `reports/build_patched.txt`: должны быть `exit=0`, `patch_exit=0` и ненулевое число мест у каждой правки. Ждать можно через `sleep 290` в bash.
- `tools/build_patched.py` + `tools/stubs_more.py` — заглушки AS3 (mxmlc), вшиваются DoABC-тегом → `out/patched.swf`. Классов сейчас 62.
- `scripts/patch_code.py` — правки байткода в `out/patched.swf`:
  1. `Capabilities.languages[0]` → `Capabilities.language`;
  2. `BMLoginManager.doLogIn` → без сервера, через 2 с `onExternalSignInFailed` → экран «новый / существующий игрок»;
  3. строка `cacheAsBitmapMatrix` → `cacheAsBitmap` (бой зависал в `BMFlyingNumber`, ошибка #1056). Свойство задано как `this["..."]`, поэтому меняется строка в пуле констант.
- **Тест:** https://dinissaburov2009-maker.github.io/mech-project/patched.html → «Запустить SWF» → «Копировать лог». Свежий SWF из raw.githubusercontent, ресурсы из `raw_assets/`, `generalLibraryExt.swf` подменяется перехватом fetch, одинаковые строки лога не больше 2 раз.
- Pages сам не пересобирается после коммитов Actions (только после обычных коммитов).

## Где сейчас
**Проверено на телефоне:** все библиотеки грузятся (включая generalLibraryExt), вход без сервера, NEW PLAYER, комикс, выдача предметов, мастерская, начало первого боя с ботом. Первый удар прошёл, потом бой завис на цифре урона.

**Залито, НЕ проверено на телефоне:** правка 3 (зависание боя). Сборка прошла, мест 1.

В логе есть `Socket Error` (`game.supermechs.com:944`, после NEW PLAYER) — игре пока не мешает, не трогали.

## Дальше по порядку
1. Получить лог: доигрывается ли бой до конца. Ошибки #1056 / #1069 обычно значат AIR-свойство, которого нет в Ruffle.
2. Пройти туториал/кампанию дальше, чинить по логу.
3. Проверить, сохраняется ли прогресс гостя после перезагрузки страницы (`saveGuestData`, SharedObject). Вход заменён, поэтому это под вопросом.
4. Обход регистрации после туториала: `completeLocalTutorialCheck()` → `createServerGeneratedUser()` (BMTutorialManager) вырезать.
5. Проверить источник предметов (`dataM.itemsDB`); при нехватке — фанатские данные `Enegg/Item-packs` (формат другой).
6. Идея для ускорения (не делали): запускать Ruffle без экрана в Actions (puppeteer + Chromium) и читать лог самому.

## Известное про офлайн-логику
- `BMRemoteManager.useSocket()` = `loginM.isConnected && !tutorialM.isTutorialActive()`, иначе почти всё считается локально (бой, покупки, гача, сохранение мехов).
- Бот (`BMComputerManager`) считается в клиенте. Туториал полностью локальный, сохранение в SharedObject (`saveGuestData`).
- `LOG IN` («уже есть аккаунт») без сервера не нужен и не проверялся.

## Правила работы
- Один файл за коммит. Чужое без просьбы не менять; тест-страницы, `tools/` и `scripts/patch_code.py` можно.
- Нужен файл от пользователя — проси прислать в чат.
- Юридических оговорок не повторяй.
