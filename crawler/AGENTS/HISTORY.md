# History

Newest first. Each entry is at most five lines using the format defined in `AGENTS.md`.

## 2026-11-26 · Перевод: оборванный ответ роутера читается как «недоступен»
- What: клиент роутера ловит ответ, оборванный посередине, сброс соединения и таймаут при чтении и сообщает «model router is unavailable: …». 191 тест.
- Why: парная правка к конвейеру, где такой обрыв уронил прогон подготовки. В краулере задание перевода закрывалось и раньше, но с сырым текстом исключения.
- Files: crawler/collector/services/model_router.py, tests/test_model_router.py

## 2026-11-26 · Перевод: коды отказа роутера и токен проекта
- What: `model_router.py` читает код ошибки роутера из конверта HTTP и из текста ошибки MCP. Отказ проекту и занятый общий сервер показаны на странице новости по-русски, с кодом и ответом роутера. Убраны `app_url`/`app_name` и настройки `POSINUS_APP_*`. 187 тестов.
- Why: model-router-mcp с 18:18 UTC принимает только токен проекта и отдаёт только выданные модели. Раньше любой отказ выглядел как «model router returned HTTP N». Парная правка описана в HISTORY конвейера.
- Files: crawler/collector/services/{model_router.py,translation.py}, posinus_crawler/settings.py, .env.example, deploy/crawler.env.example, tests/test_model_router.py, AGENTS/SPEC.md
- Next: владелец кладёт токен проекта в `/etc/posinus/crawler.env` и просит выдать `deepseek` / `deepseek-v4-pro`; проверить кнопкой «Перевести».

## 2026-11-09 · Автопауза не трогает источники с большим числом отобранных
- What: источник, давший за 30 дней 15 и больше отобранных новостей, не ставится на паузу по доле и по этому же числу выходит из пробного режима (`LOW_YIELD_KEEP_POSITIVES`). 181 тест.
- Why: 22 октября Guardian ушёл на паузу с 1,98% при пороге 2%, хотя давал ~67 отобранных в месяц, больше всех. Приток в очередь упал с 15–20 до ~11 в день при 8 слотах.
- Files: crawler/collector/services/maintenance.py, tests/test_maintenance.py, AGENTS/SPEC.md, README.md
- Next: выкатить, возобновить Guardian (источник 164), через сутки проверить, что он active и приток вырос.

## 2026-11-08 · Кнопка «Снять новость» на вкладке «Вышло»
- What: кнопка с подтверждением у каждой новости, которая ещё где-то видна. Веб кладёт `takedown-<id>.json` (оператор, «решение редактора»), сам ничего не удаляет. Снятые площадки зачёркнуты, пометки «снята» / «снята не везде», отказ показан как «не снят, удалите вручную». Снятый пост не считается сбоем на «Площадках». 179 тестов.
- Why: просьба владельца. Снимает конвейер, его `takedown.py` описан в HISTORY конвейера.
- Files: crawler/collector/{views.py,urls.py,services/broadcast.py,services/pipeline_mailbox.py}, templates/collector/{broadcast,news_detail}.html, tests/test_broadcast.py
- Next: работает после `pipeline/deploy/install.sh`.

## 2026-10-19 · Слот «Картины дня»: одно главное событие, миграция 0020
- What: миграция `0020` меняет задачу слота `day`: модель выбирает одно главное событие дня, картинка и плашка (дата • событие) строятся только на нём; «сюрприз» убран; описание по-прежнему называет и остальные события. Обновляется только слот с текстом из `0016`. 176 тестов.
- Why: картинка была перегружена событиями и деталями, просьба владельца. Парная правка запасного шаблона — в HISTORY конвейера.
- Files: crawler/collector/migrations/0020_daypicslot_one_main_event.py, tests/test_daypic_page.py
- Next: владелец запускает `update-ubuntu.sh`, смотреть ближайший выпуск.

## 2026-09-24 · «Эфир» показывает повторы
- What: список «Повторы» (новость, оригинал, причина) и метка «повтор» в потоке для статуса `duplicate`, который ставит препаратор конвейера. 176 тестов.
- Why: решение о повторе принимает модель; ошибку надо видеть. Парная правка — в HISTORY конвейера.
- Files: crawler/collector/services/broadcast.py, collector/services/stages.py, templates/collector/broadcast.html, tests/test_broadcast.py
- Next: перезапуск веба через `update-ubuntu.sh`.

## 2026-09-24 · Разбор robots.txt по RFC 9309 и новые российские источники
- What: свой парсер robots.txt вместо `urllib.robotparser`, кэш хранит правила хоста, а не вердикт; команда `importsources` добавляет источники через `SourceForm`, список `sources/ru-2026-09-24.json` на 11 сайтов. 175 тестов.
- Why: `Disallow: /?` читался как запрет всего сайта (vokrugsveta.ru падал на каждом прогоне), русскоязычная доля сбора упала с ~80% до ~4%; старые паузы владелец размораживать не велел.
- Files: crawler/collector/services/fetch.py, collector/management/commands/importsources.py, sources/ru-2026-09-24.json, tests/test_robots.py, tests/test_importsources.py, AGENTS/SPEC.md
- Next: владелец запускает `update-ubuntu.sh` и `importsources`; через неделю смотреть долю русскоязычного и выход по квоте.

## 2026-09-24 · Надбавка к силе для новостей про Россию, миграция 0019
- What: `exchange_publication_order` даёт +1 к силе (не больше 10) при pride_russia ≥ 5 и отдаёт столбец `pride_russia`; `broadcast.strength` и очередь «Эфира» повторяют надбавку и суточную квоту публикатора. 165 тестов.
- Why: новости про Россию стояли ниже всех и протухали; парная квота конвейера — в его HISTORY.
- Files: crawler/collector/migrations/0019_publication_order_russia.py, collector/services/broadcast.py, tests/test_broadcast.py, AGENTS/SPEC.md; docs/contracts/database-contract.md
- Next: владелец запускает `update-ubuntu.sh`; новые российские источники.

## 2026-09-18 · Слот «Картины дня» переведён с codex-oauth на OpenRouter
- What: миграция `0018` переводит слоты с провайдером `codex-oauth` на `openrouter`: чат-модель — на её OpenRouter-идентификатор (`gpt-5.6-sol` → `openai/gpt-5.6-sol`, `gpt-5.5` → `openai/gpt-5.5`, …), картинка — на `openai/gpt-image-2.5-sunburst`; обратная миграция возвращает. Подсказки формы и текст страницы называют openrouter. 163 теста.
- Why: провайдер `codex-oauth` в роутере выключен, слот оставался без промпта и картинки. Парная правка конвейера — в его HISTORY.
- Files: crawler/collector/migrations/0018_daypicslot_openrouter.py, collector/forms.py, collector/models.py, templates/collector/daypic.html, tests/test_daypic_page.py
- Next: проверить выпуск «Картины дня» 19 сентября. Хвост: владелец прогнал `update-ubuntu.sh` в 21:42 UTC — миграция `0018` записана, веб перезапущен, LIVE at `4b7f0f8`.

