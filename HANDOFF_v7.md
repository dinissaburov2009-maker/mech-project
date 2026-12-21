# ПРОМТ v7 — Mech Project (оригинальный Super Mechs, офлайн, полный контроль)

Это актуальный промт. `HANDOFF_v6.md` устарел (там слишком оптимистичный план), не используй его.

## Кто и что
Пользователь: **только телефон и планшет, ПК нет**. Пиши по-русски, на «ты», неформально, коротко, по одному шагу. Он быстро перегружается: когда расхождений много, давай **короткий приоритетный список** (что сломано / что не баг / что ждёт его). Не выдумывай, всё непроверенное помечай «не проверено». Экономь токены: большие файлы целиком не читай.

**Цель:** иметь у себя **оригинальный клиент Super Mechs** (не HTML-переписку), офлайн, с полным контролем кода через Claude/Gemini. Для себя и друзей, не публикуется, онлайн потом сам. Серьёзно решил идти путём SWF + Ruffle («2 дня на HTML ничего не дали»).

## Репозиторий и инструменты
`dinissaburov2009-maker/mech-project`, ветка `main`, GitHub Pages. GitHub-коннектор: `tool_search` → `mcp__github__*`.
- `search_code` НЕ работает. `get_file_contents` читает файл целиком: нельзя открывать `BMDataManager.as` (517 КБ), `BMSocketManager.as` (298 КБ), `BMLanguageManager.as` (2 МБ), `AI_*.txt` (до 15 МБ), `reports/missing_classes.md` (173 КБ). Листинг `extracted/bmmClientCC/scripts` возвращает ~700 имён, не делай его без нужды.
- Коннектор НЕ пишет в `.github/workflows/` (это пользователь создаёт руками в браузере). Песочница без сети.
- Структура: `raw_assets/` (оригинальные `bmmClientCC.swf` 6,5 МБ, `generalLibrary.swf`, `generalLibraryExt.swf`, `itemsLibrary1–3.swf`, `soundsLibrary_sound.swf`, mp3), `extracted/bmmClientCC/scripts/` (декомпилированный AS3, пакет `net/battleMechsMulti/`), `reference/original_screenshots/MANIFEST.md`, `js/ css/ index.html` (старая HTML-версия), `AI_FORMULAS_REF.txt`.

## Что уже сделано (инструменты)
- **`ruffle-test.html`** (v4, в корне): запускает SWF в Ruffle 0.8.0 (unpkg). Цветная полоса статуса (жёлтая «грузится», зелёная «тишина 20 с», красная «ошибка»), лог с таймстампами, «Копировать лог», eruda, поле FlashVars, кнопка **«Патч + запуск»** (в браузере вырезает записи SymbolClass и грузит SWF как `data`). Страница на GitHub Pages.
- **`tools/analyze_imports.py`** → `reports/missing_classes.md` (разделы: A импортируются, но нет в SWF; B без импорта и не найдены; C flash.*/fl.*/mx.* без исходника; D использование).
- **`tools/ci.sh`** — вся логика CI (редактируй её, не YAML). Делает анализ, `reports/missing_summary.md` (только A–C, читай ЕГО, а не 173 КБ), ставит FFDec 26.6.0 (`gh release download`, шаблон `ffdec_[0-9]*[0-9].zip`), печатает `reports/ffdec_help.txt`.
- **`.github/workflows/analyze.yml`** (создан пользователем): запуск вручную и автоматически при коммитах в `tools/**` и `patches/**`; ставит Java 17, выполняет `bash tools/ci.sh`, коммитит `reports/` и `out/`. **Статус: пользователя просили заменить YAML на новую версию (запуск ci.sh); он ответит «готово». Проверь `reports/ffdec_help.txt`: если там не «Error… ffdec.jar», FFDec работает.**

## Результаты проверок Ruffle (факты)
- SWF версия 50, 800×480, 30 FPS, AS3, формат CWS (zlib). Ruffle запускает его, виден экран-лого (это кадр SWF), дальше застревает.
- Единственная ошибка: `Could not resolve class AppsFlyerInterface` при построении корневого клипа. Корневой класс (id 0 в SymbolClass): **`net.battleMechsMulti.managers.BMClient`**. SymbolClass-записей 1027, DoABC-тег один (3452 КБ). Имя `AppsFlyerInterface` встречается в ABC один раз (в константах).
- Игра **не отправляет запросов** после старта: конструктор BMClient падает на первой строке.
- Предупреждения про шрифты Arial/Noto Sans безвредны.

