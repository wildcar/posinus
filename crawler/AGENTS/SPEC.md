# Positive News Crawler — functional & technical specification

## Purpose

Collect multilingual articles from public mainstream and niche news sites into a local database. A separate asynchronous selector evaluates whether a logical news item is positive. Its append-only feedback drives source discovery and automatically pauses consistently low-yield sources. A single operator manages the system through a small authenticated website.

## Naming contract

- Product name: Positive News Crawler. It lives in the `crawler/` directory of the `posinus` repository.
- Django project package, deployment directory, and operating-system service account: `posinus`.
- Runtime environment variable prefix: `POSINUS_`.
- Runtime database, log, backup, service, and scheduled-task names use `posinus` or Positive News Crawler exclusively.

## Stack

- Python 3.12, 3.13, or 3.14; Django 5.2 LTS and server-rendered templates.
- SQLite in WAL mode on a local disk; one web process, one crawler worker, and same-host client processes using the exchange contract.
- Feedparser for RSS/Atom, XML sitemap parsing, Trafilatura for main-text extraction, Playwright Chromium only for configured JS sites.
- Waitress for the web process; systemd on Ubuntu and Task Scheduler on Windows.

## Architecture

```text
Public sites -> crawler worker -> normalization/deduplication -> SQLite WAL
                                          |                      ^
Operator -> authenticated Django UI ------+                      |
External selector <- exchange views -> append-only review events-+
```

## Functional requirements

### Collection

- ✅ Poll due sources every minute; default source interval is 60 minutes.
- ✅ Source acquisition cascade: RSS/Atom, sitemap (including gzip/index), HTML listing, opt-in Playwright.
- ✅ Preserve feed ETag and Last-Modified values.
- ✅ Obey robots, identify the user agent, apply delays/timeouts/backoff, reject private/reserved addresses and protected paths.
- ✅ robots.txt is read as RFC 9309 says (own parser in `collector/services/fetch.py`, since 2026-09-24): our product-token group or else `*`, `*` and `$` wildcards, the longest matching rule wins, Allow wins a tie. The parsed rules are cached per host for ten minutes and every URL is checked against them. Any answer but 200 or 404 still means «do not crawl». `urllib.robotparser` read `Disallow: /?` as `Disallow: /` and forbade whole sites (vokrugsveta.ru, naked-science.ru), and the old cache kept one verdict per host.
- ✅ `manage.py importsources <file.json>` adds sources in bulk through the operator's `SourceForm` (banned domains, endpoints, audit event); a known base URL or domain is skipped whatever its status, so paused sources stay paused. Lists live in `crawler/sources/`.
- ✅ Extract title, text, author, date, language, canonical URL, metadata, and outbound links.
- ✅ Save only articles published on the current date in the active time zone (`TIME_ZONE`, UTC in production); reject undated articles and skip stale feed entries before download.
- ✅ Allow per-source URL regexes, CSS selectors, delay, interval, and Playwright setting.

### Storage and duplicate handling

- ✅ Configure WAL, foreign keys, 30-second busy timeout, and normal synchronization on Django connections.
- ✅ Allow one worker via OS file lock; lease due sources and recover expired leases. Active sources are leased before probation ones regardless of how long a probation source has been due; probation gets every fifth lease while actives are also due, so neither class can starve the other.
- ✅ On Ubuntu, store production SQLite state in `/var/lib/posinus`, shared by the local `posinus` group through a setgid directory, default ACLs, an explicit `0660` database mode, and `umask 0007`; every database client must run on the same host and belong to that group.
- ✅ Group exact normalized-body SHA-256 duplicates.
- ✅ Group near duplicates of the same language within 48 hours using SimHash and title similarity; translations remain separate.
- ✅ Retain every occurrence/source URL while exposing one logical item to the selector.
- ✅ Purge full content and detailed metadata after 90 days while retaining the technical tombstone.
- ✅ Purge content of rejected news (has a `not_positive` verdict and no `positive` one from any selector) after 3 days, keeping the tombstone and the append-only review events; `skipped`, never-reviewed, and selected news are kept. It runs in the worker's daily pass, before the backup, so the copy of the day already reflects it.
- ✅ Create integrity-checked SQLite backups and retain seven files.

### Feedback contract

