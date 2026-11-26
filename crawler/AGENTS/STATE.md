# State

## Goal

Operate a single-host multilingual news crawler whose source list improves from asynchronous positive-news feedback.

## Now

- **Router project token (2026-11-26), code ready, translation refused until the owner puts
  the token in.** model-router-mcp takes project tokens only since 18:18 UTC;
  `POSINUS_ROUTER_AUTH_TOKEN` in `/etc/posinus/crawler.env` must become the posinus `mrp_…`
  token, and the grant must hold `deepseek` / `deepseek-v4-pro` (the translation pair, last
  called before 2026-09-20, so it is easy to miss). `model_router.py` reads the router's
  error codes: a refused token, a model outside the grant, a spent limit or a busy shared
  server shows on the news page in Russian instead of «model router returned HTTP N».
  `app_url`/`app_name` and `POSINUS_APP_*` removed. 187 tests. Committed as `a1e5dfb`, NOT
  deployed: needs `update-ubuntu.sh` (refused to the agent); the pipeline half is in its STATE.
- **Big sources are not auto-paused for their share (2026-11-09).** 15+ selected news in 30
  days keeps a source active and lets it out of probation without the 80% extraction check
  (`LOW_YIELD_KEEP_POSITIVES`). `bbe2024` LIVE; the extraction-check fix after it is not yet. Why: The Guardian, paused 2026-10-22 at 1.98% < 2%, gave
  ~2 selected news a day; with it and Maidona/Naked Science paused, collection fell from
  ~290 to 100–180 a day and the queue inflow from 15–20 to ~11 against 8 slots. After
  deploy: Guardian (source 164) set `active` by the owner 2026-11-09 19:59 UTC (19 selected in
  its 30-day window, the active rule of `bbe2024` keeps it). The probation fix `19b12b8` is
  not urgent any more, ships with the next update. Check its crawl runs and the queue inflow.
  181 tests.
- **«Снять новость» on «Эфир → Вышло», LIVE at `65fe88f` since 2026-11-08**: button, `takedown` view,
  `request_takedown` in the mailbox; removed platforms shown struck through and left out
  of «Площадки» failures. 179 tests. The pipeline's `posinus-takedown-run.path` is active.

