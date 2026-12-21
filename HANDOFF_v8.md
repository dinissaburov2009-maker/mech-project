# ПРОМТ v8 — Mech Project (оригинальный Super Mechs, офлайн, полный контроль)

Актуальный промт. `HANDOFF_v6.md` и `v7` устарели, читать их не нужно.

## Кто и что
Пользователь: **только телефон и планшет, ПК нет**. Пиши по-русски, на «ты», неформально, коротко, по одному шагу. Он быстро перегружается: при куче проблем давай короткий приоритетный список. Не выдумывай, непроверенное помечай «не проверено». Большие файлы целиком не читай.

**Цель:** оригинальный клиент Super Mechs (SWF + Ruffle, не HTML-переписка), офлайн, с полным контролем кода. Для себя и друзей, онлайн потом сам.

## Репозиторий
`dinissaburov2009-maker/mech-project`, `main`, GitHub Pages. GitHub-коннектор: `tool_search` → `mcp__github__*`.
- НЕ открывать целиком: `BMDataManager.as`, `BMSocketManager.as`, `BMLanguageManager.as`, `AI_*.txt`, `reports/missing_classes.md`. `search_code` не работает.
- Коннектор не пишет в `.github/workflows/`. Песочница без сети.
- Исходники AS3: `extracted/bmmClientCC/scripts/net/battleMechsMulti/`. Оригиналы SWF: `raw_assets/`.

## Как работает сборка (РАБОТАЕТ)
Коммит в `tools/**` → Actions (`analyze.yml`) → `tools/ci.sh` → коммит `reports/` и `out/` (занимает несколько минут).
- Код игры НЕ перекомпилируется. Заглушки AS3 собираются Apache Flex `mxmlc` отдельно и вшиваются DoABC-тегом перед кодом игры → `out/patched.swf`.
- `tools/build_patched.py` — основные заглушки (AppsFlyer, distriqt Application/Permissions/GoogleIdentity, flash.desktop.*, InvokeEvent), интерфейсы из пула констант ABC (`пакет:Интерфейс`), вшивание.
- `tools/stubs_more.py` — выполняет build_patched.py и добавляет: автозаглушки всех остальных distriqt/kin (константы и методы из исходников), `flash.filesystem.File/FileMode/FileStream`, Device, SoftKeyboard. `ci.sh` запускает именно его.
- Отчёты: `reports/build_patched.txt` (ошибки компилятора и `exit=`), `reports/stub_usage.txt` (что игра вызывает у заглушек).
- **Тест:** https://dinissaburov2009-maker.github.io/mech-project/patched.html → «Запустить SWF» → «Копировать лог». Берёт свежий SWF из raw.githubusercontent, ресурсы из `raw_assets/`, одинаковые строки лога не больше 2 раз.
- Pages сам не пересобирается после коммитов Actions (только после обычных коммитов).

## Где сейчас (21.12.2026)
Проверено на телефоне: игра проходит конструктор, addedToStage, ready, грузит **все библиотеки** (general, items1–3, sounds), поднимает языки, DataManager, экраны, начинает логин.

Ошибки последнего проверенного лога: `Core` не определён (BMDataManager.initialize), `InAppBillingEvent`, `IronSource`, `flash.filesystem.File` (loadGeneralLibraryExtension).
Под них залит `stubs_more.py`. **Сборка с ним ещё НЕ проверена** (ни компиляция, ни запуск). Первым делом открой `reports/build_patched.txt`: должны быть строки «автозаглушка …», «классов:» заметно больше 20 и `exit=0`.

## Дальше по порядку
1. Убедиться, что сборка прошла, получить от пользователя новый лог, чинить оставшиеся ошибки заглушек.
2. **Офлайн.** Клиент делает `authenticate` на `https://supermechs.com/services/amfphp/gateway.php`, ответа нет → screenLostConnection, а кнопка там падает (`BMScreensManager.resetClient`, #1009). Нужно вести в гостевой режим: `BMScreenWelcomeBackground.playingAsGuest()` → `dataM.initializeLocalMode()` → `proceedToGuestMode()` (файл читается целиком нормально). Изучить `BMLoginManager.startLoginFlow`: когда показывается экран «новый/существующий игрок». Код игры пока не правили; если без правки не обойтись, нужен патч ABC или FFDec (стоит в Actions, `-replace`/`-importScript`, не проверено).
3. Обход регистрации после туториала: `completeLocalTutorialCheck()` → `createServerGeneratedUser()` (BMTutorialManager) вырезать.
4. Проверить источник предметов (`dataM.itemsDB`); при нехватке — фанатские данные `Enegg/Item-packs` (формат другой).
5. Идея для ускорения (не делали): запускать Ruffle без экрана в Actions (puppeteer + Chromium) и читать лог самому.

## Известное про офлайн-логику
- `BMRemoteManager.useSocket()` = `loginM.isConnected && !tutorialM.isTutorialActive()`, иначе почти всё считается локально (бой, покупки, гача, сохранение мехов).
- Бот (`BMComputerManager`) считается в клиенте. Туториал полностью локальный, сохранение в SharedObject (`saveGuestData`).

## Правила работы
- Один файл за коммит. Чужое без просьбы не менять; тест-страницы и `tools/` можно.
- Нужен файл от пользователя — проси прислать в чат.
- Юридических оговорок не повторяй.