## Главный вывод про клиент
Это **мобильное приложение Adobe AIR для Android** с нативными расширениями (ANE), а не обычный флеш. `BMClient.as` (читан целиком):
- конструктор: `this.afInterface = new AppsFlyerInterface();` (ANE AppsFlyer; тип поля `AppsFlyerInterface`, события `AppsFlyerEvent.*`, методы `registerConversionListener()`, `setCurrency("USD")`);
- `initialize()`: `flash.desktop.NativeApplication.nativeApplication` (applicationDescriptor, systemIdleMode, слушатели ACTIVATE/DEACTIVATE/EXITING/INVOKE/NETWORK_CHANGE/SUSPEND/KEY_DOWN, executeInBackground), `BMGoogleGamesManager.getInstance()`, `BMDataManager.initCrashHandling()`;
- `addedToStage()`: ANE distriqt `Application.service.setStage(stage)`, `.display.setDisplayMode(DisplayMode.IMMERSIVE)`, `.keyboard.init()`; `BMMClientFlashVars`; `GlobalAccess`;
- `ready()` (по ENTER_FRAME): `generateSingletonClassesPointers("")`, `tutorialM/loginM/remoteM.initialize()`, `BMSessionManager`, `screensM/draggingM/effectsM/soundM/keyboardM.initialize()`, затем очередь задач: `languageM.initialize`, `tooltip`, `initAndroidAppsFlyer`, `dataM.initialize`, `initAndroidPermissions` (distriqt `Permissions`), `initAndroidStoreKit` (`BMAndroidStoreKitManager`), `initAdsManager` (`BMAdsManager`); `StageText`; `libraries.uanalytics.utils.generateUUID`.
Значит нужны заглушки/патчи для: AppsFlyer, distriqt (Application, DisplayMode, Permissions), Google Games, StoreKit, реклама, и проверка, что Ruffle поддерживает `NativeApplication`/`StageText` (не проверено).

## Что известно про офлайн-логику клиента (из исходников)
- `BMRemoteManager.useSocket()` = `loginM.isConnected && !tutorialM.isTutorialActive()`; иначе почти всё локально (`*Locally`: бой, `buyItemLocally`, `buyGachaMachineLocally`, сохранение мехов, `finishBattleVSComputerLocally` для gameType не PVE/PVP).
- Бот (`BMComputerManager`) считается в клиенте (порядок: дрон → щит → топтание вплотную → выстрел → аптечка → гарпун → телепорт → рывок → прыжок → ходьба → выключение; `playDumb` для новичков).
- `BMTutorialManager`: `GAME_TYPE_TUTORIAL`/`_TUTORIAL_PVE` полностью локальные (ангар, магазин, миссии, слияние), сохранение в SharedObject (`saveGuestData`). После `TUTORIAL_LEVEL_COMPLETED` (в профиле 114) `completeLocalTutorialCheck()` идёт в `createServerGeneratedUser()` / регистрацию, это надо вырезать. `printTutorialState()` печатает шаблон локального профиля.
- Домен сервера `supermechs.com`/`game.supermechs.com` (`BMDomainResolver`).
- Не проверено: откуда `dataM.itemsDB` и полный список предметов (`BMDataManager`, `BMExternalAssetsManager`), откуда грузятся внешние `*.swf`-библиотеки, `BMLoginManager`/`BMSessionManager`.
- Фанатские данные (не открывались): `Enegg/Item-packs` (`items.json`), `ctrl-raul/supermechs-item-images`, `Enegg/supermechs` (Python). Формат другой (`phyDmg`, `eleDmg`, `range`, `weight`, `heaCap`…), нужен перевод в поля игры (`damageBase/Addon`, `rangeBase/Addon`, `costEnergy`, `HPPerBlock`…).

## План (по порядку)
1. Прочитать `reports/missing_summary.md` и `reports/ffdec_help.txt` (проверить опции FFDec: экспорт/импорт скриптов, `-importScript`, замена тегов).
2. Написать AS3-заглушки в `patches/` (простые классы вместо ANE, методы-пустышки, статические свойства по реальному использованию из раздела D отчёта) и правки `BMClient.as` (убрать/обернуть вызовы NativeApplication и ANE). Сборка SWF в Actions через FFDec → `out/patched.swf`; добавить в `ruffle-test.html` выбор `out/patched.swf`. Учти: компилятор FFDec неполный и может ломаться на декомпилированном коде (`_loc2_::versionNumber` и т.п.); править надо минимально.
3. **Главное ускорение:** запускать Ruffle без экрана прямо в Actions (puppeteer + Chromium + пакет `@ruffle-rs/ruffle`, WebGL через swiftshader; не проверено, что заработает) и коммитить лог в `reports/`, чтобы читать его самому без участия пользователя. Цикл «коммит → Actions → отчёт → правка».
4. После запуска игры: офлайн-режим (обход создания пользователя на сервере, режим TUTORIAL/гостевой профиль, источник предметов, при необходимости фанатские данные).
5. Тест на телефоне через `ruffle-test.html`.

## Запасной путь A (HTML)
Приостановлен по решению пользователя. Закрыто: шаг нижних кнопок 79,5 верный; Zoom Out 0,365 верен; пустой 4-й слот штатный. Единственный найденный баг: `js/battle.js` → `normalizeBattleMech` → у дрона `active: true`, должно быть `false`. Остальное (боковые панели, штриховка полос, пробелы у «/» в HP, таймер на старте) ждёт эталонных кадров.

## Правила работы
- Один файл за коммит. Не заливай и не меняй чужое без просьбы; тест-страницы и `tools/` можно.
- Если нужен файл от пользователя, проси прислать в чат; картинки из репо не открывай.
- Юридических оговорок не повторяй.
- Блоки «ОБНОВЛЕНИЕ» не пиши, пока не попросят.