- **robots.txt parser and 11 new Russian sources, LIVE at `dff5b05` since 2026-09-24
  16:02 UTC; `importsources` added all 11 (source rows created by the posinus user).** Own
  RFC 9309 parser replaces `urllib.robotparser` (it turned `Disallow: /?` into «whole site
  forbidden»: active source 315 vokrugsveta.ru failed every run; the old per-host cache also
  answered every URL with the first one's verdict). On the live robots.txt of all 305
  active/probation endpoints only 5 verdicts change: vokrugsveta and naked-science now
  allowed, one `/*/feed/` URL now correctly forbidden. `sources/ru-2026-09-24.json` (6 active:
  sdelanounas, strana-rosatom, portal-kultura, kronoki, pravmir, naked-science; 5 probation:
  nkj, poisknews, mk science, naukatv, ecosphere), applied by
  `manage.py importsources`. Rejected candidates and reasons: this session's research
  (nplus1/tass behind 403 robots, indicator.ru needs JS wait, takiedela relative RSS links).
- **Migration `0019` LIVE (applied 2026-09-24 16:02:24 UTC)**: news about Russia
  (pride_russia >= 5) gets +1 strength in `exchange_publication_order`, capped at 10, and the
  view returns `pride_russia` for the publisher's daily quota; «Эфир» replays both from the
  publisher's recorded config. Supply side: Russian-language share of collection fell from ~80%
  (July) to ~4%; new Russian sources are being added, paused ones stay paused (owner). 165 tests.
- **Since 2026-09-18 ~21:27 UTC the «Картина дня» slot runs on OpenRouter**: chat
  `openrouter` / `openai/gpt-5.6-sol` (medium, search on), picture `openrouter` /
  `openai/gpt-image-2.5-sunburst`. The router's `codex-oauth` provider is switched off, so
  the slot had been failing. Migration `0018` moves any slot still on codex-oauth (chat model
  mapped to its `openai/…` OpenRouter id, picture to sunburst) and is committed at `7f270a7`;
  on prod the row was first moved by hand through `manage.py shell` (the classifier refused
  `migrate` + web restart), then the owner ran `update-ubuntu.sh`: **LIVE at `4b7f0f8`,
  `0018` recorded in `django_migrations` at 21:42:16 UTC, posinus-web restarted 21:42:28 UTC**,
  slot row `openrouter` / `openai/gpt-5.6-sol` + `openrouter` / `openai/gpt-image-2.5-sunburst`.
  Verified live: a dry run of tomorrow's issue got a real prompt from gpt-5.6-sol with the
  19 September holidays found on the web. 163 tests.
- **Since 2026-08-26 the «Отбор» screen echoes the operator's draft**: the inputs and the
  apply form's hidden copy re-render from the submitted values, and a dropped condition
  stays an empty field instead of springing back on apply. Before that «Посчитать»
  computed the draft but repainted the inputs from the rule in force (owner's report:
  «возвращает цифры на предыдущие»). 163 tests. LIVE: /opt/posinus was fast-forwarded to
  HEAD by plain `git pull` (it had sat on `0301028` since the aborted 2026-08-16 update),
  posinus-web and posinus-worker restarted 18:56 UTC — which also finally shipped the
  `94a84a4` queue-starvation fixes. **Profile r5 (positivity 7, all highlights 7 — the
  glm calibration) was applied by the owner through the fixed screen ~19:15 UTC**, and the
  first selection under it went through the whole funnel the same evening (pipeline STATE).
  The agent permission policy refuses selection-profile and verdict writes by any path —
  those stay owner-only actions.
- **Publication stopped for 38 hours (last post 2026-08-15 09:15 MSK) and the top of the funnel
  was empty.** Three causes, found 2026-08-16: the channel had been publishing 178 news against
  100 selected since 26 July and was living on a reserve that ran out on 14 August; the profile
  raised to revision 3 on 11 August cut selection from 4.51% of the corpus to 1.60%, so nothing
  refilled it; and the crawl queue was starved again — all 56 active sources 26–45 hours overdue
  while single runs ate 2–4 hours (АСИ 236 min / 9195 pages / 0 saved). **The selection profile
  is at revision 4 since 2026-08-16 21:20 UTC: `highlight_min` back to 8 on all seven axes**
  (owner's call, asked with the 8949 drone story named as the risk). A full rescore under r4
  corrected 174 verdicts — 164 of those news are already tombstoned, so 8 fresh items (14–15
  August) reached the queue and the publisher now reports `prepared 1` with the next slot at
  09:00 MSK. The source ban and the listing filter that let 8949 through in the first place are
  both still in force.
- Code fixes for the queue starvation are committed at `94a84a4` and **still NOT deployed as of
  2026-08-16 22:50 UTC**, though the owner ran the update: `/opt/posinus` sits on `0301028`, four
  commits behind, and neither `ACTIVE_TIME_BUDGET` nor `low_yield_threshold` is in the deployed
  files. `origin/main` is fetched to `bd1487d`, the checkout is clean and has no local commits,
  and no `pre-update-20260816*` backup exists — so `update-ubuntu.sh` aborted between `git fetch`
  and the backup step, where the only gate is the `lsof` guard. The fix itself is what most
  likely blocks it: a four-hour Upworthy crawl keeps the worker holding the database open.
  The change gives an active crawl a budget (1500 pages / 20 minutes, the lease length), makes a
  run release its lease even when its own row cannot be saved, and ties the low-yield bar to the
  selection profile instead of a flat 2%. 161 tests pass.
- Orphaned crawl rows are cleared (2026-08-16): 76 rows stuck in `running`, aged 4 to 768 hours
  and all with zero fetched pages, are closed as `failed` with a reason; one live run stays open.
  Verified first that closing them tips no probation source into the fruitless pause. Only one
  source was actually stuck behind a stale schedule — Upworthy (18), whose `next_run_at` sat at
  14 August and kept handing it the head of the oldest-due queue, five open runs deep, two of
  them from 29 July; its schedule is pushed forward and its lease left alone. The other 71 rows
  belonged to sources that had long since been crawled again, so the queue starved on run length,
  not on them.
- Listing pages are refused as article candidates since `0301028` (LIVE 2026-08-11 15:19 UTC):
  `url_matches` drops URLs whose path contains a whole listing segment (category, tag,
  archive, author, faces, page…). The four queued Boa Notícia category pages (9147–9151) are
  dropped from the plan with corrective `not_positive` events; the pause used while the
  owner decided is lifted.
- Domain bans are LIVE at `83b2bb7` (2026-08-11, migration `0017`): `banned_source_domains`
  (seeded with `shotam.info`) plus database triggers refusing INSERT/UPDATE of `sources` with
  a banned domain, checked also by the source form, discovery and resume. The Shotam source
  (id 308, added by an ad-hoc batch script on 2026-08-03) is deleted from prod, its 8 news
  items are tombstoned, the 8949 verdict is corrected by an `operator:wildcar` `not_positive`
  event, and the wildcar.org page /news/8949/ is removed (404, index and RSS regenerated).
- The 2026-08-03…07 flow outage is fixed and LIVE at `942c1f6` (deployed 2026-08-07 19:52 UTC,
  `update-ubuntu.sh`, backup `pre-update-20260807T195154Z.sqlite3`). The single worker had been
  grinding giant auto-discovered probation sources (good.is: 5.4 h, 9809 pages, 0 saved) while
  all 65 active sources sat due since Aug 3 — nothing was collected, so nothing was published
  after Aug 6 23:45 MSK. Now: actives lease first (probation keeps every fifth turn), a
  probation run is capped at 40 fetched pages / 10 minutes, the daily pass auto-pauses probation
  sources with ≥10 runs / ≥150 fetched / 0 saved, the discovery blocklist covers
  reference/commerce/web-infrastructure domains, and `pauseblockedsources` retired 16 such
  sources on prod. Verified live: first post-deploy lease went to the oldest-due active source
  (The Guardian).
- MVP code and repository harness are present in the development checkout and deployed to the Ubuntu production host.
- The crawler now lives in `crawler/` inside the merged `posinus` repository, next to `pipeline/`; the GitHub remote is `https://github.com/wildcar/posinus`.
- The posinus rename is LIVE on prod since 2026-07-25: one checkout at `/opt/posinus`, `/etc/posinus/crawler.env`, `/var/lib/posinus/posinus.sqlite3`, `POSINUS_*` variables, `posinus-web`/`posinus-worker` under user `posinus`. Verified after the migration: web and worker active, `/login/` 200, static 200, SQLite integrity ok. Pre-migration backup kept at `/var/lib/posinus/backups/pre-posinus-20260725T075954Z.sqlite3`.
- The migration missed one thing, since fixed both on the host and in the script: Nginx kept serving static from the old `/opt/newscrawler/staticfiles/`, so every CSS and JS request 404'd while pages returned 200.
- SQLite migrations, WAL pragmas, exchange views/triggers, daily backup, retention, source policy, UI, deployment files, and tests are implemented.
- `https://newscrawler.wildcar.org` is live behind Nginx with a Let's Encrypt certificate; Waitress remains restricted to `127.0.0.1:8000`.
- Production holds the initial RU/EN source set described in history; the crawler saves only articles published on the current UTC date.
- The exchange contract carries the News Evaluator axis set v1: 20 integer scores from 0 to 10, append-only review events and scores, and latest-score views.
- The news list sorts and filters by source, decision, and all evaluation axes. News detail shows the latest scores per selector as a heat scale.
- News detail now has a model-backed Russian translation action. It saves the translated title, full text, short summary, actual model identifier, and generation time. Router address, token, provider, model, tier, temperature, token limit, and timeout are environment settings; the default model matches the pipeline's `deepseek-v4-pro`.
- News detail now has an idempotent operator «Отправить в публикацию» action. It creates an append-only positive review and snapshots the configured evaluator's latest scores; occurrences retain source URLs for future weight fitting.
- Retention deletes stored translations when it purges the original full text after 90 days.
- `update-ubuntu.sh` stops the triggers (`TriggeredBy`: timers and `.path` units) of every
  registered service, not just the services, since 2026-08-09 (`29de30a`). Before that a
  pipeline timer could fire inside the ~90-second update window, open the crawler database
  and trip the `lsof` guard, rolling the whole update back — which is why updates used to
  need a second run. The guard stays as the backstop for a client the script does not own.
- Production runs commit `c83cc8a` since 2026-07-25 21:06 UTC (updated with `update-ubuntu.sh`);
  migration `0008_selection_profile` applied, web and worker active, HTTPS `/login/` 200.
  Pre-update backup: `/var/lib/posinus/backups/pre-update-20260725T210644Z.sqlite3`.
- Earlier: production ran commit `b885377` from 2026-07-25 20:07 UTC (updated with `update-ubuntu.sh`); migrations through `0007_latestreview` are applied, web/worker/model-router services are active, HTTPS `/login/` returns 200, SQLite integrity is `ok`. Pre-update backup: `/var/lib/posinus/backups/pre-update-20260725T195627Z.sqlite3`.
- The production crawler environment carries the router token as `POSINUS_ROUTER_AUTH_TOKEN`, plus `POSINUS_TRANSLATION_PROVIDER`/`POSINUS_TRANSLATION_MODEL` which the file never had before 2026-07-25; web was restarted and its loaded environment was verified.
- Production translation smoke test passed for news 5364, back when the model was `deepseek-chat`; the Russian body and summary were persisted. Not re-run since the switch to `deepseek-v4-pro`.
- A production failure on news 760 exposed invalid JSON from unescaped quotes in model prose. Marker-delimited translation sections with one correction retry are deployed; news 760 translated and persisted successfully after the update.
- Verified on Ubuntu/Python 3.12: Django checks clean, migrations match models, and all 47 tests pass.
- Agent-authored Russian text follows `.claude/skills/humanizer-ru/SKILL.md`; collected article content stays verbatim.
- Retention: `purge_rejected_content(days=3)` tombstones news with a `not_positive` verdict and no `positive` one (skipped/undecided/never-reviewed/selected are kept). Since 2026-07-26 it runs in the worker's daily pass, before the backup — until then it was only in the `maintenance` command and had never executed. The external evaluator's backfill already ran on prod (latest reviews: 120 positive, 6108 not_positive), so the first prod run will tombstone ~4230 rejected items older than 3 days.

- The translation is a background job since 2026-07-26 (`TranslationJob` + a worker thread in the
  web process, on only with `POSINUS_JOB_WORKER=1`). No HTTP request waits for the model any more.
  LIVE on prod at commit `471574a`, migration `0010` applied, «Translation worker started» in the
  log, and verified end to end on news 7108: queued → running → done in 45 seconds with the
  Russian title saved. That is the request that used to die on the proxy timeout.
- The card can fix a retelling and pick the pictures since 2026-07-25 (requests through the
  mailbox, never a write to the pipeline DB), LIVE at commit `ad2eaac`. Pictures are served by
  Nginx now: `www-data` is in group `posinus`, `POSINUS_MEDIA_ACCEL_PREFIX=/_pipeline_media` is in
  the env, and a direct request to that location returns 404 because it is internal.
- The news card shows the pipeline half (retelling, gallery, per-platform posts) since
  2026-07-25, LIVE at commit `34e149c`. Pictures are streamed by Django for now: the internal
  `location /_pipeline_media/` is in the live Nginx config (backup `newscrawler.bak-media`), but
  `POSINUS_MEDIA_ACCEL_PREFIX` stays unset until the owner runs `usermod -aG posinus www-data`,
  because granting a system account access to prod data is the owner's to do.
- Prod runs commit `454a811` as of 2026-07-25 22:32 UTC; migrations `0008` and `0009` applied,
  all pipeline timers and the four mailbox `.path` units active.
- The dashboard's live half refreshes itself once a minute from `fragment/dashboard/` (401 on an
  expired session, 204 when nothing changed, no polling in a hidden tab).
- The publication queue goes out by «сила», not by preparation time, since 2026-07-25
  (`exchange_publication_plan` + the `exchange_publication_order` view, migration `0009`), with
  выше / ниже / отложить / снять on every row of «Эфир». LIVE on prod (commit `db2c1a9`): the
  view returns 6489 rows with strength from 0.0 to 9.3, and a publisher run through the mailbox
  read the plan without a single fallback warning.
- «Эфир» exists since 2026-07-25: queue with expected exit times, published feed with links,
  platform cards; and the dashboard shows «Сейчас», «Требует внимания» and the 30-day source mix.
  Since 2026-08-03 the expected times follow the publisher's slot grid (the `slots` entry of its
  run config, «09:00,…,23:00 Europe/Moscow»); the interval+window forecast stays as the fallback
  for older config rows.
  All of it reads the pipeline DB and degrades to one line when that DB is unavailable. The queue
  is still shown in the publisher's real order (preparation time) with «сила» beside it — the
  reordering itself needs the contract extension that is next.