## 2026-08-26 · Перевод новостей называет роутеру приложение
- What: `call_chat` передаёт `app_url`/`app_name` (настройки `POSINUS_APP_URL`/`POSINUS_APP_NAME`, по умолчанию `https://dzen.ru/posinus` и `Positive news`); пустое значение убирает поле из запроса. 163 теста.
- Why: роутер с 26 августа принимает идентичность приложения и передаёт её провайдерам. Идентичность одна на весь posinus, процессы различает `external_user_id`; значения выбрал владелец.
- Files: crawler/collector/services/{model_router,translation}.py, posinus_crawler/settings.py, .env.example, deploy/crawler.env.example, tests/test_news_actions.py, AGENTS/SPEC.md; парная правка в pipeline — см. его HISTORY.
- Next: перезапустить posinus-web, чтобы переводы пошли с идентичностью.
- Хвост: веб перезапущен дважды — после выката и после смены адреса на `https://wildcar.org` (решение владельца тем же вечером; заменён везде, кроме журналов HISTORY).

## 2026-08-26 · Экран «Отбор» показывает черновик; воркер наконец на свежем коде
- What: после «Посчитать» поля формы и скрытая копия для «Применить» рисуются из черновика оператора; снятое условие остаётся пустым полем, а не возвращается при применении. 163 теста. Заодно /opt/posinus дотянут до HEAD обычным git pull (стоял на 0301028 с оборвавшегося обновления 16 августа), веб и воркер перезапущены 18:56 UTC — фиксы голодной очереди 94a84a4 наконец живые.
- Why: владелец не смог применить калибровку под glm — «Посчитать возвращает цифры на предыдущие»: расчёт работал, а форма перерисовывалась из действующего профиля, и черновик терялся.
- Files: crawler/collector/views.py, crawler/templates/collector/selection.html, crawler/tests/test_selection.py
- Next: профиль r5 (позитивность 7, яркие оси 7) применяет владелец через экран — запись профиля политика доступа агенту запрещает любым путём.

## 2026-08-16 · Новости перестали выходить: пустая воронка, голодная очередь, порог отбора вернулся к 8
- What: разобран простой в 38 часов (последний пост 15 августа 09:15 МСК). Профиль отбора переведён в редакцию 4 — `highlight_min` 8 по всем семи осям (решение владельца), полный пересчёт исправил 174 вердикта, 8 свежих новостей встали в очередь, публикатор снова видит подготовленное. В коде: обход активного источника ограничен 1500 страницами и 20 минутами (длина лизы), прогон освобождает лизу даже когда свою строку записать не смог, порог низкой ценности стал равен 40% доли отбора по корпусу с потолком в прежние 2%. 161 тест.
- Why: канал с 26 июля публиковал 178 новостей против 100 отобранных и жил запасом, который кончился 14 августа; редакция 3 от 11 августа уронила отбор с 4.51% до 1.60%, и пополнять запас стало нечем. Одновременно единственный рабочий терял сутки на отдельных сайтах (АСИ 236 минут, 9195 страниц, 0 сохранено), пока все 56 активных источников ждали очереди по 26–45 часов. Плоские 2% автопаузы молча предполагали профиль, пропускавший 4.5%, и после ужесточения сняли восемь самых урожайных источников за четыре ночи.
- Files: crawler/collector/services/{crawler,maintenance}.py, crawler/tests/{test_worker,test_maintenance}.py, crawler/AGENTS/SPEC.md
- Prod: профиль r4 и пересчёт применены на проде 2026-08-16 21:20–21:25 UTC. Код `94a84a4` НЕ выкачен: `update-ubuntu.sh` отклонён политикой доступа агента, выкат за владельцем.
- Next: выкатить `94a84a4`; поднять `PREPARER_MAX_TOKENS` с 4000 до 8000 (четыре из пяти подготовок 16 августа упали на лимите); закрыть осиротевшие строки `running` у источников 306, 11, 326, 324, 323.
- Хвост: `PREPARER_MAX_TOKENS=8000` владелец поднял. Осиротевшие прогоны закрыты — 76 строк `running` возрастом от 4 до 768 часов, все с нулём страниц, переведены в `failed` с пометкой о причине; открытым остался один живой прогон. Проверено заранее, что закрытие не переводит ни один пробный источник в автопаузу (правило требует 10 прогонов, ни один не добирает даже с добавкой). Гипотеза про застрявшее расписание подтвердилась ровно на одном источнике: у Upworthy (18) `next_run_at` стоял на 14 августа, из-за чего он вечно оказывался головой очереди и накопил пять открытых прогонов, два из них с 29 июля; расписание сдвинуто вперёд, лиза не тронута. У остальных 71 строки расписание давно ушло вперёд само — очередь голодала из-за длины прогонов, а не из-за них.
- Хвост 2: выкат `94a84a4` НЕ состоялся, хотя владелец его запускал. `/opt/posinus` остался на `0301028`, отставание 4 коммита, ни `ACTIVE_TIME_BUDGET`, ни `low_yield_threshold` в выкаченных файлах нет. `origin/main` при этом дотянут до `bd1487d`, рабочее дерево чистое, локальных коммитов сверх origin нет, а бэкапа `pre-update-20260816*` не появилось — значит `update-ubuntu.sh` оборвался между `git fetch` и снятием бэкапа, где стоит только сторож `lsof`. Правдоподобно, что четырёхчасовой прогон Upworthy не дал воркеру отпустить базу вовремя: ровно то, что чинит бюджет обхода из этого же коммита.

## 2026-08-11 · Страницы-рубрикаторы больше не статьи; порог отбора вернулся к 9
- What: `url_matches` отбрасывает кандидатов, у которых сегмент пути называет список (category/categorias/tag/archive/author/faces/page и т.п., целыми сегментами — `LISTING_PATH_SEGMENTS`). На проде: четыре рубрикатора Boa Notícia (9147, 9148, 9149, 9151) сняты с очереди (`dropped_at` в плане + корректирующие `not_positive` от `operator:wildcar`), публикации на время решения стояли на паузе стоп-краном, профиль отбора поднят до редакции 3 — все семь `highlight_min` снова 9 (владелец, без пересчёта уже оценённых). 155 тестов.
- Why: страница-рубрикатор показывает свежие анонсы и сегодняшнюю дату, проходит фильтр «только сегодняшнее», trafilatura вытаскивает склейку тизеров, оценщик честно ставит позитивность 9 и вдохновение 8 (в комментарии сам называет её «страницей», но комментарий в отборе не участвует), а порог редакции 2 (сильная сторона от 8) её пропускает. Так вышли в эфир 8109 (рубрика ScienceDaily), 8298 (теги NC Health News), 8690/8710 (профили «Моей Планеты»).
- Files: crawler/collector/services/fetch.py, crawler/tests/test_fetch.py, crawler/AGENTS/SPEC.md
- Prod: LIVE at `0301028` (2026-08-11 15:19 UTC, `update-ubuntu.sh`, бэкап `pre-update-20260811T151939Z.sqlite3`); редакция 3 профиля в базе, снятые новости пропали из `exchange_publication_order` для публикатора (`dropped_at` непустой).
- Next: понаблюдать, не отбрасывает ли сегментный фильтр настоящие статьи у действующих источников (список легко расширить или сузить).

