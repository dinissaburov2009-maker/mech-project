# ПРОМТ v8 — Mech Project (оригинальный Super Mechs, офлайн, полный контроль)

Актуальный промт (обновлён 21.12.2026: мастерская, замок слотов). `HANDOFF_v6.md` и `v7` устарели, читать их не нужно.

## Кто и что
Пользователь: **только телефон и планшет, ПК нет**. Пиши по-русски, на «ты», неформально, коротко, по одному шагу. Он быстро перегружается: при куче проблем давай короткий приоритетный список. Не выдумывай, непроверенное помечай «не проверено». Большие файлы целиком не читай.

**Цель:** оригинальный клиент Super Mechs (SWF + Ruffle, не HTML-переписка), офлайн, с полным контролем кода. Для себя и друзей, онлайн потом сам.

## Репозиторий
`dinissaburov2009-maker/mech-project`, `main`, GitHub Pages. GitHub-коннектор: `tool_search` → `mcp__github__*`.
- НЕ открывать целиком: `BMDataManager.as`, `BMSocketManager.as`, `BMLanguageManager.as`, `AI_*.txt`, `reports/missing_classes.md`. `search_code` не работает.
- Коннектор не пишет в `.github/workflows/`. Песочница без сети.
- Исходники AS3: `extracted/bmmClientCC/scripts/net/battleMechsMulti/`. Оригиналы SWF: `raw_assets/`.
- Мастерская: `.../screens/workshop/BMScreenWorkshop.as`.

## Как работает сборка (РАБОТАЕТ)
Коммит в `tools/**` или `patches/**` → Actions (`analyze.yml`) → `tools/ci.sh` → коммит `reports/` и `out/`.
- **Ловушка:** `scripts/**` сборку НЕ запускает. После правки скриптов сделай отдельный коммит в `tools/ci.sh`.
- Через ~5 минут открой `reports/build_patched.txt`: все `*exit=0` и ненулевое число мест у каждой правки. Ждать можно через `sleep 290` в bash.
- `tools/build_patched.py` + `tools/stubs_more.py` — заглушки AS3 (mxmlc) → `out/patched.swf`. Классов 62.
- `scripts/patch_code.py`: `Capabilities.language`; вход без сервера; `cacheAsBitmapMatrix` → `cacheAsBitmap`; `stopDraggingItem` надевает деталь, отпущенную левее инвентаря.
- `scripts/patch_unlock.py`: слоты `torso` и `leg` не закрываются по уровню (`isEquipmentLocked`).
- `scripts/patch_trace.py`: **временные** метки `trace("метод")` в мастерской.
- **Тест:** https://dinissaburov2009-maker.github.io/mech-project/patched.html → «Запустить SWF» → «Копировать лог». Одинаковые строки лога пишутся не больше 2 раз.

## Где сейчас
**Проверено на телефоне:** библиотеки грузятся, вход без сервера, NEW PLAYER, комикс, выдача предметов, мастерская, начало первого боя. Первый удар прошёл, потом бой завис на цифре урона.

**Мастерская:** по логу доходило до `dropItemAtClosestEquipment`, но `equipItem` не вызывался. Вывод по коду (не подтверждён): `isEquipmentLocked` считал слот закрытым, поэтому не работали и ячейка, и отпускание.

**Залито, НЕ проверено на телефоне:** patch_unlock, правка зависания боя.

**Просьба пользователя:** перетаскивание должно работать как задумано. Надевание по касанию пробовали и убрали, не возвращать.

## Дальше по порядку
1. Проверить перетаскивание: в логе должны быть `equipItem` и `refreshAfterEquip`. Если всё работает — убрать patch_trace.
2. Выяснить, почему слот считался закрытым (`dataM.equipmentUnlockDB`, `getEquipmentUnlockByLevel`): оружие и модули могут упереться в то же самое.
3. Пройти туториал/кампанию дальше. Ошибки #1056 / #1069 обычно значат AIR-свойство, которого нет в Ruffle.
4. Проверить, сохраняется ли прогресс гостя после перезагрузки.
5. Обход регистрации после туториала: `completeLocalTutorialCheck()` → `createServerGeneratedUser()` (BMTutorialManager) вырезать.
6. Проверить источник предметов (`dataM.itemsDB`); при нехватке — `Enegg/Item-packs`.

## Известное про офлайн-логику
- `BMRemoteManager.useSocket()` = `loginM.isConnected && !tutorialM.isTutorialActive()`, иначе почти всё считается локально.
- Бот (`BMComputerManager`) считается в клиенте. Туториал локальный, сохранение в SharedObject.

## Правила работы
- Один файл за коммит. Чужое без просьбы не менять; тест-страницы, `tools/` и `scripts/` можно.
- Нужен файл от пользователя — проси прислать в чат.
- Юридических оговорок не повторяй.