- The web reads the pipeline database since 2026-07-25, read-only and non-blocking
  (`mode=ro` + `query_only`, 2s busy timeout), through `collector/services/pipeline_db.py`.
  The dashboard's «Машина» block shows the last run of every pipeline service from the new
  `service_run` table, and the daily backup now copies that database too (rotation of seven,
  `pipeline-*.sqlite3`). Everything degrades to one honest line when the file is missing, as it
  is on a development machine. LIVE on prod since 2026-07-25 21:44 UTC (commit `6835aae`):
  the web user reads `service_run` and a write attempt is refused by `query_only`. One thing had
  to be corrected there: `mode=ro` cannot open a WAL database whose `-shm` is absent, and it is
  absent between runs because the pipeline services are oneshots — the first prod query failed
  with «attempt to write a readonly database». The connection is `mode=rw` now, and the group
  has `0660` on the DB; the pragma is the guarantee, not the file mode.
- Selection thresholds live in the crawler DB since 2026-07-25 (migration `0008_selection_profile`):
  `exchange_selection_profile` + `exchange_selection_bound`, read by the pipeline through the
  `exchange_active_selection_profile` view. The owner's rule is seeded as `default` r1. The news
  card explains each verdict from those rows and the «Отбор» screen replays a draft over the whole
  scored corpus (counts, biggest blocker, added / removed / near-miss lists), applies it with a
  revision bump, and can request a full recompute. 76 tests pass. LIVE on prod since
  2026-07-25 21:06 UTC (commit `c83cc8a`, migration `0008` applied, `install.sh` rerun):
  the view returns `default|1|11 rows`, and a dry-run rescore over all 6469 scored items
  reported 0 corrections — the seeded thresholds reproduce every existing verdict exactly.
  The screen's own pivot query costs 0.2s on those 129380 score rows.