## 2026-08-11 · Чёрный список доменов-источников; Shotam заблокирован и вычищен
- What: таблица `banned_source_domains` (миграция `0017`, сид `shotam.info`) с триггерами БД, отклоняющими INSERT/UPDATE `sources` с забаненным доменом; бан проверяют форма источника, дискавери и возобновление. На проде источник 308 (Shotam) удалён каскадом, его 8 новостей затёрты (`[removed]`, `purged_at`), вердикт 8949 исправлен событием `not_positive` (`operator:wildcar`). 153 теста.
- Why: украинский сайт «ШоТам» попал в источники пакетным скриптом 2026-08-03 в обход формы, и его новость о боевых дронах для армии США прошла отбор (позитивность 8, негативность и конфликтность 0, uniqueness 8 при пороге highlight 8 после ревизии 2) и вышла на все четыре площадки. Бан обязан держаться и против скрипта — отсюда триггеры в самой базе.
- Files: crawler/collector/{models.py,forms.py,views.py,migrations/0017_banned_source_domain.py,services/maintenance.py}, crawler/tests/test_maintenance.py, crawler/AGENTS/SPEC.md
- Prod: LIVE at `83b2bb7` (2026-08-11 14:49 UTC, `update-ubuntu.sh` со второй попытки — первый прогон застал preparer в базе; бэкап `pre-update-20260811T144945Z.sqlite3`). Триггер проверен боевым INSERT — отказ; страница wildcar.org/news/8949/ снята (см. HISTORY конвейера).
- Next: решение владельца — снимать ли посты 8949 в Telegram/VK/wildcar.ru; посмотреть, не стоит ли вернуть порог highlight_min с 8 на 9 или добавить верхнюю границу негативности/конфликтности в профиль отбора.

## 2026-08-09 · Обновление гасит и таймеры: «запусти второй раз» больше не нужно
- What: `update-ubuntu.sh` собирает триггеры зарегистрированных сервисов из `TriggeredBy` (таймеры и `.path`-юниты), гасит их ПЕРЕД сервисами и поднимает ПОСЛЕ них; флаг отката поднят до первой остановки, чтобы обрыв между двумя остановками не оставил таймеры лежать. Сообщение сторожа `lsof` теперь называет и второй случай — прогон, начавшийся раньше обновления.
- Why: скрипт останавливал сервисы, но их таймеры оставались взведёнными, и за полторы минуты обновления таймер конвейера успевал выстрелить: оценщик открывал базу краулера, сторож `lsof` честно отменял всё обновление. 9 августа так упали два прогона из пяти, оба секунда в секунду со стартом `posinus-evaluator` (18:01:21 и 18:23:04); окно «остановились — проверили — откатились» составляло семь секунд.
- Files: crawler/scripts/update-ubuntu.sh, docs/deployment.md
- Prod: LIVE at `29de30a`. Диагноз подтверждён управляемым воспроизведением (оценщик, запущенный посреди деплоя, дал ровно ту ошибку и откат), исправление — по журналу: 18:40:02 таймеры и `.path` остановлены раньше веба, 18:40:28 подняты после него, окно 26 секунд без единого взведённого триггера.
- Next: — (сторож остаётся на месте: ручной `systemctl start` посреди обновления он по-прежнему поймает, и правильно).

## 2026-08-09 · Слот «Картины дня» получил уровень рассуждений и поиск в интернете
- What: `DaypicSlot` вырос на два поля — `chat_reasoning_effort` и `chat_web_search` (миграция `0015`, поле и галочка на странице «Картина дня», копируются в новый слот); та же миграция переводит слот `day` на codex-oauth `gpt-5.5`/medium с поиском и обновляет промпты (искать день в вебе с приоритетом российских праздников, спрятать в кадре весёлый визуальный сюрприз). 148 тестов краулера.
- Why: просьба владельца — картинка дня должна знать реальные события сегодняшнего числа; настройку исполняет конвейер, поэтому она живёт здесь, как и пороги отбора.
- Files: crawler/collector/{models.py,forms.py,views.py,migrations/0015_daypicslot_web_search.py}, crawler/templates/collector/daypic.html, crawler/tests/test_daypic_page.py, crawler/AGENTS/SPEC.md
- Prod: LIVE at `d335c2c` (2026-08-09 18:03 UTC, `update-ubuntu.sh`, бэкап `pre-update-20260809T180343Z.sqlite3`); миграция `0015` применена, слот в базе прода читается конвейером.
- Next: — (живая проверка вызова прошла со стороны конвейера, см. его HISTORY).
- Хвост: миграция `0016` просит начинать плашку внизу картинки с даты («9 августа • …»), LIVE at `e5f8410`. Обе миграции правят промпт только если он совпадает с прежним сидом — правка оператора всегда сильнее.

## 2026-08-07 · The crawl queue learns priorities; the news flow returns
- What: actives lease before probation (probation keeps every fifth turn), probation runs capped at 40 fetched pages / 10 minutes, daily pass auto-pauses fruitless probation (≥10 runs, ≥150 fetched, 0 saved), blocklist gains reference/commerce/web-infrastructure domains, and `pauseblockedsources` retired 16 blocklisted probation sources on prod. 146 tests pass.
- Why: since Aug 3 the oldest-due-first queue fed the worker only giant probation sites (good.is: 5.4 h, 9809 pages, 0 saved — the 20-article cap counts *saved*), all 65 actives sat due for 4 days, collection stopped and the last issue went out Aug 6 23:45 MSK.
- Files: crawler/collector/services/{crawler,maintenance}.py, crawler/collector/management/commands/pauseblockedsources.py, crawler/tests/{test_worker,test_maintenance}.py, crawler/AGENTS/SPEC.md
- Prod: LIVE at `942c1f6` (2026-08-07 19:52 UTC, `update-ubuntu.sh`); first post-deploy lease went to the oldest-due active source.
- Next: watch the evaluator/preparer refill and the 09:00 MSK slot go out; consider retiring the never-run Aug 3 megasite discoveries early if they burn their budgets for nothing.