- ✅ `exchange_news_for_selection` exposes active logical news and all occurrences as JSON.
- ✅ `exchange_review_events` accepts positive/not_positive/skipped events with selector/version/idempotency metadata.
- ✅ `exchange_latest_reviews` returns the latest event for a news/selector pair.
- ✅ Unique idempotency constraint and triggers enforce append-only events.
- ✅ `exchange_evaluation_characteristics` stores the fixed evaluation-axis set (v1: 20 rows seeded by migration, mirroring the News Evaluator spec) with key, Russian title, category, description, 0/10 scale anchors, threshold direction, and position.
- ✅ `exchange_evaluation_scores` accepts one integer 0–10 score per review event and characteristic key; a foreign key validates keys, uniqueness covers (event, characteristic), and triggers enforce append-only rows — corrections are a new event with a full score set.
- ✅ `exchange_latest_evaluation_scores` returns the scores attached to the latest review event for a news/selector pair.
- ✅ The rubric of a news item lives here too: `exchange_topic` holds the closed list (ten rubrics plus the non-assignable placeholder `unknown`) and `exchange_news_topic` one row per news item. The evaluator writes the rubric in the same transaction as the verdict; it is the only place in the contract where a client may update its own row, because a rubric describes the story rather than a decision about it and there is nothing to keep a history of. The corpus evaluated before rubrics existed carries the placeholder: deciding it for real would mean paying the model to re-read news whose text the retention pass blanks anyway.
- ✅ Selection thresholds live here, in `exchange_selection_profile` (one profile is active) and `exchange_selection_bound` (`gate_min` / `gate_max` / `highlight_min`, values 0–10). Clients read them through the `exchange_active_selection_profile` view — the fifth readable object of the contract — and record the profile name and revision in `selector_version`. The rule is one for both readers: the pipeline decides by it, the operator UI explains decisions by it.

### Source policy