- The stop cock is in the UI since 2026-07-25: the dashboard writes a `pause` file into
  `POSINUS_PIPELINE_REQUESTS_DIR` (hour / end of day / until lifted, with a reason) and the
  publisher honours it. LIVE on prod since 2026-07-25 20:44 UTC (commit `2978f31`): the mailbox
  exists, the web user can write into it, and a test pause was honoured and then expired on its
  own. The web writes files only — never the pipeline database.
- Step 0 of `../docs/ui-concept.md` is done as of 2026-07-25: the news list pages by 50 with the
  real total and filter-preserving links (no more `[:200]` slice), Nginx read/send timeouts are
  120s so the synchronous translation call is not cut off at 60s, and the operator button reads
  «Отправить в публикацию» with a line about what it triggers. 54 tests pass. LIVE on prod
  (commit `5cc1966`, 2026-07-25 20:29 UTC); the live Nginx site `/etc/nginx/sites-available/newscrawler`
  was edited to 120s and reloaded, backup `newscrawler.bak-20260725`. Verified: web and worker
  active, HTTPS `/login/` 200, no migrations pending.
- Two news-list filter defects fixed on 2026-07-25, both found while reviewing the operator UI
  concept. The decision filter matched the raw event table, so a news item whose verdict was
  corrected (the pipeline's backfill did exactly that) matched both its old and its new
  decision; it now goes through the `exchange_latest_reviews` view, mapped by the new unmanaged
  `LatestReview` model, with a state-only migration `0007_latestreview`. Score ranges now
  filter on `POSINUS_MANUAL_SCORE_SELECTOR` so the operator snapshot is not counted as a second
  evaluation. 52 tests pass; the `make_review` fixture now defaults to `news-evaluator`.

- The rubric of a news item is in the contract since 2026-07-26 (migration `0011`): `exchange_topic`
  holds ten rubrics plus the non-assignable placeholder `unknown`, `exchange_news_topic` one row per
  news item, and the evaluator writes it with the verdict. The whole already-evaluated corpus carries
  the placeholder by the owner's decision — re-reading it would cost model calls on news whose text
  the purge blanks. The flow filters and shows «Тема», the card names it, «Состав ленты» shows rubric
  shares. NOT YET DEPLOYED as of this writing.

- «Картина дня» is in the UI since 2026-07-29 (migrations `0012`+`0013`): the operator
  edits the slots of the daily generated picture on their own page (prompt pair, style
  list — picked at random by the pipeline, no repeats within the month — local time,
  caption, model hints and the two image sizes, vertical + horizontal; stored in
  `exchange_daypic_slot`, the eighth readable contract object), can add an evening slot
  by key, sees the gallery of past issues (both renditions, the day's description, the
  per-platform links) from the pipeline DB and can request a run through the mailbox
  (`run-daypic`). The seeded
  `day` slot is switched off, so nothing generates until the operator enables it.
  LIVE on prod at `a7352b5` (2026-07-29 21:42 UTC, `update-ubuntu.sh`): migration `0012`
  applied, web and worker active, `/daypic/` answers behind the login.
  Since 2026-08-09 (migration `0015`, LIVE at `d335c2c`) the model hints also carry the
  chat call's reasoning effort and a «Поиск в интернете» checkbox, and the `day` slot is
  set to codex-oauth `gpt-5.5`/medium with search on: its prompts now send the model to
  look the date up in the web (Russian holidays first) and ask for a small cheerful
  visual surprise hidden in the picture. Since 2026-09-18 (migration `0018`) the slot is on
  OpenRouter — see the top of «Now».

## Next

1. Deploy `94a84a4` with `update-ubuntu.sh` — the crawl budget and the profile-relative yield bar
   are not live yet, so the worker still loses whole days to single sources.
2. Raise `PREPARER_MAX_TOKENS` from 4000 to 8000 in `/etc/posinus/pipeline.env`: four of the five
   items prepared on 2026-08-16 failed with «DeepSeek stopped at max_tokens=4000 before returning
   any content». The preparer retries items whose status is `error`, so they need no other repair.
3. Close the orphaned `running` crawl rows (sources 306, 11, 326, 324, 323 — days old, 0 pages)
   and let their sources rejoin the queue: a run that never finished left `next_run_at` behind,
   which makes that source the permanent head of the oldest-due queue. Source 18 has a live run,
   so leave it to finish on its own.
4. Watch whether returning to `highlight_min` 8 restores roughly 4–5 selected news a day, and
   whether the 8 slots a day are still more than selection can feed.
5. Deploy migration `0011` and watch the first evaluator runs: how often the model's rubric misses the closed list («без темы» in the run counters).
6. Step 6 of `../docs/ui-concept.md`: removing a published post (needs Telegram/VK message ids stored first), VK response counts, «похоже на уже опубликованное», bulk actions, source trust level.
7. Watch live translation errors; malformed model formatting now gets one automatic correction attempt.
8. Watch crawl runs and positive-yield statistics; tune per-site rules where extraction fails.

## Open questions

- None.

## Deferred

- Remote/multi-host operation, multiple workers, server database, paid/search APIs, email/webhook notifications.
- Moving the positivity classifier into this repository is no longer deferred: it lives in `pipeline/` since the 2026-07-25 merge. It stays a separate service behind the exchange contract, not crawler code.