## 2026-08-03 · «Эфир» forecasts on the publisher's slot grid
- What: `_next_slots` reads the `slots` entry the publisher now records in its run config («09:00,… Europe/Moscow») and puts each queued item on its own future slot — served and missed slots skipped, the currently open one shows «now»; the interval+window forecast stays as the fallback for older config rows. The queue header names the grid instead of the interval. 1 test added, 140 pass.
- Why: the publisher's pacing moved from «not more often than N minutes» to fixed issue times (owner's call; the pipeline HISTORY entry of the same date), and the screen must promise the minutes the machine will actually hit.
- Files: crawler/collector/services/broadcast.py, crawler/templates/collector/broadcast.html, crawler/tests/test_broadcast.py
- Next: —

## 2026-07-29 · The daily picture grows a second orientation and a caption
- What: migration `0013` — `image_size_wide` on `exchange_daypic_slot` (vertical goes to telegram, horizontal to the sites and VK) and a refresh of the unedited 0012 seed texts: the prompt no longer fixes the orientation and the system prompt now asks for a description of the day too (the pipeline requests JSON {prompt, description}). The page edits both sizes, the styles label says «случайно, без повторов в течение месяца», the gallery shows the caption and links the horizontal file, `wildcar_org` joins the platform titles. 138 tests pass.
- Why: owner's call — one picture cannot serve telegram and the sites at once, and a picture without «какие сегодня праздники» under it says nothing.
- Files: crawler/collector/{models,forms}.py, crawler/collector/migrations/0013_daypicslot_image_size_wide.py, crawler/collector/services/daypic.py, crawler/templates/collector/daypic.html, crawler/tests/test_daypic_page.py, docs/contracts/database-contract.md, crawler/AGENTS/SPEC.md
- Prod: LIVE at `46be072` (2026-07-29 22:09 UTC, `update-ubuntu.sh`); migration `0013` applied, the unedited day-slot seed texts refreshed, web and worker active.
- Next: —

## 2026-07-29 · A page for the daily picture
- What: «Картина дня» in the nav — migration `0012` adds `exchange_daypic_slot` (the eighth readable object of the contract) seeded with the `day` slot switched off, prompts and 31 styles ported from ort_bot. The page edits each slot (prompt pair, styles by day of month, HH:MM local time, caption, model hints), adds a new slot by key («картина вечера» is a row, not code), shows the gallery of past issues from the pipeline DB with per-platform links, serves the picture bytes login-checked from `POSINUS_DAYPIC_DIR`, and «Прогнать сейчас» drops `run-daypic` into the mailbox. 9 tests added, 138 pass.
- Why: owner's call — the ort_bot «картинка дня» becomes a pipeline service, and its prompt/model/styles must be editable on the site rather than by deploy; settings live on this side for the same reason the selection thresholds do.
- Files: crawler/collector/{models,views,urls,forms}.py, crawler/collector/migrations/0012_daypicslot.py, crawler/collector/services/{daypic,pipeline_mailbox}.py, crawler/templates/{base.html,collector/daypic.html}, crawler/posinus_crawler/settings.py, crawler/tests/test_daypic_page.py, docs/contracts/database-contract.md, crawler/AGENTS/SPEC.md
- Prod: LIVE at `a7352b5` (2026-07-29 21:42 UTC, `update-ubuntu.sh`, backup `pre-update-20260729T214158Z.sqlite3`); migration `0012` applied, web/worker active, `/daypic/` 302→login.
- Next: the operator fills in and enables the `day` slot once the owner installs the pipeline units.

## 2026-07-26 · The rubric of a news item, through the contract
- What: `exchange_topic` (ten rubrics plus the non-assignable placeholder) and `exchange_news_topic` (one row per news item) in migration `0011`; the whole already-evaluated corpus gets the placeholder. The flow gained a «Тема» column and filter, the card names the rubric, «Состав ленты» now shows rubric shares next to source shares, and run counters read in Russian instead of `prepared 3`. 6 tests added, 127 pass.
- Why: the twenty axes give a ninth rescued dog the same nine they gave the first — monotony is invisible until the subscriber count notices. The owner chose the honest path over a field in the preparer's prompt, so the rubric covers the whole corpus and not only what went out, and chose the placeholder over re-running the model on candidates whose text tonight's purge blanks anyway.
- Files: crawler/collector/{models,views}.py, crawler/collector/migrations/0011_news_topic.py, crawler/collector/services/{console,pipeline_status,broadcast}.py, crawler/templates/collector/{news_list,news_detail,dashboard}.html, crawler/tests/test_topics.py, docs/contracts/database-contract.md, crawler/AGENTS/SPEC.md
- Next: deploy and watch the first evaluator runs — how often the model's rubric misses the list («без темы» in the run counters).

## 2026-07-26 · The rejected-news purge actually runs now
- What: `runworker`'s daily pass calls `purge_rejected_content()` before the backup. A test covers the whole maintenance list, since nothing did. 121 tests pass.
- Why: the purge was written on 2026-07-23 and had never executed once — it was wired only into the `maintenance` command, which nothing invokes, so `retention_rejected` had no events at all and 5680 rejected items still carried their full text. Found while answering «нужно ли что-то деплоить»; the owner chose to switch it on knowing the first pass blanks those 5680.
- Files: crawler/collector/management/commands/runworker.py, crawler/tests/test_worker.py, crawler/AGENTS/SPEC.md
- Next: step 6 of `../docs/ui-concept.md`.

## 2026-07-26 · The translation leaves the HTTP request
- What: New `TranslationJob` model (migration `0010`) and a worker thread started only when `POSINUS_JOB_WORKER=1` (the web unit sets it, so management commands and tests never start it). The button queues a job and returns; the card says «перевод готовится» and refreshes itself; a second click while one is pending does nothing; jobs left running by a restart are closed as failed. 5 tests added, 120 pass.
- Why: step 5 of `../docs/ui-concept.md`. The router takes minutes, so the synchronous call was cut by the proxy while the model kept working — and the operator's second click paid for a second answer that also went nowhere. Raising the Nginx timeout to 120s in step 0 only widened the window.
- Files: crawler/collector/{models,views,apps}.py, crawler/collector/services/jobs.py, crawler/collector/migrations/0010_translation_job.py, crawler/templates/collector/news_detail.html, crawler/deploy/systemd/posinus-web.service, crawler/tests/test_news_actions.py, crawler/AGENTS/SPEC.md
- Next: step 6 — removing a published post (needs message ids stored first), VK response counts, «похоже на уже опубликованное», bulk actions.