- ✅ Discover candidate domains only from external links of positively reviewed items, excluding a blocklist of social networks, messengers, video platforms, app stores, link shorteners, and reference/commerce/web-infrastructure domains.
- ✅ Article candidates are refused when the URL path names a listing — category, tag, archive, author/profile, pagination segments (`LISTING_PATH_SEGMENTS` in `fetch.url_matches`, whole segments only). A listing page shows fresh teasers and today's date, so it passes the «published today» gate and gets saved and even published as a news item unless the URL shape stops it (2026-08-11: category, tag and profile pages 9147–9151, 8298, 8690 went out as retold «news»).
- ✅ The owner can ban a domain as a source outright (`banned_source_domains`, covers subdomains). A ban is enforced four times over: the source form refuses the URL, discovery skips the domain, a paused source with a banned domain cannot be resumed, and database triggers reject any INSERT/UPDATE that would put a banned domain into `sources` — so an ad-hoc batch script cannot re-add it either. First entry: `shotam.info` (owner's order, 2026-08-11).
- ✅ Automatically accepted sources enter probation, limited to 20 saved articles.
- ✅ A probation crawl is budgeted per run: at most 40 fetched article pages and 10 minutes of wall clock, whichever comes first. The 20-saved-articles cap never fires on a site that publishes nothing dated today, and an unbudgeted probation run used to walk a giant site whole for hours.
- ✅ A probation source with at least 10 finished runs over at least 150 fetched pages and zero saved articles is paused as low-yield by the daily pass. Such a source produces no reviews, so the review-based yield rule could never reach it.
- ✅ An active crawl is budgeted per run too, wider than the sample: at most 1500 fetched article pages and 20 minutes of wall clock. The 200-saved-articles cap has the same blind spot as the probation one, so an unbudgeted run ended only when the whole site had been walked — on 2026-08-16 four such runs held the single worker for 12 hours while all 56 active sources sat 26–45 hours overdue. The time budget equals the lease, because a run that outlives its lease lets the next loop lease the same source a second time. The budget is read before the skip conditions, so a run that fetches nothing still ends on time.
- ✅ A run always releases its lease, even when its own row cannot be written. A source whose `next_run_at` was left behind becomes the permanent head of the oldest-due queue and is leased again and again while every other source waits.
- ✅ The low-yield bar follows the selection profile instead of a fixed number: it is 40% of the share the profile selects across the whole corpus, capped at 2%. A stricter profile lowers the bar for everyone, so tightening the editorial rule cannot turn the yield rule on the sources it exists to protect (2026-08-11: the corpus fell to 1.6%, under the old flat 2%, and the four nightly passes that followed paused the eight most productive sources). When the corpus selects nothing the bar is zero and nobody is paused. A source that brought at least 15 selected news in the 30-day window is never paused for its share and passes probation on that count alone, without the 80% extraction check (2026-11-09: The Guardian was paused at 1.98% of 3384 reviews, about 67 selected news a month, and the queue lost two items a day).
- ✅ Promote after at least ten final reviews, at least 80% extraction success, and positive yield at or above the bar.
- ✅ Pause an active source below the bar after at least 50 final reviews in a rolling 30-day window.
- ✅ Ignore skipped/missing reviews and allow the operator to restart probation.

### Operator and operation

- ✅ Single local operator account; authenticated dashboard, source editor, news/duplicate view, crawl runs, events, source statistics, backup status.
- ✅ The news list carries a «Тема» column, each rubric a link to the same list filtered by it, and a rubric filter next to the source one. News without a rubric says so rather than showing an empty cell.
- ✅ News list sorting by date or by source name (both directions) and filtering by source, rubric, review decision, and evaluation scores: all 20 characteristics are shown at once as dual-threshold 0–10 range sliders; every active range must match the latest evaluation of the news item (via `exchange_latest_evaluation_scores`), so any tightened range excludes news without scores.
- ✅ Both filters read the latest verdict only. The decision filter matches `exchange_latest_reviews`, never the raw event table, because a corrected decision is a new event and the old one must not keep matching. Score ranges match the evaluation of the configured evaluator (`POSINUS_MANUAL_SCORE_SELECTOR`) only, so the operator's snapshot copy of those scores is not counted as a second evaluation. Each news item appears at most once regardless of how many events or selectors match.
- ✅ The operator can fix a retelling and choose the pictures from the card: the title, the body, which picture leads and which to drop. The web writes an `edit-<news_id>.json` request into the shared mailbox and the pipeline applies it — the web never writes that database. After a manual edit the retelling is never regenerated, and an already published item offers no edit form at all.
- ✅ The news card shows the pipeline half of a news item's life: the retelling as the reader will see it, the gallery of downloaded pictures with the domain each came from and which one leads, and a row per platform with the link, the attempts and the error. Pictures are served by a view that checks the login and that the file really belongs to that item, then hands the bytes to Nginx through an internal redirect (`POSINUS_MEDIA_ACCEL_PREFIX`); the media directory is private and must never be exposed directly. When the pipeline has deleted the pictures by retention, the card says so with the date instead of silently showing none.
- ✅ The news list carries a stage column built on the two-value model: the verdict (not evaluated / rejected / selected / selected by a human) and the progress (waiting for preparation, preparation failed, prepared, partly published, published), shown as one word, with a mark on the row when the machine and the operator disagreed. Two extra queries per page, not one per row. Score columns are chosen by the operator (two by default) because seven columns is the limit of a readable row, and search covers the body text, not only the headline.
- ✅ The news list is paginated in pages of 50 and reports the real number of matching news items, not the size of the page. Paging links carry the active filters and sort order.
- ✅ News detail renders the latest evaluation of each selector as a heat scale: one cell per characteristic on an 11-step single-hue ramp (monotone lightness, per-step text contrast ≥ 4.5:1), grouped by category, value digits always visible, axis anchors in tooltips, plus a 0–10 legend; news without scores show a placeholder.
- ✅ The translation runs outside the HTTP request: the button creates a `TranslationJob` row and returns at once, a worker thread in the web process (`POSINUS_JOB_WORKER=1`, one job at a time) does the work, and the card shows «перевод готовится» until it lands, refreshing itself. A restart marks jobs left running as failed rather than leaving a promise nobody will keep, and a second click while one is pending does nothing. The model can think for minutes; inside a request that meant a proxy timeout while the model kept working and a second click paying for a second answer.
- ✅ News detail can request and persist a Russian title/body translation plus a short Russian summary through the local `model-router-mcp` `chat` tool. Router URL, token, provider, model, tier, and generation limits come from `POSINUS_*` settings; the default configured model hint is DeepSeek Chat and can be changed without editing code. Since 2026-11-26 the token is the posinus project token (`mrp_…`, model-router-mcp ADR-0011); it names the application, so `app_url`/`app_name` and the `POSINUS_APP_*` settings are gone. The translation provider/model pair must be in the project's grant. A router answer that refuses the project (`unauthenticated`, `project_suspended`, `operator_only`, `model_not_allowed`, `outside_perimeter`, `limit_exceeded`) or reports a busy shared server (`provider_busy`) is shown on the news page in Russian with the code and the router's own words, instead of «model router returned HTTP N».
- ✅ An operator can send a news item to publication («Отправить в публикацию»). The append-only manual review event is idempotent per operator/news pair and snapshots the configured evaluator's latest characteristic scores in the same transaction; the event's news relation retains access to every occurrence URL for later weight fitting. The button states its real consequence: the pipeline picks the item up and posts it to all three platforms within about two hours, and there is no undo.
- ✅ The dashboard carries the stop cock: «Остановить публикации» for an hour, until the end of the day, or until lifted, with a reason. It writes the `pause` file into the shared mailbox (`POSINUS_PIPELINE_REQUESTS_DIR`), which the pipeline's publisher reads at the start of every run; the queue keeps growing and nothing is lost. Pausing and resuming are logged as operator events. The web never writes the pipeline's database. When the mailbox is missing — as on a development machine — the page says so and keeps working.
- ✅ News detail explains the verdict: one Russian sentence («Не прошла: позитивность 6 из 10, нужно от 8, и ни одна сильная сторона не дотянула…») followed by the table of conditions with the score, the bound, the outcome, and which strong side came closest. Computed from the thresholds in force, so it can never disagree with the pipeline's decision.
- ✅ A selection screen: the thresholds in force, an editable draft, and what both do to every scored news item — how many pass, which condition stops the most items, which news the draft adds or removes, and which missed by a single point. «Применить черновик» raises the profile revision and logs an operator event; «Пересчитать уже оценённые» drops a `run-evaluator-backfill` request into the shared mailbox. Axes that are scored but used by no condition are named on the screen.
- ✅ The dashboard shows «Машина»: the last run of every pipeline service with its counters, read from the pipeline's own database. The connection is opened `mode=rw` and held read-only by `PRAGMA query_only`, with a two-second busy timeout, because a web page must never block the write that records a post that already went out. A run left unfinished for longer than twice its timer interval reads as «прервался», not as «идёт». A missing or unreadable database shows one line of explanation and the rest of the page still works — on a development machine that file does not exist at all.
- ✅ The dashboard opens with «Сейчас» (collected, waiting for evaluation, selected, queued, published today — each number a link to the filtered list, with «обычно столько-то» from the last two weeks next to it) and «Требует внимания»: a platform that failed at least three times, a preparation that will not finish, a source paused for low yield. When there is nothing to decide it says «Всё в порядке» in one line instead of showing zeros. «Состав ленты за 30 дней» gives the share of every rubric and of every source in what actually went out — the twenty axes give a ninth rescued dog the same nine they gave the first, and nothing else in the system can see that.
- ✅ The queue order is the crawler's to decide and the operator's to override: `exchange_publication_plan` holds what a human changed (moved up or down, held until, taken off) and the `exchange_publication_order` view combines it with «сила» computed from the latest scores. News about Russia (pride_russia ≥ 5) gets +1 to its strength, capped at 10, and the view returns `pride_russia` so the publisher can keep its daily quota of such news; «Эфир» replays that quota from the settings the publisher recorded (2026-09-24, migration 0019). The publisher reads that view; the screen shows the same order. A missing view or empty plan means the old behaviour, preparation order.
- ✅ An item the pipeline took off the queue after ten days is shown, not vanished: «Снятые с очереди» on «Эфир» with the date it was prepared, the date it was taken off and whether its pictures are already gone, and «снята с очереди» as the stage word in the flow. A queue longer than ten days loses its tail, and «где та новость про кота» has to have an answer.
- ✅ «Снять новость» on «Эфир → Вышло» (2026-11-08): a button on every item still live somewhere, behind a confirm. The web writes `takedown-<news_id>.json` (operator, reason «решение редактора») into the mailbox, and the pipeline's `takedown.py` deletes the posts and flips each `publication` row to `removed`. The tab strikes removed platforms through, marks the item «снята» or «снята не везде», and shows a platform that refused as «не снят, удалите вручную». A removed post is not counted as a failure on «Площадки».
- ✅ «Эфир» has three tabs, all read-only over the pipeline database. Очередь: prepared items in the order the publisher will really take them, with the expected time of exit (computed from the interval and window the publisher recorded on its last run), the age of the news, its «сила» from the scores, and the number of pictures. Вышло: what was published, newest first, with a live link per platform. Площадки: one card per platform with successes, failures, attempts spent and the last error. A failed preparation is listed separately and described as temporary, because the preparer retries it by itself.
- ✅ The live half of the dashboard refreshes itself once a minute from `fragment/dashboard/`, on twenty lines of `fetch` with no build step. An expired session gets 401 and the script stops, so a login form can never land inside the block; a request in flight blocks the next one; a hidden tab does not poll; and an unchanged version answers 204 instead of making the page repaint. The page and the fragment render one template, so they cannot disagree.
- ✅ The daily backup copies the pipeline's database into the same rotation of seven. It holds the retellings, the captions and the links to published posts, and losing it would mean publishing everything again. A failure there is logged as an operator event and never fails the crawler's own backup.
- ✅ A «Картина дня» page: the operator edits each slot of the daily generated picture — enabled flag, caption, local generation time, the prompt pair for the model, the style list (one per line; the pipeline picks one at random, never repeating within the slot's current month), model hints (provider, model, reasoning effort and a «Поиск в интернете» checkbox for the chat call) and the two image sizes (vertical for telegram, horizontal for the sites and VK) — and can add a new slot (the future «картина вечера») by key. The settings live in the crawler DB (`exchange_daypic_slot`, owned by migrations, seeded with the `day` slot switched off) because the pipeline executes them and the rule must be one for both, like the selection thresholds. The same page shows the gallery of past pictures with per-platform links and errors, read read-only from the pipeline DB (`daypic_item`/`daypic_publication`); the picture bytes are served by a login-checked view from the pipeline's daypic directory. «Прогнать сейчас» drops a `run-daypic` request into the shared mailbox — the pipeline makes today's issue immediately, without waiting for the slot's hour. The model-hint fields carry placeholders naming the pipeline's real defaults, and the size fields come pre-filled.
- ✅ CLI commands for operator creation, worker, and maintenance.
- ✅ Windows/Ubuntu install and service files, structured rotating logs, CI matrix.
- ✅ Reproducible Ubuntu production layout, shared local SQLite group access, and guarded fast-forward update with backup/rollback.
- ✅ Production Nginx/HTTPS reverse proxy for `newscrawler.wildcar.org`, with Waitress restricted to loopback and Django honoring the proxy TLS scheme.
- ⏳ Real-source smoke validation is environment-specific follow-up work.

## Project structure

```text
collector/       Django domain, migrations, services, commands, views
posinus/     Django project configuration
templates/       Russian operator interface
tests/           parser, policy, database contract, UI and worker tests
docs/            selector contract and ADRs
examples/        direct-SQLite selector example
scripts/         Windows/Ubuntu installation and Windows task setup
deploy/systemd/  Ubuntu service units
```

## Deployment

- Store production configuration in `/etc/posinus/crawler.env`, application code in `/opt/posinus/crawler`, mutable database/backups/browser state in `/var/lib/posinus`, and logs in `/var/log/posinus`.
- Run services as the non-login `posinus` system user and group; grant other local database clients group membership rather than ownership of the application tree.
- Run migrations, create the operator, install Chromium, then start Waitress and exactly one worker.
- Publish the operator UI only through the HTTPS reverse proxy; keep Waitress on `127.0.0.1:8000` and serve collected static files directly from Nginx.
- Keep the database, backup directory, logs, worker, UI, and every direct SQLite client on the same local filesystem and machine.
- Stop all registered database clients before updates; take and verify a SQLite backup before migrations.
- Detailed procedures are in `docs/ubuntu-deployment.md`, `README.md`, and `AGENTS/ENV.md`.

## Current state

- ✅ MVP implemented, migrated, and verified on Windows/Python 3.14.5.
- ✅ Twenty-three deterministic tests pass; SQLite integrity and exchange objects are verified; CI covers Python 3.12, 3.13, and 3.14 on Ubuntu and Windows.
- ✅ Initial production source list (20 sources: RIA good-news section plus 19 verified RU/EN sources) loaded on the destination host on 2026-07-13.
- ⏳ Configure real operator credentials on the destination host.

See `AGENTS/STATE.md` for the live snapshot.

## Data sources & dependencies

- Public HTTP(S) RSS/Atom feeds, sitemaps, and article/listing HTML.
- No search API, paid publisher account, CAPTCHA bypass, remote DB, Redis, or Celery.
- External selector is a separate process that shares the same local SQLite file.