## 2026-07-25 · The operator can fix a retelling, through a file
- What: The card gained an edit form (title, body) and per-picture actions («сделать ведущей», «не использовать»); both write an `edit-<news_id>.json` request into the shared mailbox, logged as an operator event. A published item offers neither. 4 tests added, 115 pass. Pipeline side (`apply_edits.py`, path unit, `edited_at`) in the same commit.
- Why: step 5 of `../docs/ui-concept.md`. «Спас троих» where the article says four left two options: open `sqlite3` or do not publish. The web still must not write the pipeline's database, so the correction travels as a file.
- Files: crawler/collector/services/pipeline_mailbox.py, crawler/collector/{views,urls}.py, crawler/templates/collector/news_detail.html, crawler/tests/test_broadcast.py, crawler/AGENTS/SPEC.md
- Next: the translation still runs inside the HTTP request; move it to a background job.

## 2026-07-25 · The card shows the retelling, the pictures and the posts
- What: `news_pipeline_state` reads one item's prepared row, illustrations and publications; the card renders the retelling, a gallery with the domain of each picture and the lead marked, and a table of platforms with links, attempts and errors. Pictures go through `news_image`, which checks the login and that the filename really belongs to that item, then returns an `X-Accel-Redirect` for Nginx (`location /_pipeline_media/`, internal) or streams the file when no prefix is configured. 3 tests added, 111 pass.
- Why: step 5 of `../docs/ui-concept.md`. Half of the result — the text the reader gets and the pictures chosen for them — existed only inside another database. Serving that directory directly would have put every downloaded photo on the open internet.
- Files: crawler/collector/services/broadcast.py, crawler/collector/{views,urls}.py, crawler/posinus_crawler/settings.py, crawler/templates/collector/news_detail.html, crawler/deploy/{nginx/posinus.conf,crawler.env.example}, crawler/tests/test_broadcast.py, ../docs/deployment.md
- Next: editing the retelling and choosing the lead picture — both need a write path through the mailbox, since the web must not write the pipeline DB.

## 2026-07-25 · The flow shows where each news item stands
- What: New `stages.py` computes the two-value stage (verdict × progress) for a whole page in two queries and marks a row where the operator overrode the machine; the list now shows it in one word, plus operator-chosen score columns (two by default), «и ещё 2» instead of «+2», and search over the body text. 5 tests added, 108 pass.
- Why: step 5 of `../docs/ui-concept.md`. The straight chain «собрана → … → опубликована» is a lie: a news item can be rejected by the machine and selected by a human at once, and be in Telegram while failing on VK. Search over the title alone was useless — a person remembers «кот в Норвегии», never the headline.
- Files: crawler/collector/services/stages.py, crawler/collector/views.py, crawler/templates/collector/news_list.html, crawler/tests/test_news_filters.py, crawler/AGENTS/SPEC.md
- Next: the news card — preparation and publication tabs, then editing the retelling through the mailbox.

## 2026-07-25 · The dashboard refreshes itself once a minute
- What: The live blocks (stop cock, «Сейчас», «Требует внимания», «Машина») moved into one included template rendered both by the page and by `fragment/dashboard/`; twenty lines of `fetch` refresh it every 60s. An expired session gets 401 and the loop stops, a request in flight blocks the next, a hidden tab does not poll, and an unchanged version tag answers 204. 2 tests added, 103 pass. Notifications on the pipeline side in the same commit.
- Why: step 4 / 8.6 of `../docs/ui-concept.md`. All four of those are the things that are usually found in production: the classic one is a login form appearing inside a dashboard block after the session dies.
- Files: crawler/collector/{views,urls}.py, crawler/templates/collector/{dashboard,_dashboard_live}.html, crawler/tests/test_pipeline_db.py, crawler/AGENTS/SPEC.md
- Next: step 5 — the flow and the news card.

## 2026-07-25 · The queue goes out by strength, and the operator can move it
- What: New `exchange_publication_plan` table (operator's edits) plus the `exchange_publication_order` view (migration `0009`), which computes «сила» in SQL — half the best strong side, then positivity and interestingness — and joins the plan onto it. «Эфир» gained per-row actions (выше, ниже, отложить на сутки, снять) and a list of held or dropped items with «вернуть в очередь»; every change is an operator event. The publisher reads the same view. 4 tests added, 101 pass. Pipeline side in the same commit.
- Why: step 4 / 3.7 of `../docs/ui-concept.md`, and a live problem — 124 prepared items going out in preparation order, so a strong evening story waited behind three average ones and left days later as stale news.
- Files: crawler/collector/{models,views,urls}.py, crawler/collector/migrations/0009_publication_plan.py, crawler/collector/services/broadcast.py, crawler/templates/collector/broadcast.html, crawler/tests/test_broadcast.py, crawler/AGENTS/SPEC.md, ../docs/contracts/database-contract.md
- Next: Telegram notifications and the minute refresh, then step 5 (the flow and the card).

## 2026-07-25 · «Эфир» and a dashboard that answers questions
- What: New «Эфир» screen (`broadcast.py` + three tabs): the queue in the order the publisher will really take it, with the expected time of exit derived from the interval and window the publisher recorded on its last run, the age of each item and its «сила» from the scores; the published feed with a live link per platform; a card per platform with successes, failures and the last error. The dashboard gained «Сейчас» (today's numbers, each a link, each with «обычно» from the last two weeks), «Требует внимания» (broken platform, looping preparation, paused source — «Всё в порядке» when empty) and «Состав ленты за 30 дней» by source. 11 tests added, 97 pass.
- Why: step 4 of `../docs/ui-concept.md`. «Что вышло вчера» took three clicks and no answer, and the 124-item queue was invisible from the UI entirely. Reading the publisher's own recorded config instead of keeping a second copy of the interval means the times on screen cannot drift from the ones it uses.
- Files: crawler/collector/services/{broadcast,console}.py, crawler/collector/{views,urls}.py, crawler/templates/collector/{broadcast,dashboard,base}.html, crawler/tests/test_broadcast.py, crawler/AGENTS/SPEC.md
- Next: queue ordering by «сила» with operator overrides (a contract extension), then Telegram notifications and the minute refresh.

## 2026-07-25 · The web can read the pipeline database, safely
- What: `pipeline_db.py` opens the pipeline's SQLite read-only twice over (`mode=ro` + `PRAGMA query_only`) with a 2s busy timeout and turns every failure into `PipelineUnavailable`; `pipeline_status.py` turns the new `service_run` rows into the dashboard's «Машина» block, calling a run left open past twice its timer interval «прервался». The daily backup now copies that database into the same rotation of seven. `install.sh` grants group `posinus` read on the DB, its sidecars and media, with setgid and default ACLs. 10 tests added, 86 pass. Pipeline side in the same commit.
- Why: step 3 of `../docs/ui-concept.md`. Half of the machine lives in a database this process does not own, and the dangerous part is not reading it — it is holding a lock while the publisher records a post that already went out, which is how you get a duplicate in the channel.
- Files: crawler/collector/services/{pipeline_db,pipeline_status,maintenance}.py, crawler/collector/views.py, crawler/templates/collector/dashboard.html, crawler/posinus_crawler/settings.py, crawler/deploy/crawler.env.example, crawler/tests/test_pipeline_db.py, crawler/AGENTS/SPEC.md, ../docs/deployment.md
- Next: prod deploy, then step 4 — the pulse screen and the queue («Эфир»).

## 2026-07-25 · Selection thresholds move into the database; a screen to calibrate them
- What: New `exchange_selection_profile` / `exchange_selection_bound` tables plus the `exchange_active_selection_profile` view (migration `0008_selection_profile`, which also seeds the owner's rule as `default` r1). `collector/services/selection.py` reads the same rows and explains a verdict; `calibration.py` replays a profile over every scored item. News detail now says why an item passed or failed; the new «Отбор» screen compares a draft with the rule in force, names what cuts the most, lists what a draft adds, removes or nearly passed, and has «Применить черновик» (revision +1, operator event) and «Пересчитать уже оценённые». 14 tests added, 76 pass. Pipeline side in the same commit.
- Why: step 2 of `../docs/ui-concept.md`. The rule lived in `pipeline/evaluator.py`, so the UI would have had to explain decisions from a second copy — and two copies of one rule drift apart within a month. Calibration was also the number one open task in `pipeline/AGENTS/STATE.md`.
- Files: crawler/collector/{models,views,urls}.py, crawler/collector/migrations/0008_selection_profile.py, crawler/collector/services/{selection,calibration,pipeline_mailbox}.py, crawler/templates/collector/{selection,news_detail,base}.html, crawler/tests/test_selection.py, crawler/AGENTS/SPEC.md, ../docs/contracts/database-contract.md
- Next: prod deploy (`update-ubuntu.sh` for the migration, `install.sh` for the backfill unit); then step 3, the pipeline DB read-only connection.

## 2026-07-25 · The stop cock reaches the operator: a button on the dashboard
- What: New `collector/services/pipeline_mailbox.py` writes the shared request files (`pause`, `run-<service>`) atomically into `POSINUS_PIPELINE_REQUESTS_DIR` and reads the current pause; the dashboard shows the state and carries «Остановить публикации» with a duration (hour / end of day / until lifted) and a reason, plus «Возобновить». Both are logged as operator events. A missing or unwritable mailbox is reported in words instead of a 500. 8 tests added, 62 pass. Pipeline side in the same commit.
- Why: step 1 of `../docs/ui-concept.md` — the operator needs one button that holds every publication when the world outside the news changes, and it has to work from a phone. A file is the whole protocol: the web must never write the pipeline's database.
- Files: crawler/collector/{services/pipeline_mailbox.py,views.py,urls.py}, crawler/templates/collector/dashboard.html, crawler/posinus_crawler/settings.py, crawler/deploy/crawler.env.example, crawler/tests/test_publication_pause.py, crawler/AGENTS/SPEC.md
- Next: owner runs `pipeline/deploy/install.sh` to create the mailbox on prod; until then the dashboard shows «нет связи с конвейером».

## 2026-07-25 · Step 0 of the UI concept finished: pages of 50, honest count, honest button
- What: `news_list` pages through a `Paginator` (50 per page) instead of slicing at 200; the page shows the real total, the range on screen and links that carry the filters. Nginx `proxy_read_timeout`/`proxy_send_timeout` go to 120s. The «Отобрано» button is now «Отправить в публикацию» with a line saying what it does: Telegram, wildcar.ru and VK in about two hours, no undo. Three tests added (54 pass).
- Why: the old slice hid both the rest of the corpus and its size; 60s cut off the synchronous translation call with a 504 while the model kept working; and the button's label said nothing about the post it sets in motion.
- Files: crawler/collector/views.py, crawler/templates/collector/{news_list,news_detail}.html, crawler/deploy/nginx/posinus.conf, crawler/tests/{test_news_filters,test_news_actions}.py, crawler/AGENTS/SPEC.md
- Next: step 2 of `docs/ui-concept.md` — selection thresholds into the crawler DB (two tables plus a view for the pipeline), then the selection screen.

## 2026-07-25 · News list filters read the latest verdict, not every event
- What: The decision filter now matches the `exchange_latest_reviews` view through a new unmanaged `LatestReview` model (state-only migration `0007_latestreview`) via `Exists`, and score ranges filter on `POSINUS_MANUAL_SCORE_SELECTOR`. Three tests added; the `make_review` fixture defaults to `news-evaluator`, which two tests asserted on. 52 pass.
- Why: The contract corrects a verdict by appending an event, so filtering the raw table matched superseded decisions (a news item with `skipped` then `not_positive` showed up under both) and the join duplicated rows. The manual review snapshots the evaluator's scores under `operator:*`, so axis filters were matching one evaluation twice. Found while reviewing the operator UI concept.
- Files: crawler/collector/{models,views}.py, crawler/collector/migrations/0007_latestreview.py, crawler/tests/{conftest,test_news_filters,test_news_actions,test_news_detail}.py, crawler/AGENTS/SPEC.md
- Next: remaining step 0 of docs/ui-concept.md - Paginator with an honest count, `proxy_read_timeout 120s`, renaming the «Отобрано» button.

## 2026-07-25 · Prod migrated to posinus; Nginx static path fixed
- What: Ran the posinus migration on the host: one checkout at `/opt/posinus`, `/etc/posinus/crawler.env`, `/var/lib/posinus/posinus.sqlite3`, `POSINUS_*`, `posinus-web`/`posinus-worker` under user `posinus`. Found and fixed a gap the script had missed — Nginx still aliased `/static/` to `/opt/newscrawler/staticfiles/`, so pages returned 200 while every CSS and JS file 404'd; the script now repoints and reloads Nginx itself. Removed the `.pre-posinus` rollback trees and both old local clones.
- Why: The split repositories and the newscrawler naming were retired; a half-renamed host is worse than either end state.
- Files: crawler/deploy/migrate-to-posinus.sh, crawler/AGENTS/STATE.md
- Next: Deploy the rejected-news retention.

## 2026-07-25 · Merged into the posinus monorepo; prod rename prepared
- What: This repository is now `posinus`: the crawler moved to `crawler/`, positive-news-evaluator came in as `pipeline/` with its history (git subtree), shared docs moved to the root (`AGENTS.md`, `AGENTS/{MEMORY,ENV}.md`, `docs/contracts/`, `docs/deployment.md`), and paths/units/accounts/env prefix were renamed to the posinus scheme (`posinus_crawler` package, `POSINUS_*`, `/opt/posinus/crawler`, `posinus-web`/`posinus-worker`, user `posinus`). `update-ubuntu.sh` now separates REPO_DIR from APP_DIR and `deploy/migrate-to-posinus.sh` migrates the host.
- Why: The exchange contract is owned by crawler migrations and consumed by the pipeline, so axis changes needed two commits across two repos with no atomicity; an agent working in one repo also had no memory of the other.
- Files: whole tree; crawler/scripts/update-ubuntu.sh, crawler/deploy/migrate-to-posinus.sh, ../AGENTS.md, ../docs/
- Next: Owner runs `migrate-to-posinus.sh --apply` on prod; nothing else can deploy until then.

## 2026-07-23 · Discovery blocklist for social/stores
- What: Added `BLOCKED_DISCOVERY_DOMAINS` + `is_blocked_discovery_domain`; `process_positive_discovery` now skips social networks, messengers, video, app stores, and link shorteners. +2 tests (49 total).
- Why: Auto-discovery kept creating dead probation sources (vk, ok, t.me, apps.apple.com, rustore, …) from share/app links in positive articles.
- Files: collector/services/maintenance.py, tests/test_maintenance.py, AGENTS/SPEC.md
- Next: Deploy; prod cleanup of existing blocked probation sources done separately.

## 2026-07-23 · Two constructive-journalism sources added
- What: Added Fix the News (`fixthenews.com/feed/`) and YES! Magazine (`yesmagazine.org/feed`) as active RSS sources on prod (verified 200/RSS/fresh/robots/same-domain links).
- Why: Operator request to add reputable constructive/solutions-journalism outlets.
- Files: production DB only (no code change).
- Next: Skipped BBC (no positive-only feed), CBS Uplift (video pages, thin text), Happy Broadcast (no RSS), SJN/VK/Reddit (not crawlable article feeds).

## 2026-07-23 · Retention for rejected news
- What: `purge_rejected_content(days=3)` tombstones news with a `not_positive` verdict and no `positive` one after 3 days (content blanked, row and append-only events kept), wired into the `maintenance` command; +1 test.
- Why: Evaluator now assigns verdicts; drop rejected news so only selected/undecided items linger (owner request).
- Files: collector/services/maintenance.py, collector/management/commands/maintenance.py, tests/test_maintenance.py, AGENTS/SPEC.md
- Next: Deploy; first prod run will tombstone ~4230 already-rejected items (backfill already ran, 120 positive / 6108 not_positive).

## 2026-07-21 · Robust translation deployed
- What: Deployed `e471193`, verified all services/HTTPS/SQLite, and successfully translated the previously failing news 760 with marked response sections.
- Why: Confirm the invalid-JSON failure is fixed against the same production article.
- Files: production host; backup `pre-update-20260721T150005Z.sqlite3`
- Next: Watch for provider failures; format errors now receive one automatic correction attempt.

## 2026-07-21 · Robust translation response format
- What: Replaced long free-text JSON replies with marked title/summary/body sections and one format-correction retry; added regression coverage for quotes and malformed first replies.
- Why: DeepSeek twice returned invalid JSON for news 760 because a quote inside translated prose was not escaped.
- Files: `collector/services/translation.py`, `tests/test_news_actions.py`, `AGENTS/*`
- Next: Deploy and retry production news 760.

## 2026-07-21 · Production translation smoke test
- What: Diagnosed HTTP 401: the protected env file had the correct router token, but the running web process predated the edit; restarted web, confirmed process tokens match, and translated news 5364 with `deepseek-chat`.
- Why: The live translation button failed until Waitress reloaded its environment.
- Files: production configuration and database only; no secret values recorded
- Next: Use the operator UI normally and watch model errors in the web journal.

## 2026-07-21 · Translation feature deployed
- What: Updated production to `a354bc9`, applied migration 0006, restarted web/worker, and verified HTTPS, SQLite integrity, translation table, and all three relevant services.
- Why: Make news translation and manual score-labelled selection available in the live operator UI.
- Files: production host; backup `pre-update-20260721T144230Z.sqlite3`
- Next: Add `NEWSCRAWLER_ROUTER_AUTH_TOKEN` to the protected production environment and smoke-test one translation.

## 2026-07-21 · Translation and manual selection on news detail
- What: Added persisted Russian translation and summary through configurable model-router-mcp, plus idempotent operator selection that snapshots the latest evaluator scores and retains links through the news relation; retention removes translated full text with the source article.
- Why: Operators need to read foreign news in Russian and collect labelled score vectors for later selection-weight fitting.
- Files: `collector/{models,views,services,migrations}`, `templates/collector/news_detail.html`, settings/env/deployment docs, tests, `AGENTS/*`
- Next: Deploy migration 0006 and set the router token/model in `/etc/newscrawler/newscrawler.env`.

## 2026-07-16 · Evaluation heat scale on the news detail page
- What: News detail now shows «Баллы по характеристикам» — the latest evaluation per selector as a category-grouped heat scale (11-step single-hue ramp with computed monotone lightness and ≥ 4.5:1 per-cell text contrast, 0-10 legend, anchor tooltips); shared test fixtures extracted to `tests/conftest.py`, 5 new tests, headless-Chromium render check.
- Why: Operators need to read the evaluator's detailed axis scores at a glance without querying SQLite.
- Files: `collector/views.py`, `templates/collector/news_detail.html`, `tests/conftest.py`, `tests/test_news_detail.py`, `tests/test_news_filters.py`, `README.md`, `AGENTS/*`
- Next: Deploy via `update-ubuntu.sh`; register SQLite client services and create the UI operator on production.

## 2026-07-15 · News list sorting and evaluation-score filters
- What: News list now sorts by date or source name and filters by source, selector decision, and all 20 evaluation axes shown at once as dual-threshold 0-10 sliders; added a read-only unmanaged model over `exchange_latest_evaluation_scores` (state-only migration 0005) and 13 tests; verified end-to-end in headless Chromium.
- Why: Operators need to slice collected news by the evaluator's scores, source, and date.
- Files: `collector/views.py`, `collector/models.py`, `collector/migrations/0005_latestevaluationscore.py`, `templates/collector/news_list.html`, `templates/base.html`, `tests/test_news_filters.py`, `README.md`, `AGENTS/*`
- Next: Deploy via `update-ubuntu.sh`; register SQLite client services and create the UI operator on production.

## 2026-07-14 · Evaluation contract applied on production
- What: Ran `update-ubuntu.sh` (f8739e7 → c67532c): migrations 0003–0004 applied, 20 characteristics seeded, scores table with triggers and the `exchange_latest_evaluation_scores` view live; services healthy, integrity `ok`.
- Why: The evaluator service needs the axis set and score storage in the production database, not only in the codebase.
- Files: production host only; pre-update backup `pre-update-20260714T221728Z.sqlite3`.
- Next: Evaluator side — thresholds, prompt, service skeleton; register the future evaluator unit in `/etc/newscrawler/update-services`.

## 2026-07-14 · Evaluation-score exchange contract
- What: Added the News Evaluator axis set v1 to the database — `exchange_evaluation_characteristics` reference table (20 rows seeded in migration 0004), append-only `exchange_evaluation_scores` (integer 0–10 per review event and axis, FK-validated keys, triggers), `exchange_latest_evaluation_scores` view — plus contract docs, README, and three tests.
- Why: The separate evaluator service (`~/repo/positive-news-evaluator`) needs the fixed characteristic set in the shared SQLite and a place to store per-news scores.
- Files: `collector/models.py`, `collector/migrations/0003–0004`, `docs/database-contract.md`, `README.md`, `tests/test_exchange.py`, `AGENTS/*`
- Next: Apply migrations on production via `update-ubuntu.sh`; evaluator side — thresholds, prompt, service skeleton.

## 2026-07-14 · Mandatory humanizer-ru skill
- What: Vendored the humanizer-ru editing skill v1.2.0 (upstream commit a8b6a4b, MIT) into `.claude/skills/humanizer-ru/` and made it mandatory in `AGENTS.md` for agent-authored Russian text; crawled content stays verbatim.
- Why: Operator requires all Russian prose deliverables cleaned of AI-generation markers and clerical style.
- Files: `.claude/skills/humanizer-ru/`, `AGENTS.md`, `AGENTS/STATE.md`
- Next: Apply the skill to every Russian deliverable in future iterations.

## 2026-07-13 · Current-date-only collection
- What: `crawl_source` saves only articles published on the current date (`published_today` gate: stale feed entries skipped before download, undated or older articles rejected at ingest); stale pre-existing rows purged from the production database.
- Why: Operator decision — the pipeline should hold only same-day news; 619 of 969 initially collected articles were older backfill.
- Files: `collector/services/crawler.py`, `tests/test_worker.py`, `AGENTS/SPEC.md`, `AGENTS/*`
- Next: Verify the next crawl cycle saves only current-date articles and watch per-source yields under the date filter.

## 2026-07-13 · Case-insensitive gzip response handling
- What: `fetch_url` now detects gzip bodies by magic bytes (`decompress_gzip_body`) instead of a case-sensitive `Content-Encoding` dict lookup; added a unit test.
- Why: ria.ru sends lowercase `content-encoding: gzip`, so bodies stayed compressed and HTML listings silently produced zero candidate links (run "success" with 0 articles).
- Files: `collector/services/fetch.py`, `tests/test_fetch.py`, `AGENTS/*`
- Next: Deploy to `/opt/newscrawler`, re-run the RIA source, and confirm articles are saved.

## 2026-07-13 · Initial production source list
- What: Added 20 verified sources (8 RU + 12 EN positive-news sites: 19 RSS feeds plus the AP Oddities HTML listing, each checked for HTTP 200, feed validity, freshness, robots.txt) to the production database and repaired the RIA source (removed 404 sitemap endpoint, added `ria\.ru/\d{8}/` include pattern).
- Why: The deployed crawler had an empty working source list; candidates came from `~/repo/hermes/positive-news/registry.md` usage counts and a web search for dedicated positive-news outlets.
- Files: production SQLite only (no code changes); rejected candidates recorded in `AGENTS/STATE.md`.
- Next: Watch first crawl runs and positive-yield statistics; tune per-site rules and probation/pauses as feedback arrives.

## 2026-07-13 · Nginx HTTPS reverse-proxy support
- What: Added the Nginx site, loopback-only forwarded-scheme trust in Waitress/Django, deployment procedure, and regression assertions for `newscrawler.wildcar.org`.
- Why: Publish the operator UI through HTTPS while keeping Waitress bound only to loopback.
- Files: `deploy/nginx/`, `newscrawler/settings.py`, `docs/ubuntu-deployment.md`, `tests/test_ui.py`, `AGENTS/*`
- Next: Create the UI operator, add initial sources, and run selected live-source smoke tests.

## 2026-07-13 · Shared SQLite mode normalization
- What: Added explicit `0660` initialization and systemd pre-start normalization for the production SQLite database.
- Why: SQLite creates a new database with default `0644` permissions, which became `0640` and blocked other group members from writing.
- Files: `deploy/systemd/`, `docs/ubuntu-deployment.md`, `docs/database-contract.md`, `AGENTS/*`
- Next: Apply `chmod 0660` on the target database and continue deployment verification.

## 2026-07-13 · Ubuntu 24.04 and Python 3.12 support
- What: Extended the supported Python range to 3.12, added it to the CI matrix, and retargeted the Ubuntu guide to the stock 24.04 runtime.
- Why: Deploy cleanly on the destination Ubuntu 24.04 LTS host without third-party Python packages.
- Files: `pyproject.toml`, `.github/workflows/ci.yml`, `docs/ubuntu-deployment.md`, `README.md`, `AGENTS/*`
- Next: Run the documented deployment on the destination host and verify the live systemd services.

## 2026-07-13 · Ubuntu production deployment and updater
- What: Added the production filesystem/user model, shared SQLite group permissions, hardened systemd units, full deployment guide, and guarded update script with backup/rollback.
- Why: Support sudo-driven installation and safe same-host database access by multiple local service accounts.
- Files: `docs/ubuntu-deployment.md`, `scripts/update-ubuntu.sh`, `deploy/`, `README.md`, `AGENTS/*`
- Next: Deploy on the target host, register selector units, configure HTTPS, and run live source smoke tests.

## 2026-07-13 · Unified crawler naming
- What: Renamed the Django package and every runtime, deployment, database, log, environment, UI, and package identifier to the crawler naming contract.
- Why: Remove conflicting product terminology and standardize the internal folder and service account as `newscrawler`.
- Files: `newscrawler/`, `deploy/systemd/`, `collector/services/`, `.env.example`, `README.md`, `AGENTS/*`
- Next: Configure the runtime environment and seed initial production sources.

## 2026-07-13 · GitHub repository initialized
- What: Initialized Git on `main`, configured the GitHub remote, and published the project repository.
- Why: Establish version control and the shared upstream repository.
- Files: repository metadata, `AGENTS/STATE.md`, `AGENTS/HISTORY.md`
- Next: Configure the runtime environment and seed initial production sources.

## 2026-07-13 · SQLite crawler MVP and repository relocation
- What: Implemented the crawler, UI, SQLite exchange contract, policy automation, deployment assets, tests, and populated the repository harness.
- Why: Deliver the approved single-host positive-news collection plan in its permanent repository location.
- Files: `collector/`, Django project package, `tests/`, `README.md`, `AGENTS/*`, `docs/`
- Next: Configure environment/operator, seed real sources, and run live smoke tests.

---
